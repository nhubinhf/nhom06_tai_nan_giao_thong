"""Nam bieu do cua do an va lop ve toan bo bieu do."""

import logging
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import BieuDo, CauHinhError, LoiDuLieu
from .phan_tich import TEN_THU, BoPhanTich


# =====================================================================
# Nguoi phu trach: Pham Khanh An
# Noi dung: lop BieuDoNhietGioTuan (H1), bieu do nhiet thu x gio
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
# Nguoi phu trach: Le Hoang Chi Mai
# Noi dung: ham tinh_ty_le_chung, lop BieuDoYeuTo va BieuDoQueKeo (H2)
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
        """So hinh lay tu ten tep.

        Tra ve:
            Chuoi so hinh, vd "H2".
        """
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
            # Que = doan thang tu 0 den do lech (hlines), keo = cham tron (scatter)
            ax.hlines(i, 0, lech, color=mau_que, linewidth=4)
            ax.scatter(lech, i, s=260, color=mau_que, edgecolor=mau["nen"], linewidth=2,
                       zorder=3)
            # Ghi ty le that canh cham, ben trai neu lech am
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
        ax.set_ylabel(self._nhan)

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


# =====================================================================
# Nguoi phu trach: Lam Kha Ngan
# Noi dung: lop BieuDoCotDamNhat (H3), cot ngang dam nhat
# =====================================================================
class BieuDoCotDamNhat(BieuDoYeuTo):
    """Bieu do cot ngang da sap xep, to dam dan theo ty le va kem vach ty le chung."""

    def ve(self, ax: plt.Axes, du_lieu: pd.DataFrame) -> None:
        """Ve bieu do cot ngang cho tung yeu to tu bang du lieu dau vao.

        Tham so:
            ax: o ve.
            du_lieu: bang b2.

        Tra ve:
            None.
        """
        mau = self._mau
        bang = self.lay_bang(du_lieu)
        ty_le_chung = tinh_ty_le_chung(bang)
        # Sap tang dan de cot cao nhat nam tren cung khi ve truc ngang
        bang = bang.sort_values("ty_le_cao_diem").reset_index(drop=True)
        trong = bang[bang["trong_xep_hang"]]
        thap_nhat = trong["ty_le_cao_diem"].min()
        cao_nhat = trong["ty_le_cao_diem"].max()

        # Lay mau tu thang mau: 0.35 (nhat) cho nhom thap nhat -> 0.95 (dam) cho cao nhat
        thang_mau = plt.get_cmap(mau["bang_mau"])
        cac_mau = []
        for i in bang.index:
            if not bang.loc[i, "trong_xep_hang"]:
                cac_mau.append(mau["xam"])
            elif cao_nhat == thap_nhat:
                cac_mau.append(thang_mau(0.95))
            else:
                vi_tri = (bang.loc[i, "ty_le_cao_diem"] - thap_nhat) / (cao_nhat - thap_nhat)
                cac_mau.append(thang_mau(0.35 + 0.6 * vi_tri))
        ax.barh(bang.index, bang["ty_le_cao_diem"], color=cac_mau, height=0.65)

        # Ghi so % ben trong dau cot: chu trang tren cot dam, chu dam tren cot xam
        for i in bang.index:
            mau_chu = "white"
            if not bang.loc[i, "trong_xep_hang"]:
                mau_chu = mau["chu"]
            ax.text(bang.loc[i, "ty_le_cao_diem"] - 0.6, i,
                    f"{bang.loc[i, 'ty_le_cao_diem']:.1f}%", va="center", ha="right",
                    color=mau_chu, fontweight="bold")

        ax.axvline(ty_le_chung, color=mau["nhan_manh"], linestyle="--", linewidth=1.8,
                   label=f"Ty le chung {ty_le_chung:.1f}%")
        # Cot do dai 0 chi de tao o mau xam cho chu thich (khong hien tren hinh)
        ax.barh([0], [0], color=mau["xam"], label="Khong xep hang (it dong / khong ro)")
        # Dat chu thich ngay duoi truc x, khong de len cot
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, frameon=False,
                  fontsize=9)
        ax.set_yticks(bang.index, labels=bang["nhom"])
        ax.set_xlim(0, cao_nhat + 5)  # truc bat dau tu 0
        ax.set_xlabel("Ty le thuong vong trong gio cao diem (%)")
        ax.set_ylabel(self._nhan)
        ax.set_title(f"{self.so_hinh}. {self._nhan}: nhom cao nhat va thap nhat\n"
                     f"chenh {cao_nhat - thap_nhat:.1f} diem %", fontweight="bold", loc="left")


