@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

title Переобучение YOLO11s на новых фото и экспорт QNN (Snapdragon 8 Elite)

set WORK=E:\yolo
cd /d %WORK% 2>nul || (mkdir %WORK% && cd /d %WORK%)

echo ======================================================================
echo    ПЕРЕОБУЧЕНИЕ YOLO11s НА НОВОМ ДАТАСЕТЕ И ЭКСПОРТ QNN IR-13
echo ======================================================================
echo.

echo [1/4] Проверка датасета и конвертация LabelMe JSON в YOLO...
if exist "C:\Users\Timur\Desktop\clean_photos" (
    python prepare_dataset.py "C:\Users\Timur\Desktop\clean_photos" dataset_v2 35 || goto fail
) else (
    echo [!] Папка C:\Users\Timur\Desktop\clean_photos не найдена!
    pause
    exit /b 1
)

echo.
echo [2/4] Запуск чистового обучения YOLO11s (960px, RAM cache, 4 ядра i7)...
python train.py --data dataset_v2/data.yaml --model s --imgsz 960 --batch 4 --epochs 60 --cache ram --workers 4 || goto fail

echo.
echo [3/4] Экспорт в Qualcomm QNN (Snapdragon 8 Elite, HTP v81, IR 13)...
python export_qnn.py --imgsz 960 --htp 81 || goto fail

echo.
echo [4/4] Экспорт стандартного ONNX для ПК и X-AnyLabeling...
python -c "from ultralytics import YOLO; from pathlib import Path; p = Path('last_run.txt').read_text(encoding='utf-8').strip(); m = YOLO(p); onnx_p = m.export(format='onnx', imgsz=960, opset=18); print('ПК ONNX готов:', onnx_p)" 2>nul

echo.
echo ======================================================================
echo [УСПЕШНО] Модель переобучена и готова!
echo.
echo Файл для телефона (StandoffCV):
echo   E:\yolo\exports\best_qnn.onnx  (Формат QNN HTP v81, IR 13)
echo.
echo Скопируй best_qnn.onnx на телефон в:
echo   /data/user/0/com.standoffcv/cache/models/best_qnn.onnx
echo ======================================================================
pause
exit /b 0

:fail
echo.
echo ======================================================================
echo [ОШИБКА] Процесс прерван. Проверь вывод выше.
echo ======================================================================
pause
exit /b 1
