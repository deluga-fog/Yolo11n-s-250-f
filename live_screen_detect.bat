@echo off
chcp 65001 >nul
setlocal
set WORK=E:\yolo
cd /d %WORK% 2>nul || (mkdir %WORK% && cd /d %WORK%)

echo ======================================================================
echo    РЕАЛ-ТАЙМ ЗАХВАТ И ДЕТЕКЦИЯ ЭКРАНА С МОДЕЛЬЮ YOLO11
echo ======================================================================
echo.

echo Проверка библиотеки быстрого захвата экрана (mss)...
python -c "import mss" 2>nul || (
    echo Установка mss для высокого FPS...
    python -m pip install mss
)

echo.
echo Запуск детекции экрана в реальном времени...
echo.
echo Управление в окне:
echo   Q или Esc  - Выход
echo   C          - Переключить: Центр экрана (вокруг прицела) / Весь экран
echo   + / -      - Изменить порог уверенности (Confidence)
echo.

python live_screen_detect.py --imgsz 960

pause
