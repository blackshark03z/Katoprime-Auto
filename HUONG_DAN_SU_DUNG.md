# 📘 HƯỚNG DẪN SỬ DỤNG TOOL KATOPRIME AUTO

> **Dành cho người dùng không chuyên về code (Low-code friendly)**  
> Phiên bản: 1.0 | Ngày cập nhật: 07/06/2026

---

## 🗂️ CẤU TRÚC THƯ MỤC

```
D:\Katoprime Auto\
│
├── 📄 main.py              ← File chạy chính (chạy lệnh python main.py)
├── 📄 kiot_key.txt         ← Nhập API Key KiotProxy vào đây (mỗi dòng 1 key)
├── 📄 config.py            ← Cài đặt nâng cao (thường không cần đụng vào)
│
├── 📁 input\
│   └── info.xlsx           ← File Excel chứa danh sách khách hàng cần xử lý
│
├── 📁 output\
│   └── result.xlsx         ← File Excel kết quả sau khi chạy (tự động tạo)
│
├── 📁 core\                ← Thư viện nội bộ (không cần chỉnh sửa)
│   ├── excel_io.py         ← Đọc/ghi file Excel
│   ├── email_reader.py     ← Đọc email lấy mã PIN
│   ├── proxy_manager.py    ← Quản lý proxy
│   └── browser.py          ← Quản lý trình duyệt tự động
│
└── 📁 engines\
    └── katoprime.py        ← Kịch bản tự động (đăng ký + KYC)
```

---

## 📋 BƯỚC 1 — CHUẨN BỊ FILE EXCEL (`input\info.xlsx`)

File Excel phải có các cột sau (giữ nguyên tên cột, không thay đổi):

| Cột | Tên cột | Ví dụ | Ghi chú |
|-----|---------|-------|---------|
| A | STT | 1 | Số thứ tự |
| B | HoTen | NGUYEN VAN A | Họ tên viết HOA, khớp với tên thư mục ảnh |
| C | NgaySinh | 01/01/1990 | Định dạng DD/MM/YYYY |
| D | GioiTinh | NAM hoặc NU | Phải viết đúng như vậy |
| E | CCCD | 012345678901 | Số CCCD đầy đủ (12 số) |
| F | Email\|pass\|token | abc@gmail.com\|pass123\|token_refresh | Phân cách bằng dấu \| |
| G | Account password | MatKhau@123 | Mật khẩu muốn đặt cho tài khoản Katoprime |
| H | Proxy | *(để trống)* | Để trống nếu dùng key chung từ kiot_key.txt |
| I | KYC_Status | *(để trống)* | Tool tự điền, không chỉnh tay |
| J | GhiChu | *(để trống)* | Tool tự điền, không chỉnh tay |

> ⚠️ **Lưu ý quan trọng:** Cột A-G là dữ liệu đầu vào, **KHÔNG được xóa hay thay đổi**. Cột H-J là do tool tự quản lý.

---

## 📸 BƯỚC 2 — CHUẨN BỊ ẢNH CCCD

Tool sẽ tìm ảnh theo **tên khách hàng** trong thư mục bạn chỉ định.

### Cấu trúc thư mục ảnh:
```
📁 Thư mục gốc (ví dụ: C:\Users\...\200 cccd+selfi\)
  └── 📁 p1\                          ← Thư mục con (bất kỳ tên gì)
       ├── 📁 NGUYEN VAN A\            ← Tên thư mục = Họ tên VIẾT HOA
       │    ├── front.jpg              ← ảnh mặt TRƯỚC CCCD
       │    ├── back.jpg               ← ảnh mặt SAU CCCD
       │    ├── cd.jpg                 ← ảnh chân dung (selfie)
       │    └── ocr_note.txt           ← file ghi số CCCD để đối chiếu
       │
       └── 📁 TRAN THI B\
            ├── front.jpg
            ├── back.jpg
            ├── cd.jpg
            └── ocr_note.txt
```

### Nội dung file `ocr_note.txt`:
```
===== GEMINI PARSED =====
CCCD: 012345678901
HoTen: NGUYEN VAN A
...
```
> 🔒 **Tính năng bảo mật:** Nếu trùng tên người, tool sẽ đọc `ocr_note.txt` để so sánh số CCCD với Excel. Chỉ lấy ảnh khi số CCCD khớp 100%.

---

## 🔑 BƯỚC 3 — CÀI ĐẶT PROXY (KiotProxy)

Mở file `kiot_key.txt` và dán API Key của bạn vào (mỗi dòng 1 key):

```
# Đây là dòng comment, tool sẽ bỏ qua
K0d5ae106740e48ac9f2fedcfdd09aee0
K1a4bf117651f39bc0b2gfedcff11bgg1
K2b5cg228762g40cd1c3hgfedcgg22chh2
```

### Nguyên tắc phân phối proxy:
| Số key | Số luồng | Kết quả |
|--------|----------|---------|
| 3 key | 3 luồng | Mỗi luồng 1 key riêng → 3 IP khác nhau ✅ |
| 1 key | 3 luồng | Luồng 2,3 xếp hàng chờ luồng 1 xong mới dùng key |
| 3 key | 1 luồng | Dùng key đầu tiên |
| Không có key | bất kỳ | Chạy không có proxy (IP máy thật) |

> 💡 **Khuyến nghị:** Nếu chạy N luồng song song, hãy có ít nhất N key trong file để không bị chờ đợi.

---

## ▶️ BƯỚC 4 — CHẠY TOOL

