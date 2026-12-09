# -*- coding: utf-8 -*-
"""Chương 5–9: lớp nhiễu, tạo dataset, mel filterbank, chia frame, đặc trưng nhánh 1."""

from __future__ import annotations

from day_lib import bullet, callout, code_box, expl, heading, para


def ch05_noise(doc):
    heading(doc, "Chương 5. Sinh lớp nhiễu — make_noise_samples (dòng 86–111)", 1)
    para(doc, "Speech Commands không có thư mục lớp “noise”. Nó chỉ có sáu tệp "
              "_background_noise_ dài hàng phút. Muốn có một lớp thứ sáu đúng nghĩa, bạn "
              "phải tự cắt các tệp đó thành 1.500 đoạn 1 giây, và cắt sao cho chúng khác "
              "nhau. Hàm dưới đây làm đúng việc đó.")
    code_box(doc, [
        'def make_noise_samples(root: Path, count: int, rng: np.random.Generator) -> np.ndarray:',
        '    """Cắt noise 1 giây từ background noise rồi cộng Gaussian noise nhẹ."""',
        '    backgrounds = wav_files(root / "_background_noise_")',
        '    if not backgrounds:',
        '        raise FileNotFoundError("Không tìm thấy _background_noise_ trong archive.")',
        '    result = np.empty((count, WINDOW), dtype=np.float32)',
        '    for i in range(count):',
        '        source = backgrounds[i % len(backgrounds)]',
        '        audio, sr = sf.read(source, dtype="float32", always_2d=False)',
        '        audio = np.asarray(audio)',
        '        if audio.ndim > 1:',
        '            audio = audio.mean(axis=1)',
        '        if sr != SAMPLE_RATE:',
        '            audio = resample_poly(audio, SAMPLE_RATE, sr).astype(np.float32)',
        '        start = int(rng.integers(0, max(1, len(audio) - WINDOW + 1)))',
        '        segment = audio[start:start + WINDOW]',
        '        if segment.size < WINDOW:',
        '            segment = np.pad(segment, (0, WINDOW - segment.size))',
        '        peak = np.max(np.abs(segment))',
        '        if peak > 0:',
        '            segment = segment / peak',
        '        white = rng.normal(0.0, 0.015, WINDOW).astype(np.float32)',
        '        mixed = segment * 0.85 + white',
        '        peak = np.max(np.abs(mixed))',
        '        result[i] = mixed / peak if peak > 1 else mixed',
        '    return result',
    ], start_line=86)
    expl(doc, [
        ("86", "Chữ ký hàm nhận rng (bộ sinh số ngẫu nhiên) từ ngoài vào thay vì tự tạo "
               "bên trong. Đây là quyết định quan trọng: cùng một rng thì kết quả tái lập "
               "được, và rng này còn được dùng tiếp ở prepare_dataset."),
        ("88", "Chỉ lấy các tệp .wav trong _background_noise_. wav_files trả về danh sách "
               "đã sắp xếp, nên thứ tự tệp là xác định giữa các lần chạy."),
        ("89–90", "Kiểm tra và báo lỗi ngay bằng thông báo đọc được. Nếu bỏ hai dòng này, "
                  "lỗi sẽ nổ muộn hơn dưới dạng chia cho 0 hoặc mảng rỗng, và bạn sẽ mất "
                  "thời gian tìm nguyên nhân."),
        ("91", "Cấp phát trước toàn bộ mảng kết quả. Dùng np.empty thay vì append trong "
               "vòng lặp vì số phần tử đã biết trước — nhanh hơn và không cấp phát lại."),
        ("93", "i % len(backgrounds) xoay vòng qua các tệp noise. Phép chia lấy dư vừa "
               "phân bố đều 1.500 mẫu cho 6 tệp (250 đoạn mỗi tệp), vừa không bao giờ "
               "vượt chỉ số."),
        ("94–97", "Đọc bằng soundfile với dtype float32 (miền −1..1) và always_2d=False để "
                  "tệp mono trả về mảng 1 chiều. Nếu tệp là stereo, lấy trung bình hai "
                  "kênh — toàn bộ pipeline chỉ nhận mono, và trộn kênh là cách gộp trung "
                  "tính nhất."),
        ("98–99", "resample_poly là bộ lọc đa pha: nó vừa đổi tốc độ lấy mẫu vừa lọc "
                  "chống chồng phổ. Dùng nó thay vì nội suy tuyến tính để không tạo "
                  "thành phần tần số giả."),
        ("100–101", "Chọn điểm bắt đầu ngẫu nhiên trong khoảng còn đủ 1 giây. max(1, ...) "
                    "để tránh biên trên bằng 0 khi tệp ngắn hơn cửa sổ; rng.integers lấy "
                    "biên trên mở, nên start + WINDOW không vượt len(audio)."),
        ("102–103", "Nếu đoạn cắt ra ngắn hơn 16.000 mẫu (tệp noise ngắn, hoặc sau khi "
                    "resample), đệm 0 ở cuối cho đúng độ dài. Không có bước này thì "
                    "np.stack ở hàm sau sẽ lỗi vì các mẫu khác kích thước."),
        ("104–106", "Chuẩn hoá biên độ về 1. Nhờ vậy mọi lớp đều có mức đỉnh như nhau, mô "
                    "hình không thể đoán lớp chỉ nhờ “to hay nhỏ”."),
        ("107", "Thêm nhiễu trắng chuẩn 0, độ lệch 0,015 — tức khoảng 1,5% toàn thang. "
                "Đây là mức rất nhẹ, đủ để phá tính “im lặng tuyệt đối”."),
        ("108", "Trộn: nền giữ 85% biên độ, cộng thêm nhiễu trắng. Hệ số 0,85 làm nền "
                "bớt “sạch”, buộc mô hình học đặc trưng phổ chứ không học một mẫu nền cố "
                "định."),
        ("109–110", "Chỉ chuẩn hoá lại khi biên độ vượt 1 (tránh méo do cắt biên); nếu "
                    "không, giữ nguyên mức năng lượng tự nhiên của đoạn noise."),
    ])
    callout(doc, "Tư duy:",
            "Lớp noise là bài kiểm tra tính thực dụng của cả hệ thống. Trên thiết bị thật, "
            "phần lớn thời gian micro thu được là không có lệnh; nếu mô hình không có lớp "
            "“không phải lệnh”, nó sẽ luôn trả về một trong năm lệnh. Vì vậy lớp thứ sáu "
            "không phải để làm đẹp bảng kết quả, mà để mô hình có quyền từ chối. Cách sinh "
            "ở đây cố tình đơn giản (cắt ngẫu nhiên + nhiễu trắng nhẹ) vì mục tiêu là tái "
            "lập được, không phải mô phỏng hiện trường hoàn hảo. Kết quả thực nghiệm cho "
            "thấy lựa chọn này khá dễ: lớp noise đạt 150/150 ở cả nhánh 1 và nhánh 2 — dấu "
            "hiệu cho thấy nếu muốn mô hình chống nhiễu tốt hơn, cần noise khó hơn (tiếng "
            "quạt, nhạc, giọng nói xa).", "why")
    callout(doc, "Cạm bẫy:",
            "Đừng bao giờ lấy đoạn noise từ cùng tệp mà bạn dùng để đánh giá, và đừng sinh "
            "noise ngay trước khi chia tập nếu bạn có ý định “dễ hơn cho test”. Ở script "
            "này noise được sinh một lần, gán nhãn 5, rồi chia chung với mọi lớp — nhờ vậy "
            "không có đường rò rỉ nào từ lúc sinh đến lúc đánh giá.", "warn")


