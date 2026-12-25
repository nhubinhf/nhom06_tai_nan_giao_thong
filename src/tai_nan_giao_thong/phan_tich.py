"""Tinh bang ket qua, tra loi cau hoi va ghi tom_tat.json."""

import json
import logging
import platform
from pathlib import Path

import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import CauHinhError, LoiDuLieu, ThieuCotError

TEN_THU = ["Thu Hai", "Thu Ba", "Thu Tu", "Thu Nam", "Thu Sau", "Thu Bay", "Chu nhat"]


# =====================================================================
# Nguoi phu trach: Nguyen Thi Nhu Binh
# Noi dung: ham kiem_tra_cot, dung chung cho khau phan tich
# =====================================================================
def kiem_tra_cot(bang: pd.DataFrame, cot_can: list[str], ten_bang: str) -> None:
    """Bao loi neu bang thieu mot trong cac cot can.

    Tham so:
        bang: bang can kiem tra.
        cot_can: danh sach ten cot phai co.
        ten_bang: ten bang, dung trong thong bao loi.

    Tra ve:
        None.

    Ngoai le:
        ThieuCotError: khi thieu it nhat mot cot.
    """
    cot_thieu = []
    for cot in cot_can:
        if cot not in bang.columns:
            cot_thieu.append(cot)
    if cot_thieu:
        raise ThieuCotError(ten_bang, cot_thieu)


# =====================================================================
# Nguoi phu trach: Pham Khanh An - 25280082
# Noi dung: ham danh_dau_cao_diem va lop MaTranGioTuan
# =====================================================================
def danh_dau_cao_diem(bang: pd.DataFrame, khung: dict) -> pd.Series:
    """Danh dau dong nao nam trong khung gio cao diem.

    Tham so:
        bang: bang co cot thu va gio.
        khung: khoi gio_cao_diem cua cau hinh, gom 2 danh sach thu va gio.

    Tra ve:
        Series True/False, True khi dong nam trong khung cao diem.

    Ngoai le:
        ThieuCotError: khi bang thieu cot thu hoac gio.
    """
    cot_can = ["thu", "gio"]
    cot_thieu = [cot for cot in cot_can if cot not in bang.columns]

    if cot_thieu:
        raise ThieuCotError("bang sach", cot_thieu)

    dung_thu = bang["thu"].isin(khung["thu"])
    dung_gio = bang["gio"].isin(khung["gio"])

    return dung_thu & dung_gio


