"""
hub.py — Server trung tâm của hệ thống giám sát đa kênh.

WebSocket endpoint:
    /agent      nhận số liệu tài nguyên và trạng thái dịch vụ Web từ các agent
    /dashboard  đẩy số liệu và cảnh báo tới dashboard

Luật cảnh báo:
    - CPU > 80%, RAM > 90%, ổ đĩa > 90% trong 3 lần đo liên tiếp
    - Dịch vụ Web Server ngừng phản hồi hoặc trả lỗi HTTP 5xx trong 3 lần đo liên tiếp
    - Mất kết nối: quá 15 giây không nhận được số liệu từ agent
    Cảnh báo chỉ được gửi khi trạng thái thay đổi (FIRING / RESOLVED).

Kênh thông báo: Dashboard (WebSocket), Zalo, Email — gửi song song, tự gửi lại khi lỗi tạm thời.

Chạy: python hub.py
"""
import asyncio
import json
import random
import smtplib
import time
import urllib.error
from collections import deque

import websockets

import email_kenh
import zalo

HOST = "0.0.0.0"
PORT = 8765

# ================= LUẬT CẢNH BÁO =================
# (trường dữ liệu, tên hiển thị, ngưỡng %)
LUAT_NGUONG = [
    ("cpu", "CPU", 80),
    ("ram", "RAM", 90),
    ("disk", "Ổ đĩa", 90),
]
SO_LAN_LIEN_TIEP = 3        # số lần đo liên tiếp vượt ngưỡng trước khi báo
MAT_KET_NOI_SAU = 15        # số giây không nhận được số liệu thì coi là mất kết nối

# ================= TRẠNG THÁI =================
dem_vuot_nguong = {}        # (agent_id, trường) -> số lần vượt ngưỡng liên tiếp
dang_bao_dong = set()       # các (agent_id, loại) đang ở trạng thái FIRING
lan_cuoi_nhan = {}          # agent_id -> thời điểm nhận số liệu gần nhất (đồng hồ của Hub)
lich_su = {}                # agent_id -> 60 bản tin gần nhất (gửi cho dashboard mới kết nối)
canh_bao_gan_day = deque(maxlen=20)   # 20 cảnh báo gần nhất
dashboards = set()          # các dashboard đang mở

# ================= KÊNH THÔNG BÁO =================
# (tên kênh, hàm kiểm tra cấu hình, hàm gửi)
CAC_KENH = [
    ("zalo", zalo.da_cau_hinh, zalo.gui_zalo),
    ("email", email_kenh.da_cau_hinh, email_kenh.gui_email),
]
SO_LAN_THU_TOI_DA = 3       # số lần gửi tối đa cho mỗi kênh
viec_dang_gui = set()       # tham chiếu tới các tác vụ gửi đang chạy nền


def la_loi_co_dinh(loi):
    """Lỗi cố định (sai token, sai mật khẩu, yêu cầu không hợp lệ) thì không gửi lại."""
    if isinstance(loi, (RuntimeError, smtplib.SMTPAuthenticationError)):
        return True   # Zalo trả ok=false / Gmail từ chối đăng nhập
    if isinstance(loi, urllib.error.HTTPError) and 400 <= loi.code < 500 and loi.code != 429:
        return True   # HTTP 4xx, trừ 429 (Too Many Requests)
    return False      # lỗi mạng, timeout, HTTP 5xx: lỗi tạm thời


async def gui_mot_kenh(ten, da_cau_hinh, ham_gui, noi_dung):
    """Gửi qua một kênh (trong thread riêng), tự gửi lại khi gặp lỗi tạm thời."""
    if not da_cau_hinh():
        print(f"[{ten}] Chưa cấu hình .env -> bỏ qua")
        return
    for lan in range(1, SO_LAN_THU_TOI_DA + 1):
        try:
            await asyncio.to_thread(ham_gui, noi_dung)
            print(f"[{ten}] ✅ Đã gửi" + (f" (ở lần thử {lan})" if lan > 1 else ""))
            return
        except Exception as e:
            if la_loi_co_dinh(e):
                print(f"[{ten}] ❌ Lỗi cố định, không gửi lại: {e}")
                return
            if lan == SO_LAN_THU_TOI_DA:
                print(f"[{ten}] ❌ Gửi thất bại sau {lan} lần thử: {e}")
                return
            cho = 2 ** (lan - 1) + random.random()   # exponential backoff + jitter
            print(f"[{ten}] ⚠️ Lần {lan} lỗi tạm thời ({e}) -> thử lại sau {cho:.1f}s")
            await asyncio.sleep(cho)


