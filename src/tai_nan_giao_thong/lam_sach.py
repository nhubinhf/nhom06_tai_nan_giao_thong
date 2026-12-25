"""Bon buoc lam sach du lieu va lop chay lan luot cac buoc."""

import logging

import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import BuocLamSach, CauHinhError, LoiDuLieu, ThieuCotError
from .nap import NguonBangTraMaExcel


# =====================================================================
# Nguoi phu trach: Lam Kha Ngan
# Noi dung: ham noi_danh_sach va lop BoLoaiTrung, bo vu bi trung
# =====================================================================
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


# =====================================================================
# Nguoi phu trach: Le Hoang Chi Mai
# Noi dung: lop BangTraMa va BoChuanHoaDanhMuc, doi ma thanh nhan
# =====================================================================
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
        CauHinhError: khi khoi lam_sach thieu khoa bat buoc.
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

            bang.loc[mat_na, truong] = quy_tac["doi_thanh"]  # chi ghi vao o khop mat na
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
            LoiDuLieu: khi bang tra khong co truong can gan nhan.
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

        # Ma la = ma co trong du lieu nhung khong co trong bang tra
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


# =====================================================================
# Nguoi phu trach: Pham Khanh An
# Noi dung: ham kiem_tra_cot_can,
#           lop BoXuLyGiaTriThieu va BoChuyenKieuThoiGian
# =====================================================================
def kiem_tra_cot_can(bang: pd.DataFrame, cot_can: list[str], ten_buoc: str) -> None:
    """Bao loi ro rang khi bang thieu cot ma khau 3 hoac khau 4 can dung.

    Tham so:
        bang: bang dau vao cua buoc.
        cot_can: cac cot buoc do se doc.
        ten_buoc: ten buoc, dung trong thong bao loi.

    Tra ve:
        None.

    Ngoai le:
        ThieuCotError: khi thieu it nhat mot cot.
    """
    thieu = [cot for cot in dict.fromkeys(cot_can) if cot not in bang.columns]
    if thieu:
        raise ThieuCotError(f"bang dau vao buoc {ten_buoc}", thieu)


