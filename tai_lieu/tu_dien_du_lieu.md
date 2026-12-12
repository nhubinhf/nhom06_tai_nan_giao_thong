# Từ điển dữ liệu – Nhóm 06 (STATS19 Great Britain 2023–2025)

## 1. Giới thiệu

Bảng dữ liệu sau làm sạch được lưu tại:

`data/processed/bang_sach.pkl`

Bảng được tạo ra bằng lệnh:

`python chay.py --giai-doan lam-sach`

**Đặc điểm dữ liệu:**

- Mỗi dòng biểu diễn một thương vong (một nạn nhân trong một vụ va chạm).
- Số dòng: 389.128.
- Số cột: 12.
- Phạm vi dữ liệu: Great Britain, từ năm 2023 đến năm 2025.

**Nguồn dữ liệu:**

Road Safety Open Data (STATS19), Department for Transport, giấy phép Open Government Licence v3.0.

Ý nghĩa các mã được tham khảo từ Data Guide 2025 trong thư mục `data/external/`.

## 2. Các cột của bảng sạch

| Cột | Ý nghĩa | Kiểu dữ liệu | Đơn vị | Miền giá trị | Khi nào thiếu? | Nguồn / cách tạo |
|---|---|---|---|---|---|---|
| `collision_index` | Mã định danh vụ va chạm | Chuỗi | – | 13 ký tự, ví dụ `2023010427324`; nhiều dòng (nạn nhân) có thể chung một mã | Không thiếu | Collision, casualty (khóa ghép) |
| `collision_year` | Năm xảy ra vụ va chạm | Int16 | Năm | 2023, 2024, 2025 | Không thiếu | Collision |
| `ngay` | Ngày xảy ra vụ va chạm | datetime | Ngày | 01/01/2023 – 31/12/2025 | Khi `date` sai định dạng | Đọc từ `date` theo định dạng `%d/%m/%Y` |
| `thu` | Thứ trong tuần | Int8 | – | 0 = thứ Hai, 1 = thứ Ba, ..., 6 = Chủ nhật | Khi `ngay` thiếu | Tạo từ `ngay.dt.dayofweek` |
| `gio` | Giờ xảy ra va chạm (giờ đồng hồ, giờ địa phương) | Int8 | Giờ | 0 – 23, ví dụ 08:30 → 8 | Khi `time` sai định dạng | Đọc từ `time` theo định dạng `%H:%M` |
| `o_gio_tuan` | Ô giờ trong tuần (1 trong 168 ô) | Int16 | Giờ tính từ 00:00 thứ Hai | 0 – 167, bằng `thu × 24 + gio` | Khi `thu` hoặc `gio` thiếu | Tạo mới từ `thu` và `gio` |
| `road_type` | Mã loại đường | category | – | 1, 2, 3, 6, 7 (xem `loai_duong`) | Mã -1 và 9 (Unknown) | Collision |
| `junction_detail` | Mã loại nút giao | category | – | 0, 13, 16, 17, 18, 19, 99 (xem `loai_nut_giao`) | Mã -1 | Collision; mã -1 được đổi thành 99 khi mã cũ là 99 |
| `casualty_type` | Mã loại người bị thương vong | category | – | 0 – 99, gồm 23 mã (ví dụ: 0 người đi bộ, 1 xe đạp, 9 ô tô) | Mã -1 | Casualty |
| `nhom_nguoi` | Nhóm người tham gia giao thông | Chuỗi | – | Người đi bộ, Xe đạp, Xe máy, Ô tô, Van và xe tải, Xe buýt và tàu điện, Xe điện cá nhân, Khác, Không xác định, Chưa phân loại | Không thiếu | Gom nhóm từ `casualty_type` theo cấu hình `nhom_nguoi` |
| `loai_duong` | Tên loại đường | Chuỗi | – | Roundabout, One way street, Dual carriageway, Single carriageway, Slip road | Khi `road_type` thiếu | Tra nhãn từ bảng tra mã |
| `loai_nut_giao` | Tên loại nút giao | Chuỗi | – | Not at junction or within 20 metres, T or staggered junction, Crossroads, Junction with more than four arms (not roundabout), Using private drive or entrance, Other junction, unknown (self reported) | Khi `junction_detail` thiếu | Tra nhãn từ bảng tra mã |

## 3. Ghi chú về dữ liệu thiếu và xử lý dữ liệu

- Giá trị thiếu được giữ lại và đếm, không tự ý xóa dòng.
- Chỉ các vụ va chạm bị xác định là trùng mới bị loại bỏ.
- Trên dữ liệu thật, có 4 dòng bị loại do trùng lặp.
- Các mã thiếu được chuyển thành `pd.NA` theo quy tắc trong cấu hình.
- Không tự động điền giá trị trung bình hoặc giá trị thay thế cho các ô thiếu.
- Ngày và giờ không hợp lệ được chuyển thành giá trị thiếu; các dòng tương ứng vẫn được giữ lại.

## 4. Thống kê sau khi làm sạch dữ liệu thật

| Loại xử lý | Kết quả |
|---|---:|
| `gia_tri_thieu` | 22.374 ô |
| `ban_ghi_trung` | 4 dòng |
| `kieu_sai` | 0 ô |
| `danh_muc_chuan_hoa` | 4.815 ô |

**Kết quả cuối cùng:**

- Trước làm sạch: 389.132 dòng.
- Sau làm sạch: 389.128 dòng.
- Số cột: 12.

## 5. Quyết định làm sạch

Các quyết định xử lý dữ liệu được thực hiện theo quy tắc trong `cau_hinh.yaml` và được giải thích thêm trong README, mục *Quyet dinh lam sach du lieu*.