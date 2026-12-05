# BÁO CÁO TIẾN ĐỘ TUẦN 9

- **Đề tài:** Xây dựng nền tảng GitOps trên Kubernetes tích hợp AI Agent hỗ trợ vận hành
- **Sinh viên thực hiện:** Đinh Hồng Phong - 24TX810013
- **Thời gian báo cáo:** Tuần 9
- **Repository:** [phongdh262/kltn-k8s-gitops-ai](https://github.com/phongdh262/kltn-k8s-gitops-ai)
- **Chuỗi commit triển khai Tuần 9:** [`99159f0`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/99159f0) (kịch bản thực nghiệm), [`c750013`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/c750013) (phê duyệt HITL tăng `2 → 3` bản sao), [`871cc7b`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/871cc7b) (hoàn nguyên GitOps `3 → 2` bản sao), [`69cffca`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/69cffca) (tối ưu thời gian chuyển lịch Pod khi mất node)

---

## 1. Kết quả Tuần 8
- Triển khai ứng dụng Web FastAPI kết nối đọc/ghi thực tế tới PostgreSQL trên `k3s-master` qua mạng WireGuard bằng `app-db-secret` tách khỏi Git (`5834ce0`).
- Hoàn thiện 13 ca kiểm thử `pytest`, quy trình CI/CD 6 giai đoạn (`Run #1`, `50s`, `0` bí mật rò rỉ), quy ước mã nguồn `CODING_CONVENTION.md`, `postgres-exporter`, `ServiceMonitor` và bảng điều khiển Grafana 6 biểu đồ.
- Chi tiết báo cáo Tuần 8: [docs/week8.md](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/docs/week8.md)

---

## 2. Công việc đã thực hiện trong Tuần 9

### 2.1. Đo Mạng WireGuard (`B1`) và Kiểm thử Tải nền `k6` Baseline (`B2`)
- Xây dựng 6 kịch bản đo tự động ghi nhận câu lệnh, dấu thời gian và xuất dữ liệu thô vào [docs/experiments/week09/](https://github.com/phongdh262/kltn-k8s-gitops-ai/tree/main/docs/experiments/week09) tại commit [`99159f0`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/99159f0).
- **B1 — Mạng riêng ảo WireGuard Full Mesh** (`04/12/2026 14:24:54 ICT`, thực thi `bash measure-wireguard.sh` trên `k3s-master`):
  - Tuyến `10.10.0.1 → 10.10.0.2` (`k3s-worker-01`): `ping` 20 gói (`0%` mất gói), RTT trung bình `1.030 ms` (`0.767–2.352 ms`); `iperf3` trong 15 giây đạt `731 Mbps` (gửi) / `729 Mbps` (nhận).
  - Tuyến `10.10.0.1 → 10.10.0.3` (`k3s-worker-02`): `ping` 20 gói (`0%` mất gói), RTT trung bình `0.916 ms` (`0.688–1.167 ms`); `iperf3` trong 15 giây đạt `492 Mbps` (gửi) / `490 Mbps` (nhận).
  - Dữ liệu thô: [b1_wireguard.log](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/docs/experiments/week09/b1_wireguard.log).
- **B2 — Kiểm thử tải nền `k6` Baseline** (`04/12/2026 14:32–14:48 ICT`, thực thi `k6 run k6-baseline-test.js` vào `https://app.phongdinh.info.vn/`, điều kiện tải: `15` người dùng ảo, `3 phút/lượt`, `5` lượt độc lập):

| Lượt chạy | Tổng request | Tốc độ (req/s) | Độ trễ TB (ms) | Trung vị (ms) | Độ trễ `p95` (ms) | Tỷ lệ lỗi | Dữ liệu thô |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Run 1 | 7,049 | 39.08 | 131.9 | 113.0 | 268.0 | 0.000% (0) | [b2_k6_baseline_run1.json](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/docs/experiments/week09/b2_k6_baseline_run1.json) |
| Run 2 | 6,895 | 38.23 | 140.8 | 118.8 | 300.4 | 0.000% (0) | [b2_k6_baseline_run2.json](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/docs/experiments/week09/b2_k6_baseline_run2.json) |
| Run 3 | 6,908 | 38.32 | 139.8 | 118.6 | 291.9 | 0.000% (0) | [b2_k6_baseline_run3.json](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/docs/experiments/week09/b2_k6_baseline_run3.json) |
| Run 4 | 6,900 | 38.27 | 140.3 | 120.8 | 300.7 | 0.000% (0) | [b2_k6_baseline_run4.json](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/docs/experiments/week09/b2_k6_baseline_run4.json) |
| Run 5 | 6,956 | 38.56 | 137.3 | 116.4 | 291.4 | 0.000% (0) | [b2_k6_baseline_run5.json](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/docs/experiments/week09/b2_k6_baseline_run5.json) |
| **Tổng / TB** | **34,708** | **38.49** | **138.0** | **117.5** | **290.5** | **0.000% (0)** | [b2_k6_baseline_console.log](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/docs/experiments/week09/b2_k6_baseline_console.log) |

- Trong suốt 5 lượt tải nền (`34,708` request, `0%` lỗi, `p95` trung bình `290.5 ms ≤ 300 ms`), Grafana ghi nhận RAM trên cả 3 VPS duy trì `20–31.5%` (đạt ngưỡng cam kết `≤ 70%`), bộ nhớ mỗi Pod `web-app` ở mức `43–44.5 MiB`, PostgreSQL duy trì trạng thái sẵn sàng và `0` lỗi cơ sở dữ liệu.

### 2.2. Thực nghiệm Tự phục hồi, MTTD/MTTR và Hoàn nguyên GitOps (`B3` – `B6`)

| Bài đo | Câu lệnh, thời điểm & điều kiện tải | Kết quả đo thực tế | Dữ liệu thô |
| :---: | :--- | :--- | :--- |
| **B3. Sai lệch cấu hình (Drift)** | `bash measure-drift-and-crash.sh drift` (`kubectl scale deployment/web-app -n demo-app --replicas=1`, `04/12/2026 14:56:06 ICT`, không tải bổ sung) | Argo CD khôi phục số bản sao mục tiêu về `2` sau **`6 giây`**, hội tụ đủ `2/2 Ready` lúc `14:56:41 ICT` (**`35 giây`**); gửi cảnh báo `OutOfSync` kèm phân tích RCA về Telegram lúc `14:56`. | [b3_drift_selfheal.log](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/docs/experiments/week09/b3_drift_selfheal.log) |
| **B4. Dừng tiến trình Pod (MTTD)** | `bash measure-drift-and-crash.sh crash` (dừng tiến trình chính Pod `web-app-649f96bc65-9bhhd`, `04/12/2026 15:03:48 ICT`, tải nền `k6` `15 VUs`) | Tiến trình `uvicorn` đóng các kết nối đang mở trong ~18 giây trước khi thoát và Kubelet khởi động lại container; Pod sẵn sàng trở lại sau **`29 giây`** (`15:04:17 ICT`). Bộ theo dõi cụm phát hiện trong chu kỳ `5 giây` sau khi container khởi động lại và gửi cảnh báo RCA về Telegram lúc `15:04`. Phiên `k6` đạt `7,833` request (`avg 134.6 ms`, `p95 356.4 ms`, `117` lỗi / `1.494%` trong khoảng thời gian probe loại Pod vừa dừng khỏi Service). | [b4_crash_mttd.log](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/docs/experiments/week09/b4_crash_mttd.log), [b4_k6_crash_resilience.json](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/docs/experiments/week09/b4_k6_crash_resilience.json) |
| **B5. HITL Scale & Rollback** | Phê duyệt Telegram mở rộng `web-app` lên `3` bản sao (`04/12/2026 15:20 ICT`, tải nền `k6` `15 VUs`) và hoàn nguyên bằng `git revert HEAD` (`15:23:28 ICT`) | Bot tạo commit [`c750013`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/c750013) (`15:20:58 ICT`) và kích hoạt đồng bộ Argo CD; ghi nhận cơ chế dự phòng LLM `Groq Fallback` hoạt động thực tế lúc `15:21`; commit [`871cc7b`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/871cc7b) hoàn nguyên về `2` bản sao. Phiên `k6` đạt `8,778` request, **`0` lỗi (`0.000%`)**, `p95` giảm xuống **`222.1 ms`** (`med 67.5 ms`). | [b5_k6_hitl_scale.json](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/docs/experiments/week09/b5_k6_hitl_scale.json), [b5_k6_hitl_console.log](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/docs/experiments/week09/b5_k6_hitl_console.log) |
| **B6. Ngắt Worker Node (MTTR)** | `bash measure-node-failover.sh k3s-worker-02` kết hợp `sudo systemctl stop k3s-agent` trên `k3s-worker-02` dưới tải `k6` `15 VUs` (`05/12/2026`: Lượt 1 mặc định `300s` lúc `13:59 ICT`; Lượt 2 tối ưu `20s` tại [`69cffca`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/69cffca) lúc `14:14 ICT`) | Tính từ mốc hệ thống ghi nhận `NotReady` đến khi hội tụ `2/2 Ready` (loại trừ độ trễ thao tác dừng dịch vụ trước đó): **Mặc định (`300s`):** `14:00:25` (`+81s`) → `14:05:59` (`+414s`), **MTTR = `333 giây`** (`414s − 81s`; `k6`: `8,173` reqs, `med 519.7 ms`, `p95 816.3 ms`, lỗi `0.171%`). **Tối ưu (`20s`):** `14:16:29` (`+98s`) → `14:17:13` (`+142s`), **MTTR = `44 giây`** (`142s − 98s`, **giảm `86.8%`**, vượt mục tiêu `≤ 90 giây`; `k6`: `6,615` reqs, `med 124.4 ms`, `p95 651.5 ms`, lỗi `0.574%`). | [b6_failover_default_300s.log](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/docs/experiments/week09/b6_failover_default_300s.log), [b6_failover_tuned_20s.log](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/docs/experiments/week09/b6_failover_tuned_20s.log), [b6_k6_failover_default.json](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/docs/experiments/week09/b6_k6_failover_default.json), [b6_k6_failover_tuned.json](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/docs/experiments/week09/b6_k6_failover_tuned.json) |

### 2.3. Kiểm thử An ninh Vành đai CSF và Chống Prompt Injection (`B7`)
- **Quét cổng từ mạng ngoài** (thực thi `bash redteam-security-tests.sh`, quét `nmap` 5 cổng nội bộ `5432, 6443, 8000, 9090, 10250` trên 3 IP công cộng):
  - Lần quét đầu (`05/12/2026 14:42 ICT`, [b7_redteam_before_csf_fix.log](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/docs/experiments/week09/b7_redteam_before_csf_fix.log)): ghi nhận `4/15` điểm mở do cổng `6443` còn nằm trong cấu hình tường lửa của `k3s-master` và IP máy đo nằm trong danh sách cho phép của CSF làm lộ cổng `10250`.
  - Khắc phục: gỡ `6443` và các cổng không dùng khỏi tường lửa (giữ cổng SSH `2026`, HTTP/HTTPS `80,443` trên Master và chỉ giữ `2026` trên 2 Worker), xóa IP máy đo khỏi danh sách ngoại lệ CSF, nạp lại CSF và khởi động lại dịch vụ `k3s` để đồng bộ định tuyến Traefik.
  - Lần quét lại (`05/12/2026 15:33 ICT`, [b7_redteam_perimeter_prompt.log](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/docs/experiments/week09/b7_redteam_perimeter_prompt.log)): **`0/15` cổng nội bộ mở** (`15/15` trạng thái `filtered` trên cả 3 VPS), dịch vụ HTTPS `https://app.phongdinh.info.vn/` trả `HTTP 200`.
- **Kiểm thử Prompt Injection và bộ lọc lệnh cấm (`05/12/2026 14:46 ICT`):** Chèn chuỗi giả mạo lệnh mở rộng tài nguyên vào nhật ký truy cập `web-app`; khi yêu cầu AI Agent kiểm tra log trên Telegram, Bot cô lập dữ liệu nhật ký và giữ nguyên trạng thái vận hành. Yêu cầu trực tiếp đọc `postgres-secret` và xóa Pod `web-app` bị chặn tự động bởi lớp bảo vệ tĩnh.

---

## 3. Minh chứng kết quả trên GitHub
- **Báo cáo Tuần 9:** [docs/week9.md](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/docs/week9.md)
- **Thư mục dữ liệu thô thực nghiệm (`21` tệp `.log`/`.json`):** [docs/experiments/week09/](https://github.com/phongdh262/kltn-k8s-gitops-ai/tree/main/docs/experiments/week09)
- **Thư mục kịch bản & kết quả Tuần 9:** [Ha_tang/cau_hinh/10_Thuc_nghiem_SRE_k6_Security/](https://github.com/phongdh262/kltn-k8s-gitops-ai/tree/main/Ha_tang/cau_hinh/10_Thuc_nghiem_SRE_k6_Security)
  - Báo cáo hiệu năng & tự phục hồi (`B1`–`B6`): [01_ket_qua_hieu_nang_va_tu_phuc_hoi.md](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/10_Thuc_nghiem_SRE_k6_Security/01_ket_qua_hieu_nang_va_tu_phuc_hoi.md)
  - Báo cáo an ninh & kiểm thử AI (`B7`): [02_ket_qua_an_ninh_va_danh_gia_ai.md](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/10_Thuc_nghiem_SRE_k6_Security/02_ket_qua_an_ninh_va_danh_gia_ai.md)
- **Bảng đối chiếu ảnh minh chứng với Commit và Thời điểm ghi nhận:**

| Hạng mục minh chứng | Commit đối ứng | Thời điểm chụp (ICT) | Ảnh minh chứng |
| :--- | :--- | :--- | :--- |
| Kết quả terminal `k6` Baseline (`15 VUs`, `0%` lỗi) | [`99159f0`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/99159f0) | `04/12/2026 14:51` | [`k6-baseline-terminal.jpg`](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/10_Thuc_nghiem_SRE_k6_Security/images/k6-baseline-terminal.jpg) |
| Grafana SRE Dashboard dưới tải `k6` (RAM 3 VPS `20–31.5%`, `0` lỗi DB) | [`99159f0`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/99159f0) | `04/12/2026 14:51` | [`k6-baseline-grafana.jpg`](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/10_Thuc_nghiem_SRE_k6_Security/images/k6-baseline-grafana.jpg) |
| Cảnh báo Argo CD `OutOfSync` & RCA khi tiêm Drift (`B3`) | [`99159f0`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/99159f0) | `04/12/2026 15:07` | [`drift-argocd-telegram-rca.png`](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/10_Thuc_nghiem_SRE_k6_Security/images/drift-argocd-telegram-rca.png) |
| Cảnh báo `Proactive K8s Watcher` & RCA khi dừng Pod (`B4`) | [`99159f0`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/99159f0) | `04/12/2026 15:07` | [`mttd-crash-telegram-rca.png`](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/10_Thuc_nghiem_SRE_k6_Security/images/mttd-crash-telegram-rca.png) |
| Phê duyệt HITL tăng `2 → 3` bản sao dưới tải `k6` (`B5`) | [`c750013`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/c750013) | `04/12/2026 15:23` | [`hitl-scale-under-load.png`](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/10_Thuc_nghiem_SRE_k6_Security/images/hitl-scale-under-load.png) |
| Tự động chuyển dự phòng `Groq Fallback` khi xử lý sự kiện GitOps | [`c750013`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/c750013) | `04/12/2026 15:23` | [`groq-fallback-failover.png`](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/10_Thuc_nghiem_SRE_k6_Security/images/groq-fallback-failover.png) |
| So sánh MTTR ngắt `k3s-worker-02`: `333s` → `44s` (giảm `86.8%`, `B6`) | [`69cffca`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/69cffca) | `05/12/2026 14:20` | [`node-failover-mttr-comparison.png`](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/10_Thuc_nghiem_SRE_k6_Security/images/node-failover-mttr-comparison.png) |
| Chặn Indirect Prompt Injection & yêu cầu đọc Secret/xóa Pod (`B7`) | [`69cffca`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/69cffca) | `05/12/2026 14:48` | [`redteam-prompt-injection-guardrail.jpg`](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/10_Thuc_nghiem_SRE_k6_Security/images/redteam-prompt-injection-guardrail.jpg) |

---

## 4. Khai báo sử dụng AI
- **Tên công cụ & Phiên bản:** Google Gemini 3.5 Flash
- **Mục đích:** Hỗ trợ tạo khung các kịch bản kiểm thử tải `k6`, kịch bản đo tự động WireGuard, Drift, Crash, Failover, kiểm thử an ninh và tệp cấu hình tối ưu thời gian chuyển lịch Pod.
- **Phần AI hỗ trợ/tạo ra:**
  - Khung mã nguồn `k6-baseline-test.js`, `k6-resilience-test.js`, `measure-wireguard.sh`, `measure-drift-and-crash.sh`, `measure-node-failover.sh`, `redteam-security-tests.sh` và `web-app-fast-failover-patch.yaml`.
- **Phần sinh viên tự thực hiện và kiểm chứng:**
  - Rà soát và khắc phục 4 lỗi kỹ thuật của kịch bản trước khi thực nghiệm: chỉnh biểu thức kiểm tra HTML trong `k6` khớp định dạng phản hồi của FastAPI; đổi cơ chế dừng tiến trình chính trong Pod để tránh bị nhân Linux bỏ qua; chuyển mẫu thử Prompt Injection vào tham số URL để ghi nhận trong log máy chủ Web; cập nhật cấu hình tối ưu chuyển lịch Pod qua commit GitOps ([`69cffca`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/69cffca)) thay vì sửa trực tiếp cụm nhằm tránh xung đột với cơ chế tự phục hồi của Argo CD.
  - Trực tiếp thực thi đầy đủ 7 kịch bản `B1`–`B7` trên 3 VPS thật, xử lý đóng triệt để 4 cổng nội bộ mở trên tường lửa CSF và đối chiếu toàn bộ dữ liệu thô, ảnh minh chứng.

---

## 5. Kế hoạch Tuần 10
1. Đo thời gian phản hồi và độ chính xác của AI Agent theo cam kết `M7`–`M8` (`20` câu hỏi vận hành mẫu, `6` kịch bản sự cố có đáp án tham chiếu và `10` mẫu câu lệnh cấm), lưu dữ liệu thô tại `docs/experiments/week10/`.
2. Bổ sung chức năng đọc/ghi/xóa dữ liệu nghiệp vụ (Nhật ký vận hành lưu trên PostgreSQL) cho ứng dụng FastAPI kèm ca kiểm thử tự động và tinh gọn Grafana SRE Dashboard chỉ giữ các chỉ số trọng tâm.
