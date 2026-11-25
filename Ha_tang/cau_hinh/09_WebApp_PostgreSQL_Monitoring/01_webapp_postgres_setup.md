# Hướng dẫn Triển khai Tuần 8 — Phần 1: FastAPI Web App kết nối PostgreSQL qua WireGuard

Tài liệu mô tả quy trình triển khai ứng dụng FastAPI (`kltn-web-app`) trên 2 Worker Node (`k3s-worker-01`, `k3s-worker-02`) kết nối đọc/ghi tới PostgreSQL (`postgres-service.database.svc.cluster.local:5432`) trên Master Node (`k3s-master`) thông qua mạng riêng ảo WireGuard (`wg0`), đồng thời tách biệt hoàn toàn thông tin xác thực bằng `app-db-secret`.

---

## 1. Tạo `app-db-secret` trong namespace `demo-app` trên VPS 01 (`k3s-master`)

Do Kubernetes cô lập `Secret` theo từng namespace, tạo `app-db-secret` tại namespace `demo-app` với mật khẩu khớp `POSTGRES_PASSWORD` của `postgres-secret` trong namespace `database`:

```bash
kubectl create namespace demo-app --dry-run=client -o yaml | kubectl apply -f -

PG_PASS=$(kubectl get secret postgres-secret -n database -o jsonpath='{.data.POSTGRES_PASSWORD}' | base64 -d)

kubectl create secret generic app-db-secret -n demo-app \
  --from-literal=POSTGRES_PASSWORD="${PG_PASS}" \
  --dry-run=client -o yaml | kubectl apply -f -

unset PG_PASS
kubectl get secret app-db-secret -n demo-app
```

---

## 2. Kích hoạt Pipeline CI/CD 6 giai đoạn và Xuất bản Image GHCR

1. Sau khi commit và push mã nguồn Tuần 8 lên nhánh `main`, kiểm tra workflow **CI/CD — FastAPI Demo Web App (6-Stage DevSecOps Pipeline)** (`.github/workflows/build-web-app.yml`) chạy xanh đủ 6 giai đoạn:
   - Stage 1: `ruff check app tests`
   - Stage 2: `pytest --cov=app.main --cov-fail-under=85`
   - Stage 3: `pip-audit --desc on`
   - Stage 4: `gitleaks`
   - Stage 5: Kiểm tra cú pháp Kubernetes YAML & Grafana JSON
   - Stage 6: Build & push image `ghcr.io/phongdh262/kltn-web-app:latest` (non-root `uid 10001`, cổng `8080`)
2. Trên GitHub Packages (`ghcr.io/phongdh262/kltn-web-app`), chuyển quyền truy cập package sang **Public** để K3s kéo image không cần `imagePullSecret`.

---

## 3. Kiểm chứng Đồng bộ GitOps & Kết nối PostgreSQL

Trên VPS 01 (`k3s-master`), kiểm tra Argo CD (`web-app-gitops`) tự động đồng bộ manifest `Ha_tang/cau_hinh/05_ArgoCD_GitOps/manifests/web-app.yaml`:

```bash
kubectl get pods -n demo-app -o wide
kubectl rollout status deployment/web-app -n demo-app
kubectl logs -n demo-app -l app=web-app --tail=20
```

Kiểm tra các endpoint HTTPS công khai qua Traefik Ingress:

```bash
curl -fsS https://app.phongdinh.info.vn/healthz
curl -fsS https://app.phongdinh.info.vn/api/status
curl -fsS https://app.phongdinh.info.vn/metrics | grep kltn_webapp
```

Mở trình duyệt truy cập `https://app.phongdinh.info.vn/` và tải lại 2–3 lần để xác nhận:
- `Server name` và `Worker Node` luân phiên giữa `k3s-worker-01` và `k3s-worker-02`.
- `PostgreSQL (Master wg0)` hiển thị trạng thái `CONNECTED`.
- `Total Persisted Visits` tăng liên tục và bền vững trong bảng `traffic_counter` của PostgreSQL.
