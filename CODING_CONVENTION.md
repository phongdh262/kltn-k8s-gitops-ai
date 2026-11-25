# Quy ước Mã nguồn và Cấu hình (Coding & GitOps Convention)

Tài liệu quy định các tiêu chuẩn mã nguồn, kiểm thử, container và manifest Kubernetes được áp dụng trên repository `kltn-k8s-gitops-ai` và kiểm tra tự động qua GitHub Actions CI/CD.

---

## 1. Quy ước Mã nguồn Python (`chatops-agent` & `web-app`)
- **Phiên bản mục tiêu:** Python `3.12+`, sử dụng type hints chuẩn PEP 585/604 (`list[...]`, `dict[...]`, `str | None`) cho tham số và giá trị trả về.
- **Định dạng và phân tích tĩnh (`Ruff`):**
  - Độ dài dòng tối đa: `105` ký tự (`line-length = 105`).
  - Bộ luật bắt buộc trong `pyproject.toml`: `select = ["E", "F", "I", "B", "UP"]`, `ignore = ["E501"]`.
  - Thời gian UTC sử dụng `datetime.UTC` (chuẩn `UP017`, không dùng `datetime.timezone.utc`).
  - Toàn bộ mã nguồn phải đạt `0` lỗi khi chạy `ruff check app tests`.
- **Bảo mật và quản lý bí mật (Fail-Closed):**
  - Không hardcode mật khẩu, API key, token hoặc webhook secret dưới dạng giá trị mặc định trong mã nguồn.
  - Mọi cấu hình nhạy cảm đọc từ biến môi trường (`os.getenv`) được nạp từ Kubernetes `Secret`; nếu thiếu cấu hình bắt buộc phải từ chối khởi chạy hoặc trả trạng thái lỗi an toàn (`503` / `401`), không ghi giá trị bí mật ra log hoặc phản hồi HTTP.
- **Kiểm thử tự động (`pytest`):**
  - Mọi module xử lý cấu hình, bảo mật, webhook, HITL và API đều có unit/integration test tương ứng trong thư mục `tests/`.
  - Ngưỡng độ phủ bắt buộc trong CI: `≥ 75%` đối với `chatops-agent` (`app.config`, `app.security`, `app.webhooks`) và `≥ 85%` đối với `web-app` (`app.main`).
  - Quét lỗ hổng thư viện định kỳ bằng `pip-audit --desc on`.

---

## 2. Quy ước Container (`Dockerfile`)
- Sử dụng **Multi-stage build** với `ghcr.io/astral-sh/uv:python3.12-bookworm-slim` (builder) và `python:3.12-slim-bookworm` (runtime).
- Cài đặt phụ thuộc từ `pyproject.toml` (`uv pip install --no-cache -r pyproject.toml`), đặt `PYTHONDONTWRITEBYTECODE=1`, chạy tiến trình dưới tài khoản **non-root** (`10001:10001`), không cài gói runtime lúc khởi động container.
- Khai báo rõ `EXPOSE` khớp với cổng lắng nghe của tiến trình (`8000` cho `chatops-agent`, `8080` cho `web-app`).

---

## 3. Quy ước Kubernetes & GitOps YAML
- **Giới hạn tài nguyên:** Mọi Deployment đều khai báo `resources.requests` và `resources.limits` phù hợp ngân sách RAM 8 GB/VPS.
- **Healthcheck & SecurityContext:**
  - Các ứng dụng tự xây dựng (`chatops-agent`, `web-app`) khai báo `readinessProbe`/`livenessProbe` trỏ `/healthz` và `securityContext` non-root (`runAsNonRoot: true`, `allowPrivilegeEscalation: false`).
  - Dịch vụ cơ sở dữ liệu (`postgres`) dùng probe kiểm tra chuyên biệt (`pg_isready`).
- **Tách Secret khỏi Git:** Repository chỉ lưu tệp mẫu `*-secret-template.yaml` chứa placeholder `<...>`. Tệp chứa giá trị thật đặt tên `*.secret.local.yaml` (được loại trừ trong `.gitignore`) và kiểm tra tự động bằng `gitleaks` ở Stage 4 của CI.
- **Kiểm tra cú pháp tự động:** Các manifest triển khai thuộc phạm vi 2 workflow CI/CD (`05_ArgoCD_GitOps/manifests/web-app.yaml`, `06_AI_ChatOps/manifests/`, `07_EventDriven_Alerting_NetPol/manifests/`, `09_WebApp_PostgreSQL_Monitoring/configs/`) được kiểm tra bằng `yaml.safe_load_all` và `json.load` trước khi build image.

---

## 4. Quy ước Git và Quy trình Thay đổi
- Thông điệp commit sử dụng tiền tố phân loại cho thay đổi kỹ thuật/GitOps (`feat`, `fix`, `security`, `chore`, `docs`, `ci`, có thể kèm scope như `fix(ci):`, `chore(gitops):`) hoặc tiền tố mốc tuần (`Tuần XX: ...`) cho commit tổng hợp tiến độ.
- Không commit các tệp/thư mục cục bộ (`.venv/`, `__pycache__/`, `.env`, `*.secret.local.yaml`, `huong_dan_noi_bo/`).
- Mọi thay đổi trên nhánh `main` liên quan mã nguồn ứng dụng phải vượt qua đầy đủ 6 giai đoạn CI/CD trước khi đẩy image lên GHCR và đồng bộ qua Argo CD.
