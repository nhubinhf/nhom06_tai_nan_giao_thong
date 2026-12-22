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
        # vmin=0: thang mau bat dau tu 0, giong nguyen tac "cot bat dau tu 0"
        anh = ax.imshow(
            du_lieu.values,
            aspect="auto",
            cmap="YlOrRd",
            vmin=0
        )

        # Thanh mau la chu giai cua bieu do nhiet
        thanh_mau = ax.figure.colorbar(anh, ax=ax)
        thanh_mau.set_label("So thuong vong (nguoi)")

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
def tinh_ty_le_chung(bang: pd.DataFrame) -> float:
    """Ty le cao diem chung cua cac nhom trong bang (co trong so theo so thuong vong).

    Tham so:
        bang: mot phan cua b2 (cot so_thuong_vong, ty_le_cao_diem).
    Tra ve:
        Ty le chung, don vi %.
    """
    so_cao_diem = (bang["so_thuong_vong"] * bang["ty_le_cao_diem"] / 100).sum()
    return so_cao_diem / bang["so_thuong_vong"].sum() * 100

class BieuDoYeuTo(BieuDo):
    """Lop cha cua cac bieu do ve MOT yeu to (h2, h3, h4), doc bang b2.

    Tham so:
        ten_tep, dpi, kich_thuoc, mau: giong BieuDo.
        yeu_to: ten yeu to can ve.
        nhan: ten hien tren hinh.
    """

    BANG_CAN = "b2"

    def __init__(self, ten_tep: str, dpi: int, kich_thuoc: list[float], mau: dict | None,
                 yeu_to: str, nhan: str) -> None:
        super().__init__(ten_tep, dpi, kich_thuoc, mau)
        self._yeu_to = yeu_to
        self._nhan = nhan

    @property
    def so_hinh(self) -> str:
        """So hinh lay tu ten tep."""
        return self.ten_tep[:2].upper()

    def lay_bang(self, du_lieu: pd.DataFrame) -> pd.DataFrame:
        """Loc b2 lay cac nhom cua yeu to dang ve.

        Tham so:
            du_lieu: bang b2.
        Tra ve:
            Bang con cua yeu to, giu nguyen thu tu dong.
        Ngoai le:
            LoiDuLieu: khi b2 khong co nhom nao cua yeu to nay.
        """
        bang = du_lieu[du_lieu["yeu_to"] == self._yeu_to]
        if bang.empty:
            raise LoiDuLieu(f"Bang b2 khong co nhom nao cua yeu to {self._yeu_to}")
        return bang

class BieuDoQueKeo(BieuDoYeuTo):
    """Bieu do que keo ngang: moi nhom lech bao nhieu diem % so voi ty le chung.

    Hai nhom cao nhat va thap nhat (trong cac nhom duoc xep hang) to mau nhan manh.
    """

    def ve(self, ax: plt.Axes, du_lieu: pd.DataFrame) -> None:
        """Ve que keo cho yeu to cua hinh.

        Tham so:
            ax: o ve.
            du_lieu: bang b2.
        Tra ve:
            None.
        """
        mau = self._mau
        bang = self.lay_bang(du_lieu)
        ty_le_chung = tinh_ty_le_chung(bang)
        bang = bang.sort_values("ty_le_cao_diem").reset_index(drop=True)  # cao nhat o tren
        trong = bang[bang["trong_xep_hang"]]

        for i in bang.index:
            dong = bang.loc[i]
            lech = dong["ty_le_cao_diem"] - ty_le_chung
            # Chon mau: nhom khong xep hang -> xam; cao nhat / thap nhat -> nhan manh
            if not dong["trong_xep_hang"]:
                mau_que = mau["xam"]
            elif dong["ty_le_cao_diem"] in (trong["ty_le_cao_diem"].max(),
                                            trong["ty_le_cao_diem"].min()):
                mau_que = mau["nhan_manh"]
            else:
                mau_que = mau["chinh"]
            # que = doan thang tu 0 den do lech (hlines), keo = cham tron (scatter)
            ax.hlines(i, 0, lech, color=mau_que, linewidth=4)
            ax.scatter(lech, i, s=260, color=mau_que, edgecolor=mau["nen"], linewidth=2,
                       zorder=3)
            # ghi ty le that canh cham, ben trai neu lech am
            if lech >= 0:
                ax.text(lech + 0.45, i, f"{dong['ty_le_cao_diem']:.1f}%", va="center",
                        ha="left", fontweight="bold")
            else:
                ax.text(lech - 0.45, i, f"{dong['ty_le_cao_diem']:.1f}%", va="center",
                        ha="right", fontweight="bold")

        ax.axvline(0, color=mau["chu"], linewidth=1.2)  # vach 0 = ty le chung 
        ax.set_yticks(bang.index, labels=bang["nhom"])
        gioi_han = (bang["ty_le_cao_diem"] - ty_le_chung).abs().max() + 3
        ax.set_xlim(-gioi_han, gioi_han)
        ax.set_xlabel(f"Lech so voi ty le chung {ty_le_chung:.1f}% (diem %)")

        # Chu giai: ve 3 cham rong (khong co diem) chi de lay label
        ax.scatter([], [], s=100, color=mau["nhan_manh"], label="Cao nhat / thap nhat")
        ax.scatter([], [], s=100, color=mau["chinh"], label="Nhom duoc xep hang khac")
        ax.scatter([], [], s=100, color=mau["xam"], label="Khong xep hang (it dong / khong ro)")
        ax.legend(loc="lower right", frameon=False)

        cao = trong.loc[trong["ty_le_cao_diem"].idxmax()]
        thap = trong.loc[trong["ty_le_cao_diem"].idxmin()]
        ax.set_title(f"{self.so_hinh}. {self._nhan}: {cao['nhom']} cao hon muc chung "
                     f"{cao['ty_le_cao_diem'] - ty_le_chung:.1f} diem, {thap['nhom']} thap hon "
                     f"{ty_le_chung - thap['ty_le_cao_diem']:.1f} diem",
                     fontweight="bold", loc="left")        

def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    pass
