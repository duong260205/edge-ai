# -*- coding: utf-8 -*-
"""Chương 21–22 và phụ lục của tài liệu hướng dẫn."""

from __future__ import annotations

from day_lib import bullet, callout, code_box, expl, heading, para, table


def ch21_main(doc):
    heading(doc, "Chương 21. Ghép mọi thứ lại — main (dòng 408–463)", 1)
    para(doc, "main() không có thuật toán mới. Nó chỉ sắp xếp các hàm đã đọc theo đúng thứ "
              "tự phụ thuộc, và giữ cho mọi nhánh đi qua cùng một đường ống.")
    code_box(doc, [
        'def main() -> None:',
        '    parser = argparse.ArgumentParser(description=__doc__)',
        '    parser.add_argument("--epochs", type=int, default=15, help="Số epoch cho mỗi nhánh (mặc định 15).")',
        '    parser.add_argument("--reuse-dataset", action="store_true", help="Dùng dataset_9000.npz đã tạo trong OUT.")',
        '    args = parser.parse_args()',
        '    print("[INIT] Khoi dong benchmark đối chứng COMIA 2025...", flush=True)',
        '    set_seeds()',
        '    OUT.mkdir(parents=True, exist_ok=True)',
        '    dataset_file = OUT / "dataset_9000.npz"',
        '    if args.reuse_dataset and dataset_file.exists():',
        '        print(f"[DATA] Dang tai du lieu tu cache: {dataset_file.name}...", flush=True)',
        '        saved = np.load(dataset_file)',
        '        audio, labels = saved["audio"], saved["labels"]',
        '        splits = {key: saved[key] for key in ("train", "validation", "test")}',
    ], start_line=408)
    expl(doc, [
        ("409", "argparse tự sinh trợ giúp từ description=__doc__ — nên docstring ở đầu tệp "
                "không chỉ để đọc, nó trở thành `--help`."),
        ("410", "default=15 epoch. Con số này được chọn để ba mô hình hội tụ (đường "
                "validation phẳng) mà không tốn quá nhiều thời gian trên CPU — khoảng vài "
                "phút cho cả ba nhánh."),
        ("411", "action=\"store_true\" khiến --reuse-dataset là cờ bật/tắt. Đây là tham số "
                "quan trọng nhất khi bạn làm việc lặp đi lặp lại: nạp 576 MB từ npz mất vài "
                "giây, còn tải và xử lý lại từ WAV mất hàng chục phút."),
        ("412", "parse_args đọc sys.argv. Nhờ vậy cùng một tệp chạy được cả bằng dòng lệnh "
                "lẫn từ notebook (nbconvert truyền tham số)."),
        ("413", "print với flush=True. Mặc định stdout được đệm khi ghi ra tệp; nếu bạn "
                "redirect log ra file, không có flush thì bạn không thấy tiến trình cho đến "
                "khi chương trình kết thúc — rất khó phân biệt “đang chạy” với “bị treo”."),
        ("414", "set_seeds() gọi ngay đầu, trước khi tạo bất cứ thứ gì ngẫu nhiên."),
        ("415", "Tạo OUT nếu chưa có. Lặp lại ở đây (dù download_and_extract cũng tạo) để "
                "đường đi --reuse-dataset cũng an toàn."),
        ("416–422", "Nhánh cache: chỉ dùng khi cờ được bật VÀ tệp tồn tại. Điều kiện kép này "
                    "tránh lỗi khó hiểu khi người dùng bật cờ trên máy chưa có dữ liệu — "
                    "chương trình lặng lẽ chuyển sang tải mới thay vì sập."),
        ("421", "Dict comprehension lấy lại đúng ba tập chỉ số đã lưu. Đây là điểm nối với "
                "Chương 6: vì split được lưu trong npz, đường cache và đường tải mới cho ra "
                "kết quả giống hệt nhau."),
    ])
    code_box(doc, [
        '    feature_values: Dict[str, np.ndarray] = {}',
        '    dsp_ms: Dict[str, float] = {}',
        '    for name, extractor in FEATURES.items():',
        '        feature_values[name], dsp_ms[name] = extract_all(audio, extractor)',
        '    models_by_name = build_models({name: value.shape[1:] for name, value in feature_values.items()})',
        '    training = train_models(models_by_name, feature_values, labels, splits, args.epochs)',
        '    results: Dict[str, Dict] = {}',
        '    for name, model in models_by_name.items():',
        '        test = splits["test"]',
        '        float_probs = model.predict(feature_values[name][test], verbose=0)',
        '        float_result = evaluate(labels[test], float_probs, float_ms)',
        '        blob = quantize(model, feature_values[name][splits["train"]], OUT / f"{name}.tflite")',
        '        int_probs, int_ms = interpreter_predict(blob, feature_values[name][test])',
        '        int_result = evaluate(labels[test], int_probs, int_ms)',
        '        export_cc(blob, OUT / f"model_{name}.cc", f"g_{name}_model")',
        '        results[name] = {"float": float_result, "int8": int_result, "size_bytes": len(blob)}',
    ], start_line=427)
    expl(doc, [
        ("427–432", "Vòng lặp duy nhất qua FEATURES: trích đặc trưng cho cả ba nhánh và ghi "
                    "lại thời gian DSP của từng nhánh. Mọi nhánh dùng chung biến audio — "
                    "cùng một bộ 9.000 mẫu, không nạp lại."),
        ("434", "Truyền shape đầu vào lấy từ chính dữ liệu: value.shape[1:] bỏ trục mẫu, còn "
                "lại là shape của một mẫu ((40,20), (31,13), (32,13,1)). Nhờ vậy mạng luôn "
                "khớp với đặc trưng, không có nguy cơ hardcode sai."),
        ("436", "Huấn luyện cả ba mô hình trong một lời gọi — điều kiện huấn luyện giống hệt "
                "nhau (Chương 13)."),
        ("438–444", "Với từng nhánh: đánh giá bản float trước, đo thời gian bằng perf_counter "
                    "quanh model.predict. Đo cả bước predict (không chỉ lớp cuối) để con số "
                    "phản ánh chi phí thực của mô hình Keras."),
        ("446", "Đây là dòng quan trọng nhất của vòng lặp: dữ liệu đại diện cho lượng tử hoá "
                "lấy từ splits[\"train\"], KHÔNG phải test. Lấy từ test sẽ làm rò rỉ thông "
                "tin đánh giá vào mô hình (Chương 14)."),
        ("447–448", "Chạy bản INT8 trên đúng tập test và đánh giá lại. Bước này là bắt buộc: "
                    "không ai được giả định “lượng tử hoá chỉ mất vài phần nghìn” mà không "
                    "đo."),
        ("449", "Xuất mảng C với tiền tố g_<tên>_model, để ba mô hình có thể cùng tồn tại "
                "trong một firmware và bạn có thể chuyển qua lại bằng cờ biên dịch."),
        ("450", "Gom kết quả vào dict theo tên — cấu trúc này được write_report, "
                "plot_confusions và metrics.json dùng lại."),
    ])
    code_box(doc, [
        '    energy_ratio = energy_proof(audio)',
        '    plot_confusions(results, labels[splits["test"]])',
        '    write_report(models_by_name, training, results, {k: v.shape[1:] for k, v in feature_values.items()},',
        '                 dsp_ms, energy_ratio)',
        '    (OUT / "metrics.json").write_text(json.dumps(',
        '        {name: {"size_bytes": item["size_bytes"], "float": {k: v for k, v in item["float"].items() if k != "predicted"},',
        '                "int8": {k: v for k, v in item["int8"].items() if k != "predicted"}}',
        '         for name, item in results.items()}, indent=2, allow_nan=True), encoding="utf-8")',
    ], start_line=452)
    expl(doc, [
        ("453", "Chứng minh Parseval chạy trên audio thô, không trên đặc trưng đã lưu — nó tự "
                "gọi paper_features bên trong (Chương 18)."),
        ("456", "Vẽ ma trận nhầm lẫn từ chính results, không chạy lại mô hình."),
        ("457–458", "Sinh báo cáo Markdown. Truyền feature_shapes tính lại từ feature_values "
                    "để báo cáo luôn khớp cấu hình thật."),
        ("459–462", "Ghi metrics.json — định dạng cho máy đọc, tách khỏi Markdown (cho người "
                    "đọc). Hai chi tiết: bỏ khoá \"predicted\" vì đó là mảng numpy của 900 "
                    "nhãn dự đoán, không cần cho báo cáo và làm tệp phình; allow_nan=True vì "
                    "AUC có thể là NaN (Chương 16), và nếu không bật cờ này json.dumps sẽ "
                    "ném ValueError đúng vào lúc bạn cần báo cáo nhất."),
    ])
    callout(doc, "Tư duy:",
            "Cấu trúc của main() là một đường ống tuyến tính với đúng một điểm rẽ nhánh (cache "
            "hay tải mới). Không có đệ quy, không có trạng thái toàn cục, không có bước nào "
            "phụ thuộc vào thứ tự gọi mơ hồ. Khi bạn cần thêm một bước — ví dụ đo độ trễ "
            "trên board thật — hãy thêm nó vào cuối, sau bước ghi metrics, để bước đó đọc "
            "được tệp .tflite mà không phải huấn luyện lại. Đây là lợi ích của việc lưu "
            "trung gian ra tệp: mỗi bước có thể chạy lại độc lập.", "why")
    callout(doc, "Cạm bẫy:",
            "metrics.json chứa NaN không phải JSON chuẩn (JSON không có NaN). Python đọc được, "
            "JavaScript phần lớn cũng đọc được, nhưng một số công cụ sẽ từ chối. Nếu bạn đưa "
            "tệp này vào dashboard, hãy đổi NaN thành null. Lỗi thứ hai: chạy lại với "
            "--reuse-dataset sẽ ghi đè .tflite cũ mà không hỏi — nếu bạn đang so sánh hai "
            "phiên bản mô hình, hãy đổi tên OUT hoặc lưu bản cũ trước khi chạy.", "warn")


