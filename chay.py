"""Diem vao duy nhat cua chuong trinh.

Cach goi:
    python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
    python chay.py --giai-doan nap
"""

import argparse
import logging
import os
import sys
import time
from pathlib import Path

import pandas as pd

THU_MUC_GOC = Path(__file__).resolve().parent

GIAI_DOAN = ("nap", "lam-sach", "phan-tich", "bieu-do")


# =====================================================================
# Nguoi phu trach: Nguyen Thi Nhu Binh
# Noi dung: diem vao cua chuong trinh, chay 4 giai doan, ghi tom_tat.json
# =====================================================================
def doc_tham_so() -> argparse.Namespace:
    """Doc hai tham so --giai-doan va --cau-hinh tu dong lenh.

    Tra ve:
        Namespace co hai thuoc tinh giai_doan va cau_hinh.

    Ngoai le:
        SystemExit: khi gia tri --giai-doan khong hop le (ma thoat khac 0).
    """
    bo_doc = argparse.ArgumentParser(description="Phan tich thuong vong giao thong STATS19")

    cac_lua_chon = GIAI_DOAN + ("tat-ca",)
    bo_doc.add_argument("--giai-doan", required=True, choices=cac_lua_chon,
                        help="giai doan can chay")

    tep_mac_dinh = str(THU_MUC_GOC / "cau_hinh.yaml")
    bo_doc.add_argument("--cau-hinh", default=tep_mac_dinh,
                        help="tep cau hinh (mac dinh cau_hinh.yaml o thu muc goc)")

    return bo_doc.parse_args()


def bao_loi(thong_bao: str) -> int:
    """In thong bao loi ra man hinh va tra ve ma thoat 1.

    Tham so:
        thong_bao: noi dung thong bao loi can hien thi.

    Tra ve:
        Ma thoat 1 khi chuong trinh gap loi.
    """
    print(f"[loi] {thong_bao}", file=sys.stderr)
    return 1


def tao_nhat_ky(tep: Path, muc_do: str, dinh_dang: str, ma_hoa: str) -> None:
    """Cau hinh logging de ghi nhat ky hoat dong cua chuong trinh vao tep.

    Moi lan chay se ghi de noi dung nhat ky cua lan chay truoc.

    Tham so:
        tep: duong dan den tep luu nhat ky.
        muc_do: muc do ghi nhat ky, vi du "INFO".
        dinh_dang: dinh dang noi dung cua moi dong nhat ky.
        ma_hoa: bang ma dung de ghi tep nhat ky.

    Tra ve:
        None.
    """
    tep.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=tep, filemode="w", encoding=ma_hoa,
                        format=dinh_dang, level=muc_do, force=True)


def chay_nap(cau_hinh: object) -> None:
    """Doc hai bang CSV va bang tra ma, ghep lai roi luu bang da ghep.

    Tham so:
        cau_hinh: doi tuong CauHinh dang duoc su dung.

    Tra ve:
        None.

    Ngoai le:
        LoiDuLieu: khi khong doc duoc mot trong cac nguon du lieu.
    """
    from tai_nan_giao_thong import nap_du_lieu
    from tai_nan_giao_thong.cau_hinh import CauHinh
    from tai_nan_giao_thong.lop_co_so import CauHinhError
    from tai_nan_giao_thong.nap import NguonBangTraMaExcel

    log = logging.getLogger("chay")

    if not isinstance(cau_hinh, CauHinh):
        raise CauHinhError("Doi tuong cau hinh truyen vao khong phai CauHinh")

    # Doc va ghep hai bang CSV (nan nhan + va cham)
    thu_muc_raw = cau_hinh.duong_dan("raw")
    bang = nap_du_lieu(thu_muc_raw)

    for nguon in NguonBangTraMaExcel.tu_cau_hinh(cau_hinh):
        bang_tra = nguon.doc()
        log.info(f"Kiem tra nguon {nguon.ten}: {len(bang_tra)} dong")

    # Luu bang ghep vao data/interim de cac giai doan sau doc lai
    tep_ra = cau_hinh.duong_dan("tep_sau_nap")
    tep_ra.parent.mkdir(parents=True, exist_ok=True)
    bang.to_pickle(tep_ra)

    so_dong, so_cot = bang.shape
    duong_dan_ngan = tep_ra.relative_to(cau_hinh.thu_muc_goc)
    log.info(f"Luu bang ghep {so_dong} dong x {so_cot} cot vao {duong_dan_ngan}")


