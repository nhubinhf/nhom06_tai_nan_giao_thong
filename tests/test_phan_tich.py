import sys
from pathlib import Path

import pandas as pd
import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from tai_nan_giao_thong.cau_hinh import CauHinh
from tai_nan_giao_thong.lop_co_so import ThieuCotError
from tai_nan_giao_thong.phan_tich import MaTranGioTuan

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


def quy_tac_phan_tich() -> dict:
    """Lay khoi phan_tich cua cau hinh mau."""
    quy_tac = CauHinh.mac_dinh().lay("phan_tich")
    assert isinstance(quy_tac, dict)
    return quy_tac


# =====================================================================
# MUC 2 - MaTranGioTuan
# Nguoi viet: Khanh An | Buoc 6 (kiem cho code buoc 2)
# =====================================================================

def test_ma_tran_gio_tuan_tong_bang_so_dong() -> None:
    lop = MaTranGioTuan(quy_tac_phan_tich())
    bang = doc_bang_sach_mau()

    ma_tran = lop.tinh(bang)

    # Kiem tra kich thuoc ma tran 7 ngay x 24 gio.
    assert ma_tran.shape == (7, 24)

    # Tong so thuong vong trong ma tran phai bang so dong du lieu.
    assert ma_tran.values.sum() == len(bang)

    # Kiem tra o co so thuong vong cao nhat.
    assert lop.o_dong_nhat(ma_tran) == {
        "thu": 0,
        "gio": 17,
        "so_thuong_vong": 2
    }

    # Kiem tra ty le thuong vong trong gio cao diem.
    assert lop.ty_le_cao_diem(bang) == 55.0


@pytest.mark.parametrize("cot_thieu", ["thu", "gio"])
def test_ma_tran_gio_tuan_thieu_cot_thoi_gian(
    cot_thieu: str
) -> None:
    lop = MaTranGioTuan(quy_tac_phan_tich())
    bang = doc_bang_sach_mau().drop(columns=cot_thieu)

    with pytest.raises(ThieuCotError):
        lop.tinh(bang)