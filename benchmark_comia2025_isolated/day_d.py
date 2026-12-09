# -*- coding: utf-8 -*-
"""Chương 13–16: huấn luyện, lượng tử hoá INT8, chạy TFLite, đánh giá."""

from __future__ import annotations

from day_lib import callout, code_box, expl, heading, para, table


def ch13_train(doc):
    heading(doc, "Chương 13. Huấn luyện — train_models (dòng 243–251)", 1)
    para(doc, "Chín dòng, ba mô hình, cùng một cấu hình huấn luyện. Điều quan trọng ở đây "
              "không phải là gọi model.fit, mà là ba nhánh được huấn luyện trong điều kiện "
              "giống hệt nhau.")
    code_box(doc, [
        'def train_models(models_by_name, features, y, splits, epochs: int) -> Dict[str, float]:',
        '    train, valid = splits["train"], splits["validation"]',
        '    training_accuracy = {}',
        '    for name, model in models_by_name.items():',
        '        model.compile(optimizer="adam", loss="sparse_categorical_crossentropy", metrics=["accuracy"])',
        '        history = model.fit(features[name][train], y[train], validation_data=(features[name][valid], y[valid]),',
        '                            epochs=epochs, batch_size=32, verbose=2)',
        '        training_accuracy[name] = float(history.history["accuracy"][-1] * 100.0)',
        '    return training_accuracy',
    ], start_line=243)
    expl(doc, [
        ("244", "Lấy hai tập chỉ số một lần, ngoài vòng lặp — mỗi nhánh đều dùng đúng cùng "
                "tập train và validation. Nếu mỗi nhánh tự lấy split riêng, mọi so sánh "
                "sau đó vô nghĩa."),
        ("246", "Lặp theo dict mô hình. Toàn bộ cấu hình huấn luyện nằm trong vòng lặp, "
                "nên ba nhánh chắc chắn cùng optimizer, cùng loss, cùng batch size, cùng "
                "số epoch — chỉ khác kiến trúc và đầu vào."),
        ("247", "Ba lựa chọn cần hiểu. adam: tự điều chỉnh tốc độ học theo từng tham số, "
                "gần như là mặc định tốt cho bài này. sparse_categorical_crossentropy: "
                "nhận nhãn dạng số nguyên 0–5 thay vì one-hot, tiết kiệm bộ nhớ và không "
                "cần bước chuyển nhãn. metrics=[\"accuracy\"]: để in ra độ chính xác mỗi "
                "epoch, phục vụ quan sát."),
        ("248–249", "fit với validation_data được truyền tường minh. verbose=2 in một dòng "
                    "mỗi epoch (khác verbose=1 in thanh tiến trình — rất khó đọc khi chạy "
                    "trong log dài). batch_size=32 là cân bằng giữa độ ổn định của gradient "
                    "và tốc độ trên CPU."),
        ("250", "Lấy accuracy của epoch cuối, nhân 100 và lưu lại. Chú ý: đây là con số "
                "trung thực theo nghĩa “kết quả cuối cùng”, không phải con số đẹp nhất "
                "trong lịch sử. Nếu bạn lấy max(history) thì báo cáo sẽ đẹp hơn thực tế — "
                "một dạng tự lừa mình rất phổ biến."),
    ])
    table(doc,
          ["Nhánh", "Accuracy train (%)", "Accuracy float trên test (%)", "Chênh lệch"],
          [["Nhánh 1", "90,21", "93,78", "+3,57"],
           ["Nhánh 2", "83,81", "89,00", "+5,19"],
           ["Nhánh 3", "15,11", "16,67", "+1,56"]],
          [2.6, 4.2, 5.2, 3.4],
          caption="Bảng 13.1. Accuracy train thấp hơn test ở cả ba nhánh — dấu hiệu của "
                  "Dropout, BatchNorm và tập test dễ hơn tập train.",
          font_size=9.4)
    callout(doc, "Tư duy:",
            "Vì sao không dùng EarlyStopping? Vì nó làm cho ba nhánh được huấn luyện ở số "
            "epoch khác nhau, và như thế bạn không còn phép so sánh công bằng: nhánh nào "
            "được train lâu hơn sẽ có lợi. Trong thực nghiệm đối chứng, mọi điều kiện phải "
            "cố định, kể cả những điều kiện có thể làm kết quả xấu hơn. Khi bạn làm sản "
            "phẩm thật, ngược lại: hãy dùng EarlyStopping với restore_best_weights để tiết "
            "kiệm thời gian.", "why")
    callout(doc, "Cạm bẫy:",
            "Accuracy train thấp hơn test là chuyện bình thường ở đây, nhưng nếu thấy nó "
            "cao hơn nhiều (ví dụ 99% train, 85% test) thì đó là overfit. Cách phát hiện "
            "sớm: so đường accuracy train và validation từng epoch — hai đường tách xa nhau "
            "kéo dài là dấu hiệu phải tăng Dropout, giảm tham số, hoặc tăng dữ liệu. Cũng "
            "cẩn thận với việc dùng tập validation quá nhiều lần để chọn mô hình: mỗi lần "
            "chọn theo validation là một lần bạn “học” trên nó, và nó dần mất vai trò tập "
            "kiểm tra độc lập.", "warn")


