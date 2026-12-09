# -*- coding: utf-8 -*-
"""Chương 10–12: hai bộ đặc trưng còn lại, trích xuất hàng loạt, kiến trúc mạng."""

from __future__ import annotations

from day_lib import callout, code_box, expl, heading, para, table


def ch10_features(doc):
    heading(doc, "Chương 10. Hai bộ đặc trưng còn lại — ei13 và esp_dsp (dòng 189–212)", 1)
    para(doc, "Nhánh 2 và nhánh 3 dùng cùng một khung như nhánh 1 nhưng khác ba tham số "
              "quyết định: số frame, cửa sổ, và có DCT hay không. Đọc hai hàm này cạnh "
              "nhau sẽ thấy rõ cái giá của từng lựa chọn.")
    code_box(doc, [
        'def ei13_features(audio: np.ndarray) -> np.ndarray:',
        '    """13 MFCC DCT-II: 31 frame, 512 sample, Hann, 32 Mel."""',
        '    frames = frame_signal(audio, 512, 512, 31)',
        '    spectrum = np.abs(np.fft.rfft(frames * np.hanning(512), 512)) ** 2',
        '    mel = np.log(np.maximum(spectrum @ mel_filterbank(512, 32, 80, 8000).T, 1e-10))',
        '    return dct(mel, type=2, axis=1, norm="ortho")[:, :13].astype(np.float32)',
    ], start_line=189)
    expl(doc, [
        ("191", "31 frame dài 512 mẫu, hop 512 — các frame liền kề, không chồng lấn và "
                "cũng không có khoảng hở. 31 × 512 = 15.872 mẫu, tức bỏ 128 mẫu cuối của "
                "tín hiệu. Con số 31 là cấu hình quen thuộc của Edge Impulse."),
        ("192", "Hann thay vì Hamming: cửa sổ Hann về đúng 0 ở hai biên nên triệt rò rỉ "
                "tốt hơn, đổi lại mất một chút thông tin ở mép frame. 512 mẫu đưa vào FFT "
                "512 điểm — lần này không cắt bớt như nhánh 1."),
        ("193", "32 dải Mel trải từ 80 Hz tới 8.000 Hz, tức toàn dải Nyquist của 16 kHz. "
                "Nhánh 1 dừng ở 6.500 Hz theo mô tả bài báo; ở đây không bỏ dải nào."),
        ("194", "Cắt còn 13 hệ số DCT. Đây chính là biến thể được biện minh bằng phép kiểm "
                "chứng Parseval ở Chương 18: 13 hệ số giữ 99,63% năng lượng của 20 hệ số."),
    ])
    code_box(doc, [
        'def esp_dsp_features(audio: np.ndarray) -> np.ndarray:',
        '    """Khớp compute_mfcc_like_features: 32x13 log-energy, không DCT."""',
        '    frames = frame_signal(audio, 512, 512, 32) * np.hanning(512)',
        '    spectrum = np.abs(np.fft.rfft(frames, 512)) ** 2',
        '    features = np.empty((32, 13), dtype=np.float32)',
        '    for band in range(13):',
        '        features[:, band] = np.log(np.sum(spectrum[:, band * 19:(band + 1) * 19],',
        '                                             axis=1) / (512.0 * 512.0) + 1e-6)',
        '    return features[..., np.newaxis]',
    ], start_line=197)
    expl(doc, [
        ("199", "32 frame, và nhân cửa sổ ngay trong biểu thức (khác nhánh 2 nhân ở dòng "
                "sau). Hiệu năng như nhau; cách viết này gộp hai bước vào một dòng."),
        ("200", "Phổ công suất giống hệt hai nhánh trên — phần lõi DSP không đổi."),
        ("201", "Mảng kết quả (32 frame × 13 dải), chưa có trục kênh."),
        ("202–204", "Đây là chỗ khác biệt cốt lõi: KHÔNG có DCT, và các dải được chia đều "
                    "theo bin chứ không theo thang Mel. Mỗi dải lấy 19 bin liên tiếp "
                    "(13 × 19 = 247 bin, trên tổng 257 bin của FFT 512 — 10 bin cao nhất bị "
                    "bỏ). Năng lượng dải được chia cho 512² để chuẩn hoá theo định lý "
                    "Parseval của FFT, cộng 1e-6 để tránh log(0)."),
        ("205", "features[..., np.newaxis] thêm một trục: (32, 13) → (32, 13, 1). Trục thứ "
                "ba là “kênh màu” mà Conv2D yêu cầu — dù ở đây chỉ có một kênh."),
    ])
    para(doc, "Ba bộ đặc trưng được đăng ký trong một dict để main() lặp qua:", space_before=3)
    code_box(doc, [
        'FEATURES = {',
        '    "nhanh1_paper": paper_features,',
        '    "nhanh2_ei13": ei13_features,',
        '    "nhanh3_esp_dsp": esp_dsp_features,',
        '}',
    ], start_line=208)
    expl(doc, [
        ("208–212", "Dict ánh xạ tên nhánh → hàm trích đặc trưng. Nhờ cấu trúc này, thêm "
                    "một nhánh thứ tư chỉ cần viết hàm và thêm một dòng ở đây; toàn bộ "
                    "phần trích xuất, huấn luyện, đánh giá, xuất báo cáo tự động chạy "
                    "theo. Đây là lợi ích trực tiếp của việc dùng dict thay vì if/elif."),
    ])
    table(doc,
          ["Khác biệt", "Nhánh 1", "Nhánh 2", "Nhánh 3"],
          [["Số frame × độ dài", "40 × 280", "31 × 512", "32 × 512"],
           ["Cửa sổ", "Hamming 280", "Hann 512", "Hann 512"],
           ["FFT", "256 (cắt từ 280)", "512", "512"],
           ["Dải tần", "40 Mel, 100–6.500 Hz", "32 Mel, 80–8.000 Hz", "13 dải đều, 19 bin/dải"],
           ["Log", "có", "có", "có (chia 512²)"],
           ["DCT", "có, ortho", "có, ortho", "KHÔNG"],
           ["Số hệ số", "20", "13", "13"]],
          [3.6, 4.3, 4.3, 4.2],
          caption="Bảng 10.1. Ba bộ đặc trưng đặt cạnh nhau.",
          font_size=9.4)
    callout(doc, "Tư duy:",
            "Nhánh 3 là ví dụ đắt giá nhất trong tệp này, và nó thất bại vì ba lý do cộng "
            "lại. Thứ nhất, bỏ DCT nghĩa là giữ lại 13 dải có tương quan rất mạnh với nhau "
            "và không được “trắng hoá” — mạng phải tự học phép biến đổi mà DCT đã làm sẵn "
            "miễn phí. Thứ hai, chia dải đều theo bin chứ không theo Mel khiến các dải ở "
            "tần số cao rộng gấp nhiều lần về mặt cảm nhận so với tần số thấp. Thứ ba và "
            "quan trọng nhất: đặc trưng không được chuẩn hoá trung bình/phương sai, nên "
            "đầu vào chỉ dao động trong một khoảng rất hẹp quanh một hằng số, gradient "
            "nhỏ đến mức mô hình hội tụ về nghiệm hằng (luôn đoán một lớp). Kết quả 16,67% "
            "= 1/6 chính là dấu hiệu của nghiệm hằng đó, không phải của một mô hình “học "
            "kém”. Bài học: mọi phép rút gọn đặc trưng phải kèm kiểm tra phân bố đầu vào.", "why")
    callout(doc, "Cạm bẫy:",
            "Nếu bạn muốn cứu nhánh 3, đừng chỉ tăng epoch — mô hình đã hội tụ về nghiệm "
            "sai. Hãy chuẩn hoá từng dải theo trung bình và độ lệch chuẩn tính trên tập "
            "train, hoặc chuyển sang thang dB có tham chiếu, rồi huấn luyện lại từ đầu. "
            "Một phép kiểm tra rẻ tiền trước khi huấn luyện: in ra min, max, trung bình, "
            "độ lệch chuẩn của tensor đặc trưng. Nếu độ lệch chuẩn dưới 10⁻² thì gần như "
            "chắc chắn mô hình sẽ không học được.", "warn")


