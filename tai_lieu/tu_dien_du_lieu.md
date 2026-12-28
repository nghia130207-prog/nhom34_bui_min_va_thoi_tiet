# Từ điển dữ liệu và nhật ký quyết định làm sạch

Tài liệu mô tả cấu trúc bảng dữ liệu sạch đầu ra của hàm `lam_sach(df)` trong `src/bui_min_thoi_tiet/lam_sach.py`, thống kê số dòng qua từng khâu, các quyết định xử lý khuyết tật dữ liệu và những giới hạn cần lưu ý khi diễn giải kết quả phân tích.

## 1. Nguồn dữ liệu thô và quy mô qua các bước

| Bước | Bảng / Nguồn | Số dòng × Số cột | Ghi chú | 
| ----- | ----- | ----- | ----- | 
| Nguồn 1 | Danh sách trạm (`danh_sach_tram.csv`, OpenAQ) | 63 × 10 | Khóa `cam_bien_id` duy nhất 63/63; lọc đúng 2 trạm `21631` (TP.HCM) và `21632` (Hà Nội). | 
| Nguồn 2 | PM2.5 theo giờ (4 tệp OpenAQ 2022–2023) | 29.100 × 33 | Gồm Hà Nội (2022–2023) và TP.HCM (2022–2023). | 
| Nguồn 3 | Thời tiết theo giờ (Open-Meteo 2022–2023) | 35.040 × 4 | Đủ 17.520 giờ/thành phố, không thiếu, không trùng khóa. | 
| Sau ghép | `ghep_nguon(df_pm25, df_tram, df_thoi_tiet)` | 29.100 × 38 | Không mất dòng và không có bản ghi không khớp ở cả hai bước nối (`khong_khop = 0`). | 
| Sau làm sạch | `lam_sach(df_ghep)` | **21.553 × 10** | Loại **7.547** dòng (`5.044` thiếu `NaN` + `2.503` mã lỗi cảm biến `985.0`). | 

**Phân bố số dòng sạch theo thành phố và năm:**

| Thành phố | Năm | Số dòng sạch | Khoảng thời gian có dữ liệu hợp lệ | 
| ----- | ----- | ----- | ----- | 
| Ha Noi | 2022 | 6.520 | 01/01/2022 – 31/12/2022 | 
| Ha Noi | 2023 | 6.445 | 01/01/2023 – 27/12/2023 09:00 | 
| TP.HCM | 2022 | 5.880 | 01/01/2022 – 31/12/2022 | 
| TP.HCM | 2023 | 2.708 | 01/01/2023 – 16/07/2023 16:00 | 
| **Tổng** | **2022–2023** | **21.553** | **01/01/2022 00:00 – 27/12/2023 09:00** | 

## 2. Kết quả kiểm đếm `thong_ke_lam_sach(df_ghep, df_sach)`

| Khóa | Đơn vị đếm | Giá trị thực tế | Cách tính | 
| ----- | ----- | ----- | ----- | 
| `gia_tri_thieu` | Ô | **7.547** | Ô thiếu (`NaN`/`NaT`) trên 6 cột nền cộng với ô `pm25` mang mã lỗi (`985.0`) hoặc giá trị âm (`< 0`), không đếm trùng ô sai kiểu. | 
| `ban_ghi_trung` | Dòng | **0** | Số dòng dư trùng khóa `(cam_bien_id, thoi_diem)` trên tập dòng hợp lệ. | 
| `kieu_sai` | Ô | **0** | Số ô không rỗng ở 5 cột số/thời gian nhưng bị ép kiểu `errors="coerce"` chuyển thành `NaN`/`NaT`. | 
| `danh_muc_chuan_hoa` | Ô | **29.100** | Số ô tên trạm/thành phố gốc (`"Hanoi"`, `"US Diplomatic Post: Ho Chi Minh City"`) được ánh xạ sang `"Ha Noi"` / `"TP.HCM"`. | 

## 3. Từ điển 10 cột bảng sạch

