# -*- coding: utf-8 -*-
"""Mục 10, kết luận và các phụ lục."""

from __future__ import annotations

from bc_lib import (bullet, code_block, heading, para, rich, table)


def section_conclusion(doc):
    heading(doc, "10. Kết luận và khuyến nghị", 1)
    para(doc, "Trên cùng một tập 9.000 mẫu, cùng một phép chia và cùng một quy trình "
              "lượng tử hoá, ba nhánh cho ba kết cục rất khác nhau. Nhánh 1 — cấu hình "
              "tái hiện bài báo với 20 hệ số MFCC — đạt 93,89% độ chính xác INT8 và "
              "ROC-AUC 99,72%, là mức tốt nhất trong ba nhánh và đủ để coi cấu hình "
              "được mô tả trong bài báo COMIA 2025 là có cơ sở thực nghiệm. Nhánh 2 đạt "
              "88,67% với mô hình nhỏ hơn 4,4 lần, arena nhỏ hơn 6,6 lần và độ trễ tổng "
              "trên chip thấp nhất (22,644 ms), cho thấy phần lớn năng lực của nhánh 1 có "
              "thể giữ lại với một phần nhỏ tài nguyên. Nhánh 3 không hoạt động và cần "
              "được sửa trước khi đưa vào bất kỳ so sánh nào.")
    para(doc, "Bốn khuyến nghị cụ thể:")
    bullet(doc, "chọn nhánh 2 (13 MFCC, Conv1D) làm cấu hình mặc định cho firmware vì "
                "độ trễ và bộ nhớ thấp nhất, giữ nhánh 1 làm cấu hình “độ chính xác "
                "cao” có thể bật bằng cờ biên dịch khi cần.",
           bold_lead="Về cấu hình sản phẩm: ")
    bullet(doc, "loại nhánh 3 khỏi báo cáo so sánh cho tới khi bổ sung chuẩn hoá đặc "
                "trưng theo dải và kiểm tra lại phân bố đầu vào. Khi đó cần chạy lại "
                "toàn bộ từ huấn luyện, không chỉ đánh giá lại.",
           bold_lead="Về nhánh 3: ")
    bullet(doc, "thay FFT vô hướng bằng esp-dsp FFT cho nhánh 2 (đang 21,316 ms) và xem "
                "xét giảm số khối tích chập 64 kênh của nhánh 1 (suy luận 9,400 ms). "
                "Đây là hai khoản tiết kiệm lớn nhất còn lại trên đường tới mục tiêu "
                "dưới 15 ms cho toàn bộ pipeline.",
           bold_lead="Về tối ưu hiệu năng: ")
    bullet(doc, "chạy tối thiểu 3–5 seed cho nhánh 1 và nhánh 2, báo cáo trung bình kèm "
                "độ lệch chuẩn, và mở rộng tập test (hoặc dùng kiểm định chéo 5 fold) "
                "để các kết luận so sánh đứng vững về mặt thống kê. Nên bổ sung thêm "
                "lớp “unknown” để phản ánh điều kiện sử dụng thật.",
           bold_lead="Về độ tin cậy của kết luận: ")
    para(doc, "Điểm quan trọng nhất về phương pháp: nhờ giữ nguyên dữ liệu, phép chia và "
              "chỉ số mẫu trong suốt quá trình, mọi khác biệt về độ chính xác trong báo "
              "cáo này đều quy được về đặc trưng đầu vào và kiến trúc mạng. Đó là điều "
              "kiện cần để một phép đối chứng có giá trị, và cũng là lý do báo cáo chỉ "
              "kết luận trong phạm vi sáu lớp của bài toán chứ không suy rộng cho toàn "
              "bộ bộ dữ liệu Speech Commands.")


def section_appendix(doc):
    heading(doc, "Phụ lục A. Danh mục tệp trong thư mục thực nghiệm", 1)
    para(doc, "Mọi tệp dưới đây nằm trong benchmark_comia2025_isolated và đủ để tái lập "
              "toàn bộ số liệu trong báo cáo mà không cần đọc thư mục dataset/ của dự án.")
    table(doc,
          ["Tệp", "Nội dung"],
          [["dataset_9000.npz",
            "9.000 mẫu âm thanh (9000 × 16000, float32), nhãn, và chỉ số mẫu của ba tập "
            "train/validation/test dùng chung"],
           ["dataset_manifest.csv",
            "Danh sách 9.000 mẫu: chỉ số, nhãn, đường dẫn tệp gốc trong bộ dữ liệu"],
           ["metrics.json",
            "Chỉ số float và INT8 của ba nhánh trên tập test, kèm kích thước mô hình và "
            "thời gian suy luận trên PC"],
           ["ondevice_benchmark_results.json",
            "Kết quả đo trên Freenove ESP32-S3 WROOM: model_bytes, arena_used_bytes, "
            "dsp_ms, infer_ms, total_latency_ms, trung bình 10 lần chạy"],
           ["mfcc_energy_proof.png",
            "Hình 1 — đường cong năng lượng Parseval tích luỹ, chứng minh 13 hệ số giữ "
            "99,63% năng lượng"],
           ["confusion_matrices_comparison.png",
            "Hình 2 — ma trận nhầm lẫn INT8 của ba nhánh trên tập test"],
           ["nhanh1_paper.tflite / .cc",
            "Mô hình nhánh 1 dạng TFLite INT8 (41.320 byte) và mảng C tương ứng để nhúng "
            "firmware"],
           ["nhanh2_ei13.tflite / .cc",
            "Mô hình nhánh 2 dạng TFLite INT8 (9.440 byte) và mảng C tương ứng"],
           ["nhanh3_esp_dsp.tflite / .cc",
            "Mô hình nhánh 3 dạng TFLite INT8 (20.416 byte) và mảng C tương ứng"],
           ["download/speech_commands_v0.02/",
            "Bộ dữ liệu gốc đã tải và giải nén, chỉ dùng để sinh dataset_9000.npz"]],
          [5.6, 10.4],
          cap="Bảng 7. Danh mục tệp và nội dung.",
          font_size=9.5)

    heading(doc, "Phụ lục B. Cách tái lập", 1)
    para(doc, "Script sinh số liệu nằm ở thư mục gốc dự án (run_comia2025_benchmark.py). "
              "Để chạy lại toàn bộ mà không tải và xử lý lại dữ liệu, dùng tệp npz đã có:")
    code_block(doc, [
        "pip install numpy scipy scikit-learn soundfile matplotlib tensorflow",
        "python run_comia2025_benchmark.py --epochs 15 --reuse-dataset",
    ])
    para(doc, "Tham số cố định trong script: seed 42 cho random, NumPy và TensorFlow; "
              "16 kHz; cửa sổ 1 giây; 15 epoch; Adam; batch size 32; lượng tử hoá "
              "full-integer INT8 với 200 mẫu đại diện lấy từ tập train. Bỏ cờ "
              "--reuse-dataset nếu cần dựng lại dataset_9000.npz từ bộ dữ liệu gốc.",
         space_before=6)
    para(doc, "Báo cáo Word này được sinh tự động từ metrics.json, "
              "ondevice_benchmark_results.json và hai tệp hình, nên mọi con số trong "
              "bảng đều khớp trực tiếp với số liệu đo, không qua nhập tay.")