def ch14_quant(doc):
    heading(doc, "Chương 14. Lượng tử hoá INT8 — representative_dataset và quantize "
                 "(dòng 254–268)", 1)
    para(doc, "Đây là bước biến mô hình 32-bit float thành mô hình 8-bit nguyên, nhỏ đi 4 "
              "lần và chạy nhanh hơn trên vi điều khiển. Bí quyết nằm ở chỗ mô hình cần "
              "được “xem qua” một ít dữ liệu thật để biết phạm vi số của từng tensor.")
    code_box(doc, [
        'def representative_dataset(data: np.ndarray) -> Iterable[List[np.ndarray]]:',
        '    for item in data[:200]:',
        '        yield [item[np.newaxis].astype(np.float32)]',
        'def quantize(model: tf.keras.Model, data: np.ndarray, output: Path) -> bytes:',
        '    converter = tf.lite.TFLiteConverter.from_keras_model(model)',
        '    converter.optimizations = [tf.lite.Optimize.DEFAULT]',
        '    converter.representative_dataset = lambda: representative_dataset(data)',
        '    converter.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]',
        '    converter.inference_input_type = tf.int8',
        '    converter.inference_output_type = tf.int8',
        '    blob = converter.convert()',
        '    output.write_bytes(blob)',
        '    return blob',
    ], start_line=254)
    expl(doc, [
        ("254–256", "Bộ sinh dữ liệu đại diện: mỗi lần được gọi, nó nhả ra 200 mẫu, mỗi mẫu "
                    "đã thêm trục batch (1, 40, 20). Dùng yield để không phải giữ 200 mẫu "
                    "trong bộ nhớ cùng lúc — bộ chuyển đổi sẽ tự gọi từng mẫu khi cần. "
                    "200 là con số thực dụng: đủ để phủ phân bố, đủ nhanh để không phải "
                    "chờ, và với 7.200 mẫu train thì đây là mẫu ngẫu nhiên đại diện."),
        ("260", "Tạo bộ chuyển đổi từ mô hình Keras đang có trong bộ nhớ (không cần lưu ra "
                "tệp trung gian)."),
        ("261", "Bật tối ưu mặc định — với TFLite, cờ này chính là lượng tử hoá. Đây là "
                "lượng tử hoá sau huấn luyện (post-training), không cần huấn luyện lại."),
        ("262", "Gán bộ sinh dữ liệu đại diện. Đây là bước quyết định độ chính xác sau "
                "lượng tử: bộ chuyển đổi chạy 200 mẫu qua mô hình, ghi lại giá trị lớn nhất "
                "và nhỏ nhất của từng tensor, rồi suy ra scale và zero-point cho tensor đó. "
                "Dữ liệu đại diện càng giống phân bố thật thì scale càng đúng."),
        ("263", "Chỉ cho phép các phép toán INT8 có sẵn trong TFLite. Nếu bỏ dòng này, bộ "
                "chuyển đổi có thể để một số lớp ở dạng float và trên chip sẽ không chạy "
                "được (hoặc chạy bằng fallback rất chậm)."),
        ("264–265", "Ép cả đầu vào và đầu ra thành int8. Thiếu hai dòng này, bạn có một mô "
                    "hình “lai”: trọng số int8 nhưng cổng vào/ra vẫn float, và thiết bị "
                    "phải tự chuyển đổi — đúng thứ bạn muốn tránh. Đây cũng là điều kiện "
                    "để kết quả đo trên PC khớp với hành vi trên chip."),
        ("266–267", "convert() thực thi toàn bộ quá trình, trả về bytes. Ghi ra tệp .tflite "
                    "ngay tại đây để có thể nhúng vào firmware ở bước sau."),
        ("268", "Trả về blob để main() dùng tiếp cho đánh giá và xuất mảng C — không phải "
                "đọc lại tệp từ đĩa."),
    ])
    table(doc,
          ["Nhánh", "Tham số", "Kích thước float (ước tính)", "Kích thước INT8 thực tế"],
          [["Nhánh 1", "22.582", "~90 KB", "41.320 byte"],
           ["Nhánh 2", "1.398", "~5,6 KB", "9.440 byte"],
           ["Nhánh 3", "13.766", "~55 KB", "20.416 byte"]],
          [2.6, 3.2, 5.2, 4.4],
          caption="Bảng 14.1. Kích thước trước và sau lượng tử hoá (float tính theo 4 byte "
                  "mỗi tham số; tệp INT8 còn chứa cả metadata và cấu trúc đồ thị).",
          font_size=9.4)
    callout(doc, "Tư duy:",
            "Vì sao dữ liệu đại diện phải lấy từ tập TRAIN, không phải tập test? Vì lượng tử "
            "hoá là một bước “học” phạm vi số. Nếu bạn cho nó xem tập test, thông tin từ tập "
            "đánh giá đã rò rỉ vào mô hình và con số cuối cùng không còn giá trị — đây là "
            "lỗi phương pháp rất khó phát hiện vì kết quả vẫn hợp lý, thậm chí đẹp hơn. "
            "Trong script, dòng 446 truyền feature_values[name][splits[\"train\"]], và chi "
            "tiết đó quan trọng hơn cả việc chọn 200 hay 500 mẫu. Vì sao full-int8 chứ không "
            "phải chỉ lượng tử trọng số? Vì trên ESP32-S3, phép nhân số nguyên 8-bit nhanh "
            "hơn nhiều so với float, và bộ nhớ là tài nguyên khan hiếm nhất.", "why")
    callout(doc, "Cạm bẫy:",
            "Nếu đặc trưng đầu vào chưa được chuẩn hoá (như nhánh 3), phạm vi số rất hẹp và "
            "scale lượng tử sẽ chia một khoảng cực nhỏ thành 256 mức — sai số lượng tử hoá "
            "gần như không đáng kể, nhưng mô hình vốn đã không học được gì nên lượng tử hoá "
            "không phải là nguyên nhân thất bại. Ngược lại, nếu đặc trưng có outlier cực "
            "lớn, scale bị kéo rộng và toàn bộ dữ liệu bình thường bị dồn vào vài mức — đó "
            "là lúc accuracy tụt sau lượng tử. Cách kiểm tra: so accuracy float và INT8 trên "
            "cùng tập. Chênh dưới 1 điểm là bình thường; chênh 10 điểm là có vấn đề về phạm "
            "vi số.", "warn")


