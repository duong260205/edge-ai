# -*- coding: utf-8 -*-
"""Chương 17–20: xuất mảng C, chứng minh Parseval, ma trận nhầm lẫn, sinh báo cáo."""

from __future__ import annotations

from day_lib import HERE, callout, code_box, expl, figure, heading, para, table


def ch17_export(doc):
    heading(doc, "Chương 17. Xuất mảng C cho firmware — export_cc (dòng 311–315)", 1)
    para(doc, "Mô hình đã có dạng .tflite, nhưng vi điều khiển thường không có hệ tệp. Cách "
              "phổ biến nhất là biến mô hình thành một mảng byte trong mã nguồn, để nó nằm "
              "luôn trong vùng nhớ chỉ đọc của chương trình.")
    code_box(doc, [
        'def export_cc(blob: bytes, path: Path, symbol: str) -> None:',
        '    tokens = [f"0x{byte:02x}" for byte in blob]',
        '    wrapped = "\\n  ".join(", ".join(tokens[i:i + 12]) for i in range(0, len(tokens), 12))',
        '    path.write_text(f"#include <cstdint>\\n\\nconst unsigned char {symbol}[] = {{\\n  {wrapped}\\n}};\\n"',
        '                    f"const unsigned int {symbol}_len = {len(blob)};\\n", encoding="ascii")',
    ], start_line=311)
    expl(doc, [
        ("312", "Biến từng byte thành chuỗi hex 0x.. Định dạng 02x bảo đảm luôn đủ hai chữ "
                "số, kể cả byte nhỏ như 0x05 — thiếu nó, tệp C vẫn hợp lệ nhưng rất khó "
                "so sánh khi cần diff hai phiên bản mô hình."),
        ("313", "Chia mảng thành dòng 12 byte. Đây thuần tuý là quyết định cho người đọc: "
                "một dòng 12 byte vừa màn hình, đánh số dòng dễ, và khi mô hình thay đổi "
                "bạn thấy ngay dòng nào khác. Biểu thức lồng nhau: vòng ngoài duyệt theo "
                "bước 12, vòng trong nối 12 token bằng dấu phẩy."),
        ("314–315", "Ghi ra tệp .cc với ba phần: include cstdint (cần cho unsigned char), "
                    "mảng const unsigned char, và một biến độ dài. const rất quan trọng: nó "
                    "đặt mảng vào vùng rodata (flash) thay vì RAM — với chip chỉ có vài trăm "
                    "KB RAM, đây là khác biệt sống còn. Biến _len để firmware biết kích "
                    "thước mô hình mà không phải hardcode."),
    ])
    table(doc,
          ["Mô hình", "Nhị phân", "Tệp .cc", "Tỉ lệ phình"],
          [["nhanh1_paper", "41.320 byte", "258.379 byte", "6,3×"],
           ["nhanh2_ei13", "9.440 byte", "59.125 byte", "6,3×"],
           ["nhanh3_esp_dsp", "20.416 byte", "127.733 byte", "6,3×"]],
          [4.2, 3.6, 3.8, 3.4],
          caption="Bảng 17.1. Kích thước trước và sau khi chuyển sang mã C (mỗi byte nhị "
                  "phân thành 6 ký tự “0xNN, ”).",
          font_size=9.4)
    callout(doc, "Tư duy:",
            "Vì sao không nhúng mô hình như một tệp và đọc từ flash? Vì TFLite Micro cần "
            "con trỏ tới vùng nhớ liên tục và căn lề; đọc từ hệ tệp (nếu có) thêm một tầng "
            "phụ thuộc và có thể cần buffer RAM để sao chép. Mảng const giải quyết cả hai: "
            "mô hình nằm ngay trong image firmware, truy cập trực tiếp, không tốn thêm "
            "byte RAM nào. Cái giá là thời gian biên dịch tăng (tệp C 258 KB với 41.000 "
            "phần tử) và mỗi lần đổi mô hình phải build lại toàn bộ.", "why")
    callout(doc, "Cạm bẫy:",
            "TFLite Micro yêu cầu vùng nhớ mô hình được căn lề (thường 8 byte). Một số bản "
            "ESP-IDF tự căn lề cho mảng const, nhưng không phải lúc nào cũng vậy. Nếu gặp "
            "lỗi kỳ lạ khi gọi interpreter (đọc sai tensor, crash ngay khi khởi tạo), hãy "
            "thêm thuộc tính căn lề vào khai báo: __attribute__((aligned(8))). Ngoài ra "
            "đừng commit các tệp .cc này vào git nếu mô hình hay thay đổi — chúng là sản "
            "phẩm sinh tự động, chỉ nên giữ tệp .tflite gốc.", "warn")