| Tên cột | Ý nghĩa | Kiểu dữ liệu | Đơn vị | Miền giá trị thực tế | Nguồn gốc / công thức suy dẫn | 
| ----- | ----- | ----- | ----- | ----- | ----- | 
| `thoi_diem` | Mốc thời gian quan trắc theo giờ Việt Nam (UTC+7), đã bỏ thông tin lệch múi giờ (naive) | `datetime64[ns]` | Giờ địa phương | `2022-01-01 00:00:00` đến `2023-12-27 09:00:00` | Từ `period.datetimeFrom.local` (OpenAQ), ghép với `time` (Open-Meteo). | 
| `thanh_pho` | Nhãn thành phố chuẩn hóa không dấu | `str` (`object`) | — | `"Ha Noi"` (12.965), `"TP.HCM"` (8.588) | Ánh xạ từ `ten_tram` / `thanh_pho` theo bảng `chuan_hoa_thanh_pho` trong `cau_hinh.yaml`. | 
| `cam_bien_id` | Mã định danh cảm biến PM2.5 trên OpenAQ | `int64` | — | `21631` (TP.HCM), `21632` (Hà Nội) | Lấy từ cột `cam_bien_id` của bảng OpenAQ / `danh_sach_tram.csv`. | 
| `pm25` | Nồng độ bụi mịn PM2.5 trung bình giờ | `float64` | µg/m³ | `0.0` đến `347.0` (trung vị `27.0`, trung bình `35.96`) | Lấy từ `value` (OpenAQ), đã loại `NaN`, mã lỗi `985.0` và giá trị âm. | 
| `toc_do_gio_kmh` | Tốc độ gió ở độ cao 10 m | `float64` | km/h | `0.0` đến `34.3` (trung vị `8.0`, trung bình `8.71`) | Lấy từ `wind_speed_10m` (Open-Meteo). | 
| `luong_mua_mm` | Lượng mưa trong giờ | `float64` | mm | `0.0` đến `20.0` (trung vị `0.0`, trung bình `0.27`) | Lấy từ `precipitation` (Open-Meteo). | 
| `muc_gio` | Phân nhóm mức gió theo ngưỡng cấu hình | `str` (`object`) | — | `"Lang gio"` (6.613), `"Gio vua"` (12.854), `"Gio manh"` (2.086) | `< 6.0`: `"Lang gio"`; `6.0 <= v < 15.0`: `"Gio vua"`; `>= 15.0`: `"Gio manh"` (ngưỡng đọc từ `cau_hinh.yaml`). | 
| `co_mua` | Cờ báo giờ có mưa hay không | `bool` | — | `False` (15.585), `True` (5.968) | `luong_mua_mm > 0`. | 
| `vuot_nguong` | Cờ báo nồng độ PM2.5 vượt ngưỡng an toàn | `bool` | — | `False` (14.096), `True` (7.457) | `pm25 > 35.0` (ngưỡng `nguong_pm25_an_toan` đọc từ `cau_hinh.yaml`). | 
| `mua_trong_nam` | Nhãn mùa phục vụ so sánh giữa hai thành phố | `str` (`object`) | — | `"Mua mua"` (12.233), `"Mua kho"` (9.320) | Tháng thuộc `5, 6, 7, 8, 9, 10`: `"Mua mua"`; các tháng còn lại: `"Mua kho"` (đọc từ `cau_hinh.yaml`). | 

## 4. Bảng quyết định làm sạch

