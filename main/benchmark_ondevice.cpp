/**
 * benchmark_ondevice.cpp
 *
 * Đo hiệu năng 3 mô hình đối chứng COMIA 2025 trực tiếp trên ESP32-S3.
 * Mỗi nhánh đo: thời gian DSP (µs/cửa sổ), inference INT8 (µs/lần),
 * RAM Tensor Arena thực tế (bytes), và kích thước model (bytes).
 *
 * Không ảnh hưởng gì đến logic voice_auth.cpp hiện có —
 * mỗi nhánh tự cấp phát tensor_arena riêng trong PSRAM, chạy xong thì free.
 */

#include "benchmark_ondevice.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "esp_heap_caps.h"
#include "esp_dsp.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include <math.h>
#include <string.h>
#include <stdio.h>
#include <algorithm>
#include <new>

// TFLite Micro headers
#include "tensorflow/lite/micro/micro_mutable_op_resolver.h"
#include "tensorflow/lite/micro/micro_interpreter.h"
#include "tensorflow/lite/schema/schema_generated.h"

// 3 mô hình đối chứng được nhúng dưới dạng C array
extern "C" {
    extern const unsigned char  g_nhanh1_paper_model[];
    extern const unsigned int   g_nhanh1_paper_model_len;
    extern const unsigned char  g_nhanh2_ei13_model[];
    extern const unsigned int   g_nhanh2_ei13_model_len;
    extern const unsigned char  g_nhanh3_esp_dsp_model[];
    extern const unsigned int   g_nhanh3_esp_dsp_model_len;
}

static const char* TAG = "BM_ONDEVICE";

// ---------------------------------------------------------------------------
// Hằng số chung
// ---------------------------------------------------------------------------
static constexpr int kSampleRate  = 16000;
static constexpr int kWindowSize  = 16000; // 1 giây @ 16 kHz

// ---------------------------------------------------------------------------
// DSP: Tạo tín hiệu sin giả để đo thời gian (không cần micro thật)
// Tín hiệu không phải ngẫu nhiên hoàn toàn để tránh phân nhánh if(max<100)
// ---------------------------------------------------------------------------
static void generate_dummy_audio(int16_t* buf, int n)
{
    for (int i = 0; i < n; ++i) {
        // 440 Hz sin wave, amplitude 10000
        buf[i] = (int16_t)(10000.0f * sinf(2.0f * 3.14159265f * 440.0f * i / kSampleRate));
    }
}

// ---------------------------------------------------------------------------
// Nhánh 1 — paper MFCC: 40 frame × 20 hệ số
// Frame 280 mẫu, hop 400 mẫu, Hamming, FFT 256, 40 Mel(100-6500 Hz), DCT-II
// ---------------------------------------------------------------------------
static constexpr int N1_FRAMES = 40;
static constexpr int N1_COEFS  = 20;
static constexpr int N1_FRAME_LEN = 280;
static constexpr int N1_HOP   = 400;
static constexpr int N1_FFT   = 256;
static constexpr int N1_MELS  = 40;