def ch11_extract(doc):
    heading(doc, "Chương 11. Trích đặc trưng cho cả 9.000 mẫu — extract_all (dòng 215–218)", 1)
    para(doc, "Đây là cầu nối giữa âm thanh thô và mạng nơ-ron. Hàm ngắn nhưng làm hai "
              "việc: biến đổi hàng loạt, và đo luôn thời gian.")
    code_box(doc, [
        'def extract_all(audio: np.ndarray, extractor) -> Tuple[np.ndarray, float]:',
        '    started = time.perf_counter()',
        '    value = np.stack([extractor(item) for item in audio])',
        '    return value, (time.perf_counter() - started) * 1000.0 / len(audio)',
    ], start_line=215)
    expl(doc, [
        ("216", "Lấy mốc thời gian trước khi vào vòng lặp. perf_counter là đồng hồ đơn điệu "
                "(không bị chỉnh theo giờ hệ thống) với độ phân giải micro-giây — phù hợp "
                "để đo những việc chỉ mất vài ms."),
        ("217", "List comprehension gọi hàm trích đặc trưng cho từng mẫu, rồi np.stack ghép "
                "9.000 kết quả thành một mảng lớn: (9000, 40, 20) với nhánh 1. Mỗi phần tử "
                "đều có cùng shape nhờ bước chuẩn hoá ở Chương 4 — nếu chỉ một mẫu lệch, "
                "stack sẽ ném lỗi ngay tại đây."),
        ("218", "Tổng thời gian chia cho số mẫu, đổi sang ms. Đơn vị ms/mẫu tiện so sánh với "
                "thời gian suy luận trên chip ở cùng đơn vị."),
    ])
    callout(doc, "Tư duy:",
            "Vì sao đo thời gian DSP ngay trong lúc trích xuất thay vì viết một hàm "
            "benchmark riêng? Vì bạn muốn con số gắn với đúng đặc trưng đang dùng — nếu "
            "sau này sửa cửa sổ hay số frame, số đo tự cập nhật. Cái giá là con số này bao "
            "gồm cả overhead Python (gọi hàm, tạo mảng), nên nó chỉ có nghĩa tương đối "
            "giữa các nhánh trên cùng một máy. Muốn con số tuyệt đối thì phải đo lặp trên "
            "cùng một mẫu, nhiều lần, rồi lấy trung vị. Trong báo cáo, con số này được ghi "
            "rõ là “DSP trên PC” để không ai nhầm với thời gian trên chip.", "why")


