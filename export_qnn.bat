@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

title Экспорт модели в Qualcomm QNN IR-13 (Snapdragon 8 Elite)

set WORK=E:\yolo
cd /d %WORK% 2>nul || (mkdir %WORK% && cd /d %WORK%)

echo ======================================================================
echo   ЭКСПОРТ В QUALCOMM QNN (SNAPDRAGON 8 ELITE, HTP v81, IR 13)
echo ======================================================================
echo.

python export_qnn.py --imgsz 960 --htp 81

echo.
echo ======================================================================
echo Готовый файл лежит в: E:\yolo\exports\best_qnn.onnx
echo Теперь его можно копировать на телефон в StandoffCV!
echo ======================================================================
pause