static bool dsp_nhanh1_ex(const int16_t* audio, float* out_features, bool check_vad)
{
    // Mel filterbank 40 dải tam giác (100 Hz - 6500 Hz)
    auto hz_to_mel = [](float hz) { return 2595.0f * log10f(1.0f + hz / 700.0f); };
    auto mel_to_hz = [](float mel) { return 700.0f * (powf(10.0f, mel / 2595.0f) - 1.0f); };

    static int bins[N1_MELS + 2];
    static bool bins_ready = false;
    if (!bins_ready) {
        float mel_low  = hz_to_mel(100.0f);
        float mel_high = hz_to_mel(6500.0f);
        for (int m = 0; m < N1_MELS + 2; ++m) {
            float hz = mel_to_hz(mel_low + (mel_high - mel_low) * m / (N1_MELS + 1));
            bins[m] = (int)floorf((N1_FFT + 1) * hz / kSampleRate);
            bins[m] = std::max(0, std::min(bins[m], N1_FFT / 2));
        }
        bins_ready = true;
    }

    // Hamming window length N1_FRAME_LEN=280
    static float hamming[N1_FRAME_LEN];
    static bool hamming_ready = false;
    if (!hamming_ready) {
        for (int i = 0; i < N1_FRAME_LEN; ++i) {
            hamming[i] = 0.54f - 0.46f * cosf(2.0f * 3.14159265f * i / (N1_FRAME_LEN - 1));
        }
        hamming_ready = true;
    }

    // DCT-II matrix: N1_MELS → N1_COEFS (pre-compute once)
    static float dct_mat[N1_COEFS][N1_MELS];
    static bool dct_ready = false;
    if (!dct_ready) {
        float scale0 = sqrtf(1.0f / N1_MELS);
        float scaleN = sqrtf(2.0f / N1_MELS);
        for (int k = 0; k < N1_COEFS; ++k) {
            float scale = (k == 0) ? scale0 : scaleN;
            for (int n = 0; n < N1_MELS; ++n) {
                dct_mat[k][n] = scale * cosf(3.14159265f * k * (2 * n + 1) / (2.0f * N1_MELS));
            }
        }
        dct_ready = true;
    }

    // FFT buffer (complex interleaved, size = N1_FFT*2 floats)
    static float fft_buf[N1_FFT * 2];

    // Normalize audio (tìm peak)
    int max_val = 0;
    for (int i = 0; i < kWindowSize; ++i) max_val = std::max(max_val, abs((int)audio[i]));
    if (check_vad && max_val < 100) return false;
    if (max_val == 0) {
        memset(out_features, 0, sizeof(float) * N1_FRAMES * N1_COEFS);
        return true;
    }
    float inv_max = 1.0f / (float)max_val;

    for (int f = 0; f < N1_FRAMES; ++f) {
        int start = f * N1_HOP;
        memset(fft_buf, 0, sizeof(fft_buf));

        // Frame + pre-emphasis (alpha=0.96) + Hamming, cắt 256 điểm khớp rfft(..., 256)
        // Giới hạn j < N1_FFT (=256) để không ghi tràn fft_buf[512]
        float prev = 0.0f;
        for (int j = 0; j < N1_FFT; ++j) {
            float cur = (start + j < kWindowSize) ? audio[start + j] * inv_max : 0.0f;
            float pre = cur - 0.96f * prev;
            fft_buf[j * 2]     = pre * hamming[j];
            fft_buf[j * 2 + 1] = 0.0f;
            prev = cur;
        }

        dsps_fft2r_fc32(fft_buf, N1_FFT);
        dsps_bit_rev_fc32(fft_buf, N1_FFT);

        // Tính phổ công suất từ N1_FFT/2+1=129 bin
        float spec[N1_FFT / 2 + 1];
        for (int k = 0; k <= N1_FFT / 2; ++k) {
            float re = fft_buf[k * 2], im = fft_buf[k * 2 + 1];
            spec[k] = re * re + im * im;
        }

        // Áp Mel filterbank → log
        float mel_e[N1_MELS];
        for (int m = 1; m <= N1_MELS; ++m) {
            int left   = bins[m - 1];
            int center = bins[m];
            int right  = bins[m + 1];
            center = std::max(center, left + 1);
            right  = std::max(right,  center + 1);
            right  = std::min(right,  N1_FFT / 2 + 1);
            float energy = 0.0f;
            for (int k = left; k < center && k < N1_FFT/2+1; ++k)
                energy += spec[k] * ((float)(k - left) / (center - left));
            for (int k = center; k < right && k < N1_FFT/2+1; ++k)
                energy += spec[k] * ((float)(right - k) / (right - center));
            mel_e[m - 1] = logf(fmaxf(energy, 1e-10f));
        }

        // DCT-II → N1_COEFS hệ số MFCC
        for (int k = 0; k < N1_COEFS; ++k) {
            float v = 0.0f;
            for (int n = 0; n < N1_MELS; ++n) v += dct_mat[k][n] * mel_e[n];
            out_features[f * N1_COEFS + k] = v;
        }
    }
    return true;
}

