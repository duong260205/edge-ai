# -*- coding: utf-8 -*-
"""Các mục 6–9: ma trận nhầm lẫn, đo trên thiết bị, đối chiếu bài báo, thảo luận."""

from __future__ import annotations

from bc_lib import (BRANCH_LABEL, BRANCHES, METRICS, ONDEV, PARAMS, PC_DSP_MS,
                    TRAIN_ACC, bullet, figure, heading, para, table, vn)

ONDEV_BY_NAME = {item["name"]: item for item in ONDEV["models"]}


def section_confusion(doc):
    heading(doc, "6. Phân tích ma trận nhầm lẫn", 1)
    para(doc, "Hình 2 so sánh ma trận nhầm lẫn của ba nhánh ở dạng INT8, cùng một tập "
              "test 900 mẫu. Mỗi hàng là lớp thật, mỗi cột là lớp dự đoán, số trong ô là "
              "số mẫu; mỗi lớp có đúng 150 mẫu nên đường chéo tối đa là 150.")
    figure(doc, "confusion_matrices_comparison.png", 16.0,
           "Hình 2. Ma trận nhầm lẫn trên tập test của ba nhánh (mô hình INT8).")
    para(doc, "Với nhánh 1, lỗi tập trung ở các cặp lệnh chỉ khác nhau hướng: right bị "
              "nhận thành left 20 lần, backward thành left 12 lần, forward thành left và "
              "stop lần lượt 6 và 2 lần. Lớp noise đạt tuyệt đối 150/150, cho thấy việc "
              "phân biệt “có tiếng nói hay không” là phần dễ của bài toán; phần khó nằm "
              "ở việc phân biệt các từ đơn âm tiết có phổ gần nhau trong cùng một giọng "
              "đọc. Đường chéo của nhánh 1 nằm trong khoảng 125–150, thấp nhất ở lớp "
              "right (125) và cao nhất ở lớp noise (150).")
    para(doc, "Với nhánh 2, lỗi rải đều hơn trên các lớp chứ không dồn vào một cặp: "
              "left nhận thành backward 10 lần, right nhận thành left 11 lần, stop nhận "
              "thành left 12 lần, backward nhận thành left 15 lần. Đường chéo nằm trong "
              "khoảng 124–150. Kiểu lỗi này phù hợp với một mô hình nhỏ nhưng còn học "
              "được: nó nhầm lẫn giữa các lớp có năng lượng dải tương tự nhau, và có xu "
              "hướng co cụm dự đoán về các lớp phổ biến (left, backward).")
    para(doc, "Với nhánh 3, ma trận suy biến hoàn toàn: cả sáu hàng đều đặt toàn bộ 150 "
              "mẫu vào cột backward. Mô hình trả về cùng một lớp cho mọi đầu vào, nên "
              "accuracy bằng đúng 1/6 (16,67%), precision macro 2,78%, macro F1 4,76% và "
              "ROC-AUC 50,00% — đúng các giá trị của một bộ phân loại không chứa thông "
              "tin. Đây không phải hiện tượng “khó học” mà là mô hình đã sụp về một "
              "nghiệm hằng; nguyên nhân được phân tích ở Mục 9.1.")