def ch06_dataset(doc):
    heading(doc, "Chương 6. Tạo bộ 9.000 mẫu và phép chia dùng chung — prepare_dataset "
                 "(dòng 114–151)", 1)
    para(doc, "Đây là hàm quan trọng nhất về mặt phương pháp. Nó quyết định ba nhánh có "
              "cùng một sân chơi hay không. Nếu mỗi nhánh tự chia dữ liệu, mọi so sánh về "
              "sau đều vô nghĩa.")
    code_box(doc, [
        'def prepare_dataset(root: Path) -> Tuple[np.ndarray, np.ndarray, Dict[str, np.ndarray]]:',
        '    """Chọn chính xác 1.500 mẫu/lớp và tạo split dùng chung cho mọi nhánh."""',
        '    rng = np.random.default_rng(SEED)',
        '    samples: List[np.ndarray] = []',
        '    labels: List[int] = []',
        '    manifest: List[Dict[str, str]] = []',
        '    for label_name in CLASSES[:-1]:',
        '        files = wav_files(root / label_name)',
        '        if len(files) < 1500:',
        '            raise RuntimeError(f"Lớp {label_name} chỉ có {len(files)} file, cần 1.500.")',
        '        order = rng.permutation(len(files))[:1500]',
        '        for index in order:',
        '            audio, sr = sf.read(files[index], dtype="float32", always_2d=False)',
        '            if np.asarray(audio).ndim > 1:',
        '                audio = np.asarray(audio).mean(axis=1)',
        '            samples.append(normalize_audio(audio, sr))',
        '            labels.append(CLASS_TO_ID[label_name])',
        '            manifest.append({"label": label_name, "source": str(files[index].relative_to(root))})',
        '    noise = make_noise_samples(root, 1500, rng)',
        '    for i, audio in enumerate(noise):',
        '        samples.append(audio)',
        '        labels.append(CLASS_TO_ID["noise"])',
        '        manifest.append({"label": "noise", "source": f"_background_noise_/generated_{i:04d}"})',
    ], start_line=114)
    expl(doc, [
        ("116", "rng lấy seed 42 và được truyền tiếp cho make_noise_samples. Chỉ một nguồn "
                "ngẫu nhiên cho cả quá trình nghĩa là thứ tự chọn mẫu và nội dung noise "
                "luôn khớp nhau giữa các lần chạy."),
        ("117–119", "Ba danh sách song song: âm thanh, nhãn số, và manifest (bản ghi nguồn "
                    "gốc). Danh sách thứ ba không phục vụ huấn luyện mà phục vụ truy vết: "
                    "khi một mẫu bị đoán sai, bạn phải biết nó đến từ tệp nào."),
        ("120", "CLASSES[:-1] duyệt năm lớp lệnh, bỏ phần tử cuối là “noise” vì lớp đó "
                "không có thư mục tương ứng. Cắt bằng slice thay vì viết tay danh sách "
                "giúp chỉ có một nơi định nghĩa thứ tự lớp."),
        ("121–123", "Đọc danh sách tệp và kiểm tra đủ 1.500. Bộ dữ liệu gốc có khoảng "
                    "1.500–4.000 tệp mỗi lớp tùy từ khóa; nếu bản tải về thiếu, hàm dừng "
                    "ngay với thông báo nêu rõ lớp nào thiếu bao nhiêu."),
        ("124", "rng.permutation xáo trộn chỉ số tệp rồi lấy 1.500 đầu. Đây là chi tiết dễ "
                "bị bỏ qua nhất: các tệp trong bộ dữ liệu gốc được nhóm theo người nói, "
                "nên lấy 1.500 tệp đầu tiên sẽ khiến tập dữ liệu chỉ gồm vài giọng. Xáo "
                "trộn trước khi cắt là cách rẻ nhất để có 1.500 mẫu đa dạng giọng."),
        ("125–128", "Đọc từng tệp, nếu stereo thì trộn kênh. Làm lại việc này ở đây (dù "
                    "make_noise_samples cũng làm) vì đây là hai nguồn dữ liệu khác nhau."),
        ("129", "normalize_audio lo resample, cắt/đệm đúng 16.000 mẫu và chuẩn hoá biên "
                "độ. Mọi mẫu đi ra khỏi bước này có cùng hình dạng và cùng thang đo — "
                "điều kiện bắt buộc để np.stack ở dưới chạy được."),
        ("130", "Nhãn số lấy từ CLASS_TO_ID, không lấy theo thứ tự xuất hiện. Nhờ vậy nhãn "
                "0–5 luôn ứng với backward…noise, và bảng kết quả đọc được mà không cần "
                "tra cứu thêm."),
        ("131", "Manifest ghi đường dẫn tương đối so với thư mục gốc bộ dữ liệu, không ghi "
                "đường dẫn tuyệt đối. Nhờ vậy dataset_manifest.csv vẫn đúng khi bạn "
                "chuyển dự án sang máy khác."),
        ("132–136", "Sinh 1.500 mẫu noise và ghi nhãn 5 cho tất cả. Chuỗi f\"...generated_"
                    "{i:04d}\" đánh số 0000–1499 để manifest cho biết mẫu noise nào là mẫu "
                    "thứ bao nhiêu, phục vụ việc tái tạo khi cần."),
    ])

    para(doc, "Phần thứ hai của hàm biến ba danh sách thành mảng và tạo phép chia:", space_before=4)
    code_box(doc, [
        '    x = np.stack(samples).astype(np.float32)',
        '    y = np.asarray(labels, dtype=np.int64)',
        '    ids = np.arange(len(y))',
        '    train, remainder = train_test_split(ids, test_size=0.2, random_state=SEED, stratify=y)',
        '    valid, test = train_test_split(remainder, test_size=0.5, random_state=SEED,',
        '                                   stratify=y[remainder])',
        '    splits = {"train": np.sort(train), "validation": np.sort(valid), "test": np.sort(test)}',
        '    np.savez_compressed(OUT / "dataset_9000.npz", audio=x, labels=y, **splits)',
        '    with (OUT / "dataset_manifest.csv").open("w", newline="", encoding="utf-8") as file:',
        '        writer = csv.DictWriter(file, fieldnames=("index", "label", "source"))',
        '        writer.writeheader()',
        '        for i, item in enumerate(manifest):',
        '            writer.writerow({"index": i, **item})',
        '    print(f"[DATA] {len(y)} samples: train={len(train)}, val={len(valid)}, test={len(test)}")',
        '    return x, y, splits',
    ], start_line=137)
    expl(doc, [
        ("137", "np.stack ghép 9.000 mảng 1 chiều thành ma trận (9000, 16000). Đây là lý do "
                "mọi mẫu phải cùng độ dài: stack không cho phép kích thước lệch nhau."),
        ("138", "Nhãn sang int64 — kiểu mà Keras mong đợi cho "
                "sparse_categorical_crossentropy."),
        ("139", "ids là dãy 0..8999. Chia trên chỉ số chứ không chia trên mảng âm thanh: "
                "nhẹ hơn nhiều và tránh việc scikit-learn phải copy 576 MB dữ liệu."),
        ("140", "Lần chia thứ nhất tách 20% ra khỏi 80%. stratify=y giữ tỉ lệ sáu lớp "
                "bằng nhau trong cả hai phần, nên không có tập nào thiếu lớp."),
        ("141–142", "Lần chia thứ hai chia đôi phần còn lại — 10% validation, 10% test. "
                    "Chú ý stratify=y[remainder], không phải y: phải lấy nhãn của đúng tập "
                    "con đang chia, nếu không scikit-learn sẽ báo lỗi số phần tử lệch."),
        ("143", "np.sort từng tập chỉ số. Sắp xếp không ảnh hưởng kết quả học nhưng làm "
                "npz dễ đọc, dễ so sánh giữa các lần chạy, và làm việc debug theo chỉ số "
                "trở nên trực quan."),
        ("144", "Lưu cả dữ liệu lẫn ba tập chỉ số vào một tệp nén. Đây chính là cơ chế "
                "“cùng một sân chơi”: cả ba nhánh đọc lại đúng tệp này, không nhánh nào "
                "tự chia lại. Nếu chỉ lưu dữ liệu mà không lưu split, mỗi lần chạy với "
                "seed khác nhau sẽ ra tập test khác nhau và mọi so sánh thành vô nghĩa."),
        ("145–149", "Ghi manifest kèm cột index khớp đúng vị trí trong mảng x. Đây là cầu "
                    "nối giữa “mẫu thứ 4231” và “tệp left/xxx_nohash_1.wav”."),
        ("150", "In số lượng thực tế của ba tập để bạn kiểm tra bằng mắt ngay khi chạy: "
                "phải là 7.200 / 900 / 900. Nếu ra số khác, phép chia đã sai."),
    ])
    callout(doc, "Tư duy:",
            "Ba quyết định ở hàm này là toàn bộ giá trị phương pháp của thực nghiệm. Thứ "
            "nhất, đúng 1.500 mẫu mỗi lớp: mất cân bằng lớp sẽ khiến accuracy bị chi phối "
            "bởi lớp nhiều mẫu, còn các chỉ số macro thì dao động mạnh. Thứ hai, lưu phép "
            "chia thành tệp thay vì tính lại: nếu ba nhánh chia riêng, bạn không bao giờ "
            "biết chênh lệch 5 điểm là do kiến trúc hay do tập test dễ hơn. Thứ ba, chia "
            "hai bước 80/10/10: tập validation tách khỏi test để việc theo dõi trong lúc "
            "huấn luyện không làm ô nhiễm tập đánh giá cuối cùng.", "why")
    callout(doc, "Cạm bẫy:",
            "576 MB dữ liệu âm thanh trong bộ nhớ là giới hạn thật của máy 8 GB RAM. Nếu "
            "bạn tăng lên 20 lớp, hãy chuyển sang int16 trước khi stack (giảm một nửa) hoặc "
            "lưu từng mảng memmap. Ngoài ra savez_compressed chậm hơn savez vài chục giây "
            "nhưng tệp nhỏ hơn nhiều lần — với dữ liệu âm thanh, đây là đánh đổi nên chọn.", "warn")