static bool dsp_nhanh1(const int16_t* audio, float* out_features)
{
    return dsp_nhanh1_ex(audio, out_features, true);
}

// ---------------------------------------------------------------------------
// Nhánh 2 — Edge Impulse 13 MFCC: 31 frame × 13 hệ số
// Frame 512 mẫu, hop 512, Hann, FFT 512, 32 Mel(80-8000 Hz), DCT-II
// ---------------------------------------------------------------------------
static constexpr int N2_FRAMES = 31;
static constexpr int N2_COEFS  = 13;
static constexpr int N2_FRAME  = 512;
static constexpr int N2_FFT    = 512;
static constexpr int N2_MELS   = 32;

static bool dsp_nhanh2(const int16_t* audio, float* out_features)
{
    auto hz_to_mel = [](float hz) { return 2595.0f * log10f(1.0f + hz / 700.0f); };
    auto mel_to_hz = [](float mel) { return 700.0f * (powf(10.0f, mel / 2595.0f) - 1.0f); };

    float mel_low  = hz_to_mel(80.0f);
    float mel_high = hz_to_mel(8000.0f);
    float mel_pts[N2_MELS + 2];
    for (int m = 0; m < N2_MELS + 2; ++m)
        mel_pts[m] = mel_to_hz(mel_low + (mel_high - mel_low) * m / (N2_MELS + 1));

    int bins[N2_MELS + 2];
    for (int m = 0; m < N2_MELS + 2; ++m) {
        bins[m] = (int)floorf((N2_FFT + 1) * mel_pts[m] / kSampleRate);
        bins[m] = std::max(0, std::min(bins[m], N2_FFT / 2));
    }

    static float hann[N2_FRAME];
    static bool  hann_ready = false;
    if (!hann_ready) {
        for (int i = 0; i < N2_FRAME; ++i)
            hann[i] = 0.5f * (1.0f - cosf(2.0f * 3.14159265f * i / (N2_FRAME - 1)));
        hann_ready = true;
    }

    static float dct2[N2_COEFS][N2_MELS];
    static bool  dct2_ready = false;
    if (!dct2_ready) {
        float s0 = sqrtf(1.0f / N2_MELS), sN = sqrtf(2.0f / N2_MELS);
        for (int k = 0; k < N2_COEFS; ++k) {
            float s = (k == 0) ? s0 : sN;
            for (int n = 0; n < N2_MELS; ++n)
                dct2[k][n] = s * cosf(3.14159265f * k * (2 * n + 1) / (2.0f * N2_MELS));
        }
        dct2_ready = true;
    }

    static float fft2[N2_FFT * 2];

    int max_val = 0;
    for (int i = 0; i < kWindowSize; ++i) max_val = std::max(max_val, abs((int)audio[i]));
    if (max_val < 100) return false;
    float inv_max = 1.0f / (float)max_val;

    for (int f = 0; f < N2_FRAMES; ++f) {
        int start = f * N2_FRAME;
        memset(fft2, 0, sizeof(fft2));
        for (int j = 0; j < N2_FRAME; ++j) {
            float s = (start + j < kWindowSize) ? audio[start + j] * inv_max : 0.0f;
            fft2[j * 2]     = s * hann[j];
            fft2[j * 2 + 1] = 0.0f;
        }
        dsps_fft2r_fc32(fft2, N2_FFT);
        dsps_bit_rev_fc32(fft2, N2_FFT);

        float spec[N2_FFT / 2 + 1];
        for (int k = 0; k <= N2_FFT / 2; ++k) {
            float re = fft2[k * 2], im = fft2[k * 2 + 1];
            spec[k] = re * re + im * im;
        }

        float mel_e[N2_MELS];
        for (int m = 1; m <= N2_MELS; ++m) {
            int left   = bins[m - 1];
            int center = bins[m];
            int right  = bins[m + 1];
            center = std::max(center, left + 1);
            right  = std::min(std::max(right, center + 1), N2_FFT / 2 + 1);
            float energy = 0.0f;
            for (int k = left; k < center && k < N2_FFT/2+1; ++k)
                energy += spec[k] * ((float)(k - left) / (center - left));
            for (int k = center; k < right && k < N2_FFT/2+1; ++k)
                energy += spec[k] * ((float)(right - k) / (right - center));
            mel_e[m - 1] = logf(energy + 1e-10f);
        }

        for (int k = 0; k < N2_COEFS; ++k) {
            float v = 0.0f;
            for (int n = 0; n < N2_MELS; ++n) v += dct2[k][n] * mel_e[n];
            out_features[f * N2_COEFS + k] = v;
        }
    }
    return true;
}