def ch12_models(doc):
    heading(doc, "Chương 12. Dựng ba kiến trúc mạng — build_models (dòng 221–240)", 1)
    para(doc, "Toàn bộ ba mạng chỉ chiếm 19 dòng. Điều đáng học không nằm ở cú pháp Keras "
              "mà ở chỗ mỗi lớp được thêm vào để giải quyết một vấn đề cụ thể.")
    code_box(doc, [
        'def build_models(input_shapes: Dict[str, Tuple[int, ...]]) -> Dict[str, tf.keras.Model]:',
        '    paper = models.Sequential([layers.Input(input_shapes["nhanh1_paper"])])',
        '    for filters in (16, 32, 64, 64):',
        '        paper.add(layers.Conv1D(filters, 3, padding="same"))',
        '        paper.add(layers.BatchNormalization())',
        '        paper.add(layers.ReLU())',
        '        paper.add(layers.MaxPooling1D(2))',
        '        paper.add(layers.Dropout(0.35))',
        '    paper.add(layers.Flatten())',
        '    paper.add(layers.Dense(6, activation="softmax"))',
    ], start_line=221)
    expl(doc, [
        ("221", "Hàm nhận dict shape đầu vào thay vì tự đoán. Nhờ vậy cùng một hàm dựng "
                "được cả ba mạng có tensor vào khác nhau, và nếu bạn đổi bộ đặc trưng thì "
                "mạng tự khớp."),
        ("222", "Sequential bắt đầu bằng layers.Input(shape). Khai báo Input tường minh "
                "(thay vì input_shape ở lớp đầu) giúp mô hình có shape xác định ngay khi "
                "dựng — cần thiết để đếm tham số và để chuyển sang TFLite."),
        ("223", "Vòng lặp bốn khối với số kênh 16 → 32 → 64 → 64. Quy ước phổ biến: mỗi "
                "lần MaxPool giảm một nửa chiều dài thời gian thì tăng gấp đôi số kênh, "
                "giữ khối lượng tính toán mỗi tầng gần như không đổi."),
        ("224", "Conv1D với kernel 3 và padding=\"same\": trích mẫu cục bộ trên trục thời "
                "gian, giữ nguyên độ dài để không mất frame ở biên. Dùng 1D chứ không 2D vì "
                "đầu vào là chuỗi vector MFCC theo thời gian, không phải ảnh."),
        ("225", "BatchNorm chuẩn hoá đầu ra của lớp tích chập theo mini-batch: giúp huấn "
                "luyện ổn định và hội tụ nhanh hơn nhiều. Đây cũng là lớp đắt nhất khi "
                "chạy trên vi điều khiển, vì mỗi phần tử phải làm thêm phép nhân, cộng và "
                "khai căn — một phần lý do suy luận nhánh 1 tốn 9,4 ms trên chip."),
        ("226", "ReLU sau BatchNorm. Thứ tự này quan trọng: BatchNorm trước, kích hoạt sau "
                "— nếu đảo lại, phân bố đầu vào của BatchNorm bị chặn ở 0 và mất một nửa "
                "thông tin."),
        ("227", "MaxPooling1D(2) giảm một nửa chiều dài, đồng thời tăng vùng nhìn hiệu "
                "dụng (receptive field): sau bốn lần pool, mỗi nơ-ron ở tầng cuối “nhìn” "
                "được khoảng 31 frame — gần trọn cửa sổ 1 giây."),
        ("228", "Dropout 0.35 tắt ngẫu nhiên 35% nơ-ron khi huấn luyện. Với chỉ 7.200 mẫu "
                "train và 22.582 tham số, đây là hàng rào chống overfit chính. Lúc suy "
                "luận, Dropout không làm gì — nên nó không tốn thời gian trên chip."),
        ("229–230", "Flatten rồi Dense(6, softmax): sáu đầu ra, tổng bằng 1, đọc trực tiếp "
                    "thành xác suất. Softmax đi kèm sparse categorical cross-entropy là "
                    "cặp chuẩn cho phân loại đa lớp."),
    ])
    code_box(doc, [
        '    ei = models.Sequential([',
        '        layers.Input(input_shapes["nhanh2_ei13"]), layers.Conv1D(8, 3, activation="relu", padding="same"),',
        '        layers.MaxPooling1D(2), layers.Dropout(0.25), layers.Conv1D(16, 3, activation="relu", padding="same"),',
        '        layers.MaxPooling1D(2), layers.Flatten(), layers.Dense(6, activation="softmax")])',
        '    esp = models.Sequential([',
        '        layers.Input(input_shapes["nhanh3_esp_dsp"]), layers.Conv2D(8, 3, activation="relu", padding="same"),',
        '        layers.MaxPooling2D(2), layers.Conv2D(16, 3, activation="relu", padding="same"),',
        '        layers.MaxPooling2D(2), layers.Flatten(), layers.Dense(32, activation="relu"),',
        '        layers.Dropout(0.25), layers.Dense(6, activation="softmax")])',
        '    return {"nhanh1_paper": paper, "nhanh2_ei13": ei, "nhanh3_esp_dsp": esp}',
    ], start_line=231)
    expl(doc, [
        ("231–234", "Nhánh 2 chỉ có hai khối tích chập (8 rồi 16 kênh), không BatchNorm, "
                    "Dropout 0,25. Kết quả là 1.398 tham số — nhỏ hơn nhánh 1 mười sáu lần. "
                    "Việc bỏ BatchNorm chính là lý do suy luận chỉ mất 1,3 ms trên chip."),
        ("235–239", "Nhánh 3 dùng Conv2D vì tensor vào có ba chiều (32, 13, 1). Thêm Dense "
                    "32 trước lớp ra để tăng khả năng biểu diễn — và đó cũng là nguồn tham "
                    "số lớn thứ hai (13.766). Thêm tham số không cứu được đặc trưng kém."),
        ("240", "Trả về dict theo tên, khớp với tên trong FEATURES. Nhờ vậy main() lặp qua "
                "một cấu trúc duy nhất và mọi kết quả được gắn nhãn nhất quán từ đầu đến "
                "cuối."),
    ])
    table(doc,
          ["Nhánh", "Kiến trúc", "Tham số", "Suy luận PC (INT8)"],
          [["Nhánh 1", "Conv1D 16-32-64-64 + BN + pool + dropout 0,35", "22.582", "0,283 ms"],
           ["Nhánh 2", "Conv1D 8-16 + pool + dropout 0,25", "1.398", "0,056 ms"],
           ["Nhánh 3", "Conv2D 8-16 + pool + Dense 32 + dropout 0,25", "13.766", "0,402 ms"]],
          [2.4, 7.6, 2.4, 3.4],
          caption="Bảng 12.1. Ba kiến trúc và cái giá của chúng.",
          font_size=9.4)
    callout(doc, "Tư duy:",
            "Số tham số không tỉ lệ thuận với độ chính xác. Nhánh 1 có 22.582 tham số và "
            "đạt 93,89%; nhánh 2 chỉ 1.398 tham số mà vẫn đạt 88,67% — mất 5,2 điểm để "
            "giảm 16 lần kích thước. Trong khi đó nhánh 3 có 13.766 tham số (gần bằng nhánh "
            "1) nhưng vô dụng, vì vấn đề của nó không nằm ở mô hình mà ở đặc trưng đầu vào. "
            "Khi một mô hình cho kết quả quanh mức đoán ngẫu nhiên, việc thêm lớp và thêm "
            "tham số là phản ứng sai — hãy kiểm tra dữ liệu và đặc trưng trước.", "why")
    callout(doc, "Cạm bẫy:",
            "BatchNorm là “bẫy” phổ biến khi triển khai lên vi điều khiển: nó hoạt động "
            "khác nhau ở chế độ train và inference, và nếu bạn tự viết kernel cho chip thì "
            "phải hợp nhất (fold) BatchNorm vào trọng số của lớp tích chập trước đó. "
            "TFLite Micro làm việc này tự động, nhưng nếu bạn thấy suy luận trên chip chậm "
            "bất thường so với số tham số, hãy kiểm tra xem mô hình đã được tối ưu hay chưa.", "warn")


def build(doc):
    ch10_features(doc)
    ch11_extract(doc)
    ch12_models(doc)