def ch07_mel(doc):
    heading(doc, "Chương 7. Bộ lọc Mel — mel_filterbank (dòng 154–167)", 1)
    para(doc, "Bộ lọc Mel là cầu nối giữa phổ Fourier (mà máy tính tính được) và cách tai "
              "người phân biệt âm thanh. Chỉ 14 dòng code, nhưng mỗi dòng đều có lý do tồn "
              "tại.")
    code_box(doc, [
        'def mel_filterbank(n_fft: int, n_mels: int, low: float, high: float) -> np.ndarray:',
        '    """Tạo tam giác Mel theo công thức HTK, trả về [n_mels, n_fft/2+1]."""',
        '    hz_to_mel = lambda hz: 2595.0 * np.log10(1.0 + hz / 700.0)',
        '    mel_to_hz = lambda mel: 700.0 * (10.0 ** (mel / 2595.0) - 1.0)',
        '    points = np.linspace(hz_to_mel(low), hz_to_mel(high), n_mels + 2)',
        '    bins = np.floor((n_fft + 1) * mel_to_hz(points) / SAMPLE_RATE).astype(int)',
        '    bank = np.zeros((n_mels, n_fft // 2 + 1), dtype=np.float32)',
        '    for m in range(1, n_mels + 1):',
        '        left, center, right = bins[m - 1:m + 2]',
        '        center = max(center, left + 1)',
        '        right = max(right, center + 1)',
        '        bank[m - 1, left:center] = np.linspace(0, 1, center - left, endpoint=False)',
        '        bank[m - 1, center:right] = np.linspace(1, 0, right - center, endpoint=False)',
        '    return bank',
    ], start_line=154)
    expl(doc, [
        ("154", "Bốn tham số đủ để mô tả mọi biến thể Mel: kích thước FFT, số dải, tần số "
                "thấp nhất và cao nhất. Nhánh 1 gọi (256, 40, 100, 6500), nhánh 2 gọi "
                "(512, 32, 80, 8000) — cùng một hàm, hai cấu hình."),
        ("156", "Công thức HTK: mel = 2595·log10(1 + f/700). Đây là phép nén phi tuyến: "
                "dưới 1 kHz gần như tuyến tính, trên 1 kHz nén mạnh dần. Nhờ vậy 40 dải "
                "Mel phân bố đều theo cảm nhận, không dồn hết vào tần số cao."),
        ("157", "Hàm nghịch đảo, cần để biến các điểm Mel cách đều trở lại Hz rồi mới quy "
                "về chỉ số bin FFT."),
        ("158", "n_mels + 2 điểm, không phải n_mels: mỗi bộ lọc tam giác cần một đỉnh và "
                "hai chân, và chân của bộ lọc này là đỉnh của bộ lọc kề. Hai điểm dư chính "
                "là hai chân biên."),
        ("159", "Quy đổi Hz sang chỉ số bin: (n_fft + 1)·f/fs rồi lấy floor. Cộng 1 rồi "
                "floor là quy ước bin trung tâm của FFT, khớp với cách tính của librosa và "
                "của mã C trên chip; sai chỗ này sẽ lệch một bin và làm đặc trưng khác đi "
                "giữa PC và thiết bị."),
        ("160", "Ma trận thưa (n_mels, n_fft/2+1), khởi tạo 0. Mỗi hàng là một bộ lọc; "
                "nhân với phổ công suất sẽ cho năng lượng của dải đó."),
        ("161–162", "Với mỗi bộ lọc m, lấy ba mốc liên tiếp: chân trái, đỉnh, chân phải."),
        ("163–164", "Ép đỉnh và chân phải phải lớn hơn mốc trước ít nhất 1 bin. Ở tần số "
                    "thấp, các mốc Mel có thể rơi vào cùng một bin; nếu không ép, tam giác "
                    "sẽ có độ rộng 0 và bộ lọc đó luôn bằng 0 — mất hẳn một dải."),
        ("165–166", "Vẽ sườn lên (0→1) và sườn xuống (1→0) bằng linspace với "
                    "endpoint=False. Không dùng endpoint=True vì đỉnh đã được đặt bởi dòng "
                    "sau; nếu cả hai đều chứa 1 thì đỉnh bị cộng đôi và bộ lọc không còn "
                    "tổng năng lượng chuẩn."),
    ])
    callout(doc, "Tư duy:",
            "Vì sao không dùng thẳng phổ FFT? Vì 129 bin của FFT 256 điểm đặt quá nhiều "
            "trọng số ở tần số cao, nơi năng lượng giọng nói rất nhỏ, trong khi tai người "
            "phân biệt rất kém ở đó. Bộ lọc Mel gộp các bin theo thang cảm nhận, vừa giảm "
            "số chiều từ 129 xuống 40, vừa làm đặc trưng bền hơn với thay đổi cao độ. Vì "
            "sao tự viết thay vì librosa.feature.melspectrogram? Vì bạn cần đúng cùng một "
            "phép tính ở ba nơi: Python khi huấn luyện, C khi chạy trên ESP32, và bài báo "
            "khi đối chiếu. Thư viện có thể đổi mặc định giữa các phiên bản; 14 dòng này "
            "thì không.", "why")
    callout(doc, "Cạm bẫy:",
            "low=100, high=6500 ở nhánh 1 là thông số đọc từ mô tả bài báo; high=8000 ở "
            "nhánh 2 là Nyquist của 16 kHz. Nếu bạn đặt high vượt quá fs/2, các bin sẽ "
            "giẫm lên nhau và bộ lọc cuối cùng bị kẹp — đặc trưng vẫn chạy nhưng vô nghĩa. "
            "Hãy luôn kiểm tra bins[-1] <= n_fft/2 sau khi tạo.", "warn")