// ---------------------------------------------------------------------------
// Nhánh 3 — ESP-DSP log-energy: 32 frame × 13 band × 1 channel
// Frame 512, Hann, FFT 512, 13 dải tuyến tính log-energy (không DCT)
// ---------------------------------------------------------------------------
static constexpr int N3_FRAMES  = 32;
static constexpr int N3_BANDS   = 13;
static constexpr int N3_FRAME   = 512;
static constexpr int N3_FFT     = 512;
static constexpr int N3_BINS_PER_BAND = N3_FFT / 2 / N3_BANDS; // 19 bin/band

static bool dsp_nhanh3(const int16_t* audio, float* out_features)
{
    static float hann3[N3_FRAME];
    static bool  hann3_ready = false;
    if (!hann3_ready) {
        dsps_wind_hann_f32(hann3, N3_FRAME);
        hann3_ready = true;
    }

    static float fft3[N3_FFT * 2];

    int max_val = 0;
    for (int i = 0; i < kWindowSize; ++i) max_val = std::max(max_val, abs((int)audio[i]));
    if (max_val < 100) return false;
    float inv_max = 1.0f / (float)max_val;

    // Lưu frame trước khi thêm extra dim (shape [32,13,1])
    for (int f = 0; f < N3_FRAMES; ++f) {
        int start = f * N3_FRAME;
        memset(fft3, 0, sizeof(fft3));
        for (int j = 0; j < N3_FRAME; ++j) {
            float s = (start + j < kWindowSize) ? audio[start + j] * inv_max : 0.0f;
            fft3[j * 2]     = s * hann3[j];
            fft3[j * 2 + 1] = 0.0f;
        }
        dsps_fft2r_fc32(fft3, N3_FFT);
        dsps_bit_rev_fc32(fft3, N3_FFT);

        for (int b = 0; b < N3_BANDS; ++b) {
            int bin_start = b * N3_BINS_PER_BAND;
            int bin_end   = (b + 1) * N3_BINS_PER_BAND;
            float energy = 0.0f;
            for (int k = bin_start; k < bin_end; ++k) {
                float re = fft3[k * 2], im = fft3[k * 2 + 1];
                energy += re * re + im * im;
            }
            // shape output = [32,13,1] → index f*13 + b
            out_features[f * N3_BANDS + b] = logf(energy / (N3_FFT * N3_FFT) + 1e-6f);
        }
    }
    return true;
}

// ---------------------------------------------------------------------------
// Chạy benchmark một nhánh: đo DSP + inference
// model_data   : con trỏ C array của model TFLite
// model_len    : kích thước model (bytes)
// arena_size   : kích thước tensor arena PSRAM cấp cho nhánh này
// feature_len  : số phần tử float của vector đặc trưng
// dsp_fn       : hàm trích xuất đặc trưng
// result       : đầu ra
// ---------------------------------------------------------------------------
typedef bool (*dsp_fn_t)(const int16_t*, float*);

