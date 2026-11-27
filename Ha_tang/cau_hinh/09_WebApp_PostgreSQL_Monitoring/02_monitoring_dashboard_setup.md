# TRIỂN KHAI `postgres-exporter`, `ServiceMonitor` VÀ GRAFANA SRE DASHBOARD

- **Cấu hình Exporter & ServiceMonitor**: `configs/postgres-exporter.yaml`, `configs/webapp-servicemonitor.yaml`
- **Dashboard JSON**: `configs/kltn-sre-grafana-dashboard.json`
- **Thành phần giám sát**: Prometheus & Grafana trên **VPS 03 (`k3s-worker-02`, release `monitoring`)**
- **Endpoint Grafana**: `https://grafana.phongdinh.info.vn`

---

## 1. Triển khai `postgres-exporter` và `ServiceMonitor`

Trên **VPS 01 (`k3s-master`)**, `postgres-exporter` (gắn `nodeSelector: k3s-master`, sử dụng `postgres-secret`, cổng `9187`) và hai `ServiceMonitor` mang nhãn `release: monitoring` được triển khai bằng lệnh:

```bash
kubectl apply -f Ha_tang/cau_hinh/09_WebApp_PostgreSQL_Monitoring/configs/postgres-exporter.yaml
kubectl apply -f Ha_tang/cau_hinh/09_WebApp_PostgreSQL_Monitoring/configs/webapp-servicemonitor.yaml

kubectl get pods -n demo-app -o wide && kubectl get pods -n database -o wide
kubectl get servicemonitor -n monitoring | grep -E "postgres-exporter|web-app"
```

Lệnh kiểm chứng endpoint `/metrics` nội bộ của `postgres-exporter`:

```bash
kubectl run curl-pg-check --rm -i --restart=Never --image=curlimages/curl:8.6.0 -n database -- \
  curl -fsS http://postgres-exporter.database.svc.cluster.local:9187/metrics | grep -E "^pg_up|^pg_stat_database_numbackends"
```

![Trạng thái Pod demo-app trên 2 Worker và database trên Master](images/kubectl-pods-demo-database.png)

---

## 2. Cấu hình Grafana SRE Dashboard (6 Biểu đồ)

Tệp `configs/kltn-sre-grafana-dashboard.json` (`uid: kltn-sre-overview-2026`, datasource `Prometheus`) được nạp vào Grafana, hiển thị 6 chỉ số thời gian thực:
- **CPU Usage (%) across 3 VPS (WireGuard Mesh)**: `node_cpu_seconds_total`
- **RAM Usage (%) across 3 VPS (8 GB Budget, KPI `≤ 70%`)**: `node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes`
- **`demo-app` Pod Memory Working Set (MiB)**: `container_memory_working_set_bytes{namespace="demo-app"}`
- **PostgreSQL Health (`pg_up`) & Active Backends**: `pg_up`, `pg_stat_database_numbackends{datname="appdb"}`
- **Web App Request Rate & DB Errors**: `kltn_webapp_requests_total`, `kltn_webapp_db_errors_total`
- **Web App DB Round-trip Latency & Pod Restarts**: `kltn_webapp_db_latency_ms`, `kube_pod_container_status_restarts_total{namespace="demo-app"}`

![Grafana SRE Dashboard tổng hợp 3 VPS, PostgreSQL và FastAPI Web App](images/grafana-sre-dashboard-week8.png)
