# BTSD Triage Studio V4

Bản bổ sung cho repo Day 28 đã cài V1–V3. Không thay đổi evalkit, run.py, run_v2.py, run_v3.py hay giao diện cũ. Không cần thêm thư viện.

## Chạy

```sh
source .venv/bin/activate
python run_v4.py
```

Mở http://127.0.0.1:8765. Nếu V3 đang chạy, dừng bằng Ctrl+C trước. Có thể chạy V4 với `--port 8766` nếu muốn giữ V3. `--no-open` không tự mở trình duyệt.

- Data Manager: mở lượt chạy V2/V3 cũ hoặc nhập student_pack và mã nhóm rồi Run Analysis. Real yêu cầu xác nhận quyền sử dụng và mã nhóm; trọng số phải có lý do do nhóm duyệt.
- Command Center: xem KPI, checkpoint và các lát giảm TP ròng; bấm lát để mở Research. Những chiều cắt khác nhau có thể trùng lặp, không cộng hoặc coi là nguyên nhân.
- Research & Analytics: bảng V1/V2 cùng hàng, tabs Slice Analysis và Timeline. Bấm Mở ở frame để lọc **mẫu 40 episode** có khoảng frame bao phủ điểm đó. Không phải toàn bộ episode của sequence.
- Investigation Studio: chọn episode, gắn đúng student_pack bằng đường dẫn nếu mở kết quả cũ. V4 đối chiếu SHA-256 manifest trước khi gắn và xác minh các file được đọc mỗi lần mở frame. Có thể bật/tắt nhãn, V1, V2, đổi frame và phạm vi nhìn. BEV 2D, không phải point cloud 3D đầy đủ. Chỉ dùng để hỗ trợ xác minh; xuất triage.json và fixes.csv bằng error_triage.html chính thức. Nhập các file đó tại Data Manager và chạy lại để cập nhật báo cáo. Không tự gán root cause.
- Report Center: xem Markdown, tải file riêng, gói T2/T3/T6 hoặc tất cả thống kê. ZIP là LOCAL ONLY, không chứa ảnh/nhãn hoặc raw BEV. T6 có DRAFT cần duyệt; không phải hồ sơ nộp cuối. Không tự commit/push.

## Kiểm thử

```sh
D28_PACK="$HOME/Desktop/Day28-Simulation/student_pack" python -m pytest -q -rs tests
```

Trong môi trường xây dựng: 5 test V4 mới + 4 test V3 = 9 passed. Smoke UI Chromium dùng fixture synthetic (số tổng hợp từ báo cáo giả lập, timeline fixture, frame BEV thật từ gói giả lập); 5 trang, điều hướng lát/frame, 40 episode, đổi frame, hiển thị Markdown, không có pageerror. ZIP kiểm bằng unit test. Backend loopback GET kiểm bằng urllib. Chromium không được truy cập localhost trực tiếp trong môi trường xây dựng. Chưa chạy lại engine chính thức vì không clone được repo trong container; V1/V2 không bị sửa. Chưa kiểm thử macOS hay data thật.

Chỉ dùng synthetic để xuất ảnh gửi ra ngoài. Dữ liệu VinFast thật và thống kê từng frame/episode phải giữ trong kênh nội bộ được duyệt. Đọc RULES.md. Không dùng công cụ AI nếu coach chưa cho phép.
