"""Lop truu tuong va lop dung chung cua chuong trinh.

Module gom ba ngoai le rieng cua chuong trinh va giao dien chung
NguonDuLieu cho moi loai nguon du lieu.
"""

import logging
from abc import ABC, abstractmethod
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


# =====================================================================
# Nguoi phu trach: Lam Kha Ngan
# Noi dung: ba ngoai le LoiDuLieu, ThieuCotError, CauHinhError
# =====================================================================
class LoiDuLieu(Exception):
    """Goc cua moi ngoai le do chuong trinh chu dong phat ra."""


class ThieuCotError(LoiDuLieu):
    """Bang hoac tep thieu cot bat buoc.

    Tham so:
        tep: ten tep (hoac ten bang) bi thieu cot.
        cot: danh sach ten cot bi thieu.
    """

    def __init__(self, tep: str, cot: list[str]) -> None:
        super().__init__(f"Tep {tep} thieu cot: {', '.join(cot)}")
        self.tep = tep
        self.cot = cot


class CauHinhError(LoiDuLieu):
    """Tep cau hinh thieu khoa hoac co gia tri sai."""


# =====================================================================
# Nguoi phu trach: Lam Kha Ngan
# Noi dung: lop truu tuong NguonDuLieu, cha cua cac nguon du lieu
# =====================================================================
class NguonDuLieu(ABC):
    """Giao dien nap chung cho moi loai nguon du lieu.

    Moi lop con doc mot loai nguon (CSV, Excel...) va tra ve mot bang.

    Tham so:
        ten: ten ngan cua nguon, dung trong nhat ky va thong bao loi.
    """

    def __init__(self, ten: str) -> None:
        self._ten = ten
        self._log = logging.getLogger(f"{type(self).__module__}.{type(self).__name__}")

    @property
    def ten(self) -> str:
        """Ten ngan cua nguon.

        Tra ve:
            Chuoi ten nguon.
        """
        return self._ten

    @abstractmethod
    def doc(self) -> pd.DataFrame:
        """Doc nguon va tra ve mot bang.

        Tra ve:
            Bang du lieu cua nguon.

        Ngoai le:
            LoiDuLieu: khi khong doc duoc nguon.
        """

    def kiem_tra_cot(self, cot_co: list[str], cot_can: list[str], tep: str) -> None:
        """Kiem tra bang co day du cac cot bat buoc hay khong.

        Tham so:
            cot_co: danh sach ten cot co trong bang.
            cot_can: danh sach ten cot bat buoc.
            tep: ten tep hoac bang can kiem tra.

        Tra ve:
            None.

        Ngoai le:
            ThieuCotError: khi thieu it nhat mot cot.
        """
        thieu = [cot for cot in cot_can if cot not in cot_co]
        if thieu:
            raise ThieuCotError(tep, thieu)

    def kiem_tra_bang(self, bang: pd.DataFrame, cot_khoa: list[str], tep: str) -> None:
        """Kiem tra bang hop le, khong rong va cac cot khoa khong toan gia tri thieu.

        Ham co goi kiem_tra_cot de dam bao cot bat buoc ton tai truoc khi truy cap du lieu.

        Tham so:
            bang: bang du lieu vua doc (cac o thieu la chuoi rong hoac NA).
            cot_khoa: danh sach cot khong duoc thieu toan bo.
            tep: ten tep hoac bang can kiem tra.

        Tra ve:
            None.

        Ngoai le:
            LoiDuLieu: khi du lieu dau vao khong phai pandas DataFrame,
                bang rong, hoac mot cot khoa toan gia tri thieu.
            ThieuCotError: khi bang thieu it nhat mot cot khoa.
        """
        if not isinstance(bang, pd.DataFrame):
            raise LoiDuLieu(f"Tep {tep}: du lieu dau vao khong phai pandas DataFrame")
        if bang.empty:
            raise LoiDuLieu(f"Tep {tep} khong co dong du lieu nao (bang rong)")
        self.kiem_tra_cot(bang.columns.tolist(), cot_khoa, tep)
        for cot in cot_khoa:
            gia_tri = bang[cot].astype("string").str.strip()
            if (gia_tri.isna() | (gia_tri == "")).all():
                raise LoiDuLieu(f"Tep {tep}: cot {cot} toan gia tri thieu")

    def __repr__(self) -> str:
        return f"{type(self).__name__}(ten={self._ten!r})"


