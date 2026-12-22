# Phân tích thời điểm xảy ra thương vong giao thông đường bộ trong tuần ở Great Britain 2023–2025

Đồ án cuối kỳ MTH10605 – Python cho Khoa học Dữ liệu, nhóm 06. Gói mã nguồn: `tai_nan_giao_thong`.

## Cau hoi phan tich

> Ở Great Britain giai đoạn 2023–2025, thương vong giao thông đường bộ tập trung vào những khung giờ nào trong tuần, và mức tập trung đó thay đổi nhiều nhất theo yếu tố nào trong ba yếu tố: nhóm người tham gia giao thông, loại đường hay loại nút giao?

Câu hỏi được chia thành hai phần:

1. **Tập trung ở đâu:** đếm thương vong trong 168 ô (7 thứ × 24 giờ). Đo tỷ lệ thương vong rơi vào khung giờ cao điểm, gồm thứ Hai đến thứ Sáu, các giờ 7, 8, 9, 15, 16, 17 và 18, tổng cộng 35 trên 168 ô.
2. **Thay đổi theo yếu tố nào:** với từng yếu tố, tính tỷ lệ cao điểm của mỗi nhóm. Yếu tố có chênh lệch lớn nhất giữa nhóm cao nhất và nhóm thấp nhất là yếu tố làm mức tập trung thay đổi nhiều nhất.

## Nguon du lieu

