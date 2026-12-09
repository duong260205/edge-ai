@echo off
rem Kich hoat moi truong ESP-IDF cho du an edge-ai
set "MSYSTEM="

if exist "C:\Espressif\frameworks\esp-idf-v5.5.4\export.bat" (
    call "C:\Espressif\frameworks\esp-idf-v5.5.4\export.bat"
    goto :READY
)

if exist "C:\esp\v6.1\esp-idf\export.bat" (
    call "C:\esp\v6.1\esp-idf\export.bat"
    goto :READY
)

:READY
cd /d "%~dp0"
echo ============================================
echo   Moi truong ESP-IDF cho edge-ai san sang!
echo   Build:    idf.py build
echo   Flash:    idf.py -p COM5 flash
echo   Monitor:  idf.py -p COM5 monitor
echo ============================================
cmd /k
