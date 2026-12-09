# -*- coding: utf-8 -*-
"""Bìa, mục lục, Chương 0–4 của tài liệu hướng dẫn đọc code."""

from __future__ import annotations

from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt

from day_lib import (NAVY, bullet, callout, code_box, expl, heading, page_break,
                     para, table)


def add_field(paragraph, instruction, placeholder=""):
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f" {instruction} "
    sep = OxmlElement("w:fldChar")
    sep.set(qn("w:fldCharType"), "separate")
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.append(begin)
    run._r.append(instr)
    run._r.append(sep)
    if placeholder:
        node = OxmlElement("w:t")
        node.text = placeholder
        run._r.append(node)
    run._r.append(end)


def cover(doc):
    for _ in range(3):
        para(doc, "", indent=0, space_after=0)
    p = para(doc, "TÀI LIỆU THỰC HÀNH", align="center", indent=0, bold=True, size=12.5,
             color=(0x40, 0x40, 0x40), space_after=16)
    p.paragraph_format.space_before = Pt(72)
    para(doc, "ĐỌC CODE TỪNG DÒNG", align="center", indent=0, bold=True, size=25,
         color=NAVY, space_after=4, line_spacing=1.15)
    para(doc, "VÀ HIỂU VÌ SAO NGƯỜI TA VIẾT NHƯ VẬY", align="center", indent=0,
         bold=True, size=16, color=NAVY, space_after=14, line_spacing=1.2)
    para(doc, "Hướng dẫn giải phẫu 467 dòng Python của pipeline benchmark COMIA 2025: "
              "từ dữ liệu thô đến mô hình INT8 chạy trên ESP32-S3",
         align="center", indent=0, italic=True, size=13, space_after=26)
    for label, value in (
        ("Đối tượng", "Sinh viên và kỹ sư đã biết Python cơ bản, chưa quen edge AI"),
        ("Tệp được phân tích", "run_comia2025_benchmark.py (467 dòng)"),
        ("Cách đọc", "Mỗi chương = một khối code + bảng giải thích từng dòng + hộp Tư duy"),
        ("Phiên bản", "1.0 — ngày 17/11/2026"),
    ):
        para(doc, f"{label}: {value}", align="center", indent=0, size=11.5,
             space_after=3)
    page_break(doc)


def toc(doc):
    para(doc, "MỤC LỤC", align="center", indent=0, bold=True, size=15, color=NAVY,
         space_after=10)
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(8)
    add_field(p, r'TOC \o "1-2" \h \z \u', "Nhấn Ctrl+A rồi F9 để cập nhật mục lục.")
    para(doc, "Mục lục đã được cập nhật sẵn. Nếu bạn sửa nội dung, bấm chuột phải vào mục "
              "lục và chọn Update Field để đánh lại số trang.",
         indent=0, italic=True, size=9.5, color=(0x59, 0x59, 0x59))
    page_break(doc)