| Tệp | Nguồn | Nội dung | Nằm ở |
|---|---|---|---|
| `dft-road-casualty-statistics-collision-2023.csv`, `-2024.csv`, `-2025.csv` | [Road Safety Open Data (STATS19), Department for Transport](https://www.gov.uk/government/statistical-data-sets/road-safety-open-data) | Mỗi dòng là một vụ va chạm: ngày, giờ, vị trí, loại đường, loại nút giao | `data/raw/` |
| `dft-road-casualty-statistics-casualty-2023.csv`, `-2024.csv`, `-2025.csv` | Cùng trang trên | Mỗi dòng là một nạn nhân: loại người tham gia giao thông | `data/raw/` |
| `dft-road-casualty-statistics-road-safety-open-dataset-data-guide-2025.xlsx` | Cùng trang trên, mục *Data guide* | Bảng tra mã sang nhãn chữ | `data/external/` |

- **Giấy phép:** Open Government Licence v3.0.
- **Kích thước:** sau khi ghép nạn nhân với vụ va chạm có 389.132 dòng × 15 cột. Sau khi làm sạch còn 389.128 dòng × 12 cột.
- **Ý nghĩa các cột:** xem `tai_lieu/tu_dien_du_lieu.md`.

## Cach chay

**1. Tải mã nguồn và tạo môi trường ảo**

```bash
git clone https://github.com/nhubinhf/nhom06_tai_nan_giao_thong nhom06_tai_nan_giao_thong
cd nhom06_tai_nan_giao_thong
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate
pip install -r requirements.txt
```

**2. Dữ liệu thô**

Dữ liệu thô đã có sẵn trong kho: 6 tệp CSV ở `data/raw/` và tệp Excel ở `data/external/`, nên không cần tải thêm. Không mở hay sửa các tệp này.

**3. Chạy kiểm thử**

Kiểm thử chỉ dùng tệp mẫu trong `tests/du_lieu_mau/`, không cần mạng và không cần thư mục `data/`.

```bash
pytest -q
```

**4. Chạy toàn bộ chương trình**

```bash
python chay.py --giai-doan tat-ca
```

Lệnh này chạy lần lượt 4 giai đoạn (`nap`, `lam-sach`, `phan-tich`, `bieu-do`), rồi ghi `ket_qua/tom_tat.json`. Trên máy nhóm mất khoảng 1 phút.

```mermaid
flowchart LR
    A[nap] --> B[lam-sach] --> C[phan-tich] --> D[bieu-do] --> E[tom_tat.json]
```

Muốn chạy riêng một giai đoạn thì thay `tat-ca` bằng tên giai đoạn, ví dụ `python chay.py --giai-doan phan-tich`. Mọi đường dẫn và tham số nằm trong `cau_hinh.yaml`.

## Cau truc thu muc

```text
nhom06_tai_nan_giao_thong/
|-- README.md                  # tep nay
|-- PHAN_CONG.md               # bang phan cong va so commit
|-- requirements.txt           # thu vien, ghim phien ban
|-- cau_hinh.yaml              # moi duong dan va tham so
|-- chay.py                    # diem vao duy nhat
|-- .gitignore                 # bo qua data/interim, data/processed, ket_qua, .venv
|-- data/
|   |-- raw/                   # 6 tep CSV goc, co trong kho, chi doc
|   |-- external/              # bang tra ma Excel (data guide)
|   |-- interim/               # bang_ghep.pkl (sau khi nap va ghep)
|   `-- processed/             # bang_sach.pkl, thong_ke_lam_sach.json, ket_qua_phan_tich.json
|-- src/
|   `-- tai_nan_giao_thong/
|        |-- __init__.py       # xuat 6 ham cong khai
|        |-- cau_hinh.py       # doc va kiem tra cau_hinh.yaml
|        |-- lop_co_so.py      # 3 ngoai le, 3 lop truu tuong
|        |-- nap.py            # nap CSV, bang tra ma, ghep bang
|        |-- lam_sach.py       # 4 buoc lam sach
|        |-- phan_tich.py      # ma tran gio-tuan, so sanh yeu to, tom_tat.json
|        `-- bieu_do.py        # 5 bieu do
|-- tests/
|   |-- du_lieu_mau/           # tep mau nho cho kiem thu
|   |-- test_nap.py
|   |-- test_lam_sach.py
|   |-- test_phan_tich.py
|   `-- test_bieu_do.py
|-- notebooks/
|   `-- 1.0-khao-sat-ban-dau.ipynb
|-- ket_qua/
|   |-- hinh/                  # h1 den h5 (png, 150 dpi)
|   |-- bang/                  # b1, b2, b3 (csv)
|   |-- tom_tat.json
|   `-- nhat_ky.log
`-- tai_lieu/
    |-- BAO_CAO.pdf
    |-- SLIDE.pdf
    `-- tu_dien_du_lieu.md
```

## Danh sach lop

```mermaid
flowchart LR
    NguonDuLieu --> NguonCsvStats19 & NguonBangTraMaExcel
    BuocLamSach --> BoLoaiTrung & BoChuanHoaDanhMuc & BoXuLyGiaTriThieu & BoChuyenKieuThoiGian
    BieuDo --> BieuDoNhietGioTuan & BieuDoYeuTo & BieuDoKetLuan
    BieuDoYeuTo --> BieuDoQueKeo & BieuDoCotDamNhat & BieuDoCotChong
```

Sơ đồ trên chỉ quan hệ kế thừa: mỗi mũi tên đi từ lớp cha sang lớp con. `NguonDuLieu`, `BuocLamSach` và `BieuDo` là 3 lớp trừu tượng.

| Lớp | Tệp | Trách nhiệm |
|---|---|---|
| `LoiDuLieu` | `lop_co_so.py` | Lớp gốc của mọi ngoại lệ do chương trình chủ động phát ra. |
| `ThieuCotError` | `lop_co_so.py` | Báo bảng hoặc tệp thiếu cột bắt buộc, kèm tên các cột thiếu. |
| `CauHinhError` | `lop_co_so.py` | Báo tệp cấu hình thiếu khóa hoặc có giá trị sai. |
| `NguonDuLieu` | `lop_co_so.py` | Lớp trừu tượng: giao diện nạp chung cho mọi loại nguồn dữ liệu. |
| `BuocLamSach` | `lop_co_so.py` | Lớp trừu tượng: khuôn chung cho một bước làm sạch, có thực hiện và thống kê. |
| `BieuDo` | `lop_co_so.py` | Lớp trừu tượng: tạo hình, gọi `ve()` của lớp con, lưu png 150 dpi rồi đóng hình. |
| `CauHinh` | `cau_hinh.py` | Đọc và kiểm tra `cau_hinh.yaml`, cấp giá trị và đường dẫn cho các lớp khác. |
| `NguonCsvStats19` | `nap.py` | Đọc các tệp CSV của một bảng STATS19 qua nhiều năm rồi nối dọc. |
| `NguonBangTraMaExcel` | `nap.py` | Đọc một trang tính của bảng tra mã Excel thành bảng dạng dài. |
| `BoNapDuLieu` | `nap.py` | Kiểm tra năm và khóa, ghép bảng nạn nhân với bảng va chạm, loại dòng mồ côi. |
| `BoLoaiTrung` | `lam_sach.py` | Tìm các vụ va chạm bị nhập hai lần và bỏ bản sau. |
| `BangTraMa` | `lam_sach.py` | Tra mã số sang nhãn chữ theo bảng tra mã DfT, sau khi sửa lỗi của bảng tra. |
| `BoChuanHoaDanhMuc` | `lam_sach.py` | Sửa mã sai, gắn nhãn chữ cho cột mã và gom `casualty_type` thành nhóm người. |
| `BoXuLyGiaTriThieu` | `lam_sach.py` | Đổi ô rỗng và các mã thiếu thành giá trị thiếu, rồi đếm số ô thiếu. |
| `BoChuyenKieuThoiGian` | `lam_sach.py` | Đọc ngày giờ, tạo cột thứ, giờ, ô giờ trong tuần và đổi kiểu cột. |
| `BoLamSach` | `lam_sach.py` | Chạy lần lượt 4 bước làm sạch và giữ lại các cột cần cho phân tích. |
| `MaTranGioTuan` | `phan_tich.py` | Đếm thương vong theo thứ và giờ, tính tỷ lệ rơi vào giờ cao điểm. |
| `BoSoSanhYeuTo` | `phan_tich.py` | So sánh tỷ lệ cao điểm giữa các nhóm của từng yếu tố và xếp hạng yếu tố. |
| `BoPhanTich` | `phan_tich.py` | Kiểm tra bảng sạch, dùng `MaTranGioTuan` và `BoSoSanhYeuTo` để tính bảng và trả lời câu hỏi. |
| `BoGhiKetQua` | `phan_tich.py` | Gom số liệu của cả chương trình và ghi `ket_qua/tom_tat.json`. |
| `BieuDoNhietGioTuan` | `bieu_do.py` | Vẽ H1: biểu đồ nhiệt 7 × 24 số thương vong theo thứ và giờ. |
| `BieuDoYeuTo` | `bieu_do.py` | Lớp cha của H2–H4: giữ yếu tố cần vẽ và lọc bảng b2 cho yếu tố đó. |
| `BieuDoQueKeo` | `bieu_do.py` | Vẽ H2: mỗi nhóm người lệch bao nhiêu điểm % so với tỷ lệ chung. |
| `BieuDoCotDamNhat` | `bieu_do.py` | Vẽ H3: cột ngang tỷ lệ cao điểm theo loại nút giao, màu đậm dần theo tỷ lệ. |
| `BieuDoCotChong` | `bieu_do.py` | Vẽ H4: cột chồng 100% phần trong và ngoài giờ cao điểm theo loại đường. |
| `BieuDoKetLuan` | `bieu_do.py` | Vẽ H5: so độ chênh của 3 yếu tố để kết luận yếu tố nào thay đổi nhiều nhất. |
| `BoVeBieuDo` | `bieu_do.py` | Tính bảng kết quả rồi vẽ lần lượt 5 biểu đồ theo cấu hình. |

**Thiết kế:**
- **Kế thừa:** 3 lớp trừu tượng `NguonDuLieu`, `BuocLamSach` và `BieuDo`, mỗi lớp có từ 2 lớp con trở lên.
- **Quan hệ chứa:** `BoPhanTich` chứa `MaTranGioTuan` và `BoSoSanhYeuTo`. `BoVeBieuDo` chứa `BoPhanTich` và danh sách `BieuDo`.
- **Hàm công khai:** 6 hàm trong `__init__.py` (`nap_du_lieu`, `lam_sach`, `thong_ke_lam_sach`, `tong_hop`, `tra_loi_cau_hoi`, `ve_bieu_do`) là lớp vỏ mỏng gọi các lớp trên.

## Quyet dinh lam sach du lieu

| Khuyết tật gặp phải | Cách xử lý | Lý do chọn cách đó |
|---|---|---|
| Bản ghi trùng: một vụ va chạm bị nhập hai lần với hai `collision_index` khác nhau | Coi là trùng khi khớp đủ 7 cột (ngày, giờ, lực lượng cảnh sát, 2 tọa độ, số xe, số thương vong) và có cùng danh sách `casualty_type`. Giữ vụ có mã nhỏ hơn. **Bỏ 4 dòng.** | Khóa chặt để không xóa nhầm hai vụ thật xảy ra gần nhau. Vụ thiếu tọa độ không xét trùng vì không đủ căn cứ. |
| Giá trị thiếu: mã `-1`, `road_type = 9` (Unknown) và ô rỗng | Đổi thành giá trị thiếu. Giữ dòng, không điền giá trị thay thế. **22.374 ô.** | Thiếu ở một cột không làm sai các cột khác của dòng. Điền giá trị là bịa dữ liệu. |
| Danh mục chưa chuẩn hóa: `junction_detail = -1` trong khi mã cũ là `99` | Đổi thành `99` ("unknown (self reported)") theo bảng chuyển đổi của DfT. Nhóm này không được đưa vào xếp hạng. **4.815 ô.** | Đây là lỗi khi DfT đổi mã cũ sang mã mới, không phải dữ liệu thiếu thật. |
| Sai kiểu: ngày và giờ lưu dạng chuỗi | Đọc theo định dạng `%d/%m/%Y` và `%H:%M`. Giá trị sai định dạng đổi thành giá trị thiếu. **0 ô sai.** | Cần thứ và giờ dạng số để đếm 168 ô giờ trong tuần. |

Số liệu trong bảng khớp `thong_ke_lam_sach` của `ket_qua/tom_tat.json`. Sau làm sạch còn 389.128 dòng, trước đó là 389.132 dòng.

## Ket qua chinh

Các số dưới đây lấy từ `ket_qua/tom_tat.json`:

| Câu hỏi | Kết quả |
|---|---|
| Tỷ lệ thương vong rơi vào khung giờ cao điểm | **37,6%** thương vong |
| Khung giờ cao điểm chiếm bao nhiêu thời gian trong tuần | **20,8%** (35 / 168 ô) |
| Ô giờ đông nhất | **Thứ Sáu 15h**, **5.804** thương vong |
| Yếu tố làm mức tập trung thay đổi nhiều nhất | **Nhóm người** (`nhom_nguoi`), chênh **11,0 điểm %**: Người đi bộ 45,1% so với Ô tô 34,1% |
| Yếu tố đứng thứ hai | Loại nút giao, chênh 6,7 điểm %: Using private drive or entrance 41,4% so với Junction with more than four arms 34,7% |
| Yếu tố thay đổi ít nhất | **Loại đường** (`loai_duong`), chênh 2,8 điểm %: Single carriageway 38,2% so với Dual carriageway 35,4% |

**Mức thay đổi theo từng yếu tố** (chênh lệch giữa nhóm cao nhất và thấp nhất, điểm %):

```text
Nhom nguoi     ███████████████████████████████████▌  11,0
Loai nut giao  █████████████████████▌                 6,7
Loai duong     █████████                              2,8
```

**Trả lời câu hỏi:** thương vong tập trung vào giờ đi làm và tan học, tan làm các ngày trong tuần. Khung giờ này chỉ chiếm 20,8% thời gian nhưng có 37,6% thương vong, đông nhất vào chiều thứ Sáu. Mức tập trung khác nhau nhiều nhất giữa các nhóm người tham gia giao thông: người đi bộ bị thương vong trong giờ cao điểm nhiều hơn hẳn người đi ô tô. Loại đường gần như không làm thay đổi mức tập trung.

**Biểu đồ:**
- `ket_qua/hinh/h1_nhiet_gio_tuan.png`: biểu đồ nhiệt thứ × giờ
- `ket_qua/hinh/h2_nhom_nguoi.png`: độ lệch của từng nhóm người
- `ket_qua/hinh/h3_loai_nut_giao.png`: loại nút giao
- `ket_qua/hinh/h4_loai_duong.png`: loại đường
- `ket_qua/hinh/h5_ket_luan_yeu_to.png`: so sánh 3 yếu tố

**Bảng:** `ket_qua/bang/b1_ma_tran_gio_tuan.csv`, `b2_ty_le_cao_diem_theo_yeu_to.csv`, `b3_xep_hang_yeu_to.csv`.

## Moi truong

| Mục | Giá trị |
|---|---|
| Hệ điều hành đã chạy thử | Windows 11 |
| Python | 3.13.7 |
| Thư viện chính | pandas 3.1.1, matplotlib 3.11.2, PyYAML 6.0.4, openpyxl 3.1.5, pytest 9.2.0 |
| Chạy notebook | ipykernel 7.4.0 |
| Danh sách đầy đủ | `requirements.txt` (43 gói, ghim bằng `==`) |
