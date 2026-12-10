"""
email_kenh.py — Kênh thông báo Email qua SMTP của Gmail (smtp.gmail.com:465, SSL).

Cấu hình trong file .env: GMAIL_USER, GMAIL_APP_PASSWORD, EMAIL_TO.
GMAIL_APP_PASSWORD là mật khẩu ứng dụng 16 ký tự của Google (yêu cầu bật xác minh 2 bước).
"""
import os
import smtplib
import ssl
from email.message import EmailMessage

from dotenv import load_dotenv

load_dotenv()
GMAIL_USER = os.getenv("GMAIL_USER", "")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD", "").replace(" ", "")
EMAIL_TO = os.getenv("EMAIL_TO", "")


def da_cau_hinh():
    """Kiểm tra .env đã có đủ thông tin Gmail."""
    gia_tri = [GMAIL_USER, GMAIL_APP_PASSWORD, EMAIL_TO]
    return all(gia_tri) and not any(v.startswith("dien_") for v in gia_tri)


def gui_email(noi_dung):
    """Gửi một email, dòng đầu của nội dung dùng làm tiêu đề."""
    thu = EmailMessage()
    thu["Subject"] = f"[Giám sát] {noi_dung.splitlines()[0]}"
    thu["From"] = GMAIL_USER
    thu["To"] = EMAIL_TO
    thu.set_content(noi_dung + "\n\n— Gửi tự động từ hệ thống giám sát đa kênh")

    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ssl.create_default_context(), timeout=15) as may_chu:
        may_chu.login(GMAIL_USER, GMAIL_APP_PASSWORD)
        may_chu.send_message(thu)
