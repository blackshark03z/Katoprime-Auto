"""
Test DongVanFB API - paste thông tin email của bạn vào đây
"""
import requests

# === SỬA THÔNG TIN NÀY ===
EMAIL        = "your_email@outlook.com"
PASSWORD     = "your_password"
REFRESH_TOKEN = "your_refresh_token"
CLIENT_ID    = "9e5f94bc-e8a4-4e73-b8be-63364c29d753"  # mặc định nếu không có

url = "https://tools.dongvanfb.net/api/get_messages_oauth2"

headers = {
    "sec-ch-ua-platform": '"Windows"',
    "Referer": "https://dongvanfb.net/",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Content-Type": "application/json",
}

payload = {
    "email": EMAIL,
    "pass": PASSWORD,
    "refresh_token": REFRESH_TOKEN,
    "client_id": CLIENT_ID
}

resp = requests.post(url, headers=headers, json=payload, timeout=20)
print("Status:", resp.status_code)
print("Response:", resp.text[:2000])
