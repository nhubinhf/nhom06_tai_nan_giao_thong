import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from tai_nan_giao_thong.bieu_do import BieuDoNhietGioTuan
from tai_nan_giao_thong.cau_hinh import CauHinh
from tai_nan_giao_thong.lop_co_so import LoiDuLieu
from tai_nan_giao_thong.phan_tich import BoPhanTich


THU_MUC_MAU = Path(__file__).resolve().parent / "du_lieu_mau"


@pytest.fixture(autouse=True)
def dung_cau_hinh_mau(monkeypatch: pytest.MonkeyPatch) -> Path:
    """Moi kiem thu dung cau_hinh_mau.yaml, khong doc data/."""
    tep = THU_MUC_MAU / "cau_hinh_mau.yaml"
    monkeypatch.setenv("STATS19_CAU_HINH", str(tep))
    return tep


def doc_bang_sach_mau() -> pd.DataFrame:
    """Doc bang sach mau 20 dong."""
    return pd.read_csv(THU_MUC_MAU / "bang_sach_mau.csv")


def tinh_bang_mau() -> dict[str, pd.DataFrame]:
    """Tinh b1, b2, b3 tu bang sach mau."""
    return BoPhanTich.tu_cau_hinh(
        CauHinh.mac_dinh()
    ).tinh_cac_bang(doc_bang_sach_mau())


# =====================================================================
# BieuDoNhietGioTuan
# Nguoi viet: Khanh An | Buoc 6 (kiem cho code buoc 4)
# =====================================================================

def test_bieu_do_nhiet_gio_tuan_dung_150_dpi(tmp_path: Path) -> None:
    """Kiem tra bieu do nhiet gio tuan duoc luu dung kich thuoc va DPI."""
    bieu_do = BieuDoNhietGioTuan("h1_thu.png", 150, [10, 6])

    tep = bieu_do.luu(tinh_bang_mau()["b1"], tmp_path)

    # Kiem tra tep PNG duoc tao dung vi tri.
    assert tep == tmp_path / "h1_thu.png"
    assert tep.is_file()

    # Kiem tra kich thuoc anh: 10 x 6 inch, 150 DPI.
    anh = plt.imread(tep)
    assert anh.shape[:2] == (900, 1500)

    # Kiem tra hinh da duoc dong sau khi luu.
    assert plt.get_fignums() == []


def test_bieu_do_nhiet_gio_tuan_bang_rong(tmp_path: Path) -> None:
    """Kiem tra du lieu rong phat sinh LoiDuLieu va khong tao tep."""
    bieu_do = BieuDoNhietGioTuan("h1_thu.png", 150, [10, 6])

    with pytest.raises(LoiDuLieu):
        bieu_do.luu(pd.DataFrame(), tmp_path)

    # Loi xay ra thi khong de lai tep PNG.
    assert list(tmp_path.iterdir()) == []

    # Kiem tra khong con hinh nao mo.
    assert plt.get_fignums() == []
def test_bieu_do_que_keo_luu_png(tmp_path: Path) -> None:
    bieu_do = BieuDoQueKeo("h2_thu.png", 150, [8, 5], lay_mau(), "nhom_nguoi", "Nhom nguoi")
    tep = bieu_do.luu(tinh_bang_mau()["b2"], tmp_path)
    assert tep == tmp_path / "h2_thu.png"
    assert plt.get_fignums() == []


def test_bieu_do_que_keo_sai_yeu_to(tmp_path: Path) -> None:
    bieu_do = BieuDoQueKeo("h2_thu.png", 150, [8, 5], lay_mau(), "khong_co", "Khong co")
    with pytest.raises(LoiDuLieu):
        bieu_do.luu(tinh_bang_mau()["b2"], tmp_path)
    assert plt.get_fignums() == []