def ch08_frames(doc):
    heading(doc, "Chương 8. Chia tín hiệu thành frame — frame_signal (dòng 170–175)", 1)
    para(doc, "Âm thanh là chuỗi 16.000 điểm; phổ chỉ có nghĩa trên những đoạn ngắn mà "
              "trong đó tín hiệu được coi là dừng. Chia frame là bước biến một chiều thành "
              "hai chiều (thời gian × tần số).")
    code_box(doc, [
        'def frame_signal(audio: np.ndarray, length: int, hop: int, count: int) -> np.ndarray:',
        '    frames = np.zeros((count, length), dtype=np.float32)',
        '    for i in range(count):',
        '        begin = i * hop',
        '        frames[i, :max(0, min(length, len(audio) - begin))] = audio[begin:begin + length]',
        '    return frames',
    ], start_line=170)
    expl(doc, [
        ("170", "Bốn tham số tường minh: độ dài frame, bước nhảy, và số frame mong muốn. "
                "Tham số count là điểm mấu chốt — nó biến hàm này thành công cụ cố định "
                "kích thước tensor đầu vào, điều mà mọi mô hình nhúng đều cần."),
        ("171", "Khởi tạo toàn số 0. Phần đuôi tín hiệu ngắn hơn frame sẽ tự động là 0 — "
                "đó chính là zero-padding, không cần xử lý riêng."),
        ("173", "begin = i × hop. hop = length nghĩa là các frame không chồng lấn "
                "(nhánh 1: hop 400 > length 280, có khoảng hở; nhánh 2: hop 512 = length "
                "512, liền kề)."),
        ("174", "Đây là dòng dễ sai nhất. max(0, min(length, len(audio) - begin)) tính số "
                "mẫu thực sự còn lại: nếu begin vượt quá độ dài tín hiệu, giá trị âm và "
                "max(0, …) biến nó thành 0, nên phép gán không ghi gì. Thiếu max(0, …), "
                "Python sẽ hiểu chỉ số âm là đếm ngược từ cuối mảng và bạn nhận về dữ liệu "
                "rác ở cuối — lỗi âm thầm, không báo exception."),
    ])
    callout(doc, "Tư duy:",
            "Có thể dùng tf.signal.frame hoặc librosa.util.frame, nhưng cả hai đều có mặc "
            "định riêng về padding và về thứ tự trục. Khi bạn sẽ phải viết lại đúng phép "
            "chia này bằng C cho ESP32, một vòng lặp 6 dòng mà bạn hiểu tuyệt đối an toàn "
            "hơn một lời gọi thư viện có hàng chục tham số. Nguyên tắc chung khi làm edge "
            "AI: phần tiền xử lý phải viết bằng thứ ngôn ngữ “tầm thường” nhất mà cả PC và "
            "chip đều có.", "why")
    callout(doc, "Cạm bẫy:",
            "Số frame do bạn chọn, không do độ dài tín hiệu quyết định. Với 16.000 mẫu, "
            "nhánh 1 dùng 40 frame × hop 400 = 16.000 (vừa khít), nhánh 2 dùng 31 frame × "
            "hop 512 = 15.872 (hụt 128 mẫu cuối), nhánh 3 dùng 32 × 512 = 16.384 (vượt 384 "
            "mẫu, phần vượt là 0). Cả ba đều hợp lệ, nhưng bạn phải biết mình đang bỏ hoặc "
            "đệm bao nhiêu mẫu — chênh lệch này giải thích một phần khác biệt DSP giữa các "
            "nhánh.", "warn")


