"""
test_qua_tai.py — Giả lập máy "may-qua-tai" có CPU vượt ngưỡng để kiểm thử luật cảnh báo.
Kỳ vọng: đúng 1 cảnh báo FIRING và 1 cảnh báo RESOLVED.

Chạy (khi Hub đang chạy): python test_qua_tai.py
"""
import asyncio
import json
import time

import websockets

CPU_LAN_LUOT = [20, 25, 95, 96, 94, 97, 95, 96, 30, 22, 18]


async def main():
    async with websockets.connect("ws://localhost:8765/agent") as ws:
        for cpu in CPU_LAN_LUOT:
            ban_tin = {"type": "metrics", "agent_id": "may-qua-tai", "ts": int(time.time()), "cpu": cpu, "ram": 50}
            await ws.send(json.dumps(ban_tin))
            print(f"Đã gửi CPU {cpu}%")
            await asyncio.sleep(1)
        # Báo Hub ngừng theo dõi máy giả lập để không phát sinh cảnh báo mất kết nối
        await ws.send(json.dumps({"type": "bye", "agent_id": "may-qua-tai"}))


asyncio.run(main())
