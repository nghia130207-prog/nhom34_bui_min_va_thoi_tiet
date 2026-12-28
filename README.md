# Phân tích ảnh hưởng của gió và mưa đến bụi mịn PM2.5 tại Hà Nội và TP.HCM (2022–2023)

Dự án thuộc học phần **MTH10605 — Python cho Khoa học Dữ liệu** (Nhóm 34), tổ chức mã nguồn theo hướng đối tượng để nạp, làm sạch, hợp nhất, phân tích và trực quan hóa dữ liệu PM2.5 theo giờ kết hợp thời tiết.

## Cau hoi phan tich

Tại Hà Nội và TP.HCM giai đoạn 2022-2023, tỷ lệ số giờ nồng độ PM2.5 vượt ngưỡng an toàn (35 µg/m³) vào những giờ lặng gió không mưa cao gấp bao nhiêu lần những giờ có gió mạnh hoặc có mưa, và mức chênh lệch này thay đổi ra sao giữa mùa khô và mùa mưa?

## Nguon du lieu

Dữ liệu thô giai đoạn 2022–2023 nằm ở `data/raw/` (7 tệp, chỉ đọc, tổng ~25,8 MB; ghép từ **2 nguồn độc lập** là OpenAQ và Open-Meteo, kèm bảng danh sách trạm):

