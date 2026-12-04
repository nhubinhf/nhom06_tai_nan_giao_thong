"""Doc CSV STATS19 theo nam va hai sheet bang tra ma Excel"""

import logging
import re
from pathlib import Path
from zipfile import BadZipFile

import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import LoiDuLieu, NguonDuLieu


class NguonCsvStats19(NguonDuLieu):
    """Doc cac tep CSV cua mot bang STATS19 qua nhieu nam roi noi doc.

    Moi o duoc doc nguyen dang chuoi (vd "-1", o rong) de khau lam sach
    dem dung so o thieu va so o doi kieu.

    Tham so:
        ten: ten ngan cua bang, vd "nan_nhan".
        thu_muc: thu muc chua cac tep CSV.
        mau_tep: ten tep co cho trong {nam}, vd "...-casualty-{nam}.csv".
        cot: cac cot can nap (cung la cac cot bat buoc).
        cac_nam: danh sach nam; rong thi tu do nam tu ten tep.
        cot_khoa: cac cot khong duoc toan gia tri thieu.
        ma_hoa: bang ma cua tep.
        phan_cach: ky tu phan cach cot.
    """

    def __init__(self, ten: str, thu_muc: Path, mau_tep: str, cot: list[str],
                 cac_nam: list[int], cot_khoa: list[str], ma_hoa: str = "utf-8",
                 phan_cach: str = ",") -> None:
        super().__init__(ten)
        self._thu_muc = Path(thu_muc)
        self._mau_tep = mau_tep
        self._cot = list(cot)
        self._cac_nam = list(cac_nam)
        self._cot_khoa = list(cot_khoa)
        self._ma_hoa = ma_hoa
        self._phan_cach = phan_cach
        self._so_dong_theo_tep: dict[str, int] = {}

    @property
    def so_dong_theo_tep(self) -> dict[str, int]:
        """Cho biet so dong da doc tu tung tep CSV.

        Tra ve:
            Tu dien co khoa la ten tep va gia tri la so dong du lieu.
        """
        return dict(self._so_dong_theo_tep)

    def liet_ke_tep(self) -> dict[int, Path]:
        """Tim tep cua tung nam trong thu muc.

        Tra ve:
            Tu dien nam -> duong dan tep, sap theo nam.
        Ngoai le:
            LoiDuLieu: khi khong co thu muc, thieu tep cua mot nam hoac khong
                tim thay tep nao.
        """
        if not self._thu_muc.is_dir():
            raise LoiDuLieu(f"Khong tim thay thu muc du lieu {self._thu_muc}")
        if self._cac_nam:
            tep_theo_nam = {}
            thieu = []
            for nam in self._cac_nam:
                ten_tep = self._mau_tep.format(nam=nam)
                tep_theo_nam[nam] = self._thu_muc/ten_tep
            for tep in tep_theo_nam.values():
                if not tep.is_file():
                    thieu.append(str(tep))
            if thieu:
                raise LoiDuLieu(f"Bang {self.ten}: khong tim thay tep {', '.join(thieu)}")
            return dict(sorted(tep_theo_nam.items()))
        khuon = re.compile(re.escape(self._mau_tep).replace(re.escape("{nam}"), r"(\d{4})"))
        tep_theo_nam = {}
        for tep in self._thu_muc.glob(self._mau_tep.replace("{nam}", "*")):
            khop = khuon.fullmatch(tep.name)
            if khop:
                tep_theo_nam[int(khop.group(1))] = tep
        if not tep_theo_nam:
            raise LoiDuLieu(f"Bang {self.ten}: khong co tep nao khop mau "
                            f"{self._mau_tep} trong {self._thu_muc}")
        return dict(sorted(tep_theo_nam.items()))

    def doc(self) -> pd.DataFrame:
        """Doc moi tep cua bang, kiem tra cot, roi noi doc theo nam.

        Tra ve:
            Bang gom cac cot trong cau hinh, toan kieu chuoi, chi so 0..n-1.
        Ngoai le:
            ThieuCotError: khi mot tep thieu cot.
            LoiDuLieu: khi thieu tep, tep rong hoac cot khoa toan thieu.
        """
        self._so_dong_theo_tep = {}
        cac_phan = []
        for tep in self.liet_ke_tep().values():
            try:
                tieu_de = pd.read_csv(
                    tep,
                    nrows=0,
                    sep=self._phan_cach,
                    encoding=self._ma_hoa,
                ).columns.tolist()
            except pd.errors.EmptyDataError as loi:
                raise LoiDuLieu(f"Tep {tep.name}: bang rong, khong co tieu de") from loi
            self.kiem_tra_cot(tieu_de, self._cot, tep.name)
            phan = pd.read_csv(tep, usecols=self._cot, dtype=str, keep_default_na=False,
                               sep=self._phan_cach, encoding=self._ma_hoa)[self._cot]
            self.kiem_tra_bang(phan, self._cot_khoa, tep.name)
            so_dong = len(phan)
            self._so_dong_theo_tep[tep.name] = so_dong
            self._log.info(
                "Doc %s: %d dong x %d cot",
                tep.name,
                so_dong,
                len(self._cot)
            )
            cac_phan.append(phan)
        bang = pd.concat(cac_phan, ignore_index=True)
        self._log.info("Bang %s sau khi noi doc: %d dong", self.ten, len(bang))
        return bang

    def __repr__(self) -> str:
        return (f"NguonCsvStats19(ten={self.ten!r}, thu_muc={str(self._thu_muc)!r}, "
                f"mau_tep={self._mau_tep!r}, so_cot={len(self._cot)})")


