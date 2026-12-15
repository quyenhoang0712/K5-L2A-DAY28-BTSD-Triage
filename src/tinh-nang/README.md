# Đo Batch Review trên Studio V5

1. Từ gốc repo, dùng môi trường có Playwright và Chromium để đo trên kết quả REAL đã lưu.
2. `.venv/bin/python -B src/tinh-nang/batch_review.py ~/Desktop/Day28_BTSD_results/real/20261215-105319-523897 --measure`
3. Bỏ `--measure` để mở Batch Review trực tiếp trên máy, dùng Ctrl+C để dừng.
4. Trong Episode inspector, chọn một mục rồi sang V5 · Rà soát 40 để xem cùng mẫu.
5. Chỉ trình diễn tại chỗ khi được phép, không lưu xác nhận thử, không chia sẻ ảnh.

Trình chạy dùng chính giao diện V5 qua loopback và từ chối lượt khác mẫu. Phép đo tự động dùng phiên trình duyệt tạm, kiểm 40 tiêu đề trong Inspector rồi kiểm 40 vùng nhập của Batch. Chỉ đếm lần chọn để đổi episode sau khi vào mỗi chế độ. Không đo thời gian, số lần cuộn, độ chính xác hay thao tác duyệt. Mỗi lần chạy mở một cổng tạm, không dùng để khôi phục hồ sơ trình duyệt cũ. Tệp episode_compare.py là lối chạy cũ, không cần cho demo này.
