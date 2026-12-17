"""
web_server.py — Dịch vụ Web Server chạy trên máy được giám sát (mặc định cổng 8000).

Cung cấp:
    - Các trang web (/, /gioi-thieu) để kiểm tra trạng thái phản hồi và lưu lượng truy cập
    - Endpoint nội bộ /_status trả JSON trạng thái dịch vụ cho Agent (không tính vào lượt khách truy cập)
    - Các endpoint hỗ trợ kiểm thử giám sát: /_toggle-error (giả lập lỗi HTTP 500), /_stress (tạo tải CPU)

Chạy: python web_server.py
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import multiprocessing
import os
import threading
import time
from urllib.parse import urlparse

HOST = "0.0.0.0"
PORT = int(os.getenv("WEB_PORT", "8000"))

BAT_DAU = time.time()
khoa_thong_ke = threading.Lock()
tong_truy_cap = 0
tong_loi_5xx = 0
truy_cap_cuoi = "Chưa có"
thoi_diem_cuoi = 0
gia_lap_loi_500 = False
dang_tai_nang_den = 0.0

NOI_DUNG_TRANG = {
    "/": (
        "Trang chủ — Dịch vụ Web Server",
        "Máy chủ Web mẫu phục vụ kiểm thử hệ thống giám sát thời gian thực. "
        "Mỗi lượt truy cập vào trang sẽ được ghi nhận và cập nhật trực tiếp lên Dashboard.",
    ),
    "/gioi-thieu": (
        "Thông tin dịch vụ Web Server",
        "Dịch vụ Web chạy độc lập trên cổng 8000, được Agent giám sát liên tục về trạng thái phản hồi HTTP, "
        "độ trễ xử lý, lưu lượng truy cập và tài nguyên hệ thống.",
    ),
}


def _dot_cpu(giay):
    """Tiến trình con thực hiện phép tính lặp để tạo tải CPU thực tế trong thời gian ngắn."""
    ket_thuc = time.time() + giay
    x = 1.0001
    while time.time() < ket_thuc:
        x = (x * 1.000001) % 999999.0


def kich_hoat_tai_cpu(giay=8):
    """Chạy tải CPU trên các nhân trong `giay` giây (không chặn luồng phản hồi HTTP)."""
    global dang_tai_nang_den
    if time.time() < dang_tai_nang_den:
        return False
    dang_tai_nang_den = time.time() + giay
    so_nhan = max(1, min(os.cpu_count() or 2, 8))
    for _ in range(so_nhan):
        p = multiprocessing.Process(target=_dot_cpu, args=(giay,), daemon=True)
        p.start()
    return True


def tao_html(duong_dan, tieu_de, noi_dung, ma_http):
    with khoa_thong_ke:
        luot = tong_truy_cap
        loi = tong_loi_5xx
        cuoi = truy_cap_cuoi
        che_do_loi = gia_lap_loi_500
    dang_stress = time.time() < dang_tai_nang_den
    trang_thai_badge = (
        '<span class="badge err">HTTP 500 — Đang giả lập sự cố</span>'
        if che_do_loi
        else '<span class="badge ok">HTTP 200 — Hoạt động bình thường</span>'
    )
    return f"""<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8">
