# Cắt lát và thời gian · BTSD

Nhóm em dùng cùng hàng nhãn ở hai phiên bản và đếm TP khi lab_match ≥ 0. Class theo nhãn, số điểm theo support.csv với src=label. Đầu, giữa, cuối chia theo chỉ số frame tại n//3 và 2n//3 trong từng sequence. Lát dưới 30 hộp có ít mẫu. Hàng missing có 0 hộp nên không tính tỷ lệ.

Khoảng cách = hypot(x,y); gần gap = frame g−2..g+1, với g là frame ngay sau khoảng đứt; các nhóm còn lại là phần bù. Các chiều cắt khác nhau có thể chồng lấp; không cộng tổn thất qua các chiều.

| Scope | Dimension | Slice | V1 TP/Label | V2 TP/Label | Δ điểm % | Δ TP |
|---|---|---|---|---|---:|---:|
| pooled | class | 1 | 3808/4597 (82.84%) | 3787/4597 (82.38%) | -0.46 | -21 |
| pooled | class | 2 | 202/222 (90.99%) | 202/222 (90.99%) | +0.00 | +0 |
| pooled | class | 3 | 125/155 (80.65%) | 125/155 (80.65%) | +0.00 | +0 |
| pooled | class | 4 | 1107/1320 (83.86%) | 1093/1320 (82.80%) | -1.06 | -14 |
| pooled | class | 5 | 441/522 (84.48%) | 231/522 (44.25%) | -40.23 | -210 |
| pooled | distance_m | 0–<10 | 492/533 (92.31%) | 486/533 (91.18%) | -1.13 | -6 |
| pooled | distance_m | 10–<20 | 1044/1171 (89.15%) | 946/1171 (80.79%) | -8.37 | -98 |
| pooled | distance_m | 20–<40 | 2234/2660 (83.98%) | 2101/2660 (78.98%) | -5.00 | -133 |
| pooled | distance_m | >=40 | 1913/2452 (78.02%) | 1905/2452 (77.69%) | -0.33 | -8 |
| pooled | lidar_points | <8 | 73/888 (8.22%) | 71/888 (8.00%) | -0.23 | -2 |
| pooled | lidar_points | 8–19 | 1010/1077 (93.78%) | 985/1077 (91.46%) | -2.32 | -25 |
| pooled | lidar_points | 20–39 | 1052/1156 (91.00%) | 980/1156 (84.78%) | -6.23 | -72 |
| pooled | lidar_points | >=40 | 3548/3695 (96.02%) | 3402/3695 (92.07%) | -3.95 | -146 |
| pooled | lidar_points | missing | 0/0 (N/A) | 0/0 (N/A) | N/A | +0 |
| pooled | position | first | 2427/2758 (88.00%) | 2310/2758 (83.76%) | -4.24 | -117 |
| pooled | position | middle | 1808/2174 (83.16%) | 1722/2174 (79.21%) | -3.96 | -86 |
| pooled | position | last | 1448/1884 (76.86%) | 1406/1884 (74.63%) | -2.23 | -42 |
| pooled | gap | near | 968/1077 (89.88%) | 923/1077 (85.70%) | -4.18 | -45 |
| pooled | gap | other | 4715/5739 (82.16%) | 4515/5739 (78.67%) | -3.48 | -200 |


## Lát nào giảm nhiều nhất?

Class 5 giảm 40,23 điểm phần trăm và mất 210/245 lượt khớp ròng. Class 2 và 3 giữ nguyên. Khoảng 10–<20 m giảm mạnh nhất theo tỷ lệ (8,37 điểm), còn 20–<40 m mất nhiều TP nhất theo khoảng cách (133). Nhóm em ưu tiên đối chiếu class 5 theo cự ly và điểm trước khi quy lỗi cho mô hình.

## Lát nào yếu ở cả hai bản?

Dưới 8 điểm, cả hai chỉ đạt khoảng 8% recall. Cần kiểm che khuất và vị trí nhãn. Ở ≥40 điểm, V2 vẫn mất 146 TP. Thiếu điểm không giải thích được toàn bộ suy giảm.

## Vị trí và khoảng đứt

Cuối sequence có recall V2 thấp nhất (74,63%) nhưng đầu sequence giảm mạnh nhất (4,24 điểm). Gần khoảng đứt giảm 4,18 điểm so với 3,48 điểm ở phần còn lại. Ngoài khoảng đứt vẫn mất 200/245 TP. Cần kiểm log reset và so nhóm cùng lớp, cự ly trước khi kết luận PRC.

## Kiểm tra class 5 theo sequence

| Sequence | V1 | V2 | Chênh TP |
|---|---|---|---:|
| sequence_01 | 132/151 (87,42%) | 59/151 (39,07%) | −73 |
| sequence_02 | 96/108 (88,89%) | 45/108 (41,67%) | −51 |
| sequence_03 | 70/94 (74,47%) | 34/94 (36,17%) | −36 |
| sequence_04 | 59/73 (80,82%) | 28/73 (38,36%) | −31 |
| sequence_05 | 84/96 (87,50%) | 65/96 (67,71%) | −19 |

Cả năm sequence đều giảm. Sequence_01 mất nhiều lượt khớp nhất, còn sequence_03 có recall V2 thấp nhất.
