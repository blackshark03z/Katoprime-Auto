import asyncio
import traceback
from datetime import datetime
import random
import string
import os
import time

from core.browser import BrowserManager
from core.captcha_solver import CaptchaSolver
from core.email_reader import EmailReader

class KatoPrimeEngine:
    def __init__(self, data: dict, proxy_conf: dict = None, skip_register: bool = False, image_dir: str = None):
        self.data = data
        self.proxy_conf = proxy_conf
        self.skip_register = skip_register
        self.image_dir = image_dir if image_dir else os.path.join(os.getcwd(), "input")
        self.email_reader = EmailReader(self.data.get("Email|pass|token", ""))
        self.captcha_solver = CaptchaSolver(owner_id=self.data.get("CCCD", "bot"))
        raw_pass = data.get("Account password", "")
        if str(raw_pass).strip() == '' or str(raw_pass).strip().lower() == 'nan':
            self.password = "Kato" + "".join(random.choices(string.ascii_letters + string.digits, k=8)) + "!"
        else:
            self.password = str(raw_pass)
        
    def _generate_password(self):
        chars = string.ascii_letters + string.digits
        return "Kt" + "".join(random.choice(chars) for _ in range(6)) + "1!"

    def _split_name(self, full_name: str):
        parts = str(full_name).strip().split()
        if len(parts) >= 2:
            return " ".join(parts[:-1]), parts[-1]
        return full_name, full_name

    def _format_date(self, date_val):
        try:
            if isinstance(date_val, str):
                return date_val.split()[0]
            elif hasattr(date_val, 'strftime'):
                return date_val.strftime('%Y-%m-%d')
        except:
            pass
        return "1990-01-01"

    async def _do_login(self, page) -> bool:
        """
        Thực hiện đăng nhập vào hệ thống
        Trả về True nếu login thành công, False nếu lỗi
        """
        try:
            await page.goto("https://fx.katoprimes.com/login", timeout=30000)
            await page.wait_for_selector('#form_login__username', timeout=15000)
            
            # Điền form
            await page.fill('#form_login__username', self.email_reader.email)
            await page.fill('#form_login__password', self.password)
            
            # Click nút login
            async with page.expect_navigation(timeout=15000):
                await page.click('#form_login_submit')
                
            # Kiểm tra url hiện tại
            print(f"[{self.data['HoTen']}] URL sau khi login: {page.url}")
            
            # Kiểm tra xem có chữ lỗi (Invalid credentials) trên body không
            try:
                body_text = await page.locator('body').inner_text()
                if "invalid" in body_text.lower() or "error" in body_text.lower():
                    # Thường có dòng 'Invalid credentials.'
                    if "invalid credentials" in body_text.lower():
                        print(f"[{self.data['HoTen']}] Sai tài khoản/mật khẩu")
                        return False
            except:
                pass
                
            if "dashboard" in page.url.lower() or "profile" in page.url.lower():
                print(f"[{self.data['HoTen']}] Đăng nhập thành công")
                return True
                
            # Có thể url là trang khác nhưng vẫn ok, ta cứ tạm return True
            return True
            
        except Exception as e:
            print(f"[{self.data['HoTen']}] Lỗi khi đăng nhập: {e}")
            return False

    async def run(self):
        playwright = None
        browser = None
        context = None
        status = "failed"
        ghi_chu = ""
        try:
            print(f"[{self.data['HoTen']}] Khởi tạo trình duyệt...")
            playwright, browser, context, page = await BrowserManager.create_context(self.proxy_conf)

            if self.skip_register:
                # --- ĐĂ ĐĂNG KÝ: CHỈ ĐĂNG NHẬP ---
                print(f"[{self.data['HoTen']}] Acc đã đăng ký, thực hiện đăng nhập...")
                login_ok = await self._do_login(page)
                if not login_ok:
                    return "login_fail", "Không đăng nhập được", self.password
                status = "logged_in"
            else:
                # --- CHƯА ĐĂNG KÝ: THỰC HIỆN ĐẦY ĐỦ QUY TRÌNH ---
                print(f"[{self.data['HoTen']}] Truy cập trang đăng ký...")
                await page.goto("https://fx.katoprimes.com/register/", timeout=60000)
            
                # Đợi form load
                await page.wait_for_selector('input#cabinet_registration_form_firstName', timeout=30000)
            
                # Lặp giải captcha tối đa 3 lần
                registered = False
                for attempt in range(10):
                    print(f"[{self.data['HoTen']}] Giải captcha (Lần {attempt + 1})...")
                    captcha_element = await page.wait_for_selector('img.captcha_image', timeout=10000)
                
                    # Chụp ảnh captcha
                    captcha_bytes = await captcha_element.screenshot()
                    code = self.captcha_solver.solve_image(captcha_bytes)
                
                    if not code or len(code) != 5:
                        print(f"[{self.data['HoTen']}] Captcha code không hợp lệ, tải lại captcha...")
                        await captcha_element.click() # Click để đổi captcha
                        await asyncio.sleep(2)
                        continue
                
                    # Điền form
                    title = "Mr" if str(self.data.get("GioiTinh")).upper() == "NAM" else "Mrs"
                    await page.select_option('select#cabinet_registration_form_title', title)
                
                    last_name, first_name = self._split_name(self.data.get("HoTen", ""))
                    await page.fill('input#cabinet_registration_form_firstName', first_name)
                    await page.fill('input#cabinet_registration_form_lastName', last_name)
                
                    dob = self._format_date(self.data.get("NgaySinh"))
                    # j-datepicker: cần dùng JS để set value và trigger đúng event
                    # page.fill() thông thường set text nhưng datepicker không nhận khi submit
                    await page.evaluate(f"""() => {{
                        let el = document.getElementById('cabinet_registration_form_birthDate');
                        if (el) {{
                            // Dùng native setter để bypass datepicker watcher
                            let nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
                            nativeSetter.call(el, '{dob}');
                            // Trigger các events mà jQuery datepicker lắng nghe
                            el.dispatchEvent(new Event('input', {{ bubbles: true }}));
                            el.dispatchEvent(new Event('change', {{ bubbles: true }}));
                            el.dispatchEvent(new KeyboardEvent('keyup', {{ bubbles: true }}));
                            // Nếu có jQuery: trigger thêm jQuery change
                            if (typeof $ !== 'undefined') {{
                                $(el).val('{dob}').trigger('change').trigger('input');
                            }}
                        }}
                    }}""")
                    print(f"[{self.data['HoTen']}] Đã điền ngày sinh: {dob}")
                
                    await page.select_option('select#cabinet_registration_form_country', "VN")
                
                    await page.fill('input#cabinet_registration_form_email', self.email_reader.email)
                
                    # Fill phone:
                    # Cấu trúc: .country-phone-autocomplete > input[type=hidden] (value=+84) + input[type=text] (visible, no id)
                    # Chỉ cần điền số vào ô text visible, Vue component sẽ tự sync vào hidden input
                    local_digits = "9" + "".join(random.choices(string.digits, k=8))  # VD: 912345678
                    try:
                        await page.fill('.country-phone-autocomplete input[type="text"]', local_digits)
                        print(f"[{self.data['HoTen']}] Phone filled: +84{local_digits}")
                    except Exception as e:
                        print(f"[{self.data['HoTen']}] Bỏ qua ô phone: {e}")
                
                    await page.locator('input#cabinet_registration_form_password_first').fill(self.password)
                    await page.locator('input#cabinet_registration_form_password_second').fill(self.password)
                
                    # Xoá captcha cũ nếu có và điền lại
                    captcha_input = page.locator('input#cabinet_registration_form_captcha')
                    await captcha_input.fill("")
                    await captcha_input.type(code, delay=100)
                
                    # Checkboxes (Terms, Policies...) - Dùng JS để đảm bảo check và trigger sự kiện
                    await page.evaluate("""() => {
                        document.querySelectorAll('input[type="checkbox"]').forEach(cb => {
                            if (!cb.checked) {
                                cb.checked = true;
                                cb.dispatchEvent(new Event('change', { bubbles: true }));
                                cb.dispatchEvent(new Event('input', { bubbles: true }));
                            }
                        });
                        // Nếu nút submit bị disabled, thử mở nó ra
                        let btn = document.querySelector('button[type="submit"]');
                        if (btn) btn.disabled = false;
                    }""")
                    await asyncio.sleep(1)
                    # Submit form
                    print(f"[{self.data['HoTen']}] Gửi form đăng ký...")
                
                    # Sử dụng try-except để bắt sự kiện chuyển trang hoặc lỗi
                    try:
                        async with page.expect_navigation(timeout=15000):
                            submit_time = time.time()
                            await page.evaluate("""() => {
                                let btn = document.querySelector('button[type="submit"]');
                                if (btn) btn.click();
                            }""")
                    
                        # Kiểm tra url hiện tại
                        if any(kw in page.url.lower() for kw in ["verify", "dashboard", "confirm"]):
                            registered = True
                            print(f"[{self.data['HoTen']}] Đăng ký thành công! URL: {page.url}")
                            break
                        else:
                            print(f"[{self.data['HoTen']}] Gặp lỗi khi submit (có thể sai Captcha hoặc Trùng Email). Chờ load lại form...")
                            await asyncio.sleep(2)
                    except Exception as e:
                        print(f"[{self.data['HoTen']}] Timeout khi đợi chuyển trang hoặc lỗi submit: {e}")
                        await asyncio.sleep(2)
                if not registered:
                    return "error", "Không thể giải đúng captcha sau 10 lần", self.password

                # --- BƯỚC 2: XÁC THỰC EMAIL (PIN) ---
                print(f"[{self.data['HoTen']}] Đang chờ email PIN...")
                pin = await self.email_reader.wait_for_code(timeout_sec=120, after_timestamp=submit_time)
                if not pin:
                    return "email_fail", "Không nhận được email PIN", self.password

                print(f"[{self.data['HoTen']}] Đã nhận PIN: {pin}")

                if pin.startswith("http"):
                    # KatoPrime gửi link tracking— click để xác thực
                    await page.goto(pin, timeout=30000)
                else:
                    # Điền PIN vào ô #step2_pin (xác nhận từ HTML dump)
                    try:
                        await page.wait_for_selector('#step2_pin', timeout=15000)
                        await page.fill('#step2_pin', pin)
                    
                        async with page.expect_navigation(timeout=15000):
                            await page.click('button[type="submit"]')
                    
                        print(f"[{self.data['HoTen']}] Đã submit PIN")
                    except Exception as e:
                        print(f"[{self.data['HoTen']}] Lỗi/Timeout submit PIN: {e}")
                        ghi_chu = f"Lỗi/Timeout submit PIN: {e}"

                # Kiểm tra xem mã PIN có sai không
                try:
                    body_text = await page.locator('body').inner_text()
                    if "Pin is not valid" in body_text:
                        return "pin_invalid", "Mã PIN không hợp lệ (sai mã)", self.password
                except:
                    pass

                if "confirm" in page.url.lower():
                    return "pin_fail", "Không thể qua trang xác nhận PIN (URL không đổi)", self.password

                # Lưu status = registered ngay sau khi xác thực email thành công
                status = "registered"
                print(f"[{self.data['HoTen']}] URL sau xác thực: {page.url}")
                print(f"[{self.data['HoTen']}] Đã đăng ký và xác thực email thành công!")
                # Trả về sớm để lưu status=registered trước khi thực hiện KYC
                # (nếu KYC fail, acc vẫn được ghi nhận là đã đăng ký)
            
            # --- BƯỚC 3: KYC UPLOAD ---
            print(f"[{self.data['HoTen']}] Đang điều hướng đến trang KYC...")
            # URL đúng là katoprimes.com (có s)
            await page.goto("https://fx.katoprimes.com/profile/documents", timeout=30000)
            
            # Xác định thư mục chứa ảnh
            cccd = str(self.data.get("CCCD"))
            hoten = str(self.data.get("HoTen"))
            import unicodedata
            nfkd = unicodedata.normalize('NFD', hoten.replace('đ', 'd').replace('Đ', 'D'))
            folder_name = ' '.join(''.join(c for c in nfkd if not unicodedata.combining(c)).upper().split())
            
            folder_path = os.path.join(self.image_dir, folder_name)
            
            # Tìm kiếm đệ quy (quét cả thư mục con)
            found = False
            for root, dirs, files in os.walk(self.image_dir):
                for d in dirs:
                    # So sánh tên thư mục (không phân biệt hoa thường)
                    if d.lower().startswith(folder_name.lower()) or folder_name.lower() in d.lower():
                        temp_path = os.path.join(root, d)
                        # Đọc file ocr_note.txt để đối chiếu CCCD
                        ocr_path = os.path.join(temp_path, "ocr_note.txt")
                        is_valid = True
                        if os.path.exists(ocr_path):
                            try:
                                with open(ocr_path, "r", encoding="utf-8-sig") as f:
                                    content = f.read()
                                    import re
                                    match = re.search(r"CCCD:\s*(\d+)", content, re.IGNORECASE)
                                    if match:
                                        note_cccd = match.group(1).strip()
                                        if note_cccd != cccd:
                                            is_valid = False
                                            print(f"[{self.data['HoTen']}] Bỏ qua thư mục '{d}' vì CCCD trong ocr_note ({note_cccd}) KHÔNG KHỚP Excel ({cccd})")
                            except Exception as e:
                                print(f"[{self.data['HoTen']}] Lỗi đọc ocr_note.txt trong {d}: {e}")
                                
                        if is_valid:
                            folder_path = temp_path
                            found = True
                            break
                if found:
                    break

            front_path = os.path.join(folder_path, "front.jpg")
            back_path = os.path.join(folder_path, "back.jpg")
            cd_path = os.path.join(folder_path, "cd.jpg")
            
            # Kiểm tra bắt buộc phải có ảnh
            print(f"[{self.data['HoTen']}] Thư mục ảnh được dùng: {folder_path} (found={found})")
            print(f"[{self.data['HoTen']}] front: {front_path} -> exists={os.path.exists(front_path)}")
            print(f"[{self.data['HoTen']}] back:  {back_path} -> exists={os.path.exists(back_path)}")
            if not os.path.exists(front_path) or not os.path.exists(back_path):
                print(f"[{self.data['HoTen']}] LỖI: Không tìm thấy ảnh front.jpg hoặc back.jpg tại {folder_path}!")
                return "kyc_fail", f"Không tìm thấy ảnh KYC (Thiếu front.jpg hoặc back.jpg)", self.password
                
            print(f"[{self.data['HoTen']}] Đã tìm thấy thư mục ảnh: {folder_path}")
            
            # Cấu trúc upload (Cần kiểm tra thực tế trên web)
            # Giả định có input file
            try:
                # 1. Chọn loại tài liệu
                await page.select_option('#form_upload_config', '4') # ID/Passport
                await asyncio.sleep(2) # Chờ DOM render lại
                
                # 2. Điền các trường dựa theo label (vì ID là hash random)
                try:
                    await page.get_by_label("Document Number").fill(cccd)
                except: pass
                
                try:
                    await page.get_by_label("Type").select_option(value="national id")
                except: pass
                
                try:
                    await page.get_by_label("Country of issue").select_option(value="VN")
                except: pass
                
                # 3. Upload file qua 3 ô Dropzone riêng biệt
                print(f"[{self.data['HoTen']}] Đang nạp từng file vào 3 ô Dropzone...")
                
                # Lấy sẵn 3 ElementHandle ban đầu để tránh bị lệch index khi Dropzone tự sinh thêm input ẩn
                dz_inputs = await page.query_selector_all('input[type="file"].dz-hidden-input')
                
                # Ô 1: Front
                if os.path.exists(front_path) and len(dz_inputs) > 0:
                    await dz_inputs[0].set_input_files(front_path)
                    await asyncio.sleep(1)
                    
                # Ô 2: Back
                if os.path.exists(back_path) and len(dz_inputs) > 1:
                    await dz_inputs[1].set_input_files(back_path)
                    await asyncio.sleep(1)
                    
                # Ô 3: Selfie/Chân dung
                if os.path.exists(cd_path) and len(dz_inputs) > 2:
                    try:
                        await dz_inputs[2].set_input_files(cd_path)
                        await asyncio.sleep(1)
                    except Exception as e:
                        print(f"[{self.data['HoTen']}] Bỏ qua up chân dung: {e}")
                
                # Chờ Dropzone upload lên server và gen code
                await asyncio.sleep(6)
                
                # 4. Bấm Submit
                print(f"[{self.data['HoTen']}] Submit KYC...")
                async with page.expect_navigation(timeout=30000):
                    await page.evaluate("""() => {
                        let btn = document.querySelector('button[type="submit"]');
                        if (btn) btn.click();
                    }""")
                    
                await asyncio.sleep(3)
                
                # Kiểm tra thành công (bảng có dòng pending hoặc có nút Delete)
                try:
                    # Chờ chữ pending xuất hiện trong thẻ td (bảng Status)
                    await page.wait_for_selector('td:has-text("pending"), td:has-text("Pending")', timeout=10000)
                    status = "success"
                    ghi_chu = "KYC Uploaded (Pending)"
                except:
                    # Nếu không thấy pending, thử tìm nút Delete của tài liệu vừa up
                    if await page.query_selector('a.btn-danger.j-confirm, a[href*="/profile/documents/delete/"]'):
                        status = "success"
                        ghi_chu = "KYC Uploaded (Đã có tài liệu trên hệ thống)"
                    else:
                        status = "kyc_fail"
                        ghi_chu = "Upload xong nhưng không thấy trạng thái Pending"
                        
            except Exception as e:
                status = "kyc_fail"
                ghi_chu = f"Lỗi lúc tải file KYC: {e}"

        except Exception as e:
            traceback.print_exc()
            ghi_chu = str(e)
            if status in ["registered", "logged_in", "kyc_fail"]:
                status = "kyc_fail"
                ghi_chu = f"Lỗi KYC sau khi đăng nhập/đăng ký: {e}"
            elif status not in ["email_fail", "pin_fail", "pin_invalid", "login_fail"]:
                status = "error"
        finally:
            if context:
                await context.close()
            if browser:
                await browser.close()
            if playwright:
                await playwright.stop()
                
        return status, ghi_chu, self.password
