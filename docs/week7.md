# BÁO CÁO TIẾN ĐỘ TUẦN 7

- **Đề tài:** Xây dựng nền tảng GitOps trên Kubernetes tích hợp AI Agent hỗ trợ vận hành
- **Sinh viên thực hiện:** Đinh Hồng Phong - 24TX810013
- **Thời gian báo cáo:** Tuần 7
- **Repository:** [phongdh262/kltn-k8s-gitops-ai](https://github.com/phongdh262/kltn-k8s-gitops-ai)
- **Commit chính Tuần 7:** [e26f29f](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/e26f29f) (chuỗi commit triển khai và khắc phục lỗi: `648e869` → `3ff04f0`, `73eb7ac`)

---

## 1. Kết quả Tuần 6
- Triển khai AI ChatOps Agent `v1.1` mở cổng Webhook nội bộ `:8000/TCP`, giới hạn truy cập bằng `NetworkPolicy`.
- Tích hợp cảnh báo chủ động qua WireGuard (`wg0`) từ Grafana Unified Alerting (VPS 03), Argo CD Notifications (VPS 02) và `Proactive K8s Watcher`.
- Chi tiết báo cáo tuần 6: [docs/week6.md](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/docs/week6.md)

---

## 2. Công việc đã thực hiện trong Tuần 7

### 2.1. Kiểm soát Bảo mật & Nâng cấp AI ChatOps Agent `v1.2` (HITL GitOps Mutation)
- **Chuẩn hóa cấu hình bảo mật (`648e869`, `01e673f`, `87551d1`, `e1bf82e`):**
  - Tách thông tin xác thực khỏi các manifest theo dõi trên Git bằng mẫu cấu hình cục bộ (`postgres-secret-template.yaml`, `grafana-secret-template.yaml`, `grafana-webhook-auth`, `chatops-secret-template.yaml`).
  - Đặt quyền tệp quản trị K3s `/etc/rancher/k3s/k3s.yaml` mức `600` (`--write-kubeconfig-mode=600`).
  - Áp dụng xác thực fail-closed cho `ALLOWED_USER_IDS` và `WEBHOOK_SECRET` trong `config.py`, `security.py`, `webhooks.py`, `02-chatops-deployment.yaml` (dừng khởi động khi thiếu cấu hình; trả HTTP `503`/`401` khi thiếu hoặc sai khóa Webhook).
  - Bổ sung `RedactingFormatter` cho logger, chuyển `GEMINI_API_KEY` sang HTTP header `x-goog-api-key` và mở rộng `redact_sensitive_text` đối với mật khẩu dạng JSON, token, email, RSA private key và dữ liệu fallback.
- **Phân quyền RBAC phạm vi hẹp & GitHub PAT:**
  - Triển khai [05-hitl-scoped-roles.yaml](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/06_AI_ChatOps/manifests/05-hitl-scoped-roles.yaml) cấp quyền `get, patch` theo `resourceNames`: `Role/chatops-demoapp-operator` cho `Deployment/web-app` (`demo-app`) và `Role/chatops-argocd-refresher` cho `Application/web-app-gitops` (`argocd`).
  - Cấu hình `GITHUB_TOKEN` (Fine-grained PAT) giới hạn quyền `Contents: Read and write` trên repository `phongdh262/kltn-k8s-gitops-ai`.
- **Trình tự xử lý luồng HITL (`Telegram -> Phê duyệt -> GitHub -> Argo CD -> /audit`):**
  1. **Kiểm duyệt & định tuyến (`security.py`, `llm_engine.py`, `bot.py`):** Kiểm tra `ALLOWED_CHAT_ID`, `ALLOWED_USER_IDS` và bộ lọc lệnh tĩnh; phân loại ý định thao tác (`SCALE_DEPLOYMENT`, `RESTART_DEPLOYMENT`, `SYNC_ARGOCD`) cùng tham số dự kiến.
  2. **Khởi tạo đề xuất (`ActionGovernanceStore`):** Kiểm tra ngưỡng `replicas` trong phạm vi `1..5` (`validate_replica_bounds`), cấp `action_id` dài 10 ký tự với thời hạn TTL `300s`, gửi thông báo xác nhận trên Telegram gồm `App / Namespace / Replicas: cũ → mới` và nút Inline (`[Duyệt]`, `[Hủy bỏ]`).
  3. **Xác thực callback (`handle_action_callback`):** Kiểm tra `user_id` thuộc `ALLOWED_USER_IDS`; gọi `pop_valid_proposal` tiêu hủy đề xuất sau một lần sử dụng và từ chối nếu quá TTL `300s`.
  4. **Cập nhật Git & đồng bộ Argo CD (`tools.py`):** Hàm `execute_gitops_manifest_mutation` đọc [web-app.yaml](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/05_ArgoCD_GitOps/manifests/web-app.yaml) qua GitHub REST API, cập nhật `spec.replicas` bằng `ruamel.yaml` và tạo commit lên nhánh `main` (commit [`73eb7ac`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/73eb7ac): `replicas: 2 -> 3`); hàm `execute_argocd_refresh_sync` gắn annotation `argocd.argoproj.io/refresh: hard` lên `web-app-gitops` để Argo CD đồng bộ Pod lên `3/3 Running`.
  5. **Lưu vết kiểm toán (`/audit`):** Ghi nhận kết quả thực thi (`EXECUTED`, `CANCELLED`, `REJECTED`), người duyệt, tham số và mã commit vào `ActionGovernanceStore` sau khi lọc qua `redact_sensitive_text`.

### 2.2. Bộ Kiểm thử Tự động 40 Ca (`Pytest`) & Pipeline CI/CD 6 Giai đoạn
- **Phạm vi 40 ca kiểm thử tự động trong [agent_src/tests/](https://github.com/phongdh262/kltn-k8s-gitops-ai/tree/main/Ha_tang/cau_hinh/06_AI_ChatOps/agent_src/tests):**

| Tệp kiểm thử | Số ca | Hành vi được kiểm chứng |
| :--- | :---: | :--- |
| [test_config_security.py](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/06_AI_ChatOps/agent_src/tests/test_config_security.py) | 19 | Phân tách CSV (`_parse_csv_set`); `Settings.__repr__` ẩn 5 khóa bí mật; `validate_security()` chấp nhận cấu hình hợp lệ và từ chối 10 ca fail-closed (rỗng, `<placeholder>`, ID không phải số nguyên dương); `check_telegram_authorization()` (hợp lệ, sai chat, sai user, `None`, cấu hình rỗng); `redact_sensitive_text()` cho JSON password, assignment, `Bearer`, URI `postgresql://`, email, token Telegram/GitHub/Gemini/Groq, RSA private key và cắt ngắn chuỗi; `evaluate_deterministic_guardrail()`, `wrap_untrusted_telemetry()` và `SecurityAuditStore`. |
| [test_webhooks.py](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/06_AI_ChatOps/agent_src/tests/test_webhooks.py) | 8 | Endpoint `GET /healthz`; `/webhooks/grafana` trả HTTP `503` khi thiếu `WEBHOOK_SECRET`, trả `401` khi thiếu/sai header, nhận `202` với `X-Webhook-Secret` và `Authorization: Bearer`; `/webhooks/argocd` (`401` khi thiếu xác thực, `202` khi hợp lệ); `should_suppress_duplicate()` chặn trùng trong 90s và xóa cache quá hạn > 600s; `_enrich_and_notify()` lọc bí mật trước khi gửi LLM và xử lý ngoại lệ thu thập telemetry. |
| [test_hitl.py](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/06_AI_ChatOps/agent_src/tests/test_hitl.py) | 13 | `validate_replica_bounds()` với 4 mức hợp lệ (`1, 2, 3, 5`) và 4 mức vượt ngưỡng (`0, -1, 6, 100`); `create_proposal()` từ chối thiếu tham số hoặc vượt ngưỡng `replicas`; `pop_valid_proposal()` và `discard_proposal()` chặn người dùng trái phép mà không hủy đề xuất, cơ chế dùng một lần và hết hạn sau TTL `300s`; `ActionGovernanceStore.format_recent_audits()` lọc bí mật trong lịch sử duyệt. |

- **Cấu trúc chặn lỗi của 6 giai đoạn trong [.github/workflows/build-chatops-agent.yml](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/.github/workflows/build-chatops-agent.yml):**

| Giai đoạn | Công cụ / Lệnh | Loại lỗi / Rủi ro bị chặn |
| :--- | :--- | :--- |
| **Stage 1/6 — Static Lint** | `ruff check app tests` | Lỗi cú pháp, import thừa, lỗi chuẩn code và API lỗi thời trên Python 3.12 (`E, F, I, B, UP`). |
| **Stage 2/6 — Unit Test & Coverage** | `pytest -v --cov=app.config --cov=app.security --cov=app.webhooks --cov-fail-under=75` | Lỗi logic xác thực fail-closed, Redactor, Webhook, HITL hoặc độ phủ kiểm thử dưới `75%`. |
| **Stage 3/6 — Vulnerability Scan** | `pip-audit --desc on` | Thư viện phụ thuộc Python tồn tại lỗ hổng CVE đã công bố. |
| **Stage 4/6 — Secret Scan** | `gitleaks/gitleaks-action@v2` (`fetch-depth: 0`) | Khóa API, token, mật khẩu hoặc private key tồn tại trong lịch sử commit. |
| **Stage 5/6 — YAML Validation** | Python `yaml.safe_load_all` | Lỗi cú pháp YAML hoặc thiếu trường `apiVersion`, `kind` trong `06_AI_ChatOps/manifests/` và `07_EventDriven_Alerting_NetPol/manifests/`. |
| **Stage 6/6 — Build & Push Image** | `docker/build-push-action@v6` (`needs: [quality-and-security-gate]`) | Đóng gói và phát hành image `non-root` (`UID 10001`) lên `ghcr.io/phongdh262/kltn-chatops-agent` (`sha-<short_sha>`, `v1.2.0`, `latest`); chặn phát hành nếu Stages 1–5 chưa đạt. |

- **Lịch sử xử lý các lần chạy lỗi trên GitHub Actions ngày 18/11/2026:**

| Lần chạy | Commit | Kết quả / Điểm dừng | Nguyên nhân | Cách khắc phục & Commit đối ứng |
| :---: | :---: | :--- | :--- | :--- |
| **Run `#1`** | [`1d9e25d`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/1d9e25d) | Lỗi Stage 1/6 (`ruff`) | Quy tắc `UP017` từ chối `datetime.timezone.utc` trong `security.py`. | Thay bằng `datetime.UTC` chuẩn Python 3.12 tại [`b2d7c29`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/b2d7c29). |
| **Run `#2`** | [`b2d7c29`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/b2d7c29) | Lỗi Stage 3/6 (`pip-audit`) | Ràng buộc `pytest>=8.3.0,<9.0.0` cài bản `pytest 8.x` có cảnh báo CVE. | Nâng ràng buộc lên `pytest>=9.0.3,<10.0.0` tại [`f0f45b4`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/f0f45b4). |
| **Run `#3`** | [`f0f45b4`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/f0f45b4) | Lỗi `uv pip install` | Ràng buộc `pytest-asyncio>=0.24.0,<1.0.0` (`<=0.26.0`) yêu cầu `pytest<9`, xung đột với `pytest>=9.0.3`. | Mở giới hạn `pytest-asyncio>=1.0.0,<2.0.0` và `pytest-cov>=7.0.0,<8.0.0` tại [`3ff04f0`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/3ff04f0). |
| **Run `#4`** | [`3ff04f0`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/3ff04f0) | Thành công 6/6 (`1m 13s`, `09:06 UTC` / `16:06 ICT`) | — | Đạt 6/6 giai đoạn, hoàn tất đẩy image lên GHCR. |

- **Self-Managed GitOps:** Đăng ký [application-chatops-agent.yaml](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/06_AI_ChatOps/configs/application-chatops-agent.yaml) (`chatops-agent-gitops`) trên Argo CD (`selfHeal: true`, `prune: true`) cho namespace `operations`.

---

## 3. Minh chứng kết quả trên GitHub
- **Báo cáo Tuần 7:** [docs/week7.md](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/docs/week7.md)
- **Thư mục tài liệu triển khai Tuần 7:** [Ha_tang/cau_hinh/08_HITL_GitOps_CICD/](https://github.com/phongdh262/kltn-k8s-gitops-ai/tree/main/Ha_tang/cau_hinh/08_HITL_GitOps_CICD)
- **Mã nguồn Agent `v1.2` & Bộ kiểm thử `Pytest`:** [Ha_tang/cau_hinh/06_AI_ChatOps/agent_src/](https://github.com/phongdh262/kltn-k8s-gitops-ai/tree/main/Ha_tang/cau_hinh/06_AI_ChatOps/agent_src)
- **Tài liệu hướng dẫn & kiểm thử:**
  - Pipeline CI/CD & GHCR: [01_cicd_ghcr_setup.md](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/08_HITL_GitOps_CICD/01_cicd_ghcr_setup.md)
  - Phân quyền HITL & Self-Managed Argo CD: [02_argocd_self_managed_setup.md](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/08_HITL_GitOps_CICD/02_argocd_self_managed_setup.md)
  - Kiểm thử HITL & `/audit`: [00_kiem_tra_hitl_audit.md](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/08_HITL_GitOps_CICD/00_kiem_tra_hitl_audit.md)
- **Bảng đối chiếu ảnh minh chứng với Run/Commit thực tế:**

| Hạng mục minh chứng | Run / Commit đối ứng | Thời điểm ghi nhận (18/11/2026) | Ảnh minh chứng |
| :--- | :--- | :--- | :--- |
| Pipeline CI/CD 6 giai đoạn & GHCR | Run `#4` — [`3ff04f0`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/3ff04f0) | `09:06 UTC` (`16:06 ICT`) | [`github-actions-6stages-ghcr.png`](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/08_HITL_GitOps_CICD/images/github-actions-6stages-ghcr.png) |
| Argo CD đồng bộ 2 Applications (`Synced & Healthy`) | Sau Run `#4` — [`3ff04f0`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/3ff04f0) | `16:28 ICT` | [`argocd-two-apps-synced.png`](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/08_HITL_GitOps_CICD/images/argocd-two-apps-synced.png) |
| Phê duyệt HITL scale `web-app` (`2 -> 3` replicas) | Commit Bot — [`73eb7ac`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/73eb7ac) | `16:36–16:37 ICT` | [`telegram-hitl-gitops-scale.png`](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/08_HITL_GitOps_CICD/images/telegram-hitl-gitops-scale.png) |
| Nhật ký kiểm toán `/audit` trên Telegram | Đối ứng [`73eb7ac`](https://github.com/phongdh262/kltn-k8s-gitops-ai/commit/73eb7ac) | `16:38 ICT` | [`telegram-audit-log.png`](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/Ha_tang/cau_hinh/08_HITL_GitOps_CICD/images/telegram-audit-log.png) |

---

## 4. Khai báo sử dụng AI
- **Tên công cụ & Phiên bản:** Google Gemini, model 3.8 flash
- **Mục đích:** Hỗ trợ thiết kế mô-đun quản trị hành động HITL (`ActionGovernanceStore`), thao tác cập nhật YAML qua GitHub API (`ruamel.yaml`), bộ kiểm thử tự động `Pytest`, workflow GitHub Actions CI/CD 6 giai đoạn và manifest RBAC phạm vi hẹp.
- **Phần AI hỗ trợ/tạo ra:**
  - Khung mã nguồn HITL trong `security.py`, `tools.py`, `bot.py`, `llm_engine.py`; bộ kiểm thử `test_config_security.py`, `test_webhooks.py`, `test_hitl.py`; workflow `build-chatops-agent.yml`; manifest `05-hitl-scoped-roles.yaml` và `application-chatops-agent.yaml`.
- **Phần sinh viên tự thực hiện và kiểm chứng:**
  - Rà soát và giữ cấu hình bảo mật fail-closed (`ALLOWED_USER_IDS`, `WEBHOOK_SECRET`), tách Secret khỏi Git, cấp Fine-grained GitHub PAT, thiết lập quyền Public cho Package trên GHCR, triển khai `chatops-agent-gitops` trên Argo CD và kiểm thử luồng HITL + `/audit` trên Telegram (`73eb7ac`).
  - **Phát hiện & khắc phục lỗi trên CI/CD ngày 18/11/2026:**
    1. Lỗi Ruff `UP017` (`datetime.timezone.utc` tại Run `#1`, `1d9e25d`) → đổi sang `datetime.UTC` (`b2d7c29`).
    2. Lỗi CVE trên `pytest 8.x` từ `pip-audit` (Run `#2`, `b2d7c29`) → nâng `pytest>=9.0.3,<10.0.0` (`f0f45b4`).
    3. Lỗi xung đột dependency trên `uv` (Run `#3`, `f0f45b4`) → mở `pytest-asyncio>=1.0.0,<2.0.0` và `pytest-cov>=7.0.0,<8.0.0` (`3ff04f0`).

---

## 5. Kế hoạch Tuần 8
1. Xây dựng ứng dụng Web FastAPI kết nối đọc/ghi cơ sở dữ liệu **PostgreSQL** (VPS 01) qua giao diện WireGuard (`10.10.0.1:5432`) dùng `app-db-secret` tách khỏi Git.
2. Triển khai `postgres-exporter` tích hợp `ServiceMonitor` về Prometheus/Grafana (VPS 03) và nạp Grafana Dashboard tổng hợp 3 VPS.
3. Lộ trình thực nghiệm tiếp theo: **Tuần 9** (đo WireGuard + `k6` Baseline, Configuration Drift, đo MTTD `kill 1`, HITL Scale dưới tải và kiểm chứng Rollback GitOps); **Tuần 10** (sự cố mất Worker Node dưới tải `k6`, tối ưu `tolerationSeconds` rút ngắn MTTR, kiểm thử an ninh CSF/Prompt Injection).
