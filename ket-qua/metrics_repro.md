# Tái lập số liệu · BTSD

Nguồn REAL, lượt 20261215-105319-523897. Nhóm em đối chiếu metrics.csv với report_comparison.csv. Hai lệnh tham chiếu của template để tái lập giao thức như sau. Hồ sơ này sử dụng kết quả lưu sẵn.

```sh
python -m evalkit --metrics all --v1
python -m evalkit --metrics all
```

## Giao thức và số đo theo sequence

BEV IoU ≥ 0,3; greedy; không xét class khi matching; cộng tử số/mẫu số rồi chia. IDSW theo lần khớp trước. Nhãn phát không phải ground truth sạch.

| Version | Sequence | Recall TP/Label | Precision TP/Pred | FN | FP | IDSW | Frag |
|---|---|---|---|---:|---:|---:|---:|
| v1 | sequence_01 | 1431/1662 (86.10%) | 1431/1450 (98.69%) | 231 | 19 | 18 | 57 |
| v1 | sequence_02 | 987/1079 (91.47%) | 987/987 (100.00%) | 92 | 0 | 0 | 26 |
| v1 | sequence_03 | 869/1155 (75.24%) | 869/1006 (86.38%) | 286 | 137 | 12 | 33 |
| v1 | sequence_04 | 1110/1422 (78.06%) | 1110/1125 (98.67%) | 312 | 15 | 10 | 50 |
| v1 | sequence_05 | 1286/1498 (85.85%) | 1286/1301 (98.85%) | 212 | 15 | 9 | 41 |
| v1 | pooled | 5683/6816 (83.38%) | 5683/5869 (96.83%) | 1133 | 186 | 49 | 207 |
| v2 | sequence_01 | 1350/1662 (81.23%) | 1350/1378 (97.97%) | 312 | 28 | 25 | 62 |
| v2 | sequence_02 | 931/1079 (86.28%) | 931/941 (98.94%) | 148 | 10 | 11 | 32 |
| v2 | sequence_03 | 825/1155 (71.43%) | 825/969 (85.14%) | 330 | 144 | 22 | 34 |
| v2 | sequence_04 | 1071/1422 (75.32%) | 1071/1099 (97.45%) | 351 | 28 | 20 | 54 |
| v2 | sequence_05 | 1261/1498 (84.18%) | 1261/1286 (98.06%) | 237 | 25 | 16 | 43 |
| v2 | pooled | 5438/6816 (79.78%) | 5438/5673 (95.86%) | 1378 | 235 | 94 | 225 |

Recall v2−v1: -3.59 điểm %. IDSW: +45.

Đối chiếu thẻ công bố: 108/108 trường khớp (tolerance tỷ lệ 0,05 điểm %).
- Công bố trực tiếp: 84/84 khớp.
- Suy ra từ số đếm công bố (FN/FP): 24/24 khớp.
## Gộp 5 sequence

| Chỉ số | Bản | Công bố | Nhóm đo | Chênh sau làm tròn | Căn cứ |
|---|---|---:|---:|---:|---|
| Recall | V1 | 83,38% | 83,38% | 0 | 5683/6816 |
| Recall | V2 | 79,78% | 79,78% | 0 | 5438/6816 |
| Precision | V1 | 96,83% | 96,83% | 0 | 5683/5869 |
| Precision | V2 | 95,86% | 95,86% | 0 | 5438/5673 |
| IDSW | V1 | 49 | 49 | 0 | 18+0+12+10+9 |
| IDSW | V2 | 94 | 94 | 0 | 25+11+22+20+16 |
| Frag | V1 | 207 | 207 | 0 | 57+26+33+50+41 |
| Frag | V2 | 225 | 225 | 0 | 62+32+34+54+43 |

Mỗi lần ID dự đoán khác lần khớp gần nhất trên cùng track nhãn làm tăng IDSW. Frag cộng số đoạn khớp liên tiếp trừ một trên từng track, tối thiểu bằng 0. Nhóm em tính chênh lệch từ phân số gốc trước khi làm tròn. Trên cùng hàng nhãn, 5.438 hộp khớp cả hai, 245 chỉ khớp V1, 0 chỉ khớp V2 và 1.133 cùng không khớp.