static tflite::MicroMutableOpResolver<12>& get_shared_resolver()
{
    static tflite::MicroMutableOpResolver<12> resolver;
    static bool resolver_ready = false;
    if (!resolver_ready) {
        resolver.AddConv2D();
        resolver.AddMaxPool2D();
        resolver.AddFullyConnected();
        resolver.AddReshape();
        resolver.AddSoftmax();
        resolver.AddShape();
        resolver.AddStridedSlice();
        resolver.AddPack();
        resolver.AddExpandDims();
        resolver_ready = true;
    }
    return resolver;
}

static void quantize_features_to_int8(const float* features, int feature_len,
                                      TfLiteTensor* input_tensor)
{
    float scale      = input_tensor->params.scale;
    int   zero_point = input_tensor->params.zero_point;
    if (scale == 0.0f) scale = 0.1f;

    int limit = std::min(feature_len, (int)input_tensor->bytes);
    for (int i = 0; i < limit; ++i) {
        float q = roundf(features[i] / scale) + zero_point;
        q = std::max(-128.0f, std::min(127.0f, q));
        input_tensor->data.int8[i] = (int8_t)q;
    }
}

static void run_one_model(
    const char*             name,
    const unsigned char*    model_data,
    uint32_t                model_len,
    int                     arena_size,
    int                     feature_len,
    dsp_fn_t                dsp_fn,
    int                     num_runs,
    benchmark_model_result_t* result)
{
    result->name       = name;
    result->ok         = false;
    result->model_bytes = model_len;
    result->arena_used  = 0;
    result->dsp_us      = 0.0f;
    result->infer_us    = 0.0f;
    result->error[0]    = '\0';

    ESP_LOGI(TAG, "[%s] Allocating tensor arena %d KB in PSRAM...", name, arena_size / 1024);
    uint8_t* arena = (uint8_t*)heap_caps_malloc(arena_size, MALLOC_CAP_SPIRAM);
    if (!arena) {
        snprintf(result->error, sizeof(result->error), "PSRAM alloc failed (%d B)", arena_size);
        ESP_LOGE(TAG, "[%s] %s", name, result->error);
        return;
    }

    // Load model
    const tflite::Model* tfl_model = tflite::GetModel(model_data);
    if (!tfl_model || tfl_model->version() != TFLITE_SCHEMA_VERSION) {
        snprintf(result->error, sizeof(result->error), "GetModel failed or schema mismatch");
        heap_caps_free(arena);
        return;
    }

    // Interpreter dùng resolver chung
    tflite::MicroInterpreter interpreter(tfl_model, get_shared_resolver(), arena, arena_size);
    TfLiteStatus alloc_status = interpreter.AllocateTensors();
    if (alloc_status != kTfLiteOk) {
        snprintf(result->error, sizeof(result->error), "AllocateTensors failed");
        ESP_LOGE(TAG, "[%s] %s", name, result->error);
        heap_caps_free(arena);
        return;
    }

    // Lấy RAM thực tế đã cấp phát
    result->arena_used = (uint32_t)interpreter.arena_used_bytes();
    ESP_LOGI(TAG, "[%s] arena_used = %lu bytes, model = %lu bytes",
             name, (unsigned long)result->arena_used, (unsigned long)model_len);

    TfLiteTensor* input_tensor  = interpreter.input(0);

    // Tạo audio giả để đo
    static int16_t dummy_audio[kWindowSize];
    generate_dummy_audio(dummy_audio, kWindowSize);

    // Buffer đặc trưng
    float* features = (float*)heap_caps_malloc(feature_len * sizeof(float), MALLOC_CAP_SPIRAM);
    if (!features) {
        snprintf(result->error, sizeof(result->error), "feature buf alloc failed");
        heap_caps_free(arena);
        return;
    }

    // Đo DSP
    int64_t dsp_total = 0;
    int dsp_ok = 0;
    for (int r = 0; r < num_runs; ++r) {
        int64_t t0 = esp_timer_get_time();
        if (dsp_fn(dummy_audio, features)) {
            dsp_total += (esp_timer_get_time() - t0);
            ++dsp_ok;
        }
    }
    if (dsp_ok == 0) {
        snprintf(result->error, sizeof(result->error), "DSP returned false (silent signal?)");
        heap_caps_free(features);
        heap_caps_free(arena);
        return;
    }
    result->dsp_us = (float)dsp_total / dsp_ok;

    // Điền đặc trưng vào tensor input (quantize float → int8)
    quantize_features_to_int8(features, feature_len, input_tensor);

    // Đo Inference
    int64_t inf_total = 0;
    for (int r = 0; r < num_runs; ++r) {
        int64_t t1 = esp_timer_get_time();
        interpreter.Invoke();
        inf_total += (esp_timer_get_time() - t1);
    }
    result->infer_us = (float)inf_total / num_runs;

    ESP_LOGI(TAG, "[%s] DSP=%.1f µs, Inf=%.1f µs, arena_used=%lu B",
             name, result->dsp_us, result->infer_us,
             (unsigned long)result->arena_used);

    result->ok = true;
    heap_caps_free(features);
    heap_caps_free(arena);
}

