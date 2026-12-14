@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion
set WORK=E:\yolo
cd /d %WORK% 2>nul || (mkdir %WORK% && cd /d %WORK%)

if not exist %WORK%\temp mkdir %WORK%\temp
set TEMP=%WORK%\temp
set TMP=%WORK%\temp
set PIP_CACHE_DIR=%WORK%\pip-cache
set PY=python
set IMGSZ=960

echo ======================================================================
echo    YOLO11 CS PIPELINE: ОБУЧЕНИЕ И ЭКСПОРТ (n / s / m, imgsz=%IMGSZ%)
echo ======================================================================
echo.

echo [1/5] Обновление скриптов из GitHub...
if exist repo rmdir /s /q repo
if exist "Yolo11n-s-250-f-arena-c5727afa-yolo11n-s-250-f" rmdir /s /q "Yolo11n-s-250-f-arena-c5727afa-yolo11n-s-250-f"
curl -L -o repo.zip "https://github.com/deluga-fog/Yolo11n-s-250-f/archive/refs/heads/arena/c5727afa-yolo11n-s-250-f.zip" || goto fail
tar -xf repo.zip || goto fail
ren "Yolo11n-s-250-f-arena-c5727afa-yolo11n-s-250-f" repo || goto fail
copy /y repo\*.py . >nul || goto fail
copy /y repo\*.bat . >nul || goto fail
copy /y repo\requirements.txt . >nul || goto fail

echo.
echo [2/5] Проверка библиотек и видеокарты (CUDA)...
%PY% -m pip install -r requirements.txt || goto fail
%PY% -c "import torch; print('CUDA доступна:', torch.cuda.is_available(), '| Устройство:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU', '| PyTorch:', torch.__version__)" || goto fail

echo.
echo [3/5] Подготовка датасета (LabelMe JSON -> YOLO txt)...
if exist "C:\Users\Timur\Desktop\clean_photos" (
    %PY% prepare_dataset.py "C:\Users\Timur\Desktop\clean_photos" dataset_v2 35 || goto fail
) else (
    if not exist dataset_v2\data.yaml (
        echo [!] Папка C:\Users\Timur\Desktop\clean_photos не найдена!
        echo Укажи путь к папке с фото и json вручную:
        set /p USER_PHOTOS="Путь к фото: "
        %PY% prepare_dataset.py "!USER_PHOTOS!" dataset_v2 35 || goto fail
    ) else (
        echo Используется ранее созданный датасет dataset_v2
    )
)

echo.
echo ======================================================================
echo                ВЫБЕРИТЕ МОДЕЛЬ ДЛЯ ОБУЧЕНИЯ (960x960)
echo ======================================================================
echo   [1] YOLO11s (Small, 9.4M)  - ЗОЛОТАЯ СЕРЕДИНА (отлично видит головы)
echo   [2] YOLO11n (Nano, 2.6M)   - УЛЬТРАЛЕГКАЯ (150+ FPS на телефоне)
echo   [3] YOLO11m (Medium, 20M)  - МАКСИМАЛЬНАЯ ТОЧНОСТЬ (тяжелее)
echo   [4] ОБУЧИТЬ ВСЕ ТРИ (n -> s -> m) по очереди
echo ======================================================================
set /p M_CHOICE="Твой выбор (1-4, по умолчанию 1): "

if "%M_CHOICE%"=="2" (
    set "TARGET_MODEL=n"
) else if "%M_CHOICE%"=="3" (
    set "TARGET_MODEL=m"
) else if "%M_CHOICE%"=="4" (
    set "TARGET_MODEL=all"
) else (
    set "TARGET_MODEL=s"
)

echo.
echo [4/5] Запуск обучения (модель: %TARGET_MODEL%, imgsz=%IMGSZ%)...
%PY% train.py --data dataset_v2/data.yaml --model %TARGET_MODEL% --imgsz %IMGSZ% || goto fail

echo.
echo [5/5] Полный экспорт (Float32 TFLite, INT8 TFLite, ONNX, AnyLabeling config)...
%PY% export_all.py --all --data dataset_v2/data.yaml --imgsz %IMGSZ% || goto fail

echo.
echo ======================================================================
echo                    ОБУЧЕНИЕ И ЭКСПОРТ ЗАВЕРШЕНЫ!
echo Все готовые модели лежат в папке: %WORK%\exports\
echo ======================================================================
goto end

:fail
echo.
echo ======================================================================
echo [ОШИБКА] Процесс прерван. Проверь ошибки выше.
echo ======================================================================
:end
pause