def ch00_how_to_read(doc):
    heading(doc, "Chương 0. Đọc tài liệu này thế nào cho hiệu quả", 1)
    para(doc, "Tài liệu này không phải bản dịch của mã nguồn. Nó trả lời hai câu hỏi khác "
              "nhau cho từng dòng: dòng đó làm gì (cơ chế), và tại sao tác giả chọn cách đó "
              "thay vì những cách hiển nhiên hơn (tư duy thiết kế). Câu thứ hai mới là "
              "phần bạn mang sang được dự án khác.")
    para(doc, "Mỗi chương có cấu trúc cố định:")
    bullet(doc, "một khối code lấy nguyên văn từ tệp, kèm số dòng thật ở lề trái. Số dòng "
                "này khớp với tệp run_comia2025_benchmark.py, nên bạn có thể mở song song "
                "để đối chiếu.", lead="Khối code: ")
    bullet(doc, "bảng hai cột, mỗi hàng giải thích một dòng hoặc một nhóm dòng liền nhau "
                "có cùng một ý. Cột trái là số dòng, cột phải là việc gì và vì sao.",
           lead="Bảng giải thích: ")
    bullet(doc, "hộp xanh, nói về quyết định thiết kế: phương án nào đã bị loại, đánh đổi "
                "là gì, và nguyên tắc nào có thể áp dụng lại.", lead="Hộp “Tư duy”: ")
    bullet(doc, "hộp cam, liệt kê lỗi mà người viết đã gặp hoặc lỗi rất dễ mắc khi sửa "
                "code này. Đây là phần tiết kiệm thời gian nhất khi bạn tự làm.", lead="Hộp “Cạm bẫy”: ")
    para(doc, "Nếu bạn mới bắt đầu, hãy đọc tuần tự từ Chương 1. Nếu bạn chỉ muốn sửa một "
              "chỗ cụ thể, dùng bảng bản đồ pipeline dưới đây để nhảy thẳng tới chương "
              "tương ứng.")

    table(doc,
          ["Bước", "Hàm", "Dòng", "Kết quả đi ra"],
          [["1. Tải dữ liệu", "download_and_extract", "49–65", "thư mục wav gốc"],
           ["2. Chuẩn hoá từng tệp", "normalize_audio", "68–79", "mảng 16.000 mẫu, biên độ 1"],
           ["3. Gom thành 9.000 mẫu", "prepare_dataset", "114–151", "dataset_9000.npz + manifest"],
           ["4. Trích đặc trưng", "paper_features / ei13 / esp_dsp", "178–205",
            "tensor (40,20), (31,13), (32,13,1)"],
           ["5. Dựng mạng", "build_models", "221–240", "3 mô hình Keras"],
           ["6. Huấn luyện", "train_models", "243–251", "trọng số float + acc train"],
           ["7. Lượng tử hoá INT8", "quantize", "259–268", "tệp .tflite"],
           ["8. Đánh giá INT8", "interpreter_predict + evaluate", "271–308", "bộ chỉ số"],
           ["9. Xuất cho firmware", "export_cc", "311–315", "mảng C nhúng thẳng"],
           ["10. Kiểm chứng & báo cáo", "energy_proof, plot_confusions, write_report",
            "318–405", "2 hình PNG + báo cáo"]],
          [3.6, 4.6, 1.8, 5.6],
          caption="Bảng 0.1. Bản đồ mười bước của pipeline.",
          font_size=9.4)

    heading(doc, "0.1. Sáu thuật ngữ phải nắm trước khi đọc code", 2)
    table(doc,
          ["Thuật ngữ", "Hiểu ngắn gọn"],
          [["Frame và hop",
            "Tín hiệu 1 giây được cắt thành nhiều đoạn ngắn (frame). Hop là bước nhảy giữa "
            "hai frame liên tiếp. Frame dài 25 ms, hop 10 ms là cấu hình kinh điển."],
           ["Phổ công suất",
            "Bình phương độ lớn FFT. Nó cho biết mỗi tần số mạnh yếu bao nhiêu, và bỏ đi "
            "thông tin pha — thứ không cần cho nhận dạng từ khoá."],
           ["Mel",
            "Thang tần số mô phỏng cảm nhận của tai: đều ở tần số thấp, nén ở tần số cao. "
            "Bộ lọc Mel biến phổ FFT thành vài chục dải năng lượng."],
           ["MFCC",
            "Hệ số Mel sau khi áp DCT. Đây là vector đặc trưng mà mạng CNN nhìn thấy — mỗi "
            "frame cho một vector, tập hợp lại thành ảnh “thời gian × hệ số”."],
           ["Lượng tử hoá INT8",
            "Thay số thực 32-bit bằng số nguyên 8-bit kèm scale và zero-point. Mô hình nhỏ "
            "đi 4 lần và chạy nhanh hơn trên chip không có FPU mạnh."],
           ["Macro F1 / ROC-AUC",
            "F1 tính riêng từng lớp rồi lấy trung bình (macro) — phạt nặng lớp yếu. AUC đo "
            "khả năng xếp hạng xác suất, không phụ thuộc ngưỡng quyết định."]],
          [3.4, 12.4],
          caption="Bảng 0.2. Từ vựng tối thiểu.",
          font_size=9.4)
    callout(doc, "Mục tiêu:",
            "Sau khi đọc hết tài liệu, bạn phải trả lời được ba câu mà không cần mở lại "
            "code: (1) vì sao phải lưu phép chia dữ liệu thành tệp thay vì chia lại mỗi "
            "lần chạy; (2) vì sao lượng tử hoá cần 200 mẫu đại diện và lấy từ tập nào; "
            "(3) vì sao cùng một mô hình chạy 1,3 ms trên PC nhưng 9,4 ms trên ESP32-S3. "
            "Nếu trả lời được cả ba, bạn đã hiểu toàn bộ pipeline chứ không chỉ hiểu cú "
            "pháp.", "ok")