// ---------------------------------------------------------------------------
// API công khai
// ---------------------------------------------------------------------------
void benchmark_ondevice_run(int num_runs, benchmark_result_t* out)
{
    // Dam bao ESP-DSP FFT tables da duoc khoi tao
    static bool fft_init_done = false;
    if (!fft_init_done) {
        dsps_fft2r_init_fc32(NULL, 1024);
        fft_init_done = true;
    }

    if (!out) return;
    out->num_runs = num_runs;

    // Nhánh 1: 40×20 MFCC (bài báo COMIA 2025) — Conv1D, kích thước lớn nhất
    run_one_model(
        "nhanh1_paper",
        g_nhanh1_paper_model, g_nhanh1_paper_model_len,
        64 * 1024,          // 64 KB arena trong PSRAM
        N1_FRAMES * N1_COEFS,
        dsp_nhanh1,
        num_runs,
        &out->models[0]);

    // Nhánh 2: 31×13 MFCC (Edge Impulse chuẩn) — Conv1D, nhỏ nhất
    run_one_model(
        "nhanh2_ei13",
        g_nhanh2_ei13_model, g_nhanh2_ei13_model_len,
        32 * 1024,          // 32 KB arena
        N2_FRAMES * N2_COEFS,
        dsp_nhanh2,
        num_runs,
        &out->models[1]);

    // Nhánh 3: 32×13×1 log-energy (ESP-DSP, pipeline hiện tại trên thiết bị) — Conv2D
    run_one_model(
        "nhanh3_esp_dsp",
        g_nhanh3_esp_dsp_model, g_nhanh3_esp_dsp_model_len,
        48 * 1024,          // 48 KB arena
        N3_FRAMES * N3_BANDS,
        dsp_nhanh3,
        num_runs,
        &out->models[2]);
}

int benchmark_ondevice_to_json(const benchmark_result_t* result,
                               char* buf, int buf_size)
{
    if (!result || !buf || buf_size < 32) return 0;

    int n = snprintf(buf, buf_size,
        "{\"num_runs\":%d,\"models\":[", result->num_runs);

    for (int i = 0; i < 3; ++i) {
        const benchmark_model_result_t* m = &result->models[i];
        if (m->ok) {
            n += snprintf(buf + n, buf_size - n,
                "%s{"
                "\"name\":\"%s\","
                "\"ok\":true,"
                "\"model_bytes\":%lu,"
                "\"arena_used_bytes\":%lu,"
                "\"dsp_ms\":%.3f,"
                "\"infer_ms\":%.3f,"
                "\"dsp_ms_note\":\"on-device ESP32-S3 @240MHz\","
                "\"infer_ms_note\":\"TFLM INT8 on-device\""
                "}",
                i > 0 ? "," : "",
                m->name,
                (unsigned long)m->model_bytes,
                (unsigned long)m->arena_used,
                m->dsp_us / 1000.0f,
                m->infer_us / 1000.0f);
        } else {
            n += snprintf(buf + n, buf_size - n,
                "%s{"
                "\"name\":\"%s\","
                "\"ok\":false,"
                "\"model_bytes\":%lu,"
                "\"error\":\"%s\""
                "}",
                i > 0 ? "," : "",
                m->name,
                (unsigned long)m->model_bytes,
                m->error);
        }
    }
    n += snprintf(buf + n, buf_size - n, "]}");
    return n;
}

