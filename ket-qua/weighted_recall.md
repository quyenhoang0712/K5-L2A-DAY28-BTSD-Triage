# Recall có trọng số · BTSD

Nhóm em thống nhất trọng số class 1–5 lần lượt là **1, 1, 1, 2, 2**. Đây là lựa chọn ưu tiên phát hiện class 4 và 5 trong đánh giá. Hai lớp chiếm 1.842/6.816 hộp. Nhân đôi để mức giảm ở hai lớp này hiện rõ hơn trước ảnh hưởng của class 1 có 4.597 hộp. Trọng số thể hiện ưu tiên của nhóm, chưa đo chi phí tai nạn hay rủi ro thực tế.

Recall có trọng số bằng tổng TP từng lớp nhân trọng số chia tổng số nhãn từng lớp nhân cùng trọng số. Cả hai phiên bản dùng lớp của nhãn phát.

| Version | Class | Weight | TP | Label | Weighted TP | Weighted Label |
|---|---|---:|---:|---:|---:|---:|
| v1 | 1 | 1.0 | 3808 | 4597 | 3808 | 4597 |
| v1 | 2 | 1.0 | 202 | 222 | 202 | 222 |
| v1 | 3 | 1.0 | 125 | 155 | 125 | 155 |
| v1 | 4 | 2.0 | 1107 | 1320 | 2214 | 2640 |
| v1 | 5 | 2.0 | 441 | 522 | 882 | 1044 |
| v1 | ALL | — | 5683 | 6816 | 7231 | 8658 |
| v2 | 1 | 1.0 | 3787 | 4597 | 3787 | 4597 |
| v2 | 2 | 1.0 | 202 | 222 | 202 | 222 |
| v2 | 3 | 1.0 | 125 | 155 | 125 | 155 |
| v2 | 4 | 2.0 | 1093 | 1320 | 2186 | 2640 |
| v2 | 5 | 2.0 | 231 | 522 | 462 | 1044 |
| v2 | ALL | — | 5438 | 6816 | 6762 | 8658 |

- v1: weighted recall 7231/8658 (83.52%); ordinary recall 5683/6816 (83.38%); IDSW 49.
- v2: weighted recall 6762/8658 (78.10%); ordinary recall 5438/6816 (79.78%); IDSW 94.

Không quy phần giảm recall cho từng nguyên nhân nếu chưa có thiết kế đối chứng.

V1 đạt 7.231/8.658 = 83,52%. V2 đạt 6.762/8.658 = 78,10%. Chênh lệch −469/8.658 = −5,42 điểm phần trăm. Recall thường giảm 245/6.816 = 3,59 điểm. Chênh lệch hai mức giảm khoảng 1,82 điểm khi tính trước khi làm tròn. Riêng class 5 mất 420/469 đơn vị TP có trọng số. IDSW tăng 45 lần, tính riêng.