def ch01_skeleton(doc):
    heading(doc, "Chương 1. Bộ khung: import và hằng số (dòng 11–40)", 1)
    para(doc, "Một tệp 467 dòng bắt đầu bằng 20 dòng import. Nhìn qua thì nhàm chán, nhưng "
              "danh sách import chính là bản tóm tắt những gì script làm: tải file nén, "
              "xử lý số, đọc âm thanh, huấn luyện, vẽ hình.")
    code_box(doc, [
        'import argparse',
        'import csv',
        'import hashlib',
        'import json',
        'import random',
        'import tarfile',
        'import time',
        'import urllib.request',
        'from pathlib import Path',
        'from typing import Dict, Iterable, List, Sequence, Tuple',
    ], start_line=11)
    expl(doc, [
        ("11", "argparse để main() nhận --epochs và --reuse-dataset từ dòng lệnh."),
        ("12", "csv ghi dataset_manifest.csv — bản đồ từ chỉ số mẫu về tệp gốc."),
        ("13", "hashlib được import nhưng không dùng ở đâu trong tệp. Đây là import thừa "
               "— và cũng là gợi ý: chỗ này đáng lẽ nên kiểm tra SHA-256 của tệp tải về "
               "(xem cạm bẫy ở Chương 3)."),
        ("14", "json ghi metrics.json, tệp mà báo cáo Word đọc lại để điền số."),
        ("15", "random.seed dùng cho set_seeds; bản thân dữ liệu dùng numpy Generator."),
        ("16", "tarfile để giải nén speech_commands_v0.02.tar.gz (khoảng 2,3 GB sau khi "
               "giải nén)."),
        ("17", "time.perf_counter là đồng hồ có độ phân giải cao, dùng để đo ms/mẫu. Không "
               "dùng time.time vì nó có thể nhảy theo giờ hệ thống."),
        ("18", "urllib.request tải bộ dữ liệu. Chỉ một dòng, nên không cần thư viện ngoài "
               "như requests — giảm phụ thuộc cho người dùng."),
        ("19", "Path thay cho chuỗi đường dẫn: cộng đường dẫn bằng /, lấy .parent, .name, "
               "và hoạt động như nhau trên Windows và Linux."),
        ("20", "typing chỉ để chú thích kiểu. Python không kiểm tra lúc chạy, nhưng chú "
               "thích kiểu giúp người đọc biết hàm trả về gì — với tài liệu như thế này "
               "thì đó là giá trị thật."),
    ])
    code_box(doc, [
        'import matplotlib.pyplot as plt',
        'import numpy as np',
        'import soundfile as sf',
        'import tensorflow as tf',
        'from scipy.fft import dct, rfft',
        'from scipy.signal import resample_poly',
        'from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,',
        '                             precision_score, recall_score, roc_auc_score)',
        'from sklearn.model_selection import train_test_split',
        'from tensorflow.keras import layers, models',
    ], start_line=22)
    expl(doc, [
        ("22", "matplotlib chỉ dùng để vẽ hai hình cuối. Không ảnh hưởng kết quả số."),
        ("23", "numpy là nơi chứa toàn bộ phép tính: FFT, nhân ma trận, thống kê. Mọi "
               "bước DSP đều là numpy thuần, không có “hộp đen” nào."),
        ("24", "soundfile đọc WAV thành float32 trong miền −1..1. Dùng nó thay vì scipy.io."
               "wavfile vì soundfile đọc được cả 24-bit và xử lý header chuẩn hơn."),
        ("25", "tensorflow vừa để huấn luyện (Keras) vừa để chạy TFLite — chính là môi "
               "trường mô phỏng hành vi của mô hình trên chip."),
        ("26", "dct dùng thật (bước cuối của MFCC). rfft được import nhưng code gọi "
               "np.fft.rfft — hai hàm cho kết quả như nhau, chỉ khác tốc độ và cách xử lý "
               "biên. Đây là chi tiết nhỏ nhưng đáng biết: import thừa không làm sai kết "
               "quả, chỉ làm người đọc phân vân."),
        ("27", "resample_poly đổi tần số lấy mẫu bằng bộ lọc đa pha, có lọc chống chồng "
               "phổ — khác hẳn nội suy tuyến tính."),
        ("28–29", "Sáu chỉ số đánh giá. confusion_matrix dùng để vẽ Hình 2; phần còn lại "
                  "đi vào metrics.json."),
        ("30", "train_test_split tạo phép chia phân tầng — trái tim của tính công bằng "
               "giữa ba nhánh (Chương 6)."),
        ("31", "layers và models là API tuần tự của Keras: đủ để dựng mạng tích chập "
               "trong vài dòng, không cần định nghĩa lớp riêng."),
    ])

    para(doc, "Tiếp theo là bảy hằng số. Chúng nhỏ nhưng quyết định toàn bộ thực nghiệm:",
         space_before=4)
    code_box(doc, [
        'SEED = 42',
        'SAMPLE_RATE = 16_000',
        'WINDOW = SAMPLE_RATE',
        'CLASSES = ("backward", "forward", "left", "right", "stop", "noise")',
        'CLASS_TO_ID = {name: i for i, name in enumerate(CLASSES)}',
        'DATA_URL = "https://storage.googleapis.com/download.tensorflow.org/data/speech_commands_v0.02.tar.gz"',
        'ROOT = Path(__file__).resolve().parent',
        'OUT = ROOT / "benchmark_comia2025_isolated"',
    ], start_line=33)
    expl(doc, [
        ("33", "42 không phải con số may mắn có ý nghĩa toán học. Điều duy nhất quan trọng "
               "là nó cố định và được công bố trong báo cáo. Nếu bạn đổi thành 7, kết quả "
               "sẽ khác vài phần mười điểm — và đó chính là lý do phải ghi seed vào tài "
               "liệu."),
        ("34", "16_000 viết bằng dấu gạch dưới cho dễ đọc (Python bỏ qua nó). 16 kHz là "
               "tần số chuẩn của Speech Commands và đủ cho giọng nói: mọi thông tin tiếng "
               "nói quan trọng nằm dưới 8 kHz."),
        ("35", "WINDOW = SAMPLE_RATE nghĩa là đúng 1 giây, 16.000 mẫu. Đây là ràng buộc "
               "cứng: mọi mẫu phải cùng kích thước thì mới stack thành ma trận và nhúng "
               "vào mô hình tĩnh được."),
        ("36", "Tuple sáu lớp, và thứ tự trong tuple chính là giá trị nhãn 0..5. Đổi thứ "
               "tự ở đây là đổi nhãn của toàn bộ dữ liệu đã lưu — mô hình cũ sẽ dự đoán "
               "sai mà không báo lỗi. Vì vậy danh sách này phải được coi là bất biến."),
        ("37", "Dict comprehension tạo ánh xạ tên → số từ chính tuple trên. Một nguồn sự "
               "thật duy nhất (single source of truth): không có chỗ nào viết tay số 3 cho "
               "“right”."),
        ("38", "URL chính thức của bộ dữ liệu trên Google Cloud Storage. Ghim URL trong "
               "code (thay vì để người dùng tự tải) giúp tái lập: ai chạy script cũng nhận "
               "đúng cùng một bộ dữ liệu."),
        ("39", "Path(__file__).resolve().parent là thư mục chứa chính tệp script. Dùng nó "
               "thay vì os.getcwd() để script chạy đúng dù bạn gọi từ thư mục nào — lỗi "
               "kinh điển khi chạy bằng shortcut hoặc từ IDE."),
        ("40", "Mọi thứ script ghi ra đều nằm trong benchmark_comia2025_isolated. Đây là "
               "quyết định về ranh giới: thực nghiệm này không được phép chạm vào thư mục "
               "dataset/ hay model_data.cc của dự án chính. Một thư mục, một thí nghiệm, "
               "xoá đi là sạch."),
    ])
    callout(doc, "Tư duy:",
            "Hãy để ý kiểu dữ liệu của từng hằng số. SEED là int, SAMPLE_RATE là int, "
            "CLASSES là tuple chứ không phải list — tuple vì nó không được phép thay đổi "
            "trong lúc chạy, và Python sẽ báo lỗi nếu ai đó cố append. ROOT và OUT là Path "
            "chứ không phải str, nên mọi phép nối đường dẫn về sau đều an toàn trên cả "
            "Windows lẫn Linux. Những lựa chọn nhỏ này là cách người viết biến ràng buộc "
            "trong đầu thành ràng buộc mà trình thông dịch thực thi giúp mình.", "why")


