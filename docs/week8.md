# BÁO CÁO TIẾN ĐỘ TUẦN 8

- **Đề tài:** Xây dựng nền tảng GitOps trên Kubernetes tích hợp AI Agent hỗ trợ vận hành
- **Sinh viên thực hiện:** Đinh Hồng Phong - 24TX810013
- **Thời gian báo cáo:** Tuần 8
- **Repository:** [phongdh262/kltn-k8s-gitops-ai](https://github.com/phongdh262/kltn-k8s-gitops-ai)
- **Commit chính Tuần 8:** [5834ce0](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/5834ce0) (`feat(week8): add FastAPI PostgreSQL web-app, CI/CD, postgres-exporter and Grafana dashboard`)

---

## 1. Kết quả Tuần 7
- Hoàn thiện AI ChatOps Agent `v1.2` hỗ trợ phê duyệt Human-in-the-Loop (HITL), cập nhật manifest GitOps qua GitHub REST API (`ruamel.yaml`), phân quyền RBAC phạm vi hẹp (`05-hitl-scoped-roles.yaml`) và lưu vết kiểm toán `/audit`.
- Thiết lập bộ kiểm thử tự động 40 ca `pytest`, pipeline CI/CD 6 giai đoạn trên GitHub Actions (`.github/workflows/build-chatops-agent.yml`) và đăng ký `chatops-agent-gitops` trên Argo CD (`Synced & Healthy`).
- Chi tiết báo cáo Tuần 7: [docs/week7.md](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/docs/week7.md)

---

## 2. Công việc đã thực hiện trong Tuần 8

### 2.1. Ứng dụng Web FastAPI kết nối PostgreSQL qua WireGuard & Tách Secret
- **Ứng dụng Web FastAPI ([webapp_src/app/main.py](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/09_WebApp_PostgreSQL_Monitoring/webapp_src/app/main.py)):** Thay thế `nginxdemos/hello` bằng dịch vụ FastAPI đọc/ghi bảng `traffic_counter` trên PostgreSQL (`k3s-master`, `10.10.0.1:5432`) qua WireGuard (`wg0`), cung cấp 4 endpoint: `GET /` (tăng `total_hits`, hiển thị `Server name`, `Worker Node`, trạng thái DB, độ trễ truy vấn), `GET /healthz` (probe sức khỏe Pod), `GET /api/status` (JSON trạng thái DB) và `GET /metrics` (chỉ số Prometheus `kltn_webapp_*`).
- **Bảo mật kết nối & Tách Secret:** Không lưu mật khẩu mặc định trong mã nguồn (fail-closed khi thiếu `DB_PASSWORD`, trả HTTP `503` không lộ thông tin kết nối), mã hóa HTML đầu ra (`html.escape`) và tự khởi tạo lại bảng nếu DB sẵn sàng muộn hơn Pod. Secret `app-db-secret` được tạo trực tiếp trên cụm tại namespace `demo-app` từ `postgres-secret` (`database`); repo chỉ lưu tệp mẫu [app-db-secret-template.yaml](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/09_WebApp_PostgreSQL_Monitoring/configs/app-db-secret-template.yaml).
- **Container & Manifest GitOps:** Đóng gói [Dockerfile](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/09_WebApp_PostgreSQL_Monitoring/webapp_src/Dockerfile) Multi-stage (`uv`, `python:3.12-slim-bookworm`, non-root `UID 10001`, cổng `8080`) và cập nhật [web-app.yaml](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/05_ArgoCD_GitOps/manifests/web-app.yaml) (`replicas: 2` phân tán trên 2 Worker Node, khóa ghi hệ thống tệp container, nạp `app-db-secret`, Ingress HTTPS `app.phongdinh.info.vn`).

### 2.2. Kiểm thử Tự động 13 Ca (`Pytest`), Pipeline CI/CD 6 Giai đoạn & Quy ước Mã nguồn
- **13 ca kiểm thử tự động ([tests/test_webapp.py](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/09_WebApp_PostgreSQL_Monitoring/webapp_src/tests/test_webapp.py)):**

| Nhóm kiểm thử | Số ca | Hành vi được kiểm chứng |
| :--- | :---: | :--- |
| Cấu hình & Fail-closed DSN | 2 | Từ chối kết nối khi thiếu `DB_PASSWORD`; tạo chuỗi DSN đúng khi đủ biến môi trường. |
| Endpoint `/healthz` | 2 | Phản hồi HTTP `200`, báo đúng `db_configured` theo trạng thái cấu hình mật khẩu. |
| Endpoint `/` & HTML Escape | 4 | Tăng `total_hits` (`200`, `CONNECTED`); chặn chèn thẻ `<script>`; trả `503` khi thiếu mật khẩu hoặc lỗi DB mà không lộ bí mật. |
| Endpoint `/api/status` & `/metrics` | 3 | Trả JSON trạng thái DB (`200`/`503`); xuất đúng định dạng Prometheus `kltn_webapp_*`. |
| Khởi tạo & Phục hồi Schema | 2 | Khởi tạo bảng theo trạng thái DB và tự tạo lại bảng trên yêu cầu đầu tiên khi DB sẵn sàng. |

- **Pipeline CI/CD 6 giai đoạn ([.github/workflows/build-web-app.yml](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/.github/workflows/build-web-app.yml)):**

| Giai đoạn | Công cụ / Lệnh | Loại lỗi / Rủi ro bị chặn |
| :--- | :--- | :--- |
| **Stage 1/6 — Static Lint** | `ruff check app tests` | Lỗi cú pháp, import thừa và vi phạm chuẩn Python 3.12 (`E, F, I, B, UP`). |
| **Stage 2/6 — Unit/API Test & Coverage** | `pytest -v --cov=app.main --cov-fail-under=85` | Lỗi xử lý API, fail-closed, HTML escaping hoặc độ phủ dưới `85%`. |
| **Stage 3/6 — Vulnerability Scan** | `pip-audit --desc on` | Thư viện Python tồn tại lỗ hổng CVE đã công bố. |
| **Stage 4/6 — Secret Scan** | `gitleaks/gitleaks-action@v2` (`fetch-depth: 0`) | Rò rỉ mật khẩu, API key hoặc token trong lịch sử commit. |
| **Stage 5/6 — YAML & JSON Validation** | Python `yaml.safe_load_all` & `json.load` | Lỗi cú pháp manifest Kubernetes hoặc tệp JSON Grafana Dashboard. |
| **Stage 6/6 — Build & Push Image** | `docker/build-push-action@v6` | Đóng gói và phát hành image non-root lên `ghcr.io/phongdh262/kltn-web-app` (`latest`, `v1.0.0`, `sha-<short_sha>`). |

- Ban hành [CODING_CONVENTION.md](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/CODING_CONVENTION.md) quy định chuẩn mã nguồn Python (`ruff`), `Dockerfile`, Kubernetes YAML và tách Secret trên toàn repository.

### 2.3. Triển khai `postgres-exporter`, `ServiceMonitor` & Grafana SRE Dashboard
- Triển khai [postgres-exporter.yaml](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/09_WebApp_PostgreSQL_Monitoring/configs/postgres-exporter.yaml) trên `k3s-master` (`64Mi` RAM, cổng `9187`) xuất chỉ số `pg_up`, `pg_stat_database_numbackends` và [webapp-servicemonitor.yaml](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/09_WebApp_PostgreSQL_Monitoring/configs/webapp-servicemonitor.yaml) (nhãn `release: monitoring`, chu kỳ `15s`) thu thập `/metrics` của `web-app-service` về Prometheus (VPS 03).
- Nạp [kltn-sre-grafana-dashboard.json](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/09_WebApp_PostgreSQL_Monitoring/configs/kltn-sre-grafana-dashboard.json) gồm 6 biểu đồ: CPU/RAM 3 VPS (ngưỡng KPI `≤ 70%`), bộ nhớ Pod `demo-app`, PostgreSQL `pg_up` & Active Backends, `web-app` Request Rate & DB Errors, DB Latency & Pod Restarts.

---

## 3. Minh chứng kết quả trên GitHub
- **Báo cáo Tuần 8:** [docs/week8.md](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/docs/week8.md)
- **Thư mục triển khai Tuần 8:** [Ha_tang/cau_hinh/09_WebApp_PostgreSQL_Monitoring/](https://github.com/phongdh262/kltn-k8s-gitops-ai/tree/main/Ha_tang/cau_hinh/09_WebApp_PostgreSQL_Monitoring)
- **Mã nguồn FastAPI & Kiểm thử `Pytest`:** [Ha_tang/cau_hinh/09_WebApp_PostgreSQL_Monitoring/webapp_src/](https://github.com/phongdh262/kltn-k8s-gitops-ai/tree/main/Ha_tang/cau_hinh/09_WebApp_PostgreSQL_Monitoring/webapp_src)
- **Quy ước mã nguồn & Pipeline CI/CD:** [CODING_CONVENTION.md](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/CODING_CONVENTION.md), [.github/workflows/build-web-app.yml](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/.github/workflows/build-web-app.yml)
- **Tài liệu cấu hình và kiểm chứng triển khai:**
  - Triển khai FastAPI + `app-db-secret` & CI/CD: [01_webapp_postgres_setup.md](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/09_WebApp_PostgreSQL_Monitoring/01_webapp_postgres_setup.md)
  - Triển khai `postgres-exporter`, `ServiceMonitor` & Grafana Dashboard: [02_monitoring_dashboard_setup.md](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/09_WebApp_PostgreSQL_Monitoring/02_monitoring_dashboard_setup.md)
- **Bảng đối chiếu ảnh minh chứng với Run/Commit thực tế:**

| Hạng mục minh chứng | Run / Commit đối ứng | Thời điểm ghi nhận | Ảnh minh chứng |
| :--- | :--- | :--- | :--- |
| Pipeline CI/CD 6 giai đoạn `build-web-app.yml` & GHCR (`50s`, `No leaks detected`) | Run `#1` — [`5834ce0`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/5834ce0) | `26/11/2026 00:50 ICT` | [`github-actions-webapp-6stages.png`](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/09_WebApp_PostgreSQL_Monitoring/images/github-actions-webapp-6stages.png) |
| Trạng thái Pod `demo-app` (2 Worker: `k3s-worker-01`, `k3s-worker-02`) & `database` (`postgres` + `postgres-exporter` trên `k3s-master`) | Sau đồng bộ [`5834ce0`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/5834ce0) | `26/11/2026 01:00 ICT` | [`kubectl-pods-demo-database.png`](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/09_WebApp_PostgreSQL_Monitoring/images/kubectl-pods-demo-database.png) |
| Giao diện HTTPS `https://app.phongdinh.info.vn/` kết nối PostgreSQL (`CONNECTED`, cân bằng tải giữa `k3s-worker-01` & `k3s-worker-02`, độ trễ `32.97–36.56 ms`, `Total Persisted Visits: 3 → 4 → 5`) | Sau đồng bộ [`5834ce0`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/5834ce0) | `26/11/2026 00:56 ICT` | [`webapp-https-postgres-connected.png`](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/09_WebApp_PostgreSQL_Monitoring/images/webapp-https-postgres-connected.png) |
| Grafana SRE Dashboard 6 biểu đồ (`pg_up == 1`, `kltn_webapp_*`, CPU/RAM 3 VPS) | Sau áp dụng `postgres-exporter.yaml` & `webapp-servicemonitor.yaml` | `26/11/2026 01:02 ICT` | [`grafana-sre-dashboard-week8.png`](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/09_WebApp_PostgreSQL_Monitoring/images/grafana-sre-dashboard-week8.png) |

---

## 4. Khai báo sử dụng AI
- **Tên công cụ & Phiên bản:** Google Gemini, model 4 Hydrogen
- **Mục đích:** Hỗ trợ xây dựng khung mã nguồn FastAPI kết nối PostgreSQL, bộ kiểm thử tự động `pytest`, workflow GitHub Actions CI/CD 6 giai đoạn, cấu hình `postgres-exporter`/`ServiceMonitor`, tệp JSON Grafana Dashboard và tài liệu `CODING_CONVENTION.md`.
- **Phần AI hỗ trợ/tạo ra:**
  - Khung mã nguồn `webapp_src/app/main.py`, `tests/test_webapp.py`, `Dockerfile`, `pyproject.toml`; workflow `.github/workflows/build-web-app.yml`; manifest `postgres-exporter.yaml`, `webapp-servicemonitor.yaml`, `app-db-secret-template.yaml`, `kltn-sre-grafana-dashboard.json` và tài liệu mô tả cấu hình triển khai.
- **Phần sinh viên tự thực hiện và kiểm chứng:**
  - Đối chiếu nhãn Helm `release: monitoring` của `kube-prometheus-stack` với các `ServiceMonitor`, loại bỏ mật khẩu mặc định trong bản mẫu cũ và giữ nguyên tắc tách `app-db-secret` ngoài Git.
  - Rà soát và khắc phục 3 vấn đề kỹ thuật trước triển khai: chuẩn hóa `Dockerfile` chạy non-root và tương thích chế độ chỉ đọc container, chỉ định rõ gói nguồn `app/` trong `pyproject.toml` cho CI, và bổ sung cơ chế tự khởi tạo lại bảng DB kèm ca kiểm thử thứ 13.
  - Chạy kiểm chứng `pytest` (`13/13 passed`), xác thực cú pháp YAML/Python và kiểm tra quét bí mật `gitleaks` trên CI (`0` leaked secrets); thực hiện tạo `app-db-secret`, triển khai trên 3 VPS, mở Public GHCR và thu thập minh chứng thực tế.

---

## 5. Kế hoạch Tuần 9
1. **Đo kiểm hạ tầng và tải nền (`k6` & WireGuard):**
   - Đo băng thông và độ trễ mạng WireGuard (`iperf3`, `ping`) giữa 3 VPS.
   - Chạy kịch bản `k6` Baseline trên `https://app.phongdinh.info.vn/` ở mức tải `10–15 VUs`, ghi nhận `p95`, `http_req_failed` và mức tiêu thụ RAM 3 VPS trên Grafana.
2. **Thực nghiệm tự phục hồi, MTTD/MTTR và GitOps Rollback** (ghi đầy đủ câu lệnh thực thi, mốc timestamp, điều kiện tải `k6` và log/ảnh đối chiếu cho từng bài đo):
   - **Configuration Drift:** Sửa thủ công `replicas` trên cụm để đo thời gian Argo CD (`selfHeal: true`) khôi phục về trạng thái Git.
   - **Container Crash (`kill 1`):** Gây dừng tiến trình trong Pod `web-app` khi đang chạy tải `k6`, đo MTTD từ mốc tiêm lỗi tới thời điểm Bot Telegram gửi cảnh báo đầu tiên và lưu kết quả phân tích RCA.
   - **HITL Scale & GitOps Rollback:** Thực hiện `/scale` qua phê duyệt Telegram dưới tải `k6` (đo thời gian tạo commit + đồng bộ Argo CD) và kiểm chứng rollback bằng `git revert`.
   - **Worker Node Failover:** Ngắt kết nối một Worker Node dưới tải `k6`, đo MTTR mặc định của Kubernetes, sau đó tối ưu `tolerationSeconds` và đo lại để so sánh mức cải thiện.
3. **Kiểm thử an ninh & Khảo sát người dùng thực tế (`5–10` người):**
   - Quét cổng từ máy ngoài cụm (`nmap`/`nc` kiểm chứng CSF chặn `6443`, `10250`, `5432`, `8000`, `9090`), thử kịch bản Prompt Injection và chấm độ chính xác RCA.
   - Triển khai khảo sát thực nghiệm người dùng (4 tác vụ trên Telegram Bot + Web App, thu thời gian hoàn thành, số lỗi, điểm SUS) để tổng hợp và thực hiện 1 vòng cải tiến ở Tuần 10, song song hoàn thiện quyển khóa luận (Tuần 10–12).
