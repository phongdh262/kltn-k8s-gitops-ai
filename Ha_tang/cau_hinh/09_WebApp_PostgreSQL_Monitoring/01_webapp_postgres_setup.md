# TRIỂN KHAI ỨNG DỤNG FASTAPI KẾT NỐI POSTGRESQL QUA WIREGUARD VÀ CI/CD 6 GIAI ĐOẠN

- **Ứng dụng**: `kltn-web-app` (`Ha_tang/cau_hinh/09_WebApp_PostgreSQL_Monitoring/webapp_src/`)
- **Pipeline**: `.github/workflows/build-web-app.yml`
- **Container Registry**: `ghcr.io/phongdh262/kltn-web-app`
- **Namespace / Manifest GitOps**: `demo-app` (`Ha_tang/cau_hinh/05_ArgoCD_GitOps/manifests/web-app.yaml`)
- **Endpoint HTTPS**: `https://app.phongdinh.info.vn`

---

## 1. Tách Secret `app-db-secret` cho Namespace `demo-app`

Do Kubernetes cô lập `Secret` theo từng namespace, `app-db-secret` tại namespace `demo-app` được khởi tạo trực tiếp trên **VPS 01 (`k3s-master`)** từ giá trị `POSTGRES_PASSWORD` của `postgres-secret` (`database`), không lưu mật khẩu thực tế trên Git (repo chỉ lưu mẫu `configs/app-db-secret-template.yaml`):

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

## 2. Pipeline CI/CD 6 Giai đoạn và Xuất bản Image GHCR

Workflow `.github/workflows/build-web-app.yml` kích hoạt khi có thay đổi tại `Ha_tang/cau_hinh/09_WebApp_PostgreSQL_Monitoring/**`, `Ha_tang/cau_hinh/05_ArgoCD_GitOps/manifests/web-app.yaml` hoặc tệp workflow:

1. **Stage 1/6 — Static Lint Check**: `ruff check app tests` (`E, F, I, B, UP`).
2. **Stage 2/6 — Unit & API Tests**: `pytest -v --cov=app.main --cov-fail-under=85` (13 ca kiểm thử).
3. **Stage 3/6 — Dependency Vulnerability Scan**: `pip-audit --desc on`.
4. **Stage 4/6 — Secret Leak Detection**: `gitleaks/gitleaks-action@v2` (`fetch-depth: 0`).
5. **Stage 5/6 — Manifest & Dashboard Validation**: Kiểm tra cú pháp YAML (`web-app.yaml`, `configs/*.yaml`) và JSON (`kltn-sre-grafana-dashboard.json`).
6. **Stage 6/6 — Build & Push Image**: Đóng gói Multi-stage image (`uv`, `non-root` UID/GID `10001`, cổng `8080`) đẩy lên `ghcr.io/phongdh262/kltn-web-app` (`latest`, `v1.0.0`, `sha-<short_sha>`). Package GHCR được cấu hình quyền **Public**.

![Kết quả chạy GitHub Actions CI/CD 6 giai đoạn build-web-app.yml (Run #1, 5834ce0)](images/github-actions-webapp-6stages.png)

---

## 3. Đồng bộ GitOps và Kiểm chứng Kết nối PostgreSQL qua WireGuard

Argo CD (`web-app-gitops`) tự động đồng bộ 2 replica của `Deployment/web-app` phân tán trên `k3s-worker-01` và `k3s-worker-02` (`podAntiAffinity`), kết nối tới `postgres-service.database.svc.cluster.local:5432` trên `k3s-master` qua `wg0`:

```bash
kubectl rollout status deployment/web-app -n demo-app
kubectl get pods -n demo-app -o wide && kubectl get pods -n database -o wide
curl -fsS https://app.phongdinh.info.vn/healthz
curl -fsS https://app.phongdinh.info.vn/api/status
curl -fsS https://app.phongdinh.info.vn/metrics | grep kltn_webapp
```

Kết quả kiểm chứng thực tế tại `https://app.phongdinh.info.vn/`:
- Hai Pod `web-app-649f96bc65-9bhhd` (`k3s-worker-01`) và `web-app-649f96bc65-2w9hr` (`k3s-worker-02`) luân phiên phục vụ qua Traefik Ingress HTTPS.
- Trạng thái PostgreSQL đạt `CONNECTED`, độ trễ truy vấn `32.97–36.56 ms`, bộ đếm `Total Persisted Visits` tăng liên tục (`3 → 4 → 5`) trong bảng `traffic_counter`.

![Giao diện HTTPS ứng dụng FastAPI kết nối PostgreSQL qua WireGuard](images/webapp-https-postgres-connected.png)
