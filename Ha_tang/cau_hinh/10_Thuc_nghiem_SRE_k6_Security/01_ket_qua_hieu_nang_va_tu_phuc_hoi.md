# KẾT QUẢ THỰC NGHIỆM HIỆU NĂNG, TỰ PHỤC HỒI VÀ TỐI ƯU MTTR (`B1` – `B6`)

- **Thời gian thực nghiệm:** `04/12/2026 – 05/12/2026`
- **Các commit đối ứng:** `99159f0`, `c750013`, `871cc7b`, `69cffca`
- **Dữ liệu thô:** `docs/experiments/week09/` (`b1` – `b6`)

---

## 1. Băng thông và Độ trễ Mạng WireGuard Full Mesh (`B1`)

Lệnh thực thi trên `k3s-master` (`04/12/2026 14:24:54 ICT`): `bash measure-wireguard.sh`.

| Tuyến kết nối (`wg0`) | Gói `ping` (mất gói) | RTT min / avg / max (ms) | Băng thông `iperf3` 15s (sender / receiver) | Dữ liệu thô |
| :--- | :---: | :---: | :---: | :--- |
| `10.10.0.1` → `10.10.0.2` (`k3s-worker-01`) | 20/20 (`0%`) | `0.767 / 1.030 / 2.352` | `731 / 729 Mbps` (`1.28 GB`) | `b1_wireguard.log` |
| `10.10.0.1` → `10.10.0.3` (`k3s-worker-02`) | 20/20 (`0%`) | `0.688 / 0.916 / 1.167` | `492 / 490 Mbps` (`879 MB`) | `b1_wireguard.log` |

---

## 2. Kiểm thử Tải nền `k6` Baseline (`B2`)

Điều kiện tải: `15 VUs`, `3 phút/lượt`, `5` lượt độc lập vào `https://app.phongdinh.info.vn/` (`04/12/2026 14:32–14:48 ICT`).

| Lượt | Tổng request | Tốc độ (req/s) | Độ trễ TB (ms) | Trung vị (ms) | `p95` (ms) | Lỗi HTTP |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Run 1 | 7,049 | 39.08 | 131.9 | 113.0 | 268.0 | 0 (`0.000%`) |
| Run 2 | 6,895 | 38.23 | 140.8 | 118.8 | 300.4 | 0 (`0.000%`) |
| Run 3 | 6,908 | 38.32 | 139.8 | 118.6 | 291.9 | 0 (`0.000%`) |
| Run 4 | 6,900 | 38.27 | 140.3 | 120.8 | 300.7 | 0 (`0.000%`) |
| Run 5 | 6,956 | 38.56 | 137.3 | 116.4 | 291.4 | 0 (`0.000%`) |
| **Tổng / TB** | **34,708** | **38.49** | **138.0** | **117.5** | **290.5** | **0 (`0.000%`)** |

Trong toàn bộ phiên tải nền, mức sử dụng RAM trên 3 VPS duy trì `20–31.5%` (`k3s-master` ~31%, `k3s-worker-01` ~21%, `k3s-worker-02` ~29%), bộ nhớ mỗi Pod `web-app` ở mức `43–44.5 MiB`, PostgreSQL duy trì trạng thái sẵn sàng và `0` lỗi truy vấn.

![Kết quả kiểm thử tải nền k6 Baseline](images/k6-baseline-terminal.jpg)

![Biểu đồ tài nguyên 3 VPS và PostgreSQL trên Grafana dưới tải k6](images/k6-baseline-grafana.jpg)

---

## 3. Tự phục hồi Sai lệch Cấu hình (`B3`) và Dừng Tiến trình Pod (`B4`)

