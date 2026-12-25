"""Kiem thu khau nap: nap_du_lieu, NguonBangTraMaExcel, NguonDuLieu va CauHinh."""

import shutil
from pathlib import Path

import pandas as pd
import pytest

THU_MUC_SRC = Path(__file__).resolve().parents[1] / "src"
THU_MUC_MAU = Path(__file__).resolve().parent / "du_lieu_mau"
TEP_VA_CHAM = "dft-road-casualty-statistics-collision-{nam}.csv"
TEP_NAN_NHAN = "dft-road-casualty-statistics-casualty-{nam}.csv"


# =====================================================================
# Nguoi phu trach: Lam Kha Ngan
# Noi dung: kiem thu nap_du_lieu, NguonBangTraMaExcel va CauHinh
# =====================================================================
@pytest.fixture(autouse=True)
def dung_cau_hinh_mau(monkeypatch: pytest.MonkeyPatch) -> Path:
    """Moi kiem thu dung cau_hinh_mau.yaml, khong doc data/."""
    monkeypatch.syspath_prepend(str(THU_MUC_SRC))
    tep = THU_MUC_MAU / "cau_hinh_mau.yaml"
    monkeypatch.setenv("STATS19_CAU_HINH", str(tep))
    return tep


@pytest.fixture
def ban_sao_mau(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Ban sao bo mau trong thu muc tam, de kiem thu sua tep ma khong dong vao mau."""
    for tep in THU_MUC_MAU.iterdir():
        if tep.suffix in {".csv", ".xlsx", ".yaml"}:
            shutil.copy(tep, tmp_path / tep.name)

    monkeypatch.setenv(
        "STATS19_CAU_HINH",
        str(tmp_path / "cau_hinh_mau.yaml")
    )
    return tmp_path


def doc_tho(tep: Path) -> pd.DataFrame:
    """Doc mot tep CSV mau dang chuoi, giu nguyen o rong."""
    return pd.read_csv(tep, dtype=str, keep_default_na=False)


def dem_dong_mau(mau_tep: str) -> int:
    """Tong so dong cua mot bang trong bo mau (tinh tay, doc lap voi ma can kiem)."""
    return sum(len(doc_tho(THU_MUC_MAU / mau_tep.format(nam=nam))) for nam in (2023, 2024))


def test_nap_du_lieu_binh_thuong() -> None:
    from tai_nan_giao_thong import nap_du_lieu
    from tai_nan_giao_thong.cau_hinh import CauHinh

    bang = nap_du_lieu(THU_MUC_MAU)
    cau_hinh = CauHinh.mac_dinh()
    so_cot = (len(cau_hinh.lay("nguon.va_cham.cot")) + len(cau_hinh.lay("nguon.nan_nhan.cot"))
              - 2)  # tru khoa ghep va cot nam cua bang nan nhan
    assert len(bang) == dem_dong_mau(TEP_NAN_NHAN)
    assert bang.shape[1] == so_cot == 15
    assert "collision_year_nan_nhan" not in bang.columns
    assert {"202360A077858", "2023600A04576"} <= set(bang["collision_index"])


def test_nap_du_lieu_giu_chuoi_tho() -> None:
    from tai_nan_giao_thong import nap_du_lieu

    bang = nap_du_lieu(THU_MUC_MAU)
    assert all(pd.api.types.is_string_dtype(bang[cot]) for cot in bang.columns)
    assert (bang["location_easting_osgr"] == "").any()  # o toa do trong van la chuoi rong
    assert (bang["junction_detail"] == "-1").any()      # ma -1 chua bi doi


def test_nap_du_lieu_bang_rong(ban_sao_mau: Path) -> None:
    from tai_nan_giao_thong import nap_du_lieu
    from tai_nan_giao_thong.lop_co_so import LoiDuLieu

    tep = ban_sao_mau / TEP_NAN_NHAN.format(nam=2024)
    doc_tho(tep).head(0).to_csv(tep, index=False)
    with pytest.raises(LoiDuLieu, match="bang rong"):
        nap_du_lieu(ban_sao_mau)


def test_nap_du_lieu_thieu_cot(ban_sao_mau: Path) -> None:
    from tai_nan_giao_thong import nap_du_lieu
    from tai_nan_giao_thong.lop_co_so import ThieuCotError

    tep = ban_sao_mau / TEP_NAN_NHAN.format(nam=2023)
    doc_tho(tep).drop(columns="casualty_type").to_csv(tep, index=False)
    with pytest.raises(ThieuCotError) as loi:
        nap_du_lieu(ban_sao_mau)
    assert loi.value.cot == ["casualty_type"]
    assert loi.value.tep == tep.name


def test_nap_du_lieu_cot_toan_thieu(ban_sao_mau: Path) -> None:
    from tai_nan_giao_thong import nap_du_lieu
    from tai_nan_giao_thong.lop_co_so import LoiDuLieu

    tep = ban_sao_mau / TEP_VA_CHAM.format(nam=2023)
    bang = doc_tho(tep)
    bang["collision_index"] = ""
    bang.to_csv(tep, index=False)
    with pytest.raises(LoiDuLieu, match="toan gia tri thieu"):
        nap_du_lieu(ban_sao_mau)


def test_nap_du_lieu_thieu_tep(ban_sao_mau: Path) -> None:
    from tai_nan_giao_thong import nap_du_lieu
    from tai_nan_giao_thong.lop_co_so import LoiDuLieu

    (ban_sao_mau / TEP_VA_CHAM.format(nam=2024)).unlink()
    with pytest.raises(LoiDuLieu, match="khong tim thay tep"):
        nap_du_lieu(ban_sao_mau)


def test_nap_du_lieu_thu_muc_khong_ton_tai(tmp_path: Path) -> None:
    from tai_nan_giao_thong import nap_du_lieu
    from tai_nan_giao_thong.lop_co_so import LoiDuLieu

    with pytest.raises(LoiDuLieu, match="thu muc"):
        nap_du_lieu(tmp_path / "khong_co")


def test_nap_du_lieu_loai_mo_coi(ban_sao_mau: Path) -> None:
    from tai_nan_giao_thong import nap_du_lieu

    tep = ban_sao_mau / TEP_NAN_NHAN.format(nam=2023)
    bang = doc_tho(tep)
    dong_mo_coi = bang.head(1).assign(collision_index="2023KHONGCO0001")
    pd.concat([bang, dong_mo_coi]).to_csv(tep, index=False)
    ket_qua = nap_du_lieu(ban_sao_mau)
    assert len(ket_qua) == dem_dong_mau(TEP_NAN_NHAN)  # dong them vao da bi loai
    assert "2023KHONGCO0001" not in set(ket_qua["collision_index"])


def test_nap_du_lieu_khoa_trung(ban_sao_mau: Path) -> None:
    from tai_nan_giao_thong import nap_du_lieu
    from tai_nan_giao_thong.lop_co_so import LoiDuLieu

    tep = ban_sao_mau / TEP_VA_CHAM.format(nam=2024)
    bang = doc_tho(tep)
    pd.concat([bang, bang.head(1)]).to_csv(tep, index=False)
    with pytest.raises(LoiDuLieu, match="trung"):
        nap_du_lieu(ban_sao_mau)


def test_nap_du_lieu_khong_ghi_tep(ban_sao_mau: Path) -> None:
    from tai_nan_giao_thong import nap_du_lieu

    truoc = sorted((tep.name, tep.stat().st_mtime_ns) for tep in ban_sao_mau.iterdir())
    nap_du_lieu(ban_sao_mau)
    sau = sorted((tep.name, tep.stat().st_mtime_ns) for tep in ban_sao_mau.iterdir())
    assert truoc == sau


def test_nguon_bang_tra_ma_excel_binh_thuong() -> None:
    from tai_nan_giao_thong.cau_hinh import CauHinh
    from tai_nan_giao_thong.nap import NguonBangTraMaExcel

    sheet_ma, sheet_chuyen_doi = NguonBangTraMaExcel.tu_cau_hinh(CauHinh.mac_dinh())
    ma = sheet_ma.doc()
    assert set(ma["truong"]) == {"casualty_type", "road_type", "junction_detail"}
    assert "33" not in set(ma.loc[ma["truong"] == "casualty_type", "ma"])  # ma can va
    doi = sheet_chuyen_doi.doc()
    assert len(doi) == 10
    assert ("99", "99") in set(zip(doi["ma_cu"], doi["ma_moi"]))


def test_nguon_bang_tra_ma_excel_thieu_sheet(ban_sao_mau: Path) -> None:
    from tai_nan_giao_thong.lop_co_so import LoiDuLieu
    from tai_nan_giao_thong.nap import NguonBangTraMaExcel

    nguon = NguonBangTraMaExcel("thu", ban_sao_mau / "bang_tra_ma_mau.xlsx", "khong_co",
                                {"table": "bang"}, "bang", ["casualty"])
    with pytest.raises(LoiDuLieu, match="khong_co"):
        nguon.doc()


def test_cau_hinh_thieu_khoi(tmp_path: Path) -> None:
    from tai_nan_giao_thong.cau_hinh import CauHinh
    from tai_nan_giao_thong.lop_co_so import CauHinhError

    tep = tmp_path / "cau_hinh.yaml"
    tep.write_text("seed: 1\n", encoding="utf-8")
    with pytest.raises(CauHinhError, match="thieu khoi"):
        CauHinh.tu_tep(tep)