| Khuyết tật / Vấn đề | Cách xử lý | Lý do và hệ quả nếu chọn phương án khác | 
| ----- | ----- | ----- | 
| **Mã lỗi cảm biến `pm25 = 985.0`** (2.503 dòng, toàn bộ ở TP.HCM; giá trị ≥ 500 duy nhất) | Chuyển thành `NaN` rồi loại bỏ dòng; đọc danh sách `ma_loi_pm25` từ `cau_hinh.yaml`. | Đây là mã lỗi kỹ thuật của cảm biến, không phải ô nhiễm thực. Nếu giữ lại, trung bình PM2.5 và tỷ lệ vượt ngưỡng tại TP.HCM sẽ bị kéo tăng sai lệch nghiêm trọng. | 
| **Thiếu giá trị `pm25 = NaN`** (5.044 dòng: HN 2.110, TP.HCM 2.934) | Loại bỏ dòng bằng `dropna`. | Không nội suy (`fillna`) vì dữ liệu theo giờ biến động mạnh và thiếu kéo dài (đặc biệt cuối năm 2023 ở TP.HCM); nội suy sẽ tự tạo số liệu giả và làm méo tỷ lệ vượt ngưỡng. | 
| **10 dòng `pm25 = 0.0`** (8 dòng HN 2023, 2 dòng TP.HCM 2022; không có số âm) | **Giữ nguyên**. | Đây là giá trị biên hợp lệ (không âm, không gắn cờ lỗi cảm biến). Xóa đi sẽ làm thiên lệch nhẹ phần đuôi thấp của phân phối. | 
| **Giá trị cao cực đại `pm25 = 347.0`** (139 dòng, TP.HCM tháng 04/2023) và không lọc ngoại lai theo IQR | **Giữ nguyên**. | Nằm trong khoảng hợp lý về vật lý nên không bị loại theo quy tắc làm sạch hiện tại (không cắt IQR để tránh xóa đợt ô nhiễm thật), nhưng lặp hằng số kéo dài (130 giờ từ 16–22/04 và 9 giờ sáng 28/04) nên nghi là lỗi kẹt cảm biến; nhóm giữ nguyên trong bảng sạch và phân tích ảnh hưởng riêng trong báo cáo (Mục 3.3, 5.4 và Giới hạn). | 
| **Lệch múi giờ** (`+07:00` ở OpenAQ vs naive ở Open-Meteo) | Đưa về `Asia/Ho_Chi_Minh` rồi bỏ thông tin múi giờ (`tz_localize(None)`) thành `datetime64[ns]` trước khi nối bảng. | Đảm bảo hai bảng khớp chính xác cùng giờ Việt Nam; tránh lỗi `TypeError` khi `merge` cột tz-aware với tz-naive trên Pandas. | 
| **Trùng khóa `(cam_bien_id, thoi_diem)`** (0 dòng trên dữ liệu thật) | Sắp xếp ổn định (`kind="mergesort"`) rồi giữ dòng đầu (`keep="first"`). | Bảo đảm tính lũy đẳng và tái lập nếu dữ liệu mở rộng sau này xuất hiện bản ghi gửi lặp. | 
| **Trùng khóa ở bảng trạm `danh_sach_tram.csv`** (khóa thật duy nhất 63/63) | Kiểm tra trước khi nối; nếu trùng sẽ ném `LoiLamSachError`. | Ngăn tình trạng nhân đôi dòng âm thầm khi ghép `many_to_one`. | 
| **Tên thành phố / trạm không thống nhất** (`"Hanoi"`, `"US Diplomatic Post: Ho Chi Minh City"`) | Chuẩn hóa về đúng 2 nhãn `"Ha Noi"` và `"TP.HCM"` qua `cau_hinh.yaml`. | Tránh việc `groupby` tách nhầm cùng một thành phố thành nhiều nhóm. | 
| **Khuyết tật `hasFlags`** (OpenAQ có 5.611 dòng gắn cờ `hasFlags=True`) | Không lọc theo `hasFlags`, chỉ lọc trực tiếp theo `NaN` và mã lỗi `985.0`. | Ghi nhận riêng trong phần giới hạn vì `hasFlags` có thể bao gồm nhiều loại cờ khác nhau ngoài giá trị lỗi PM2.5. | 

## 5. Giới hạn dữ liệu cần nêu trong báo cáo

1. **Độ lệch quy ước 1 giờ của lượng mưa (`precipitation`):** Dữ liệu PM2.5 ghép trên `period.datetimeFrom.local == time`, trong khi `precipitation` của Open-Meteo được tổng hợp theo giờ kết thúc. Điều này tạo độ lệch quy ước 1 giờ giữa thời điểm đo PM2.5 và lượng mưa tương ứng.

2. **Dùng chung mốc mùa mưa tháng 5–10 cho cả hai miền:** Quy ước `thang_mua_mua: [5, 6, 7, 8, 9, 10]` được áp dụng thống nhất cho cả Hà Nội và TP.HCM để dễ so sánh trên cùng trục thời gian, dù thực tế mùa mưa ở hai miền có thể lệch nhẹ nhau vài tuần.

3. **Mất dữ liệu TP.HCM nửa cuối năm 2023:** Sau bước làm sạch, TP.HCM chỉ còn dữ liệu hợp lệ đến `2023-07-16 16:00:00` (2.708 giờ trong năm 2023 so với 6.445 giờ của Hà Nội), nên cần cẩn trọng khi so sánh tỷ lệ theo năm giữa hai thành phố.

4. **Giấy phép trạm `21631` (TP.HCM):** Cả OpenAQ API và trang [OpenAQ Explorer #7440](https://explore.openaq.org/locations/7440) (`US Diplomatic Post: Ho Chi Minh City`) đều **không gắn nhãn `License` riêng** (`Owner: Unknown Governmental Organization`, `Provider: Ho Chi Minh City`, `Instrument: Government Monitor`, `Reporting since 09/11/2016`). Không sửa tay file gốc `data/raw/danh_sach_tram.csv`; nhóm sử dụng công khai theo điều khoản nền tảng OpenAQ cho mục đích học tập (đã cập nhật đồng bộ trong `README.md`).
