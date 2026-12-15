# Quyết định · BTSD

Nhóm em đề xuất **HOLD V2**, giữ V1 làm mốc so sánh. Các điều kiện sau là tiêu chí nhóm đề xuất để đánh giá lại trên cùng tập và cùng giao thức. Coach và đội mô hình cần thống nhất trước vòng tiếp theo.

| Đối tượng | Quyết định | Căn cứ | Điều kiện và việc cần làm |
|---|---|---|---|
| V2 trên 5 sequence | HOLD | Recall 83,38% còn 79,78% (giảm 245/6.816). Precision 5.683/5.869 còn 5.438/5.673 (96,83% còn 95,86%). Recall trọng số 83,52% còn 78,10%. | Đội mô hình đối chiếu trước và sau lọc trên 245 hàng chỉ khớp V1. Đo lại recall, precision và recall trọng số, yêu cầu ít nhất bằng V1 theo phân số gốc. |
| Class 5 | HOLD | 441/522 còn 231/522. Cả năm sequence đều giảm. Riêng sequence_01 mất 73/151. | Tách theo cự ly và support, kiểm nhãn bất đồng độc lập. Mục tiêu ít nhất 441/522 trên tập gốc, kiểm thêm tập độc lập. |
| Theo dõi | HOLD | IDSW 49 lên 94, Frag 207 lên 225. Đầu sequence giảm 4,24 điểm. Ngoài vùng gap mất 200/245 TP. | Đội tracking kiểm ID qua đoạn mất ghép, đối chiếu reset với timestamp. Mục tiêu IDSW ≤49 và Frag ≤207. |
| Nhãn và dữ liệu | HOLD kết luận về chất lượng sau sửa | Dưới 8 điểm, recall V1 73/888 và V2 71/888. T5 có 7 thao tác được nhóm duyệt, chưa có điểm coach. | QC đối chứng XYZ và quy ước yaw. Giữ nguyên bộ gốc, báo riêng đánh giá trên nhãn đã kiểm nếu được phép. |

Khoảng 10–<20 m giảm 8,37 điểm, trong khi 20–<40 m mất 133 lượt khớp. Các lát chồng nhau. Không cộng thiệt hại qua các chiều hoặc dùng tỷ lệ 22 MDL, 10 SNS, 8 LBL, 0 PRC trong 40 episode để phân bổ 245 hộp. Mẫu phân tầng và thiếu ground truth sạch giới hạn suy luận nguyên nhân. Các điều kiện trên chỉ mở lại đánh giá, chưa tự động cho phép phát hành.
