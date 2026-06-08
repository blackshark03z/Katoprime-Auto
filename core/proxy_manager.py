import time
import requests
import re
from typing import Dict, Optional

class ProxyManager:
    def __init__(self, proxy_str: str):
        """
        Khởi tạo proxy manager dựa trên chuỗi đầu vào từ info.xlsx.
        Hỗ trợ 3 định dạng:
        1. KiotProxy API Key (Mới): Chuỗi key như K98ce7... (không có dấu :)
        2. KiotProxy App (Cũ): K0d5...|http://127.0.0.1:7004|http://127.0.0.1:9000/rotate...
        3. Static Proxy: ip:port:user:pass hoặc ip:port
        """
        self.raw_str = str(proxy_str).strip()
        self.is_dynamic = False
        self.api_key = ""
        self.rotate_url = ""
        self.proxy_address = ""
        self.username = ""
        self.password = ""
        
        self._parse()

    def _parse(self):
        if not self.raw_str or self.raw_str.lower() == 'nan':
            return
            
        # 1. KiotProxy App (dạng pipe |)
        if "|" in self.raw_str and "rotate" in self.raw_str:
            self.is_dynamic = True
            parts = self.raw_str.split("|")
            for part in parts:
                if "rotate" in part:
                    self.rotate_url = part.strip()
                elif "127.0.0.1:" in part:
                    match = re.search(r'(127\.0\.0\.1:\d+)', part)
                    if match:
                        self.proxy_address = f"http://{match.group(1)}"
            if not self.proxy_address:
                self.proxy_address = "http://127.0.0.1:7004"
                
        # 2. Định dạng tĩnh (có chứa dấu hai chấm :)
        elif ":" in self.raw_str:
            self.is_dynamic = False
            # Loại bỏ http://, https://, socks5:// nếu có để tách ip:port:user:pass
            clean_str = re.sub(r'^(http://|https://|socks5://)', '', self.raw_str)
            parts = clean_str.split(":")
            
            if len(parts) >= 4:
                scheme = "socks5" if "socks5" in self.raw_str.lower() else "http"
                self.proxy_address = f"{scheme}://{parts[0]}:{parts[1]}"
                self.username = parts[2]
                self.password = parts[3]
            elif len(parts) == 2:
                scheme = "socks5" if "socks5" in self.raw_str.lower() else "http"
                self.proxy_address = f"{scheme}://{parts[0]}:{parts[1]}"
            else:
                self.proxy_address = self.raw_str
                
        # 3. KiotProxy API Key (chuỗi key dài, không có :)
        else:
            self.is_dynamic = True
            self.api_key = self.raw_str
            # Sử dụng API lấy IP mới từ tài liệu
            self.rotate_url = f"https://api.kiotproxy.com/api/v1/proxies/new?key={self.api_key}&region=random"

    def rotate(self) -> bool:
        """
        Thực hiện đổi IP nếu là proxy động. Trả về True nếu thành công.
        """
        if not self.is_dynamic or not self.rotate_url:
            return True # Proxy tĩnh không cần đổi
            
        print(f"[*] Đang thực hiện lấy/đổi IP qua KiotProxy...")
        for attempt in range(10):
            try:
                response = requests.get(self.rotate_url, timeout=15)
                data = {}
                try:
                    data = response.json()
                except: pass
                
                if response.status_code == 200 and (data.get("success") == True or data.get("status") == "SUCCESS"):
                    proxy_data = data.get("data", {})
                    http_proxy = proxy_data.get("http")
                    if http_proxy:
                        self.proxy_address = f"http://{http_proxy}"
                        print(f"[+] Lấy IP thành công: {self.proxy_address} (Location: {proxy_data.get('location', 'N/A')})")
                        time.sleep(2)
                        return True
                    # KiotProxy App local
                    elif data.get("status") == "success" or data.get("code") == 0:
                        print(f"[+] Đổi IP local thành công.")
                        time.sleep(2)
                        return True

                # Lỗi chưa đến hạn đổi → đọc ttc từ response
                error_code = data.get("error", "")
                if error_code == "TIME_TO_CHANGE_INVALID":
                    # Trích xuất số giây từ message: "Gửi lại sau X giây"
                    msg = data.get("message", "")
                    match = re.search(r'(\d+)\s*giây', msg)
                    wait_sec = int(match.group(1)) + 2 if match else 30
                    print(f"[!] Proxy chưa đến hạn đổi. Chờ {wait_sec}s...")
                    time.sleep(wait_sec)
                    continue
                    
                print(f"[-] Đổi IP thất bại (Status: {response.status_code}): {response.text[:200]}")
                time.sleep(5)
                
            except Exception as e:
                print(f"[-] Lỗi khi gọi API đổi IP: {e}")
                time.sleep(5)
            
        return False

    def get_playwright_proxy(self) -> Optional[Dict]:
        """
        Trả về dictionary cấu hình proxy cho Playwright.
        """
        if not self.proxy_address:
            return None
            
        proxy_conf = {
            "server": self.proxy_address
        }
        
        if self.username and self.password:
            proxy_conf["username"] = self.username
            proxy_conf["password"] = self.password
            
        return proxy_conf