def chay_lam_sach(cau_hinh: object) -> None:
    """Giai doan lam-sach: doc bang ghep, lam sach, dem khuyet tat, luu bang sach.

    Tham so:
        cau_hinh: doi tuong CauHinh dang dung.

    Tra ve:
        None.

    Ngoai le:
        LoiDuLieu: khi chua co bang ghep hoac bang khong lam sach duoc.
        ThieuCotError: khi bang ghep thieu cot bat buoc.
        CauHinhError: khi cau hinh thieu khoa hoac sai kieu.
    """
    import json

    from tai_nan_giao_thong import lam_sach, thong_ke_lam_sach
    from tai_nan_giao_thong.cau_hinh import CauHinh
    from tai_nan_giao_thong.lop_co_so import CauHinhError, LoiDuLieu

    log = logging.getLogger("chay")

    if not isinstance(cau_hinh, CauHinh):
        raise CauHinhError("Doi tuong cau hinh truyen vao khong phai CauHinh")

    # Doc bang ghep do giai doan nap luu lai
    tep_vao = cau_hinh.duong_dan("tep_sau_nap")
    if not tep_vao.is_file():
        raise LoiDuLieu(f"Chua co tep {tep_vao.name}, hay chay --giai-doan nap truoc")
    truoc = pd.read_pickle(tep_vao)
    if not isinstance(truoc, pd.DataFrame):
        raise LoiDuLieu(f"Tep {tep_vao.name} khong chua bang DataFrame")

    # Lam sach va dem so o / so dong da xu ly o tung khuyet tat
    sau = lam_sach(truoc)
    thong_ke = thong_ke_lam_sach(truoc, sau)

    # Luu bang sach vao data/processed de giai doan phan tich doc lai
    tep_ra = cau_hinh.duong_dan("tep_sau_lam_sach")
    tep_ra.parent.mkdir(parents=True, exist_ok=True)
    sau.to_pickle(tep_ra)

    tep_thong_ke = tep_ra.parent / "thong_ke_lam_sach.json"
    noi_dung = {
        "so_dong_tho": len(truoc),
        "so_dong_sach": len(sau),
        "thong_ke_lam_sach": thong_ke,
    }
    with open(tep_thong_ke, "w", encoding="utf-8") as tep:
        json.dump(noi_dung, tep, ensure_ascii=False, indent=2)

    # Ghi nhat ky: vao, ra, bi loai va ly do
    so_dong_bo = len(truoc) - len(sau)
    log.info(f"Lam sach: vao {len(truoc)} dong, ra {len(sau)} dong, "
             f"bo {so_dong_bo} dong (ban ghi trung: {thong_ke['ban_ghi_trung']})")
    log.info(f"Thong ke lam sach: {thong_ke}")
    duong_dan_ngan = tep_ra.relative_to(cau_hinh.thu_muc_goc)
    log.info(f"Luu bang sach {len(sau)} dong x {sau.shape[1]} cot vao {duong_dan_ngan}")
    log.info(f"Luu so lieu lam sach vao {tep_thong_ke.relative_to(cau_hinh.thu_muc_goc)}")


def doc_bang_sach(cau_hinh: object) -> pd.DataFrame:
    """Doc bang sach do giai doan lam-sach luu lai.

    Tham so:
        cau_hinh: doi tuong CauHinh dang dung.

    Tra ve:
        Bang sach.

    Ngoai le:
        LoiDuLieu: khi chua co tep bang sach hoac tep khong chua bang.
    """
    from tai_nan_giao_thong.cau_hinh import CauHinh
    from tai_nan_giao_thong.lop_co_so import CauHinhError, LoiDuLieu

    if not isinstance(cau_hinh, CauHinh):
        raise CauHinhError("Doi tuong cau hinh truyen vao khong phai CauHinh")
    tep_vao = cau_hinh.duong_dan("tep_sau_lam_sach")
    if not tep_vao.is_file():
        raise LoiDuLieu(f"Chua co tep {tep_vao.name}, hay chay --giai-doan lam-sach truoc")
    bang = pd.read_pickle(tep_vao)
    if not isinstance(bang, pd.DataFrame):
        raise LoiDuLieu(f"Tep {tep_vao.name} khong chua bang DataFrame")
    return bang