def ch02_seeds(doc):
    heading(doc, "Chương 2. Tái lập kết quả — set_seeds (dòng 43–46)", 1)
    para(doc, "Ba dòng, ba bộ sinh số ngẫu nhiên khác nhau. Thiếu một dòng là kết quả của "
              "bạn sẽ khác lần chạy trước, và mọi so sánh trong báo cáo mất giá trị.")
    code_box(doc, [
        'def set_seeds() -> None:',
        '    random.seed(SEED)',
        '    np.random.seed(SEED)',
        '    tf.random.set_seed(SEED)',
    ], start_line=43)
    expl(doc, [
        ("44", "random.seed điều khiển module random của Python chuẩn — dùng khi bạn trộn "
               "danh sách hoặc chọn mẫu bằng random.choice."),
        ("45", "np.random.seed đặt trạng thái cho bộ sinh số ngẫu nhiên toàn cục cũ của "
               "numpy. Lưu ý: các hàm trong script dùng np.random.default_rng(SEED) — API "
               "mới, tạo Generator độc lập, không bị ảnh hưởng bởi dòng này. Cả hai cùng "
               "tồn tại vì thư viện bên thứ ba vẫn có thể gọi API cũ."),
        ("46", "tf.random.set_seed điều khiển khởi tạo trọng số, thứ tự xáo trộn batch và "
               "Dropout. Không có dòng này, hai lần chạy cùng cấu hình sẽ ra hai mô hình "
               "khác nhau dù mọi thứ khác giống hệt."),
    ])
    callout(doc, "Tư duy:",
            "Vì sao phải gọi ở đầu main() chứ không phải lúc import? Vì seed chỉ có tác "
            "dụng từ thời điểm được gọi trở đi. Nếu bạn import tensorflow (việc này có thể "
            "đã dùng số ngẫu nhiên nội bộ) rồi mới đặt seed, trạng thái đã bị dùng mất một "
            "phần. Gọi lại ngay trước khi tạo dữ liệu và mô hình là cách chắc chắn nhất.",
            "why")
    callout(doc, "Cạm bẫy:",
            "Seed không bảo đảm tái lập tuyệt đối trên GPU hoặc khi dùng đa luồng: các phép "
            "cộng dồn song song có thứ tự không xác định, nên kết quả có thể lệch ở chữ số "
            "thập phân cuối, đôi khi lệch cả phần trăm. Nếu bạn cần tái lập bit-exact, phải "
            "ép chạy CPU (tf.config.set_visible_devices([], 'GPU')) và đặt "
            "TF_DETERMINISTIC_OPS=1. Trong báo cáo, hãy ghi cả phiên bản TensorFlow — cùng "
            "seed nhưng khác phiên bản vẫn có thể ra số khác.", "warn")