class BoXuLyGiaTriThieu(BuocLamSach):
    """Doi o rong va cac ma thieu thanh gia tri thieu, roi dem so o thieu.

    Khong bo dong nao: o thieu chi duoc dem va ghi nhat ky.

    Tham so:
        quy_tac: khoi lam_sach cua cau hinh.
    """

    def __init__(self, quy_tac: dict) -> None:
        super().__init__("gia_tri_thieu")
        self._ma_thieu = dict(quy_tac["ma_thieu"])
        self._cot_ma = list(quy_tac["cot_ma"])
        self._cot_nhan = dict(quy_tac["cot_nhan"])
        self._cot_dem_thieu = list(quy_tac["thong_ke"]["gia_tri_thieu"])

    @staticmethod
    def _mat_na_o_rong(cot: pd.Series) -> pd.Series:
        """Nhan dien ca chuoi rong va chuoi chi chua khoang trang."""
        return cot.astype("string").str.strip().eq("").fillna(False)

    @staticmethod
    def _gia_tri_da_chuan_hoa(cot: pd.Series) -> pd.Series:
        """Tao day chuoi da cat khoang trang de doi chieu ma thieu."""
        return cot.astype("string").str.strip()

    def doi_ma_thieu(self, bang: pd.DataFrame) -> None:
        """Doi o rong, ma -1 va ma thieu rieng (vd road_type 9) thanh pd.NA.

        Tham so:
            bang: bang dang xu ly (bi sua truc tiep).

        Tra ve:
            None.
        """
        # O rong/chi co khoang trang o moi cot deu duoc xem la thieu.
        if self._ma_thieu["o_rong_la_thieu"]:
            for cot in bang.columns:
                bang.loc[self._mat_na_o_rong(bang[cot]), cot] = pd.NA

        # Ma chung chi ap dung cho cac cot ma duoc khai bao trong cau hinh.
        cac_ma_chung = [str(ma).strip() for ma in self._ma_thieu["moi_cot_ma"]]
        for cot in self._cot_ma:
            mat_na = self._gia_tri_da_chuan_hoa(bang[cot]).isin(cac_ma_chung)
            bang.loc[mat_na, cot] = pd.NA

        # Ma thieu rieng cua tung cot, vi du road_type = 9.
        for cot, cac_ma in self._ma_thieu["rieng"].items():
            cac_ma_chuan = [str(ma).strip() for ma in cac_ma]
            mat_na = self._gia_tri_da_chuan_hoa(bang[cot]).isin(cac_ma_chuan)
            bang.loc[mat_na, cot] = pd.NA

        # Cac cot nhan duoc tao tu cot ma phai thieu theo cot ma tuong ung.
        for cot_ma, cot_nhan in self._cot_nhan.items():
            mat_na = bang[cot_ma].isna()
            bang.loc[mat_na, cot_nhan] = pd.NA

    def dem_o_thieu(self, bang: pd.DataFrame) -> int:
        """Dem tong so o thieu trong cac cot duoc cau hinh thong ke.

        Tham so:
            bang: bang da doi ma thieu.

        Tra ve:
            Tong so o thieu.
        """
        tong = 0
        for cot in self._cot_dem_thieu:
            so_o = int(bang[cot].isna().sum())
            tong += so_o
            self._log.info(f"Cot {cot}: {so_o} o thieu (giu dong, chi dem)")
        return tong

    def ap_dung(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Doi ma thieu thanh pd.NA va dem o thieu, khong xoa dong.

        Tham so:
            bang: bang sau buoc chuan hoa danh muc (khong bi sua).

        Tra ve:
            Bang moi co so dong bang bang dau vao.

        Ngoai le:
            ThieuCotError: khi thieu cot can xu ly.
        """
        cot_can = (
            self._cot_ma
            + list(self._ma_thieu["rieng"])
            + list(self._cot_nhan)
            + list(self._cot_nhan.values())
            + self._cot_dem_thieu
        )
        kiem_tra_cot_can(bang, cot_can, self.ten)

        ket_qua = bang.copy()
        self.doi_ma_thieu(ket_qua)
        so_o_thieu = self.dem_o_thieu(ket_qua)

        self._thong_ke = {"gia_tri_thieu": so_o_thieu}
        self._log.info(
            f"Gia tri thieu: {so_o_thieu} o, giu nguyen {len(ket_qua)} dong"
        )
        return ket_qua


class BoChuyenKieuThoiGian(BuocLamSach):
    """Doc ngay gio, tao cot gio trong tuan, doi kieu cot va kiem tra cheo.

    Khong bo dong nao: o sai kieu chi duoc dem va ghi nhat ky.

    Tham so:
        quy_tac: khoi lam_sach cua cau hinh.

    Ngoai le:
        CauHinhError: khi thong_ke.kieu_sai co cot ngoai date, time.
    """

    def __init__(self, quy_tac: dict) -> None:
        super().__init__("kieu_va_thoi_gian")
        self._dinh_dang_ngay = quy_tac["dinh_dang_ngay"]
        self._dinh_dang_gio = quy_tac["dinh_dang_gio"]
        self._kieu_cot = dict(quy_tac["kieu_cot"])
        self._kiem_tra = dict(quy_tac["kiem_tra"])
        self._cot_dem_kieu_sai = list(quy_tac["thong_ke"]["kieu_sai"])

        cot_la = [c for c in self._cot_dem_kieu_sai if c not in ("date", "time")]
        if cot_la:
            raise CauHinhError(
                "lam_sach.thong_ke.kieu_sai chi ho tro cac cot date va time; "
                f"khong hop le: {cot_la}"
            )

    def doi_ngay_gio(self, bang: pd.DataFrame) -> int:
        """Chuyen date/time va tao ngay, thu, gio, o_gio_tuan.

        O rong va o thieu khong tinh la kieu sai. Gia tri khong rong
        nhung khong dung dinh dang se thanh NaT va duoc tinh la kieu sai.

        Tham so:
            bang: bang dang xu ly (them cot truc tiep).

        Tra ve:
            Tong so o date/time sai theo cac cot trong cau hinh thong ke.
        """
        ngay_goc = bang["date"].astype("string").str.strip()
        gio_goc = bang["time"].astype("string").str.strip()

        ngay = pd.to_datetime(
            ngay_goc, format=self._dinh_dang_ngay, errors="coerce"
        )
        thoi_diem = pd.to_datetime(
            gio_goc, format=self._dinh_dang_gio, errors="coerce"
        )

        # Chi dem gia tri co du lieu nhung khong the doc.
        co_ngay = ngay_goc.ne("").fillna(False).astype(bool)
        co_gio = gio_goc.ne("").fillna(False).astype(bool)
        so_o_sai = {
            "date": int((co_ngay & ngay.isna()).sum()),
            "time": int((co_gio & thoi_diem.isna()).sum()),
        }
        self._log.info(f"Kieu sai: date {so_o_sai['date']} o, time {so_o_sai['time']} o")

        bang["ngay"] = ngay
        bang["thu"] = ngay.dt.day_of_week.astype("Int8")  # 0 = thu Hai ... 6 = Chu nhat
        bang["gio"] = thoi_diem.dt.hour.astype("Int8")  # 0 ... 23
        bang["o_gio_tuan"] = (
            bang["thu"].astype("Int16") * 24 + bang["gio"].astype("Int16")
        )  # 0 ... 167; gia tri thieu duoc giu la pd.NA

        return sum(so_o_sai[cot] for cot in self._cot_dem_kieu_sai)

    def doi_kieu(self, bang: pd.DataFrame) -> None:
        """Doi kieu cac cot theo cau hinh (Int16, Int32, category...).

        O khong phai so trong cot so duoc doi thanh NA va ghi canh bao.

        Tham so:
            bang: bang dang xu ly (bi sua truc tiep).

        Tra ve:
            None.

        Ngoai le:
            LoiDuLieu: khi gia tri la so nhung khong vua kieu dich.
        """
        for cot, kieu in self._kieu_cot.items():
            if kieu == "category":
                bang[cot] = bang[cot].astype("category")
                continue
            goc = bang[cot].astype("string").str.strip()
            so = pd.to_numeric(bang[cot], errors="coerce")
            co_gia_tri = goc.ne("").fillna(False).astype(bool)
            so_sai = int((co_gia_tri & so.isna()).sum())
            if so_sai:
                self._log.warning(f"Cot {cot}: {so_sai} o khong phai so, doi thanh NA")
            try:
                bang[cot] = so.astype(kieu)
            except (TypeError, ValueError, OverflowError) as loi:
                raise LoiDuLieu(
                    f"Khong the doi cot {cot} sang kieu {kieu}: {loi}"
                ) from loi

    def kiem_tra_cheo(self, bang: pd.DataFrame) -> None:
        """Doi chieu nam va thu voi ngay; lech chi canh bao, khong xoa dong.

        Tham so:
            bang: bang da co cot ngay va thu (khong bi sua).

        Tra ve:
            None.
        """
        if self._kiem_tra["nam_khop_ngay"]:
            nam_ngay = bang["ngay"].dt.year
            du_lieu_day_du = bang["collision_year"].notna() & bang["ngay"].notna()
            lech = du_lieu_day_du & (bang["collision_year"] != nam_ngay)
            self._ghi_ket_qua_kiem_tra(
                "nam khac nam cua date", int(lech.sum())
            )

        if self._kiem_tra["thu_khop_ngay"]:
            # STATS19: 1 = Chu nhat, 2 = thu Hai, ..., 7 = thu Bay.
            # pandas: 0 = thu Hai, ..., 6 = Chu nhat.
            thu_stats19 = (bang["thu"].astype("Int16") + 1) % 7 + 1
            day_of_week = pd.to_numeric(bang["day_of_week"], errors="coerce")
            du_lieu_day_du = day_of_week.notna() & bang["thu"].notna()
            lech = du_lieu_day_du & (day_of_week != thu_stats19)
            self._ghi_ket_qua_kiem_tra(
                "day_of_week khac thu cua date", int(lech.sum())
            )

    def _ghi_ket_qua_kiem_tra(self, noi_dung: str, so_dong: int) -> None:
        """Ghi INFO neu khop, WARNING neu co dong lech."""
        if so_dong > 0:
            self._log.warning(f"Kiem tra cheo: {so_dong} dong {noi_dung}")
        else:
            self._log.info(f"Kiem tra cheo: 0 dong {noi_dung}")

    def ap_dung(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Chuyen kieu, tao cac cot thoi gian va kiem tra cheo, khong xoa dong.

        Tham so:
            bang: bang sau buoc xu ly gia tri thieu (khong bi sua).

        Tra ve:
            Bang moi co them cot ngay, thu, gio, o_gio_tuan.

        Ngoai le:
            ThieuCotError: khi thieu cot can xu ly.
            LoiDuLieu: khi khong doi duoc kieu cot.
        """
        cot_can = ["date", "time"] + list(self._kieu_cot)
        if self._kiem_tra["nam_khop_ngay"]:
            cot_can.append("collision_year")
        if self._kiem_tra["thu_khop_ngay"]:
            cot_can.append("day_of_week")
        kiem_tra_cot_can(bang, cot_can, self.ten)

        ket_qua = bang.copy()
        so_o_kieu_sai = self.doi_ngay_gio(ket_qua)
        self.doi_kieu(ket_qua)
        self.kiem_tra_cheo(ket_qua)

        self._thong_ke = {"kieu_sai": so_o_kieu_sai}
        self._log.info(
            f"Kieu va thoi gian: {so_o_kieu_sai} o kieu sai, "
            f"giu nguyen {len(ket_qua)} dong"
        )
        return ket_qua


# =====================================================================
# Nguoi phu trach: Nguyen Thi Nhu Binh
# Noi dung: lop BoLamSach, ham lam_sach va thong_ke_lam_sach
# =====================================================================
class BoLamSach:
    """Kiem tra du lieu dau vao, lan luot thuc hien cac buoc lam sach va giu lai cac cot can thiet.

    Tham so:
        cac_buoc: danh sach cac buoc lam sach, duoc thuc hien theo thu tu.
        cot_bat_buoc: danh sach cac cot bat buoc phai co trong bang dau vao.
        cot_giu_lai: danh sach cac cot duoc giu lai trong bang ket qua.
    """
    # Bon khoa cua thong_ke_lam_sach
    KHOA_THONG_KE = ("gia_tri_thieu", "ban_ghi_trung", "kieu_sai", "danh_muc_chuan_hoa")

    def __init__(self, cac_buoc: list[BuocLamSach], cot_bat_buoc: list[str],
                 cot_giu_lai: list[str]) -> None:
        self._cac_buoc = list(cac_buoc)
        self._cot_bat_buoc = list(cot_bat_buoc)
        self._cot_giu_lai = list(cot_giu_lai)
        self._log = logging.getLogger(f"{__name__}.{type(self).__name__}")

    @classmethod
    def tu_cau_hinh(cls, cau_hinh: CauHinh) -> "BoLamSach":
        """Khoi tao bo lam sach gom bon buoc dua tren khoi lam_sach trong cau hinh.

        Tham so:
            cau_hinh: doi tuong cau hinh dang duoc su dung.

        Tra ve:
            Doi tuong BoLamSach.

        Ngoai le:
            CauHinhError: khi cau hinh thieu khoa hoac khoa sai kieu.
            LoiDuLieu: khi khong doc duoc bang tra ma.
        """
        quy_tac = cau_hinh.lay("lam_sach")
        loai_trung = cau_hinh.lay("lam_sach.loai_trung")
        cot_bat_buoc = cau_hinh.lay("lam_sach.cot_bat_buoc")
        cot_giu_lai = cau_hinh.lay("lam_sach.cot_giu_lai")

        # kiem tra kieu truoc khi dung
        if not isinstance(quy_tac, dict) or not isinstance(loai_trung, dict):
            raise CauHinhError("Khoi lam_sach va lam_sach.loai_trung phai la tu dien")
        if not isinstance(cot_bat_buoc, list) or not isinstance(cot_giu_lai, list):
            raise CauHinhError("lam_sach.cot_bat_buoc va lam_sach.cot_giu_lai phai la danh sach")

        bang_tra = BangTraMa.tu_cau_hinh(cau_hinh)
        cac_buoc = [
            BoLoaiTrung(loai_trung),
            BoChuanHoaDanhMuc(bang_tra, quy_tac),
            BoXuLyGiaTriThieu(quy_tac),
            BoChuyenKieuThoiGian(quy_tac),
        ]
        return cls(cac_buoc, cot_bat_buoc, cot_giu_lai)

    def kiem_tra_dau_vao(self, bang: pd.DataFrame) -> None:
        """Kiem tra bang du cot bat buoc, khong rong va cot bat buoc khong toan gia tri thieu.

        Thu tu kiem tra: thieu cot -> bang rong -> cot toan gia tri thieu.

        Tham so:
            bang: bang du lieu dau vao can kiem tra.

        Tra ve:
            None.

        Ngoai le:
            ThieuCotError: khi bang du lieu thieu cot bat buoc.
            LoiDuLieu: khi bang rong hoac co cot bat buoc toan gia tri thieu.
        """
        # 1. Thieu cot: gom du cac cot thieu roi bao mot lan
        cot_thieu = []
        for cot in self._cot_bat_buoc:
            if cot not in bang.columns:
                cot_thieu.append(cot)
        if cot_thieu:
            raise ThieuCotError("bang dau vao lam_sach", cot_thieu)
        # 2. Bang rong
        if bang.empty:
            raise LoiDuLieu("Bang dau vao lam_sach khong co dong nao (bang rong)")
        # 3. Cot toan gia tri thieu
        for cot in self._cot_bat_buoc:
            gia_tri = bang[cot].astype("string").str.strip()
            mat_na_thieu = gia_tri.isna() | (gia_tri == "")
            if mat_na_thieu.all():
                raise LoiDuLieu(f"Bang dau vao lam_sach: cot {cot} toan gia tri thieu")

    def lam_sach(self, df: pd.DataFrame) -> pd.DataFrame:
        """Lan luot thuc hien cac buoc lam sach va chi giu lai cac cot trong cot_giu_lai.

        Tham so:
            df: bang du lieu duoc tra ve tu ham nap_du_lieu (khong bi sua).

        Tra ve:
            Bang du lieu sau khi lam sach va giu lai cac cot can thiet.

        Ngoai le:
            ThieuCotError: khi bang du lieu thieu cot bat buoc.
            LoiDuLieu: khi bang rong hoac co cot bat buoc toan gia tri thieu.
        """
        self.kiem_tra_dau_vao(df)
        self._log.info(f"Bat dau lam sach: {len(df)} dong, {self!r}")

        bang = df.copy()  # khong sua truc tiep vao df
        for buoc in self._cac_buoc:
            so_dong_truoc = len(bang)
            bang = buoc.ap_dung(bang)
            so_dong_bo = so_dong_truoc - len(bang)
            self._log.info(f"Buoc {buoc.ten}: vao {so_dong_truoc} dong, ra {len(bang)} dong, "
                           f"bo {so_dong_bo} dong")

        ket_qua = bang[self._cot_giu_lai].reset_index(drop=True)
        self._log.info(f"Ket thuc lam sach ({len(self)} buoc): vao {len(df)} dong, "
                       f"ra {len(ket_qua)} dong x {ket_qua.shape[1]} cot")
        return ket_qua

    def thong_ke(self, truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
        """Thong ke so o hoac so dong duoc xu ly trong qua trinh lam sach bang du lieu.

        Tham so:
            truoc: bang du lieu truoc khi lam sach.
            sau: bang du lieu sau khi lam sach, dung de doi chieu so dong bi loai bo.

        Tra ve:
            Tu dien gom bon khoa: gia_tri_thieu, ban_ghi_trung, kieu_sai,
            danh_muc_chuan_hoa.

        Ngoai le:
            ThieuCotError: khi thieu cot bat buoc.
            LoiDuLieu: khi bang rong hoac cot bat buoc toan gia tri thieu.
        """
        self.lam_sach(truoc)  # chay lai de cac buoc dem so lieu

        # Gom so lieu cua tung buoc vao mot tu dien
        gop = {}
        for buoc in self._cac_buoc:
            gop.update(buoc.thong_ke())

        # Lay du bon khoa theo dung thu tu; buoc nao khong dem thi lay 0
        ket_qua = {}
        for khoa in self.KHOA_THONG_KE:
            ket_qua[khoa] = int(gop.get(khoa, 0))

        # Kiem tra cheo: so dong mat di phai bang so dong trung
        so_dong_bo = len(truoc) - len(sau)
        if so_dong_bo != ket_qua["ban_ghi_trung"]:
            self._log.warning(f"Bang sau it hon bang truoc {so_dong_bo} dong, khac so dong "
                              f"trung {ket_qua['ban_ghi_trung']}")
        return ket_qua

    def __len__(self) -> int:
        """So buoc lam sach."""
        return len(self._cac_buoc)

    def __repr__(self) -> str:
        """Tra ve chuoi mo ta doi tuong."""
        cac_ten = [buoc.ten for buoc in self._cac_buoc]
        return f"BoLamSach(cac_buoc={cac_ten})"


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Lam sach bang da ghep theo khoi lam_sach cua cau hinh dang dung.

    Tham so:
        df: bang tra ve tu nap_du_lieu (khong bi sua).

    Tra ve:
        Bang moi da lam sach, chi gom cac cot trong lam_sach.cot_giu_lai.

    Ngoai le:
        ThieuCotError: khi bang thieu cot bat buoc.
        LoiDuLieu: khi bang rong hoac cot bat buoc toan gia tri thieu.
        CauHinhError: khi cau hinh thieu khoa hoac sai kieu.
    """
    bo_lam_sach = BoLamSach.tu_cau_hinh(CauHinh.mac_dinh())
    return bo_lam_sach.lam_sach(df)


def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
    """Dem so o va so dong da xu ly trong khau lam sach.

    Tham so:
        truoc: bang truoc khi lam sach.
        sau: bang sau khi lam sach.

    Tra ve:
        Tu dien bon khoa gia_tri_thieu, ban_ghi_trung, kieu_sai, danh_muc_chuan_hoa.

    Ngoai le:
        ThieuCotError: khi bang thieu cot bat buoc.
        LoiDuLieu: khi bang rong hoac cot bat buoc toan gia tri thieu.
        CauHinhError: khi cau hinh thieu khoa hoac sai kieu.
    """
    bo_lam_sach = BoLamSach.tu_cau_hinh(CauHinh.mac_dinh())
    return bo_lam_sach.thong_ke(truoc, sau)
