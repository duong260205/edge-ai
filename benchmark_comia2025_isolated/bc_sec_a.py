# -*- coding: utf-8 -*-
"""Bìa, mục lục và các mục 1–5 của báo cáo."""

from __future__ import annotations

from bc_lib import (BRANCH_LABEL, BRANCHES, METRICS, NAVY, PARAMS, PC_DSP_MS,
                    TRAIN_ACC, add_field, bottom_border, bullet, caption, figure,
                    heading, page_break, para, rich, style_run, table, vn)
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt


def cover(doc):
    for _ in range(4):
        para(doc, "", indent=0, space_after=0)
    p = para(doc, "BÁO CÁO KỸ THUẬT", align="center", indent=0, bold=True,
             size=13, color=(0x40, 0x40, 0x40), space_after=18)
    p.paragraph_format.space_before = Pt(60)
    para(doc, "ĐỐI CHỨNG CÓ KIỂM SOÁT PIPELINE NHẬN DẠNG TỪ KHOÁ 6 LỚP",
         align="center", indent=0, bold=True, size=22, color=NAVY,
         space_after=6, line_spacing=1.2)
    para(doc, "TRÊN VI ĐIỀU KHIỂN ESP32-S3", align="center", indent=0,
         bold=True, size=22, color=NAVY, space_after=14, line_spacing=1.2)
    para(doc, "So sánh ba nhánh DSP/CNN với mốc công bố của bài báo COMIA 2025",
         align="center", indent=0, italic=True, size=14, space_after=10)
    p = para(doc, "", indent=0, space_after=24)
    bottom_border(p, size=10)

    for label, value in (
        ("Dữ liệu", "Google Speech Commands v0.02 — 6 lớp × 1.500 mẫu = 9.000 mẫu"),
        ("Thiết bị đích", "Freenove ESP32-S3 WROOM (8 MB Flash, 8 MB PSRAM @ 240 MHz)"),
        ("Thư mục thực nghiệm", "benchmark_comia2025_isolated"),
        ("Phiên bản tài liệu", "1.0 — ngày 17/11/2026"),
    ):
        rich(doc, [(f"{label}: ", True, False), (value, False, False)],
             align="center", indent=0, space_after=4, size=12)
    page_break(doc)


def toc(doc):
    para(doc, "MỤC LỤC", align="center", indent=0, bold=True, size=16,
         color=NAVY, space_after=12)
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(10)
    add_field(p, r'TOC \o "1-2" \h \z \u', "Nhấn F9 để cập nhật mục lục.")
    for run in p.runs:
        style_run(run, size=12)
    para(doc, "Nếu mục lục chưa hiển thị số trang, bấm chuột phải vào mục lục và chọn "
              "Update Field (hoặc Ctrl+A rồi nhấn F9).",
         indent=0, italic=True, size=10, color=(0x59, 0x59, 0x59))
    page_break(doc)