def gui_canh_bao(noi_dung, agent_id, loai, trang_thai):
    """
    Gửi cảnh báo qua tất cả các kênh.
      loai:       "cpu" | "ram" | "disk" | "web" | "offline"
      trang_thai: "firing" | "resolved"
    """
    print(noi_dung)

    # Dashboard: đẩy qua WebSocket
    canh_bao = {"type": "alert", "agent_id": agent_id, "kind": loai, "status": trang_thai,
                "message": noi_dung, "ts": int(time.time())}
    canh_bao_gan_day.append(canh_bao)
    websockets.broadcast(dashboards, json.dumps(canh_bao))

    # Zalo, Email: gửi song song trong nền
    for ten, da_cau_hinh, ham_gui in CAC_KENH:
        viec = asyncio.create_task(gui_mot_kenh(ten, da_cau_hinh, ham_gui, noi_dung))
        viec_dang_gui.add(viec)
        viec.add_done_callback(viec_dang_gui.discard)


def kiem_tra_nguong(msg):
    """Đánh giá các luật ngưỡng tài nguyên và trạng thái dịch vụ Web."""
    agent_id = msg.get("agent_id", "?")
    for o, ten, nguong in LUAT_NGUONG:
        if o not in msg:
            continue
        gia_tri = msg[o]
        khoa = (agent_id, o)
        if gia_tri > nguong:
            dem_vuot_nguong[khoa] = dem_vuot_nguong.get(khoa, 0) + 1
            if dem_vuot_nguong[khoa] >= SO_LAN_LIEN_TIEP and khoa not in dang_bao_dong:
                dang_bao_dong.add(khoa)
                gui_canh_bao(f"🔴 CẢNH BÁO: máy {agent_id} {ten} {gia_tri}% "
                             f"(> {nguong}% trong {SO_LAN_LIEN_TIEP} lần đo liên tiếp)", agent_id, o, "firing")
        else:
            dem_vuot_nguong[khoa] = 0
            if khoa in dang_bao_dong:
                dang_bao_dong.discard(khoa)
                gui_canh_bao(f"✅ ĐÃ ỔN: máy {agent_id} {ten} về {gia_tri}%", agent_id, o, "resolved")

    web = msg.get("web")
    if isinstance(web, dict):
        khoa_web = (agent_id, "web")
        if not web.get("up"):
            dem_vuot_nguong[khoa_web] = dem_vuot_nguong.get(khoa_web, 0) + 1
            if dem_vuot_nguong[khoa_web] >= SO_LAN_LIEN_TIEP and khoa_web not in dang_bao_dong:
                dang_bao_dong.add(khoa_web)
                ma = web.get("code", 0)
                ly_do = f"HTTP {ma}" if ma else "ngừng phản hồi"
                gui_canh_bao(f"🔴 CẢNH BÁO: máy {agent_id} dịch vụ Web lỗi "
                             f"({ly_do} trong {SO_LAN_LIEN_TIEP} lần kiểm tra liên tiếp)",
                             agent_id, "web", "firing")
        else:
            dem_vuot_nguong[khoa_web] = 0
            if khoa_web in dang_bao_dong:
                dang_bao_dong.discard(khoa_web)
                gui_canh_bao(f"✅ ĐÃ ỔN: máy {agent_id} dịch vụ Web hoạt động trở lại "
                             f"(HTTP {web.get('code', 200)})", agent_id, "web", "resolved")


def da_nhan_phieu(agent_id):
    """Cập nhật thời điểm nhận số liệu; nếu agent đang ở trạng thái mất kết nối thì báo RESOLVED."""
    lan_cuoi_nhan[agent_id] = time.time()
    khoa = (agent_id, "offline")
    if khoa in dang_bao_dong:
        dang_bao_dong.discard(khoa)
        gui_canh_bao(f"✅ ĐÃ KẾT NỐI LẠI: máy {agent_id} gửi số liệu trở lại", agent_id, "offline", "resolved")


