import pandas as pd

from .lop_co_so import ThieuCotError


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