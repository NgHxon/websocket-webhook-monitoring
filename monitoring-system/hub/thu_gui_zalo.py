"""
thu_gui_zalo.py — Gửi một tin nhắn thử để kiểm tra cấu hình kênh Zalo.
Chạy: python thu_gui_zalo.py
"""
from zalo import da_cau_hinh, gui_zalo

if not da_cau_hinh():
    raise SystemExit("File .env chưa có đủ ZALO_BOT_TOKEN và ZALO_CHAT_ID.")

try:
    gui_zalo("🔔 Xin chào! Đây là tin thử từ hệ thống giám sát đa kênh.")
    print("✅ Đã gửi tin nhắn thử qua Zalo.")
except Exception as e:
    print(f"❌ Gửi thất bại: {e}")