def chay_phan_tich(cau_hinh: object) -> None:
    """Giai doan phan-tich: tinh bang b1, b2, b3 va tra loi cau hoi.

    Tham so:
        cau_hinh: doi tuong CauHinh dang dung.

    Tra ve:
        None.

    Ngoai le:
        LoiDuLieu: khi chua co bang sach hoac bang khong phan tich duoc.
    """
    import json

    from tai_nan_giao_thong import tra_loi_cau_hoi
    from tai_nan_giao_thong.cau_hinh import CauHinh
    from tai_nan_giao_thong.lop_co_so import CauHinhError
    from tai_nan_giao_thong.phan_tich import BoPhanTich

    log = logging.getLogger("chay")
    bang = doc_bang_sach(cau_hinh)
    if not isinstance(cau_hinh, CauHinh):
        raise CauHinhError("Doi tuong cau hinh truyen vao khong phai CauHinh")
    log.info(f"Phan tich: vao {len(bang)} dong")

    # Tinh 3 bang ket qua va luu csv vao ket_qua/bang
    ten_tep_bang = cau_hinh.lay("bang")
    if not isinstance(ten_tep_bang, dict):
        raise CauHinhError("Khoi bang trong tep cau hinh phai la tu dien")
    cac_bang = BoPhanTich.tu_cau_hinh(cau_hinh).tinh_cac_bang(bang)
    thu_muc_bang = cau_hinh.duong_dan("bang")
    thu_muc_bang.mkdir(parents=True, exist_ok=True)
    for ten, bang_ket_qua in cac_bang.items():
        tep = thu_muc_bang / ten_tep_bang[ten]
        bang_ket_qua.to_csv(tep, encoding="utf-8", index=(ten == "b1"))  # b1 giu nhan thu
        log.info(f"Luu bang {ten}: {len(bang_ket_qua)} dong vao {tep.name}")

    # Tra loi cau hoi, luu lai de ghi tom_tat.json o cuoi
    ket_qua = tra_loi_cau_hoi(bang)
    tep_ra = cau_hinh.duong_dan("tep_sau_phan_tich")
    tep_ra.parent.mkdir(parents=True, exist_ok=True)
    with open(tep_ra, "w", encoding="utf-8") as tep:
        json.dump(ket_qua, tep, ensure_ascii=False, indent=2)


def chay_bieu_do(cau_hinh: object) -> None:
    """Giai doan bieu-do: ve 5 bieu do vao ket_qua/hinh.

    Tham so:
        cau_hinh: doi tuong CauHinh dang dung.

    Tra ve:
        None.

    Ngoai le:
        LoiDuLieu: khi chua co bang sach hoac bang khong ve duoc.
    """
    from tai_nan_giao_thong import ve_bieu_do
    from tai_nan_giao_thong.cau_hinh import CauHinh
    from tai_nan_giao_thong.lop_co_so import CauHinhError

    log = logging.getLogger("chay")
    bang = doc_bang_sach(cau_hinh)
    if not isinstance(cau_hinh, CauHinh):
        raise CauHinhError("Doi tuong cau hinh truyen vao khong phai CauHinh")
    cac_tep = ve_bieu_do(bang, cau_hinh.duong_dan("hinh"))
    cac_ten = [tep.name for tep in cac_tep]
    log.info(f"Bieu do: vao {len(bang)} dong, ra {len(cac_tep)} hinh {cac_ten}")


def ghi_tom_tat(cau_hinh: object, thoi_gian: float) -> None:
    """Gom so lieu cac giai doan va ghi ket_qua/tom_tat.json.

    Tham so:
        cau_hinh: doi tuong CauHinh dang dung.
        thoi_gian: so giay chay ca chuong trinh.

    Tra ve:
        None.

    Ngoai le:
        LoiDuLieu: khi thieu tep so lieu cua giai doan truoc.
    """
    import json

    from tai_nan_giao_thong.cau_hinh import CauHinh
    from tai_nan_giao_thong.lop_co_so import CauHinhError, LoiDuLieu
    from tai_nan_giao_thong.phan_tich import BoGhiKetQua

    if not isinstance(cau_hinh, CauHinh):
        raise CauHinhError("Doi tuong cau hinh truyen vao khong phai CauHinh")

    # So lieu lam sach (giai doan lam-sach luu) va ket qua (giai doan phan-tich luu)
    tep_lam_sach = cau_hinh.duong_dan("tep_sau_lam_sach").parent / "thong_ke_lam_sach.json"
    tep_phan_tich = cau_hinh.duong_dan("tep_sau_phan_tich")
    for tep in [tep_lam_sach, tep_phan_tich]:
        if not tep.is_file():
            raise LoiDuLieu(f"Chua co tep {tep.name}, hay chay --giai-doan tat-ca")
    with open(tep_lam_sach, encoding="utf-8") as tep:
        so_lieu_lam_sach = json.load(tep)
    with open(tep_phan_tich, encoding="utf-8") as tep:
        ket_qua = json.load(tep)

    # Danh sach tep hinh va bang lay theo ten trong cau hinh
    ten_hinh = cau_hinh.lay("bieu_do.tep")
    ten_bang = cau_hinh.lay("bang")
    if not isinstance(ten_hinh, dict) or not isinstance(ten_bang, dict):
        raise CauHinhError("Khoi bieu_do.tep va bang phai la tu dien")
    cac_hinh = [cau_hinh.duong_dan("hinh") / ten for ten in ten_hinh.values()]
    cac_bang = [cau_hinh.duong_dan("bang") / ten for ten in ten_bang.values()]

    bo_ghi = BoGhiKetQua(cau_hinh)
    noi_dung = bo_ghi.tao_noi_dung(so_lieu_lam_sach, ket_qua, cac_hinh, cac_bang, thoi_gian)
    bo_ghi.ghi(noi_dung)


