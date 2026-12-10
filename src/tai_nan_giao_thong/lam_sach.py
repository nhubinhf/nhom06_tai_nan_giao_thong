import logging

import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import BuocLamSach, CauHinhError, LoiDuLieu, ThieuCotError
from .nap import NguonBangTraMaExcel

def noi_danh_sach(cot: pd.Series) -> str:
    """Noi cac gia tri cua mot cot thanh mot chuoi da sap xep, vd "0,9,9".

    Tham so:
        cot: cac gia tri casualty_type cua mot vu.

    Tra ve:
        Chuoi cac gia tri, sap tang dan theo so, ngan cach bang dau phay.
    """
    cac_ma = sorted(int(ma) for ma in cot.dropna() if str(ma).strip() != "")
    return ",".join(str(ma) for ma in cac_ma)


class BoLoaiTrung(BuocLamSach):
    """Tim cac vu va cham bi nhap hai lan va bo ban sau.

    Hai vu la trung khi giong nhau o moi cot khoa, co du toa do va co cung
    danh sach casualty_type. Giu vu co collision_index nho hon.

    Tham so:
        quy_tac: khoi lam_sach.loai_trung cua cau hinh.
    """

    def __init__(self, quy_tac: dict) -> None:
        super().__init__("loai_trung")
        self._khoa = list(quy_tac["khoa"])
        self._cot_phai_co = list(quy_tac["cot_phai_co_gia_tri"])
        self._cot_xac_nhan = quy_tac["cot_xac_nhan"]

    def tim_vu_trung(self, bang: pd.DataFrame) -> list[str]:
        """Tim collision_index cua cac vu bi trung can bo.

        Tham so:
            bang: bang ghep, moi dong mot nan nhan.
            
        Tra ve:
            Danh sach collision_index can bo.
        """
        # Thu ve bang moi, moi vu mot dong
        cac_cot = ["collision_index"] + self._khoa
        bang_vu = bang[cac_cot].drop_duplicates(subset="collision_index")

        # Danh sach casualty_type cua tung vu
        danh_sach = bang.groupby("collision_index")[self._cot_xac_nhan].agg(noi_danh_sach)
        danh_sach = danh_sach.reset_index()                  # Chuyen Series thanh DataFrame 
        danh_sach.columns = ["collision_index", "danh_sach"]  # Dat lai ten cac cot
        bang_vu = bang_vu.merge(danh_sach, on="collision_index")

        # Chi xet vu co du cac cot toa do bat buoc
        for cot in self._cot_phai_co:
            mat_na_co = bang_vu[cot].notna()
            mat_na_rong = bang_vu[cot].astype(str).str.strip() != ""
            mat_na_co = mat_na_co & mat_na_rong
            bang_vu = bang_vu[mat_na_co]

        # Sap theo collision_index de vu nho hon dung truoc va se loai bo cac vu dung sau neu co
        bang_vu = bang_vu.sort_values("collision_index")
        mat_na_trung = bang_vu.duplicated(subset=self._khoa + ["danh_sach"], keep="first")
        return bang_vu[mat_na_trung]["collision_index"].tolist()

    def ap_dung(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Bo moi dong nan nhan thuoc cac vu trung.

        Tham so:
            bang: bang ghep (khong bi sua).
            
        Tra ve:
            Bang moi da bo cac dong trung.
        """
        cac_vu_bo = self.tim_vu_trung(bang)
        mat_na_bo = bang["collision_index"].isin(cac_vu_bo)
        ket_qua = bang[~mat_na_bo].reset_index(drop=True)  # ~ la phu dinh

        so_dong_bo = len(bang) - len(ket_qua)
        self._thong_ke = {"ban_ghi_trung": so_dong_bo}
        self._log.info(f"Loai trung: bo {len(cac_vu_bo)} vu ({so_dong_bo} dong nan nhan), "
                       f"vi du: {cac_vu_bo[:5]}")
        return ket_qua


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
class BoChuanHoaDanhMuc(BuocLamSach):
    """Sua ma sai, gan nhan chu cho cot ma va gom casualty_type thanh nhom nguoi.

    Tham so:
        bang_tra: doi tuong BangTraMa (quan he chua).
        quy_tac: khoi lam_sach cua cau hinh.
    Ngoai le:
        CauHinhError: khi khoi lam_sach thieu khoa bat buoc
    """

    def __init__(self, bang_tra: BangTraMa, quy_tac: dict) -> None:
        super().__init__("chuan_hoa_danh_muc")
        cac_khoa = ("sua_ma", "nhom_nguoi", "nhom_chua_phan_loai", "cot_nhan")
        for khoa in cac_khoa:
            if khoa not in quy_tac:
                raise CauHinhError(f"Thieu khoa lam_sach.{khoa}")
        self._bang_tra = bang_tra
        self._sua_ma = list(quy_tac["sua_ma"])
        khoa_sua_ma = (
            "truong", "cot_tham_chieu", "khi_ma_hien_tai",
            "khi_ma_tham_chieu", "doi_thanh",
        )
        for i, quy_tac_sua in enumerate(self._sua_ma):
            for khoa in khoa_sua_ma:
                if khoa not in quy_tac_sua:
                    raise CauHinhError(f"Thieu khoa lam_sach.sua_ma[{i}].{khoa}")
        self._nhom_nguoi = dict(quy_tac["nhom_nguoi"])
        self._nhom_chua_phan_loai = quy_tac["nhom_chua_phan_loai"]
        self._cot_nhan = dict(quy_tac["cot_nhan"])

    def sua_ma(self, bang: pd.DataFrame) -> int:
        """Sua ma theo khoi sua_ma, vd junction_detail -1 thanh 99 khi ma cu la 99.

        Tham so:
            bang: bang dang xu ly (bi sua truc tiep, la ban sao trong ap_dung).
        Tra ve:
            So o da doi ma.
        """
        tong_so_o = 0
        for quy_tac in self._sua_ma:
            truong = quy_tac["truong"]
            mat_na_hien_tai = bang[truong] == quy_tac["khi_ma_hien_tai"]
            mat_na_tham_chieu = bang[quy_tac["cot_tham_chieu"]] == quy_tac["khi_ma_tham_chieu"]
            mat_na = mat_na_hien_tai & mat_na_tham_chieu

            bang.loc[mat_na, truong] = quy_tac["doi_thanh"]  # ghi dung cho can (Bai 13)
            so_o = int(mat_na.sum())
            tong_so_o = tong_so_o + so_o
            self._log.info(f"Sua ma {truong}: {so_o} o tu {quy_tac['khi_ma_hien_tai']} "
                           f"thanh {quy_tac['doi_thanh']}")
        return tong_so_o

    def gan_nhan(self, bang: pd.DataFrame) -> None:
        """Tao cot nhan chu tu cot ma, vd road_type -> loai_duong.

        Tham so:
            bang: bang dang xu ly (them cot truc tiep).
        Tra ve:
            None.
        Ngoai le:
            LoiDuLieu: khi bang tra khong co truong can gan nhan
        """
        for cot_ma, cot_nhan in self._cot_nhan.items():
            tu_dien = self._bang_tra.tu_dien_nhan(cot_ma)
            bang[cot_nhan] = bang[cot_ma].map(tu_dien)

            so_khong_co_nhan = int(bang[cot_nhan].isna().sum())
            if so_khong_co_nhan > 0:
                self._log.warning(f"{cot_ma}: {so_khong_co_nhan} o co ma khong co trong bang tra")
    def gom_nhom_nguoi(self, bang: pd.DataFrame) -> None:
        """Gom casualty_type thanh cot nhom_nguoi theo khoi nhom_nguoi.

        Tham so:
            bang: bang dang xu ly (them cot truc tiep).
        Tra ve:
            None.
        """
        # Dao tu dien: {"Xe dap": ["1"]} -> {"1": "Xe dap"}
        ma_sang_nhom = {}
        for ten_nhom, cac_ma in self._nhom_nguoi.items():
            for ma in cac_ma:
                ma_sang_nhom[ma] = ten_nhom

        bang["nhom_nguoi"] = bang["casualty_type"].map(ma_sang_nhom)

        # Ma la = ma co trong du lieu nhung khong co trong bang tra (Bai 16: tru hai tap)
        cac_ma_la = set(bang["casualty_type"].dropna()) - set(ma_sang_nhom)
        if cac_ma_la:
            mat_na_la = bang["casualty_type"].isin(cac_ma_la)
            bang.loc[mat_na_la, "nhom_nguoi"] = self._nhom_chua_phan_loai
            self._log.warning(f"{int(mat_na_la.sum())} dong co casualty_type la "
                              f"{sorted(cac_ma_la)}, xep vao '{self._nhom_chua_phan_loai}'")

    def ap_dung(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Sua ma, gan nhan va gom nhom nguoi.

        Tham so:
            bang: bang sau buoc loai trung (khong bi sua).
        Tra ve:
            Bang moi co them cot loai_duong, loai_nut_giao, nhom_nguoi.
        Ngoai le:
            LoiDuLieu: khi bang tra khong co truong can gan nhan.
        """
        ket_qua = bang.copy()
        so_o_doi_ma = self.sua_ma(ket_qua)
        self.gan_nhan(ket_qua)
        self.gom_nhom_nguoi(ket_qua)

        self._thong_ke = {"danh_muc_chuan_hoa": so_o_doi_ma}
        self._log.info(f"Chuan hoa danh muc: doi {so_o_doi_ma} o, "
                       f"bang tra dang dung: {self._bang_tra!r}")
        return ket_qua

