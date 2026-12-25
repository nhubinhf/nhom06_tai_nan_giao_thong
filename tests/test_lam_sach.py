"""Kiem thu cac buoc lam sach du lieu."""

from pathlib import Path

import pandas as pd
import pytest

THU_MUC_SRC = Path(__file__).resolve().parents[1] / "src"
THU_MUC_MAU = Path(__file__).resolve().parent / "du_lieu_mau"


# =====================================================================
# Nguoi phu trach: Lam Kha Ngan
# Noi dung: ham dung chung cho cac kiem thu lam sach
# =====================================================================
@pytest.fixture(autouse=True)
def dung_cau_hinh_mau(monkeypatch: pytest.MonkeyPatch) -> Path:
    """Moi kiem thu dung cau_hinh_mau.yaml, khong doc data/."""
    monkeypatch.syspath_prepend(str(THU_MUC_SRC))
    tep = THU_MUC_MAU / "cau_hinh_mau.yaml"
    monkeypatch.setenv("STATS19_CAU_HINH", str(tep))
    return tep


def doc_bang_mau() -> pd.DataFrame:
    """Doc bang du lieu mau, giu cac o rong thanh chuoi rong."""
    tep = THU_MUC_MAU / "bang_ghep_mau_lam_sach.csv"
    return pd.read_csv(tep, dtype=str, keep_default_na=False)


def quy_tac_lam_sach() -> dict:
    """Lay cac quy tac lam sach tu cau hinh."""
    from tai_nan_giao_thong.cau_hinh import CauHinh

    quy_tac = CauHinh.mac_dinh().lay("lam_sach")
    assert isinstance(quy_tac, dict)
    return quy_tac


# =====================================================================
# Nguoi phu trach: Lam Kha Ngan
# Noi dung: kiem thu lam_sach va thong_ke_lam_sach
# =====================================================================
def test_lam_sach_bang_rong() -> None:
    from tai_nan_giao_thong import lam_sach
    from tai_nan_giao_thong.lop_co_so import LoiDuLieu

    bang_rong = doc_bang_mau().head(0)
    with pytest.raises(LoiDuLieu):
        lam_sach(bang_rong)


def test_lam_sach_thieu_cot() -> None:
    from tai_nan_giao_thong import lam_sach
    from tai_nan_giao_thong.lop_co_so import ThieuCotError

    bang = doc_bang_mau().drop(columns="date")
    with pytest.raises(ThieuCotError):
        lam_sach(bang)


def test_lam_sach_cot_toan_thieu() -> None:
    from tai_nan_giao_thong import lam_sach
    from tai_nan_giao_thong.lop_co_so import LoiDuLieu

    bang = doc_bang_mau()
    bang["date"] = ""
    with pytest.raises(LoiDuLieu):
        lam_sach(bang)


def test_lam_sach_khi_goi_hai_lan_thi_ket_qua_giong_nhau() -> None:
    from tai_nan_giao_thong import lam_sach

    bang = doc_bang_mau()
    assert lam_sach(bang).equals(lam_sach(bang))


def test_thong_ke_lam_sach_bat_bien() -> None:
    # Cac so dem tay tren bang mau:
    #   ban_ghi_trung = 1 dong (MAU0002)
    #   danh_muc_chuan_hoa = 1 o (junction_detail cua MAU0003)
    #   kieu_sai = 3 o (date 31/02 cua 2 dong MAU0004 + time 25:99 cua MAU0005)
    #   gia_tri_thieu = 10 o (MAU0003: 1, MAU0004: 8, MAU0005: 1)
    from tai_nan_giao_thong import lam_sach, thong_ke_lam_sach

    truoc = doc_bang_mau()
    sau = lam_sach(truoc)
    assert thong_ke_lam_sach(truoc, sau) == {
        "gia_tri_thieu": 10,
        "ban_ghi_trung": 1,
        "kieu_sai": 3,
        "danh_muc_chuan_hoa": 1,
    }


def test_thong_ke_lam_sach_du_bon_khoa() -> None:
    from tai_nan_giao_thong import lam_sach, nap_du_lieu, thong_ke_lam_sach

    bang = nap_du_lieu(THU_MUC_MAU)
    thong_ke = thong_ke_lam_sach(bang, lam_sach(bang))
    assert list(thong_ke) == ["gia_tri_thieu",
                              "ban_ghi_trung",
                              "kieu_sai",
                              "danh_muc_chuan_hoa"]
    for gia_tri in thong_ke.values():
        assert isinstance(gia_tri, int)