def section_ondevice(doc):
    heading(doc, "7. Kết quả đo trên ESP32-S3", 1)
    para(doc, "Bảng 5 là kết quả đo trực tiếp trên board Freenove ESP32-S3 WROOM, "
              "trung bình 10 lần chạy cho mỗi mô hình, tách riêng thời gian tiền xử lý "
              "DSP và thời gian suy luận TFLite Micro.")
    rows = []
    for name in BRANCHES:
        item = ONDEV_BY_NAME[name]
        rows.append([
            BRANCH_LABEL[name].replace("\n", " "),
            f"{item['model_bytes']:,}".replace(",", "."),
            f"{item['arena_used_bytes']:,}".replace(",", "."),
            vn(item["dsp_ms"], 2),
            vn(item["infer_ms"], 2),
            vn(item["total_latency_ms"], 2),
        ])
    table(doc,
          ["Nhánh", "Model (byte)", "Arena (byte)", "DSP (ms)", "Suy luận (ms)",
           "Tổng (ms)"],
          rows, [4.0, 2.3, 2.2, 2.1, 2.4, 2.1],
          cap="Bảng 5. Độ trễ và bộ nhớ trên ESP32-S3, trung bình 10 lần chạy.",
          font_size=10,
          keep_together=True,
          note=f"Thiết bị: {ONDEV['device']}; đo ngày "
               f"{ONDEV['timestamp'][:10]}; cửa sổ âm thanh 1 giây (16 kHz × 16.000 mẫu). "
               "DSP gồm chia frame, cửa sổ, FFT, lọc Mel và DCT (hoặc tổng dải).")

    heading(doc, "7.1. Thứ hạng đảo chiều so với máy tính", 2)
    para(doc, "Trên máy tính, nhánh 2 có thời gian suy luận nhanh nhất và nhánh 3 nằm ở "
              "giữa. Trên vi điều khiển, thứ hạng về tổng độ trễ là nhánh 2 (22,644 ms), "
              "rồi nhánh 3 (25,472 ms), cuối cùng là nhánh 1 (26,832 ms) — nhánh 1 tụt "
              "xuống cuối dù trên máy tính nó chỉ chậm hơn nhánh 2 khoảng 5 lần về suy "
              "luận. Nguyên nhân nằm ở chỗ chi phí suy luận trên MCU bị chi phối bởi bốn "
              "khối tích chập 16-32-64-64 kèm BatchNorm: số phép nhân không lớn nhưng "
              "lượng truy cập bộ nhớ và số lớp phải giải nén trọng số lại cao, nên "
              "khoảng cách 22.582 so với 1.398 tham số hiện ra rõ rệt (9,400 ms so với "
              "1,328 ms, tức 7,1 lần).")
    para(doc, "Chiều ngược lại, nhánh 2 lại là nhánh có DSP chậm nhất (21,316 ms so với "
              "17,432 ms của nhánh 1), vì nó dùng FFT 512 điểm cho 31 frame trong khi "
              "nhánh 1 chỉ dùng FFT 256 điểm cho 40 frame: tổng số điểm FFT của nhánh 2 "
              "lớn hơn khoảng 55%. Như vậy hai nhánh có điểm yếu ở hai phía khác nhau, và "
              "tổng độ trễ của nhánh 2 vẫn thấp nhất vì phần suy luận tiết kiệm được "
              "nhiều hơn phần DSP mất đi.")
    para(doc, "Nhánh 3 có DSP nhanh nhất (13,072 ms) đúng như thiết kế: không có bước DCT, "
              "chỉ cộng năng lượng theo dải. Tuy nhiên phần suy luận của nó lại chậm "
              "nhất (12,400 ms) do dùng tích chập 2D trên tensor (32, 13, 1) với 13.766 "
              "tham số, và quan trọng hơn, toàn bộ kết quả đo này chỉ có ý nghĩa về mặt "
              "thời gian, không có ý nghĩa về chất lượng vì mô hình không hoạt động "
              "(Mục 9.1).")

    heading(doc, "7.2. Ngân sách thời gian thực và bộ nhớ", 2)
    para(doc, "Với cửa sổ phân tích 1 giây, cả ba nhánh đều xử lý xong dưới 27 ms, tức "
              "khoảng 2,3–2,7% độ dài cửa sổ. Nếu chạy chế độ trượt cửa sổ mỗi 100 ms để "
              "phát hiện lệnh liên tục, mức tải tính toán lớn nhất là 26,8% thời gian "
              "CPU (nhánh 1) và thấp nhất là 22,6% (nhánh 2); phần còn lại vẫn đủ cho "
              "đọc I/O âm thanh, giao tiếp và các tác vụ khác. Về bộ nhớ, vùng tensor "
              "arena thực tế là 31.032; 4.680 và 10.680 byte, đều rất nhỏ so với 8 MB "
              "PSRAM và 512 KB SRAM nội của chip, nên bộ nhớ không phải là ràng buộc "
              "quyết định ở bài toán 6 lớp này.")
    para(doc, "Tỉ lệ thời gian DSP trên MCU so với trên máy tính lần lượt là 7,2 lần "
              "(nhánh 1), 13,3 lần (nhánh 2) và 23,3 lần (nhánh 3). Tỉ lệ này càng lớn "
              "thì càng cho thấy phần mã DSP đang chạy ở dạng vòng lặp vô hướng thay vì "
              "dùng thư viện tối ưu của nhà sản xuất. Với nhánh 2 và nhánh 3, phần lớn "
              "thời gian nằm ở FFT 512 điểm, nơi mà việc thay bằng esp-dsp FFT (có bản "
              "assembly cho Xtensa) có thể là khoản tiết kiệm lớn nhất còn lại.")


