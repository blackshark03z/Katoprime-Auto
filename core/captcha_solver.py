import base64
import time
import requests

class CaptchaSolver:
    def __init__(self, owner_id: str = "katoprime_bot"):
        self.owner_id = owner_id
        self.api_url = "http://127.0.0.1:8000/solve"

    def solve_image(self, image_bytes: bytes) -> str:
        """
        Giải captcha bằng cách gọi Local API Server (port 8000).
        """
        try:
            # Convert image bytes to base64 data URI format that the local API accepts
            b64_data = base64.b64encode(image_bytes).decode('utf-8')
            data_uri = f"data:image/jpeg;base64,{b64_data}"
            
            payload = {
                "image_url": data_uri,
                "owner": str(self.owner_id)
            }
            
            # Gửi request tới local server đã được bật sẵn
            resp = requests.post(self.api_url, json=payload, timeout=45)
            
            if resp.status_code == 200:
                data = resp.json()
                if data.get("status") == "success" and data.get("code"):
                    print(f"[Captcha] Giải thành công qua {data.get('provider', 'api')}: {data['code']}")
                    return data["code"]
                else:
                    print(f"[Captcha] Server API trả về lỗi: {data}")
            else:
                print(f"[Captcha] HTTP Error from Local Server: {resp.status_code}")
                
        except Exception as e:
            print(f"[Captcha] Error calling local captcha server: {e}")
            
        return ""
