# Báo cáo gửi đội mô hình · BTSD

## Kết luận ngắn

Nhóm em đề xuất **HOLD V2** vì mất 245 lượt khớp và tăng 45 lần đổi ID. Class 5 chiếm 210 lượt mất khớp, cần kiểm trước khi phát hành.

## Suy giảm recall và phân loại nguyên nhân

Trên 5 sequence, 300 frame, nhóm em khớp 108/108 trường đối chiếu. Recall V1 đạt 5.683/6.816 (83,38%), V2 đạt 5.438/6.816 (79,78%), giảm 3,59 điểm phần trăm theo số gốc. Precision giảm từ 96,83% xuống 95,86%. Frag tăng từ 207 lên 225.

| Nguyên nhân | Episode trong mẫu V2 | Mẫu số |
|---|---:|---:|
| MDL | 22 | 40 |
| LBL | 8 | 40 |
| SNS | 10 | 40 |
| PRC | 0 | 40 |

Mẫu ưu tiên một số loại lỗi trong 1.009 episode V2. Cùng hàng nhãn có 245 hộp chỉ khớp V1 và 0 chỉ khớp V2. Nhóm em chưa đủ chứng cứ để quy phần chênh lệch cho từng nguyên nhân.

## Căn cứ sửa nhãn

Dòng 1–5 của fixes.csv đảo yaw theo hai biên sau bù ego và hướng chuyển động. Hộp đối xứng khi quay π nên cần kiểm xe lùi. Dòng 6–7 đổi class trên 15 hàng theo kích thước và nhóm tham chiếu khác sequence. Cả 20 hàng có support dương, 17 có điểm BEV. Chưa có điểm khôi phục từ coach.

## Phát hiện

| # | Nguyên nhân cần kiểm | Bằng chứng | Khuyến nghị | Ưu tiên |
|---|---|---|---|---|
| 1 | MDL hoặc nhãn class 5 | 441/522 còn 231/522. Khoảng 10–<20 m giảm 8,37 điểm | So cùng hộp theo lớp và cự ly | P0 |
| 2 | SNS hoặc hộp lệch | Dưới 8 điểm chỉ khớp 73/888 và 71/888 | Kiểm che khuất, biên hộp | P1 |
| 3 | Theo dõi hoặc PRC | Đầu sequence giảm 4,24 điểm, cuối giảm 2,23. Gần gap giảm 4,18, ngoài gap 3,48 | Kiểm log reset và nối ID | P1 |

## Recall có trọng số theo class

Nhóm em chọn 1, 1, 1, 2, 2 cho class 1–5 để tăng ảnh hưởng của class 4–5 trước số đông class 1.

| Bản | TP có trọng số | Tổng trọng số | Recall |
|---|---:|---:|---:|
| V1 | 7.231 | 8.658 | 83,52% |
| V2 | 6.762 | 8.658 | 78,10% |

Mức giảm là 5,42 điểm so với 3,59 điểm thông thường. IDSW tăng riêng từ 49 lên 94.

## Quyết định HOLD

Đánh giá lại khi phục hồi class 5 và độ ổn định ID theo [tiêu chí](../../ket-qua/decision.md). Nhãn phát chưa được xác minh độc lập.

Nhóm em dùng AI hỗ trợ viết công cụ local và tổng hợp số liệu. Nhóm kiểm lại bằng số đếm, đối chứng LiDAR và trình kiểm chính thức.