def ch03_download(doc):
    heading(doc, "Chương 3. Tải và giải nén dữ liệu — download_and_extract (dòng 49–65)", 1)
    para(doc, "Bước đầu tiên của mọi pipeline là lấy dữ liệu. Đây cũng là bước hay làm "
              "hỏng một buổi làm việc nhất, vì nó phụ thuộc mạng. Hàm này được viết để "
              "lần chạy thứ hai không phải tải lại 2,3 GB.")
    code_box(doc, [
        'def download_and_extract() -> Path:',
        '    """Tải speech_commands_v0.02 vào thư mục riêng, có kiểm tra archive."""',
        '    raw = OUT / "download"',
        '    raw.mkdir(parents=True, exist_ok=True)',
        '    archive = raw / "speech_commands_v0.02.tar.gz"',
        '    if not archive.exists():',
        '        print(f"[DATA] Downloading {DATA_URL}")',
        '        urllib.request.urlretrieve(DATA_URL, archive)',
        '    extracted = raw / "speech_commands_v0.02"',
        '    extracted.mkdir(exist_ok=True)',
        '    marker = extracted / ".complete"',
        '    if not marker.exists():',
        '        print("[DATA] Extracting archive...")',
        '        with tarfile.open(archive, "r:gz") as tar:',
        '            tar.extractall(extracted)',
        '        marker.write_text("ok\\n", encoding="utf-8")',
        '    return extracted',
    ], start_line=49)
    expl(doc, [
        ("51–52", "Dữ liệu thô nằm trong OUT/download, không phải thư mục tạm. parents=True "
                  "tạo cả chuỗi thư mục cha; exist_ok=True để lần chạy thứ hai không ném "
                  "lỗi FileExistsError. Hai tham số này là mẫu cố định cho mọi lệnh mkdir "
                  "trong pipeline."),
        ("53", "Giữ nguyên tên tệp gốc. Khi cần kiểm tra chéo với tài liệu của Google, "
               "tên tệp phải khớp."),
        ("54–56", "Chỉ tải khi tệp chưa tồn tại. urlretrieve ghi trực tiếp xuống đĩa (không "
                  "nạp 2,3 GB vào RAM) nhưng không có cơ chế tiếp tục khi đứt giữa chừng: "
                  "nếu mạng rớt, bạn sẽ có một tệp .tar.gz cụt và lần chạy sau nó vẫn "
                  "tưởng là đã tải xong. Đây là điểm yếu thật của hàm."),
        ("57–58", "Thư mục giải nén riêng, tách khỏi tệp nén, để có thể xoá riêng phần đã "
                  "giải nén khi cần giải phóng chỗ."),
        ("59–61", "Tệp .complete là “cờ hoàn tất”. Sự tồn tại của thư mục không nói lên "
                  "điều gì (nó được tạo ngay ở dòng 58, trước khi giải nén). Chỉ khi quá "
                  "trình giải nén chạy xong mới ghi cờ — kỹ thuật marker file quen thuộc "
                  "để làm cho bước này idempotent."),
        ("62–63", "Mở ở chế độ r:gz (gzip) và giải nén. Dùng with để tệp luôn được đóng "
                  "dù có exception giữa chừng."),
        ("64", "Ghi cờ sau khi giải nén xong. Nếu máy sập giữa lúc giải nén, lần sau cờ "
               "chưa có và quá trình chạy lại — đúng như mong muốn."),
        ("65", "Trả về Path thư mục gốc của bộ dữ liệu, để prepare_dataset không phải biết "
               "gì về cấu trúc download/."),
    ])
    callout(doc, "Tư duy:",
            "Ba nguyên tắc của một bước “lấy dữ liệu” tốt, và hàm này có hai: (1) idempotent "
            "— chạy lại không tải lại, không giải nén lại, không lỗi; (2) cô lập — dữ liệu "
            "thô nằm trong thư mục của thực nghiệm, không rải ra /tmp hay thư mục người "
            "dùng; (3) kiểm tra toàn vẹn — nguyên tắc thứ ba này còn thiếu, và đó là lý do "
            "hashlib được import mà không dùng. Nếu bạn dùng script này cho dự án thật, hãy "
            "thêm một dòng so sánh SHA-256 với giá trị đã biết trước khi giải nén.", "why")
    callout(doc, "Cạm bẫy:",
            "Trên Python 3.12 trở lên, tar.extractall cảnh báo về lỗ hổng path traversal và "
            "khuyến nghị truyền filter. Cách sửa an toàn: "
            "tar.extractall(extracted, filter=\"data\"). Với bộ dữ liệu tải từ nguồn tin "
            "cậy thì rủi ro thấp, nhưng thói quen tốt là luôn đặt filter khi giải nén tệp "
            "từ Internet. Ngoài ra đừng đặt dữ liệu thô trong thư mục đồng bộ cloud — 2,3 "
            "GB sẽ bị đẩy lên và làm chậm mọi lần lưu.", "warn")


