"""Kiem thu khau phan tich"""

from pathlib import Path

import pandas as pd
import pytest

THU_MUC_SRC = Path(__file__).resolve().parents[1] / "src"
THU_MUC_MAU = Path(__file__).resolve().parent / "du_lieu_mau"


# =====================================================================
# Nguoi phu trach: Pham Khanh An
# Noi dung: ham dung chung cho cac kiem thu phan tich
# =====================================================================
@pytest.fixture(autouse=True)
def dung_cau_hinh_mau(monkeypatch: pytest.MonkeyPatch) -> Path:
    """Moi kiem thu dung cau_hinh_mau.yaml, khong doc data/."""
    monkeypatch.syspath_prepend(str(THU_MUC_SRC))
    tep = THU_MUC_MAU / "cau_hinh_mau.yaml"
    monkeypatch.setenv("STATS19_CAU_HINH", str(tep))
    return tep


def doc_bang_sach_mau() -> pd.DataFrame:
    """Doc bang sach mau 20 dong."""
    return pd.read_csv(THU_MUC_MAU / "bang_sach_mau.csv")


def quy_tac_phan_tich() -> dict:
    """Lay khoi phan_tich cua cau hinh mau."""
    from tai_nan_giao_thong.cau_hinh import CauHinh

    quy_tac = CauHinh.mac_dinh().lay("phan_tich")
    assert isinstance(quy_tac, dict)
    return quy_tac


# =====================================================================
# Nguoi phu trach: Nguyen Thi Nhu Binh
# Noi dung: kiem thu ham tong_hop
# =====================================================================
def test_tong_hop_binh_thuong() -> None:
    from tai_nan_giao_thong import tong_hop

    ket_qua = tong_hop(doc_bang_sach_mau(), ["nhom_nguoi"])
    dong_o_to = ket_qua[ket_qua["nhom_nguoi"] == "O to"].iloc[0]
    assert dong_o_to["so_thuong_vong"] == 8
    assert dong_o_to["ty_le_cao_diem"] == 50.0
    assert ket_qua["so_thuong_vong"].sum() == 20


def test_tong_hop_thieu_cot() -> None:
    from tai_nan_giao_thong import tong_hop
    from tai_nan_giao_thong.lop_co_so import ThieuCotError

    with pytest.raises(ThieuCotError):
        tong_hop(doc_bang_sach_mau(), ["cot_khong_co"])


def test_tong_hop_bang_rong() -> None:
    from tai_nan_giao_thong import tong_hop
    from tai_nan_giao_thong.lop_co_so import LoiDuLieu

    bang_rong = doc_bang_sach_mau().head(0)
    with pytest.raises(LoiDuLieu):
        tong_hop(bang_rong, ["nhom_nguoi"])


# =====================================================================
# Nguoi phu trach: Pham Khanh An
# Noi dung: kiem thu MaTranGioTuan
# =====================================================================
def test_ma_tran_gio_tuan_tong_bang_so_dong() -> None:
    from tai_nan_giao_thong.phan_tich import MaTranGioTuan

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
    from tai_nan_giao_thong.lop_co_so import ThieuCotError
    from tai_nan_giao_thong.phan_tich import MaTranGioTuan

    lop = MaTranGioTuan(quy_tac_phan_tich())
    bang = doc_bang_sach_mau().drop(columns=cot_thieu)

    with pytest.raises(ThieuCotError):
        lop.tinh(bang)


# =====================================================================
# Nguoi phu trach: Le Hoang Chi Mai
# Noi dung: kiem thu BoSoSanhYeuTo
# =====================================================================
def test_bo_so_sanh_yeu_to_bo_nhom_nho() -> None:
    from tai_nan_giao_thong.phan_tich import BoSoSanhYeuTo

    b2 = BoSoSanhYeuTo(quy_tac_phan_tich()).so_sanh(doc_bang_sach_mau())
    duong = b2[b2["yeu_to"] == "loai_duong"].set_index("nhom")
    assert not duong.loc["Dual carriageway", "trong_xep_hang"]   # 2 dong < nguong 3
    assert duong.loc["Single carriageway", "trong_xep_hang"]
    assert duong["so_thuong_vong"].sum() == 18                    # 2 o thieu khong tinh
    nguoi = b2[b2["yeu_to"] == "nhom_nguoi"].set_index("nhom")
    assert not nguoi.loc["Khac", "trong_xep_hang"]                # nhom bi loai theo ten


def test_bo_so_sanh_yeu_to_xep_hang_du_ba() -> None:
    from tai_nan_giao_thong.phan_tich import BoSoSanhYeuTo

    lop = BoSoSanhYeuTo(quy_tac_phan_tich())
    b3 = lop.xep_hang(lop.so_sanh(doc_bang_sach_mau()))
    assert b3["yeu_to"].tolist() == ["nhom_nguoi", "loai_duong", "loai_nut_giao"]
    assert b3["chenh_lech"].tolist() == [58.3, 36.7, 25.0]
    assert b3["hang"].tolist() == [1, 2, 3]


# =====================================================================
# Nguoi phu trach: Nguyen Thi Nhu Binh
# Noi dung: kiem thu tra_loi_cau_hoi va BoGhiKetQua
# =====================================================================
def test_tra_loi_cau_hoi_du_khoa() -> None:
    from tai_nan_giao_thong import tra_loi_cau_hoi

    ket_qua = tra_loi_cau_hoi(doc_bang_sach_mau())
    assert len(ket_qua) >= 3
    assert ket_qua["ty_le_thuong_vong_gio_cao_diem"] == 55.0
    assert ket_qua["ty_le_thoi_gian_gio_cao_diem"] == 20.8
    assert ket_qua["o_gio_dong_nhat"] == "Thu Hai 17h"
    assert ket_qua["yeu_to_thay_doi_nhieu_nhat"] == "nhom_nguoi"
    assert ket_qua["chenh_lech_lon_nhat_diem_phan_tram"] == 58.3


def test_tra_loi_cau_hoi_cot_toan_thieu() -> None:
    from tai_nan_giao_thong import tra_loi_cau_hoi
    from tai_nan_giao_thong.lop_co_so import LoiDuLieu

    bang = doc_bang_sach_mau()
    bang["gio"] = pd.NA
    with pytest.raises(LoiDuLieu):
        tra_loi_cau_hoi(bang)


def test_bo_ghi_ket_qua_du_13_khoa(tmp_path: Path) -> None:
    from tai_nan_giao_thong.cau_hinh import CauHinh
    from tai_nan_giao_thong.phan_tich import BoGhiKetQua

    bo_ghi = BoGhiKetQua(CauHinh.mac_dinh())
    so_lieu = {"so_dong_tho": 6, "so_dong_sach": 5,
               "thong_ke_lam_sach": {"gia_tri_thieu": 10, "ban_ghi_trung": 1,
                                     "kieu_sai": 3, "danh_muc_chuan_hoa": 1}}
    noi_dung = bo_ghi.tao_noi_dung(so_lieu, {"a": 1, "b": 2, "c": 3}, [], [], 1.234)
    assert list(noi_dung) == BoGhiKetQua.CAC_KHOA
    assert noi_dung["thoi_gian_chay_giay"] == 1.2
    assert noi_dung["nguon_du_lieu"][0]["loai"] == "csv"
