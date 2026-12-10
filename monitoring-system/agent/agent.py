"""
agent.py — Thu thập CPU, RAM, ổ đĩa của máy và gửi về Hub qua WebSocket mỗi 2 giây.
Tự kết nối lại (exponential backoff) khi mất kết nối tới Hub.

Biến môi trường:
    HUB_URL   địa chỉ Hub      (mặc định ws://localhost:8765/agent)
    AGENT_ID  tên máy hiển thị (mặc định: tên máy tính)
    DISK_PATH ổ đĩa cần đo      (mặc định ổ C trên Windows, / trên Linux)

Chạy:  python agent.py
Dừng:  Ctrl+C
"""
import asyncio
import json
import os
import socket
import time

import psutil
import websockets

HUB_URL = os.getenv("HUB_URL", "ws://localhost:8765/agent")
AGENT_ID = os.getenv("AGENT_ID", socket.gethostname())
DISK_PATH = os.getenv("DISK_PATH", "C:\\" if os.name == "nt" else "/")
INTERVAL = 2      # chu kỳ gửi (giây)
MAX_WAIT = 30     # thời gian chờ tối đa giữa 2 lần kết nối lại (giây)


def do_so_lieu():
    """Đo tài nguyên máy, trả về bản tin loại "metrics"."""
    return {
        "type": "metrics",
        "agent_id": AGENT_ID,
        "ts": int(time.time()),
        "cpu": psutil.cpu_percent(interval=None),
        "ram": psutil.virtual_memory().percent,
        "disk": psutil.disk_usage(DISK_PATH).percent,
    }


async def gui_lien_tuc(ws):
    """Gửi số liệu định kỳ cho tới khi kết nối bị đóng."""
    while True:
        await asyncio.sleep(INTERVAL)
        ban_tin = do_so_lieu()
        await ws.send(json.dumps(ban_tin))
        print("Đã gửi:", ban_tin)


async def main():
    psutil.cpu_percent(interval=None)  # lần gọi đầu tiên luôn trả về 0, gọi trước để khởi tạo
    cho = 1                            # thời gian chờ trước lần kết nối lại (giây)

    while True:
        try:
            async with websockets.connect(HUB_URL) as ws:
                print(f"Đã kết nối tới Hub {HUB_URL} — tên máy: {AGENT_ID}")
                cho = 1
                await gui_lien_tuc(ws)
        except (OSError, asyncio.TimeoutError, websockets.ConnectionClosed):
            print(f"Mất kết nối tới Hub, thử lại sau {cho} giây...")
            await asyncio.sleep(cho)
            cho = min(cho * 2, MAX_WAIT)   # exponential backoff: 1, 2, 4, 8, 16, 30 giây


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Đã dừng agent")