def test_thong_ke_lam_sach_bang_rong() -> None:
    from tai_nan_giao_thong import thong_ke_lam_sach
    from tai_nan_giao_thong.lop_co_so import LoiDuLieu

    bang_rong = doc_bang_mau().head(0)
    with pytest.raises(LoiDuLieu):
        thong_ke_lam_sach(bang_rong, bang_rong)


# =====================================================================
# Nguoi phu trach: Lam Kha Ngan
# Noi dung: kiem thu noi_danh_sach
# =====================================================================
def test_noi_danh_sach_sap_xep_va_giu_ma_trung() -> None:
    """Kiem tra danh sach ma duoc sap xep va giu lai ma trung."""
    from tai_nan_giao_thong.lam_sach import noi_danh_sach

    assert noi_danh_sach(pd.Series([9, 0, 9])) == "0,9,9"  # so nguyen
    assert noi_danh_sach(pd.Series([9.0, 0.0, 8.0])) == "0,8,9"  # so thuc co phan thap phan = 0
    assert noi_danh_sach(pd.Series(["9", "0", "3"])) == "0,3,9"  # chuoi so nguyen


# =====================================================================
# Nguoi phu trach: Lam Kha Ngan
# Noi dung: kiem thu BoLoaiTrung
# =====================================================================
def test_bo_loai_trung_giu_ma_nho_hon() -> None:
    """Kiem tra vu trung thi giu collision_index nho hon."""
    from tai_nan_giao_thong.lam_sach import BoLoaiTrung

    buoc = BoLoaiTrung(quy_tac_lam_sach()["loai_trung"])

    bang = doc_bang_mau()
    ket_qua = buoc.ap_dung(bang)

    cac_ma_vu_con_lai = set(ket_qua["collision_index"])

    assert "MAU0001" in cac_ma_vu_con_lai
    assert "MAU0002" not in cac_ma_vu_con_lai


def test_bo_loai_trung_bo_qua_vu_thieu_toa_do() -> None:
    """Kiem tra khong loai cac vu thieu toa do khi doi chieu trung.

    Do khi ca 2 vu thieu toa do giong het nhau thi khong the
    khang dinh 2 vu do trung nhau.
    """
    from tai_nan_giao_thong.lam_sach import BoLoaiTrung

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
    """Kiem tra khong loai nham hai vu co danh sach casualty_type khac nhau."""
    from tai_nan_giao_thong.lam_sach import BoLoaiTrung

    buoc = BoLoaiTrung(quy_tac_lam_sach()["loai_trung"])

    bang = doc_bang_mau()
    ket_qua = buoc.ap_dung(bang)

    cac_ma_vu_con_lai = set(ket_qua["collision_index"])

    assert "MAU0006" in cac_ma_vu_con_lai
    assert "MAU0007" in cac_ma_vu_con_lai


# =====================================================================
# Nguoi phu trach: Le Hoang Chi Mai
# Noi dung: kiem thu BangTraMa
# =====================================================================
def test_bang_tra_ma_tra_nhan() -> None:
    """Kiem tra nhan loai duong va cac ma 23, 33 trong bang tra mau."""
    from tai_nan_giao_thong.cau_hinh import CauHinh
    from tai_nan_giao_thong.lam_sach import BangTraMa

    bang_tra = BangTraMa.tu_cau_hinh(CauHinh.mac_dinh())
    nhan_duong = bang_tra.tu_dien_nhan("road_type")
    nhan_nguoi = bang_tra.tu_dien_nhan("casualty_type")

    assert nhan_duong["1"] == "Roundabout"
    assert "Personal Powered Transporter" not in nhan_nguoi["23"]
    assert nhan_nguoi["33"] == "Personal Powered Transporter rider"
    assert len(bang_tra) > 0


# =====================================================================
# Nguoi phu trach: Le Hoang Chi Mai
# Noi dung: kiem thu BoChuanHoaDanhMuc
# =====================================================================
def test_bo_chuan_hoa_danh_muc_ma_la() -> None:
    """Kiem tra sua ma nut giao va xep ma nguoi la vao nhom chua phan loai."""
    from tai_nan_giao_thong.cau_hinh import CauHinh
    from tai_nan_giao_thong.lam_sach import BangTraMa, BoChuanHoaDanhMuc

    quy_tac = quy_tac_lam_sach()
    bang_tra = BangTraMa.tu_cau_hinh(CauHinh.mac_dinh())
    buoc = BoChuanHoaDanhMuc(bang_tra, quy_tac)

    bang = doc_bang_mau()
    # Thu ma la tren dong dau cua bang vua doc.
    bang.loc[0, "casualty_type"] = "777"
    ket_qua = buoc.ap_dung(bang)

    assert ket_qua.loc[0, "nhom_nguoi"] == quy_tac["nhom_chua_phan_loai"]
    assert ket_qua.loc[1, "nhom_nguoi"] == "Nguoi di bo"
    assert ket_qua.loc[2, "junction_detail"] == "99"  # Vu MAU0003
    assert buoc.thong_ke() == {"danh_muc_chuan_hoa": 1}


