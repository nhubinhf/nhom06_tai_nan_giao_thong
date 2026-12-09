import logging

import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import BuocLamSach, CauHinhError, LoiDuLieu, ThieuCotError
from .nap import NguonBangTraMaExcel
class BangTraMa:
    """Tra ma so sang nhan chu theo bang tra ma DfT (data guide).

    Tham so:
        bang: bang tu NguonBangTraMaExcel, co cac cot bang, truong, ma, nhan.
        bo_nhan: cac nhan sai can bo, moi muc co truong, ma, nhan_chua.
        bo_sung: cac ma thieu trong bang, moi muc co bang, truong, ma, nhan.
    """

    def __init__(self, bang: pd.DataFrame, bo_nhan: list[dict], bo_sung: list[dict]) -> None:
        self._log = logging.getLogger(f"{__name__}.{type(self).__name__}")
        bang = bang.copy()

        # Bo cac nhan sai (vd ma 23 co hai nhan, bo nhan "Personal Powered Transporter")
        for muc in bo_nhan:
            mat_na_bo = ((bang["truong"] == muc["truong"])
                         & (bang["ma"] == str(muc["ma"]))
                         & (bang["nhan"].str.contains(muc["nhan_chua"], na=False,
                                                      regex=False)))
            so_bo = int(mat_na_bo.sum())
            bang = bang[~mat_na_bo]  # giu cac dong KHONG khop mat na
            self._log.info(f"Bo {so_bo} nhan sai: {muc['truong']} ma {muc['ma']}")

        # Bo sung cac ma ma bang tra chua co (vd ma 33 cua casualty_type)
        ma_da_co = set()
        for ten_bang, truong, ma in zip(bang["bang"], bang["truong"], bang["ma"]):
            khoa = (ten_bang, truong, ma)
            ma_da_co.add(khoa)

        cac_dong_moi = []
        for muc in bo_sung:
            ten_bang = muc["bang"]
            truong = muc["truong"]
            ma = str(muc["ma"])
            khoa = (ten_bang, truong, ma)
             
            if khoa not in ma_da_co:
                dong = {"bang": ten_bang, "truong": truong, "ma": ma, "nhan": muc["nhan"]}
                cac_dong_moi.append(dong)
                ma_da_co.add(khoa)

        if cac_dong_moi:
            bang = pd.concat([bang, pd.DataFrame(cac_dong_moi)], ignore_index=True)
            self._log.info(f"Bo sung {len(cac_dong_moi)} ma vao bang tra")

        self._bang = bang.reset_index(drop=True)

    @classmethod
    def tu_cau_hinh(cls, cau_hinh: CauHinh) -> "BangTraMa":
        """Doc trang ma cua data guide va sua theo khoi lam_sach.va_bang_tra.

        Tham so:
            cau_hinh: cau hinh dang dung.
        Tra ve:
            Doi tuong BangTraMa.
        Ngoai le:
            CauHinhError: khi cau hinh thieu khoa.
            LoiDuLieu: khi khong doc duoc tep Excel.
        """
        cac_nguon = NguonBangTraMaExcel.tu_cau_hinh(cau_hinh)
        nguon_trang_ma = cac_nguon[0]  # [0] la trang ma, [1] la trang chuyen doi
        bang = nguon_trang_ma.doc()

        va_bang_tra = cau_hinh.lay("lam_sach.va_bang_tra")
        if not isinstance(va_bang_tra, dict):
            raise CauHinhError("Khoi lam_sach.va_bang_tra phai la tu dien")
        bo_nhan = cau_hinh.lay("lam_sach.va_bang_tra.bo_nhan")
        bo_sung = cau_hinh.lay("lam_sach.va_bang_tra.bo_sung")
        return cls(bang, bo_nhan, bo_sung)

    def tu_dien_nhan(self, truong: str) -> dict[str, str]:
        """Lay tu dien ma -> nhan cua mot truong.

        Tham so:
            truong: ten truong, vd "road_type".
        Tra ve:
            Tu dien, vd {"1": "Roundabout", "2": "One way street", ...}.
        Ngoai le:
            LoiDuLieu: khi bang tra khong co truong nay.
        """
        mat_na = self._bang["truong"] == truong
        cac_dong = self._bang[mat_na]
        if cac_dong.empty:
            raise LoiDuLieu(f"Bang tra ma khong co truong {truong}")

        ket_qua = {}
        for ma, nhan in zip(cac_dong["ma"], cac_dong["nhan"]):
            ket_qua[ma] = nhan
        return ket_qua

    def __len__(self) -> int:
        """So dong (so cap truong - ma) trong bang tra."""
        return len(self._bang)

    def __repr__(self) -> str:
        """Tra ve bieu dien chuoi cua doi tuong."""
        return f"BangTraMa(so_ma={len(self)})"