# =====================================================================
# Nguoi phu trach: Pham Khanh An
# Noi dung: lop BieuDoCotChong (H4), cot chong 100%
# =====================================================================
class BieuDoCotChong(BieuDoYeuTo):
    """Cot dung chong 100%: phan dam la % thuong vong trong gio cao diem cua nhom."""

    def ve(self, ax: plt.Axes, du_lieu: pd.DataFrame) -> None:
        """Ve cot chong cho cac nhom duoc xep hang cua yeu to.

        Tham so:
            ax: o ve.
            du_lieu: bang b2.

        Tra ve:
            None.
        """
        mau = self._mau
        bang = self.lay_bang(du_lieu)
        bang = bang[bang["trong_xep_hang"]]
        bang = bang.sort_values(
            "ty_le_cao_diem",
            ascending=False
        ).reset_index(drop=True)

        ax.bar(
            bang.index,
            bang["ty_le_cao_diem"],
            color=mau["chinh"],
            width=0.6,
            label="Trong gio cao diem"
        )

        ax.bar(
            bang.index,
            100 - bang["ty_le_cao_diem"],
            bottom=bang["ty_le_cao_diem"],
            color=mau["nen_cot"],
            width=0.6,
            label="Ngoai gio cao diem"
        )

        for i in bang.index:
            ax.text(
                i,
                bang.loc[i, "ty_le_cao_diem"] / 2,
                f"{bang.loc[i, 'ty_le_cao_diem']:.1f}%",
                ha="center",
                color="white",
                fontweight="bold",
                fontsize=13
            )

            ax.text(
                i,
                102,
                f"{bang.loc[i, 'so_thuong_vong']:,} nguoi",
                ha="center",
                fontsize=9,
                color=mau["truc"]
            )

        ax.set_xticks(bang.index, labels=bang["nhom"])
        ax.set_ylim(0, 108)
        ax.set_ylabel(
            f"% thuong vong cua tung nhom ({self._nhan.lower()})"
        )
        ax.set_xlabel(self._nhan)
        ax.legend(
            loc="upper center",
            bbox_to_anchor=(0.5, -0.1),
            ncol=2,
            frameon=False
        )

        chenh = (
            bang["ty_le_cao_diem"].max()
            - bang["ty_le_cao_diem"].min()
        )

        ax.set_title(
            f"{self.so_hinh}. {self._nhan}: phan trong gio cao diem cua cac nhom "
            f"(chenh {chenh:.1f} diem %)",
            fontweight="bold",
            loc="left"
        )