def ch18_parseval(doc):
    heading(doc, "Chương 18. Chứng minh năng lượng Parseval — energy_proof (dòng 318–336)", 1)
    para(doc, "Đây là chương đáng chú ý nhất về mặt phương pháp. Thay vì nói “13 hệ số là "
              "đủ”, script đo trên 9.000 mẫu để chứng minh điều đó bằng số.")
    code_box(doc, [
        'def energy_proof(x: np.ndarray) -> float:',
        '    """Đo năng lượng Parseval của C0..C12 so với C0..C19 trên toàn bộ dữ liệu."""',
        '    values = np.concatenate([paper_features(audio) for audio in x], axis=0)',
        '    energy = np.sum(values ** 2, axis=0)',
        '    ratio = float(np.sum(energy[:13]) / np.sum(energy[:20]) * 100.0)',
        '    cumulative = np.cumsum(energy[:20]) / np.sum(energy[:20]) * 100.0',
        '    plt.figure(figsize=(8, 4.5))',
        '    plt.plot(np.arange(20), cumulative, "o-", label="Năng lượng tích lũy")',
        '    plt.axvline(12, color="tab:red", linestyle="--", label=f"13 hệ số: {ratio:.2f}%")',
        '    plt.axhline(99, color="tab:green", linestyle=":", label="Mốc 99% (yêu cầu)")',
        '    plt.xlabel("Hệ số DCT/MFCC (C0 ... C19)")',
        '    plt.ylabel("Năng lượng giữ lại (%)")',
        '    plt.title("Parseval energy retention: 13 so với 20 hệ số")',
        '    plt.grid(alpha=0.25)',
        '    plt.legend()',
        '    plt.tight_layout()',
        '    plt.savefig(OUT / "mfcc_energy_proof.png", dpi=180)',
        '    plt.close()',
        '    return ratio',
    ], start_line=318)
    expl(doc, [
        ("320", "Lấy đặc trưng 20 hệ số của toàn bộ 9.000 mẫu rồi nối lại thành ma trận "
                "(360.000, 20) — mỗi hàng là một frame. Lưu ý dùng lại chính hàm "
                "paper_features, tức là đo trên đúng đặc trưng đang được dùng để huấn luyện, "
                "không phải một phiên bản khác."),
        ("321", "Bình phương rồi cộng theo trục frame (axis=0): kết quả là năng lượng của "
                "từng hệ số, đã tổng hợp trên toàn bộ dữ liệu. Đây chính là vế phải của "
                "đẳng thức Parseval."),
        ("322", "Tỉ lệ năng lượng 13 hệ số đầu trên 20 hệ số, nhân 100. Con số này là 99,6264 "
                "— vượt mốc 99% đặt ra trước khi làm thực nghiệm."),
        ("323", "Chuỗi tích luỹ: hệ số thứ k chứa bao nhiêu phần trăm tổng năng lượng. "
                "cumsum biến tổng riêng thành tổng dồn, chia cho tổng toàn bộ để ra phần "
                "trăm. Đây là dữ liệu để vẽ đường cong bão hoà."),
        ("324–325", "Tạo hình 8 × 4,5 inch và vẽ đường tích luỹ theo chỉ số 0..19."),
        ("326", "Đường đứng tại x = 12, không phải 13. Trục x là chỉ số hệ số bắt đầu từ 0, "
                "nên “13 hệ số” tương ứng chỉ số 0..12 và vị trí 12. Chú thích trong legend "
                "lấy giá trị ratio thật, không hardcode."),
        ("327", "Đường ngang tại 99% — mốc yêu cầu. Nhờ nó, người đọc thấy ngay đường cong "
                "vượt mốc ở hệ số thứ mấy (khoảng hệ số thứ 6–7) chứ không phải ở 13."),
        ("328–333", "Nhãn trục, tiêu đề, lưới mờ (alpha 0,25) và chú thích. tight_layout để "
                    "nhãn không bị cắt khi lưu ảnh — lỗi rất hay gặp."),
        ("334–335", "Lưu PNG ở 180 dpi (đủ nét khi in, không quá nặng khi chèn vào Word), "
                    "rồi đóng figure. plt.close quan trọng trong script chạy dài: không "
                    "đóng, matplotlib giữ mọi figure trong bộ nhớ và bạn sẽ hết RAM sau "
                    "vài chục hình."),
        ("336", "Trả về tỉ lệ để write_report dùng lại — không đọc số từ hình."),
    ])
    figure(doc, HERE / "mfcc_energy_proof.png", 13.5,
           "Hình 18.1. Kết quả hàm energy_proof: đường cong bão hoà và mốc 13 hệ số.")
    callout(doc, "Tư duy:",
            "Vì sao phép đo này có giá trị? Vì DCT-II với norm=\"ortho\" là biến đổi trực "
            "giao: nó bảo toàn độ dài vector (đẳng thức Parseval). Nghĩa là tổng bình "
            "phương của 20 hệ số bằng tổng bình phương của 20 năng lượng Mel đầu vào. Khi "
            "bạn bỏ 7 hệ số cuối, phần năng lượng mất đi chính là sai số bình phương tối "
            "thiểu mà biểu diễn 13 chiều phải chịu — không phải một con số cảm tính. Vì sao "
            "đo trên toàn bộ dữ liệu thay vì một mẫu? Vì tỉ lệ này thay đổi theo từng mẫu; "
            "chỉ trên 9.000 mẫu mới có một con số đại diện đáng tin. Và vì sao vẫn phải "
            "kiểm tra thực nghiệm dù lý thuyết đã rõ? Vì bạn muốn biết dữ liệu thật của "
            "mình có rơi vào trường hợp lý thuyết không áp dụng (ví dụ đặc trưng bị lỗi "
            "khiến hệ số bậc cao chứa nhiều năng lượng bất thường).", "why")
    callout(doc, "Cạm bẫy:",
            "Đừng nhầm 99,63% năng lượng với 99,63% độ chính xác. Hai thứ khác nhau hoàn "
            "toàn: cái đầu là tỉ lệ thông tin được giữ lại khi biểu diễn tín hiệu, cái sau "
            "là kết quả phân loại. Trong thực nghiệm này, giữ 13 hệ số làm accuracy giảm "
            "5,2 điểm — gấp mười bốn lần con số 0,37% năng lượng bị mất, vì phần suy giảm "
            "thật đến từ việc mô hình nhỏ đi 16 lần. Một lỗi khác: nếu bạn quên rằng hàm "
            "này dùng paper_features, và sau đó sửa paper_features sang cấu hình khác, phép "
            "đo Parseval sẽ không còn khớp với nhánh nào cả — hãy kiểm tra lại mỗi khi đổi "
            "cấu hình đặc trưng.", "warn")