// ---------------------------------------------------------------------------
// Phiên đo kiểm phân loại 900 mẫu thực tế (Persistent 20-MFCC TFLM session)
// ---------------------------------------------------------------------------
namespace {
    constexpr int kEvalArenaSize = 64 * 1024;
    constexpr int kEvalFeatureLen = N1_FRAMES * N1_COEFS;

    struct EvalKwsCtx {
        bool ready = false;
        uint8_t* arena = nullptr;
        float* features = nullptr;
        uint32_t arena_used = 0;
        alignas(tflite::MicroInterpreter) uint8_t interp_mem[sizeof(tflite::MicroInterpreter)];
        tflite::MicroInterpreter* interp = nullptr;
        TfLiteTensor* input = nullptr;
        TfLiteTensor* output = nullptr;
    };

    EvalKwsCtx s_eval;
    SemaphoreHandle_t s_eval_mutex = nullptr;

    void ensure_eval_mutex()
    {
        if (!s_eval_mutex) {
            s_eval_mutex = xSemaphoreCreateMutex();
        }
    }

    bool ensure_eval_init(char* err_buf, size_t err_len)
    {
        if (s_eval.ready) return true;

        dsps_fft2r_init_fc32(NULL, CONFIG_DSP_MAX_FFT_SIZE);

        s_eval.arena = (uint8_t*)heap_caps_malloc(kEvalArenaSize, MALLOC_CAP_SPIRAM);
        if (!s_eval.arena) {
            snprintf(err_buf, err_len, "PSRAM alloc failed for eval arena");
            return false;
        }
        s_eval.features = (float*)heap_caps_malloc(kEvalFeatureLen * sizeof(float), MALLOC_CAP_SPIRAM);
        if (!s_eval.features) {
            snprintf(err_buf, err_len, "PSRAM alloc failed for eval features");
            heap_caps_free(s_eval.arena);
            s_eval.arena = nullptr;
            return false;
        }

        const tflite::Model* tfl_model = tflite::GetModel(g_nhanh1_paper_model);
        if (!tfl_model || tfl_model->version() != TFLITE_SCHEMA_VERSION) {
            snprintf(err_buf, err_len, "GetModel failed or schema mismatch");
            heap_caps_free(s_eval.features); s_eval.features = nullptr;
            heap_caps_free(s_eval.arena);    s_eval.arena = nullptr;
            return false;
        }

        s_eval.interp = new (s_eval.interp_mem) tflite::MicroInterpreter(
            tfl_model, get_shared_resolver(), s_eval.arena, kEvalArenaSize);
        if (s_eval.interp->AllocateTensors() != kTfLiteOk) {
            snprintf(err_buf, err_len, "AllocateTensors failed");
            s_eval.interp->~MicroInterpreter();
            s_eval.interp = nullptr;
            heap_caps_free(s_eval.features); s_eval.features = nullptr;
            heap_caps_free(s_eval.arena);    s_eval.arena = nullptr;
            return false;
        }

        s_eval.arena_used = (uint32_t)s_eval.interp->arena_used_bytes();
        s_eval.input  = s_eval.interp->input(0);
        s_eval.output = s_eval.interp->output(0);
        s_eval.ready = true;
        ESP_LOGI(TAG, "[EVAL_KWS] Persistent session ready: model=%lu B, arena_used=%lu B",
                 (unsigned long)g_nhanh1_paper_model_len, (unsigned long)s_eval.arena_used);
        return true;
    }
}

