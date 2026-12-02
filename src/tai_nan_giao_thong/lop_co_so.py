"""
Lop truu tuong va lop dung chung cua chuong trinh.
Module gom 3 ngoai le rieng cua chuong trinh va giao dien chung.
"""

class LoiDuLieu(Exception):
    """Goc cua moi ngoai le do chuong trinh chu dong phat ra."""

class ThieuCotError(LoiDuLieu):
    """Bang hoac tep thieu cot bat buoc."""

    def __init__(self, tep: str, cot: list[str]) -> None:
        """Khoi tao ngoai le ThieuCotError.

        Tham so:
            tep: ten tep (hoac ten bang) bi thieu cot.
            cot: danh sach ten cot bi thieu.
        """
        super().__init__(f"Tep {tep} thieu cot: {', '.join(cot)}")
        self.tep = tep
        self.cot = cot

class CauHinhError(LoiDuLieu):
    """Tep cau hinh thieu khoa hoac co gia tri sai."""