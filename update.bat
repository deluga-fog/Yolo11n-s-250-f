@echo off
chcp 65001 >nul
setlocal
set WORK=E:\yolo
cd /d %WORK% 2>nul || (mkdir %WORK% && cd /d %WORK%)

echo ======================================================================
echo    ОБНОВЛЕНИЕ ВСЕХ СКРИПТОВ И БАТНИКОВ С GITHUB (YOLO11)
echo ======================================================================
echo.

echo Скачивание свежей версии из репозитория...
curl -L -o update_bundle.zip "https://github.com/deluga-fog/Yolo11n-s-250-f/archive/refs/heads/arena/c5727afa-yolo11n-s-250-f.zip" || (
    echo [ОШИБКА] Не удалось скачать обновление. Проверь интернет.
    pause
    exit /b 1
)

echo Распаковка...
tar -xf update_bundle.zip || (
    echo [ОШИБКА] Ошибка распаковки архива.
    pause
    exit /b 1
)

echo Копирование обновлённых файлов...
copy /y Yolo11n-s-250-f-arena-c5727afa-yolo11n-s-250-f\*.py . >nul
copy /y Yolo11n-s-250-f-arena-c5727afa-yolo11n-s-250-f\*.bat . >nul
copy /y Yolo11n-s-250-f-arena-c5727afa-yolo11n-s-250-f\*.txt . >nul 2>nul

echo Очистка временных файлов...
del update_bundle.zip 2>nul
rmdir /s /q Yolo11n-s-250-f-arena-c5727afa-yolo11n-s-250-f 2>nul

echo.
echo ======================================================================
echo [УСПЕШНО] Все файлы и батники обновлены до последней версии!
echo ======================================================================
pause