def section_paper(doc):
    heading(doc, "8. Đối chiếu với số liệu bài báo COMIA 2025", 1)
    para(doc, "Bảng 6 đặt số liệu công bố trong bài báo cạnh kết quả đo của ba nhánh. "
              "Cột “Số liệu gốc bài báo” chỉ chứa những gì nguồn thực nghiệm thực sự "
              "nêu; các ô “Không công bố” là chủ ý, không phải thiếu sót của báo cáo.")
    rows = [
        ["Hệ số / tensor đầu vào", "20 / Không công bố đầy đủ",
         "20 / (40, 20)", "13 / (31, 13)", "13 / (32, 13, 1)"],
        ["Khối lượng DSP (ước tính)", "Không có trong bài báo",
         "40 frame × FFT 256 + 40 Mel", "31 frame × FFT 512 + 32 Mel",
         "32 frame × FFT 512 + 32 × 13 × 19"],
        ["Thời gian DSP trên PC (ms/mẫu)", "Không công bố",
         vn(PC_DSP_MS["nhanh1_paper"], 3), vn(PC_DSP_MS["nhanh2_ei13"], 3),
         vn(PC_DSP_MS["nhanh3_esp_dsp"], 3)],
        ["Tham số CNN", "Không công bố",
         f"{PARAMS['nhanh1_paper']:,}".replace(",", "."),
         f"{PARAMS['nhanh2_ei13']:,}".replace(",", "."),
         f"{PARAMS['nhanh3_esp_dsp']:,}".replace(",", ".")],
        ["Kích thước INT8 (byte)", "Không công bố",
         f"{METRICS['nhanh1_paper']['size_bytes']:,}".replace(",", "."),
         f"{METRICS['nhanh2_ei13']['size_bytes']:,}".replace(",", "."),
         f"{METRICS['nhanh3_esp_dsp']['size_bytes']:,}".replace(",", ".")],
        ["Arena trên ESP32-S3 (byte)", "Không công bố",
         "31.032", "4.680", "10.680"],
        ["Accuracy train (%)", "Không công bố",
         vn(TRAIN_ACC["nhanh1_paper"]), vn(TRAIN_ACC["nhanh2_ei13"]),
         vn(TRAIN_ACC["nhanh3_esp_dsp"])],
        ["Accuracy test float / INT8 (%)", "Không công bố",
         f"{vn(METRICS['nhanh1_paper']['float']['accuracy'])} / "
         f"{vn(METRICS['nhanh1_paper']['int8']['accuracy'])}",
         f"{vn(METRICS['nhanh2_ei13']['float']['accuracy'])} / "
         f"{vn(METRICS['nhanh2_ei13']['int8']['accuracy'])}",
         f"{vn(METRICS['nhanh3_esp_dsp']['float']['accuracy'])} / "
         f"{vn(METRICS['nhanh3_esp_dsp']['int8']['accuracy'])}"],
        ["Precision macro float / INT8 (%)", "Không công bố",
         f"{vn(METRICS['nhanh1_paper']['float']['precision'])} / "
         f"{vn(METRICS['nhanh1_paper']['int8']['precision'])}",
         f"{vn(METRICS['nhanh2_ei13']['float']['precision'])} / "
         f"{vn(METRICS['nhanh2_ei13']['int8']['precision'])}",
         f"{vn(METRICS['nhanh3_esp_dsp']['float']['precision'])} / "
         f"{vn(METRICS['nhanh3_esp_dsp']['int8']['precision'])}"],
        ["Recall macro float / INT8 (%)", "Không công bố",
         f"{vn(METRICS['nhanh1_paper']['float']['recall'])} / "
         f"{vn(METRICS['nhanh1_paper']['int8']['recall'])}",
         f"{vn(METRICS['nhanh2_ei13']['float']['recall'])} / "
         f"{vn(METRICS['nhanh2_ei13']['int8']['recall'])}",
         f"{vn(METRICS['nhanh3_esp_dsp']['float']['recall'])} / "
         f"{vn(METRICS['nhanh3_esp_dsp']['int8']['recall'])}"],
        ["Macro F1 float / INT8 (%)", "Không công bố",
         f"{vn(METRICS['nhanh1_paper']['float']['f1'])} / "
         f"{vn(METRICS['nhanh1_paper']['int8']['f1'])}",
         f"{vn(METRICS['nhanh2_ei13']['float']['f1'])} / "
         f"{vn(METRICS['nhanh2_ei13']['int8']['f1'])}",
         f"{vn(METRICS['nhanh3_esp_dsp']['float']['f1'])} / "
         f"{vn(METRICS['nhanh3_esp_dsp']['int8']['f1'])}"],
        ["ROC-AUC macro float / INT8 (%)", "Không công bố",
         f"{vn(METRICS['nhanh1_paper']['float']['auc'])} / "
         f"{vn(METRICS['nhanh1_paper']['int8']['auc'])}",
         f"{vn(METRICS['nhanh2_ei13']['float']['auc'])} / "
         f"{vn(METRICS['nhanh2_ei13']['int8']['auc'])}",
         f"{vn(METRICS['nhanh3_esp_dsp']['float']['auc'])} / "
         f"{vn(METRICS['nhanh3_esp_dsp']['int8']['auc'])}"],
        ["Độ trễ tổng trên ESP32-S3 (ms)", "Không công bố",
         "26,832", "22,644", "25,472"],
    ]
    table(doc,
          ["Tiêu chí", "Số liệu gốc bài báo COMIA 2025", "Nhánh 1", "Nhánh 2",
           "Nhánh 3"],
          rows, [3.9, 4.0, 2.7, 2.7, 2.7],
          cap="Bảng 6. Đối chiếu ba nhánh với số liệu công bố trong bài báo COMIA 2025.",
          font_size=9,
          note="“Không công bố” nghĩa là nguồn thực nghiệm của bài báo không nêu giá trị "
               "này; báo cáo không suy đoán thay. Khối lượng DSP là ước tính theo cấu "
               "hình tương ứng, không phải số đo của bài báo.")
    para(doc, "Cần đọc Bảng 6 theo đúng giới hạn của nó. Bài toán tái hiện ở đây có 6 "
              "lớp và tập test riêng, trong khi bài báo gốc báo cáo trên một cấu hình "
              "khác; do đó các cột không phải là cùng một phép đo và không được dùng để "
              "kết luận nhánh nào “tốt hơn bài báo”. Giá trị của bảng nằm ở chỗ nó lấp "
              "đầy các ô trống mà bài báo để lại — tham số, kích thước mô hình, arena, "
              "độ trễ DSP và suy luận trên phần cứng thật — để nhóm phát triển có cơ sở "
              "ra quyết định, đồng thời ghi rõ những gì vẫn chưa thể so sánh.")


