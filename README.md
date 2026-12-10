# Hệ thống giám sát đa kênh — WebSocket & Webhook

Giám sát CPU, RAM, ổ đĩa của nhiều máy theo thời gian thực và gửi cảnh báo đồng thời qua **Dashboard, Zalo và Gmail**.

## Kiến trúc

```
Agent (mỗi máy) ──WebSocket──► Hub ──WebSocket──► Dashboard (trình duyệt)
                                │
                                └──HTTP (Webhook/API)──► Zalo Bot, Gmail
```

- **Agent**: đo CPU, RAM, ổ đĩa mỗi 2 giây, tự kết nối lại khi mất kết nối.
- **Hub**: nhận số liệu, đánh giá ngưỡng, phát cảnh báo; chỉ báo khi trạng thái thay đổi, tự gửi lại khi kênh lỗi tạm thời.
- **Dashboard**: hiển thị realtime, biểu đồ và danh sách cảnh báo.

**Luật cảnh báo:** CPU > 80%, RAM > 90%, ổ đĩa > 90% trong 3 lần đo liên tiếp; mất kết nối khi quá 15 giây không có số liệu.

## Cấu trúc thư mục

```
monitoring-system/
├── docker-compose.yml
├── agent/       # thu thập số liệu
├── hub/         # server trung tâm, kênh Zalo/Email, công cụ kiểm thử
└── dashboard/   # giao diện web
```

## Cài đặt và chạy

**1. Cấu hình kênh thông báo**
```bash
cd monitoring-system/hub
cp .env.example .env      # điền ZALO_BOT_TOKEN, ZALO_CHAT_ID, GMAIL_USER, GMAIL_APP_PASSWORD, EMAIL_TO
```

**2. Khởi động Hub và Dashboard** 
```bash
cd monitoring-system
docker compose up --build
```
Dashboard: http://localhost:8080

**3. Chạy agent trên máy cần giám sát** 
```bash
cd monitoring-system/agent
pip install -r requirements.txt
python agent.py
```
Giám sát máy khác: đặt biến môi trường `HUB_URL=ws://<IP máy chạy Hub>:8765/agent` và `AGENT_ID=<tên máy>`.

## Công cụ kiểm thử (`monitoring-system/hub/`)

| Lệnh | Mục đích |
|---|---|
| `python test_qua_tai.py` | Giả lập máy quá tải CPU để kiểm tra cảnh báo |
| `python test_send.py` | Kiểm tra phân biệt nhiều agent và bỏ qua dữ liệu lỗi |
| `python thu_retry.py` | Kiểm tra cơ chế gửi lại khi kênh lỗi |
| `python thu_gui_zalo.py` / `thu_gui_email.py` | Gửi tin thử qua từng kênh |
| `python lay_chat_id.py` | Lấy `ZALO_CHAT_ID` cho bot Zalo |

## Công nghệ

Python (asyncio, websockets, psutil) · HTML/JavaScript · Docker Compose · Zalo Bot API · Gmail SMTP