Mở **PowerShell** hoặc **Command Prompt** tại thư mục `D:\Katoprime Auto\` rồi gõ:

```powershell
python main.py
```

Tool sẽ hỏi lần lượt:

```
Nhập đường dẫn thư mục chứa ảnh KYC (...): C:\Users\ADMIN\Pictures\Ảnh\CCCD\200 cccd+selfi
Nhập số luồng chạy song song (mặc định 1, tối đa 4): 3
```

> **Nhấn Enter** để dùng giá trị mặc định.

---

## 🔄 QUY TRÌNH TỰ ĐỘNG (Mỗi tài khoản)

```
Bắt đầu
   │
   ▼
[Kiểm tra Status trong Excel]
   │
   ├─── "registered" hoặc "kyc_fail" ──► Bỏ qua đăng ký → Đăng nhập thẳng → KYC
   │
   └─── Còn trống / lỗi nhỏ ──────────► Đăng ký mới
                                              │
                                              ▼
                                        Giải Captcha (tối đa 10 lần)
                                              │
                                              ▼
                                        Chờ email PIN (tối đa 2 phút)
                                        (chỉ lấy PIN đến SAU thời điểm submit)
                                              │
                                              ▼
                                        Nhập PIN → Xác thực email
                                              │
                                              ▼
                                    [Lưu Status = "registered"]
                                              │
                                              ▼
                                        Đăng nhập vào trang
                                              │
                                              ▼
                                        Vào trang Upload Documents
                                              │
                                              ▼
                                        Chọn loại: ID/Passport
                                        Điền số CCCD, Quốc gia: Vietnam
                                              │
                                              ▼
                                        Tìm thư mục ảnh theo tên + đối chiếu CCCD
                                              │
                                              ▼
                                        Upload front.jpg → back.jpg → cd.jpg
                                        (vào đúng 3 ô Dropzone riêng biệt)
                                              │
                                              ▼
                                        Submit → Chờ trạng thái "pending"
                                              │
                                              ▼
                                    [Lưu Status = "success" ✅]
```

---

## 📊 Ý NGHĨA CÁC STATUS

| Status | Ý nghĩa | Lần chạy tiếp theo |
|--------|---------|-------------------|
| *(trống)* | Chưa xử lý | Chạy toàn bộ từ đầu |
| `error` | Lỗi không xác định | Chạy lại từ đầu |
| `proxy_fail` | Không lấy được proxy | Chạy lại (kiểm tra key) |
| `email_fail` | Không nhận được PIN email | Chạy lại từ đầu |
| `pin_invalid` | Mã PIN sai | Chạy lại từ đầu |
| `pin_fail` | Lỗi sau khi nhập PIN | Chạy lại từ đầu |
| `login_fail` | Sai email/mật khẩu | Chạy lại (kiểm tra pass) |
| `registered` | **Đã đăng ký + xác thực email** | Bỏ qua đăng ký → chỉ KYC |
| `kyc_fail` | **Đã đăng ký nhưng KYC lỗi** | Bỏ qua đăng ký → chỉ KYC |
| `success` | ✅ **Hoàn thành toàn bộ** | Bỏ qua, không xử lý lại |

> ⚠️ **Nguyên tắc:** Status chỉ đi về phía trước, không bao giờ bị lùi lại. Ví dụ: tài khoản đã `registered` sẽ không bao giờ bị đặt lại về `error`.

---

## 📧 CẤU HÌNH EMAIL ĐỌC PIN

Cột **Email|pass|token** trong Excel phải theo định dạng:

```
email@gmail.com|MatKhauEmail|refresh_token|client_id
```

Tool dùng **DongVanFB API** để đọc email. Lưu ý:
- Tool chỉ lấy email PIN đến **sau** thời điểm bấm Submit form
- Email PIN cũ (trước khi submit) sẽ tự động bị bỏ qua

---

## 🛠️ XỬ LÝ KHI CÓ LỖI PHỔ BIẾN

### Lỗi: `proxy_fail` — Không lấy được IP
→ Kiểm tra file `kiot_key.txt`: key có đúng không? Tài khoản KiotProxy còn tiền không?

### Lỗi: `email_fail` — Không nhận được PIN
→ Kiểm tra chuỗi email|pass|token trong Excel có đúng không. Chạy `python test_email.py` để test riêng.

### Lỗi: `kyc_fail - Không tìm thấy ảnh`
→ Kiểm tra:
1. Tên thư mục ảnh có khớp chính xác với cột **HoTen** trong Excel không? (VIẾT HOA)
2. Trong thư mục có đủ `front.jpg` và `back.jpg` không?
3. Số CCCD trong `ocr_note.txt` có khớp với cột CCCD trong Excel không?

### Lỗi: `kyc_fail - Upload xong nhưng không thấy Pending`
→ Có thể web bị lag. Kiểm tra thủ công tài khoản trên trình duyệt. Nếu thực sự đã Pending → sửa tay status trong Excel thành `success`.

---

## 💡 MẸO SỬ DỤNG

- **Muốn test 1 tài khoản trước:** Để chỉ 1 dòng trong Excel chưa có status, các dòng còn lại đã có `success`.
- **Muốn chạy lại KYC cho tài khoản lỗi:** Đổi status từ `kyc_fail` thành `kyc_fail` (giữ nguyên) và chạy lại — tool sẽ tự nhảy vào bước KYC mà không đăng ký lại.
- **Muốn chạy lại từ đầu 1 tài khoản:** Xóa trắng cột Status và GhiChu của dòng đó rồi chạy lại.
- **Muốn chạy song song nhiều luồng:** Chuẩn bị đủ số key KiotProxy tương ứng trong `kiot_key.txt`.