def ch22_summary(doc):
    heading(doc, "Chương 22. Tổng kết: sáu nguyên tắc và cách tự kiểm", 1)

    heading(doc, "22.1. Sáu nguyên tắc rút ra từ tệp này", 2)
    bullet(doc, "một tệp npz chứa cả dữ liệu lẫn ba tập chỉ số, và mọi nhánh đọc lại đúng "
                "tệp đó. Không có nguyên tắc nào quan trọng hơn nguyên tắc này: nếu mỗi "
                "nhánh tự chia dữ liệu, mọi so sánh về sau đều vô nghĩa.",
           lead="1. Chia sẻ phép chia, không chỉ chia sẻ dữ liệu: ")
    bullet(doc, "khi so sánh, mọi nhánh phải cùng optimizer, cùng batch size, cùng số "
                "epoch, cùng cách đánh giá. Cả những điều kiện có thể làm kết quả xấu hơn "
                "cũng phải giữ nguyên.", lead="2. Cố định mọi điều kiện trừ biến đang xét: ")
    bullet(doc, "bộ lọc Mel, chia frame, DCT đều viết bằng vài dòng numpy để có thể dịch "
                "sang C trên chip và khớp từng con số. Tránh thư viện có mặc định thay đổi "
                "theo phiên bản ở những bước quyết định kết quả.",
           lead="3. Tiền xử lý phải viết bằng thứ port được: ")
    bullet(doc, "mọi khẳng định về độ trễ, bộ nhớ, khả thi đều phải đo trên board thật, "
                "tách riêng DSP và suy luận. Số trên PC chỉ dùng để so sánh tương đối.",
           lead="4. Đo trên thiết bị đích: ")
    bullet(doc, "accuracy, precision, recall, F1, AUC cùng nhìn. Một mô hình sụp về nghiệm "
                "hằng có accuracy bằng 1/6 và AUC bằng 50% — chỉ riêng accuracy thì không "
                "phân biệt được với một mô hình học kém.", lead="5. Nhiều chỉ số, không chỉ accuracy: ")
    bullet(doc, "báo cáo sinh từ tệp số liệu, không chép tay; ô không có dữ liệu ghi "
                "“Không công bố” thay vì để trống; câu kết luận về mốc 99% do điều kiện "
                "quyết định, không viết sẵn.", lead="6. Báo cáo phải tự sinh và tự kiểm: ")

    heading(doc, "22.2. Bảng kết quả kỳ vọng — dùng để tự kiểm khi chạy lại", 2)
    para(doc, "Nếu bạn chạy lại script với seed 42 và 15 epoch, kết quả phải xấp xỉ bảng "
              "dưới đây. Lệch vài phần mười điểm là bình thường (khác phiên bản thư viện, "
              "khác CPU); lệch cả chục điểm là có vấn đề về môi trường hoặc dữ liệu.")
    table(doc,
          ["Nhánh", "Acc float", "Acc INT8", "Kích thước", "Tham số", "DSP PC (ms)",
           "Tổng trên chip (ms)"],
          [["Nhánh 1", "93,78", "93,89", "41.320 B", "22.582", "2,414", "26,832"],
           ["Nhánh 2", "89,00", "88,67", "9.440 B", "1.398", "1,597", "22,644"],
           ["Nhánh 3", "16,67", "16,67", "20.416 B", "13.766", "0,560", "25,472"]],
          [2.4, 2.2, 2.2, 2.6, 2.2, 2.4, 3.0],
          caption="Bảng 22.1. Kết quả kỳ vọng của ba nhánh.",
          font_size=9.2,
          note="DSP PC đo bằng numpy trên CPU máy tính; tổng trên chip đo trên Freenove "
               "ESP32-S3 WROOM, trung bình 10 lần chạy.")

    heading(doc, "22.3. Sáu bài tập, từ dễ đến khó", 2)
    table(doc,
          ["Bài", "Việc cần làm", "Bạn sẽ học được"],
          [["1", "Thêm nhánh thứ tư vào FEATURES: 20 hệ số nhưng CNN chỉ một khối Conv1D 8.",
            "Cách dict FEATURES làm cho việc mở rộng chỉ tốn một dòng"],
           ["2", "Sửa esp_dsp_features: chuẩn hoá từng dải theo trung bình và độ lệch "
                 "chuẩn của tập train, rồi huấn luyện lại nhánh 3.",
            "Vì sao chuẩn hoá đặc trưng là điều kiện sống còn"],
           ["3", "Chạy toàn bộ với seed 7 và seed 2024, ghi lại accuracy của ba nhánh.",
            "Độ biến thiên thật giữa các lần chạy — và vì sao cần nhiều seed"],
           ["4", "Thay mọi số 6 trong plot_confusions bằng len(CLASSES).",
            "Cách viết code không phụ thuộc số lớp"],
           ["5", "Thêm EarlyStopping chỉ cho nhánh 2, chạy lại và giải thích vì sao kết quả "
                 "so sánh trở nên không công bằng.",
            "Đánh đổi giữa tiện lợi và tính đối chứng"],
           ["6", "Đo lại DSP trên chip sau khi thay FFT vô hướng bằng esp-dsp FFT cho nhánh 2.",
            "Tối ưu thật trên thiết bị, không phải trên giấy"]],
          [1.2, 9.2, 5.8],
          caption="Bảng 22.2. Bài tập thực hành.",
          font_size=9.2)

    heading(doc, "22.4. Bảng gỡ lỗi nhanh", 2)
    table(doc,
          ["Triệu chứng", "Nguyên nhân thường gặp", "Xem lại"],
          [["Accuracy đúng 16,67%, AUC đúng 50%", "Mô hình sụp về nghiệm hằng; đặc trưng "
            "không chuẩn hoá hoặc quá nghèo thông tin", "Chương 10"],
           ["Mọi nhánh đều thấp bất thường", "Nhãn lệch vì đổi thứ tự CLASSES sau khi đã "
            "lưu dữ liệu", "Chương 1"],
           ["Chỉ số toàn NaN", "Chia cho 0 khi chuẩn hoá một tệp im lặng", "Chương 4"],
           ["Lỗi khi np.stack", "Có mẫu không đúng 16.000 điểm", "Chương 4"],
           ["Bản INT8 kém xa bản float", "Dữ liệu đại diện không đại diện, hoặc đặc trưng "
            "có outlier lớn", "Chương 14"],
           ["Suy luận trên chip chậm hơn dự kiến", "BatchNorm và FFT vô hướng chiếm phần lớn "
            "thời gian", "Chương 7, 12"],
           ["roc_auc_score ném ValueError", "Đầu ra còn âm hoặc chưa chuẩn hoá tổng bằng 1",
            "Chương 16"],
           ["Build firmware rất chậm", "Tệp .cc lớn gấp 6,3 lần mô hình — bình thường",
            "Chương 17"]],
          [5.2, 7.6, 3.4],
          caption="Bảng 22.3. Triệu chứng — nguyên nhân — chỗ cần đọc lại.",
          font_size=9.2)

    heading(doc, "22.5. Đọc thêm", 2)
    bullet(doc, "TensorFlow Lite for Microcontrollers — tài liệu chính thức, phần "
                "\"Understand the C++ library\" giải thích tensor arena và yêu cầu căn lề: "
                "https://www.tensorflow.org/lite/microcontrollers")
    bullet(doc, "Warden, P. (2018), Speech Commands: A Dataset for Limited-Vocabulary "
                "Speech Recognition — mô tả bộ dữ liệu bạn vừa dùng, kèm các baseline: "
                "https://arxiv.org/abs/1804.03209")
    bullet(doc, "Davis, S. & Mermelstein, P. (1980) — bài gốc về MFCC, đọc để hiểu vì sao "
                "chuỗi bước ở Chương 9 lại có đúng thứ tự đó.")
    callout(doc, "Lời cuối:",
            "Điều đáng học nhất ở tệp 467 dòng này không phải là Keras hay numpy, mà là cách "
            "người viết tự trói mình vào những ràng buộc: cùng một phép chia dữ liệu, cùng "
            "một cấu hình huấn luyện, cùng một cách đo, và một báo cáo tự động nói “không "
            "đạt” khi phép đo không đạt. Khi bạn làm thực nghiệm của riêng mình, hãy bắt "
            "đầu bằng việc dựng những ràng buộc đó trước khi dựng mô hình.", "ok")


