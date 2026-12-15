# BTSD Triage Studio V3

Bản bổ sung cho V1/V2, giữ nguyên evalkit và entrypoint cũ. Python 3.10+, NumPy (đã cài với V1). Không cài thêm thư viện, không Docker. Không gọi API AI, không truyền dữ liệu ra ngoài; HTTP chỉ bind 127.0.0.1, token riêng cho mỗi phiên, kiểm Host/Origin và giới hạn file tải. Chỉ chạy trên máy cá nhân được phép, không proxy hoặc mở port cho máy khác.

## Chạy trên macOS

Từ gốc repo đã cài V1/V2:

```sh
source .venv/bin/activate
python run_v3.py
```

Trình duyệt tự mở http://127.0.0.1:8765. Nếu không tự mở, mở URL bằng Chrome/Safari. Nếu port bận: `python run_v3.py --port 8766`. Dừng bằng Ctrl+C trong Terminal sau khi lượt phân tích đã hoàn thành. Chạy lại không xóa các output cũ.

## Sử dụng

1. Data Manager: chọn Synthetic, mã BTSD-SIM, đường dẫn thư mục student_pack đã giải nén (mặc định ~/Desktop/Day28-Simulation/student_pack). Nhấn Chọn… mở hộp thoại Finder trên macOS, hoặc nhập đường dẫn local trực tiếp. Không upload qua browser và không kéo thả thư mục; ứng dụng đọc từ đĩa, không tạo bản sao gói dữ liệu.
2. Run Analysis: Studio gọi run_v2.py nguyên trạng bằng Python cùng môi trường. Kết quả nằm ngoài repo tại ../Day28_BTSD_results/<mode>/<timestamp>/. Không ghi đè run cũ. Lịch sử mở lại lượt V2/V3 có đủ các tệp tương ứng.
3. Overview, Model Metrics, Slice Analysis, Timeline: đọc số liệu, lọc theo scope/dimension, chọn sequence và dải frame. Timeline là số miss theo frame; loại lỗi lọc trong Episode QC.
4. Episode QC: lọc ID/sequence/type và so cùng label/frame. Không thay thế kiểm BEV bằng error_triage.html. Không auto root-cause, không sửa nhãn. Tất cả thông tin từng episode là LOCAL ONLY.
5. Sau khi xác minh trên giao diện chính thức, xuất triage.json/fixes.csv và nhập đường dẫn tương ứng ở Data Manager, rồi Run Analysis lại. Root Cause và Report Center hiện số mã hợp lệ, cảnh báo validator và báo cáo nháp. Có thể chọn repo nộp để kiểm cấu trúc thay cho hai file riêng. Không tự ghi vào repo nộp hoặc commit/push.
6. Khi coach cho phép sử dụng dữ liệu thật: chọn Real, nhập mã nhóm đã chốt, xác nhận checkbox, chọn student_pack thật. Studio từ chối gói synthetic có marker/title mô phỏng; đây là kiểm tra phòng nhầm, không phải chứng minh nguồn gốc dữ liệu. Không chia sẻ ảnh màn hình, số liệu từng episode/track/box hoặc gói dữ liệu ra ngoài nhóm. Chỉ dùng AI trên số liệu tổng hợp khi được coach cho phép.

## Kiểm thử

```sh
D28_PACK="$HOME/Desktop/Day28-Simulation/student_pack" python -m pytest -q -rs tests
```

Backend HTTP thử trên dữ liệu synthetic với engine V2, token/origin, chặn path traversal, tải báo cáo, lịch sử, từ chối synthetic ở Real. UI thử bằng Chromium với fixture JSON do backend chạy thật tạo ra (môi trường thử nghiệm chặn navigation localhost); chưa xác minh Finder picker và browser-server tích hợp trên macOS của người dùng. Chưa có dữ liệu VinFast thật. Validator vẫn chỉ kiểm cấu trúc, không xác nhận chất lượng nhãn, quyết định cuối hoặc điểm chấm.