- **Configuration Drift (`B3`, `04/12/2026 14:56:06 ICT`):** Thực thi `kubectl scale deployment/web-app -n demo-app --replicas=1` (trạng thái Git: `2`). Argo CD khôi phục số bản sao mục tiêu về `2` sau **`6 giây`**, hội tụ đủ `2/2 Ready` sau **`35 giây`** (`14:56:41 ICT`) và gửi thông báo `OutOfSync` về Telegram.
- **Container Crash (`B4`, `04/12/2026 15:03:48 ICT`, dưới tải `15 VUs`):** Dừng tiến trình chính của Pod `web-app-649f96bc65-9bhhd` trên `k3s-worker-01`. Tiến trình `uvicorn` đóng các kết nối đang mở trong ~18 giây trước khi thoát và Kubelet khởi động lại container; Pod sẵn sàng trở lại sau **`29 giây`** (`15:04:17 ICT`). Bộ theo dõi cụm phát hiện trong chu kỳ `5 giây` và gửi cảnh báo RCA về Telegram lúc `15:04`. Phiên `k6` ghi nhận `7,833` request (`avg 134.6 ms`, `med 98.3 ms`, `p95 356.4 ms`, `117` lỗi / `1.494%` trong khoảng thời gian probe loại Pod vừa dừng khỏi Service).

![Cảnh báo Argo CD OutOfSync và RCA trên Telegram](images/drift-argocd-telegram-rca.png)

![Cảnh báo Proactive K8s Watcher và RCA khi dừng Pod web-app](images/mttd-crash-telegram-rca.png)

---

## 4. Phê duyệt HITL dưới tải `k6` và Hoàn nguyên GitOps (`B5`)

- Dưới tải nền `15 VUs` (`04/12/2026 15:20 ICT`), quản trị viên yêu cầu tăng `web-app` lên `3` bản sao qua Telegram và xác nhận phê duyệt HITL. Bot tạo commit `c750013` (`15:20:58 ICT`) trên nhánh `main` và kích hoạt Argo CD Hard Refresh.
- Hoàn nguyên cấu hình về `2` bản sao qua `git revert` tại commit `871cc7b` (`15:23:28 ICT`).
- Phiên `k6` đạt `8,778` request (`39.85 req/s`), **`0` lỗi (`0.000%`)**, `avg 93.1 ms`, `med 67.5 ms`, `p95 222.1 ms` (mở rộng lên 3 bản sao giảm `p95` từ `290.5 ms` xuống `222.1 ms`).

![Phê duyệt HITL mở rộng 3 bản sao web-app dưới tải k6](images/hitl-scale-under-load.png)

---

## 5. So sánh MTTR khi Ngắt Worker Node `k3s-worker-02` (`B6`)

Điều kiện đo: dừng `k3s-agent` trên `k3s-worker-02` dưới tải nền `k6` `15 VUs` (`05/12/2026`). Thời gian phục hồi MTTR được tính từ mốc hệ thống ghi nhận `NotReady` đến khi hội tụ đủ `2/2 Ready` trên node còn sống (loại trừ khoảng thời gian thao tác trước khi dừng dịch vụ trên node):

| Cấu hình | Mốc `NotReady` | Mốc hội tụ `2/2 Ready` | MTTR sau `NotReady` | `k6` RPS / `med` / `p95` | Tỷ lệ lỗi HTTP |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Mặc định Kubernetes (`300s`)** | `14:00:25` (`+81s`) | `14:05:59` (`+414s`) | **`333 giây`** (`414s − 81s`) | `20.20` / `519.7 ms` / `816.3 ms` | `0.171%` (14/8,173) |
| **Tối ưu GitOps (`20s`, `69cffca`)** | `14:16:29` (`+98s`) | `14:17:13` (`+142s`) | **`44 giây`** (`142s − 98s`, **-86.8%**) | `30.06` / `124.4 ms` / `651.5 ms` | `0.574%` (38/6,615) |

![So sánh thời gian phục hồi MTTR khi ngắt k3s-worker-02 trước và sau tối ưu](images/node-failover-mttr-comparison.png)
