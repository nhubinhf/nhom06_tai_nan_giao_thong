"""Doc va kiem tra tep cau_hinh.yaml."""

import os
from pathlib import Path

import yaml

from .lop_co_so import CauHinhError


# =====================================================================
# Nguoi phu trach: Pham Khanh An
# Noi dung: lop CauHinh, doc va kiem tra cau_hinh.yaml
# =====================================================================
class CauHinh:
    """Doc, kiem tra cau_hinh.yaml va cap gia tri cho cac lop khac.

    Moi duong dan trong tep la tuong doi, tinh tu thu muc chua tep cau hinh.

    Tham so:
        du_lieu: tu dien doc tu tep YAML.
        tep: duong dan tep cau hinh da doc.

    Ngoai le:
        CauHinhError: khi thieu khoi bat buoc hoac cau hinh khong hop le.
    """

    BIEN_MOI_TRUONG = "STATS19_CAU_HINH"
    TEN_TEP_MAC_DINH = "cau_hinh.yaml"
    KHOI_BAT_BUOC = ("du_an", "seed", "duong_dan", "nguon", "nap",
                     "lam_sach", "phan_tich", "bieu_do", "bang", "nhat_ky")

    def __init__(self, du_lieu: dict, tep: Path) -> None:
        if not isinstance(du_lieu, dict):
            raise CauHinhError(f"Tep cau hinh {tep} khong phai mot tu dien YAML")

        thieu = [khoi for khoi in self.KHOI_BAT_BUOC if khoi not in du_lieu]

        if thieu:
            raise CauHinhError(f"Tep cau hinh {tep} thieu khoi: {', '.join(thieu)}")

        for khoi in self.KHOI_BAT_BUOC:
            if khoi == "seed":
                continue

            if not isinstance(du_lieu[khoi], dict):
                raise CauHinhError(f"Khoi {khoi} trong tep cau hinh phai la tu dien")

        self._du_lieu = du_lieu
        self._tep = Path(tep).resolve()

    @classmethod
    def tu_tep(cls, duong_dan: str | Path) -> "CauHinh":
        """Tao cau hinh tu mot tep YAML.

        Tham so:
            duong_dan: duong dan toi tep YAML.

        Tra ve:
            Doi tuong CauHinh da kiem tra.

        Ngoai le:
            CauHinhError: khi khong co tep, tep sai cu phap
            hoac khong doc duoc tep.
        """
        tep = Path(duong_dan)

        if not tep.is_file():
            raise CauHinhError(f"Khong tim thay tep cau hinh {tep}")

        try:
            du_lieu = yaml.safe_load(tep.read_text(encoding="utf-8"))

        except yaml.YAMLError as loi:
            raise CauHinhError(f"Tep cau hinh {tep} sai cu phap YAML: {loi}") from loi

        except (OSError, UnicodeDecodeError) as loi:
            raise CauHinhError(f"Khong the doc tep cau hinh {tep}: {loi}") from loi

        return cls(du_lieu, tep)

    @classmethod
    def mac_dinh(cls) -> "CauHinh":
        """Doc tep cau hinh dang dung cho lan chay hien tai.

        Lay tep ghi trong bien moi truong STATS19_CAU_HINH neu co,
        neu khong thi lay cau_hinh.yaml o thu muc goc cua kho.

        Tra ve:
            Doi tuong CauHinh.

        Ngoai le:
            CauHinhError: khi khong doc duoc tep.
        """
        tep = os.environ.get(cls.BIEN_MOI_TRUONG)

        if not tep:
            tep = (Path(__file__).resolve().parents[2] / cls.TEN_TEP_MAC_DINH)

        return cls.tu_tep(tep)

    @property
    def thu_muc_goc(self) -> Path:
        """Thu muc chua tep cau hinh, goc cua moi duong dan tuong doi.

        Tra ve:
            Duong dan thu muc goc.
        """
        return self._tep.parent

    @property
    def seed(self) -> int:
        """Gia tri seed cho moi cho co yeu to ngau nhien.

        Tra ve:
            So nguyen seed trong cau hinh.

        Ngoai le:
            CauHinhError: khi seed khong phai so nguyen.
        """
        gia_tri = self.lay("seed")

        if not isinstance(gia_tri, int) or isinstance(gia_tri, bool):
            raise CauHinhError("Gia tri seed phai la so nguyen")

        return gia_tri

    def lay(self, khoa: str) -> object:
        """Lay gia tri theo khoa co dau cham, vi du 'nap.khoa_ghep'.

        Tham so:
            khoa: chuoi cac khoa long nhau, noi bang dau cham.

        Tra ve:
            Gia tri tuong ung trong tep cau hinh.

        Ngoai le:
            CauHinhError: khi khong co khoa.
        """
        gia_tri: object = self._du_lieu

        for phan in khoa.split("."):
            if not isinstance(gia_tri, dict) or phan not in gia_tri:
                raise CauHinhError(f"Tep cau hinh {self._tep.name} thieu khoa {khoa}")

            gia_tri = gia_tri[phan]

        return gia_tri

    def tuyet_doi(self, tuong_doi: str | Path) -> Path:
        """Doi mot duong dan tuong doi trong cau hinh thanh duong dan day du.

        Tham so:
            tuong_doi: duong dan tinh tu thu muc goc.

        Tra ve:
            Duong dan day du.
        """
        return self.thu_muc_goc / Path(tuong_doi)

    def duong_dan(self, ten: str) -> Path:
        """Lay mot duong dan trong khoi duong_dan.

        Tham so:
            ten: khoa trong khoi duong_dan, vi du 'raw' hoac 'nhat_ky'.

        Tra ve:
            Duong dan day du.

        Ngoai le:
            CauHinhError: khi khong co khoa hoac gia tri khong hop le.
        """
        gia_tri = self.lay(f"duong_dan.{ten}")

        if not isinstance(gia_tri, (str, Path)) or not str(gia_tri).strip():
            raise CauHinhError(f"Duong dan {ten} trong tep cau hinh khong hop le")

        return self.tuyet_doi(gia_tri)

    def __repr__(self) -> str:
        return f"CauHinh(tep={self._tep.name!r})"
