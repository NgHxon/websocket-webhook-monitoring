"""
agent.py — Thu thập CPU, RAM, ổ đĩa và trạng thái dịch vụ Web Server của máy,
gửi về Hub qua WebSocket mỗi 2 giây. Tự kết nối lại (exponential backoff) khi mất kết nối.

Biến môi trường:
    HUB_URL   địa chỉ Hub             (mặc định ws://localhost:8765/agent)
    AGENT_ID  tên máy hiển thị        (mặc định: tên máy tính)
    DISK_PATH ổ đĩa cần đo            (mặc định ổ C trên Windows, / trên Linux)
    WEB_URL   địa chỉ Web Server      (mặc định http://127.0.0.1:8000; đặt "none" để tắt kiểm tra web)

Chạy:  python agent.py
Dừng:  Ctrl+C
"""
import asyncio
import json
import os
import socket
import time
import urllib.error
import urllib.request

import psutil
import websockets

HUB_URL = os.getenv("HUB_URL", "ws://localhost:8765/agent")
AGENT_ID = os.getenv("AGENT_ID", socket.gethostname())
DISK_PATH = os.getenv("DISK_PATH", "C:\\" if os.name == "nt" else "/")
WEB_URL = os.getenv("WEB_URL", "http://127.0.0.1:8000").strip()
INTERVAL = 2      # chu kỳ gửi (giây)
MAX_WAIT = 30     # thời gian chờ tối đa giữa 2 lần kết nối lại (giây)
_HTTP = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def kiem_tra_web():
    """Kiểm tra phản hồi HTTP và số liệu truy cập của dịch vụ Web Server trên máy."""
    if WEB_URL.lower() in ("", "none", "off", "false"):
        return None

    goc = WEB_URL.rstrip("/")
    t0 = time.perf_counter()
    try:
        with _HTTP.open(f"{goc}/_status", timeout=1.5) as res:
            do_tre = round((time.perf_counter() - t0) * 1000)
            du_lieu = json.loads(res.read().decode("utf-8"))
            return {
                "url": goc,
                "up": bool(du_lieu.get("ok", True)),
                "code": res.status,
                "latency_ms": do_tre,
                "requests": du_lieu.get("requests", 0),
                "errors": du_lieu.get("errors", 0),
                "last_req": du_lieu.get("last_req", "Chưa có"),
                "last_ts": du_lieu.get("last_ts", 0),
            }
    except urllib.error.HTTPError as e:
        do_tre = round((time.perf_counter() - t0) * 1000)
        # Nếu là Web Server thông thường (Nginx/Apache) không có /_status thì kiểm tra trang gốc /
        if e.code == 404:
            try:
                t1 = time.perf_counter()
                with _HTTP.open(goc, timeout=1.5) as res2:
                    return {
                        "url": goc,
                        "up": 200 <= res2.status < 500,
                        "code": res2.status,
                        "latency_ms": round((time.perf_counter() - t1) * 1000),
                    }
            except Exception:
                pass
        thong_tin = {"url": goc, "up": False, "code": e.code, "latency_ms": do_tre}
        try:
            du_lieu = json.loads(e.read().decode("utf-8"))
            thong_tin.update({
                "requests": du_lieu.get("requests", 0),
                "errors": du_lieu.get("errors", 0),
                "last_req": du_lieu.get("last_req", "Chưa có"),
                "last_ts": du_lieu.get("last_ts", 0),
            })
        except Exception:
            pass
        return thong_tin
    except (urllib.error.URLError, TimeoutError, OSError):
        return {"url": goc, "up": False, "code": 0, "latency_ms": None}


def do_so_lieu():
    """Đo tài nguyên máy và trạng thái dịch vụ Web, trả về bản tin loại "metrics"."""
    ban_tin = {
        "type": "metrics",
        "agent_id": AGENT_ID,
        "ts": int(time.time()),
        "cpu": psutil.cpu_percent(interval=None),
        "ram": psutil.virtual_memory().percent,
        "disk": psutil.disk_usage(DISK_PATH).percent,
    }
    web = kiem_tra_web()
    if web is not None:
        ban_tin["web"] = web
    return ban_tin


async def gui_lien_tuc(ws):
    """Gửi số liệu định kỳ cho tới khi kết nối bị đóng."""
    while True:
        await asyncio.sleep(INTERVAL)
        ban_tin = await asyncio.to_thread(do_so_lieu)
        await ws.send(json.dumps(ban_tin))
        print("Đã gửi:", ban_tin)


async def main():
    psutil.cpu_percent(interval=None)  # lần gọi đầu tiên luôn trả về 0, gọi trước để khởi tạo
    cho = 1                            # thời gian chờ trước lần kết nối lại (giây)

    while True:
        try:
            async with websockets.connect(HUB_URL) as ws:
                print(f"Đã kết nối tới Hub {HUB_URL} — tên máy: {AGENT_ID} — giám sát Web: {WEB_URL}")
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
