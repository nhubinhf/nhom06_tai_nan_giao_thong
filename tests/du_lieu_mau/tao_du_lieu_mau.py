"""Cat bo du lieu mau cho kiem thu tu data/raw va data/external.

Chi chay bang tay khi can tao lai bo mau (pytest khong chay tep nay):
    python tests/du_lieu_mau/tao_du_lieu_mau.py

Bo mau gom hai nam 2023 va 2024. Moi nam lay khoang 60 vu ngau nhien kem
toan bo nan nhan cua cac vu do, cong them cac vu "co van de" de kiem thu:
cap vu trung, vu thieu toa do, junction_detail -1 voi historic 99,
casualty_type 23 va 33, road_type 9.
"""

from pathlib import Path

import pandas as pd

# Hai cap vu da biet la trung nhau (cung thoi gian, vi tri), giu lai de kiem thu
VU_DAC_BIET = ["202360A077858", "202360A077868", "2023600A04576", "202360A045765"]
CAC_NAM = [2023, 2024]
TEN_EXCEL = "dft-road-casualty-statistics-road-safety-open-dataset-data-guide-2025.xlsx"


# =====================================================================
# Nguoi phu trach: Lam Kha Ngan
# Noi dung: tao bo du lieu mau cho kiem thu
# =====================================================================
def chon_vu_mau(va_cham: pd.DataFrame, nan_nhan: pd.DataFrame,
                seed: int, so_vu_ngau_nhien: int) -> set[str]:
    """Chon ma cac vu dua vao bo mau cua mot nam.

    Tham so:
        va_cham: bang va cham cua nam do.
        nan_nhan: bang nan nhan cua nam do.
        seed: seed de lay mau ngau nhien lap lai duoc.
        so_vu_ngau_nhien: so vu lay ngau nhien.

    Tra ve:
        Tap ma collision_index duoc chon.
    """
    ma_vu = va_cham["collision_index"]
    vu_duoc_chon: set[str] = set()

    # 1. Cac vu dac biet (cap vu trung), neu co trong nam nay
    for ma in ma_vu[ma_vu.isin(VU_DAC_BIET)]:
        vu_duoc_chon.add(ma)

    # 2. Ma cac vu co nan nhan loai 23 va loai 33 (lay tu bang nan nhan)
    vu_co_loai_23 = list(nan_nhan[nan_nhan["casualty_type"] == "23"]["collision_index"])
    vu_co_loai_33 = list(nan_nhan[nan_nhan["casualty_type"] == "33"]["collision_index"])

    # 3. Moi loai van de lay 2 vu dau tien
    cac_mat_na = [
        va_cham["location_easting_osgr"] == "",                       # thieu toa do
        (va_cham["junction_detail"] == "-1")
        & (va_cham["junction_detail_historic"] == "99"),              # ma nut giao cu
        va_cham["road_type"] == "9",                                  # loai duong 9
        ma_vu.isin(vu_co_loai_23),                                    # nan nhan loai 23
        ma_vu.isin(vu_co_loai_33),                                    # nan nhan loai 33
    ]
    for mat_na in cac_mat_na:
        cac_vu_loi = list(va_cham[mat_na]["collision_index"])
        for ma in cac_vu_loi[:2]:
            vu_duoc_chon.add(ma)

    # 4. Them cac vu lay ngau nhien (seed co dinh nen lan nao cung ra cung cac vu)
    vu_ngau_nhien = ma_vu.sample(so_vu_ngau_nhien, random_state=seed)
    for ma in vu_ngau_nhien:
        vu_duoc_chon.add(ma)

    return vu_duoc_chon


def cat_mot_nam(raw: Path, ra: Path, nam: int, seed: int, so_vu_ngau_nhien: int) -> None:
    """Cat va luu hai tep mau (va cham, nan nhan) cua mot nam.

    Tham so:
        raw: thu muc data/raw.
        ra: thu muc tests/du_lieu_mau.
        nam: nam can cat.
        seed: seed de lay mau ngau nhien lap lai duoc.
        so_vu_ngau_nhien: so vu lay ngau nhien.

    Tra ve:
        None.
    """
    tep_va_cham = f"dft-road-casualty-statistics-collision-{nam}.csv"
    tep_nan_nhan = f"dft-road-casualty-statistics-casualty-{nam}.csv"

    # Doc nguyen dang chuoi, giu o rong (giong cach NguonCsvStats19 doc)
    va_cham = pd.read_csv(raw / tep_va_cham, dtype=str, keep_default_na=False)
    nan_nhan = pd.read_csv(raw / tep_nan_nhan, dtype=str, keep_default_na=False)

    vu_duoc_chon = chon_vu_mau(va_cham, nan_nhan, seed, so_vu_ngau_nhien)

    danh_sach_vu = list(vu_duoc_chon)
    va_cham_mau = va_cham[va_cham["collision_index"].isin(danh_sach_vu)]
    nan_nhan_mau = nan_nhan[nan_nhan["collision_index"].isin(danh_sach_vu)]
    va_cham_mau.to_csv(ra / tep_va_cham, index=False)
    nan_nhan_mau.to_csv(ra / tep_nan_nhan, index=False)


def cat_bang_tra_ma(external: Path, ra: Path) -> None:
    """Cat hai trang can dung cua tep Excel tra ma thanh bang_tra_ma_mau.xlsx.

    Tham so:
        external: thu muc data/external.
        ra: thu muc tests/du_lieu_mau.

    Tra ve:
        None.
    """
    tep_excel = external / TEN_EXCEL

    # Trang ma: chi giu 3 truong dung trong do an
    trang_ma = pd.read_excel(tep_excel, sheet_name="2024_code_list", dtype=str)
    truong_can = ["casualty_type", "road_type", "junction_detail"]
    trang_ma = trang_ma[trang_ma["field name"].isin(truong_can)]

    # Trang chuyen doi: chi giu truong junction_detail_historic
    trang_doi = pd.read_excel(tep_excel, sheet_name="2011_to_2024_conversion", dtype=str)
    trang_doi = trang_doi[trang_doi["2011 format variable"] == "junction_detail_historic"]

    with pd.ExcelWriter(ra / "bang_tra_ma_mau.xlsx") as ghi:
        trang_ma.to_excel(ghi, sheet_name="2024_code_list", index=False)
        trang_doi.to_excel(ghi, sheet_name="2011_to_2024_conversion", index=False)


def tao_mau(goc: Path, seed: int = 2026, so_vu_moi_nam: int = 60) -> None:
    """Tao cac tep mau trong tests/du_lieu_mau/.

    Tham so:
        goc: thu muc goc cua kho.
        seed: seed de lay mau lap lai duoc.
        so_vu_moi_nam: so vu lay ngau nhien moi nam (ngoai cac vu dac biet).

    Tra ve:
        None.
    """
    raw = goc / "data" / "raw"
    external = goc / "data" / "external"
    ra = goc / "tests" / "du_lieu_mau"

    for nam in CAC_NAM:
        cat_mot_nam(raw, ra, nam, seed, so_vu_moi_nam)
    cat_bang_tra_ma(external, ra)


if __name__ == "__main__":
    tao_mau(Path(__file__).resolve().parents[2])