<title>{tieu_de}</title>
<style>
  body {{ font-family: "Segoe UI", sans-serif; background: #f8fafc; color: #0f172a; margin: 0; padding: 28px; }}
  .khung {{ max-width: 760px; margin: 0 auto; }}
  .the {{ background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 20px 24px; margin-bottom: 16px; box-shadow: 0 1px 2px rgba(0,0,0,.04); }}
  .dau {{ display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; }}
  h1 {{ font-size: 20px; margin: 0; }}
  h2 {{ font-size: 16px; margin: 0 0 10px; color: #1e293b; }}
  nav {{ display: flex; gap: 10px; margin: 14px 0 0; flex-wrap: wrap; }}
  nav a {{ text-decoration: none; padding: 7px 14px; border-radius: 8px; background: #f1f5f9; color: #334155; font-size: 14px; font-weight: 500; }}
  nav a.chon, nav a:hover {{ background: #2563eb; color: #fff; }}
  .badge {{ padding: 4px 10px; border-radius: 99px; font-size: 12px; font-weight: 600; }}
  .badge.ok {{ background: #dcfce7; color: #166534; }}
  .badge.err {{ background: #fee2e2; color: #991b1b; }}
  .solieu {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-top: 12px; }}
  .o {{ background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 10px 12px; font-size: 13px; }}
  .o b {{ display: block; font-size: 18px; margin-top: 2px; color: #0f172a; }}
  .nut-nhom {{ display: flex; gap: 10px; flex-wrap: wrap; margin-top: 10px; }}
  button {{ border: 0; border-radius: 8px; padding: 9px 14px; font-size: 13px; font-weight: 600; cursor: pointer; }}
  .b-blue {{ background: #2563eb; color: #fff; }}
  .b-amber {{ background: #d97706; color: #fff; }}
  .b-red {{ background: #dc2626; color: #fff; }}
  .b-green {{ background: #16a34a; color: #fff; }}
  p {{ line-height: 1.6; color: #334155; margin: 8px 0 0; }}
  #kq {{ font-size: 13px; color: #475569; margin-top: 10px; min-height: 18px; }}
</style>
</head>
<body>
<div class="khung">
  <div class="the">
    <div class="dau">
      <h1>🌐 Web Server Dịch Vụ (Cổng {PORT})</h1>
      {trang_thai_badge}
    </div>
    <nav>
      <a href="/" class="{'chon' if duong_dan == '/' else ''}">Trang chủ</a>
      <a href="/gioi-thieu" class="{'chon' if duong_dan == '/gioi-thieu' else ''}">Giới thiệu</a>
    </nav>
  </div>

  <div class="the">
    <h2>{tieu_de} (Mã phản hồi: HTTP {ma_http})</h2>
    <p>{noi_dung}</p>
    <div class="solieu">
      <div class="o">Tổng lượt truy cập<b>{luot}</b></div>
      <div class="o">Số phản hồi lỗi 5xx<b>{loi}</b></div>
      <div class="o">Yêu cầu gần nhất<b style="font-size:14px">{cuoi}</b></div>
    </div>
  </div>

  <div class="the">
    <h2>🧪 Công cụ kiểm thử giám sát</h2>
    <p>Dùng để tạo lưu lượng truy cập hoặc giả lập sự cố trên Web Server và quan sát Dashboard cập nhật tức thời:</p>
    <div class="nut-nhom">
      <button class="b-blue" onclick="taoTruyCap()">🔄 Tạo 10 lượt truy cập</button>
      <button class="b-amber" onclick="taiCpu()">🔥 Tạo tải CPU cao (8 giây){' — Đang chạy' if dang_stress else ''}</button>
      <button class="{'b-green' if che_do_loi else 'b-red'}" onclick="doiCheDoLoi()">
        {'✅ Khôi phục HTTP 200' if che_do_loi else '⚠️ Giả lập lỗi HTTP 500'}
      </button>
    </div>
    <div id="kq"></div>
  </div>
</div>
<script>
async function taoTruyCap() {{
  const ds = ['/', '/gioi-thieu'];
  document.getElementById('kq').textContent = 'Đang gửi 10 yêu cầu HTTP...';
  for (let i = 0; i < 10; i++) {{
    await fetch(ds[i % ds.length], {{ cache: 'no-store' }});
  }}
  location.reload();
}}
async function taiCpu() {{
  const r = await fetch('/_stress', {{ method: 'POST' }});
  const d = await r.json();
  document.getElementById('kq').textContent = d.message;
}}
async function doiCheDoLoi() {{
  await fetch('/_toggle-error', {{ method: 'POST' }});
  location.reload();
}}
</script>
</body>
</html>"""


class XuLyWeb(BaseHTTPRequestHandler):
    def _gui_json(self, ma, du_lieu):
        than = json.dumps(du_lieu, ensure_ascii=False).encode("utf-8")
        self.send_response(ma)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(than)))
        self.end_headers()
        self.wfile.write(than)

    def _gui_html(self, ma, html):
        than = html.encode("utf-8")
        self.send_response(ma)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(than)))
        self.end_headers()
        self.wfile.write(than)

    def do_GET(self):
        global tong_truy_cap, tong_loi_5xx, truy_cap_cuoi, thoi_diem_cuoi
        duong_dan = urlparse(self.path).path

        # Endpoint nội bộ để Agent kiểm tra sức khỏe dịch vụ (không tính vào lượt khách truy cập)
        if duong_dan == "/_status":
            with khoa_thong_ke:
                ma = 500 if gia_lap_loi_500 else 200
                du_lieu = {
                    "ok": not gia_lap_loi_500,
                    "code": ma,
                    "requests": tong_truy_cap,
                    "errors": tong_loi_5xx,
                    "last_req": truy_cap_cuoi,
                    "last_ts": thoi_diem_cuoi,
                    "uptime": int(time.time() - BAT_DAU),
                }
            self._gui_json(ma, du_lieu)
            return

        if duong_dan == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return

        with khoa_thong_ke:
            che_do_loi = gia_lap_loi_500

        if che_do_loi:
            ma = 500
            tieu_de = "Lỗi máy chủ nội bộ"
            noi_dung = "Dịch vụ Web đang ở chế độ giả lập sự cố (HTTP 500 Internal Server Error)."
        elif duong_dan in NOI_DUNG_TRANG:
            ma = 200
            tieu_de, noi_dung = NOI_DUNG_TRANG[duong_dan]
        else:
            ma = 404
            tieu_de = "Không tìm thấy trang"
            noi_dung = f"Đường dẫn <code>{duong_dan}</code> không tồn tại trên máy chủ."

        with khoa_thong_ke:
            tong_truy_cap += 1
            if ma >= 500:
                tong_loi_5xx += 1
            truy_cap_cuoi = f"GET {duong_dan} ({ma})"
            thoi_diem_cuoi = int(time.time())

        self._gui_html(ma, tao_html(duong_dan, tieu_de, noi_dung, ma))

    def do_POST(self):
        global gia_lap_loi_500
        duong_dan = urlparse(self.path).path

        if duong_dan == "/_toggle-error":
            with khoa_thong_ke:
                gia_lap_loi_500 = not gia_lap_loi_500
                trang_thai = gia_lap_loi_500
            self._gui_json(200, {"error_mode": trang_thai})
            return

        if duong_dan == "/_stress":
            da_chay = kich_hoat_tai_cpu(8)
            thong_bao = (
                "Đã kích hoạt tải CPU trong 8 giây — quan sát biểu đồ trên Dashboard."
                if da_chay
                else "Tác vụ tải CPU đang chạy, vui lòng chờ kết thúc."
            )
            self._gui_json(200, {"started": da_chay, "message": thong_bao})
            return

        self._gui_json(404, {"error": "not found"})

    def log_message(self, fmt, *args):
        # Không in log của endpoint kiểm tra sức khỏe /_status để cửa sổ log gọn
        if "/_status" not in (args[0] if args else ""):
            super().log_message(fmt, *args)


if __name__ == "__main__":
    multiprocessing.freeze_support()
    may_chu = ThreadingHTTPServer((HOST, PORT), XuLyWeb)
    print(f"Web Server đang chạy tại http://localhost:{PORT}")
    try:
        may_chu.serve_forever()
    except KeyboardInterrupt:
        print("Đã dừng Web Server")
