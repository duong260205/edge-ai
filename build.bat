@echo off
rem Build helper cho du an edge-ai - uu tien ESP-IDF v5.5 (tuong thich tot nhat voi esp-dl va esp-tflite-micro)
set "MSYSTEM="

if exist "C:\Espressif\frameworks\esp-idf-v5.5.4\export.bat" (
    call "C:\Espressif\frameworks\esp-idf-v5.5.4\export.bat" >nul 2>&1
    goto :RUN
)

if exist "C:\esp\v6.1\esp-idf\export.bat" (
    call "C:\esp\v6.1\esp-idf\export.bat" >nul 2>&1
    goto :RUN
)

:RUN
cd /d "%~dp0"
idf.py %*
