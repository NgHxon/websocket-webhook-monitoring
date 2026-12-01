"""
hub.py — Bước 5 tuần 2: Hub có 2 "cửa":
    ws://localhost:8765/agent      <- agent gửi phiếu số liệu vào
    ws://localhost:8765/dashboard  <- dashboard (trình duyệt) nhận số liệu ra
Mỗi phiếu nhận từ agent được chuyển tiếp ngay cho mọi dashboard đang mở (broadcast).

Chạy:  python hub.py
Dừng:  Ctrl+C
"""
import asyncio
import json

import websockets

HOST = "0.0.0.0"
PORT = 8765

phieu_moi_nhat = {}   # agent_id -> phiếu mới nhất của máy đó (để dashboard mới mở có ngay dữ liệu)
dashboards = set()    # các dashboard đang mở


async def handle(ws):
    """Tiếp mỗi kết nối, xem nó gõ "cửa" nào để chuyển đúng chỗ."""
    cua = ws.request.path
    if cua == "/agent":
        await tiep_agent(ws)
    elif cua == "/dashboard":
        await tiep_dashboard(ws)
    else:
        print(f"[!] Sai đường dẫn: {cua} — từ chối")
        await ws.close(1008, "duong dan khong hop le")


async def tiep_agent(ws):
    print(f"[+] Agent kết nối từ {ws.remote_address}")
    try:
        async for text in ws:
            try:
                msg = json.loads(text)
            except json.JSONDecodeError:
                print(f"[!] Không phải JSON hợp lệ: {text}")
                continue
            agent_id = msg.get("agent_id", "?")
            phieu_moi_nhat[agent_id] = msg
            print(f"[{agent_id}] CPU {msg.get('cpu')}%   RAM {msg.get('ram')}%")
            websockets.broadcast(dashboards, json.dumps(msg))   # phát cho mọi dashboard
    except websockets.ConnectionClosed:
        pass
    print(f"[-] Agent ngắt kết nối {ws.remote_address}")


async def tiep_dashboard(ws):
    dashboards.add(ws)
    print(f"[+] Dashboard mở ({len(dashboards)} đang mở)")
    try:
        for msg in phieu_moi_nhat.values():   # gửi ngay số liệu mới nhất đang có
            await ws.send(json.dumps(msg))
        await ws.wait_closed()                 # dashboard chỉ nghe, không gửi gì -> chờ tới khi đóng
    except websockets.ConnectionClosed:
        pass
    finally:
        dashboards.discard(ws)
        print(f"[-] Dashboard đóng ({len(dashboards)} đang mở)")


async def main():
    async with websockets.serve(handle, HOST, PORT):
        print(f"Hub đang chạy — agent: ws://localhost:{PORT}/agent  |  dashboard: ws://localhost:{PORT}/dashboard")
        await asyncio.Future()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Đã dừng Hub")