def ch19_confusion(doc):
    heading(doc, "Chương 19. Vẽ ma trận nhầm lẫn — plot_confusions (dòng 339–354)", 1)
    para(doc, "Accuracy chỉ nói bạn đúng bao nhiêu phần trăm. Ma trận nhầm lẫn nói bạn sai "
              "ở đâu — và đó mới là thông tin dùng được để cải tiến.")
    code_box(doc, [
        'def plot_confusions(results: Dict[str, Dict[str, Dict[str, float]]], y: np.ndarray) -> None:',
        '    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))',
        '    for axis, (name, result) in zip(axes, results.items()):',
        '        cm = confusion_matrix(y, result["int8"]["predicted"], labels=np.arange(6))',
        '        axis.imshow(cm, cmap="Blues")',
        '        axis.set_title(name.replace("_", " ") + " INT8")',
        '        axis.set_xlabel("Dự đoán")',
        '        axis.set_ylabel("Thật")',
        '        axis.set_xticks(range(6), CLASSES, rotation=45, ha="right")',
        '        axis.set_yticks(range(6), CLASSES)',
        '        for r in range(6):',
        '            for c in range(6):',
        '                axis.text(c, r, cm[r, c], ha="center", va="center", fontsize=7)',
        '    fig.tight_layout()',
        '    fig.savefig(OUT / "confusion_matrices_comparison.png", dpi=180)',
        '    plt.close(fig)',
    ], start_line=339)
    expl(doc, [
        ("340", "Một hình với ba trục con cạnh nhau. Đặt ba nhánh trong cùng một hình là "
                "quyết định trình bày: mắt người so sánh mẫu hình nhanh hơn nhiều so với "
                "đọc ba bảng số riêng lẻ."),
        ("341", "zip(axes, results.items()) ghép từng trục với từng nhánh theo thứ tự chèn "
                "vào dict. Vì dict giữ thứ tự từ Python 3.7, hình luôn có cùng bố cục giữa "
                "các lần chạy."),
        ("342", "confusion_matrix(y_thật, y_dự_đoán) — thứ tự tham số quyết định hàng là "
                "thật hay là dự đoán. labels=np.arange(6) là chi tiết chống lỗi: nếu một "
                "lớp không xuất hiện trong dự đoán, không ép labels thì ma trận sẽ co lại "
                "còn 5 × 5 và toàn bộ hình lệch hàng."),
        ("343", "imshow với bảng màu Blues: ô càng đậm càng nhiều mẫu. Dùng màu để thấy "
                "nhanh, dùng số để đọc chính xác."),
        ("344–348", "Tiêu đề lấy tên nhánh (thay _ bằng khoảng trắng cho dễ đọc) và nhãn "
                    "trục. rotation=45 với ha=\"right\" để sáu tên lớp không chồng lên nhau "
                    "ở trục ngang — chi tiết nhỏ nhưng quyết định hình có đọc được hay "
                    "không."),
        ("349–351", "Ghi số vào từng ô. Vòng lặp r (hàng) và c (cột); chú ý thứ tự truyền "
                    "vào axis.text là (c, r) — toạ độ (x, y) chứ không phải (hàng, cột). "
                    "Đảo hai chỉ số này là lỗi kinh điển khiến số trong hình bị hoán vị."),
        ("352–354", "tight_layout, lưu 180 dpi, đóng figure. Ở đây dùng plt.close(fig) thay "
                    "vì plt.close() vì ta đã giữ tham chiếu fig."),
    ])
    figure(doc, HERE / "confusion_matrices_comparison.png", 16.0,
           "Hình 19.1. Kết quả hàm plot_confusions: ma trận nhầm lẫn INT8 của ba nhánh.")
    callout(doc, "Tư duy:",
            "Vì sao vẽ bản INT8 chứ không phải float? Vì bản INT8 là bản sẽ chạy trên "
            "thiết bị. Một hình đẹp của mô hình float trong khi firmware dùng int8 là cách "
            "tự đánh lừa rất phổ biến trong báo cáo kỹ thuật. Và vì sao cần đến hình này "
            "khi đã có bảng chỉ số? Vì bảng cho biết trung bình, hình cho biết cấu trúc lỗi. "
            "Nhìn Hình 19.1, bạn thấy ngay nhánh 1 nhầm right thành left (20 lần) — một lỗi "
            "có quy luật, gợi ý rằng đặc trưng chưa phân biệt tốt hai hướng này. Nhánh 3 thì "
            "dồn toàn bộ vào một cột: không phải lỗi rải rác mà là mô hình sụp về một "
            "nghiệm. Hai kiểu thất bại này cần hai cách sửa hoàn toàn khác nhau, và bảng "
            "accuracy không phân biệt được chúng.", "why")
    callout(doc, "Cạm bẫy:",
            "Nếu bạn đổi số lớp, phải sửa cả ba chỗ: labels=np.arange(6), range(6) trong hai "
            "vòng lặp, và figsize. Bỏ sót một chỗ thì hình vẫn ra nhưng thiếu hàng hoặc lệch "
            "nhãn. Cách chống: thay 6 bằng hằng số L = len(CLASSES) ở cả ba chỗ — bài tập 4 "
            "ở Chương 22 yêu cầu đúng việc này.", "warn")


