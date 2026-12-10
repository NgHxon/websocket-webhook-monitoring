"""
thu_retry.py — Kiểm thử cơ chế gửi lại (retry) của hub bằng các kênh giả lập.
  1. Lỗi tạm thời (lỗi mạng 2 lần, lần 3 thành công) -> phải tự gửi lại và thành công
  2. Lỗi cố định (sai mật khẩu)                      -> không được gửi lại

Chạy: python thu_retry.py   (không gửi tin thật)
"""
import asyncio
import smtplib

import hub

dem = {"so_lan": 0}


def zalo_chap_chon(noi_dung):
    dem["so_lan"] += 1
    if dem["so_lan"] < 3:
        raise ConnectionError("mất mạng (giả lập)")


def email_sai_mat_khau(noi_dung):
    raise smtplib.SMTPAuthenticationError(535, b"sai mat khau (gia lap)")


async def main():
    print("=== Kịch bản 1: lỗi tạm thời ===")
    await hub.gui_mot_kenh("zalo-gia", lambda: True, zalo_chap_chon, "tin thử")
    print("\n=== Kịch bản 2: lỗi cố định ===")
    await hub.gui_mot_kenh("email-gia", lambda: True, email_sai_mat_khau, "tin thử")


asyncio.run(main())
