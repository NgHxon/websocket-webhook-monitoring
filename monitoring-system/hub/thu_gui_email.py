"""
thu_gui_email.py — Gửi một email thử để kiểm tra cấu hình kênh Email.
Chạy: python thu_gui_email.py
"""
import smtplib

from email_kenh import EMAIL_TO, da_cau_hinh, gui_email

if not da_cau_hinh():
    raise SystemExit("File .env chưa có đủ GMAIL_USER, GMAIL_APP_PASSWORD, EMAIL_TO.")

try:
    gui_email("🔔 Email thử từ hệ thống giám sát đa kênh")
    print(f"✅ Đã gửi email thử tới {EMAIL_TO} (kiểm tra cả mục Spam).")
except smtplib.SMTPAuthenticationError:
    print("❌ Gmail từ chối đăng nhập: kiểm tra GMAIL_APP_PASSWORD (mật khẩu ứng dụng 16 ký tự, "
          "yêu cầu bật xác minh 2 bước).")
except Exception as e:
    print(f"❌ Gửi thất bại: {e}")