def appendix(doc):
    heading(doc, "Phụ lục A. Bản đồ hàm trong tệp", 1)
    table(doc,
          ["Dòng", "Hàm", "Một câu mô tả"],
          [["43", "set_seeds", "Đặt seed cho random, numpy và tensorflow"],
           ["49", "download_and_extract", "Tải và giải nén bộ dữ liệu, có marker chống làm lại"],
           ["68", "normalize_audio", "Resample về 16 kHz, cắt/đệm 1 giây, chuẩn hoá biên độ"],
           ["82", "wav_files", "Liệt kê tệp .wav theo thứ tự xác định"],
           ["86", "make_noise_samples", "Sinh 1.500 mẫu lớp nhiễu từ background noise"],
           ["114", "prepare_dataset", "Chọn 1.500 mẫu/lớp, chia 80/10/10 và lưu npz"],
           ["154", "mel_filterbank", "Ma trận bộ lọc tam giác theo thang Mel (công thức HTK)"],
           ["170", "frame_signal", "Cắt tín hiệu thành số frame cố định, zero-pad phần thiếu"],
           ["178", "paper_features", "20 MFCC: 40 frame × 280 mẫu, Hamming, 40 Mel, DCT"],
           ["189", "ei13_features", "13 MFCC: 31 frame × 512 mẫu, Hann, 32 Mel, DCT"],
           ["197", "esp_dsp_features", "13 dải log-energy: 32 frame × 512, không DCT"],
           ["215", "extract_all", "Trích đặc trưng hàng loạt và đo ms/mẫu"],
           ["221", "build_models", "Dựng ba kiến trúc CNN theo shape đầu vào"],
           ["243", "train_models", "Huấn luyện cả ba mô hình với cùng cấu hình"],
           ["254", "representative_dataset", "Nhả 200 mẫu train cho bước hiệu chuẩn lượng tử"],
           ["259", "quantize", "Chuyển sang TFLite INT8 toàn phần, lưu tệp"],
           ["271", "interpreter_predict", "Chạy mô hình int8 theo batch 1 và đo thời gian"],
           ["293", "evaluate", "Tính accuracy, precision, recall, F1, AUC macro"],
           ["311", "export_cc", "Sinh mảng C const để nhúng vào firmware"],
           ["318", "energy_proof", "Đo năng lượng Parseval 13/20 hệ số và vẽ Hình 1"],
           ["339", "plot_confusions", "Vẽ ba ma trận nhầm lẫn INT8 cạnh nhau"],
           ["357", "write_report", "Sinh báo cáo Markdown từ số liệu đã đo"],
           ["408", "main", "Điều phối toàn bộ pipeline, đọc tham số dòng lệnh"]],
          [1.4, 4.6, 10.2],
          caption="Bảng A.1. Hai mươi ba hàm của tệp run_comia2025_benchmark.py.",
          font_size=9.0)

    heading(doc, "Phụ lục B. Chạy lại toàn bộ", 1)
    para(doc, "Yêu cầu: Python 3.10 trở lên, khoảng 3 GB dung lượng trống (bộ dữ liệu giải "
              "nén) và 8 GB RAM. Các gói cần thiết:")
    code_box(doc, [
        'pip install numpy scipy scikit-learn soundfile matplotlib tensorflow',
    ])
    para(doc, "Chạy lần đầu (tải dữ liệu, xử lý và huấn luyện):", space_before=3)
    code_box(doc, [
        'python run_comia2025_benchmark.py --epochs 15',
    ])
    para(doc, "Chạy lại khi đã có dataset_9000.npz (nhanh hơn nhiều):", space_before=3)
    code_box(doc, [
        'python run_comia2025_benchmark.py --epochs 15 --reuse-dataset',
    ])
    para(doc, "Kết quả nằm trong benchmark_comia2025_isolated: dataset_9000.npz, "
              "metrics.json, ba tệp .tflite, ba tệp .cc, hai hình PNG và báo cáo Markdown. "
              "Thư mục dataset/ của dự án chính không bị đụng tới.", space_before=3)


def build(doc):
    ch21_main(doc)
    ch22_summary(doc)
    appendix(doc)
