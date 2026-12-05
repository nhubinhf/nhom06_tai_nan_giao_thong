"""Doc CSV STATS19 theo nam va hai sheet bang tra ma Excel"""

import logging
import re
from pathlib import Path
from zipfile import BadZipFile

import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import CauHinhError, LoiDuLieu, NguonDuLieu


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
                tep_theo_nam[nam] = self._thu_muc / ten_tep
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
            LoiDuLieu: khi thieu tep, tep rong, sai ma hoa hoac cot khoa toan thieu.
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
                self.kiem_tra_cot(tieu_de, self._cot, tep.name)
                phan = pd.read_csv(
                    tep,
                    usecols=self._cot,
                    dtype=str,
                    keep_default_na=False,
                    sep=self._phan_cach,
                    encoding=self._ma_hoa,
                )[self._cot]
            except pd.errors.EmptyDataError as loi:
                raise LoiDuLieu(f"Tep {tep.name}: bang rong, khong co tieu de") from loi
            except UnicodeDecodeError as loi:
                raise LoiDuLieu(
                    f"Tep {tep.name}: khong doc duoc voi ma hoa {self._ma_hoa}") from loi
            self.kiem_tra_bang(phan, self._cot_khoa, tep.name)
            so_dong = len(phan)
            self._so_dong_theo_tep[tep.name] = so_dong
            self._log.info(
                "Doc %s: %d dong x %d cot",
                tep.name,
                so_dong,
                len(self._cot),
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
            LoiDuLieu: khi khong co tep, khong doc duoc tep Excel, khong co trang tinh,
                trang tinh trong hoac khong con dong nao sau khi loc.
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

class BoNapDuLieu:
    """Kiem tra nam va khoa, ghep bang nan nhan voi bang va cham, loai dong mo coi.

    Tham so:
        nguon_trai: nguon bang nan nhan (moi dong ket qua la mot thuong vong).
        nguon_phai: nguon bang va cham.
        quy_tac: khoi "nap" trong cau hinh.
    """

    def __init__(self, nguon_trai: NguonDuLieu, nguon_phai: NguonDuLieu,
                 quy_tac: dict) -> None:
        self._nguon_trai = nguon_trai
        self._nguon_phai = nguon_phai
        self._quy_tac = quy_tac
        self._so_dong_vao: dict[str, int] = {}
        self._so_mo_coi = 0
        self._log = logging.getLogger(__name__ + ".BoNapDuLieu")

    @staticmethod
    def tao_nguon_csv(cau_hinh: CauHinh, ten_bang: str, thu_muc: Path) -> NguonCsvStats19:
        """
        Tao nguon du lieu CSV cho mot bang ("nan_nhan" hoac "va_cham")
        dua theo cau hinh duoc cung cap

        Tham so:
            cau_hinh: Cau hinh dang duoc su dung
            ten_bang: Ten bang du lieu trong muc "nguon" cua cau hinh
            thu_muc: Thu muc chua cac tep CSV

        Tra ve:
            Doi tuong NguonCsvStats19

        Ngoai le:
            CauHinhError: Khi cau hinh thieu khoa bat buoc
        """
        nguon = cau_hinh.lay("nguon")
        khoa_ghep = cau_hinh.lay("nap.khoa_ghep")
        if not isinstance(nguon, dict) or not isinstance(khoa_ghep, str):
            raise CauHinhError("Khoi nguon hoac khoa nap.khoa_ghep trong cau hinh sai kieu")
        thong_tin_bang = nguon[ten_bang]

        ten_tep = Path(thong_tin_bang["duong_dan"]).name

        return NguonCsvStats19(
            ten=ten_bang,
            thu_muc=thu_muc,
            mau_tep=ten_tep,
            cot=thong_tin_bang["cot"],
            cac_nam=nguon["cac_nam"],
            cot_khoa=[khoa_ghep],
            ma_hoa=nguon["ma_hoa"],
            phan_cach=nguon["phan_cach"],
        )

    @classmethod
    def tu_cau_hinh(cls, cau_hinh: CauHinh, thu_muc: Path) -> "BoNapDuLieu":
        """Tao bo nap gom hai nguon CSV doc tu thu muc chi dinh

        Tham so:
            cau_hinh: cau hinh dang duoc su dung
            thu_muc: thu muc chua cac tep CSV
        Tra ve:
            Doi tuong BoNapDuLieu
        Ngoai le:
            CauHinhError: khi cau hinh thieu cot bat buoc
        """
        bang_trai = cau_hinh.lay("nap.bang_trai")
        quy_tac = cau_hinh.lay("nap")
        if not isinstance(bang_trai, str) or not isinstance(quy_tac, dict):
            raise CauHinhError("Khoa nap.bang_trai hoac khoi nap trong cau hinh sai kieu")

        if bang_trai == "nan_nhan":
            bang_phai = "va_cham"
        else:
            bang_phai = "nan_nhan"

        nguon_trai = cls.tao_nguon_csv(cau_hinh, bang_trai, thu_muc)
        nguon_phai = cls.tao_nguon_csv(cau_hinh, bang_phai, thu_muc)
        return cls(nguon_trai, nguon_phai, quy_tac)

    @property
    def so_dong_vao(self) -> dict[str, int]:
        """
        Dem so dong cua hai bang du lieu truoc khi ghep, phan loai theo
        ten nguon

        Tra ve:
            Thong tin so dong cua tung bang du lieu theo ten nguon
        """
        return dict(self._so_dong_vao)

    @property
    def so_mo_coi(self) -> int:
        """
        Dem so dong trong bang trai co khoa khong ton tai trong bang phai
        o lan nap du lieu gan nhat

        Tra ve:
            So luong dong co khoa khong tim thay ban ghi tuong ung
        """
        return self._so_mo_coi

    def kiem_tra_nam(self, trai: pd.DataFrame, phai: pd.DataFrame) -> None:
        """
        Kiem tra tap nam cua bang nan nhan va bang va cham co trung nhau
        hay khong

        Tham so:
            trai: Bang du lieu nan nhan
            phai: Bang du lieu va cham

        Tra ve:
            None

        Ngoai le:
            LoiDuLieu: Khi tap nam cua hai bang khong trung nhau
        """
        cot_nam = self._quy_tac["cot_nam"]
        nam_trai = set(trai[cot_nam])
        nam_phai = set(phai[cot_nam])
        if nam_trai != nam_phai:
            raise LoiDuLieu(f"Lech nam giua bang {self._nguon_trai.ten} "
                            f"({sorted(nam_trai)}) va bang {self._nguon_phai.ten} "
                            f"({sorted(nam_phai)})")

    def kiem_tra_khoa_duy_nhat(self, phai: pd.DataFrame) -> None:
        """
        Kiem tra khoa ghep trong bang phai co tinh duy nhat hay khong,
        nham tranh lam tang so dong sau khi ghep du lieu

        Tham so:
            phai: Bang du lieu va cham

        Tra ve:
            None

        Ngoai le:
            LoiDuLieu: Khi phat hien khoa ghep bi trung lap
        """
        khoa = self._quy_tac["khoa_ghep"]
        cot_khoa = phai[khoa]
        # Mat na: True o moi dong co khoa xuat hien tu hai lan tro len
        la_trung = cot_khoa.duplicated(keep=False)
        trung = cot_khoa[la_trung]
        if not trung.empty:
            mau = ", ".join(trung.unique()[:5])
            raise LoiDuLieu(f"Bang {self._nguon_phai.ten}: cot {khoa} co "
                            f"{trung.nunique()} gia tri trung (vd {mau})")

    def ghep(self, trai: pd.DataFrame, phai: pd.DataFrame) -> pd.DataFrame:
        """Ghep bang trai voi bang phai theo khoa va xu ly dong mo coi

        Tham so:
            trai: bang du lieu nan nhan
            phai: bang du lieu va cham
        Tra ve:
            Bang du lieu sau ghep, khong con dong mo coi
        Ngoai le:
            LoiDuLieu: khi co mo coi va chinh sach la bao_loi
        """
        khoa = self._quy_tac["khoa_ghep"]
        ket_qua = trai.merge(phai, on=khoa, how=self._quy_tac["kieu_ghep"],
                             validate=self._quy_tac["validate"],
                             suffixes=tuple(self._quy_tac["hau_to_trung_ten"]),
                             indicator=True)
        co_cap = ket_qua["_merge"] == "both"
        mo_coi = ket_qua["_merge"] != "both"
        self._so_mo_coi = int(mo_coi.sum())  # True dem la 1, False la 0
        if self._so_mo_coi > 0:
            so_mau = self._quy_tac["so_khoa_mo_coi_ghi_log"]
            khoa_mau = ket_qua[mo_coi][khoa].head(so_mau)
            if self._quy_tac["chinh_sach_mo_coi"] == "bao_loi":
                raise LoiDuLieu(f"{self._so_mo_coi} dong bang {self._nguon_trai.ten} "
                                f"khong co {khoa} trong bang {self._nguon_phai.ten}")
            self._log.warning(f"Loai {self._so_mo_coi} dong mo coi, "
                              f"vd khoa: {', '.join(khoa_mau)}")
        ket_qua = ket_qua[co_cap]
        ket_qua = ket_qua.drop(columns="_merge").reset_index(drop=True)
        self._log.info(f"Ghep: trai {len(trai)} dong, phai {len(phai)} dong, "
                       f"ket qua {len(ket_qua)} dong, mo coi {self._so_mo_coi}")
        return ket_qua

    def ghi_log_kiem_tra(self, bang: pd.DataFrame) -> None:
        """Ghi canh bao ve nam lech tung dong va so nan nhan lech moi vu

        Tham so:
            bang: bang sau khi ghep
        Tra ve:
            None
        """
        cot_nam = self._quy_tac["cot_nam"]
        hau_to_trai = self._quy_tac["hau_to_trung_ten"][0]
        nam_bang_trai = bang[cot_nam + hau_to_trai]
        lech_nam = int((nam_bang_trai != bang[cot_nam]).sum())

        khoa = self._quy_tac["khoa_ghep"]
        cot_so = self._quy_tac["cot_kiem_so_nan_nhan"]
        nhom_theo_vu = bang.groupby(khoa)
        so_dong_moi_vu = nhom_theo_vu.size().astype(str)  # doi so sang chuoi de so sanh
        khai_bao_moi_vu = nhom_theo_vu[cot_so].first()
        lech_so = int((so_dong_moi_vu != khai_bao_moi_vu).sum())

        thong_bao = f"Kiem tra: {lech_nam} dong lech nam, {lech_so} vu co so dong khac {cot_so}"
        if lech_nam > 0 or lech_so > 0:
            self._log.warning(thong_bao)
        else:
            self._log.info(thong_bao)

    def nap(self) -> pd.DataFrame:
        """
        Doc hai nguon du lieu, kiem tra va ghep thanh mot bang hoan chinh

        Tra ve:
            Bang du lieu sau khi ghep, moi dong tuong ung voi mot truong
            hop thuong vong va tat ca cac cot deu co kieu du lieu chuoi

        Ngoai le:
            ThieuCotError: Khi mot tep du lieu thieu cot bat buoc
            LoiDuLieu: Khi thieu tep, bang du lieu rong, tap nam khong
                    trung nhau, khoa bi trung hoac co dong mo coi
                    (neu chinh sach xu ly la "bao_loi")
        """
        trai = self._nguon_trai.doc()
        phai = self._nguon_phai.doc()
        self._so_dong_vao = {
            self._nguon_trai.ten: len(trai),
            self._nguon_phai.ten: len(phai),
        }
        self.kiem_tra_nam(trai, phai)
        self.kiem_tra_khoa_duy_nhat(phai)
        bang = self.ghep(trai, phai)
        self.ghi_log_kiem_tra(bang)
        bang = bang.drop(columns=self._quy_tac["cot_bo_sau_ghep"])
        so_dong, so_cot = bang.shape
        self._log.info(f"Ket thuc nap: vao {self._so_dong_vao}, ra {so_dong} dong x "
                       f"{so_cot} cot, loai {self._so_mo_coi} dong (mo coi)")
        return bang

    def __repr__(self) -> str:
        return (f"BoNapDuLieu(trai={self._nguon_trai!r}, phai={self._nguon_phai!r}, "
                f"chinh_sach_mo_coi={self._quy_tac['chinh_sach_mo_coi']!r})")


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Nap va ghep bang nan nhan voi bang va cham

    Ten tep, nam, cot va quy tac ghep lay tu cau hinh dang dung
    (CauHinh.mac_dinh). Ham khong ghi tep nao

    Tham so:
        duong_dan: thu muc chua cac tep CSV cua hai bang
    Tra ve:
        Bang moi dong mot thuong vong, gom cot cua hai bang (toan kieu chuoi)
    Ngoai le:
        ThieuCotError: khi mot tep thieu cot bat buoc
        LoiDuLieu: khi thu muc khong ton tai, thieu tep, bang rong, lech nam
            hoac khoa trung.
    """
    bo_nap = BoNapDuLieu.tu_cau_hinh(CauHinh.mac_dinh(), Path(duong_dan))
    return bo_nap.nap()
