@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

title Экспорт модели в ONNX для X-AnyLabeling и ПК

set WORK=E:\yolo
cd /d %WORK% 2>nul || (mkdir %WORK% && cd /d %WORK%)

echo ======================================================================
echo    ЭКСПОРТ СВЕЖЕЙ МОДЕЛИ В ONNX ДЛЯ X-ANYLABELING И ПК (imgsz=960)
echo ======================================================================
echo.

set "MODEL_PATH=E:\yolo\runs\detect\runs\cs_v2_yolo11s_960-2\weights\best.pt"
if not exist "%MODEL_PATH%" (
    if exist last_run.txt (
        set /p MODEL_PATH=<last_run.txt
    )
)

echo Файл модели: %MODEL_PATH%
echo.

python -c "from ultralytics import YOLO; model = YOLO(r'%MODEL_PATH%'); onnx_path = model.export(format='onnx', imgsz=960, opset=18); print('\n[УСПЕШНО] ONNX файл готов:', onnx_path)"

echo.
echo ======================================================================
echo Готово! Теперь этот .onnx можно закидывать в X-AnyLabeling.
echo ======================================================================
pause
