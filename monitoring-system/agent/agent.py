"""
agent.py — Bước 5-6 tuần 2: đo CPU/RAM, gửi tới Hub qua WebSocket, và TỰ KẾT NỐI LẠI khi mất kết nối.

Chạy:  python agent.py
Dừng:  Ctrl+C
"""
import asyncio
import json
import socket
import time

import psutil
import websockets

HUB_URL = "ws://localhost:8765/agent"  # địa chỉ "cửa" của Hub
AGENT_ID = socket.gethostname()   # tên máy, để Hub biết số liệu của máy nào
INTERVAL = 2                      # gửi mỗi 2 giây
MAX_WAIT = 30                     # chờ tối đa 30 giây giữa 2 lần thử kết nối lại


def do_so_lieu():
    """Đo máy và điền vào "tờ phiếu"."""
    return {
        "type": "metrics",
        "agent_id": AGENT_ID,
        "ts": int(time.time()),
        "cpu": psutil.cpu_percent(interval=None),  # % CPU kể từ lần đo trước
        "ram": psutil.virtual_memory().percent,
    }


async def gui_lien_tuc(ws):
    """Gửi phiếu mỗi 2 giây cho tới khi đường dây bị đứt."""
    while True:
        await asyncio.sleep(INTERVAL)
        phieu = do_so_lieu()
        await ws.send(json.dumps(phieu))
        print("Đã gửi:", phieu)


async def main():
    psutil.cpu_percent(interval=None)  # lần đo đầu luôn ra 0 -> "mồi" trước một lần
    cho = 1                            # thời gian chờ trước khi gọi lại (giây)

    while True:                        # vòng lặp ngoài: mất kết nối thì quay lại đây gọi tiếp
        try:
            async with websockets.connect(HUB_URL) as ws:
                print(f"Đã kết nối tới Hub {HUB_URL} — tên máy: {AGENT_ID}")
                cho = 1                # kết nối lại được -> reset thời gian chờ
                await gui_lien_tuc(ws)
        except (OSError, asyncio.TimeoutError, websockets.ConnectionClosed):
            print(f"Mất kết nối tới Hub, thử lại sau {cho} giây...")
            await asyncio.sleep(cho)
            cho = min(cho * 2, MAX_WAIT)   # 1 -> 2 -> 4 -> 8 -> 16 -> 30 -> 30...


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Đã dừng agent")