class MaTranGioTuan:
    """Dem thuong vong theo thu va gio, tinh ty le roi vao gio cao diem."""

    COT_CAN = ["collision_index", "thu", "gio"]

    def __init__(self, quy_tac: dict) -> None:
        """Khoi tao lop tu khoi phan_tich cua cau hinh.

        Tham so:
            quy_tac: khoi phan_tich cua cau hinh.
        """
        self._so_thu = quy_tac["so_thu"]
        self._so_gio = quy_tac["so_gio"]
        self._khung = quy_tac["gio_cao_diem"]
        self._so_le = quy_tac["so_le"]

    def tinh(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Lap ma tran so thuong vong theo thu va gio trong tuan.

        Tham so:
            bang: bang du lieu sach.

        Tra ve:
            Ma tran so_thu dong x so_gio cot, o khong co thuong vong bang 0.

        Ngoai le:
            ThieuCotError: khi bang thieu cot can thiet.
        """
        cot_thieu = [
            cot for cot in self.COT_CAN
            if cot not in bang.columns
        ]

        if cot_thieu:
            raise ThieuCotError(
                "bang sach (MaTranGioTuan)",
                cot_thieu
            )

        ma_tran = pd.pivot_table(
            bang,
            index="thu",
            columns="gio",
            values="collision_index",
            aggfunc="count",
            fill_value=0
        )

        ma_tran = ma_tran.reindex(
            index=range(self._so_thu),
            columns=range(self._so_gio),
            fill_value=0
        )

        return ma_tran.astype(int)

    def ty_le_cao_diem(self, bang: pd.DataFrame) -> float:
        """Tinh phan tram thuong vong roi vao khung gio cao diem.

        Tham so:
            bang: bang du lieu sach.

        Tra ve:
            Ty le phan tram, lam tron theo so_le chu so.
        """
        if bang.empty:
            return 0.0

        danh_dau = danh_dau_cao_diem(
            bang,
            self._khung
        )

        ty_le = danh_dau.sum() / len(bang) * 100

        return round(float(ty_le), self._so_le)

    def ty_le_thoi_gian_cao_diem(self) -> float:
        """Tinh phan tram so o gio cao diem tren tong so o trong tuan.

        Tra ve:
            Ty le phan tram, lam tron theo so_le chu so.
        """
        so_o_cao_diem = (
            len(self._khung["thu"]) * len(self._khung["gio"])
        )

        tong_so_o = self._so_thu * self._so_gio

        ty_le = so_o_cao_diem / tong_so_o * 100

        return round(ty_le, self._so_le)

    def o_dong_nhat(self, ma_tran: pd.DataFrame) -> dict[str, object]:
        """Tim o (thu, gio) co nhieu thuong vong nhat.

        Tham so:
            ma_tran: bang ma tran thu va gio tra ve tu phuong thuc tinh().

        Tra ve:
            Tu dien gom thu, gio va so_thuong_vong cua o dong nhat.
        """
        thu_lon = 0
        gio_lon = 0
        so_lon = -1

        for thu in ma_tran.index:
            for gio in ma_tran.columns:
                so = int(ma_tran.loc[thu, gio])

                if so > so_lon:
                    thu_lon = int(thu)
                    gio_lon = int(gio)
                    so_lon = so

        return {
            "thu": thu_lon,
            "gio": gio_lon,
            "so_thuong_vong": so_lon
        }


# =====================================================================
# Nguoi phu trach: Le Hoang Chi Mai
# Noi dung: lop BoSoSanhYeuTo, so sanh va xep hang ba yeu to
# =====================================================================
class BoSoSanhYeuTo:
    """So sanh ty le thuong vong trong gio cao diem giua cac nhom cua tung yeu to.

    Tham so:
        quy_tac: khoi phan_tich doc tu cau hinh.

    Tra ve:
        Doi tuong dung de lap bang ty le (b2) va bang xep hang (b3).

    Ngoai le:
        CauHinhError: khi thieu quy tac hoac cau hinh khong hop le.
    """

    def __init__(self, quy_tac: dict) -> None:
        """Lay quy tac chung cho b2 va b3.

        Tham so:
            quy_tac: khoi phan_tich cua cau hinh.

        Tra ve:
            None.

        Ngoai le:
            CauHinhError: khi thieu khoa hoac quy tac khong dung kieu.
        """
        if not isinstance(quy_tac, dict):
            raise CauHinhError("Khoi phan_tich phai la tu dien")
        try:
            self._yeu_to = quy_tac["yeu_to"]
            self._nguong = quy_tac["so_quan_sat_toi_thieu"]
            self._khung = quy_tac["gio_cao_diem"]
            self._so_le = quy_tac["so_le"]
        except KeyError as loi:
            raise CauHinhError(f"Thieu khoa phan_tich.{loi.args[0]}") from loi

        if not isinstance(self._yeu_to, dict) or not self._yeu_to:
            raise CauHinhError("phan_tich.yeu_to phai la tu dien khong rong")
        if type(self._nguong) is not int or self._nguong < 1:
            raise CauHinhError("phan_tich.so_quan_sat_toi_thieu phai la so nguyen duong")
        if type(self._so_le) is not int or self._so_le < 0:
            raise CauHinhError("phan_tich.so_le phai la so nguyen khong am")
        if not isinstance(self._khung, dict):
            raise CauHinhError("phan_tich.gio_cao_diem phai la tu dien")
        for khoa in ("thu", "gio"):
            if not isinstance(self._khung.get(khoa), list) or not self._khung[khoa]:
                raise CauHinhError(f"Can danh sach khong rong tai phan_tich.gio_cao_diem.{khoa}")

        for ten, muc in self._yeu_to.items():
            if not isinstance(muc, dict):
                raise CauHinhError(f"phan_tich.yeu_to.{ten} phai la tu dien")
            if not isinstance(muc.get("cot"), str) or not muc["cot"].strip():
                raise CauHinhError(f"Thieu ten cot tai phan_tich.yeu_to.{ten}.cot")
            if not isinstance(muc.get("loai_khoi_xep_hang"), list):
                raise CauHinhError(f"Can danh sach tai phan_tich.yeu_to.{ten}.loai_khoi_xep_hang")

        self._log = logging.getLogger(f"{__name__}.{type(self).__name__}")

    @property
    def cac_cot(self) -> list[str]:
        """Lay ten cac cot can dung trong bang sach.

        Tham so:
            Khong co.

        Tra ve:
            Danh sach ten cot theo thu tu cac yeu to trong cau hinh.

        Ngoai le:
            Khong co.
        """
        return [muc["cot"] for muc in self._yeu_to.values()]

    def tinh_mot_yeu_to(self, bang: pd.DataFrame, ten: str) -> pd.DataFrame:
        """Dem thuong vong va tinh ty le cao diem theo nhom cua mot yeu to.

        Tham so:
            bang: bang sach, moi dong la mot nan nhan. Khong sua bang goc.
            ten: ten yeu to trong phan_tich.yeu_to.

        Tra ve:
            Bang gom yeu_to, nhom, so_thuong_vong, ty_le_cao_diem va trong_xep_hang.
            Ty le tinh theo phan tram, chua lam tron de tinh chenh lech.

        Ngoai le:
            CauHinhError: khi ten yeu to khong co trong cau hinh.
            ThieuCotError: khi thieu cot nhom, thu hoac gio.
            LoiDuLieu: khi khong co dong nao du nhom, thu va gio.
        """
        if ten not in self._yeu_to:
            raise CauHinhError(f"Khong co yeu to phan_tich.yeu_to.{ten}")

        cot = self._yeu_to[ten]["cot"]
        loai_khoi = self._yeu_to[ten]["loai_khoi_xep_hang"]
        kiem_tra_cot(bang, [cot, "thu", "gio"], f"bang sach ({ten})")

        # Dong thieu thu hoac gio khong the coi la ngoai gio cao diem.
        du_gio = bang["thu"].notna() & bang["gio"].notna()
        co_nhom = bang[cot].notna() & (bang[cot] != "")
        tam = bang.loc[du_gio & co_nhom, [cot, "thu", "gio"]].copy()
        if tam.empty:
            raise LoiDuLieu(f"Yeu to {ten}: khong co dong nao du {cot}, thu va gio")

        tam["la_cao_diem"] = danh_dau_cao_diem(tam, self._khung).astype(bool)
        nhom = tam.groupby(cot, observed=True)["la_cao_diem"]
        ket_qua = pd.DataFrame({
            "so_thuong_vong": nhom.size(),
            "ty_le_cao_diem": (nhom.mean() * 100).round(self._so_le),
        })
        ket_qua = ket_qua.rename_axis("nhom").reset_index()
        ket_qua.insert(0, "yeu_to", ten)

        # Van giu nhom nho va nhom bi loai trong b2 de ve bieu do.
        du_dong = ket_qua["so_thuong_vong"] >= self._nguong
        bi_loai = ket_qua["nhom"].isin(loai_khoi)
        ket_qua["trong_xep_hang"] = du_dong & ~bi_loai

        self._log.info(
            f"{ten}: {len(bang)} dong vao, bo {len(bang) - len(tam)} dong thieu nhom/thu/gio, "
            f"{len(ket_qua)} nhom, {ket_qua['trong_xep_hang'].sum()} nhom du dieu kien"
        )
        ket_qua = ket_qua.sort_values("ty_le_cao_diem", ascending=False, kind="stable")
        return ket_qua.reset_index(drop=True)

    def so_sanh(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Ghep ket qua cua cac yeu to thanh bang b2.

        Tham so:
            bang: bang sach co cot thu, gio va cac cot yeu to.

        Tra ve:
            Bang b2, moi dong la mot nhom cua mot yeu to theo thu tu cau hinh.

        Ngoai le:
            ThieuCotError: khi thieu cot yeu to, thu hoac gio.
            LoiDuLieu: khi bang rong hoac mot yeu to khong co dong hop le.
        """
        kiem_tra_cot(bang, self.cac_cot + ["thu", "gio"], "bang sach (BoSoSanhYeuTo)")
        if bang.empty:
            raise LoiDuLieu("Bang sach rong, khong the so sanh cac yeu to")

        cac_bang = []
        for ten in self._yeu_to:
            cac_bang.append(self.tinh_mot_yeu_to(bang, ten))
        b2 = pd.concat(cac_bang, ignore_index=True)
        self._log.info(f"So sanh yeu to: {len(b2)} nhom cua {len(self._yeu_to)} yeu to")
        return b2

    def xep_hang(self, b2: pd.DataFrame) -> pd.DataFrame:
        """Xep cac yeu to theo chenh lech ty le cao diem giam dan.

        Tham so:
            b2: bang tra ve tu so_sanh(), khong bat buoc sap xep truoc.

            Tra ve:
            Bang b3 gom hang, yeu to, hai nhom cuc tri, ty le va chenh lech
            tinh bang diem phan tram. Neu chenh lech bang nhau, giu thu tu cau hinh.

        Ngoai le:
            ThieuCotError: khi b2 thieu cot can dung de xep hang.
            LoiDuLieu: khi mot yeu to co it hon hai nhom du dieu kien.
        """
        cot_can = ["yeu_to", "nhom", "ty_le_cao_diem", "trong_xep_hang"]
        kiem_tra_cot(b2, cot_can, "bang b2")

        cac_dong = []
        for ten in self._yeu_to:
            mat_na = (b2["yeu_to"] == ten) & b2["trong_xep_hang"]
            nhom_xet = b2.loc[mat_na].dropna(subset=["nhom", "ty_le_cao_diem"])
            if nhom_xet["nhom"].nunique() < 2:
                raise LoiDuLieu(
                    f"Yeu to {ten} co it hon 2 nhom du dieu kien xep hang "
                    f"(nguong {self._nguong} thuong vong va khong thuoc danh sach loai)"
                )

            # Sap lai de ket qua khong phu thuoc thu tu dong trong b2.
            nhom_xet = nhom_xet.sort_values(["ty_le_cao_diem", "nhom"], ascending=[False, True])
            cao = nhom_xet.iloc[0]
            thap = nhom_xet.iloc[-1]
            cac_dong.append({
                "yeu_to": ten,
                "nhom_cao_nhat": cao["nhom"],
                "ty_le_cao_nhat": cao["ty_le_cao_diem"],
                "nhom_thap_nhat": thap["nhom"],
                "ty_le_thap_nhat": thap["ty_le_cao_diem"],
                "chenh_lech": cao["ty_le_cao_diem"] - thap["ty_le_cao_diem"],
            })

        # Chi lam tron sau khi tinh hieu va xep hang bang ty le goc.
        b3 = pd.DataFrame(cac_dong)
        b3 = b3.sort_values("chenh_lech", ascending=False, kind="stable", ignore_index=True)
        b3.insert(0, "hang", range(1, len(b3) + 1))
        self._log.info(f"Xep hang yeu to: {b3['yeu_to'].tolist()}")
        return b3.round(self._so_le)


# =====================================================================
# Nguoi phu trach: Nguyen Thi Nhu Binh
# Noi dung: lop BoPhanTich va BoGhiKetQua,
#           ham tong_hop va tra_loi_cau_hoi
# =====================================================================
class BoPhanTich:
    """Kiem tra bang sach va ghep MaTranGioTuan, BoSoSanhYeuTo de tra loi cau hoi.

    Tham so:
        ma_tran: doi tuong MaTranGioTuan.
        so_sanh: doi tuong BoSoSanhYeuTo.
        khung: khoi gio_cao_diem cua cau hinh, dung cho tong_hop.
        so_le: so chu so le khi lam tron ty le.
    """

    def __init__(self, ma_tran: MaTranGioTuan, so_sanh: BoSoSanhYeuTo, khung: dict,
                 so_le: int) -> None:
        self._ma_tran = ma_tran
        self._so_sanh = so_sanh
        self._khung = khung
        self._so_le = so_le
        self._log = logging.getLogger(f"{__name__}.{type(self).__name__}")

    @classmethod
    def tu_cau_hinh(cls, cau_hinh: CauHinh) -> "BoPhanTich":
        """Dung bo phan tich tu khoi phan_tich cua cau hinh.

        Tham so:
            cau_hinh: cau hinh dang dung.

        Tra ve:
            Doi tuong BoPhanTich.

        Ngoai le:
            CauHinhError: khi khoi phan_tich khong phai tu dien.
        """
        quy_tac = cau_hinh.lay("phan_tich")
        if not isinstance(quy_tac, dict):
            raise CauHinhError("Khoi phan_tich trong tep cau hinh phai la tu dien")
        return cls(MaTranGioTuan(quy_tac), BoSoSanhYeuTo(quy_tac), quy_tac["gio_cao_diem"],
                   quy_tac["so_le"])

    def kiem_tra_dau_vao(self, bang: pd.DataFrame, cot_can: list[str]) -> None:
        """Kiem tra bang du cot, khong rong, cot thu va gio khong toan thieu.

        Tham so:
            bang: bang sach.
            cot_can: cac cot phai co.

        Tra ve:
            None.

        Ngoai le:
            ThieuCotError: khi thieu cot.
            LoiDuLieu: khi bang rong hoac cot thu / gio toan gia tri thieu.
        """
        kiem_tra_cot(bang, cot_can, "bang sach dau vao phan tich")
        if bang.empty:
            raise LoiDuLieu("Bang dau vao phan tich khong co dong nao (bang rong)")
        for cot in ["thu", "gio"]:
            if cot in bang.columns and bang[cot].isna().all():
                raise LoiDuLieu(f"Bang dau vao phan tich: cot {cot} toan gia tri thieu")

    def tong_hop(self, df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
        """Tong hop so thuong vong va ty le cao diem theo cac cot duoc chi dinh.

        Tham so:
            df: bang du lieu da lam sach.
            theo: danh sach ten cot dung de nhom.

        Tra ve:
            Bang moi, moi dong la mot nhom, kem so_thuong_vong va ty_le_cao_diem.

        Ngoai le:
            ThieuCotError: khi mot ten cot trong `theo` khong co trong df.
            LoiDuLieu: khi df rong.
        """
        self.kiem_tra_dau_vao(df, theo + ["thu", "gio"])
        bang_tam = df[theo].copy()
        bang_tam["la_cao_diem"] = danh_dau_cao_diem(df, self._khung)

        nhom = bang_tam.groupby(theo)["la_cao_diem"]
        ket_qua = pd.DataFrame({"so_thuong_vong": nhom.count(),
                                "ty_le_cao_diem": (nhom.mean() * 100).round(self._so_le)})
        return ket_qua.reset_index()

    def tinh_cac_bang(self, df: pd.DataFrame) -> dict[str, pd.DataFrame]:
        """Tinh 3 bang ket qua b1, b2, b3.

        Tham so:
            df: bang du lieu da lam sach.

        Tra ve:
            Tu dien {"b1": ..., "b2": ..., "b3": ...}.

        Ngoai le:
            ThieuCotError, LoiDuLieu: khi bang khong phan tich duoc.
        """
        self.kiem_tra_dau_vao(df, MaTranGioTuan.COT_CAN + self._so_sanh.cac_cot)
        b2 = self._so_sanh.so_sanh(df)
        return {"b1": self._ma_tran.tinh(df), "b2": b2, "b3": self._so_sanh.xep_hang(b2)}

    def tra_loi_cau_hoi(self, df: pd.DataFrame) -> dict[str, object]:
        """Tra loi cau hoi phan tich bang cac con so chinh.

        Tham so:
            df: bang du lieu da lam sach.

        Tra ve:
            Tu dien cac con so tra loi cau hoi (khoa ket_qua cua tom_tat.json).

        Ngoai le:
            ThieuCotError, LoiDuLieu: khi bang khong phan tich duoc.
        """
        cac_bang = self.tinh_cac_bang(df)
        o_dong = self._ma_tran.o_dong_nhat(cac_bang["b1"])
        b3 = cac_bang["b3"]

        ket_qua = {
            "ty_le_thuong_vong_gio_cao_diem": self._ma_tran.ty_le_cao_diem(df),
            "ty_le_thoi_gian_gio_cao_diem": self._ma_tran.ty_le_thoi_gian_cao_diem(),
            "o_gio_dong_nhat": f"{TEN_THU[o_dong['thu']]} {o_dong['gio']}h",
            "so_thuong_vong_o_dong_nhat": o_dong["so_thuong_vong"],
            "yeu_to_thay_doi_nhieu_nhat": str(b3.loc[0, "yeu_to"]),
            "chenh_lech_lon_nhat_diem_phan_tram": float(b3.loc[0, "chenh_lech"]),
            "yeu_to_thay_doi_it_nhat": str(b3.loc[len(b3) - 1, "yeu_to"]),
        }
        self._log.info(f"Tra loi cau hoi: {ket_qua}")
        return ket_qua

    def __repr__(self) -> str:
        return f"BoPhanTich(yeu_to={self._so_sanh.cac_cot})"


def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Tong hop so lieu theo cac cot duoc chi dinh.

    Tham so:
        df: bang du lieu da lam sach.
        theo: danh sach ten cot dung de nhom.

    Tra ve:
        Bang moi, moi dong la mot nhom, kem so_thuong_vong va ty_le_cao_diem.

    Ngoai le:
        ThieuCotError: khi mot ten cot trong `theo` khong co trong df.
        LoiDuLieu: khi df rong.
    """
    bo_phan_tich = BoPhanTich.tu_cau_hinh(CauHinh.mac_dinh())
    return bo_phan_tich.tong_hop(df, theo)


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """Tra loi cau hoi phan tich bang cac con so chinh.

    Tham so:
        df: bang du lieu da lam sach.

    Tra ve:
        Tu dien tu 3 khoa tro len, moi khoa la mot con so hoac chuoi tra loi.

    Ngoai le:
        ThieuCotError: khi df thieu cot can dung.
        LoiDuLieu: khi df rong hoac cot thu / gio toan gia tri thieu.
    """
    bo_phan_tich = BoPhanTich.tu_cau_hinh(CauHinh.mac_dinh())
    return bo_phan_tich.tra_loi_cau_hoi(df)


class BoGhiKetQua:
    """Gom so lieu cua ca chuong trinh va ghi ket_qua/tom_tat.json.

    Tham so:
        cau_hinh: cau hinh dang dung.
    """

    CAC_KHOA = ["nhom", "thanh_vien", "cau_hoi", "nguon_du_lieu", "so_dong_tho",
                "so_dong_sach", "thong_ke_lam_sach", "ket_qua", "hinh", "bang", "seed",
                "phien_ban_python", "thoi_gian_chay_giay"]

    def __init__(self, cau_hinh: CauHinh) -> None:
        self._cau_hinh = cau_hinh
        self._log = logging.getLogger(f"{__name__}.{type(self).__name__}")

    def duong_dan_tuong_doi(self, tep: Path) -> str:
        """Doi duong dan tuyet doi thanh duong dan tinh tu thu muc goc, dung dau "/".

        Tham so:
            tep: duong dan tuyet doi.

        Tra ve:
            Chuoi duong dan tuong doi.
        """
        return tep.relative_to(self._cau_hinh.thu_muc_goc).as_posix()

    def liet_ke_nguon(self) -> list[dict[str, str]]:
        """Liet ke cac nguon du lieu tu khoi nguon cua cau hinh.

        Tra ve:
            Danh sach tu dien {"ten", "loai", "duong_dan"}.

        Ngoai le:
            CauHinhError: khi khoi nguon khong phai tu dien.
        """
        nguon = self._cau_hinh.lay("nguon")
        if not isinstance(nguon, dict):
            raise CauHinhError("Khoi nguon trong tep cau hinh phai la tu dien")
        danh_sach = []
        for nam in nguon["cac_nam"]:
            for loai_bang in ["va_cham", "nan_nhan"]:
                mo_ta = nguon[loai_bang]
                danh_sach.append({"ten": mo_ta["ten"].format(nam=nam), "loai": mo_ta["loai"],
                                  "duong_dan": mo_ta["duong_dan"].format(nam=nam)})
        bang_tra = nguon["bang_tra"]
        danh_sach.append({"ten": bang_tra["ten"], "loai": bang_tra["loai"],
                          "duong_dan": bang_tra["duong_dan"]})
        return danh_sach

    def tao_noi_dung(self, so_lieu_lam_sach: dict, ket_qua: dict, cac_hinh: list[Path],
                     cac_bang: list[Path], thoi_gian: float) -> dict[str, object]:
        """Gom du 13 khoa cua tom_tat.json.

        Tham so:
            so_lieu_lam_sach: noi dung data/processed/thong_ke_lam_sach.json.
            ket_qua: tu dien tra ve tu tra_loi_cau_hoi.
            cac_hinh: duong dan cac tep png.
            cac_bang: duong dan cac tep csv.
            thoi_gian: so giay chay ca chuong trinh.

        Tra ve:
            Tu dien dung thu tu khoa de bai yeu cau.

        Ngoai le:
            CauHinhError: khi khoi du_an khong phai tu dien.
        """
        du_an = self._cau_hinh.lay("du_an")
        if not isinstance(du_an, dict):
            raise CauHinhError("Khoi du_an trong tep cau hinh phai la tu dien")

        hinh = [self.duong_dan_tuong_doi(tep) for tep in cac_hinh]
        bang = [self.duong_dan_tuong_doi(tep) for tep in cac_bang]
        return {
            "nhom": du_an["nhom"],
            "thanh_vien": du_an["thanh_vien"],
            "cau_hoi": du_an["cau_hoi"],
            "nguon_du_lieu": self.liet_ke_nguon(),
            "so_dong_tho": so_lieu_lam_sach["so_dong_tho"],
            "so_dong_sach": so_lieu_lam_sach["so_dong_sach"],
            "thong_ke_lam_sach": so_lieu_lam_sach["thong_ke_lam_sach"],
            "ket_qua": ket_qua,
            "hinh": hinh,
            "bang": bang,
            "seed": self._cau_hinh.seed,
            "phien_ban_python": platform.python_version(),
            "thoi_gian_chay_giay": round(thoi_gian, 1),
        }

    def ghi(self, noi_dung: dict[str, object]) -> Path:
        """Ghi tom_tat.json, ma hoa UTF-8.

        Tham so:
            noi_dung: tu dien tra ve tu tao_noi_dung.

        Tra ve:
            Duong dan tep tom_tat.json.

        Ngoai le:
            LoiDuLieu: khi noi dung thieu khoa bat buoc.
        """
        khoa_thieu = []
        for khoa in self.CAC_KHOA:
            if khoa not in noi_dung:
                khoa_thieu.append(khoa)
        if khoa_thieu:
            raise LoiDuLieu(f"tom_tat.json thieu khoa: {', '.join(khoa_thieu)}")

        tep = self._cau_hinh.duong_dan("tom_tat")
        tep.parent.mkdir(parents=True, exist_ok=True)
        with open(tep, "w", encoding="utf-8") as tep_ra:
            json.dump(noi_dung, tep_ra, ensure_ascii=False, indent=2)
        self._log.info(f"Ghi {self.duong_dan_tuong_doi(tep)} ({len(noi_dung)} khoa)")
        return tep
