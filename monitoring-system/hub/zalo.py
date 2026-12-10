"""
zalo.py — Kênh thông báo Zalo Bot.

Cấu hình trong file .env: ZALO_BOT_TOKEN, ZALO_CHAT_ID.
API: POST https://bot-api.zaloplatforms.com/bot<TOKEN>/sendMessage  {chat_id, text}
"""
import json
import os
import urllib.request

from dotenv import load_dotenv

load_dotenv()
ZALO_BOT_TOKEN = os.getenv("ZALO_BOT_TOKEN", "")
ZALO_CHAT_ID = os.getenv("ZALO_CHAT_ID", "")


def da_cau_hinh():
    """Kiểm tra .env đã có token và chat_id."""
    return bool(ZALO_BOT_TOKEN and ZALO_CHAT_ID
                and not ZALO_BOT_TOKEN.startswith("dien_") and not ZALO_CHAT_ID.startswith("dien_"))


def gui_zalo(noi_dung):
    """Gửi một tin nhắn. Ném RuntimeError nếu Zalo từ chối, OSError nếu lỗi mạng."""
    url = f"https://bot-api.zaloplatforms.com/bot{ZALO_BOT_TOKEN}/sendMessage"
    body = json.dumps({"chat_id": ZALO_CHAT_ID, "text": noi_dung}).encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=10) as res:
        data = json.load(res)
    if data.get("ok") is False:
        raise RuntimeError(f"Zalo từ chối: {data.get('description')} (mã {data.get('error_code')})")