def chay_giai_doan(ten: str, cau_hinh: object) -> None:
    """Chay mot giai doan, tinh thoi gian va in mot dong khi xong.

    Tham so:
        ten: ten giai doan can thuc hien.
        cau_hinh: doi tuong CauHinh dang duoc su dung.

    Tra ve:
        None.

    Ngoai le:
        LoiDuLieu: khi giai doan gap loi du lieu hoac chua duoc cai dat.
    """
    from tai_nan_giao_thong.lop_co_so import LoiDuLieu

    log = logging.getLogger("chay")
    bat_dau = time.perf_counter()
    log.info(f"Bat dau giai doan {ten}")

    if ten == "nap":
        chay_nap(cau_hinh)
    elif ten == "lam-sach":
        chay_lam_sach(cau_hinh)
    elif ten == "phan-tich":
        chay_phan_tich(cau_hinh)
    elif ten == "bieu-do":
        chay_bieu_do(cau_hinh)
    else:
        raise LoiDuLieu(f"Giai doan {ten} chua duoc cai dat")

    so_giay = time.perf_counter() - bat_dau
    log.info(f"Xong giai doan {ten} sau {so_giay:.1f} giay")
    print(f"[xong] {ten}")


def main() -> int:
    """Doc tham so, doc cau hinh, mo nhat ky roi chay cac giai doan.

    Tra ve:
        Ma thoat: 0 khi thanh cong, 1 khi co loi.
    """
    tham_so = doc_tham_so()

    sys.path.insert(0, str(THU_MUC_GOC / "src"))
    from tai_nan_giao_thong.cau_hinh import CauHinh
    from tai_nan_giao_thong.lop_co_so import LoiDuLieu

    # Doc tep cau hinh va khoi nhat_ky
    try:
        cau_hinh = CauHinh.tu_tep(tham_so.cau_hinh)
        nhat_ky = cau_hinh.lay("nhat_ky")
    except LoiDuLieu as loi:
        return bao_loi(str(loi))
    if not isinstance(nhat_ky, dict):
        return bao_loi("Khoi nhat_ky trong tep cau hinh phai la tu dien")

    os.environ[CauHinh.BIEN_MOI_TRUONG] = str(Path(tham_so.cau_hinh).resolve())

    # Mo tep nhat ky
    tao_nhat_ky(cau_hinh.duong_dan("nhat_ky"), nhat_ky["muc_do"],
                nhat_ky["dinh_dang"], nhat_ky["ma_hoa"])
    log = logging.getLogger("chay")
    log.info(f"Lenh: --giai-doan {tham_so.giai_doan}, {cau_hinh!r}")

    # Chon cac giai doan can chay
    if tham_so.giai_doan == "tat-ca":
        cac_giai_doan = GIAI_DOAN
    else:
        cac_giai_doan = (tham_so.giai_doan,)

    # Chay lan luot; gap loi thi ghi nhat ky, in mot dong, tra ma 1
    bat_dau = time.perf_counter()
    try:
        for ten in cac_giai_doan:
            chay_giai_doan(ten, cau_hinh)
        if tham_so.giai_doan == "tat-ca":
            ghi_tom_tat(cau_hinh, time.perf_counter() - bat_dau)
    except LoiDuLieu as loi:
        log.error(f"Dung chuong trinh: {loi}")
        return bao_loi(str(loi))
    except Exception as loi:
        log.exception("Loi khong mong doi")
        return bao_loi(f"Loi khong mong doi ({type(loi).__name__}): {loi}. "
                       f"Xem ket_qua/nhat_ky.log")
    return 0


if __name__ == "__main__":
    sys.exit(main())
