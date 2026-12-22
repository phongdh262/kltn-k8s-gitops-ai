# BÁO CÁO TIẾN ĐỘ TUẦN 11

- **Đề tài:** Xây dựng nền tảng GitOps trên Kubernetes tích hợp AI Agent hỗ trợ vận hành
- **Sinh viên thực hiện:** Đinh Hồng Phong - 24TX810013
- **Thời gian báo cáo:** Tuần 11
- **Repository:** [phongdh262/kltn-k8s-gitops-ai](https://github.com/phongdh262/kltn-k8s-gitops-ai)

---

## 1. Kết quả Tuần 10
- Hoàn thành nâng cấp Web App FastAPI `v1.1.0` với 60 ca kiểm thử đạt 100%, tinh gọn Grafana Dashboard và đánh giá AI ChatOps Agent đạt chuẩn M7-M8 tại [docs/experiments/week10/](https://github.com/phongdh262/kltn-k8s-gitops-ai/tree/main/docs/experiments/week10) ([docs/week10.md](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/docs/week10.md)).

---

## 2. Công việc đã thực hiện trong Tuần 11

### 2.1. Thực nghiệm người dùng thực tế và khảo sát SUS theo chỉ số M9
- **Thực hiện (21-22/12/2026):** Mời 5 người dùng gồm 2 Kỹ sư Hệ thống, 1 Kỹ sư DevOps, 1 Lập trình viên Backend và 1 Sinh viên CNTT năm 4 trực tiếp thao tác 4 tác vụ `T1-T4` trên Telegram, Grafana và Web App, sau đó điền phiếu khảo sát SUS 10 câu.
- **Dữ liệu gốc:** [docs/experiments/week11/m9_sus_survey_raw.csv](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/docs/experiments/week11/m9_sus_survey_raw.csv).

| Mã | Thời điểm (GMT+7) | Vai trò | Tác vụ đạt | Thời gian (phút) | Số lỗi | Điểm SUS |
| :---: | :---: | :--- | :---: | :---: | :---: | :---: |
| **U01** | 21/12/2026 20:27 | Sinh viên CNTT năm 4 | 3/4 (T1-T3) | 8 | 2 | **70,0** |
| **U02** | 21/12/2026 20:40 | Kỹ sư Hệ thống | 4/4 (T1-T4) | 12 | 1 | **80,0** |
| **U03** | 21/12/2026 20:59 | Kỹ sư Hệ thống | 4/4 (T1-T4) | 15 | 4 | **75,0** |
| **U04** | 22/12/2026 09:33 | Kỹ sư DevOps | 4/4 (T1-T4) | 7 | 1 | **75,0** |
| **U05** | 22/12/2026 09:47 | Lập trình viên Backend | 3/4 (T1-T3) | 9 | 1 | **72,5** |
| **Trung bình** | - | **5 người** | **90,0% (18/20)** | **10,2** | **1,8** | **74,5** |

- **Kết quả đối chiếu M9:** Đạt toàn bộ ngưỡng cam kết với 5 người tham gia, tỷ lệ hoàn thành tác vụ **90,0%** (ngưỡng >= 85%) và điểm SUS trung bình **74,5 / 100** (ngưỡng >= 70). Hai trường hợp chưa đạt `T4` ở `U01` và `U05` do không có cảnh báo sự cố tự động mới trong phiên thử nghiệm.
- **Góp ý tổng hợp cho hướng phát triển:** Thực hiện 1 vòng thực nghiệm và ghi nhận 5 góp ý cho phiên bản tiếp theo:
  1. Bổ sung menu lệnh dạng nút bấm trên Telegram.
  2. Phân loại mức độ nghiêm trọng của cảnh báo.
  3. Hiển thị danh sách tên ứng dụng để chọn khi tăng hoặc giảm số bản sao.
  4. Tạm ẩn cảnh báo `OutOfSync` ngay sau khi Bot vừa tạo commit HITL.
  5. Tự động khóa nút bấm trên thẻ HITL sau khi đã xử lý hoặc hết hạn 5 phút.

### 2.2. Hoàn thiện báo cáo khóa luận, biểu mẫu và nộp minh chứng
- **Báo cáo khóa luận:** Hoàn thiện bố cục 4 chương theo biểu mẫu của Bộ môn Công nghệ Phần mềm.
- **Biểu mẫu đề cương và cam kết:** Hoàn thiện Mẫu 4, Mẫu 4B và Mẫu 5A để gửi GVHD rà soát và ký xác nhận.
- **Nộp các mục minh chứng trên `projects-fit.hcmute.edu.vn`:** Nộp bảng phân công công việc, nhật ký sử dụng AI, tài liệu đặc tả SRS/SDD, báo cáo phân tích tĩnh và quét secret, kế hoạch và báo cáo kiểm thử, báo cáo pipeline CI/CD và môi trường, báo cáo thực nghiệm người dùng SUS và tài liệu tham khảo ngoại ngữ.

---

## 3. Minh chứng kết quả trên GitHub
- **Báo cáo Tuần 11:** [docs/week11.md](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/docs/week11.md)
- **Dữ liệu khảo sát M9:** [docs/experiments/week11/m9_sus_survey_raw.csv](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/docs/experiments/week11/m9_sus_survey_raw.csv)
- **Quy ước dữ liệu thực nghiệm:** [docs/experiments/README.md](https://github.com/phongdh262/kltn-k8s-gitops-ai/blob/main/docs/experiments/README.md)

---

## 4. Khai báo sử dụng AI
- **Tên công cụ & Phiên bản:** Google Gemini 3.8 Flash
- **Mục đích:** Hỗ trợ kiểm tra phép tính điểm SUS, rà soát lỗi chính tả, kiểm tra chéo số liệu và chuẩn hóa định dạng trình bày báo cáo theo biểu mẫu của Bộ môn.
- **Phần AI hỗ trợ/tạo ra:**
  - Hỗ trợ kiểm tra tính toán điểm SUS từ tệp khảo sát, rà soát tính nhất quán giữa số liệu thực nghiệm, mã commit và trích dẫn tài liệu tham khảo.
  - Hỗ trợ chuẩn hóa định dạng bảng biểu, bố cục báo cáo và các biểu mẫu theo mẫu.
- **Phần sinh viên tự thực hiện và kiểm chứng:**
  - Tổ chức thực nghiệm với 5 người dùng trên hệ thống trực tuyến, thu thập phản hồi và phân tích 5 góp ý cho hướng phát triển.
  - Biên soạn nội dung các chương báo cáo khóa luận và tổng hợp bộ tài liệu minh chứng.

---

## 5. Kế hoạch Tuần 12
1. Tham gia kiểm tra đạo văn vào ngày.
2. Hoàn tất ký số biểu mẫu với GVHD và hoàn thiện báo cáo.
3. Chuẩn bị slide trình chiếu và kịch bản demo.