bool eval_kws_run_sample(const int16_t* audio, int num_samples,
                         eval_kws_sample_result_t* out)
{
    if (!out) return false;
    memset(out, 0, sizeof(*out));
    out->model_bytes = g_nhanh1_paper_model_len;

    if (!audio || num_samples != kWindowSize) {
        snprintf(out->error, sizeof(out->error), "Invalid audio length (need %d)", kWindowSize);
        return false;
    }

    ensure_eval_mutex();
    if (s_eval_mutex && xSemaphoreTake(s_eval_mutex, pdMS_TO_TICKS(5000)) != pdTRUE) {
        snprintf(out->error, sizeof(out->error), "Eval mutex timeout");
        return false;
    }

    if (!ensure_eval_init(out->error, sizeof(out->error))) {
        if (s_eval_mutex) xSemaphoreGive(s_eval_mutex);
        return false;
    }

    out->arena_used_bytes = s_eval.arena_used;

    // Pha 1: DSP 20 MFCC qua ESP-DSP (bỏ qua VAD gate để đo trọn bộ 900 mẫu)
    int64_t t0 = esp_timer_get_time();
    bool dsp_ok = dsp_nhanh1_ex(audio, s_eval.features, false);
    out->dsp_us = esp_timer_get_time() - t0;
    if (!dsp_ok) {
        snprintf(out->error, sizeof(out->error), "DSP extraction failed");
        if (s_eval_mutex) xSemaphoreGive(s_eval_mutex);
        return false;
    }

    memcpy(out->feat_first20, s_eval.features, 20 * sizeof(float));

    // Pha 2: Lượng tử đầu vào + Suy luận TFLM INT8
    quantize_features_to_int8(s_eval.features, kEvalFeatureLen, s_eval.input);
    int64_t t1 = esp_timer_get_time();
    TfLiteStatus st = s_eval.interp->Invoke();
    out->infer_us = esp_timer_get_time() - t1;

    if (st != kTfLiteOk) {
        snprintf(out->error, sizeof(out->error), "TFLM Invoke failed");
        if (s_eval_mutex) xSemaphoreGive(s_eval_mutex);
        return false;
    }

    float out_scale = s_eval.output->params.scale;
    int   out_zp    = s_eval.output->params.zero_point;
    if (out_scale == 0.0f) out_scale = 1.0f / 255.0f;

    int best_idx = 0;
    float best_p = -1e9f;
    for (int c = 0; c < 6; ++c) {
        int8_t raw = s_eval.output->data.int8[c];
        out->int8_raw[c] = raw;
        float p = (float)((int)raw - out_zp) * out_scale;
        out->probs[c] = p;
        if (p > best_p) {
            best_p = p;
            best_idx = c;
        }
    }
    out->pred_class = best_idx;
    out->ok = true;

    if (s_eval_mutex) xSemaphoreGive(s_eval_mutex);
    return true;
}

void eval_kws_reset(void)
{
    ensure_eval_mutex();
    if (s_eval_mutex) xSemaphoreTake(s_eval_mutex, pdMS_TO_TICKS(5000));
    if (s_eval.ready) {
        if (s_eval.interp) {
            s_eval.interp->~MicroInterpreter();
            s_eval.interp = nullptr;
        }
        if (s_eval.features) { heap_caps_free(s_eval.features); s_eval.features = nullptr; }
        if (s_eval.arena)    { heap_caps_free(s_eval.arena);    s_eval.arena = nullptr; }
        s_eval.input = nullptr;
        s_eval.output = nullptr;
        s_eval.arena_used = 0;
        s_eval.ready = false;
        ESP_LOGI(TAG, "[EVAL_KWS] Persistent session freed");
    }
    if (s_eval_mutex) xSemaphoreGive(s_eval_mutex);
}
