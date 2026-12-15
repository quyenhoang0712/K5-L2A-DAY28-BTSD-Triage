# BTSD Day 28 — V2 local reporting extension

Bản bổ sung cho V1 đã cài. Không ghi đè `run.py`, `src/btsd/pipeline.py`, engine `evalkit`, `error_triage.html` hay dữ liệu. Python 3.10+; dùng NumPy sẵn có. Không API, network, Docker hoặc Git. Mọi output V2 phải nằm ngoài repo và input pack. Chỉ sử dụng AI trên số tổng hợp nếu coach cho phép; không gửi dữ liệu hoặc số liệu từng hộp/track/episode ra ngoài nhóm.

## Một lệnh chạy

```sh
python run_v2.py --mode synthetic --data ~/Desktop/Day28-Simulation/student_pack --group BTSD-SIM
```

Mở đường dẫn Dashboard in ở cuối terminal (hoặc dùng Finder). Dashboard HTML không cần server. Ngày mai, sau khi coach cho phép và chốt mã nhóm:

```sh
python run_v2.py --mode real --data student_pack --group BTSD
```

Thay `BTSD` bằng mã thực tế. Mặc định ghi `../Day28_BTSD_results/<mode>/<timestamp>/` (ngoài repo). Có thể dùng `--out` với một đường dẫn mới, ngoài repo và pack. Không ghi kết quả synthetic vào hồ sơ chính thức. Trọng số mặc định 1,1,1,2,2 là ví dụ từ guide; thay bằng `--weights ... --weight-reason '...'` sau khi nhóm xác nhận.

## Sau khi nhóm đã xác minh

Dùng giao diện chính thức `error_triage.html` với mã nhóm đã chốt để xem BEV, nhập bằng chứng và xuất `triage.json`, `fixes.csv`. Sau đó chạy lại với `--triage /path/triage.json --fixes /path/fixes.csv`. Không dùng các tệp thử nghiệm làm hồ sơ thật. Kết quả báo cáo mới ghi trong folder mới, không overwrite run trước. Nếu kiểm repo nộp, dùng `--submission-dir /path/repo --expected-members 4` (tự tìm triage/fixes trong ket-qua). Không kết hợp với tệp triage/fixes bên ngoài repo nộp. Validator chỉ kiểm định dạng, mẫu, đường dẫn, header PDF, số báo cáo cá nhân, thứ tự thao tác. Không kiểm đúng sai nguyên nhân, nội dung report, quyền coach, tag, Git, hoặc điểm chất lượng nhãn. Không tự commit/push.

## 18 tệp khi chạy đủ sample

11 tệp V1 giữ nguyên; thêm `dashboard.html` (thống kê, biểu đồ, timeline), `inspector_LOCAL_ONLY.html` (lọc và đọc bằng chứng), `episode_inspector_LOCAL_ONLY.json` (chi tiết nội bộ), `paired_counts.json`, `group_report_DRAFT.md`, `decision_DRAFT.md`, `validation.json`.

Inspector so khớp v1/v2 trên đúng label ID và frame. Với episode phía dự đoán, dùng label đã match trong v2 nếu có; FP không có label chung thì không suy diễn identity. Prediction ID không dùng để nối xuyên version. Không tự gán MDL/LBL/SNS/PRC; các phép kiểm chỉ là gợi ý. Không nhúng ảnh VinFast hay điểm BEV vào dashboard. Dùng trình xem chính thức khi cần xác minh. Không chụp dashboard/inspector làm slide. Báo cáo nháp giữ placeholder để nhóm điền phát hiện, khuyến nghị, lý do sửa nhãn, quyết định.

## Nâng cao (chưa được coach chấm)

Inspector là ứng viên tính năng CVAT: công cụ ngoài CVAT mở rộng evalkit, đối chiếu cùng label/frame giữa hai phiên bản. Để xin điểm A/B, nhóm phải xác nhận 5 đề xuất bằng vấn đề và số thật trong buổi, dùng entrypoint `src/tinh-nang/episode_compare.py` và kiểm tra cách bố trí code với coach, demo ≤2 phút và đo hiệu quả trên dữ liệu giao. Không tuyên bố đạt +10 từ test synthetic. Có thể đo thời gian kiểm cùng một tập episode trước/sau khi dùng inspector, giữ cùng người/tiêu chí, ghi thời gian thực đo và số lỗi kiểm đúng. Không dùng ảnh VinFast trong slide.

## Kiểm thử

```sh
D28_PACK="$HOME/Desktop/Day28-Simulation/student_pack" python -m pytest -q -rs tests
```

Kiểm thử V2 trên synthetic và bản sao engine gốc. V2 không chỉnh nhãn hoặc dữ liệu đầu vào; so SHA256 trước/sau. Kết quả thực tế VinFast chưa được nghiệm thu.