def section_summary(doc):
    heading(doc, "1. Tóm tắt", 1)
    para(doc, "Báo cáo trình bày kết quả đối chứng có kiểm soát ba pipeline nhận dạng "
              "từ khoá (keyword spotting) tiếng Anh 6 lớp, chạy trên vi điều khiển "
              "ESP32-S3, lấy cấu hình công bố trong bài báo COMIA 2025 làm mốc so sánh. "
              "Toàn bộ thực nghiệm được thực hiện trong thư mục cô lập "
              "benchmark_comia2025_isolated, dùng chung một tập dữ liệu, một phép chia "
              "train/validation/test và một chỉ số mẫu duy nhất, nhờ đó khác biệt về độ "
              "chính xác chỉ còn xuất phát từ đặc trưng đầu vào và kiến trúc mạng, không "
              "phải từ dữ liệu hay cách đánh giá.")
    para(doc, "Kết quả chính:")
    bullet(doc, "đạt 93,89% độ chính xác trên 900 mẫu kiểm thử ở dạng lượng tử INT8, "
                "ROC-AUC macro 99,72%, kích thước mô hình 41.320 byte, độ trễ tổng đo "
                "trên ESP32-S3 là 26,832 ms cho một cửa sổ âm thanh 1 giây.",
           bold_lead="Nhánh 1 (20 hệ số MFCC, CNN 1D, 22.582 tham số) ")
    bullet(doc, "đạt 88,67% ở dạng INT8 với mô hình chỉ 9.440 byte (bằng 22,8% kích "
                "thước nhánh 1) và có độ trễ tổng thấp nhất trong ba nhánh: 22,644 ms.",
           bold_lead="Nhánh 2 (13 hệ số MFCC, CNN 1D, 1.398 tham số) ")
    bullet(doc, "chỉ đạt 16,67%, đúng bằng mức đoán ngẫu nhiên của bài toán 6 lớp, và "
                "luôn dự đoán về một lớp duy nhất. Nhánh này chưa dùng được ở trạng thái "
                "hiện tại; nguyên nhân được phân tích ở Mục 9.1.",
           bold_lead="Nhánh 3 (13 dải log-energy, CNN 2D, 13.766 tham số) ")
    bullet(doc, "làm thay đổi độ chính xác không quá 0,34 điểm phần trăm ở cả hai nhánh "
                "hoạt động tốt, xác nhận quy trình lượng tử hoá toàn phần INT8 được cài "
                "đặt đúng và mô hình còn dư biên an toàn sau lượng tử.",
           bold_lead="Lượng tử hoá full-integer INT8 ")
    bullet(doc, "giữ 99,6264% năng lượng của 20 hệ số, vượt mốc yêu cầu 99%; đây là cơ "
                "sở định lượng để chấp nhận việc rút gọn đặc trưng từ 20 xuống 13 hệ số.",
           bold_lead="13 hệ số DCT đầu tiên (C0–C12) ")


def section_context(doc):
    heading(doc, "2. Bối cảnh và mục tiêu", 1)
    para(doc, "Bài báo COMIA 2025 mô tả một kiến trúc kết hợp trích chọn đặc trưng MFCC "
              "và mạng tích chập cho thiết bị biên, hướng tới các lệnh thoại ngắn. Tuy "
              "nhiên, trong phần thực nghiệm của nguồn này nhiều đại lượng định lượng "
              "quan trọng không được công bố: số tham số của mạng CNN, kích thước mô "
              "hình sau lượng tử hoá, thời gian tiền xử lý DSP trên thiết bị, kết quả "
              "theo từng lớp và cả độ chính xác huấn luyện. Vì vậy, một phép so sánh "
              "trực tiếp kiểu “tốt hơn hay kém hơn bài báo” là không thể thực hiện một "
              "cách trung thực.")
    para(doc, "Báo cáo đặt ra ba mục tiêu thay thế, có thể kiểm chứng được:")
    bullet(doc, "dựng lại cấu hình gần nhất với mô tả trong bài báo (20 hệ số MFCC, "
                "CNN 1D) và đo đầy đủ các chỉ số mà bài báo để trống;",
           bold_lead="Thứ nhất, ")
    bullet(doc, "đặt cấu hình đó cạnh hai phương án tối ưu hoá khác (13 hệ số MFCC và "
                "13 dải log-energy) trên cùng một tập dữ liệu, cùng một phép chia, để "
                "lượng hoá chính xác cái giá của việc giảm tài nguyên;",
           bold_lead="Thứ hai, ")
    bullet(doc, "đo trực tiếp trên phần cứng đích thay vì suy đoán từ số liệu trên máy "
                "tính, tách riêng thời gian DSP và thời gian suy luận để biết nút thắt "
                "cổ chai nằm ở đâu.",
           bold_lead="Thứ ba, ")
    para(doc, "Nguyên tắc trình bày: mọi giá trị không được nêu trong nguồn thực nghiệm "
              "của bài báo đều được ghi là “Không công bố”. Báo cáo không nội suy, không "
              "ước lượng thay cho bài báo, và không dùng các con số đó để tạo lợi thế so "
              "sánh.")