# =====================================================================
# Nguoi phu trach: Le Hoang Chi Mai
# Noi dung: lop BieuDoKetLuan (H5), so sanh ba yeu to
# =====================================================================
class BieuDoKetLuan(BieuDo):
    """Moi yeu to mot hang: thanh noi nhom thap nhat voi cao nhat, ghi to do chenh lech.

    Thanh cang dai, yeu to cang lam muc tap trung gio cao diem thay doi nhieu.

    Tham so:
        ten_tep, dpi, kich_thuoc, mau: giong BieuDo.
        cac_nhan: tu dien ten yeu to -> ten hien tren hinh.
    """

    BANG_CAN = "b2"

    def __init__(self, ten_tep: str, dpi: int, kich_thuoc: list[float], mau: dict | None,
                 cac_nhan: dict[str, str]) -> None:
        super().__init__(ten_tep, dpi, kich_thuoc, mau)
        self._cac_nhan = dict(cac_nhan)

    def ve(self, ax: plt.Axes, du_lieu: pd.DataFrame) -> None:
        """Ve thanh noi cho cac yeu to, yeu to chenh nhieu nhat o tren cung.

        Tham so:
            ax: o ve.
            du_lieu: bang b2.

        Tra ve:
            None.
        """
        mau = self._mau
        trong = du_lieu[du_lieu["trong_xep_hang"]]
        cao = trong.groupby("yeu_to")["ty_le_cao_diem"].max()
        thap = trong.groupby("yeu_to")["ty_le_cao_diem"].min()
        chenh = (cao - thap).sort_values()  # tang dan -> yeu to chenh nhieu nhat ve o tren
        cac_yeu_to = list(chenh.index)
        mau_hang = [mau["nhat"], mau["phu"], mau["chinh"]]  # hang 3, 2, 1

        for i in range(len(cac_yeu_to)):
            ten = cac_yeu_to[i]
            m = mau_hang[i % 3]
            la_dau = i == len(cac_yeu_to) - 1   # hang tren cung = chenh nhieu nhat
            nhom = trong[trong["yeu_to"] == ten]
            ax.plot([thap[ten], cao[ten]], [i, i], color=m, linewidth=14, alpha=0.3,
                    solid_capstyle="round")
            ax.scatter(nhom["ty_le_cao_diem"], [i] * len(nhom), s=70, color=mau["nen"],
                       edgecolor=m, linewidth=2, zorder=3)
            vien = mau["nhan_manh"] if la_dau else mau["nen"]
            ax.scatter([thap[ten], cao[ten]], [i, i], s=220, color=m, edgecolor=vien,
                       linewidth=2.5, zorder=4)
            ten_cao = nhom.loc[nhom["ty_le_cao_diem"].idxmax(), "nhom"]
            ten_thap = nhom.loc[nhom["ty_le_cao_diem"].idxmin(), "nhom"]
            ax.annotate(f"{ten_cao}\n{cao[ten]:.1f}%", (cao[ten], i), xytext=(0, 16),
                        textcoords="offset points", ha="center", va="bottom", fontsize=9)
            ax.annotate(f"{ten_thap}\n{thap[ten]:.1f}%", (thap[ten], i), xytext=(0, -16),
                        textcoords="offset points", ha="center", va="top", fontsize=9)
            # So chenh lech ghi to ben phai; yeu to dung dau to mau nhan manh
            mau_so = mau["nhan_manh"] if la_dau else m
            ax.annotate(f"{chenh[ten]:.1f}", (1.01, i), xycoords=("axes fraction", "data"),
                        va="center", ha="left", fontsize=24, fontweight="bold", color=mau_so)

        ty_le_chung = tinh_ty_le_chung(trong)
        ax.axvline(ty_le_chung, color=mau["nhan_manh"], linestyle=":", linewidth=1.5,
                   label=f"Ty le chung {ty_le_chung:.1f}%")
        ax.legend(loc="lower right", frameon=False, fontsize=9)
        ax.set_yticks(range(len(cac_yeu_to)),
                      labels=[self._cac_nhan.get(ten, ten) for ten in cac_yeu_to],
                      fontweight="bold")
        ax.tick_params(axis="y", length=0)
        ax.spines["left"].set_visible(False)
        truc_tu = int(thap.min()) - 4
        ax.set_xlim(truc_tu, cao.max() + 3)
        ax.set_ylim(-0.8, len(cac_yeu_to) - 0.2)
        ax.set_xlabel(f"Ty le thuong vong roi vao gio cao diem (%) - truc bat dau tu {truc_tu}%")
        ax.set_ylabel("Yeu to")
        ax.set_title("H5. Ket luan: yeu to nao lam muc tap trung gio cao diem thay doi nhieu nhat?"
                     "\n(so ben phai = chenh lech giua nhom cao nhat va thap nhat, diem %)",
                     fontweight="bold", loc="left")


