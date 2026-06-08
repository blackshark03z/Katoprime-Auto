# 🚀 QUY TRÌNH TẠO BOT AUTO CHO WEB MỚI (Dựa trên Framework Core)

Tài liệu này hướng dẫn từng bước cách tận dụng bộ "Core" hiện có để code nhanh một con Bot tự động Đăng ký & KYC cho một sàn giao dịch hoặc website bất kỳ (ví dụ: CWG, Exness...).

---

## BƯỚC 1: CHUẨN BỊ (Thu thập dữ liệu)

1. **Copy Source Code:** 
   - Đổi tên thư mục `Katoprime Auto` thành `Tên_Web_Mới Auto` (ví dụ: `CWG Auto`).
   - Xóa bỏ file `engines/katoprime.py` cũ đi (hoặc giữ lại làm mẫu).

2. **Khảo sát luồng chạy bằng tay:**
   - Đăng ký bằng tay 1 tài khoản trên web mới để ghi nhận các bước: *Có Captcha không? Bắt xác thực Email dạng Link hay mã PIN 6 số? Có bắt up ảnh Selfie không?*

3. **Dump HTML Schema (Lấy định danh Elements):**
   - Dùng tool Bookmarklet (đã có sẵn) để trích xuất cấu trúc HTML (schema) của các trang quan trọng trên web mới lưu thành file `.json`. Gồm:
     - Trang Đăng Ký (Signup)
     - Trang Đăng Nhập (Login)
     - Trang Tải lên Tài Liệu KYC (Upload Documents)

---

## BƯỚC 2: TẠO ENGINE MỚI (Viết kịch bản)

1. **Tạo file kịch bản:**
   - Vào thư mục `engines/`, tạo file mới theo tên web. Ví dụ: `engines/cwg.py`.
   - Tạo class Engine (VD: `class CWGEngine:`) tương tự như cách làm của Katoprime.

2. **Viết luồng chạy (Method `run()`):**
   - Gọi `BrowserManager` từ thư mục `core` để mở trình duyệt có gắn Proxy.
   - Dùng thư viện `playwright` để thực hiện chuỗi hành động:
     - `page.goto("URL đăng ký")`
     - `page.fill("ô nhập email", email)`
     - `page.click("nút submit")`
   - Gọi `EmailReader` từ `core` để rình lấy mã OTP xác thực email.
   - Dùng hàm `page.set_input_files()` để upload ảnh KYC (trỏ tới `front.jpg`, `back.jpg`).

---

## BƯỚC 3: CHỈNH SỬA CORE (Chỉ khi cần thiết)

Thông thường thư mục `core/` không cần chỉnh sửa, ngoại trừ 1 trường hợp duy nhất: **Định dạng Email OTP bị khác**.

- **Cách làm:** Vào file `core/email_reader.py`.
- Kéo xuống hàm `_extract_code()`. Thêm một đoạn Regex (Biểu thức chính quy) mới để nó biết cách móc đúng mã OTP/Link xác thực mà sàn mới gửi về. (Có thể nhờ AI viết dùm đoạn Regex này dựa trên mẫu email thực tế).

---

## BƯỚC 4: RÁP NỐI VÀO MAIN.PY

Mở file `main.py` ở thư mục gốc và thay đổi 2 dòng code:

1. **Sửa Import:**
   - Sửa từ `from engines.katoprime import KatoPrimeEngine`
   - Thành `from engines.cwg import CWGEngine`

2. **Sửa đoạn gọi Class:**
   - Sửa `engine = KatoPrimeEngine(...)`
   - Thành `engine = CWGEngine(...)`

---

## BƯỚC 5: KIỂM THỬ (TESTING)

1. **Chạy thử 1 luồng không Proxy:** Đảm bảo luồng Click chuột, lấy OTP và Upload ảnh hoạt động mượt mà không vấp.
2. **Chạy thử 1 luồng có Proxy:** Đảm bảo API KiotProxy xoay IP và cấp phát cho trình duyệt thành công.
3. **Mở đa luồng (Production):** Chạy song song 3-5 luồng cùng lúc để kiểm tra `ProxyPool` chia IP và luồng chạy ổn định.

---

> 💡 **Tóm tắt:** Lõi hệ thống (`browser.py`, `excel_io.py`, `proxy_manager.py`) đã lo hết việc tốn thời gian. Khi gặp web mới, bạn chỉ cần làm duy nhất 2 việc: **DUMP HTML** và **VIẾT `engines/ten_web.py`**.