def section_method(doc):
    heading(doc, "3. Phương pháp đối chứng", 1)

    heading(doc, "3.1. Dữ liệu và phép chia", 2)
    para(doc, "Dữ liệu là Google Speech Commands v0.02, được lọc còn sáu lớp: năm lệnh "
              "điều hướng/dừng (backward, forward, left, right, stop) và một lớp nhiễu "
              "nền (noise). Mỗi lớp lấy đúng 1.500 mẫu, tổng cộng 9.000 mẫu, nhằm loại "
              "bỏ ảnh hưởng của mất cân bằng lớp lên các chỉ số macro. Mỗi mẫu được "
              "chuẩn hoá về 16 kHz, độ dài 1 giây (16.000 điểm, kiểu float32) và chuẩn "
              "hoá biên độ đỉnh. Lớp noise được sinh từ các bản ghi _background_noise_ "
              "của bộ dữ liệu gốc, cùng độ dài và cùng mức biên độ với các lớp lệnh.")
    para(doc, "Phép chia phân tầng theo lớp với seed 42 cho tỉ lệ 80/10/10. Chỉ số mẫu "
              "của cả ba tập được lưu một lần trong dataset_9000.npz và cả ba nhánh đọc "
              "lại đúng chỉ số đó, nên không có chuyện một nhánh được đánh giá trên tập "
              "dễ hơn. Thư mục dataset/ của dự án chính không bị đọc hoặc ghi trong suốt "
              "quá trình.")
    table(doc,
          ["Tập", "Số mẫu", "Tỉ lệ", "Số mẫu mỗi lớp", "Vai trò"],
          [["Train", "7.200", "80%", "1.200", "Huấn luyện trọng số"],
           ["Validation", "900", "10%", "150", "Theo dõi trong huấn luyện"],
           ["Test", "900", "10%", "150", "Đánh giá cuối cùng, dùng chung"]],
          [3.0, 2.6, 2.0, 3.6, 4.8],
          cap="Bảng 1. Phân bố dữ liệu sau phép chia phân tầng, seed 42.",
          note="Tổng 9.000 mẫu; mỗi lớp đúng 1.500 mẫu nên bài toán 6 lớp có xác suất "
               "đoán ngẫu nhiên là 16,67%.", keep_together=True)

    heading(doc, "3.2. Ba nhánh thực nghiệm", 2)
    para(doc, "Ba nhánh khác nhau ở khâu trích chọn đặc trưng và ở kiến trúc mạng, còn "
              "lại dùng chung dữ liệu, chung bộ tối ưu và chung quy trình lượng tử hoá.")
    table(doc,
          ["Thành phần", "Nhánh 1 — tái hiện bài báo",
           "Nhánh 2 — chuẩn Edge Impulse", "Nhánh 3 — tối ưu ESP-DSP"],
          [["Đặc trưng",
            "20 MFCC, DCT-II trực giao\n40 frame × 280 mẫu, hop 400\nHamming, FFT 256, 40 Mel, "
            "pre-emphasis 0,96",
            "13 MFCC, DCT-II trực giao\n31 frame × 512 mẫu, hop 512\nHann, FFT 512, 32 Mel",
            "13 dải log-energy, không DCT\n32 frame × 512 mẫu, hop 512\nHann, FFT 512, "
            "13 dải × 19 bin"],
           ["Tensor vào", "(40, 20)", "(31, 13)", "(32, 13, 1)"],
           ["Kiến trúc CNN",
            "Conv1D 16-32-64-64, BatchNorm + ReLU, MaxPool 2, Dropout 0,35",
            "Conv1D 8-16, MaxPool 2, Dropout 0,25",
            "Conv2D 8-16, MaxPool 2, Dense 32, Dropout 0,25"],
           ["Tham số", "22.582", "1.398", "13.766"]],
          [2.9, 4.5, 4.2, 4.4],
          cap="Bảng 2. Cấu hình ba nhánh thực nghiệm.",
          font_size=9.5)

    heading(doc, "3.3. Quy trình huấn luyện và lượng tử hoá", 2)
    para(doc, "Mỗi nhánh được huấn luyện 15 epoch bằng Adam, batch size 32, hàm mất mát "
              "sparse categorical cross-entropy, trên đúng tập train 7.200 mẫu và theo "
              "dõi bằng tập validation. Sau huấn luyện, mô hình float được đánh giá trên "
              "tập test, rồi chuyển sang lượng tử hoá toàn phần INT8: tham số tối ưu của "
              "bộ chuyển đổi TFLite được bật, tập dữ liệu đại diện gồm 200 mẫu lấy từ "
              "tập train, kiểu dữ liệu vào và ra đều là int8. Mô hình INT8 được đánh giá "
              "lại trên cùng tập test bằng tf.lite.Interpreter, sau đó xuất ra tệp "
              ".tflite và mảng C để nhúng thẳng vào firmware.")
    para(doc, "Độ trễ trên máy tính (cột “PC” ở Bảng 4) được đo bằng "
              "tf.lite.Interpreter với bộ giải toán tham chiếu BUILTIN_REF, chia cho số "
              "mẫu. Con số này chỉ dùng để so sánh tương đối giữa các nhánh trên cùng "
              "một CPU; nó không dùng để suy ra hành vi trên vi điều khiển, bởi kiến "
              "trúc vi xử lý và bộ nhớ khác hẳn.")

    heading(doc, "3.4. Thiết bị đo và cách đo", 2)
    para(doc, "Thiết bị đích là board Freenove ESP32-S3 WROOM, chip QFN56 phiên bản 0.2, "
              "8 MB flash, 8 MB PSRAM, xung nhịp 240 MHz. Mỗi mô hình được chạy 10 lần "
              "liên tiếp trên cùng một cửa sổ âm thanh, kết quả lấy trung bình. Thời "
              "gian được tách thành hai thành phần: dsp_ms là tiền xử lý tín hiệu (chia "
              "frame, cửa sổ, FFT, lọc Mel, DCT hoặc tổng dải), infer_ms là thời gian "
              "chạy TFLite Micro, còn total_latency_ms là tổng hai phần. Bộ nhớ được "
              "báo cáo qua model_bytes (kích thước mô hình) và arena_used_bytes (vùng "
              "tensor arena thực tế được cấp phát).")


