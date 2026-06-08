from playwright.async_api import async_playwright, BrowserContext
from playwright_stealth import Stealth
import random

class BrowserManager:
    @staticmethod
    async def create_context(proxy: dict = None) -> BrowserContext:
        """
        Khởi tạo trình duyệt ẩn danh với proxy (nếu có)
        """
        playwright = await async_playwright().start()
        
        args = [
            '--disable-blink-features=AutomationControlled',
            '--disable-features=IsolateOrigins,site-per-process',
            '--window-size=1280,800',
        ]
        
        browser = await playwright.chromium.launch(
            headless=False, # Đặt True nếu muốn chạy ẩn
            args=args
        )
        
        context = await browser.new_context(
            proxy=proxy,
            viewport={'width': 1280, 'height': 800},
            user_agent=BrowserManager._get_random_ua(),
            locale='vi-VN',
            timezone_id='Asia/Ho_Chi_Minh'
        )
        
        # Stealth
        page = await context.new_page()
        await Stealth().apply_stealth_async(page)
        
        # Override webdriver
        await page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)
        
        return playwright, browser, context, page

    @staticmethod
    def _get_random_ua():
        # Danh sách User-Agent thực tế
        uas = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ]
        return random.choice(uas)
