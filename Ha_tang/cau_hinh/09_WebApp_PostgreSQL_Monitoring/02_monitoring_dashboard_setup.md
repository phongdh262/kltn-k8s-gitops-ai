# Hướng dẫn Triển khai Tuần 8 — Phần 2: `postgres-exporter`, `ServiceMonitor` & Grafana SRE Dashboard

Tài liệu mô tả quy trình thu thập chỉ số PostgreSQL (`postgres-exporter`), chỉ số ứng dụng FastAPI (`/metrics`) vào Prometheus trên VPS 03 (`k3s-worker-02`) và nạp bảng điều khiển giám sát tổng thể trên Grafana.

---

## 1. Triển khai `postgres-exporter` và `ServiceMonitor` trên VPS 01 (`k3s-master`)

```bash
kubectl apply -f https://raw.githubusercontent.com/phongdh262/kltn-k8s-gitops-ai/main/Ha_tang/cau_hinh/09_WebApp_PostgreSQL_Monitoring/configs/postgres-exporter.yaml
kubectl apply -f https://raw.githubusercontent.com/phongdh262/kltn-k8s-gitops-ai/main/Ha_tang/cau_hinh/09_WebApp_PostgreSQL_Monitoring/configs/webapp-servicemonitor.yaml

kubectl get pods,svc -n database -o wide
kubectl get servicemonitor -n monitoring | grep -E "postgres-exporter|web-app"
```

Kiểm tra trực tiếp endpoint `/metrics` của `postgres-exporter` trong cụm:

```bash
kubectl run curl-pg-check --rm -i --restart=Never --image=curlimages/curl:8.6.0 -n database -- \
  curl -fsS http://postgres-exporter.database.svc.cluster.local:9187/metrics | grep -E "^pg_up|^pg_stat_database_numbackends"
```

---

## 2. Xác nhận chỉ số trên Prometheus & Nạp Grafana SRE Dashboard

1. Truy cập Grafana tại `https://grafana.phongdinh.info.vn` → **Explore (Prometheus)** và chạy thử các truy vấn:
   - `pg_up` (kỳ vọng giá trị `1`)
   - `pg_stat_database_numbackends{datname="appdb"}`
   - `kltn_webapp_requests_total`
   - `kltn_webapp_db_latency_ms`
2. Vào **Dashboards → New → Import**, tải lên tệp:
   `Ha_tang/cau_hinh/09_WebApp_PostgreSQL_Monitoring/configs/kltn-sre-grafana-dashboard.json`
3. Chọn datasource `Prometheus` và nhấn **Import**.

---

## 3. Danh mục Ảnh Minh chứng cần chụp cho Báo cáo Tuần 8

Lưu toàn bộ ảnh vào `Ha_tang/cau_hinh/09_WebApp_PostgreSQL_Monitoring/images/`:
1. `github-actions-webapp-6stages.png` — Workflow `build-web-app.yml` xanh 6/6 giai đoạn (ghi lại Run ID và commit SHA).
2. `webapp-https-postgres-connected.png` — Trình duyệt mở `https://app.phongdinh.info.vn/` hiển thị `CONNECTED`, `Worker Node`, `DB Round-trip Latency`, `Total Persisted Visits`.
3. `kubectl-pods-demo-database.png` — Đầu ra `kubectl get pods -n demo-app -o wide` và `kubectl get pods -n database -o wide` (2 pod `web-app` tách trên 2 Worker, `postgres` + `postgres-exporter` trên `k3s-master`).
4. `grafana-sre-dashboard-week8.png` — Grafana Dashboard hiển thị đủ 6 biểu đồ (CPU/RAM 3 VPS, Pod Memory, `pg_up` & Active Backends, Web App RPS/Errors, DB Latency).