| Nguồn | Tệp trong `data/raw/` | Định dạng / Quy mô | Giấy phép / Ghi chú |
| --- | --- | --- | --- |
| Danh sách trạm (OpenAQ v3) | `danh_sach_tram.csv` | CSV — 63 dòng × 10 cột | Trạm `21632` (Hà Nội, AirNow): `US Public Domain`. Trạm `21631` (TP.HCM, `location 7440`, `US Diplomatic Post: Ho Chi Minh City`): cả OpenAQ API và trang [OpenAQ Explorer #7440](https://explore.openaq.org/locations/7440) đều **không gắn nhãn `License` riêng** (`Owner: Unknown Governmental Organization`, `Provider: Ho Chi Minh City`, `Instrument: Government Monitor`, `Reporting since 09/11/2016`); sử dụng công khai theo điều khoản nền tảng OpenAQ cho mục đích học tập. |
| PM2.5 theo giờ (OpenAQ v3) | `pm25_hanoi_2022.json`, `pm25_hanoi_2023.json`, `pm25_tphcm_2022.json`, `pm25_tphcm_2023.json` | JSON — 29.100 dòng × 33 cột (sau nối dọc) | Dữ liệu quan trắc từ cảm biến `21632` (Hà Nội) và `21631` (TP.HCM), múi giờ UTC+7 (`Asia/Ho_Chi_Minh`). Đường dẫn API: `https://api.openaq.org/v3`. |
| Thời tiết theo giờ (Open-Meteo Archive) | `thoi_tiet_ha_noi.json`, `thoi_tiet_tphcm.json` | JSON — 35.040 dòng × 4 cột (sau nối dọc) | Tốc độ gió ở 10 m (`wind_speed_10m`, km/h) và lượng mưa (`precipitation`, mm), đủ 17.520 giờ/thành phố. Đường dẫn API: `https://archive-api.open-meteo.com/v1/archive`. |

## Cach chay

### 1. Chuẩn bị dữ liệu thô
Đảm bảo đủ 7 tệp thô nằm trong thư mục `data/raw/` (dữ liệu đã đi kèm trong kho mã; không mở bằng Excel rồi lưu lại để tránh sai lệch tệp gốc).

### 2. Tạo môi trường ảo và cài đặt phụ thuộc
Trên Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Trên macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Chạy kiểm thử tự động (offline, không cần `data/`)

```powershell
pytest -q
```

### 4. Chạy pipeline phân tích

```powershell
python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
```

Có thể chạy riêng từng giai đoạn bằng `--giai-doan`:

```powershell
python chay.py --giai-doan nap
python chay.py --giai-doan lam-sach
python chay.py --giai-doan phan-tich
python chay.py --giai-doan bieu-do
```

Kết quả đầu ra và nhật ký chạy được ghi tại `ket_qua/` (`nhat_ky.log`, `tom_tat.json`, `bang/`, `hinh/`).

## Cau truc thu muc

```text
nhom34_bui_min_va_thoi_tiet/
|-- README.md
|-- PHAN_CONG.md
|-- requirements.txt
|-- cau_hinh.yaml
|-- chay.py
|-- .gitignore
|-- data/
|   |-- raw/                  # Du lieu goc (7 tep, chi doc)
|   |-- external/
|   |-- interim/              # Du lieu trung gian sinh tu ma
|   `-- processed/            # du_lieu_sach.csv sinh tu ma
|-- src/
|   `-- bui_min_thoi_tiet/
|       |-- __init__.py       # Xuat du 6 ham cong khai theo muc 5.2
|       |-- cau_hinh.py       # Doc va kiem tra cau_hinh.yaml
|       |-- lop_co_so.py      # Lop truu tuong va ngoai le dung chung
|       |-- nap.py            # Cac lop nap CSV, OpenAQ, Open-Meteo
|       |-- lam_sach.py       # Ghep 3 nguon, lam sach va thong ke
|       |-- phan_tich.py      # Phan tich mo ta va tra loi cau hoi
|       `-- bieu_do.py        # Ve 3 bieu do PNG (>= 150 dpi)
|-- tests/
|   |-- conftest.py           # Them src/ vao sys.path cho pytest
|   |-- du_lieu_mau/          # Tep mau nho (< 100 KB) cho pytest
|   |-- test_nap.py
|   |-- test_lam_sach.py
|   |-- test_phan_tich.py
|   `-- test_bieu_do.py
|-- notebooks/
|   `-- 1.0-khao-sat-ban-dau.ipynb
|-- ket_qua/
|   |-- hinh/
|   |-- bang/
|   |-- tom_tat.json
|   `-- nhat_ky.log
`-- tai_lieu/
    |-- BAO_CAO.pdf
    |-- SLIDE.pdf
    `-- tu_dien_du_lieu.md
```

## Danh sach lop

Bảng dưới đây liệt kê toàn bộ **18 lớp** đang có trong mã nguồn `src/bui_min_thoi_tiet/`:

| Ten lop | Tep chua | Trach nhiem |
| --- | --- | --- |
| `LoiDuAnError` | `src/bui_min_thoi_tiet/lop_co_so.py` | Ngoại lệ gốc cho toàn bộ dự án. |
| `LoiNapDuLieuError` | `src/bui_min_thoi_tiet/lop_co_so.py` | Ngoại lệ khi đọc tệp hoặc gọi API nạp dữ liệu thất bại. |
| `ThieuCotError` | `src/bui_min_thoi_tiet/lop_co_so.py` | Ngoại lệ khi bảng dữ liệu thiếu cột bắt buộc. |
| `TrinhNapDuLieu` | `src/bui_min_thoi_tiet/lop_co_so.py` | Lớp trừu tượng (`ABC`) định nghĩa khuôn chung cho các trình nạp dữ liệu. |
| `LoiCauHinhError` | `src/bui_min_thoi_tiet/cau_hinh.py` | Ngoại lệ khi đọc hoặc kiểm tra `cau_hinh.yaml` thất bại. |
| `CauHinhDuAn` | `src/bui_min_thoi_tiet/cau_hinh.py` | Đọc, kiểm tra tính hợp lệ và cung cấp tham số cấu hình cho toàn bộ dự án. |
| `TrinhNapCSV` | `src/bui_min_thoi_tiet/nap.py` | Nạp dữ liệu bảng danh sách trạm từ tệp CSV. |
| `TrinhNapOpenAQ` | `src/bui_min_thoi_tiet/nap.py` | Nạp (và tùy chọn tải có bộ đệm) dữ liệu PM2.5 theo giờ và danh sách trạm từ OpenAQ v3. |
| `TrinhNapThoiTiet` | `src/bui_min_thoi_tiet/nap.py` | Nạp (và tùy chọn tải có bộ đệm) dữ liệu gió và lượng mưa theo giờ từ Open-Meteo. |
| `LoiLamSachError` | `src/bui_min_thoi_tiet/lam_sach.py` | Ngoại lệ khi vi phạm quy tắc ghép nguồn hoặc làm sạch dữ liệu. |
| `BoXuLyDuLieu` | `src/bui_min_thoi_tiet/lam_sach.py` | Lớp trừu tượng (`ABC`) cung cấp cấu hình, kiểm tra cột và chuẩn hóa mốc thời gian dùng chung. |
| `BoGhepNguon` | `src/bui_min_thoi_tiet/lam_sach.py` | Ghép 3 bảng thô (PM2.5, trạm, thời tiết) theo khóa có tên và kiểm tra khóa trùng. |
| `BoLamSach` | `src/bui_min_thoi_tiet/lam_sach.py` | Chuẩn hóa tên cột, kiểu dữ liệu, xử lý lỗi/thiếu, khử trùng và tạo 4 cột dẫn xuất về đúng 10 cột chuẩn. |
| `BoThongKeLamSach` | `src/bui_min_thoi_tiet/lam_sach.py` | Tính 4 chỉ số thống kê khuyết tật giữa bảng trước và sau khi làm sạch. |
| `BangRongError` | `src/bui_min_thoi_tiet/phan_tich.py` | Ngoại lệ khi bảng đưa vào phân tích không có dòng nào. |
| `CotToanGiaTriThieuError` | `src/bui_min_thoi_tiet/phan_tich.py` | Ngoại lệ khi một cột bắt buộc chỉ chứa toàn giá trị thiếu. |
| `PhanTichBuiMin` | `src/bui_min_thoi_tiet/phan_tich.py` | Kiểm tra bảng sạch, phân loại điều kiện thời tiết, tổng hợp theo nhóm (`tong_hop`) và trả lời câu hỏi phân tích (`tra_loi_cau_hoi`). |
| `VeBieuDo` | `src/bui_min_thoi_tiet/bieu_do.py` | Nhận đối tượng `PhanTichBuiMin` để vẽ và lưu 3 biểu đồ PNG độ phân giải tối thiểu 150 dpi. |

## Quyet dinh lam sach du lieu

Số liệu chi tiết đối chiếu với `tai_lieu/tu_dien_du_lieu.md` (từ 29.100 dòng sau ghép còn **21.553 dòng sạch**):

| Khuyet tat | Cach xu ly | Ly do |
| --- | --- | --- |
| Mã lỗi cảm biến `pm25 = 985.0` (2.503 dòng, toàn bộ ở TP.HCM) | Đọc danh sách `ma_loi_pm25` từ `cau_hinh.yaml`, đổi thành `NaN` rồi loại bỏ dòng. | Đây là mã lỗi kỹ thuật của cảm biến, không phải ô nhiễm thực; giữ lại sẽ làm sai lệch mạnh trung bình và tỷ lệ vượt ngưỡng tại TP.HCM. |
| Giá trị thiếu `pm25 = NaN` (5.044 dòng: Hà Nội 2.110, TP.HCM 2.934) | Loại bỏ dòng bằng `dropna`, không nội suy. | Chuỗi PM2.5 theo giờ biến động mạnh và thiếu kéo dài (đặc biệt nửa cuối 2023 tại TP.HCM); nội suy sẽ tạo số liệu giả. |
| 10 dòng `pm25 = 0.0` (không có giá trị âm) | Giữ nguyên. | Là giá trị không âm hợp lệ ở biên dưới, không có cờ mã lỗi; loại bỏ sẽ làm lệch nhẹ phần đuôi thấp của phân phối. |
| Giá trị cực đại `pm25 = 347.0` (139 dòng, TP.HCM tháng 04/2023) | Giữ nguyên, không cắt ngoại lai theo IQR. | Nằm trong khoảng hợp lý về vật lý nên không bị loại theo quy tắc hiện tại, nhưng lặp hằng số kéo dài (130 giờ từ 16–22/04 và 9 giờ sáng 28/04) nên nghi là lỗi kẹt cảm biến; nhóm giữ nguyên trong bảng sạch và đánh giá ảnh hưởng riêng trong báo cáo (Mục 3.3, 5.4 và Giới hạn). |
| Lệch múi giờ giữa OpenAQ (`+07:00`) và Open-Meteo (naive) | Quy về `Asia/Ho_Chi_Minh`, bỏ múi giờ và ép `datetime64[ns]` trước khi `merge`. | Bảo đảm khớp đúng giờ Việt Nam và tránh lỗi `TypeError`/lệch `dtype` khi `merge` trên pandas 3. |
| Tên thành phố/trạm chưa chuẩn (`"Hanoi"`, `"US Diplomatic Post: Ho Chi Minh City"`) | Chuẩn hóa về `"Ha Noi"` và `"TP.HCM"` qua `chuan_hoa_thanh_pho` trong `cau_hinh.yaml`. | Tránh việc `groupby` tách nhầm cùng một thành phố thành nhiều nhóm (29.100 ô chuẩn hóa). |
| Trùng khóa `(cam_bien_id, thoi_diem)` (0 dòng thực tế) | Sắp xếp ổn định (`kind="mergesort"`) rồi giữ dòng đầu (`keep="first"`). | Bảo đảm tính lũy đẳng và tái lập nếu dữ liệu mở rộng có bản ghi gửi lặp. |
| Trùng khóa bảng phải khi ghép | Kiểm tra khóa duy nhất và `validate="many_to_one"`, ném `LoiLamSachError` nếu trùng. | Ngăn nhân đôi dòng âm thầm khi ghép bảng. |

## Ket qua chinh

Số liệu dưới đây trùng khớp với `ket_qua/tom_tat.json` từ lần chạy `python chay.py --giai-doan tat-ca`:

- **Số dòng dữ liệu thô đưa vào làm sạch (`so_dong_tho`, sau khi ghép 3 nguồn):** `29.100` dòng × `38` cột *(tổng 3 nguồn rời: 63 dòng trạm + 29.100 dòng PM2.5 + 35.040 dòng thời tiết = 64.203 dòng)*.
- **Số dòng sạch (`so_dong_sach`, `data/processed/du_lieu_sach.csv`):** `21.553` dòng × `10` cột (`Ha Noi`: 12.965; `TP.HCM`: 8.588).
- **Thống kê làm sạch (`thong_ke_lam_sach`):** `gia_tri_thieu = 7.547`, `ban_ghi_trung = 0`, `kieu_sai = 0`, `danh_muc_chuan_hoa = 29.100`.
- **So sánh tỷ lệ giờ PM2.5 vượt ngưỡng (> 35 µg/m³) giữa giờ bất lợi (lặng gió, không mưa) và giờ thuận lợi (gió mạnh hoặc có mưa):**

| Thành phố | Bất lợi (%) | Thuận lợi (%) | Hệ số chung (lần) | Mùa khô (lần) | Mùa mưa (lần) |
| --- | :---: | :---: | :---: | :---: | :---: |
| **Ha Noi** | `64.39` | `36.42` | `1.77` | `1.92` | `1.5` |
| **TP.HCM** | `21.35` | `8.45` | `2.53` | `2.02` | `2.77` |

- **Thành phố có hệ số chênh lệch lớn nhất (`thanh_pho_chenh_lech_lon_nhat`):** **`TP.HCM`** (`2.53` lần, so với `1.77` lần tại Hà Nội).
- **Tệp kết quả sinh tự động:**
  - Biểu đồ (`ket_qua/hinh/`): `h1_ty_le_vuot_theo_dieu_kien.png`, `h2_he_so_chenh_lech_theo_mua.png`, `h3_pm25_trung_binh_theo_thang.png`.
  - Bảng (`ket_qua/bang/`): `b1_tong_hop_theo_thanh_pho.csv`, `b2_tong_hop_theo_dieu_kien.csv`, `b3_tong_hop_theo_mua_va_dieu_kien.csv`.

## Moi truong

- **Hệ điều hành:** Windows (PowerShell)
- **Phiên bản Python:** `3.12.9`
- **Các thư viện chính:** ghim phiên bản chính xác bằng `==` trong `requirements.txt` (bao gồm `pandas==3.1.0`, `numpy==2.5.4`, `matplotlib==3.11.2`, `PyYAML==6.0.3`, `requests==2.34.2`, `pytest==9.2.0`).