async def canh_gac_mat_ket_noi():
    """Tác vụ nền: mỗi 5 giây kiểm tra các agent không gửi số liệu quá MAT_KET_NOI_SAU giây."""
    while True:
        await asyncio.sleep(5)
        bay_gio = time.time()
        for agent_id, luc in list(lan_cuoi_nhan.items()):
            im_lang = bay_gio - luc
            khoa = (agent_id, "offline")
            if im_lang > MAT_KET_NOI_SAU and khoa not in dang_bao_dong:
                dang_bao_dong.add(khoa)
                gui_canh_bao(f"🔴 MẤT KẾT NỐI: máy {agent_id} đã {round(im_lang)} giây không gửi số liệu",
                             agent_id, "offline", "firing")


def quen_may(agent_id):
    """Agent gửi bản tin "bye": ngừng theo dõi trạng thái kết nối của agent đó."""
    lan_cuoi_nhan.pop(agent_id, None)
    for loai in ("offline", "web", "cpu", "ram", "disk"):
        dang_bao_dong.discard((agent_id, loai))
        dem_vuot_nguong.pop((agent_id, loai), None)
    print(f"[{agent_id}] bye -> ngừng theo dõi kết nối")


def mo_ta_web(web):
    if not isinstance(web, dict):
        return ""
    if web.get("up"):
        luot = f", {web['requests']} lượt" if "requests" in web else ""
        return f"   | Web: UP (HTTP {web.get('code', 200)}, {web.get('latency_ms', '-')}ms{luot})"
    ma = web.get("code", 0)
    return f"   | Web: DOWN ({'HTTP ' + str(ma) if ma else 'ngừng phản hồi'})"


# ================= WEBSOCKET =================
async def handle(ws):
    """Định tuyến kết nối theo đường dẫn."""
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

            if msg.get("type") == "bye":
                quen_may(agent_id)
                continue

            msg["nhan_luc"] = int(time.time())    # thời điểm theo đồng hồ Hub (tránh lệch giờ giữa các máy)
            da_nhan_phieu(agent_id)
            lich_su.setdefault(agent_id, deque(maxlen=60)).append(msg)
            print(f"[{agent_id}] CPU {msg.get('cpu')}%   RAM {msg.get('ram')}%   "
                  f"Đĩa {msg.get('disk', '-')}%{mo_ta_web(msg.get('web'))}")
            websockets.broadcast(dashboards, json.dumps(msg))
            kiem_tra_nguong(msg)
    except websockets.ConnectionClosed:
        pass
    print(f"[-] Agent ngắt kết nối {ws.remote_address}")


async def tiep_dashboard(ws):
    dashboards.add(ws)
    print(f"[+] Dashboard mở ({len(dashboards)} đang mở)")
    try:
        for ban_tin_cua_may in lich_su.values():   # gửi lịch sử để dashboard vẽ biểu đồ ngay
            for msg in ban_tin_cua_may:
                await ws.send(json.dumps(msg))
        for canh_bao in canh_bao_gan_day:
            await ws.send(json.dumps(canh_bao))
        await ws.wait_closed()
    except websockets.ConnectionClosed:
        pass
    finally:
        dashboards.discard(ws)
        print(f"[-] Dashboard đóng ({len(dashboards)} đang mở)")


async def main():
    canh_gac = asyncio.create_task(canh_gac_mat_ket_noi())
    async with websockets.serve(handle, HOST, PORT):
        print(f"Hub đang chạy trên cổng {PORT} (endpoint: /agent, /dashboard)")
        print("Luật: " + ", ".join(f"{t} > {n}%" for _, t, n in LUAT_NGUONG)
              + f" & dịch vụ Web ({SO_LAN_LIEN_TIEP} lần liên tiếp); mất kết nối sau {MAT_KET_NOI_SAU}s")
        await asyncio.Future()
    canh_gac.cancel()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Đã dừng Hub")
