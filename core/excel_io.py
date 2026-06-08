import threading
import pandas as pd
from pathlib import Path

class ExcelIO:
    def __init__(self, input_path: str, output_path: str):
        self.input_path = Path(input_path)
        self.output_path = Path(output_path)
        self.lock = threading.Lock()
        
        # Đọc tất cả dưới dạng string để không mất số 0 ở đầu (ví dụ: số CCCD, Phone)
        self.df = pd.read_excel(self.input_path, dtype=str)
        
        # Ensure output file exists with headers if not exist
        if not self.output_path.exists():
            out_df = pd.DataFrame(columns=[
                "STT", "HoTen", "Email", "Password", "KYC_Status", "GhiChu", "Timestamp"
            ])
            out_df.to_excel(self.output_path, index=False)

    def get_pending_accounts(self):
        """
        Lấy danh sách tài khoản cần xử lý:
        - Status rỗng / error / email_fail  → chạy đầy đủ (register + kyc)
        - Status 'registered'               → bỏ qua đăng ký, chỉ làm KYC
        - Status 'success' / 'kyc_uploaded' → bỏ qua hoàn toàn
        """
        pending = []
        for index, row in self.df.iterrows():
            if pd.isna(row.get('HoTen')) or str(row.get('HoTen')).strip() == '' or str(row.get('HoTen')).strip().lower() == 'nan':
                continue

            status = str(row.get('Status', '')).strip().lower()

            if status in ('success', 'kyc_uploaded', 'done'):
                continue  # Đã hoàn thành, bỏ qua

            # Đã đăng ký nhưng KYC lỗi hoặc chưa làm -> Bỏ qua đăng ký, nhảy thẳng sang Login + KYC
            skip_register = status in ('registered', 'kyc_fail')

            pending.append({
                "index": index,
                "row_data": row.to_dict(),
                "skip_register": skip_register
            })
        return pending

    def update_status(self, index: int, status: str, account_password: str = "", email_data: str = ""):
        """
        Cập nhật Status vào file info.xlsx sử dụng openpyxl để bảo toàn dữ liệu gốc (A-G) và format.
        Có thể cập nhật cột Email (cột F) nếu sau này tích hợp API thuê mail tự động.
        """
        with self.lock:
            try:
                import openpyxl
                # index trong pandas DataFrame thường bắt đầu từ 0 (tương ứng với row 2 trong Excel vì có Header)
                excel_row = index + 2 
                
                # Load workbook
                wb = openpyxl.load_workbook(self.input_path)
                sheet = wb.active
                
                # Tìm cột Status, Account password và Email
                status_col = None
                pass_col = None
                email_col = None
                
                for col_idx in range(1, sheet.max_column + 1):
                    header = str(sheet.cell(row=1, column=col_idx).value).strip()
                    if header == 'Status':
                        status_col = col_idx
                    elif header == 'Account password':
                        pass_col = col_idx
                    elif 'Email' in header or 'email' in header.lower():
                        email_col = col_idx
                        
                # Nếu chưa có cột thì tạo mới ở cuối
                if not status_col:
                    status_col = sheet.max_column + 1
                    sheet.cell(row=1, column=status_col).value = 'Status'
                if not pass_col and account_password:
                    pass_col = sheet.max_column + 1
                    sheet.cell(row=1, column=pass_col).value = 'Account password'
                    
                # Cập nhật giá trị
                if status_col:
                    sheet.cell(row=excel_row, column=status_col).value = status
                if pass_col and account_password:
                    sheet.cell(row=excel_row, column=pass_col).value = account_password
                if email_col and email_data:
                    sheet.cell(row=excel_row, column=email_col).value = email_data
                    
                wb.save(self.input_path)
                wb.close()
            except Exception as e:
                print(f"[Excel Error] Không thể cập nhật file Excel: {e}")

    def write_result(self, stt, hoten, email, password, kyc_status, ghi_chu, timestamp):
        """
        Ghi kết quả 1 account vào result.xlsx (Append)
        """
        with self.lock:
            out_df = pd.read_excel(self.output_path)
            new_row = pd.DataFrame([{
                "STT": stt,
                "HoTen": hoten,
                "Email": email,
                "Password": password,
                "KYC_Status": kyc_status,
                "GhiChu": ghi_chu,
                "Timestamp": timestamp
            }])
            out_df = pd.concat([out_df, new_row], ignore_index=True)
            out_df.to_excel(self.output_path, index=False)