# =====================================================================
# Nguoi phu trach: Pham Khanh An
# Noi dung: kiem thu BoXuLyGiaTriThieu
# =====================================================================
def test_bo_xu_ly_gia_tri_thieu_dem_o() -> None:
    """Kiem tra BoXuLyGiaTriThieu dem dung so o thieu va khong bo dong."""
    from tai_nan_giao_thong.lam_sach import BoXuLyGiaTriThieu

    buoc = BoXuLyGiaTriThieu(quy_tac_lam_sach())

    bang = doc_bang_mau()

    # Hai cot nhan duoc tao boi khau 2.
    # Gan gia tri de kiem tra rieng khau 3.
    bang["loai_duong"] = "x"
    bang["loai_nut_giao"] = "x"

    ket_qua = buoc.ap_dung(bang)

    # Tong: 1 + 2 + 8 = 11 o thieu.
    assert buoc.thong_ke() == {"gia_tri_thieu": 11}

    # Khau xu ly gia tri thieu chi doi ma thanh NA,
    # khong duoc xoa bat ky dong nao.
    assert len(ket_qua) == len(bang)

    # Dam bao bang dau vao khong bi thay doi.
    assert bang["road_type"].equals(
        doc_bang_mau()["road_type"]
    )


# =====================================================================
# Nguoi phu trach: Pham Khanh An
# Noi dung: kiem thu BoChuyenKieuThoiGian
# =====================================================================
def test_bo_chuyen_kieu_thoi_gian_tao_cot_gio() -> None:
    """Kiem tra chuyen kieu ngay gio va tao cac cot thoi gian trong tuan."""
    from tai_nan_giao_thong.lam_sach import BoChuyenKieuThoiGian

    buoc = BoChuyenKieuThoiGian(quy_tac_lam_sach())

    bang = doc_bang_mau()
    ket_qua = buoc.ap_dung(bang)

    # Dong dau tien: 01/01/2024, thu Hai, luc 08:30.
    dong_dau = ket_qua.iloc[0]

    assert dong_dau["thu"] == 0
    assert dong_dau["gio"] == 8
    assert dong_dau["o_gio_tuan"] == 8

    # Kiem tra ngay duoc chuyen sang kieu datetime.
    assert pd.api.types.is_datetime64_any_dtype(ket_qua["ngay"])

    # Kiem tra kieu cua cac cot thoi gian.
    assert str(ket_qua["thu"].dtype) == "Int8"
    assert str(ket_qua["gio"].dtype) == "Int8"
    assert str(ket_qua["o_gio_tuan"].dtype) == "Int16"

    # Du lieu mau co:
    #   2 o date sai (31/02 cua MAU0004).
    #   1 o time sai (25:99 cua MAU0005).
    assert buoc.thong_ke() == {"kieu_sai": 3}

    # Khau 4 khong duoc xoa dong.
    assert len(ket_qua) == len(bang)


# =====================================================================
# Nguoi phu trach: Nguyen Thi Nhu Binh
# Noi dung: kiem thu BoLamSach va ham lam_sach tren du lieu mau
# =====================================================================
def test_bo_lam_sach_du_bon_khau() -> None:
    from tai_nan_giao_thong.cau_hinh import CauHinh
    from tai_nan_giao_thong.lam_sach import BoLamSach

    bo = BoLamSach.tu_cau_hinh(CauHinh.mac_dinh())
    assert len(bo) == 4
    assert repr(bo) == ("BoLamSach(cac_buoc=['loai_trung', 'chuan_hoa_danh_muc', "
                        "'gia_tri_thieu', 'kieu_va_thoi_gian'])")


def test_lam_sach_khong_sua_dau_vao() -> None:
    from tai_nan_giao_thong import lam_sach

    bang = doc_bang_mau()
    ban_sao = bang.copy()
    lam_sach(bang)
    assert bang.equals(ban_sao)


def test_lam_sach_chay_du_lieu_mau() -> None:
    from tai_nan_giao_thong import lam_sach, nap_du_lieu

    bang = nap_du_lieu(THU_MUC_MAU)
    sach = lam_sach(bang)
    assert list(sach.columns) == quy_tac_lam_sach()["cot_giu_lai"]
    assert len(sach) <= len(bang)
    assert sach["o_gio_tuan"].min() >= 0
    assert sach["o_gio_tuan"].max() <= 167
