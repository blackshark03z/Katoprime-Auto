import os
from pathlib import Path

# Thư mục
BASE_DIR = Path(__file__).resolve().parent
INPUT_DIR = BASE_DIR / "input"
OUTPUT_DIR = BASE_DIR / "output"

os.makedirs(OUTPUT_DIR, exist_ok=True)

# Files
EXCEL_INFO_PATH = INPUT_DIR / "info.xlsx"
EXCEL_RESULT_PATH = OUTPUT_DIR / "result.xlsx"

# KatoPrime URL
KATOPRIME_REGISTER_URL = "https://fx.katoprime.com/register/"
KATOPRIME_LOGIN_URL = "https://fx.katoprime.com/login/"

# CapSolver / Gemini
CAPSOLVER_API_KEY = "" # Sẽ thêm sau nếu cần
GEMINI_API_KEY = "" # Có thể đọc từ file giống tool ID

# Cấu hình worker
MAX_WORKERS = 4