def ch04_normalize(doc):
    heading(doc, "Chương 4. Chuẩn hoá một mẫu — normalize_audio (dòng 68–83)", 1)
    para(doc, "Mỗi tệp WAV trong bộ dữ liệu có thể dài ngắn khác nhau, tần số lấy mẫu khác "
              "nhau, âm lượng khác nhau, thậm chí hai kênh. Sau hàm này, tất cả trở thành "
              "một thứ duy nhất: mảng 16.000 số thực trong khoảng −1..1.")
    code_box(doc, [
        'def normalize_audio(audio: np.ndarray, sr: int) -> np.ndarray:',
        '    """Resample 16 kHz, cắt/đệm đúng 1 giây và chuẩn hóa biên độ."""',
        '    audio = np.asarray(audio, dtype=np.float32)',
        '    if sr != SAMPLE_RATE:',
        '        audio = resample_poly(audio, SAMPLE_RATE, sr).astype(np.float32)',
        '    audio = audio[:WINDOW]',
        '    if audio.size < WINDOW:',
        '        audio = np.pad(audio, (0, WINDOW - audio.size))',
        '    peak = float(np.max(np.abs(audio)))',
        '    if peak > 0:',
        '        audio = audio / peak',
        '    return np.clip(audio, -1.0, 1.0).astype(np.float32)',
    ], start_line=68)
    expl(doc, [
        ("70", "Ép về float32 ngay từ đầu. soundfile có thể trả về int16 nếu bạn không yêu "
               "cầu kiểu; int16 mà đem chia cho 32768 ở chỗ khác sẽ tạo ra hai đơn vị đo "
               "lẫn lộn trong cùng một pipeline — nguồn lỗi rất khó tìm."),
        ("71–72", "Chỉ resample khi cần. resample_poly nhận tỉ lệ 16000/sr và tự rút gọn "
                  "bằng ước số chung lớn nhất, nên 44.100 Hz thành 160/441 — chính xác, "
                  "không tích luỹ sai số như phép nội suy từng điểm."),
        ("73", "Cắt còn đúng 1 giây. Nếu tệp dài 1,2 giây, phần đuôi bị bỏ. Với từ khoá "
               "một âm tiết, 1 giây đầu gần như luôn chứa trọn từ, nên cắt đuôi an toàn "
               "hơn cắt đầu."),
        ("74–75", "Nếu ngắn hơn 1 giây, đệm 0 ở cuối. Không đệm thì np.stack ở Chương 6 sẽ "
                  "lỗi vì các mảng lệch kích thước."),
        ("76–78", "Chuẩn hoá biên độ: tìm đỉnh tuyệt đối rồi chia. Điều kiện peak > 0 rất "
                  "quan trọng: một tệp im lặng tuyệt đối có đỉnh bằng 0, chia cho 0 sẽ sinh "
                  "NaN, và NaN lan qua FFT, qua log, qua mô hình, cuối cùng chỉ hiện ra "
                  "dưới dạng accuracy bằng 0 mà không có thông báo lỗi nào."),
        ("79", "clip về [−1, 1] để chắc chắn không có giá trị vượt thang sau khi xử lý số "
               "thực, rồi ép lại float32. Hai bước này thừa về mặt toán học nhưng là lưới "
               "an toàn khi dữ liệu đầu vào không hoàn hảo."),
    ])
    para(doc, "Hàm phụ đi kèm chỉ một dòng, nhưng cũng có lý do:", space_before=3)
    code_box(doc, [
        'def wav_files(directory: Path) -> List[Path]:',
        '    return sorted(directory.glob("*.wav"))',
    ], start_line=82)
    expl(doc, [
        ("83", "sorted không phải để cho đẹp: glob trả về thứ tự phụ thuộc hệ tệp, có thể "
               "khác nhau giữa Windows và Linux. Nếu không sắp xếp, cùng một seed vẫn có "
               "thể chọn ra hai bộ 1.500 mẫu khác nhau trên hai máy — và thế là mất tính "
               "tái lập."),
    ])
    callout(doc, "Tư duy:",
            "Chuẩn hoá theo đỉnh (peak) hay theo năng lượng trung bình (RMS)? Đỉnh rất nhạy: "
            "chỉ một mẫu nhiễu bất thường cũng làm cả tệp nhỏ đi. RMS ổn định hơn và gần với "
            "cảm nhận “to nhỏ” hơn. Ở đây chọn peak vì hai lý do thực dụng: nó chỉ cần một "
            "phép max (rẻ trên vi điều khiển, khớp với mã C) và nó bảo đảm mọi giá trị nằm "
            "trong thang lượng tử hoá INT8 mà không bị tràn. Cái giá phải trả là mất thông "
            "tin âm lượng — nhưng với bài toán nhận dạng từ khoá, đó lại là điều mong muốn: "
            "bạn không muốn mô hình học “nói to thì là stop”.", "why")
    callout(doc, "Cạm bẫy:",
            "Nếu bạn áp dụng pipeline này cho ứng dụng cần phát hiện tiếng nói nhỏ (trợ lý "
            "luôn lắng nghe), chuẩn hoá theo đỉnh sẽ khuếch đại cả tiếng quạt lên mức lệnh "
            "và tạo ra dương tính giả hàng loạt. Khi đó phải chuẩn hoá theo RMS có sàn "
            "(ví dụ chia cho max(rms, 0.01)) thay vì chia cho đỉnh.", "warn")


def build(doc):
    cover(doc)
    toc(doc)
    ch00_how_to_read(doc)
    ch01_skeleton(doc)
    ch02_seeds(doc)
    ch03_download(doc)
    ch04_normalize(doc)
