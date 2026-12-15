# BTSD Day 28 · local analysis v1

Chỉ bổ sung code vào repo Day 28 chính thức. Không chứa dữ liệu, không thay evalkit, check_setup.py, error_triage.html hay rubric. Python 3.10+ và numpy theo requirements.txt của repo. Chạy hoàn toàn local, không có API/network, không có lệnh Git trong pipeline.

## Luyện tập

1. Giải nén ZIP code vào gốc repo đã clone. Không overwrite nếu repo có run.py riêng.
2. Giải nén ZIP synthetic ở ngoài repo, hoặc vào `student_pack` nếu đang ở repo luyện tập riêng. Không để dữ liệu giả và thật chung một folder.
3. `source .venv/bin/activate`
4. `python run.py --mode synthetic --data student_pack --group BTSD-SIM`

## Data chính thức

Chỉ sử dụng khi coach cho phép. Đặt `student_pack/` thật cạnh `error_triage.html`. Kiểm tra mã nhóm chốt phút 10, rồi chạy (thay BTSD bằng mã được xác nhận):

```sh
python run.py --mode real --data student_pack --group BTSD
```

Nếu chưa chốt mã nhóm, bỏ `--group` để chỉ lấy số liệu, sau đó chạy lại khi có mã chính thức. Mặc định kết quả nằm ngoài repo trong `../Day28_BTSD_results/<mode>/<timestamp>/`. Có thể đặt `--out` thành một thư mục mới do coach phê duyệt, không nằm trong data. Không tự stage/commit/push kết quả. Không chia sẻ nội dung từng track/episode ra ngoài nhóm. Chỉ sao chép hồ sơ đúng yêu cầu vào repo nộp được coach cấp quyền sau khi rà soát.

## Output

- `metrics_repro.md`, `metrics.csv`, `report_comparison.csv`: v1/v2 theo sequence và pooled; TP/label, TP/pred, FN, FP, IDSW, Frag, so với thẻ công bố.
- `slices.md`, `slices.csv`: class, khoảng cách, số điểm LiDAR, vị trí, gap; v1/v2 cùng mẫu số; delta TP và điểm phần trăm.
- `timeline.csv`: thống kê miss theo frame, để phân tích lỗi tập trung theo thời gian.
- `weighted_recall.md`, `weighted_recall.csv`: trọng số class. Mặc định 1,1,1,2,2 chỉ là ví dụ từ guide; phải xác nhận lý do trước khi nộp. Có thể đổi `--weights 1,1,1,2,2 --weight-reason '...'`.
- `summary.json`: số liệu, loại episode, SHA256 input, trạng thái xác minh PENDING.
- `sample40.json`, `evidence_LOCAL_ONLY.csv`: chỉ khi có mã nhóm; dùng đúng sample chính thức; đối chiếu v1 theo track nhãn, loại lỗi, frame giao nhau. Không coi ID prediction v1/v2 là tương đương.

Không tự sinh nguyên nhân gốc, không điền triage, fixes hay decision, không kết luận chất lượng nhãn so với ground truth sạch. Không tính phần đóng góp nhân quả của từng root cause từ tương quan. Tất cả evidence cần nhóm xác minh bằng giao diện gốc. Không gửi evidence từng track ra công cụ AI bên ngoài. Không đưa số liệu synthetic vào báo cáo nộp.

## Kiểm thử

`python -m pytest -q tests/test_btsd_pipeline.py`

Đã chạy trên synthetic 5×60 frame với bản sao core.py, episodes.py, __init__.py và check_setup.py có Git blob SHA trùng GitHub: 108/108 trường thẻ công bố, 110 episode, sample 40. Chưa kiểm thử pack VinFast hoặc Mac của người dùng. Ngưỡng slice và trọng số được chọn rõ trong code, không phải nguyên nhân gốc hay ground truth.
