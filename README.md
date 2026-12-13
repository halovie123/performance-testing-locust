# Performance Testing — OWASP Juice Shop (Locust)

Load test API của [OWASP Juice Shop](https://owasp.org/www-project-juice-shop/) chạy trên máy
cá nhân, viết bằng Locust (Python). Mục tiêu là xem thời gian phản hồi và thông lượng thay đổi
thế nào khi tăng từ 10 lên 50 và 100 người dùng đồng thời.

**Kết quả chính (13/12/2026):** 0% lỗi ở cả ba mức tải. p95 tăng từ 59 ms (10 users) lên
240 ms (50 users) và 810 ms (100 users).

> Chỉ load test trên ứng dụng chạy trên máy của bạn hoặc hệ thống bạn được phép kiểm thử.

## Môi trường

| Thành phần | Chi tiết |
|---|---|
| Ứng dụng | OWASP Juice Shop 20.5.0, chạy trực tiếp bằng Node.js 22.19.0 |
| Công cụ | Locust 2.48.0, Python 3.12.3 |
| Hệ điều hành | Windows 11 Home |
| CPU | AMD Ryzen AI 7 350 (16 luồng) |
| RAM | 32 GB |

Locust và Juice Shop chạy trên cùng một máy.

## Kịch bản tải

Mỗi người dùng ảo lặp lại hai thao tác, nghỉ ngẫu nhiên 1–3 giây giữa các lần (think time):

| Thao tác | Request | Tỷ trọng |
|---|---|---|
| Xem danh sách sản phẩm | `GET /api/Products` | 3 |
| Tìm kiếm sản phẩm | `GET /rest/products/search?q=apple` | 1 |

Mỗi mức tải chạy 3 phút, thêm 5 users mỗi giây. Tùy chọn `--reset-stats` xóa số liệu của
giai đoạn tăng tải, nên kết quả chỉ tính khi đã đủ số users.

## Kết quả

| Users | Số request | RPS | Median | p95 | p99 | Tỷ lệ lỗi |
|---:|---:|---:|---:|---:|---:|---:|
| 10 | 880 | 4.95 | 27 ms | 59 ms | 94 ms | 0% |
| 50 | 4066 | 23.95 | 69 ms | 240 ms | 320 ms | 0% |
| 100 | 6759 | 42.25 | 320 ms | 810 ms | 1100 ms | 0% |

p95 theo endpoint:

| Endpoint | 10 users | 50 users | 100 users |
|---|---:|---:|---:|
| `/api/Products` | 62 ms | 250 ms | 860 ms |
| `/rest/products/search` | 26 ms | 120 ms | 440 ms |

CPU đọc thủ công trong Task Manager (giá trị gần đúng, tính trên toàn bộ CPU):

| Tiến trình | 10 users | 50 users | 100 users |
|---|---:|---:|---:|
| `node.exe` (Juice Shop) | 2% | 7% | 9% |
| `python.exe` (Locust) | 1% | 1% | 5% |

Biểu đồ ở mức 100 users:

![Biểu đồ RPS, thời gian phản hồi và số users ở mức 100 users](images/load_100users_charts.png)

Dữ liệu gốc (CSV và báo cáo HTML) nằm trong thư mục [reports](reports).

## Phân tích

- **Hiệu năng bắt đầu suy giảm giữa mức 50 và 100 users.** Số users tăng 2 lần nhưng RPS chỉ
  tăng khoảng 1.8 lần, trong khi p95 tăng khoảng 3.4 lần.
- **RPS ổn định nhưng thời gian phản hồi không đều.** Ở 100 users, RPS giữ quanh 40–45, còn p95
  dao động khoảng 490–1100 ms. Chưa xác định được nguyên nhân của các đỉnh này.
- **`/api/Products` chậm hơn tìm kiếm ở mọi mức tải.** Endpoint này trả về khoảng 26 KB mỗi
  lần, so với khoảng 1.6 KB của tìm kiếm. Kích thước dữ liệu có thể là một nguyên nhân.
- **Giả thuyết về điểm nghẽn:** trên CPU 16 luồng, một luồng chạy hết công suất chiếm khoảng
  6.25% tổng CPU. Node.js chạy JavaScript chủ yếu trên một luồng, nên mức 7–9% gợi ý luồng
  chính có thể đã gần đầy. Cần profiling để xác nhận.

## Giới hạn

- Locust và ứng dụng dùng chung CPU, nên công cụ đo có thể ảnh hưởng đến kết quả.
- Mỗi mức tải mới đo một lần, trong 3 phút.
- Chưa tìm được điểm gãy của hệ thống, vì mức 100 users vẫn chưa có lỗi.
- Kịch bản chỉ gồm hai request đọc dữ liệu, chưa có đăng nhập, giỏ hàng hay thanh toán.
- Kết quả không đại diện cho môi trường production.

## Cách chạy

Yêu cầu: Python 3.12, Node.js 22. Các lệnh dưới đây dùng cho CMD trên Windows.

**1. Chạy Juice Shop (terminal 1)**

Tải bản đóng gói cho Node.js 22 trên Windows từ trang
[Releases của Juice Shop](https://github.com/juice-shop/juice-shop/releases), giải nén, rồi
chạy trong thư mục vừa giải nén:

```bat
npm start
```

Mở <http://localhost:3000> để kiểm tra, và giữ cửa sổ này mở trong lúc đo. Juice Shop cố ý
chứa lỗ hổng bảo mật, nên chỉ chạy trên mạng tin cậy và tắt khi dùng xong.

**2. Cài đặt Locust (terminal 2, trong thư mục project)**

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

**3. Chạy load test**

```bat
locust --host http://localhost:3000 --headless -u 10 -r 5 -t 3m --reset-stats --only-summary --html reports/load_10users.html --csv reports/load_10users
```

Lặp lại với 50 và 100 users: đổi giá trị `-u` và tên file báo cáo. Chạy lại với tên file cũ
sẽ ghi đè kết quả trước đó.

## Cấu trúc thư mục

```
performance-testing-locust/
├── locustfile.py        # kịch bản người dùng ảo
├── requirements.txt
├── images/              # ảnh biểu đồ dùng trong README
└── reports/             # báo cáo HTML và CSV của ba mức tải
```

## Hướng phát triển

- Đo lặp lại mỗi mức ít nhất 3 lần để kiểm tra độ ổn định.
- Chạy Locust trên một máy khác để tách tải khỏi ứng dụng.
- Tăng tải trên 100 users để tìm điểm gãy.
- Thêm luồng đăng nhập và giỏ hàng.
