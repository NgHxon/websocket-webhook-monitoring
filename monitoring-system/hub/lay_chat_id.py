"""
lay_chat_id.py — Công cụ lấy ZALO_CHAT_ID (cuộc trò chuyện mà bot sẽ gửi cảnh báo tới).

Cách dùng:
  1. Điền ZALO_BOT_TOKEN vào file .env
  2. Chạy: python lay_chat_id.py
  3. Trong vòng 30 giây, nhắn một tin bất kỳ cho bot trên Zalo
  4. Chép chat_id in ra vào ZALO_CHAT_ID trong file .env
"""
import json
import os
import urllib.error
import urllib.request

from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("ZALO_BOT_TOKEN", "")

if not TOKEN or TOKEN.startswith("dien_"):
    raise SystemExit("Chưa có ZALO_BOT_TOKEN trong file .env.")

url = f"https://bot-api.zaloplatforms.com/bot{TOKEN}/getUpdates"
print("Đang chờ tin nhắn tới bot (tối đa 30 giây)...")
print("Hãy nhắn một tin bất kỳ cho bot trên Zalo.\n")

req = urllib.request.Request(
    url,
    data=json.dumps({"timeout": 30}).encode(),
    headers={"Content-Type": "application/json"},
    method="POST",
)
try:
    with urllib.request.urlopen(req, timeout=45) as res:
        data = json.load(res)
except urllib.error.HTTPError as e:
    raise SystemExit(f"Zalo trả lỗi {e.code}: {e.read().decode()}  -> kiểm tra lại token")
except OSError as e:
    raise SystemExit(f"Không gọi được Zalo: {e}")

if data.get("ok") is False:
    raise SystemExit(
        f"Zalo từ chối: {data.get('description')} (mã {data.get('error_code')}).\n"
        "Kiểm tra lại ZALO_BOT_TOKEN (định dạng đúng: <số>:<chuỗi ký tự>)."
    )

result = data.get("result")
cac_tin = result if isinstance(result, list) else ([result] if result else [])
tim_thay = False
for tin in cac_tin:
    message = (tin or {}).get("message", {})
    chat_id = message.get("chat", {}).get("id")
    if chat_id:
        tim_thay = True
        print(f"chat_id: {chat_id}   (tin nhắn: {message.get('text')!r})")

if not tim_thay:
    print("Không nhận được tin nhắn nào. Phản hồi từ Zalo:")
    print(json.dumps(data, ensure_ascii=False, indent=2))
    print("\nChạy lại script và nhắn cho bot trong lúc script đang chờ.")
