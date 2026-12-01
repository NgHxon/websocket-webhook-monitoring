"""
test_send.py — Gửi vài phiếu thử tới Hub để kiểm tra Hub hoạt động.
(Thay cho công cụ gõ tay `python -m websockets`, vốn lỗi trên cmd Windows.)

Chạy (khi hub.py đang chạy ở cửa sổ khác):  python test_send.py
"""
import asyncio
import json
import time

import websockets


async def main():
    async with websockets.connect("ws://localhost:8765/agent") as ws:
        print("Đã kết nối tới Hub")

        for agent_id, cpu, ram in [("may-thu-1", 50, 60), ("may-thu-2", 95, 70)]:
            phieu = {"type": "metrics", "agent_id": agent_id, "ts": int(time.time()), "cpu": cpu, "ram": ram}
            await ws.send(json.dumps(phieu))
            print("Đã gửi:", phieu)
            await asyncio.sleep(1)

        await ws.send("xin chao")          # cố tình gửi thứ KHÔNG phải JSON
        print("Đã gửi: xin chao")
        await asyncio.sleep(1)

    print("Đã ngắt kết nối")


asyncio.run(main())