def ch09_paper_feat(doc):
    heading(doc, "Chương 9. Đặc trưng nhánh 1: 20 MFCC — paper_features (dòng 178–186)", 1)
    para(doc, "Chín dòng này là toàn bộ khối DSP của nhánh tái hiện bài báo: chia frame, "
              "tiền nhấn, cửa sổ, FFT, lọc Mel, log, DCT, cắt còn 20 hệ số.")
    code_box(doc, [
        'def paper_features(audio: np.ndarray) -> np.ndarray:',
        '    """20 MFCC theo thông số tái hiện bài báo (40 frame x 20 hệ số)."""',
        '    frames = frame_signal(audio, 280, 400, 40)',
        '    pre = np.empty_like(frames)',
        '    pre[:, 0] = frames[:, 0]',
        '    pre[:, 1:] = frames[:, 1:] - 0.96 * frames[:, :-1]',
        '    spectrum = np.abs(np.fft.rfft(pre * np.hamming(280), 256)) ** 2',
        '    mel = np.log(np.maximum(spectrum @ mel_filterbank(256, 40, 100, 6500).T, 1e-10))',
        '    return dct(mel, type=2, axis=1, norm="ortho")[:, :20].astype(np.float32)',
    ], start_line=178)
    expl(doc, [
        ("180", "40 frame, mỗi frame 280 mẫu (17,5 ms), bước 400 mẫu (25 ms). Frame ngắn "
                "hơn bước nhảy nghĩa là có khoảng hở giữa các frame — lựa chọn của bài "
                "báo, không phải mặc định thông thường. Hệ quả: 40 × 400 = 16.000, vừa "
                "khít 1 giây."),
        ("181–183", "Tiền nhấn (pre-emphasis): y[n] = x[n] − 0,96·x[n−1]. Giọng nói bị "
                    "suy giảm tự nhiên ở tần số cao (khoảng −6 dB/octave); phép vi phân "
                    "bậc một này bù lại, làm phổ phẳng hơn và giúp các formant bậc cao "
                    "hiện rõ. Dòng 182 chép nguyên mẫu đầu tiên vì không có x[−1]; nếu bỏ, "
                    "mẫu đầu tiên bị nhân với 1 thay vì giữ nguyên và tạo ra một điểm gai "
                    "ở biên mỗi frame."),
        ("184", "Ba thao tác trong một dòng, đọc từ trong ra: nhân cửa sổ Hamming (giảm rò "
                "rỉ phổ ở hai biên frame), rfft 256 điểm (chỉ tính nửa phổ vì tín hiệu "
                "thực có phổ đối xứng), abs rồi bình phương (bỏ pha, giữ phổ công suất — "
                "pha không cần cho nhận dạng và làm đặc trưng bất biến với dịch nhỏ). Lưu "
                "ý 280 mẫu đưa vào FFT 256 điểm: numpy tự cắt còn 256, không đệm — chi "
                "tiết này phải giữ nguyên nếu muốn khớp số liệu."),
        ("185", "spectrum @ bank.T là phép nhân ma trận (40 frame × 129 bin) × (129 × 40 "
                "dải) → (40 × 40) năng lượng dải. maximum(…, 1e-10) chặn log(0): một "
                "frame im lặng hoàn toàn sẽ cho năng lượng 0 và log sẽ ra −inf, làm hỏng "
                "toàn bộ vector đặc trưng."),
        ("186", "DCT-II trực giao theo trục hệ số: biến 40 năng lượng Mel (tương quan "
                "mạnh với nhau) thành 40 hệ số gần như độc lập, dồn năng lượng vào các hệ "
                "số đầu. Cắt [:20] lấy 20 hệ số đầu. norm=\"ortho\" là điều kiện để đẳng "
                "thức Parseval đúng — chính là cơ sở của phép kiểm chứng ở Chương 18."),
    ])
    callout(doc, "Tư duy:",
            "Mỗi bước trong chuỗi này trả lời một câu hỏi cụ thể. Tiền nhấn: làm sao để "
            "tần số cao không bị chìm? Cửa sổ: làm sao để cắt frame mà không tạo ra tần số "
            "giả ở biên? Bình phương: làm sao bỏ thông tin không cần (pha) mà vẫn giữ năng "
            "lượng? Log: làm sao để một âm to gấp 10 lần không chi phối toàn bộ vector? "
            "DCT: làm sao để 40 con số không còn phụ thuộc lẫn nhau? Chuỗi quyết định này "
            "có từ thập niên 1980 và vẫn đúng, vì nó dựa trên vật lý tín hiệu chứ không dựa "
            "trên mốt kiến trúc. Khi bạn rút gọn còn 13 hệ số (nhánh 2), bạn chỉ đổi một "
            "tham số của chuỗi này — và đó là lý do phép so sánh giữa hai nhánh mới sạch.", "why")
    callout(doc, "Cạm bẫy:",
            "Đừng “cải tiến” bằng cách thêm chuẩn hoá từng frame ở đây nếu bạn định so với "
            "bài báo: chuẩn hoá sẽ thay đổi phân bố đặc trưng và làm con số không còn so "
            "sánh được. Nếu cần chuẩn hoá, hãy làm thành một biến thể riêng (như nhánh 3 "
            "lẽ ra phải làm) và ghi rõ trong báo cáo. Cũng cẩn thận với abs(...)**2: bình "
            "phương sau khi lấy trị tuyệt đối là đúng, nhưng nếu bạn viết np.abs(x**2) thì "
            "kết quả giống hệt mà chậm hơn — chi tiết nhỏ, nhưng với 9.000 mẫu thì thành "
            "vài giây.", "warn")


def build(doc):
    ch05_noise(doc)
    ch06_dataset(doc)
    ch07_mel(doc)
    ch08_frames(doc)
    ch09_paper_feat(doc)