def section_parseval(doc):
    heading(doc, "4. Kiểm chứng năng lượng Parseval cho việc rút gọn hệ số", 1)
    para(doc, "Việc giảm số hệ số MFCC từ 20 xuống 13 chỉ chấp nhận được nếu phần thông "
              "tin bị bỏ đi là nhỏ. Phép biến đổi DCT-II chuẩn hoá trực giao bảo toàn "
              "năng lượng (đẳng thức Parseval), nên phần năng lượng tích luỹ trong 13 hệ "
              "số đầu chính là tỉ lệ thông tin còn giữ lại, và phần còn thiếu là chặn "
              "dưới của sai số biểu diễn mà mọi mô hình phía sau đều phải chịu.")
    para(doc, "Đo trên toàn bộ 9.000 mẫu, tỉ lệ năng lượng của C0–C12 so với C0–C19 là "
              "99,6264%, tức vượt mốc yêu cầu 99% (Hình 1). Đường cong bão hoà rất nhanh "
              "sau hệ số thứ 12: sáu hệ số còn lại chỉ đóng góp thêm khoảng 0,37 điểm "
              "phần trăm năng lượng. Nói cách khác, việc giữ 20 hệ số không mang lại "
              "thông tin đáng kể so với 13 hệ số, nhưng lại làm tensor đầu vào lớn hơn "
              "35% theo trục hệ số.")
    figure(doc, "mfcc_energy_proof.png", 14.5,
           "Hình 1. Tỉ lệ năng lượng Parseval tích luỹ theo số hệ số DCT/MFCC, đo trên "
           "9.000 mẫu. Đường đỏ đánh dấu mốc 13 hệ số (99,63%), đường xanh là yêu cầu 99%.")
    para(doc, "Cần phân biệt hai đại lượng: 0,37% là năng lượng bị mất khi biểu diễn "
              "tín hiệu, còn mức suy giảm độ chính xác thực tế khi chuyển từ nhánh 1 "
              "sang nhánh 2 là 5,2 điểm phần trăm (Mục 5). Phần chênh lệch lớn hơn nhiều "
              "so với 0,37% đến từ dung lượng mô hình bị thu nhỏ 16 lần (22.582 xuống "
              "1.398 tham số), chứ không phải từ việc bỏ bảy hệ số.")


