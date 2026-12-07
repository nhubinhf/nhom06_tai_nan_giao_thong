"""Doc du lieu STATS19 va cac bang tra ma."""

import logging
import re
from pathlib import Path
from zipfile import BadZipFile

import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import CauHinhError, LoiDuLieu, NguonDuLieu


class NguonCsvStats19(NguonDuLieu):
    """Doc cac tep CSV cua mot bang STATS19 qua nhieu nam roi noi doc.

    Moi o duoc doc nguyen dang chuoi de khau lam sach xu ly sau.

    Tham so:
        ten: ten ngan cua bang, vd "nan_nhan".
        thu_muc: thu muc chua cac tep CSV.
        mau_tep: ten tep co cho trong {nam}.
        cot: cac cot can nap.
        cac_nam: danh sach nam; rong thi tu do nam tu ten tep.
        cot_khoa: cac cot khong duoc toan gia tri thieu.
        ma_hoa: bang ma cua tep.
        phan_cach: ky tu phan cach cot.
    """

    def __init__(
        self,
        ten: str,
        thu_muc: Path,
        mau_tep: str,
        cot: list[str],
        cac_nam: list[int],
        cot_khoa: list[str],
        ma_hoa: str = "utf-8",
        phan_cach: str = ",",
    ) -> None:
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
        """Tra ve so dong da doc tu tung tep CSV."""
        return dict(self._so_dong_theo_tep)

    def liet_ke_tep(self) -> dict[int, Path]:
        """Tim tep cua tung nam trong thu muc.

        Tra ve:
            Tu dien nam -> duong dan tep, sap theo nam.

        Ngoai le:
            LoiDuLieu: khi khong co thu muc, thieu tep hoac khong tim thay tep.
        """
        if not self._thu_muc.is_dir():
            raise LoiDuLieu(
                f"Khong tim thay thu muc du lieu {self._thu_muc}"
            )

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
                raise LoiDuLieu(
                    f"Bang {self.ten}: khong tim thay tep "
                    f"{', '.join(thieu)}"
                )

            return dict(sorted(tep_theo_nam.items()))

        khuon = re.compile(
            re.escape(self._mau_tep).replace(
                re.escape("{nam}"),
                r"(\d{4})",
            )
        )

        tep_theo_nam = {}

        for tep in self._thu_muc.glob(
            self._mau_tep.replace("{nam}", "*")
        ):
            khop = khuon.fullmatch(tep.name)

            if khop:
                tep_theo_nam[int(khop.group(1))] = tep

        if not tep_theo_nam:
            raise LoiDuLieu(
                f"Bang {self.ten}: khong co tep nao khop mau "
                f"{self._mau_tep} trong {self._thu_muc}"
            )

        return dict(sorted(tep_theo_nam.items()))

    def doc(self) -> pd.DataFrame:
        """Doc cac tep CSV, kiem tra cot va noi doc theo nam.

        Tra ve:
            Bang gom cac cot trong cau hinh, toan kieu chuoi.

        Ngoai le:
            ThieuCotError: khi mot tep thieu cot.
            LoiDuLieu: khi thieu tep, tep rong, sai ma hoa hoac loi doc tep.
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

                self.kiem_tra_cot(
                    tieu_de,
                    self._cot,
                    tep.name,
                )

                phan = pd.read_csv(
                    tep,
                    usecols=self._cot,
                    dtype=str,
                    keep_default_na=False,
                    sep=self._phan_cach,
                    encoding=self._ma_hoa,
                )[self._cot]

            except pd.errors.EmptyDataError as loi:
                raise LoiDuLieu(
                    f"Tep {tep.name}: khong co tieu de"
                ) from loi

            except UnicodeDecodeError as loi:
                raise LoiDuLieu(
                    f"Tep {tep.name}: khong doc duoc voi "
                    f"ma hoa {self._ma_hoa}"
                ) from loi

            except (OSError, pd.errors.ParserError) as loi:
                raise LoiDuLieu(
                    f"Khong doc duoc tep CSV {tep}: {loi}"
                ) from loi

            self.kiem_tra_bang(
                phan,
                self._cot_khoa,
                tep.name,
            )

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

        self._log.info(
            "Bang %s sau khi noi doc: %d dong",
            self.ten,
            len(bang),
        )

        return bang

    def __repr__(self) -> str:
        return (
            f"NguonCsvStats19(ten={self.ten!r}, "
            f"thu_muc={str(self._thu_muc)!r}, "
            f"mau_tep={self._mau_tep!r}, "
            f"so_cot={len(self._cot)})"
        )


class NguonBangTraMaExcel(NguonDuLieu):
    """Doc mot trang tinh cua bang tra ma Excel thanh bang dang dai.

    Tham so:
        ten: ten ngan cua nguon.
        tep: duong dan tep Excel.
        sheet: ten trang tinh.
        anh_xa_cot: ten cot that -> ten cot chuan.
        cot_loc: cot dung de loc dong.
        gia_tri_loc: cac gia tri duoc giu lai.
    """

    def __init__(
        self,
        ten: str,
        tep: Path,
        sheet: str,
        anh_xa_cot: dict[str, str],
        cot_loc: str,
        gia_tri_loc: list[str],
    ) -> None:
        super().__init__(ten)

        self._tep = Path(tep)
        self._sheet = sheet
        self._anh_xa_cot = dict(anh_xa_cot)
        self._cot_loc = cot_loc
        self._gia_tri_loc = [
            str(gia_tri) for gia_tri in gia_tri_loc
        ]

    @classmethod
    def tu_cau_hinh(
        cls,
        cau_hinh: CauHinh,
    ) -> list["NguonBangTraMaExcel"]:
        """Tao hai nguon cho trang ma va trang chuyen doi theo cau hinh."""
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
        """Doc trang tinh, doi ten cot va loc cac dong can dung."""
        if not self._tep.is_file():
            raise LoiDuLieu(
                f"Khong tim thay tep bang tra {self._tep}"
            )

        try:
            with pd.ExcelFile(self._tep) as sach:
                if self._sheet not in sach.sheet_names:
                    raise LoiDuLieu(
                        f"Tep {self._tep.name} khong co "
                        f"trang tinh {self._sheet}"
                    )

                bang = sach.parse(
                    sheet_name=self._sheet,
                    dtype=str,
                    keep_default_na=False,
                )

        except LoiDuLieu:
            raise

        except (OSError, ValueError, BadZipFile) as loi:
            raise LoiDuLieu(
                f"Khong doc duoc tep Excel {self._tep}"
            ) from loi

        ten_tep = f"{self._tep.name} [{self._sheet}]"

        if bang.empty and len(bang.columns) == 0:
            raise LoiDuLieu(
                f"Tep {ten_tep}: bang rong"
            )

        self.kiem_tra_cot(
            bang.columns.tolist(),
            list(self._anh_xa_cot),
            ten_tep,
        )

        bang = bang.rename(columns=self._anh_xa_cot)

        cot_can_giu = list(self._anh_xa_cot.values())
        bang = bang[cot_can_giu]

        for cot in bang.columns:
            bang[cot] = bang[cot].str.strip()

        dong_can_giu = bang[self._cot_loc].isin(
            self._gia_tri_loc
        )

        bang = bang[dong_can_giu].reset_index(drop=True)

        self.kiem_tra_bang(
            bang,
            [self._cot_loc],
            ten_tep,
        )

        self._log.info(
            "Doc %s: %d dong sau khi loc",
            ten_tep,
            len(bang),
        )

        return bang


class BoNapDuLieu:
    """Kiem tra va ghep bang nan nhan voi bang va cham.

    Bang nan nhan duoc dat ben trai, moi dong ket qua tuong ung
    voi mot truong hop thuong vong.

    Tham so:
        nguon_trai: nguon bang nan nhan.
        nguon_phai: nguon bang va cham.
        quy_tac: khoi "nap" trong cau hinh.
    """

    CAC_KHOA_BAT_BUOC = (
        "khoa_ghep",
        "cot_nam",
        "bang_trai",
        "kieu_ghep",
        "validate",
        "hau_to_trung_ten",
        "cot_bo_sau_ghep",
        "chinh_sach_mo_coi",
        "so_khoa_mo_coi_ghi_log",
        "cot_kiem_so_nan_nhan",
    )

    def __init__(
        self,
        nguon_trai: NguonDuLieu,
        nguon_phai: NguonDuLieu,
        quy_tac: dict,
    ) -> None:
        self._nguon_trai = nguon_trai
        self._nguon_phai = nguon_phai

        if not isinstance(quy_tac, dict):
            raise CauHinhError(
                "Khoi nap trong cau hinh phai la tu dien"
            )

        self._quy_tac = dict(quy_tac)

        self._kiem_tra_quy_tac()

        self._so_dong_vao: dict[str, int] = {}
        self._so_mo_coi = 0
        self._log = logging.getLogger(
            __name__ + ".BoNapDuLieu"
        )

    def _kiem_tra_quy_tac(self) -> None:
        """Kiem tra cac khoa va gia tri trong khoi nap."""
        thieu = [
            khoa
            for khoa in self.CAC_KHOA_BAT_BUOC
            if khoa not in self._quy_tac
        ]

        if thieu:
            raise CauHinhError(
                "Khoi nap thieu khoa: " + ", ".join(thieu)
            )

        for khoa in (
            "khoa_ghep",
            "cot_nam",
            "bang_trai",
            "kieu_ghep",
            "validate",
            "cot_kiem_so_nan_nhan",
        ):
            gia_tri = self._quy_tac[khoa]

            if not isinstance(gia_tri, str) or not gia_tri.strip():
                raise CauHinhError(
                    f"nap.{khoa} phai la chuoi khong rong"
                )

        if self._quy_tac["bang_trai"] != "nan_nhan":
            raise CauHinhError(
                "nap.bang_trai phai la 'nan_nhan' "
                "vi moi dong ket qua la mot thuong vong"
            )

        if self._quy_tac["kieu_ghep"] != "left":
            raise CauHinhError(
                "nap.kieu_ghep phai la 'left' "
                "de giu cac dong cua bang nan nhan"
            )

        if self._quy_tac["validate"] != "many_to_one":
            raise CauHinhError(
                "nap.validate phai la 'many_to_one'"
            )

        hau_to = self._quy_tac["hau_to_trung_ten"]

        if (
            not isinstance(hau_to, (list, tuple))
            or len(hau_to) != 2
            or not all(isinstance(x, str) for x in hau_to)
            or hau_to[0] == hau_to[1]
        ):
            raise CauHinhError(
                "nap.hau_to_trung_ten phai gom hai chuoi khac nhau"
            )

        cot_bo = self._quy_tac["cot_bo_sau_ghep"]

        if (
            not isinstance(cot_bo, list)
            or not all(isinstance(x, str) for x in cot_bo)
        ):
            raise CauHinhError(
                "nap.cot_bo_sau_ghep phai la danh sach chuoi"
            )

        chinh_sach = self._quy_tac["chinh_sach_mo_coi"]

        if chinh_sach not in ("bao_loi", "loai_va_ghi_log"):
            raise CauHinhError(
                "nap.chinh_sach_mo_coi chi nhan "
                "'bao_loi' hoac 'loai_va_ghi_log'"
            )

        so_khoa = self._quy_tac["so_khoa_mo_coi_ghi_log"]

        if (
            not isinstance(so_khoa, int)
            or isinstance(so_khoa, bool)
            or so_khoa < 0
        ):
            raise CauHinhError(
                "nap.so_khoa_mo_coi_ghi_log phai la so nguyen khong am"
            )

    @staticmethod
    def tao_nguon_csv(
        cau_hinh: CauHinh,
        ten_bang: str,
        thu_muc: Path,
    ) -> NguonCsvStats19:
        """Tao nguon CSV cho bang nan_nhan hoac va_cham."""
        try:
            duong_dan = cau_hinh.lay(
                f"nguon.{ten_bang}.duong_dan"
            )
            cot = cau_hinh.lay(
                f"nguon.{ten_bang}.cot"
            )
            cac_nam = cau_hinh.lay("nguon.cac_nam")
            ma_hoa = cau_hinh.lay("nguon.ma_hoa")
            phan_cach = cau_hinh.lay("nguon.phan_cach")
            khoa_ghep = cau_hinh.lay("nap.khoa_ghep")

        except CauHinhError:
            raise

        if not isinstance(duong_dan, str) or not duong_dan.strip():
            raise CauHinhError(
                f"nguon.{ten_bang}.duong_dan khong hop le"
            )

        if (
            not isinstance(cot, list)
            or not cot
            or not all(isinstance(x, str) for x in cot)
        ):
            raise CauHinhError(
                f"nguon.{ten_bang}.cot phai la danh sach chuoi"
            )

        if (
            not isinstance(cac_nam, list)
            or not all(
                isinstance(nam, int) and not isinstance(nam, bool)
                for nam in cac_nam
            )
        ):
            raise CauHinhError(
                "nguon.cac_nam phai la danh sach so nguyen"
            )

        if not isinstance(ma_hoa, str) or not ma_hoa:
            raise CauHinhError(
                "nguon.ma_hoa phai la chuoi khong rong"
            )

        if not isinstance(phan_cach, str) or len(phan_cach) != 1:
            raise CauHinhError(
                "nguon.phan_cach phai la mot ky tu"
            )

        if not isinstance(khoa_ghep, str) or khoa_ghep not in cot:
            raise CauHinhError(
                f"Cot khoa ghep {khoa_ghep!r} phai co trong "
                f"nguon.{ten_bang}.cot"
            )

        ten_tep = Path(duong_dan).name

        if "{nam}" not in ten_tep:
            raise CauHinhError(
                f"Duong dan cua bang {ten_bang} phai co '{{nam}}'"
            )

        return NguonCsvStats19(
            ten=ten_bang,
            thu_muc=thu_muc,
            mau_tep=ten_tep,
            cot=cot,
            cac_nam=cac_nam,
            cot_khoa=[khoa_ghep],
            ma_hoa=ma_hoa,
            phan_cach=phan_cach,
        )

    @classmethod
    def tu_cau_hinh(
        cls,
        cau_hinh: CauHinh,
        thu_muc: Path,
    ) -> "BoNapDuLieu":
        """Tao bo nap gom bang nan nhan va bang va cham."""
        bang_trai = cau_hinh.lay("nap.bang_trai")
        quy_tac = cau_hinh.lay("nap")

        if not isinstance(bang_trai, str):
            raise CauHinhError(
                "nap.bang_trai phai la chuoi"
            )

        if bang_trai != "nan_nhan":
            raise CauHinhError(
                "nap.bang_trai phai la 'nan_nhan'"
            )

        nguon_trai = cls.tao_nguon_csv(
            cau_hinh,
            "nan_nhan",
            thu_muc,
        )

        nguon_phai = cls.tao_nguon_csv(
            cau_hinh,
            "va_cham",
            thu_muc,
        )

        return cls(
            nguon_trai,
            nguon_phai,
            quy_tac,
        )

    @property
    def so_dong_vao(self) -> dict[str, int]:
        """Tra ve so dong cua hai bang truoc khi ghep."""
        return dict(self._so_dong_vao)

    @property
    def so_mo_coi(self) -> int:
        """Tra ve so dong bang trai khong tim thay khoa tuong ung."""
        return self._so_mo_coi

    def _kiem_tra_khoa(
        self,
        bang: pd.DataFrame,
        ten_bang: str,
    ) -> None:
        """Kiem tra khoa ghep khong bi thieu hoac rong."""
        khoa = self._quy_tac["khoa_ghep"]

        if khoa not in bang.columns:
            raise LoiDuLieu(
                f"Bang {ten_bang} thieu cot khoa {khoa}"
            )

        gia_tri = bang[khoa].astype("string").str.strip()

        thieu = gia_tri.isna() | gia_tri.eq("")

        if thieu.any():
            raise LoiDuLieu(
                f"Bang {ten_bang}: cot {khoa} co "
                f"{int(thieu.sum())} dong thieu khoa ghep"
            )

    def kiem_tra_nam(
        self,
        trai: pd.DataFrame,
        phai: pd.DataFrame,
    ) -> None:
        """Kiem tra hai bang co cung tap nam va khong co nam rong."""
        cot_nam = self._quy_tac["cot_nam"]

        if cot_nam not in trai.columns:
            raise LoiDuLieu(
                f"Bang {self._nguon_trai.ten} thieu cot {cot_nam}"
            )

        if cot_nam not in phai.columns:
            raise LoiDuLieu(
                f"Bang {self._nguon_phai.ten} thieu cot {cot_nam}"
            )

        nam_trai = trai[cot_nam].astype("string").str.strip()
        nam_phai = phai[cot_nam].astype("string").str.strip()

        if nam_trai.isna().any() or nam_trai.eq("").any():
            raise LoiDuLieu(
                f"Bang {self._nguon_trai.ten} co nam bi thieu"
            )

        if nam_phai.isna().any() or nam_phai.eq("").any():
            raise LoiDuLieu(
                f"Bang {self._nguon_phai.ten} co nam bi thieu"
            )

        tap_nam_trai = set(nam_trai)
        tap_nam_phai = set(nam_phai)

        if tap_nam_trai != tap_nam_phai:
            raise LoiDuLieu(
                f"Lech nam giua bang {self._nguon_trai.ten} "
                f"({sorted(tap_nam_trai)}) va bang "
                f"{self._nguon_phai.ten} ({sorted(tap_nam_phai)})"
            )

    def kiem_tra_khoa_duy_nhat(
        self,
        phai: pd.DataFrame,
    ) -> None:
        """Kiem tra khoa ghep cua bang phai la duy nhat."""
        khoa = self._quy_tac["khoa_ghep"]

        self._kiem_tra_khoa(
            phai,
            self._nguon_phai.ten,
        )

        cot_khoa = phai[khoa]
        la_trung = cot_khoa.duplicated(keep=False)
        trung = cot_khoa[la_trung]

        if not trung.empty:
            mau = ", ".join(
                str(x) for x in trung.unique()[:5]
            )

            raise LoiDuLieu(
                f"Bang {self._nguon_phai.ten}: cot {khoa} co "
                f"{trung.nunique()} gia tri trung lap "
                f"(vd {mau})"
            )

    def ghep(
        self,
        trai: pd.DataFrame,
        phai: pd.DataFrame,
    ) -> pd.DataFrame:
        """Ghep bang nan nhan voi bang va cham va xu ly dong mo coi."""
        khoa = self._quy_tac["khoa_ghep"]

        self._kiem_tra_khoa(
            trai,
            self._nguon_trai.ten,
        )

        self._kiem_tra_khoa(
            phai,
            self._nguon_phai.ten,
        )

        ket_qua = trai.merge(
            phai,
            on=khoa,
            how="left",
            validate="many_to_one",
            suffixes=tuple(
                self._quy_tac["hau_to_trung_ten"]
            ),
            indicator=True,
        )

        co_cap = ket_qua["_merge"].eq("both")
        mo_coi = ket_qua["_merge"].eq("left_only")

        self._so_mo_coi = int(mo_coi.sum())

        if self._so_mo_coi > 0:
            so_mau = self._quy_tac[
                "so_khoa_mo_coi_ghi_log"
            ]

            khoa_mau = (
                ket_qua.loc[mo_coi, khoa]
                .head(so_mau)
                .astype(str)
                .tolist()
            )

            if self._quy_tac["chinh_sach_mo_coi"] == "bao_loi":
                raise LoiDuLieu(
                    f"{self._so_mo_coi} dong bang "
                    f"{self._nguon_trai.ten} khong co "
                    f"{khoa} trong bang {self._nguon_phai.ten}. "
                    f"Vi du khoa: {', '.join(khoa_mau)}"
                )

            self._log.warning(
                "Loai %d dong mo coi, vi du khoa: %s",
                self._so_mo_coi,
                ", ".join(khoa_mau),
            )

        ket_qua = ket_qua.loc[co_cap].copy()

        ket_qua = ket_qua.drop(
            columns="_merge"
        ).reset_index(drop=True)

        self._log.info(
            "Ghep: trai %d dong, phai %d dong, "
            "ket qua %d dong, mo coi %d",
            len(trai),
            len(phai),
            len(ket_qua),
            self._so_mo_coi,
        )

        return ket_qua

    def ghi_log_kiem_tra(
        self,
        bang: pd.DataFrame,
    ) -> None:
        """Ghi canh bao ve nam lech va so nan nhan lech moi vu."""
        cot_nam = self._quy_tac["cot_nam"]
        hau_to_trai = self._quy_tac[
            "hau_to_trung_ten"
        ][0]

        cot_nam_trai = cot_nam + hau_to_trai

        if cot_nam_trai not in bang.columns:
            raise LoiDuLieu(
                f"Khong tim thay cot {cot_nam_trai} "
                "sau khi ghep de kiem tra nam"
            )

        if cot_nam not in bang.columns:
            raise LoiDuLieu(
                f"Khong tim thay cot {cot_nam} "
                "sau khi ghep de kiem tra nam"
            )

        nam_trai = (
            bang[cot_nam_trai]
            .astype("string")
            .str.strip()
        )

        nam_phai = (
            bang[cot_nam]
            .astype("string")
            .str.strip()
        )

        lech_nam = int(
            nam_trai.ne(nam_phai).sum()
        )

        khoa = self._quy_tac["khoa_ghep"]
        cot_so = self._quy_tac[
            "cot_kiem_so_nan_nhan"
        ]

        if cot_so not in bang.columns:
            raise LoiDuLieu(
                f"Khong tim thay cot kiem so {cot_so}"
            )

        so_dong_moi_vu = bang.groupby(
            khoa
        ).size()

        khai_bao = pd.to_numeric(
            bang[cot_so],
            errors="coerce",
        )

        if khai_bao.isna().any():
            raise LoiDuLieu(
                f"Cot {cot_so} co gia tri khong phai so "
                "hoac bi thieu"
            )

        if (
            (khai_bao <= 0).any()
            or (khai_bao % 1 != 0).any()
        ):
            raise LoiDuLieu(
                f"Cot {cot_so} phai chua so nguyen duong"
            )

        bang_kiem_tra = pd.DataFrame({
            "so_dong_thuc_te": so_dong_moi_vu,
            "so_dong_khai_bao": (
                khai_bao.groupby(bang[khoa]).first()
            ),
        })

        lech_so = int(
            (
                bang_kiem_tra["so_dong_thuc_te"]
                != bang_kiem_tra["so_dong_khai_bao"]
            ).sum()
        )

        thong_bao = (
            f"Kiem tra: {lech_nam} dong lech nam, "
            f"{lech_so} vu co so dong khac {cot_so}"
        )

        if lech_nam > 0 or lech_so > 0:
            self._log.warning(thong_bao)
        else:
            self._log.info(thong_bao)

    def nap(self) -> pd.DataFrame:
        """Doc hai nguon, kiem tra va ghep thanh bang thuong vong."""
        trai = self._nguon_trai.doc()
        phai = self._nguon_phai.doc()

        self._so_dong_vao = {
            self._nguon_trai.ten: len(trai),
            self._nguon_phai.ten: len(phai),
        }

        self.kiem_tra_nam(trai, phai)

        self._kiem_tra_khoa(
            trai,
            self._nguon_trai.ten,
        )

        self.kiem_tra_khoa_duy_nhat(phai)

        bang = self.ghep(trai, phai)

        self.ghi_log_kiem_tra(bang)

        cot_bo = self._quy_tac["cot_bo_sau_ghep"]

        cot_thieu = [
            cot for cot in cot_bo
            if cot not in bang.columns
        ]

        if cot_thieu:
            raise CauHinhError(
                "Cac cot can bo sau khi ghep khong ton tai: "
                + ", ".join(cot_thieu)
            )

        bang = bang.drop(columns=cot_bo)

        so_dong, so_cot = bang.shape

        self._log.info(
            "Ket thuc nap: vao %s, ra %d dong x %d cot, "
            "loai %d dong mo coi",
            self._so_dong_vao,
            so_dong,
            so_cot,
            self._so_mo_coi,
        )

        return bang

    def __repr__(self) -> str:
        return (
            f"BoNapDuLieu(trai={self._nguon_trai!r}, "
            f"phai={self._nguon_phai!r}, "
            f"chinh_sach_mo_coi="
            f"{self._quy_tac['chinh_sach_mo_coi']!r})"
        )


def nap_du_lieu(
    duong_dan: str | Path,
) -> pd.DataFrame:
    """Nap va ghep bang nan nhan voi bang va cham.

    Ten tep, nam, cot va quy tac ghep lay tu cau hinh dang dung.

    Tham so:
        duong_dan: thu muc chua cac tep CSV cua hai bang.

    Tra ve:
        Bang moi dong mot truong hop thuong vong.

    Ngoai le:
        LoiDuLieu: khi thieu tep, bang rong, lech nam,
            khoa trung hoac co dong mo coi theo chinh sach.
        CauHinhError: khi cau hinh khong hop le.
    """
    cau_hinh = CauHinh.mac_dinh()

    bo_nap = BoNapDuLieu.tu_cau_hinh(
        cau_hinh,
        Path(duong_dan),
    )

    return bo_nap.nap()