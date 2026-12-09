idf_component_register(
    SRCS 
        "main.cpp" 
        "face_recognition.cpp"
        "audio_capture.cpp" 
        "voice_auth.cpp"
        "model_data.cc"              # Model voice auth chính (nhị phân 2 lớp)
        "model_nhanh1_paper.cc"      # Model đối chứng COMIA 2025: 20 MFCC bài báo
        "model_nhanh2_ei13.cc"       # Model đối chứng: 13 MFCC Edge Impulse
        "model_nhanh3_esp_dsp.cc"    # Model đối chứng: 13 log-energy ESP-DSP
        "benchmark_ondevice.cpp"     # Benchmark đo hiệu năng 3 nhánh trên chip
        "http_handlers.cpp"
        "led_control.cpp"
        "servo_control.cpp"
    INCLUDE_DIRS "." 
    REQUIRES 
        esp_psram 
        esp_wifi 
        esp_event 
        nvs_flash 
        esp_http_server 
        esp_http_client 
        esp32-camera 
        led_strip 
        driver 
        esp_timer 
        spiffs 
        esp-tls 
        mbedtls 
        esp-tflite-micro   # Thêm cho nhận diện giọng nói TFLite
        esp-dsp            # Thêm thư viện DSP để tính toán MFCC/FFT
)

# Disable format warnings for ESP-DL compatibility
target_compile_options(${COMPONENT_LIB} PRIVATE -Wno-format)