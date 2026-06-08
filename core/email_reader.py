import imaplib
import email
import time
import re
import requests
from email.header import decode_header

class EmailReader:
    def __init__(self, raw_email_str: str):
        """
        raw_email_str format từ file Excel: email|password|token_abc|dongvan_token
        """
        self.raw_str = str(raw_email_str).strip()
        self.email = ""
        self.password = ""
        self.dongvan_token = ""
        
        self._parse()

    def _parse(self):
        parts = self.raw_str.split("|")
        if len(parts) >= 1:
            self.email = parts[0]
        if len(parts) >= 2:
            self.password = parts[1]
        if len(parts) >= 3:
            self.refresh_token = parts[2]
        if len(parts) >= 4:
            self.client_id = parts[3]

    def get_verification_code_via_imap(self) -> str:
        """
        Sử dụng IMAP để đọc email (Hotmail/Outlook)
        """
        try:
            # Hotmail / Outlook IMAP server
            mail = imaplib.IMAP4_SSL("outlook.office365.com")
            mail.login(self.email, self.password)
            mail.select("inbox")

            # Tìm email từ KatoPrime trong vòng 5 phút qua (hoặc unseen)
            status, messages = mail.search(None, '(UNSEEN FROM "katoprime")')
            if status != "OK" or not messages[0]:
                status, messages = mail.search(None, '(FROM "katoprime")') # Tìm tất cả nếu ko có unseen

            if messages[0]:
                latest_email_id = messages[0].split()[-1]
                status, msg_data = mail.fetch(latest_email_id, "(RFC822)")
                for response_part in msg_data:
                    if isinstance(response_part, tuple):
                        msg = email.message_from_bytes(response_part[1])
                        # Đọc nội dung email
                        if msg.is_multipart():
                            for part in msg.walk():
                                if part.get_content_type() == "text/html" or part.get_content_type() == "text/plain":
                                    body = part.get_payload(decode=True).decode()
                                    return self._extract_code(body)
                        else:
                            body = msg.get_payload(decode=True).decode()
                            return self._extract_code(body)
                            
        except Exception as e:
            print(f"[IMAP Error] {e}")
        return ""

    def get_verification_code_via_dongvanfb(self, after_timestamp=0) -> str:
        """
        Lấy mã OTP/Link qua DongVanFB API (Dùng cho Outlook/Hotmail có refresh_token)
        """
        if not hasattr(self, 'refresh_token') or not self.refresh_token:
            return ""
            
        url = "https://tools.dongvanfb.net/api/get_messages_oauth2"
        headers = {
            "sec-ch-ua-platform": '"Windows"',
            "Referer": "https://dongvanfb.net/",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Content-Type": "application/json",
        }
        
        payload = {
            "email": self.email,
            "pass": self.password,
            "refresh_token": self.refresh_token,
            "client_id": getattr(self, 'client_id', "9e5f94bc-e8a4-4e73-b8be-63364c29d753")
        }
        
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=20)
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, dict) and 'messages' in data:
                    from datetime import datetime
                    for msg in data['messages']:
                        sender = msg.get('from', '').lower()
                        if 'katoprime' in sender:
                            date_str = msg.get('date', '')
                            if after_timestamp > 0 and date_str:
                                try:
                                    # Format: 14:56 - 07/06/2026
                                    dt = datetime.strptime(date_str, '%H:%M - %d/%m/%Y')
                                    # Trừ hao 120s phòng sai lệch đồng hồ server
                                    if dt.timestamp() < after_timestamp - 120:
                                        print(f"[DongVanFB] Bỏ qua email cũ ({date_str})")
                                        continue
                                except Exception as e:
                                    pass
                                    
                            print(f"[DongVanFB] Tìm thấy email KatoPrime: subject={msg.get('subject')}")
                            code = self._extract_code(msg.get('message', '') + ' ' + msg.get('code', ''))
                            if code:
                                print(f"[DongVanFB] Đã lấy PIN/Link: {code}")
                                return code
                else:
                    return self._extract_code(str(data))
            else:
                print(f"[DongVanFB] Error body: {resp.text[:200]}")
        except Exception as e:
            print(f"[DongVanFB API Error] {e}")
            
        return ""

    def _extract_code(self, text: str) -> str:
        """
        Trích xuất PIN hoặc Link xác thực từ email KatoPrime.
        KatoPrime gửi PIN 4 ký tự dạng: PIN number: <strong>yx9m</strong>
        """
        # 1. Tìm PIN trong thẻ <strong> sau chữ "PIN number"
        match = re.search(r'PIN\s*number[:\s]*<strong>([A-Za-z0-9]{2,8})</strong>', text, re.IGNORECASE)
        if match:
            return match.group(1)

        # 2. Tìm PIN dạng text thuần (không có HTML tag)
        match = re.search(r'PIN\s*(?:number|:)[\s:]*([A-Za-z0-9]{4,8})\b', text, re.IGNORECASE)
        if match:
            return match.group(1)

        # 3. Tìm link xác nhận qua tracking (domain katoprimes.com có chữ s)
        match = re.search(r'(https?://(?:fx|tracking)\.katoprimes?\.com/[^\s"\'<>]+)', text)
        if match:
            return match.group(1)

        # 4. Fallback: OTP 6 số
        match = re.search(r'\b(\d{6})\b', text)
        if match:
            return match.group(1)

        return ""
            
        return ""

    async def wait_for_code(self, timeout_sec=120, after_timestamp=0) -> str:
        """
        Chờ email đến (thử lại mỗi 10 giây)
        - Nếu có refresh_token: dùng DongVanFB API (nhanh, ổn định)
        - Nếu không: fallback IMAP
        """
        import asyncio
        start = time.time()
        attempt = 0
        use_api = hasattr(self, 'refresh_token') and self.refresh_token

        while time.time() - start < timeout_sec:
            attempt += 1
            print(f"[Email] Lần thử {attempt} - đang kiểm tra hòm thư...")

            if use_api:
                # Ưu tiên DongVanFB API khi có refresh_token
                code = self.get_verification_code_via_dongvanfb(after_timestamp)
                if code:
                    return code
            else:
                # Fallback IMAP (chưa implement chặn email cũ)
                code = self.get_verification_code_via_imap()
                if code:
                    return code

            await asyncio.sleep(10)

        print(f"[Email] Hết thời gian chờ sau {timeout_sec}s")
        return ""
