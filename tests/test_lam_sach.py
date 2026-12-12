"""Kiem thu cac buoc lam sach du lieu."""

import sys
from pathlib import Path

import pandas as pd
import pytest


SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from tai_nan_giao_thong import lam_sach, nap_du_lieu, thong_ke_lam_sach
from tai_nan_giao_thong.cau_hinh import CauHinh
from tai_nan_giao_thong.lam_sach import (
    noi_danh_sach,
    BoLoaiTrung,
)
from tai_nan_giao_thong.lop_co_so import LoiDuLieu, ThieuCotError

THU_MUC_MAU = Path(__file__).resolve().parent / "du_lieu_mau"


@pytest.fixture(autouse=True)
def dung_cau_hinh_mau(monkeypatch: pytest.MonkeyPatch) -> Path:
    """Moi kiem thu dung cau_hinh_mau.yaml, khong doc data/."""
    tep = THU_MUC_MAU / "cau_hinh_mau.yaml"
    monkeypatch.setenv("STATS19_CAU_HINH", str(tep))
    return tep


def doc_bang_mau() -> pd.DataFrame:
    """Doc bang du lieu mau, giu cac o rong thanh chuoi rong."""
    tep = THU_MUC_MAU / "bang_ghep_mau_lam_sach.csv"
    return pd.read_csv(tep, dtype=str, keep_default_na=False)


def quy_tac_lam_sach() -> dict:
    """Lay cac quy tac lam sach tu cau hinh."""
    quy_tac = CauHinh.mac_dinh().lay("lam_sach")
    assert isinstance(quy_tac, dict)
    return quy_tac

# ===================================================
# Test chung cho ham lam_sach va thong_ke_lam_sach
# ===================================================

def test_lam_sach_bang_rong() -> None:
    bang_rong = doc_bang_mau().head(0)
    with pytest.raises(LoiDuLieu):
        lam_sach(bang_rong)


def test_lam_sach_thieu_cot() -> None:
    bang = doc_bang_mau().drop(columns="date")
    with pytest.raises(ThieuCotError):
        lam_sach(bang)


def test_lam_sach_cot_toan_thieu() -> None:
    bang = doc_bang_mau()
    bang["date"] = ""
    with pytest.raises(LoiDuLieu):
        lam_sach(bang)


def test_lam_sach_khi_goi_hai_lan_thi_ket_qua_giong_nhau() -> None:
    bang = doc_bang_mau()
    assert lam_sach(bang).equals(lam_sach(bang))


def test_thong_ke_lam_sach_bat_bien() -> None:
    #   ban_ghi_trung = 1 dong (MAU0002)
    #   danh_muc_chuan_hoa = 1 o (junction_detail cua MAU0003)
    #   kieu_sai = 3 o (date 31/02 cua 2 dong MAU0004 + time 25:99 cua MAU0005)
    #   # gia_tri_thieu = 10 o (MAU0003: 1, MAU0004: 8, MAU0005: 1)
    truoc = doc_bang_mau()
    sau = lam_sach(truoc)
    assert thong_ke_lam_sach(truoc, sau) == {
        "gia_tri_thieu": 10,
        "ban_ghi_trung": 1,
        "kieu_sai": 3,
        "danh_muc_chuan_hoa": 1,
    }


def test_thong_ke_lam_sach_du_bon_khoa() -> None:
    bang = nap_du_lieu(THU_MUC_MAU)
    thong_ke = thong_ke_lam_sach(bang, lam_sach(bang))
    assert list(thong_ke) == ["gia_tri_thieu", 
                              "ban_ghi_trung", 
                              "kieu_sai",
                              "danh_muc_chuan_hoa"
                            ]
    for gia_tri in thong_ke.values():
        assert isinstance(gia_tri, int)


def test_thong_ke_lam_sach_bang_rong() -> None:
    bang_rong = doc_bang_mau().head(0)
    with pytest.raises(LoiDuLieu):
        thong_ke_lam_sach(bang_rong, bang_rong)


# ===================================================
# KIEM TRA KET QUA CUA HAM noi_danh_sach
# ===================================================

def test_noi_danh_sach_sap_xep_va_giu_ma_trung() -> None:
    """Kiem tra danh sach ma duoc sap xep va giu lai ma trung."""
    assert noi_danh_sach(pd.Series([9, 0, 9])) == "0,9,9" # so nguyen
    assert noi_danh_sach(pd.Series([9.0, 0.0, 8.0])) == "0,8,9" # so thuc co phan thap phan = 0
    assert noi_danh_sach(pd.Series(["9", "0", "3"])) == "0,3,9" # chuoi so nguyen

# ===================================================
# TEST BO LOAI TRUNG
# ===================================================

def test_bo_loai_trung_giu_ma_nho_hon() -> None:
    """Kiem tra vu trung thi giu collision_index nho hon."""
    buoc = BoLoaiTrung(quy_tac_lam_sach()["loai_trung"])

    bang = doc_bang_mau()
    ket_qua = buoc.ap_dung(bang)

    cac_ma_vu_con_lai = set(ket_qua["collision_index"])

    assert "MAU0001" in cac_ma_vu_con_lai
    assert "MAU0002" not in cac_ma_vu_con_lai
    
def test_bo_loai_trung_bo_qua_vu_thieu_toa_do() -> None:
    """Kiem tra khong loai cac vu thieu toa do khi doi chieu trung.
    
    Do khi ca 2 vu thieu toa do giong het nhau thi khong the khang dinh 2 vu do trung nhau.
    """
    bang = doc_bang_mau()
    vu_4 = bang[bang["collision_index"] == "MAU0004"]
    vu_8 = vu_4.copy()
    vu_8["collision_index"] = "MAU0008"

    bang_thu = pd.concat([vu_4, vu_8], ignore_index=True)

    buoc = BoLoaiTrung(quy_tac_lam_sach()["loai_trung"])
    ket_qua = buoc.ap_dung(bang_thu)

    assert len(ket_qua) == 4
    assert buoc.thong_ke() == {"ban_ghi_trung": 0}    

def test_bo_loai_trung_giu_vu_khi_danh_sach_casualty_type_khac() -> None:
    """Kiem tra khong loai nham hai vu co danh sach casualty_type khac nhau.
    
    Do neu danh sach casualty_type khac nhau thi van c
    """
    buoc = BoLoaiTrung(quy_tac_lam_sach()["loai_trung"])

    bang = doc_bang_mau()
    ket_qua = buoc.ap_dung(bang)

    cac_ma_vu_con_lai = set(ket_qua["collision_index"])

    assert "MAU0006" in cac_ma_vu_con_lai
    assert "MAU0007" in cac_ma_vu_con_lai