def section_results_pc(doc):
    heading(doc, "5. Kết quả trên máy tính", 1)
    heading(doc, "5.1. Độ chính xác và các chỉ số phân loại", 2)
    para(doc, "Bảng 3 trình bày các chỉ số trên tập test 900 mẫu, tính cho cả mô hình "
              "float và mô hình INT8. Mọi chỉ số đều là trung bình macro trên sáu lớp, "
              "riêng accuracy là tỉ lệ dự đoán đúng trên toàn tập.")
    rows = []
    for name in BRANCHES:
        f, q = METRICS[name]["float"], METRICS[name]["int8"]
        rows.append([
            BRANCH_LABEL[name].replace("\n", " "),
            f"{vn(f['accuracy'])} / {vn(q['accuracy'])}",
            f"{vn(f['precision'])} / {vn(q['precision'])}",
            f"{vn(f['recall'])} / {vn(q['recall'])}",
            f"{vn(f['f1'])} / {vn(q['f1'])}",
            f"{vn(f['auc'])} / {vn(q['auc'])}",
        ])
    table(doc,
          ["Nhánh", "Accuracy", "Precision", "Recall", "Macro F1", "ROC-AUC"],
          rows, [4.0, 2.6, 2.5, 2.3, 2.3, 2.4],
          cap="Bảng 3. Chỉ số trên tập test (%), dạng “float / INT8”.",
          font_size=10,
          keep_together=True,
          note="Macro F1 và ROC-AUC tính theo one-vs-rest trên sáu lớp; test gồm 900 "
               "mẫu, 150 mẫu mỗi lớp.")

    heading(doc, "5.2. Chi phí tài nguyên và thời gian trên máy tính", 2)
    rows = []
    for name in BRANCHES:
        f, q = METRICS[name]["float"], METRICS[name]["int8"]
        rows.append([
            BRANCH_LABEL[name].replace("\n", " "),
            f"{PARAMS[name]:,}".replace(",", "."),
            f"{METRICS[name]['size_bytes']:,}".replace(",", "."),
            f"{TRAIN_ACC[name]:.2f}".replace(".", ","),
            vn(PC_DSP_MS[name], 3),
            f"{vn(f['infer_ms'], 3)} / {vn(q['infer_ms'], 3)}",
        ])
    table(doc,
          ["Nhánh", "Tham số", "Kích thước INT8 (byte)", "Acc. train (%)",
           "DSP PC (ms/mẫu)", "Suy luận PC (ms/mẫu)"],
          rows, [3.9, 2.1, 3.1, 2.3, 2.3, 2.7],
          cap="Bảng 4. Chi phí mô hình và thời gian đo trên máy tính.",
          font_size=9.5,
          keep_together=True,
          note="DSP PC là thời gian trích chọn đặc trưng bằng NumPy; suy luận PC là thời "
               "gian tf.lite.Interpreter chia cho số mẫu, dạng “float / INT8”.")

    para(doc, "Ba quan sát rút ra từ Bảng 3 và Bảng 4:")
    bullet(doc, "Nhánh 1 vượt nhánh 2 khoảng 5,2 điểm accuracy và 4,7 điểm macro F1, "
                "nhưng đổi lại cần mô hình lớn gấp 4,4 lần (41.320 so với 9.440 byte), "
                "16 lần số tham số và thời gian suy luận trên máy tính lớn gấp 5 lần. "
                "Đây là đánh đổi hợp lý chỉ khi ngân sách bộ nhớ còn dư.",
           bold_lead="Khoảng cách độ chính xác giữa nhánh 1 và nhánh 2 là có thật nhưng có giá. ")
    bullet(doc, "Chênh lệch float so với INT8 lần lượt là +0,11; −0,33 điểm ở nhánh 1 và "
                "nhánh 2, tức dưới 0,35 điểm phần trăm. Riêng nhánh 1, bản INT8 nhích "
                "cao hơn bản float; đây là hiệu ứng nhiễu chuẩn hoá thường gặp của lượng "
                "tử hoá, không phải cải thiện thực chất, và không nên diễn giải như một "
                "kết quả có ý nghĩa.",
           bold_lead="Lượng tử hoá INT8 gần như miễn phí về độ chính xác. ")
    bullet(doc, "Accuracy train của nhánh 1 là 90,21% trong khi accuracy test là 93,78% "
                "— nghịch lý thường gặp khi tập train nhỏ hơn và khó hơn tập test, kết "
                "hợp với tác dụng chuẩn hoá của Dropout 0,35 và BatchNorm. Hiện tượng "
                "này cho thấy mô hình chưa overfit và còn dư địa tăng epoch, nhưng cũng "
                "cảnh báo rằng accuracy train không phải thước đo tin cậy ở đây.",
           bold_lead="Nhánh 1 chưa overfit. ")