def ch15_predict(doc):
    heading(doc, "Chương 15. Chạy mô hình INT8 và đo thời gian — interpreter_predict "
                 "(dòng 271–290)", 1)
    para(doc, "Đoạn này mô phỏng chính xác những gì firmware sẽ làm trên chip: nhận đặc "
              "trưng float, lượng tử hoá thành int8, chạy mô hình, rồi giải lượng tử đầu ra.")
    code_box(doc, [
        'def interpreter_predict(blob: bytes, x: np.ndarray) -> Tuple[np.ndarray, float]:',
        '    interpreter = tf.lite.Interpreter(',
        '        model_content=blob,',
        '        experimental_op_resolver_type=tf.lite.experimental.OpResolverType.BUILTIN_REF,',
        '    )',
        '    interpreter.allocate_tensors()',
        '    input_info = interpreter.get_input_details()[0]',
        '    output_info = interpreter.get_output_details()[0]',
        '    scale, zero = input_info["quantization"]',
        '    output_scale, output_zero = output_info["quantization"]',
        '    predictions = []',
        '    started = time.perf_counter()',
        '    for item in x:',
        '        quantized = np.clip(np.round(item / scale + zero), -128, 127).astype(np.int8)',
        '        interpreter.set_tensor(input_info["index"], quantized[np.newaxis])',
        '        interpreter.invoke()',
        '        raw = interpreter.get_tensor(output_info["index"])[0]',
        '        predictions.append((raw.astype(np.float32) - output_zero) * output_scale)',
        '    elapsed = (time.perf_counter() - started) * 1000.0 / len(x)',
        '    return np.asarray(predictions), elapsed',
    ], start_line=271)
    expl(doc, [
        ("272–275", "Interpreter tạo từ bytes trong bộ nhớ. BUILTIN_REF là bộ giải toán "
                    "tham chiếu: chậm hơn các kernel tối ưu nhưng kết quả “sạch”, không phụ "
                    "thuộc tối ưu của từng bản build. Đo bằng REF cho bạn con số tương đối "
                    "công bằng giữa các nhánh — nhưng cũng là lý do thời gian trên PC không "
                    "so trực tiếp được với chip."),
        ("276", "allocate_tensors cấp phát vùng nhớ cho mọi tensor. Trên chip, đây chính là "
                "thời điểm tensor arena được cấp — con số 31.032 / 4.680 / 10.680 byte trong "
                "báo cáo là kết quả của bước tương đương."),
        ("277–280", "Đọc thông tin vào/ra, gồm cả cặp (scale, zero) của lượng tử hoá affine. "
                    "Mỗi tensor int8 được hiểu là: giá trị thực = (giá trị nguyên − zero) × "
                    "scale. Không có cặp này thì con số int8 vô nghĩa."),
        ("283", "Lặp từng mẫu, batch = 1. Trên thiết bị thật bạn luôn chạy một cửa sổ một "
                "lần, nên đo batch 1 mới phản ánh đúng chi phí thực tế. Đo theo batch lớn sẽ "
                "cho con số đẹp hơn nhưng vô nghĩa với firmware."),
        ("284", "Công thức lượng tử hoá: q = round(x / scale + zero), rồi kẹp vào "
                "[−128, 127]. np.clip là bắt buộc: nếu một giá trị vượt phạm vi đã hiệu "
                "chuẩn, ép kiểu int8 sẽ tràn số và biến một giá trị rất lớn thành −128 — "
                "lỗi im lặng, kết quả sai mà không có exception nào."),
        ("285", "set_tensor với quantized[np.newaxis]: thêm trục batch để shape khớp "
                "(1, 40, 20). Truyền sai shape sẽ ném lỗi rõ ràng, nên đây là loại lỗi dễ "
                "phát hiện."),
        ("286", "invoke() chạy toàn bộ đồ thị. Đây là phần được tính vào infer_ms."),
        ("287–288", "Lấy đầu ra int8 rồi giải lượng tử: (raw − zero) × scale. Kết quả là "
                    "vector 6 xác suất. Bỏ bước này, argmax vẫn đúng (vì phép biến đổi đơn "
                    "điệu) nhưng AUC và precision sẽ sai — một lỗi rất khó thấy nếu bạn chỉ "
                    "nhìn accuracy."),
        ("289", "ms trung bình mỗi mẫu, đo trên đúng vòng lặp vừa chạy. Toàn bộ chi phí "
                "lượng tử hoá đầu vào và giải lượng tử đầu ra đều được tính — đúng như khi "
                "chạy thật."),
    ])
    callout(doc, "Tư duy:",
            "Vì sao phải tự viết công thức lượng tử hoá thay vì để interpreter nhận float? "
            "Vì mô hình đã được ép input type = int8 ở Chương 14; interpreter sẽ từ chối "
            "float. Và quan trọng hơn: tự viết công thức này là cách duy nhất để bạn hiểu "
            "chính xác firmware sẽ làm gì. Trên ESP32, đoạn này tương ứng với vài dòng C: "
            "nhân với nghịch đảo scale, cộng zero, kẹp biên. Khi số liệu trên PC và trên "
            "chip lệch nhau, bạn cần biết từng bước để khoanh vùng nguyên nhân.", "why")
    callout(doc, "Cạm bẫy:",
            "Có ba lỗi thường gặp ở đoạn này. (1) Quên np.clip → tràn số int8. (2) Quên "
            "giải lượng tử đầu ra → AUC sai trong khi accuracy vẫn đúng. (3) Đo thời gian "
            "bao gồm cả lần gọi invoke() đầu tiên — lần này chậm hơn hẳn vì phải nạp "
            "kernel; nếu số mẫu nhỏ, một lần khởi động có thể làm sai lệch trung bình vài "
            "chục phần trăm. Với 900 mẫu thì ảnh hưởng không đáng kể, nhưng nếu bạn đo trên "
            "10 mẫu, hãy chạy một lượt “khởi động” trước khi bấm giờ.", "warn")


