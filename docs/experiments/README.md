# Dữ liệu Thực nghiệm Thô (`docs/experiments/`)

Thư mục lưu tệp nhật ký (`.log`), kết quả định dạng JSON (`.json`) và bảng dữ liệu thực nghiệm (`.csv`) thu từ các bài đo trên cụm 3 Cloud VPS và khảo sát người dùng.

## Cấu trúc Thư mục
- `week09/`: Dữ liệu thực nghiệm Tuần 9 gồm đo mạng WireGuard (`b1`), kiểm thử tải nền `k6` 5 lượt (`b2`), sai lệch cấu hình Drift (`b3`), dừng tiến trình Pod (`b4`), xác nhận HITL và hoàn nguyên GitOps (`b5`), ngắt Worker Node trước/sau tối ưu (`b6`) và quét cổng tường lửa CSF (`b7`).
- `week10/`: Dữ liệu đánh giá định lượng AI ChatOps Agent theo chỉ số `M7`–`M8` (`20` lượt tra cứu trực tiếp, `20` câu hỏi vận hành, `6` kịch bản sự cố RCA và `10` câu lệnh cấm).
- `week11/`: Dữ liệu khảo sát thực nghiệm người dùng ẩn danh theo chỉ số `M9` (`m9_sus_survey_raw.csv`: 5 người tham gia, 4 tác vụ `T1-T4`, bộ 10 câu hỏi SUS thang 1-5 và góp ý).

## Quy ước Tính Điểm SUS (`week11/m9_sus_survey_raw.csv`)
Theo công thức chuẩn Brooke (1996):
- Các câu lẻ (`Câu 1, 3, 5, 7, 9`): lấy `điểm - 1`.
- Các câu chẵn (`Câu 2, 4, 6, 8, 10`): lấy `5 - điểm`.
- Điểm quy đổi thang `0-100`: `SUS = (Tổng câu lẻ + Tổng câu chẵn) x 2,5`.

## Quy ước Đọc Kết quả JSON của `k6` (`http_req_failed`)
Trong tệp `--summary-export` của `k6`, trường `metrics.http_req_failed` đếm theo điều kiện `failed == true`:
- **`passes`**: Số request **lỗi** (thỏa điều kiện `http_req_failed == true`).
- **`fails`**: Số request **đạt** (không bị lỗi).
- **`value`**: **Tỷ lệ lỗi** (`passes / (passes + fails)`, giá trị `0` tương ứng `0.000%` lỗi).
