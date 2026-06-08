import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
import asyncio
import datetime
import os
import queue
import threading
from concurrent.futures import ThreadPoolExecutor
from core.excel_io import ExcelIO
from core.proxy_manager import ProxyManager
from engines.katoprime import KatoPrimeEngine
from config import EXCEL_INFO_PATH, EXCEL_RESULT_PATH, MAX_WORKERS


class ProxyPool:
    """
    Phân phối proxy key cho các luồng, đảm bảo không có 2 luồng dùng chung 1 key/IP.
    - Nếu key là KiotProxy dynamic: mỗi luồng giữ 1 key riêng, rotate để lấy IP mới.
    - Nếu key là static proxy: mỗi luồng dùng 1 proxy riêng (round-robin từ danh sách).
    - Nếu chỉ có 1 key mà chạy nhiều luồng: các luồng phải xếp hàng chờ nhau (queue blocking).
    """
    def __init__(self, keys: list):
        self._q = queue.Queue()
        for k in keys:
            self._q.put(k)
        self._total = len(keys)

    def acquire(self) -> str:
        """Lấy 1 key từ pool. Nếu hết key sẽ BLOCK chờ đến khi có key rảnh."""
        return self._q.get(block=True)

    def release(self, key: str):
        """Trả key về pool sau khi luồng xong việc."""
        self._q.put(key)

    @property
    def size(self):
        return self._total


async def process_account(account: dict, excel_io: ExcelIO, image_dir: str, proxy_pool: ProxyPool = None):
    index = account["index"]
    row_data = account["row_data"]
    skip_register = account.get("skip_register", False)

    # --- Xác định proxy_str ---
    proxy_str = str(row_data.get("Proxy", "")).strip()
    acquired_key = None  # key mượn từ pool (cần trả lại sau)

    if (not proxy_str or proxy_str.lower() == 'nan') and proxy_pool and proxy_pool.size > 0:
        # Lấy key riêng từ pool (block nếu hết key rảnh)
        acquired_key = proxy_pool.acquire()
        proxy_str = acquired_key
        print(f"[{row_data.get('HoTen')}] Lấy proxy key từ pool: ...{acquired_key[-8:]}")

    try:
        proxy_manager = ProxyManager(proxy_str)

        # Đổi IP trước khi bắt đầu
        if proxy_manager.is_dynamic:
            success = proxy_manager.rotate()
            if not success:
                excel_io.update_status(index, "proxy_fail")
                return

        proxy_conf = proxy_manager.get_playwright_proxy()
        if proxy_conf:
            print(f"[{row_data.get('HoTen')}] Sử dụng Proxy: {proxy_conf.get('server')}")
        else:
            print(f"[{row_data.get('HoTen')}] KHÔNG dùng Proxy (chạy IP local)")

        # Khởi tạo engine
        engine = KatoPrimeEngine(row_data, proxy_conf, skip_register=skip_register, image_dir=image_dir)
        status, ghi_chu, password = await engine.run()

        # Lưu status ngay vào file Excel
        excel_io.update_status(index, status, account_password=password)

        # Ghi vào result.xlsx
        excel_io.write_result(
            stt=row_data.get("STT", index),
            hoten=row_data.get("HoTen", ""),
            email=row_data.get("Email|pass|token", "").split("|")[0],
            password=password,
            kyc_status=status,
            ghi_chu=ghi_chu,
            timestamp=datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )
        print(f"[{row_data.get('HoTen')}] Hoàn thành: {status} - {ghi_chu}")

    finally:
        # Luôn trả key về pool dù thành công hay thất bại
        if acquired_key is not None:
            proxy_pool.release(acquired_key)
            print(f"[{row_data.get('HoTen')}] Đã trả proxy key về pool.")


def run_worker_sync(account, excel_io, image_dir, proxy_pool=None):
    # Tạo event loop mới cho mỗi luồng vì asyncio không thread-safe
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(process_account(account, excel_io, image_dir, proxy_pool))
    loop.close()


def main():
    print("=== KATOPRIME AUTO REGISTER & KYC ===")
    print(f"Đang tải dữ liệu từ: {EXCEL_INFO_PATH}")

    try:
        excel_io = ExcelIO(EXCEL_INFO_PATH, EXCEL_RESULT_PATH)
    except Exception as e:
        print(f"Lỗi đọc file Excel: {e}")
        return

    pending = excel_io.get_pending_accounts()
    print(f"Tổng số tài khoản cần xử lý: {len(pending)}")

    if not pending:
        print("Tất cả tài khoản đã hoàn thành.")
        return

    image_dir = input("Nhập đường dẫn thư mục chứa ảnh KYC (nhấn Enter để dùng mặc định là thư mục 'input' ở hiện tại): ").strip()
    if not image_dir:
        image_dir = os.path.join(os.getcwd(), "input")

    # Nhập số luồng
    try:
        num_workers = int(input(f"Nhập số luồng chạy song song (mặc định 1, tối đa {MAX_WORKERS}): ").strip() or "1")
        num_workers = max(1, min(num_workers, MAX_WORKERS))
    except:
        num_workers = 1
    print(f"[Info] Chạy với {num_workers} luồng song song.")

    # Đọc kiot_key.txt — hỗ trợ nhiều key (mỗi dòng 1 key)
    proxy_pool = None
    kiot_path = os.path.join(os.getcwd(), "kiot_key.txt")
    if os.path.exists(kiot_path):
        with open(kiot_path, "r", encoding="utf-8-sig") as f:
            keys = [l.strip() for l in f.readlines() if l.strip() and not l.strip().startswith("#")]
        if keys:
            proxy_pool = ProxyPool(keys)
            print(f"[Info] Tìm thấy {len(keys)} proxy key trong kiot_key.txt.")
            if len(keys) < num_workers:
                print(f"[Cảnh báo] Chỉ có {len(keys)} key nhưng chạy {num_workers} luồng → các luồng sẽ xếp hàng chờ key rảnh.")

    # Sử dụng ThreadPoolExecutor để chạy đa luồng
    futures = []
    with ThreadPoolExecutor(max_workers=num_workers) as executor:
        for account in pending:
            futures.append(executor.submit(run_worker_sync, account, excel_io, image_dir, proxy_pool))

        for future in futures:
            try:
                future.result()
            except Exception as e:
                print(f"Lỗi luồng: {e}")
                import traceback
                traceback.print_exc()


if __name__ == "__main__":
    main()
