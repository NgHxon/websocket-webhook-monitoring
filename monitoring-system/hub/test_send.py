"""
test_send.py — Kiểm thử Hub: phân biệt nhiều agent và bỏ qua dữ liệu không phải JSON.

Chạy (khi Hub đang chạy): python test_send.py
"""
import asyncio
import json
import time

import websockets


async def main():
    async with websockets.connect("ws://localhost:8765/agent") as ws:
        print("Đã kết nối tới Hub")

        for agent_id, cpu, ram in [("may-thu-1", 50, 60), ("may-thu-2", 95, 70)]:
            ban_tin = {"type": "metrics", "agent_id": agent_id, "ts": int(time.time()), "cpu": cpu, "ram": ram}
            await ws.send(json.dumps(ban_tin))
            print("Đã gửi:", ban_tin)
            await asyncio.sleep(1)

        await ws.send("xin chao")          # dữ liệu không hợp lệ, Hub phải bỏ qua
        print("Đã gửi: xin chao")
        await asyncio.sleep(1)

        for agent_id in ("may-thu-1", "may-thu-2"):   # ngừng theo dõi các máy giả lập
            await ws.send(json.dumps({"type": "bye", "agent_id": agent_id}))

    print("Đã ngắt kết nối")


asyncio.run(main())