# =====================================================================
# Nguoi phu trach: Nguyen Thi Nhu Binh
# Noi dung: lop BoVeBieuDo va ham ve_bieu_do, ve du 5 hinh
# =====================================================================
class BoVeBieuDo:
    """Tinh cac bang ket qua roi ve lan luot moi bieu do.

    Tham so:
        phan_tich: doi tuong BoPhanTich, dung de tinh b1, b2.
        cac_bieu_do: danh sach bieu do, ve theo thu tu.
    """

    def __init__(self, phan_tich: BoPhanTich, cac_bieu_do: list[BieuDo]) -> None:
        self._phan_tich = phan_tich
        self._cac_bieu_do = list(cac_bieu_do)
        self._log = logging.getLogger(f"{__name__}.{type(self).__name__}")

    @classmethod
    def tu_cau_hinh(cls, cau_hinh: CauHinh) -> "BoVeBieuDo":
        """Dung 5 bieu do theo khoi bieu_do va phan_tich.yeu_to cua cau hinh.

        Tham so:
            cau_hinh: cau hinh dang dung.

        Tra ve:
            Doi tuong BoVeBieuDo.

        Ngoai le:
            CauHinhError: khi khoi bieu_do hoac phan_tich.yeu_to sai kieu.
        """
        quy_tac = cau_hinh.lay("bieu_do")
        yeu_to = cau_hinh.lay("phan_tich.yeu_to")
        if not isinstance(quy_tac, dict) or not isinstance(yeu_to, dict):
            raise CauHinhError("Khoi bieu_do va phan_tich.yeu_to phai la tu dien")

        dpi = quy_tac["dpi"]
        kich_thuoc = quy_tac["kich_thuoc"]
        tep = quy_tac["tep"]
        mau = quy_tac["mau"]
        theo_hinh = quy_tac["yeu_to_theo_hinh"]

        cac_nhan = {}
        for ten in yeu_to:
            cac_nhan[ten] = yeu_to[ten].get("nhan", ten)

        cac_bieu_do: list[BieuDo] = [BieuDoNhietGioTuan(tep["h1"], dpi, kich_thuoc)]
        cac_lop = {"h2": BieuDoQueKeo, "h3": BieuDoCotDamNhat, "h4": BieuDoCotChong}
        for ten_hinh in ["h2", "h3", "h4"]:
            ten_yeu_to = theo_hinh[ten_hinh]
            if ten_yeu_to not in yeu_to:
                raise CauHinhError(f"bieu_do.yeu_to_theo_hinh.{ten_hinh} = {ten_yeu_to} "
                                   "khong co trong phan_tich.yeu_to")
            lop = cac_lop[ten_hinh]
            cac_bieu_do.append(lop(tep[ten_hinh], dpi, kich_thuoc, mau, ten_yeu_to,
                                   cac_nhan[ten_yeu_to]))
        cac_bieu_do.append(BieuDoKetLuan(tep["h5"], dpi, kich_thuoc, mau, cac_nhan))

        return cls(BoPhanTich.tu_cau_hinh(cau_hinh), cac_bieu_do)

    def ve(self, df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
        """Ve tat ca bieu do vao thu_muc_ra.

        Tham so:
            df: bang du lieu da lam sach.
            thu_muc_ra: thu muc luu tep png.

        Tra ve:
            Danh sach duong dan cac tep png, theo thu tu h1 den h5.

        Ngoai le:
            ThieuCotError, LoiDuLieu: khi bang khong phan tich duoc.
        """
        cac_bang = self._phan_tich.tinh_cac_bang(df)
        cac_tep = []
        for bieu_do in self._cac_bieu_do:
            bang = cac_bang[bieu_do.BANG_CAN]
            cac_tep.append(bieu_do.luu(bang, thu_muc_ra))
        self._log.info(f"Ve xong {len(cac_tep)} bieu do vao {Path(thu_muc_ra).name}/")
        return cac_tep

    def __len__(self) -> int:
        """So bieu do se ve."""
        return len(self._cac_bieu_do)

    def __repr__(self) -> str:
        cac_tep = [bieu_do.ten_tep for bieu_do in self._cac_bieu_do]
        return f"BoVeBieuDo(cac_bieu_do={cac_tep})"


def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    """Ve cac bieu do ket qua va luu thanh tep png trong thu_muc_ra.

    Tham so:
        df: bang du lieu da lam sach.
        thu_muc_ra: thu muc luu tep png.

    Tra ve:
        Danh sach duong dan cac tep png da luu.

    Ngoai le:
        ThieuCotError: khi df thieu cot can dung.
        LoiDuLieu: khi df rong hoac cot thu / gio toan gia tri thieu.
    """
    bo_ve = BoVeBieuDo.tu_cau_hinh(CauHinh.mac_dinh())
    return bo_ve.ve(df, thu_muc_ra)