def ch16_evaluate(doc):
    heading(doc, "Chương 16. Tính chỉ số — evaluate (dòng 293–308)", 1)
    para(doc, "Hàm này biến vector xác suất thành một bộ số mà người khác đọc được. Hai "
              "đoạn xử lý tưởng như thừa ở giữa lại là phần quan trọng nhất.")
    code_box(doc, [
        'def evaluate(y_true: np.ndarray, probabilities: np.ndarray, infer_ms: float) -> Dict[str, float]:',
        '    predicted = np.argmax(probabilities, axis=1)',
        '    scores = np.asarray(probabilities, dtype=np.float64)',
        '    scores = scores - np.min(scores, axis=1, keepdims=True)',
        '    denominator = np.sum(scores, axis=1, keepdims=True)',
        '    scores = np.divide(scores, denominator, out=np.full_like(scores, 1.0 / scores.shape[1]),',
        '                       where=denominator > 0)',
        '    try:',
        '        auc = roc_auc_score(y_true, scores, multi_class="ovr", labels=np.arange(6))',
        '    except ValueError:',
        '        auc = float("nan")',
        '    return {"accuracy": accuracy_score(y_true, predicted) * 100.0,',
        '            "precision": precision_score(y_true, predicted, average="macro", zero_division=0) * 100.0,',
        '            "recall": recall_score(y_true, predicted, average="macro", zero_division=0) * 100.0,',
        '            "f1": f1_score(y_true, predicted, average="macro", zero_division=0) * 100.0,',
        '            "auc": auc * 100.0, "infer_ms": infer_ms, "predicted": predicted}',
    ], start_line=293)
    expl(doc, [
        ("294", "argmax trên trục lớp: lấy lớp có xác suất cao nhất làm dự đoán. Mọi chỉ số "
                "trừ AUC đều tính từ vector này."),
        ("295", "Chuyển sang float64. Sau khi giải lượng tử, giá trị là float32 với 7 chữ số "
                "có nghĩa; các phép tính AUC cần độ chính xác cao hơn để xếp hạng đúng thứ "
                "tự khi hai xác suất gần bằng nhau."),
        ("296–299", "Chuẩn hoá lại từng hàng về tổng bằng 1, sau khi trừ đi giá trị nhỏ "
                    "nhất. Đoạn này trông thừa nhưng là bắt buộc: đầu ra int8 sau giải lượng "
                    "tử không bảo đảm tổng bằng 1 (sai số lượng tử làm lệch vài phần nghìn) "
                    "và có thể có giá trị âm nhỏ. roc_auc_score giả định đầu vào là điểm số "
                    "không âm; nếu không chuẩn hoá, nó có thể ném ValueError hoặc cho AUC "
                    "lệch. np.divide với where=… và out=… xử lý trường hợp một hàng toàn 0 "
                    "(chia cho 0) bằng cách gán đều 1/6 — thay vì sinh NaN lan ra toàn bộ."),
        ("300–303", "Bọc AUC trong try/except. AUC là chỉ số duy nhất có thể không tính được "
                    "(ví dụ nếu tập test chỉ có một lớp, hoặc toàn bộ điểm số bằng nhau). "
                    "Trả về nan thay vì làm sập toàn bộ thực nghiệm là quyết định đúng: một "
                    "chỉ số không tính được không nên phá hỏng cả báo cáo."),
        ("304–308", "Năm chỉ số, tất cả nhân 100 để đọc theo phần trăm. average=\"macro\": "
                    "tính riêng từng lớp rồi lấy trung bình — mỗi lớp có trọng lượng như "
                    "nhau, đúng với thiết kế cân bằng 1.500 mẫu/lớp. zero_division=0: nếu "
                    "một lớp không được dự đoán lần nào, precision của lớp đó bằng 0 chứ "
                    "không phải lỗi. Trường \"predicted\" được trả kèm để hàm vẽ ma trận nhầm "
                    "lẫn dùng lại, không phải chạy lại mô hình."),
    ])
    table(doc,
          ["Chỉ số", "Trả lời câu hỏi gì", "Khi nào nó “nói dối”"],
          [["Accuracy", "Bao nhiêu phần trăm dự đoán đúng?", "Khi các lớp mất cân bằng"],
           ["Precision (macro)", "Khi mô hình nói một lớp, đúng bao nhiêu lần?",
            "Khi lớp đó hiếm và mô hình thận trọng"],
           ["Recall (macro)", "Mỗi lớp thật được tìm ra bao nhiêu phần?",
            "Khi mô hình đoán bừa nhiều lớp"],
           ["Macro F1", "Trung bình điều hoà của hai chỉ số trên", "Ít khi — đây là chỉ số "
            "cân bằng nhất"],
           ["ROC-AUC (macro)", "Xếp hạng xác suất tốt đến đâu, không phụ thuộc ngưỡng?",
            "Khi số mẫu mỗi lớp quá ít"]],
          [3.4, 6.6, 5.8],
          caption="Bảng 16.1. Năm chỉ số và giới hạn của từng chỉ số.",
          font_size=9.3)
    callout(doc, "Tư duy:",
            "Nhìn vào kết quả của nhánh 3 sẽ thấy vì sao cần nhiều chỉ số: accuracy 16,67% "
            "(bằng đoán ngẫu nhiên), precision macro 2,78%, macro F1 4,76%, AUC đúng 50,00%. "
            "Bốn con số kể cùng một câu chuyện theo bốn cách, và chúng khớp nhau một cách "
            "có hệ thống — đó là dấu hiệu của một mô hình không chứa thông tin, khác hẳn với "
            "một mô hình “học kém nhưng có học” (khi đó accuracy sẽ cao hơn 1/6 và AUC sẽ "
            "trên 50%). Chỉ riêng accuracy thì không phân biệt được hai trường hợp này.", "why")
    callout(doc, "Cạm bẫy:",
            "Với 900 mẫu test (150 mỗi lớp), khoảng tin cậy 95% của accuracy quanh p = 0,94 "
            "là xấp xỉ ±3,7 điểm phần trăm. Nghĩa là chênh lệch 1–2 điểm giữa hai nhánh chưa "
            "nói lên điều gì. Muốn kết luận chắc chắn phải tăng tập test hoặc chạy nhiều "
            "seed. Đây là hạn chế của thực nghiệm, không phải lỗi của hàm evaluate — nhưng "
            "nếu bạn không nêu ra trong báo cáo thì người đọc sẽ hiểu sai mức độ chắc chắn.", "warn")


def build(doc):
    ch13_train(doc)
    ch14_quant(doc)
    ch15_predict(doc)
    ch16_evaluate(doc)