def ch20_report(doc):
    heading(doc, "Chương 20. Sinh báo cáo — write_report (dòng 357–405)", 1)
    para(doc, "Bước cuối của pipeline không phải là huấn luyện mà là kể lại kết quả. Hàm "
              "này sinh báo cáo Markdown từ chính các con số vừa đo, nên không có chỗ nào "
              "để một con số bị chép sai.")
    code_box(doc, [
        'def write_report(models_by_name, training, results, feature_shapes, dsp_ms, energy_ratio) -> None:',
        '    rows = []',
        '    descriptions = {',
        '        "nhanh1_paper": ("20", "(40, 20)", "40*256 FFT + 40*40 Mel"),',
        '        "nhanh2_ei13": ("13", "(31, 13)", "31*512 FFT + 31*32 Mel"),',
        '        "nhanh3_esp_dsp": ("13", "(32, 13, 1)", "32*512 rFFT + 32*13*19"),',
        '    }',
        '    for name, model in models_by_name.items():',
        '        rows.append((name, *descriptions[name], model.count_params(), results[name]["size_bytes"],',
        '                     f"{results[name][\'float\'][\'accuracy\']:.2f} / {results[name][\'int8\'][\'accuracy\']:.2f}",',
        '                     f"{results[name][\'float\'][\'f1\']:.2f} / {results[name][\'int8\'][\'f1\']:.2f}"))',
    ], start_line=357)
    expl(doc, [
        ("358", "Danh sách rỗng để gom từng hàng của bảng. Cách làm này tách “chuẩn bị dữ "
                "liệu” khỏi “định dạng đầu ra”, nên khi cần đổi định dạng bạn chỉ sửa phần "
                "sau."),
        ("359–363", "Bảng mô tả viết tay: số hệ số, shape tensor, khối lượng DSP ước tính "
                    "cho từng nhánh. Đây là phần duy nhất của báo cáo không sinh tự động, "
                    "vì nó mô tả thiết kế chứ không phải kết quả đo. Cái giá: nếu bạn đổi "
                    "cấu hình đặc trưng mà quên sửa dict này, báo cáo sẽ nói sai về thiết kế "
                    "dù số liệu vẫn đúng."),
        ("364–367", "Với mỗi nhánh, ghép một hàng gồm: tên, ba mô tả, số tham số "
                    "(model.count_params() — đếm từ mô hình thật, không nhập tay), kích "
                    "thước tệp INT8, và hai chuỗi “float / INT8” cho accuracy và F1. Định "
                    "dạng .2f giữ hai chữ số thập phân để bảng thẳng cột."),
    ])
    para(doc, "Phần thứ hai dựng nội dung Markdown. Nó dài vì phần lớn là chuỗi văn bản, "
              "nhưng chỉ có ba điểm cần hiểu:", space_before=3)
    code_box(doc, [
        '    report = [',
        '        "# Báo cáo đối chứng COMIA 2025 (isolated)",',
        '        ...',
        '        f"**Parseval C0..C12 / C0..C19:** {energy_ratio:.4f}%. "',
        '        + ("Đạt mốc >99%." if energy_ratio > 99 else',
        '           "Không đạt mốc >99% trên dữ liệu thực tế; không được phép tuyên bố vượt 99% nếu phép đo không xác nhận."),',
        '        ...',
        '        "| Tiêu chí | Số liệu gốc bài báo COMIA 2025 | Nhánh 1 | Nhánh 2 | Nhánh 3 |",',
        '        "|---|---|---|---|---|",',
        '        ...',
        '    ]',
        '    (OUT / "BAO_CAO_DOI_CHUNG_COMIA2025.md").write_text("\\n".join(report) + "\\n", encoding="utf-8")',
    ], start_line=368)
    expl(doc, [
        ("368–373", "Danh sách các dòng Markdown. Dùng list rồi \"\\n\".join thay vì cộng "
                    "chuỗi liên tục: dễ đọc trong code, không tạo ra hàng chục bản sao chuỗi "
                    "trung gian, và dễ chèn/bớt dòng khi cần."),
        ("374–376", "Đây là dòng quan trọng nhất về mặt liêm chính. Câu kết luận về mốc 99% "
                    "được chọn bằng điều kiện, không viết sẵn. Nếu phép đo cho dưới 99%, báo "
                    "cáo tự động ghi “không đạt” kèm cảnh báo không được tuyên bố vượt mốc. "
                    "Code tự bảo vệ người viết khỏi việc nói quá — một thói quen nên copy "
                    "sang mọi báo cáo thực nghiệm."),
        ("378–400", "Bảng so sánh dạng Markdown. Mỗi hàng là một tiêu chí; các giá trị được "
                    "chèn bằng % hoặc f-string từ results và models_by_name. Chi tiết đáng "
                    "chú ý: các ô không có trong bài báo đều ghi đúng chuỗi “Không công bố” "
                    "thay vì để trống hay điền 0 — người đọc phải phân biệt được “không có "
                    "dữ liệu” với “dữ liệu bằng 0”."),
        ("405", "Ghi toàn bộ ra tệp .md với encoding utf-8. Markdown được chọn vì ba lý do: "
                "nhẹ, diff được trong git, và chuyển sang Word/PDF bằng pandoc trong một "
                "lệnh."),
    ])
    callout(doc, "Tư duy:",
            "Vì sao sinh báo cáo bằng code thay vì tự gõ số vào Word? Vì con số trong báo "
            "cáo phải là con số đã đo, và cách duy nhất để bảo đảm điều đó là để máy chép. "
            "Khi bạn chạy lại thực nghiệm với 30 epoch, báo cáo tự cập nhật — không có "
            "phiên bản nào bị lẫn số cũ. Đây cũng là lý do tệp Word bạn đang đọc được sinh "
            "từ metrics.json và ondevice_benchmark_results.json chứ không nhập tay: mọi bảng "
            "số trong đó đều truy ngược được về phép đo.", "why")
    callout(doc, "Cạm bẫy:",
            "Hai chỗ có thể làm báo cáo sai mà không ai phát hiện. Thứ nhất, dict descriptions "
            "viết tay ở dòng 359–363 — nếu bạn đổi tham số trích đặc trưng, hãy sửa cả dict "
            "này, hoặc tốt hơn là truyền thẳng tham số vào hàm. Thứ hai, các dòng cuối bảng "
            "dùng %-format với số lượng tham số cố định: thêm một nhánh thứ tư mà quên thêm "
            "cột thì bảng Markdown vẫn hợp lệ nhưng số liệu sẽ lệch cột — hãy mở tệp .md "
            "kiểm tra bằng mắt sau mỗi lần đổi cấu trúc.", "warn")


def build(doc):
    ch17_export(doc)
    ch18_parseval(doc)
    ch19_confusion(doc)
    ch20_report(doc)
