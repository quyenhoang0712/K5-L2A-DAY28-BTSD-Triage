# Tính năng CVAT cần có · BTSD

| # | Vấn đề thực tế | Hành vi mong muốn | Ưu tiên và lý do | Phép đo trước và sau |
|---|---|---|---|---|
| 1 | Class 5 tại sequence_01 mất 73/151 lượt khớp | Căn V1, V2 và nhãn theo sequence, frame, hàng nhãn. Đánh dấu cặp chưa ghép | P0 vì ID dự đoán khác phiên bản | Đếm hàng ghép nhầm khi tra thủ công và khi căn tự động |
| 2 | sequence_03 có 330 FN ở V2 so với 286 ở V1 | Timeline lỗi theo track, đánh dấu vùng gap và mở đúng cửa sổ | P1 để phân biệt lỗi đồng thời với lỗi cục bộ | Đếm cửa sổ tìm đúng trong cùng danh sách kiểm |
| 3 | Một đoạn track cần 5 sửa yaw. Hai đổi class tác động 15 hàng | Hiển thị thay đổi góc sau bù ego, so footprint và xem trước cả track | P0 vì sửa class có thể ảnh hưởng ngoài episode | Đếm hàng ngoài dự kiến trước và sau mô phỏng |
| 4 | 40 episode thuộc 5 sequence, trong đó 11 thuộc sequence_03 | Batch Review hiển thị cùng lúc các vùng nhập theo thứ tự mẫu, mở chi tiết khi cần | P0 để giảm lần đổi mục | Đếm lượt phải chọn episode tiếp theo để truy cập đủ 40 vùng nhập |
| 5 | Bốn phần việc, mỗi phần 10 episode, từng có tệp rỗng | Kiểm ID, mã và số trong evidence, chặn trùng hoặc xung đột khi gộp | P0 để tránh ghi đè | Đếm dòng trùng, thiếu hoặc xung đột lọt qua cùng bộ kiểm thử |

## Tính năng đã làm

Nhóm em dùng Batch Review trong Studio V5, công cụ hỗ trợ QC chạy riêng với CVAT. Trình chạy và đo nằm ở [src/tinh-nang](../src/tinh-nang/README.md). Bốn phép đo còn lại là đề xuất.

```sh
.venv/bin/python -B src/tinh-nang/batch_review.py ~/Desktop/Day28_BTSD_results/real/20261215-105319-523897 --measure
.venv/bin/python -B src/tinh-nang/batch_review.py ~/Desktop/Day28_BTSD_results/real/20261215-105319-523897
```

**Kết quả REAL.** Inspector tự mở dòng đầu, cần 39 lần chọn để xem lần lượt 40 vùng nhập. Batch Review tạo đủ 40/40 vùng nhập trong một danh sách, cần 0 lần chọn chuyển mục. Không tính thao tác vào chế độ, cuộn, đọc bằng chứng hoặc xác nhận. Chưa đo thời gian tiết kiệm.

## Kịch bản demo trực tiếp 100 giây

- 0–20 giây. Kiểm REAL, mã BTSD và mẫu 40 mục.
- 20–45 giây. Mở Inspector và chuyển giữa hai episode để chỉ ra một vùng nhập tại mỗi thời điểm.
- 45–75 giây. Sang Batch Review, đối chiếu thứ tự, cuộn và mở chi tiết khi cần. Không lưu xác nhận thử.
- 75–100 giây. Hiện số đo từ lệnh đầu và giải thích giới hạn. Chỉ trình diễn nội bộ theo quyền coach, không quay dữ liệu.
