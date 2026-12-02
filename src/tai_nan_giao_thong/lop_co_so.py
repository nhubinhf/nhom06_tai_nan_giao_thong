"""
Lop truu tuong va lop dung chung cua chuong trinh.
Module gom 3 ngoai le rieng cua chuong trinh va giao dien chung.
NguonDuLieu la khuon chung cho moi loai nguon du lieu (CSV, Json, Excel,...).
"""
import logging
from abc import ABC, abstractmethod

import pandas as pd

class LoiDuLieu(Exception):
    """Goc cua moi ngoai le do chuong trinh chu dong phat ra."""

class ThieuCotError(LoiDuLieu):
    """Bang hoac tep thieu cot bat buoc."""

    def __init__(self, tep: str, cot: list[str]) -> None:
        """Khoi tao ngoai le ThieuCotError.

        Tham so:
            tep: ten tep (hoac ten bang) bi thieu cot.
            cot: danh sach ten cot bi thieu.
        """
        super().__init__(f"Tep {tep} thieu cot: {', '.join(cot)}")
        self.tep = tep
        self.cot = cot

class CauHinhError(LoiDuLieu):
    """Tep cau hinh thieu khoa hoac co gia tri sai."""

class NguonDuLieu(ABC):
    """Giao dien nap chung cho moi loai nguon du lieu.
    Moi lop con doc mot loai nguon (CSV, Excel...) va tra ve mot bang.
    """

    def __init__(self, ten:str) -> None:
        """Khoi tao nguon du lieu.

        Tham so:
            ten: ten ngan cua nguon du lieu, dung trong nhat ky va thong bao loi.
        """
        self._ten = ten
        self._log = logging.getLogger(f"{type(self).__module__}.{type(self).__name__}")

    @property
    def ten(self) -> str:
        """Tra ve ten ngan cua nguon du lieu."""
        return self._ten

    @abstractmethod
    def doc(self) -> pd.DataFrame:
        """Doc nguon du lieu va tra ve mot bang.

        Tra ve:
            Bang du lieu cua nguon.
        Ngoai le:
            LoiDuLieu: khi khong doc duoc nguon.
        """

    def kiem_tra_cot(self, cot_co: list[str], cot_can: list[str], tep: str) -> None:
        """Kiem tra bang co day du cac cot bat buoc hay khong.

        Tham so:
            cot_co: danh sach ten cot hien co.
            cot_can: danh sach ten cot bat buoc.
            tep: ten tep hoac tbang can kiem tra.
        Ngoai le:
            ThieuCotError: khi thieu it nhat mot cot.
        """
        thieu = [cot for cot in cot_can if cot not in cot_co]
        if thieu:
            raise ThieuCotError(tep, thieu)

    def kiem_tra_bang(self, bang: pd.DataFrame, cot_khoa: list[str], tep: str) -> None:
        """Kiem tra bang khong rong va cot khoa khong toan gia tri thieu.

        Tham so:
            bang: bang du lieu can kiem tra.
            cot_khoa: danh sach cot khong duoc thieu toan bo.
            tep: ten tep hoac bang can kiem tra.
        Ngoai le:
            LoiDuLieu: khi bang rong hoac cot khoa toan gia tri thieu.
        """
        if bang.empty:
            raise LoiDuLieu(f"Tep {tep} khong co dong du lieu nao (bang rong)")

        for cot in cot_khoa:
            gia_tri = bang[cot].astype("string").str.strip()
            if (gia_tri.isna() | (gia_tri == "")).all():
                raise LoiDuLieu(f"Tep {tep}: cot {cot} toan gia tri thieu")

    def __repr__(self) -> str:
        """Tra ve bieu dien chuoi cua doi tuong."""
        return f"{type(self).__name__}(ten={self._ten!r})"