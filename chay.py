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

THU_MUC_GOC = Path(__file__).resolve().parent

GIAI_DOAN = ("nap", "lam-sach", "phan-tich", "bieu-do")


def doc_tham_so() -> argparse.Namespace:
    """Doc hai tham so --giai-doan va --cau-hinh tu dong lenh

    Tra ve:
        Namespace co hai thuoc tinh giai_doan va cau_hinh
    Ngoai le:
        SystemExit: khi gia tri --giai-doan khong hop le (ma thoat khac 0)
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
    """
    In thong bao loi ra man hinh va tra ve ma thoat 1

    Tham so:
        thong_bao: Noi dung thong bao loi can hien thi

    Tra ve:
        Ma thoat 1 khi chuong trinh gap loi
    """
    print(f"[loi] {thong_bao}", file=sys.stderr)
    return 1


def tao_nhat_ky(tep: Path, muc_do: str, dinh_dang: str, ma_hoa: str) -> None:
    """
    Cau hinh logging de ghi nhat ky hoat dong cua chuong trinh vao tep
    Moi lan chay se ghi de noi dung nhat ky cua lan chay truoc

    Tham so:
        tep: Duong dan den tep luu nhat ky
        muc_do: Muc do ghi nhat ky, vi du "INFO"
        dinh_dang: Dinh dang noi dung cua moi dong nhat ky
        ma_hoa: Bang ma dung de ghi tep nhat ky

    Tra ve:
        None
    """
    tep.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=tep, filemode="w", encoding=ma_hoa,
                        format=dinh_dang, level=muc_do, force=True)


def chay_nap(cau_hinh: object) -> None:
    """
    Thuc hien giai doan nap du lieu gom doc hai bang CSV, doc bang tra ma
    va luu bang du lieu sau khi ghep

    Tham so:
        cau_hinh: Doi tuong CauHinh dang duoc su dung

    Tra ve:
        None

    Ngoai le:
        LoiDuLieu: Khi khong doc duoc mot trong cac nguon du lieu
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


def chay_giai_doan(ten: str, cau_hinh: object) -> None:
    """
    Chay mot giai doan, tinh thoi gian thuc hien va in ra mot dong
    thong bao khi giai doan hoan tat

    Tham so:
        ten: Ten giai doan can thuc hien
        cau_hinh: Doi tuong CauHinh dang duoc su dung

    Tra ve:
        None

    Ngoai le:
        LoiDuLieu: Khi giai doan gap loi du lieu hoac chua duoc cai dat
    """
    from tai_nan_giao_thong.lop_co_so import LoiDuLieu

    log = logging.getLogger("chay")
    bat_dau = time.perf_counter()  

    if ten == "nap":
        log.info(f"Bat dau giai doan {ten}")
        chay_nap(cau_hinh)
    else:
        raise LoiDuLieu(f"Giai doan {ten} chua duoc cai dat")

    so_giay = time.perf_counter() - bat_dau
    log.info(f"Xong giai doan {ten} sau {so_giay:.1f} giay")
    print(f"[xong] {ten}")


def main() -> int:
    """Doc tham so, doc cau hinh, mo nhat ky roi chay cac giai doan

    Tra ve:
        Ma thoat: 0 khi thanh cong, 1 khi co loi
    """
    tham_so = doc_tham_so()

    sys.path.insert(0, str(THU_MUC_GOC / "src"))
    from tai_nan_giao_thong.cau_hinh import CauHinh
    from tai_nan_giao_thong.lop_co_so import LoiDuLieu

    # doc tep cau hinh va khoi nhat_ky
    try:
        cau_hinh = CauHinh.tu_tep(tham_so.cau_hinh)
        nhat_ky = cau_hinh.lay("nhat_ky")
    except LoiDuLieu as loi:
        return bao_loi(str(loi))
    if not isinstance(nhat_ky, dict):
        return bao_loi("Khoi nhat_ky trong tep cau hinh phai la tu dien")

    os.environ[CauHinh.BIEN_MOI_TRUONG] = str(Path(tham_so.cau_hinh).resolve())

    # mo tep nhat ky
    tao_nhat_ky(cau_hinh.duong_dan("nhat_ky"), nhat_ky["muc_do"],
                nhat_ky["dinh_dang"], nhat_ky["ma_hoa"])
    log = logging.getLogger("chay")
    log.info(f"Lenh: --giai-doan {tham_so.giai_doan}, {cau_hinh!r}")

    # chon cac giai doan can chay
    if tham_so.giai_doan == "tat-ca":
        cac_giai_doan = GIAI_DOAN
    else:
        cac_giai_doan = (tham_so.giai_doan,)

    # chay lan luot; gap loi thi ghi nhat ky, in mot dong, tra ma 1
    try:
        for ten in cac_giai_doan:
            chay_giai_doan(ten, cau_hinh)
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
