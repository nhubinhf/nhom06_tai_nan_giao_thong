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
def test_bo_so_sanh_yeu_to_bo_nhom_nho() -> None:
    b2 = BoSoSanhYeuTo(quy_tac_phan_tich()).so_sanh(doc_bang_sach_mau())
    duong = b2[b2["yeu_to"] == "loai_duong"].set_index("nhom")
    assert not duong.loc["Dual carriageway", "trong_xep_hang"]   # 2 dong < nguong 3
    assert duong.loc["Single carriageway", "trong_xep_hang"]
    assert duong["so_thuong_vong"].sum() == 18                    # 2 o thieu khong tinh
    nguoi = b2[b2["yeu_to"] == "nhom_nguoi"].set_index("nhom")
    assert not nguoi.loc["Khac", "trong_xep_hang"]                # nhom bi loai theo ten


def test_bo_so_sanh_yeu_to_xep_hang_du_ba() -> None:
    lop = BoSoSanhYeuTo(quy_tac_phan_tich())
    b3 = lop.xep_hang(lop.so_sanh(doc_bang_sach_mau()))
    assert b3["yeu_to"].tolist() == ["nhom_nguoi", "loai_duong", "loai_nut_giao"]
    assert b3["chenh_lech"].tolist() == [58.3, 36.7, 25.0]
    assert b3["hang"].tolist() == [1, 2, 3]
