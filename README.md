# Hệ thống giám sát đa kênh — WebSocket & Webhook

Giám sát CPU, RAM, ổ đĩa và **dịch vụ Web Server** theo thời gian thực; gửi cảnh báo đồng thời qua **Dashboard, Zalo và Gmail**.

## Kiến trúc

```
[Máy được giám sát]
  ├── Web Server (:8000) ◄──HTTP── Agent ──WebSocket──► Hub ──WebSocket──► Dashboard (:8080)
  └── CPU / RAM / Ổ đĩa  ◄─────────┘                     │
                                                         └──HTTP / SMTP──► Zalo Bot, Gmail
```

- **Web Server**: dịch vụ web chạy trên cổng `8000`, cung cấp các trang dịch vụ thực tế và thống kê lưu lượng truy cập.
- **Agent**: đo CPU, RAM, ổ đĩa và kiểm tra phản hồi HTTP / lượt truy cập của Web Server mỗi 2 giây; tự kết nối lại khi mất kết nối.
- **Hub**: nhận số liệu, đánh giá ngưỡng và trạng thái dịch vụ Web; chỉ báo khi trạng thái thay đổi (`FIRING` / `RESOLVED`), tự gửi lại khi kênh lỗi tạm thời.
- **Dashboard**: hiển thị realtime tài nguyên, trạng thái & lưu lượng truy cập Web Server, biểu đồ 2 phút gần nhất và danh sách cảnh báo.

**Luật cảnh báo:**
- Tài nguyên: CPU > 80%, RAM > 90%, ổ đĩa > 90% trong 3 lần đo liên tiếp.
- Dịch vụ Web: ngừng phản hồi hoặc trả lỗi HTTP 5xx trong 3 lần kiểm tra liên tiếp.
- Kết nối: quá 15 giây không nhận được số liệu từ Agent.

## Cấu trúc thư mục

```
monitoring-system/
├── docker-compose.yml
├── web-server/  # dịch vụ Web Server chạy trên cổng 8000
├── agent/       # thu thập tài nguyên máy và trạng thái Web Server
├── hub/         # server trung tâm, kênh Zalo/Email, công cụ kiểm thử
└── dashboard/   # giao diện web giám sát realtime
```

## Cài đặt và chạy

**1. Cấu hình kênh thông báo**
```bash
cd monitoring-system/hub
cp .env.example .env      # điền ZALO_BOT_TOKEN, ZALO_CHAT_ID, GMAIL_USER, GMAIL_APP_PASSWORD, EMAIL_TO
```

**2. Khởi động Hub, Dashboard và Web Server**
```bash
cd monitoring-system
docker compose up --build
```
- Dashboard giám sát: http://localhost:8080
- Dịch vụ Web Server: http://localhost:8000

**3. Chạy Agent trên máy cần giám sát**
```bash
cd monitoring-system/agent
pip install -r requirements.txt
python agent.py
```
- Mặc định Agent giám sát tài nguyên máy và Web Server tại `http://localhost:8000` (đặt `WEB_URL=none` nếu máy không chạy Web Server).
- Giám sát máy khác: đặt `HUB_URL=ws://<IP máy chạy Hub>:8765/agent` và `AGENT_ID=<tên máy>`.

## Công cụ kiểm thử (`monitoring-system/hub/`)

| Lệnh / Thao tác | Mục đích |
|---|---|
| Mở `http://localhost:8000` | Truy cập các trang web, tạo lưu lượng hoặc giả lập lỗi HTTP 500 / tải CPU để xem Dashboard cập nhật tức thời |
| `docker compose stop web-server` | Thử nghiệm kịch bản Web Server ngừng hoạt động (cảnh báo lỗi dịch vụ Web) |
| `python test_qua_tai.py` | Giả lập máy quá tải CPU để kiểm tra cảnh báo |
| `python test_send.py` | Kiểm tra phân biệt nhiều agent và bỏ qua dữ liệu lỗi |
| `python thu_retry.py` | Kiểm tra cơ chế gửi lại khi kênh lỗi |
| `python thu_gui_zalo.py` / `python thu_gui_email.py` | Gửi tin thử qua từng kênh |
| `python lay_chat_id.py` | Lấy `ZALO_CHAT_ID` cho bot Zalo |

## Công nghệ

Python (asyncio, websockets, psutil, http.server) · HTML/JavaScript · Docker Compose · Zalo Bot API · Gmail SMTP
