# Báo cáo đối chứng COMIA 2025 (isolated)

Dataset: Speech Commands v0.02, 6 lớp x 1.500 = 9.000 mẫu; split 80/10/10, seed 42.
Mọi nhánh dùng cùng chỉ số mẫu trong `dataset_9000.npz`; thư mục `dataset/` của dự án không bị sửa.

**Parseval C0..C12 / C0..C19:** 99.6264%. Đạt mốc >99%.

| Tiêu chí | Số liệu gốc bài báo COMIA 2025 | Nhánh 1 | Nhánh 2 | Nhánh 3 |
|---|---|---|---|---|
| Hệ số / tensor đầu vào | 20 / Không công bố đầy đủ | 20 / (40,20) | 13 / (31,13) | 13 / (32,13,1) |
| DSP MACs/FLOPs (ước tính) | Không có trong bài báo | 40*256 FFT + Mel | 31*512 FFT + Mel | 32*512 rFFT + 32*13*19 |
| Thời gian DSP (ms/cửa sổ) | Không công bố | 2.414 | 1.597 | 0.560 |
| CNN parameters | Không công bố | 22582 | 1398 | 13766 |
| INT8 bytes / RAM (xấp xỉ tensor arena) | Không công bố | 41320 / cần đo ESP32 | 9440 / cần đo ESP32 | 20416 / cần đo ESP32 |
| Accuracy train (%) | Không công bố | 90.21 | 83.81 | 15.11 |
| Accuracy test Float / INT8 (%) | Không công bố | 93.78 / 93.89 | 89.00 / 88.67 | 16.67 / 16.67 |
| Precision Macro Float / INT8 (%) | Không công bố | 94.61 / 94.64 | 89.36 / 89.19 | 2.78 / 2.78 |
| Recall Macro Float / INT8 (%) | Không công bố | 93.78 / 93.89 | 89.00 / 88.67 | 16.67 / 16.67 |
| Macro F1 Float / INT8 (%) | Không công bố | 93.85 / 93.95 | 89.06 / 88.76 | 4.76 / 4.76 |
| ROC-AUC Macro Float / INT8 (%) | Không công bố | 99.69 / 99.72 | 98.55 / 98.53 | 50.00 / 50.00 |

Các giá trị `Không công bố` là chủ ý: không suy đoán số liệu gốc khi bài báo không nêu trong nguồn thực nghiệm.
Xem `mfcc_energy_proof.png` và `confusion_matrices_comparison.png` để phân tích trực quan.
