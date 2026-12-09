#pragma once
/**
 * benchmark_ondevice.h
 *
 * Đo hiệu năng 3 mô hình đối chứng COMIA 2025 trực tiếp trên ESP32-S3:
 *   - nhanh1_paper  : 20 MFCC theo thông số bài báo (40x20, Conv1D 16-32-64-64)
 *   - nhanh2_ei13   : 13 MFCC chuẩn Edge Impulse (31x13, Conv1D 8-16)
 *   - nhanh3_esp_dsp: 13 log-energy ESP-DSP (32x13x1, Conv2D)
 *
 * Mỗi nhánh đo:
 *   - Thời gian DSP trung bình (µs/cửa sổ) đo bằng esp_timer_get_time()
 *   - Thời gian suy luận TFLM INT8 trung bình (µs/lần)
 *   - RAM Tensor Arena thực tế AllocateTensors() tiêu thụ (bytes)
 *   - Kích thước model nhúng (bytes)
 *
 * Gọi benchmark_ondevice_run() để chạy và điền kết quả vào benchmark_result_t.
 * Kết quả được trả về dưới dạng JSON qua endpoint GET /benchmark trong http_handlers.cpp.
 */

#include <stdint.h>
#include <stdbool.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    const char* name;           // Tên nhánh, ví dụ "nhanh1_paper"
    bool        ok;             // true nếu chạy thành công
    uint32_t    model_bytes;    // Kích thước model (bytes)
    uint32_t    arena_used;     // Tensor arena thực tế tiêu thụ (bytes)
    float       dsp_us;         // Thời gian DSP trung bình (µs/cửa sổ 1 giây)
    float       infer_us;       // Thời gian inference INT8 trung bình (µs/lần)
    char        error[64];      // Thông báo lỗi nếu ok == false
} benchmark_model_result_t;

typedef struct {
    benchmark_model_result_t models[3];
    int                      num_runs;   // Số lần đo mỗi nhánh (mặc định 10)
} benchmark_result_t;

/**
 * Chạy benchmark đầy đủ 3 nhánh. Kết quả ghi vào *out.
 * Hàm này chạy blocking ~vài giây, nên gọi từ task riêng hoặc HTTP handler.
 *
 * @param num_runs Số lần đo để lấy trung bình (khuyến nghị 10).
 * @param out      Con trỏ nhận kết quả.
 */
void benchmark_ondevice_run(int num_runs, benchmark_result_t* out);

/**
 * Xuất kết quả benchmark ra chuỗi JSON.
 * @param result    Kết quả từ benchmark_ondevice_run().
 * @param buf       Buffer đầu ra.
 * @param buf_size  Kích thước buffer.
 * @return Số byte đã ghi (không kể null terminator).
 */
int benchmark_ondevice_to_json(const benchmark_result_t* result,
                               char* buf, int buf_size);

typedef struct {
    bool     ok;
    uint32_t model_bytes;
    uint32_t arena_used_bytes;
    int64_t  dsp_us;
    int64_t  infer_us;
    int      pred_class;
    int8_t   int8_raw[6];
    float    probs[6];
    float    feat_first20[20];
    char     error[64];
} eval_kws_sample_result_t;

/**
 * Chạy end-to-end 1 mẫu 16 kHz (16.000 mẫu int16) qua DSP 20 MFCC (ESP-DSP)
 * và TFLM INT8 (nhánh 1 — 20 MFCC Conv1D 4 tầng) trên ESP32-S3.
 * Giữ persistent interpreter/arena trong PSRAM giữa các lần gọi để đo nhanh 900 mẫu.
 */
bool eval_kws_run_sample(const int16_t* audio, int num_samples,
                         eval_kws_sample_result_t* out);

/** Giải phóng bộ nhớ PSRAM của phiên eval_kws khi hoàn tất đo đạc. */
void eval_kws_reset(void);

#ifdef __cplusplus
}
#endif
