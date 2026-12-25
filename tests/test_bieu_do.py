"""Kiem thu khau ve bieu do."""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import pytest

THU_MUC_SRC = Path(__file__).resolve().parents[1] / "src"
THU_MUC_MAU = Path(__file__).resolve().parent / "du_lieu_mau"


# =====================================================================
# Nguoi phu trach: Pham Khanh An
# Noi dung: ham dung chung cho cac kiem thu bieu do
# =====================================================================
@pytest.fixture(autouse=True)
def dung_cau_hinh_mau(monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.syspath_prepend(str(THU_MUC_SRC))
    tep = THU_MUC_MAU / "cau_hinh_mau.yaml"
    monkeypatch.setenv("STATS19_CAU_HINH", str(tep))
    return tep


def doc_bang_sach_mau() -> pd.DataFrame:
    return pd.read_csv(THU_MUC_MAU / "bang_sach_mau.csv")


def tinh_bang_mau() -> dict[str, pd.DataFrame]:
    from tai_nan_giao_thong.cau_hinh import CauHinh
    from tai_nan_giao_thong.phan_tich import BoPhanTich

    return BoPhanTich.tu_cau_hinh(
        CauHinh.mac_dinh()
    ).tinh_cac_bang(doc_bang_sach_mau())


# =====================================================================
# Nguoi phu trach: Lam Kha Ngan
# Noi dung: ham lay_mau, kiem thu ve_bieu_do, BieuDo, BieuDoCotDamNhat (H3)
# =====================================================================
def lay_mau() -> dict:
    """Bang mau tong lanh trong cau_hinh_mau.yaml."""
    from tai_nan_giao_thong.cau_hinh import CauHinh

    return CauHinh.mac_dinh().lay("bieu_do.mau")


def test_ve_bieu_do_tra_ve_du_tep(tmp_path: Path) -> None:
    from tai_nan_giao_thong import ve_bieu_do

    cac_tep = ve_bieu_do(doc_bang_sach_mau(), tmp_path)

    assert [tep.name for tep in cac_tep] == [
        "h1_nhiet_gio_tuan.png",
        "h2_nhom_nguoi.png",
        "h3_loai_nut_giao.png",
        "h4_loai_duong.png",
        "h5_ket_luan_yeu_to.png",
    ]

    for tep in cac_tep:
        assert tep.is_file()
        assert tep.parent == tmp_path


def test_ve_bieu_do_bang_rong(tmp_path: Path) -> None:
    from tai_nan_giao_thong import ve_bieu_do
    from tai_nan_giao_thong.lop_co_so import LoiDuLieu

    bang_rong = doc_bang_sach_mau().head(0)

    with pytest.raises(LoiDuLieu):
        ve_bieu_do(bang_rong, tmp_path)

    assert list(tmp_path.iterdir()) == []


def test_bieu_do_thieu_ve() -> None:
    from tai_nan_giao_thong.lop_co_so import BieuDo

    class BieuDoChuaVe(BieuDo):
        BANG_CAN = "b1"

    with pytest.raises(TypeError):
        BieuDoChuaVe("thu.png", 150, [4, 3])


def test_bieu_do_cot_dam_nhat_luu_png(tmp_path: Path) -> None:
    from tai_nan_giao_thong.bieu_do import BieuDoCotDamNhat

    bieu_do = BieuDoCotDamNhat(
        "h3_thu.png",
        150,
        [8, 5],
        lay_mau(),
        "loai_nut_giao",
        "Loai nut giao",
    )

    tep = bieu_do.luu(tinh_bang_mau()["b2"], tmp_path)

    assert tep.is_file()


# =====================================================================
# Nguoi phu trach: Pham Khanh An
# Noi dung: kiem thu BieuDoNhietGioTuan (H1) va BieuDoCotChong (H4)
# =====================================================================
def test_bieu_do_nhiet_gio_tuan_dung_150_dpi(tmp_path: Path) -> None:
    from tai_nan_giao_thong.bieu_do import BieuDoNhietGioTuan

    bieu_do = BieuDoNhietGioTuan("h1_thu.png", 150, [10, 6])

    tep = bieu_do.luu(tinh_bang_mau()["b1"], tmp_path)

    assert tep == tmp_path / "h1_thu.png"
    assert tep.is_file()

    anh = plt.imread(tep)
    assert anh.shape[:2] == (900, 1500)

    assert plt.get_fignums() == []


def test_bieu_do_nhiet_gio_tuan_bang_rong(tmp_path: Path) -> None:
    from tai_nan_giao_thong.bieu_do import BieuDoNhietGioTuan
    from tai_nan_giao_thong.lop_co_so import LoiDuLieu

    bieu_do = BieuDoNhietGioTuan("h1_thu.png", 150, [10, 6])

    with pytest.raises(LoiDuLieu):
        bieu_do.luu(pd.DataFrame(), tmp_path)

    assert list(tmp_path.iterdir()) == []
    assert plt.get_fignums() == []


def test_bieu_do_cot_chong_luu_png(tmp_path: Path) -> None:
    from tai_nan_giao_thong.bieu_do import BieuDoCotChong

    bieu_do = BieuDoCotChong(
        "h4_thu.png", 150, [10, 6], lay_mau(), "loai_duong", "Loai duong"
    )

    tep = bieu_do.luu(tinh_bang_mau()["b2"], tmp_path)

    anh = plt.imread(tep)
    assert anh.shape[:2] == (900, 1500)


# =====================================================================
# Nguoi phu trach: Le Hoang Chi Mai
# Noi dung: kiem thu BieuDoQueKeo (H2) va BieuDoKetLuan (H5)
# =====================================================================
def test_bieu_do_que_keo_luu_png(tmp_path: Path) -> None:
    from tai_nan_giao_thong.bieu_do import BieuDoQueKeo

    bieu_do = BieuDoQueKeo(
        "h2_thu.png", 150, [8, 5], lay_mau(), "nhom_nguoi", "Nhom nguoi"
    )

    tep = bieu_do.luu(tinh_bang_mau()["b2"], tmp_path)

    assert tep == tmp_path / "h2_thu.png"
    assert plt.get_fignums() == []


def test_bieu_do_que_keo_sai_yeu_to(tmp_path: Path) -> None:
    from tai_nan_giao_thong.bieu_do import BieuDoQueKeo
    from tai_nan_giao_thong.lop_co_so import LoiDuLieu

    bieu_do = BieuDoQueKeo(
        "h2_thu.png", 150, [8, 5], lay_mau(), "khong_co", "Khong co"
    )

    with pytest.raises(LoiDuLieu):
        bieu_do.luu(tinh_bang_mau()["b2"], tmp_path)

    assert plt.get_fignums() == []


def test_bieu_do_ket_luan_luu_png(tmp_path: Path) -> None:
    from tai_nan_giao_thong.bieu_do import BieuDoKetLuan

    cac_nhan = {
        "nhom_nguoi": "Nhom nguoi",
        "loai_duong": "Loai duong",
        "loai_nut_giao": "Loai nut giao",
    }
    bieu_do = BieuDoKetLuan("h5_thu.png", 150, [10, 6], lay_mau(), cac_nhan)
    tep = bieu_do.luu(tinh_bang_mau()["b2"], tmp_path)

    assert tep == tmp_path / "h5_thu.png"
    assert plt.get_fignums() == []


def test_bieu_do_ket_luan_bang_rong(tmp_path: Path) -> None:
    from tai_nan_giao_thong.bieu_do import BieuDoKetLuan
    from tai_nan_giao_thong.lop_co_so import LoiDuLieu

    bieu_do = BieuDoKetLuan("h5_thu.png", 150, [10, 6], lay_mau(), {})
    with pytest.raises(LoiDuLieu):
        bieu_do.luu(pd.DataFrame(), tmp_path)
