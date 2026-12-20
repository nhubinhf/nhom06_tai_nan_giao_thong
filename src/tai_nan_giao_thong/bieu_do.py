import pandas as pd
from pathlib import Path
import matplotlib.pyplot as plt

from tai_nan_giao_thong.phan_tich import TEN_THU
from .lop_co_so import BieuDo

# =====================================================================
# H1 - BIEU DO NHIET THU x GIO
# =====================================================================
class BieuDoNhietGioTuan(BieuDo):
    """Bieu do nhiet 7 x 24: mau cang dam, o (thu, gio) cang nhieu thuong vong.

    Tham so: giong BieuDo (ten_tep, dpi, kich_thuoc).
    """

    BANG_CAN = "b1"

    def ve(self, ax: plt.Axes, du_lieu: pd.DataFrame) -> None:
        """Ve bang b1 thanh bieu do nhiet, kem thanh mau lam chu giai.

        Tham so:
            ax: o ve.
            du_lieu: bang b1 (dong = thu, cot = gio).
        Tra ve:
            None.
        """
        # imshow: bang so hai chieu, moi o mot o mau (Bai 17, bang tra loai bieu do).
        # vmin=0: thang mau bat dau tu 0, giong nguyen tac "cot bat dau tu 0"
        anh = ax.imshow(
            du_lieu.values,
            aspect="auto",
            cmap="YlOrRd",
            vmin=0
        )

        # Thanh mau la chu giai cua bieu do nhiet (colorbar: ngoai Bai 17)
        thanh_mau = ax.figure.colorbar(anh, ax=ax)
        thanh_mau.set_label("So thuong vong (nguoi)")

        # set_xticks: chon vach chia; labels= dat chu cho tung vach
        ax.set_xticks(
            range(len(du_lieu.columns)),
            labels=du_lieu.columns
        )
        ax.set_yticks(
            range(len(du_lieu.index)),
            labels=TEN_THU[:len(du_lieu.index)]
        )

        ax.set_xlabel("Gio trong ngay (0-23)")
        ax.set_ylabel("Thu trong tuan")
        ax.set_title("H1. So thuong vong theo thu va gio, GB 2023-2025")

# =====================================================================
# H2, H3, H4 - BIEU DO COT NGANG CHO TUNG YEU TO
# =====================================================================
class BieuDoCotYeuTo(BieuDo):
    """Ve bieu do cot ngang the hien ty le cao diem cua cac nhom.
    
    Moi bieu do ung voi mot yeu to, vi du: nhom nguoi, loai duong
    hoac loai nut giao.

    Cac nhom duoc xep hang co mau dam, cac nhom khong duoc xep hang
    co mau nhat. Duong thang dung the hien ty le chung.

    Tham so:
        ten_tep, dpi, kich_thuoc: giong BieuDo.
        yeu_to: ten yeu to can ve, vd "nhom_nguoi".
    """

    BANG_CAN = "b2"
    def __init__(self, ten_tep: str, dpi: int, kich_thuoc: list[float], yeu_to: str) -> None:
        super().__init__(ten_tep, dpi, kich_thuoc)
        self._yeu_to = yeu_to

    def ve(self, ax: plt.Axes, du_lieu: pd.DataFrame) -> None:
        """Ve ty le cao diem cua cac nhom thuoc mot yeu to.

        Tham so:
            ax: Vung truc dung de ve bieu do.
            du_lieu: Bang b2, gom cac cot yeu_to, nhom,
                so_thuong_vong, ty_le_cao_diem va trong_xep_hang.

        Tra ve:
            None.
        """
        # Chi lay cac nhom thuoc yeu to dang can ve.
        bang = du_lieu[du_lieu["yeu_to"] == self._yeu_to].copy()
        
        # Sap xep tang dan de nhom co ty le cao nhat nam o tren.
        bang = bang.sort_values("ty_le_cao_diem").reset_index(drop=True)

        # Neu yeu to khong co du lieu thi hien thong bao tren bieu do.
        if bang.empty:
            ax.text(0.5, 0.5, "Khong co du lieu", ha="center", va="center",
                      transform=ax.transAxes)
            ax.set_title(
                f"Ty le thuong vong trong gio cao diem theo "
                f"{self._yeu_to.replace('_', ' ')}"
            )
            return None
        
        # Tach cac nhom duoc xep hang va khong duoc xep hang.
        trong = bang[bang["trong_xep_hang"]]
        ngoai = bang[~bang["trong_xep_hang"]]
        
        # Nhom duoc xep hang dung mau dam.
        if not trong.empty:
            ax.barh(trong.index, trong["ty_le_cao_diem"], color="tab:blue", 
                      label="Nhom duoc xep hang")
        
        # Nhom khong duoc xep hang dung mau nhat.
        if not ngoai.empty:
            ax.barh(ngoai.index, ngoai["ty_le_cao_diem"], color="lightgray", 
                      label="Nhom khong duoc xep hang")
        
        # Hien ten cac nhom tren truc doc.
        ax.set_yticks(bang.index, labels=bang["nhom"])

        # Tinh ty le chung co trong so theo so thuong vong cua tung nhom.
        tong_so_thuong_vong = bang["so_thuong_vong"].sum()
        if tong_so_thuong_vong > 0:
            so_thuong_vong_cao_diem = (bang["so_thuong_vong"] * bang["ty_le_cao_diem"] / 100).sum()
            ty_le_chung = so_thuong_vong_cao_diem / tong_so_thuong_vong * 100
    
            # Ve duong thang the hien ty le chung.
            ax.axvline(ty_le_chung, color="black", linestyle="--",
                     label=f"Ty le chung cac nhom tren hinh: {ty_le_chung:.1f}%")
        
        # Dat ten truc va tieu de bieu do.
        ax.set_xlim(left=0)
        ax.set_xlabel("Ty le thuong vong trong gio cao diem (%)")
          
        ten_yeu_to = self._yeu_to.replace("_", " ")
        ax.set_ylabel(ten_yeu_to.capitalize())
        ax.set_title(f"Ty le thuong vong trong gio cao diem theo {ten_yeu_to}")
        
        # Them chu giai
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=3)
        

def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    pass