def section_discussion(doc):
    heading(doc, "9. Thảo luận", 1)

    heading(doc, "9.1. Vì sao nhánh 3 sụp đổ", 2)
    para(doc, "Kết quả 16,67% không phải là một mô hình học kém mà là một mô hình không "
              "học được gì: macro F1 4,76% và ROC-AUC đúng 50,00% chỉ xảy ra khi đầu ra "
              "không phụ thuộc vào đầu vào. Ba nguyên nhân cộng hưởng giải thích hiện "
              "tượng này.")
    bullet(doc, "Đặc trưng của nhánh 3 là logarit năng lượng của 13 dải, mỗi dải cộng 19 "
                "bin phổ rồi chia cho 512² và cộng thêm 1e-6. Với tín hiệu đã chuẩn hoá "
                "biên độ, giá trị này gần như chỉ phụ thuộc vào mức năng lượng tổng của "
                "cửa sổ, chứ không phụ thuộc vào hình dạng phổ — chính là thứ phân biệt "
                "các từ với nhau. Nói cách khác, đặc trưng gần như bất biến với nội dung "
                "cần nhận dạng.",
           bold_lead="Mất thông tin phổ do bỏ DCT. ")
    bullet(doc, "Các đặc trưng này không được chuẩn hoá trung bình/phương sai trên tập "
                "train. Dải động của chúng rất hẹp (quanh giá trị log của năng lượng "
                "chuẩn hoá, xấp xỉ −13,8 với log(1e-6)), trong khi trọng số khởi tạo của "
                "Conv2D giả định đầu vào quanh 0 với phương sai đơn vị. Gradient vì thế "
                "rất nhỏ và không đủ để tách các lớp trong 15 epoch.",
           bold_lead="Thang đo lệch chuẩn. ")
    bullet(doc, "13.766 tham số cho một tensor vào chỉ có 32 × 13 giá trị, cộng thêm lớp "
                "Dense 32 và Dropout, khiến mô hình nhanh chóng tìm tới nghiệm hằng "
                "(dự đoán một lớp) vì đó là điểm có mất mát thấp nhất mà nó tiếp cận "
                "được. Accuracy train 15,11% xác nhận mô hình đã hội tụ về nghiệm này "
                "ngay từ giai đoạn đầu, chứ không phải bị dừng sớm.",
           bold_lead="Mô hình quá lớn so với thông tin đầu vào. ")
    para(doc, "Hướng sửa được khuyến nghị, theo thứ tự ưu tiên: (i) chuẩn hoá từng dải "
              "theo trung bình và độ lệch chuẩn tính trên tập train, hoặc chuyển sang "
              "thang dB có tham chiếu cố định; (ii) kiểm tra phân bố đặc trưng đầu vào "
              "(min, max, trung bình, độ lệch chuẩn, tương quan giữa các dải) trước khi "
              "huấn luyện, vì đây là bước phát hiện sớm rẻ nhất; (iii) nếu vẫn giữ "
              "log-energy thì nên áp dụng DCT để tách các dải, tức quay về họ MFCC.")

    heading(doc, "9.2. Chọn nhánh nào cho sản phẩm", 2)
    para(doc, "Hai nhánh còn hoạt động cho hai câu trả lời khác nhau, và lựa chọn phụ "
              "thuộc vào thứ đang khan hiếm. Nếu ưu tiên độ chính xác và còn dư flash, "
              "nhánh 1 là lựa chọn đúng: 93,89% so với 88,67%, chênh 5,2 điểm, đổi lại "
              "41.320 byte thay vì 9.440 byte và thêm 4,2 ms độ trễ. Nếu ưu tiên độ trễ, "
              "bộ nhớ hoặc cần chạy thêm tác vụ khác trên cùng chip, nhánh 2 hợp lý hơn: "
              "độ trễ tổng thấp nhất (22,644 ms), arena chỉ 4.680 byte, mô hình nhỏ hơn "
              "4,4 lần; và mức 88,67% vẫn là con số dùng được cho các lệnh điều hướng "
              "có xác nhận.")
    para(doc, "Với nhánh 1, chi phí suy luận 9,4 ms trên MCU là điểm cần tối ưu tiếp "
              "theo: bốn khối tích chập 64 kênh với BatchNorm tạo ra nhiều lượt truy cập "
              "bộ nhớ hơn là phép tính thuần. Với nhánh 2, thời gian DSP 21,3 ms mới là "
              "nút thắt, và có thể cắt đáng kể bằng FFT tối ưu của esp-dsp.")

    heading(doc, "9.3. Hạn chế của phép đối chứng", 2)
    para(doc, "Báo cáo này có bốn hạn chế cần được nêu rõ để không đọc quá xa kết quả.")
    bullet(doc, "tập test chỉ có 900 mẫu (150 mẫu mỗi lớp). Với p ≈ 0,94, khoảng tin cậy "
                "95% xấp xỉ ±3,7 điểm phần trăm, nên chênh lệch nhỏ hơn 2 điểm giữa hai "
                "nhánh chưa thể coi là có ý nghĩa thống kê. Chênh lệch 5,2 điểm giữa "
                "nhánh 1 và nhánh 2 nằm ngoài vùng mờ đó nhưng vẫn chưa dư rộng.",
           bold_lead="Độ phân giải thống kê. ")
    bullet(doc, "mỗi nhánh chỉ chạy một lần với seed 42 và 15 epoch. Chưa có phương sai "
                "giữa các lần chạy, nên chưa thể tách phần biến thiên do khởi tạo khỏi "
                "phần do kiến trúc.",
           bold_lead="Một seed, một cấu hình huấn luyện. ")
    bullet(doc, "đo trên một board duy nhất, 10 lần lặp, chưa tính ảnh hưởng của nhiệt "
                "độ, xung nhịp thực tế và tranh chấp bộ nhớ đệm khi chạy đồng thời với "
                "các tác vụ khác.",
           bold_lead="Đo trên một thiết bị. ")
    bullet(doc, "bài báo không công bố số liệu định lượng nên không có phép kiểm định "
                "nào giữa “tái hiện” và “công bố”; báo cáo chỉ có thể khẳng định cấu "
                "hình tái hiện đạt được mức nào, không thể khẳng định nó khớp với bài "
                "báo ở mức nào.",
           bold_lead="Không thể so sánh trực tiếp với bài báo. ")