# =====================================================================
# Nguoi phu trach: Lam Kha Ngan
# Noi dung: lop truu tuong BuocLamSach, cha cua cac buoc lam sach
# =====================================================================
class BuocLamSach(ABC):
    """Khuon chung cho moi buoc lam sach (loai trung, chuan hoa danh muc,...).

    Moi lop con lam 1 viec, nhan vao 1 bang va tra ve 1 bang moi, dong thoi
    dem so o va so dong da xu ly.

    Tham so:
        ten: ten ngan cua buoc, dung trong nhat ky.
    """

    def __init__(self, ten: str) -> None:
        self._ten = ten
        self._thong_ke: dict[str, int] = {}
        self._log = logging.getLogger(f"{type(self).__module__}.{type(self).__name__}")

    @property
    def ten(self) -> str:
        """Ten cua buoc lam sach.

        Tra ve:
            Chuoi ten buoc.
        """
        return self._ten

    def thong_ke(self) -> dict[str, int]:
        """So o hoac so dong da xu ly trong lan chay gan nhat.

        Tra ve:
            Ban sao cua tu dien thong ke.
        """
        return dict(self._thong_ke)

    @abstractmethod
    def ap_dung(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Ap dung buoc lam sach len 1 bang.

        Day la phuong thuc truu tuong, cac lop con se dinh nghia cach xu ly cu the.

        Tham so:
            bang: bang dau vao.

        Tra ve:
            Bang moi da xu ly (ban sao).

        Ngoai le:
            LoiDuLieu: khi bang do khong the xu ly duoc.
        """

    def __repr__(self) -> str:
        return f"{type(self).__name__} (ten = {self._ten!r})"


# =====================================================================
# Nguoi phu trach: Lam Kha Ngan
# Noi dung: lop truu tuong BieuDo, cha cua cac bieu do
# =====================================================================
class BieuDo(ABC):
    """Khuon chung cho moi bieu do: tao hinh, goi ve, luu png, dong hinh.

    Lop con ke thua va cai dat phuong thuc ve() de xac dinh cach
    the hien du lieu. Quy trinh tao hinh, luu tep va dong hinh
    duoc xu ly thong nhat tai lop co so.

    Tham so:
        ten_tep: ten tep png.
        dpi: do phan giai khi luu (de bai: tu 150 tro len).
        kich_thuoc: [rong, cao] cua hinh, don vi inch.
        mau: bang mau (khoi bieu_do.mau cua cau hinh). None = giu mau mac dinh
            cua matplotlib (h1 dung cach nay).
    """

    # Ma bang ket qua duoc su dung boi tung loai bieu do.
    BANG_CAN = ""

    def __init__(self, ten_tep: str, dpi: int, kich_thuoc: list[float],
                 mau: dict | None = None) -> None:

        if isinstance(dpi, bool) or not isinstance(dpi, int) or dpi < 150:
            raise LoiDuLieu("DPI phai la so nguyen tu 150 tro len")

        self._ten_tep = ten_tep
        self._dpi = dpi
        self._kich_thuoc = (kich_thuoc[0], kich_thuoc[1])
        self._mau = mau
        self._log = logging.getLogger(f"{type(self).__module__}.{type(self).__name__}")

    @property
    def ten_tep(self) -> str:
        """Ten tep png cua bieu do.

        Tra ve:
            Chuoi ten tep.
        """
        return self._ten_tep

    @abstractmethod
    def ve(self, ax: plt.Axes, du_lieu: pd.DataFrame) -> None:
        """Ve bieu do len mot o ve (Axes) duoc cho.

        Tham so:
            ax: vung ve, do phuong thuc luu tao ra.
            du_lieu: bang DataFrame chua du lieu can de ve.

        Tra ve:
            None.
        """

    def luu(self, du_lieu: pd.DataFrame, thu_muc_ra: str | Path) -> Path:
        """Tao va luu bieu do thanh tep PNG.

        Tham so:
            du_lieu: bang ket qua dung de ve.
            thu_muc_ra: thu muc luu tep PNG.

        Tra ve:
            Duong dan tep PNG vua luu.

        Ngoai le:
            LoiDuLieu: khi bang du lieu rong.
        """
        if du_lieu.empty:
            raise LoiDuLieu(f"Khong ve duoc {self._ten_tep}: bang du lieu rong")

        plt.switch_backend("Agg")  # chi luu ra tep, khong mo cua so
        with plt.rc_context(self.tao_kieu()):
            fig, ax = plt.subplots(figsize=self._kich_thuoc)
            try:
                self.ve(ax, du_lieu)        # lop con ve len o ve ax
                fig.tight_layout()          # noi khoang cach cho nhan khoi bi cat

                thu_muc = Path(thu_muc_ra)
                thu_muc.mkdir(parents=True, exist_ok=True)
                tep = thu_muc / self._ten_tep
                fig.savefig(tep, dpi=self._dpi)

            finally:
                plt.close(fig)              # ve loi giua chung van dong hinh

        self._log.info(f"Luu bieu do {tep.name} ({self._dpi} dpi)")
        return tep

    def tao_kieu(self) -> dict:
        """Doi bang mau thanh cac thiet lap kieu cua matplotlib.

        Tra ve:
            Tu dien thiet lap (rong neu khong co bang mau).
        """
        if self._mau is None:
            return {}       # Giu nguyen rcParams mac dinh khi chua cau hinh bang mau.
        return {
            "font.family": "serif",              # phong chu co chan
            "figure.facecolor": self._mau["nen"],    # nen cua toan bo figure
            "axes.facecolor": self._mau["nen"],      # nen o ve
            "savefig.facecolor": self._mau["nen"],   # nen khi xuat anh
            "text.color": self._mau["chu"],          # mau chu, tieu de
            "axes.labelcolor": self._mau["chu"],     # mau ten truc
            "axes.edgecolor": self._mau["truc"],     # mau vien truc
            "xtick.color": self._mau["truc"],        # mau vach chia truc x
            "ytick.color": self._mau["chu"],         # mau chu truc y (ten nhom)
            "axes.spines.top": False,            # an khung vien tren
            "axes.spines.right": False,          # an khung vien phai
        }

    def __repr__(self) -> str:
        return f"{type(self).__name__}(ten_tep={self._ten_tep!r})"