class NguonBangTraMaExcel(NguonDuLieu):
    """Doc mot trang tinh cua bang tra ma Excel thanh bang dang dai.

    Tham so:
        ten: ten ngan cua nguon, vd "sheet_ma".
        tep: duong dan tep Excel.
        sheet: ten trang tinh.
        anh_xa_cot: ten cot that trong trang tinh -> ten cot chuan.
        cot_loc: ten cot chuan dung de loc dong.
        gia_tri_loc: cac gia tri giu lai o cot_loc.
    """

    def __init__(self, ten: str, tep: Path, sheet: str, anh_xa_cot: dict[str, str],
                 cot_loc: str, gia_tri_loc: list[str]) -> None:
        super().__init__(ten)
        self._tep = Path(tep)
        self._sheet = sheet
        self._anh_xa_cot = dict(anh_xa_cot)
        self._cot_loc = cot_loc
        self._gia_tri_loc = [str(gia_tri) for gia_tri in gia_tri_loc]

    @classmethod
    def tu_cau_hinh(cls, cau_hinh: CauHinh) -> list["NguonBangTraMaExcel"]:
        """Tao hai nguon cho trang ma va trang chuyen doi theo cau hinh.

        Tham so:
            cau_hinh: cau hinh dang dung.
        Tra ve:
            Danh sach [nguon trang ma, nguon trang chuyen doi].
        Ngoai le:
            CauHinhError: khi cau hinh thieu khoa.
        """
        duong_dan = cau_hinh.lay("nguon.bang_tra.duong_dan")
        tep = cau_hinh.tuyet_doi(duong_dan)
        nguon_ma = cls(
            "sheet_ma",
            tep,
            cau_hinh.lay("nguon.bang_tra.sheet_ma"),
            cau_hinh.lay("nguon.bang_tra.cot_sheet_ma"),
            "truong",
            cau_hinh.lay("nguon.bang_tra.truong_can_nhan"),
        )

        nguon_chuyen_doi = cls(
            "sheet_chuyen_doi",
            tep,
            cau_hinh.lay("nguon.bang_tra.sheet_chuyen_doi"),
            cau_hinh.lay("nguon.bang_tra.cot_sheet_chuyen_doi"),
            "truong_cu",
            [cau_hinh.lay("nguon.bang_tra.truong_chuyen_doi")],
        )

        return [nguon_ma, nguon_chuyen_doi]

    def doc(self) -> pd.DataFrame:
        """Doc trang tinh, doi ten cot va loc cac dong can dung.

        Tra ve:
            Bang chi gom cac cot chuan, toan kieu chuoi.
        Ngoai le:
            ThieuCotError: khi trang tinh thieu cot.
            LoiDuLieu: khi khong co tep, khong co trang tinh hoac khong con dong nao.
        """
        if not self._tep.is_file():
            raise LoiDuLieu(f"Khong tim thay tep bang tra {self._tep}")
        try:
            with pd.ExcelFile(self._tep) as sach:
                if self._sheet not in sach.sheet_names:
                    raise LoiDuLieu(f"Tep {self._tep.name} khong co trang tinh {self._sheet}")
                bang = sach.parse(sheet_name=self._sheet, dtype=str, keep_default_na=False)
        except (OSError, ValueError, BadZipFile) as loi:
            raise LoiDuLieu(f"Khong doc duoc tep Excel {self._tep}") from loi
        ten_tep = f"{self._tep.name} [{self._sheet}]"
        if bang.empty and len(bang.columns) == 0:
            raise LoiDuLieu(f"Tep {ten_tep}: bang rong")
        self.kiem_tra_cot(bang.columns.tolist(), list(self._anh_xa_cot), ten_tep)
        bang = bang.rename(columns=self._anh_xa_cot)
        cot_can_giu = list(self._anh_xa_cot.values())
        bang = bang[cot_can_giu]
        for cot in bang.columns:
            bang[cot] = bang[cot].str.strip()
        dong_can_giu = bang[self._cot_loc].isin(self._gia_tri_loc)
        bang=bang[dong_can_giu].reset_index(drop=True)
        self.kiem_tra_bang(bang, [self._cot_loc], ten_tep)
        self._log.info("Doc %s: %d dong sau khi loc", ten_tep, len(bang))
        return bang


