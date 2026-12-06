@echo off
chcp 65001 >nul
setlocal
set WORK=E:\yolo
cd /d %WORK% 2>nul || (mkdir %WORK% && cd /d %WORK%)

echo ======================================================================
echo    РЕАЛ-ТАЙМ ЗАХВАТ ОКНА CPH2747 (STANDOFF 2) С МОДЕЛЬЮ YOLO11s
echo ======================================================================
echo.

echo Проверка библиотеки быстрого захвата экрана (mss)...
python -c "import mss" 2>nul || (
    echo Установка mss для высокого FPS...
    python -m pip install mss
)

echo.
echo Запуск отслеживания окна CPH2747...
echo.
echo Управление в окне:
echo   W          - Переключить: Окно CPH2747 / Центр экрана / Весь экран
echo   S          - Вкл/Выкл АВТО-СНИМКИ (сохранение в clean_photos в 2354x1080)
echo   ПРОБЕЛ     - Ручной снимок текущего кадра
echo   + / -      - Изменить порог уверенности (Confidence)
echo   Q или Esc  - Выход
echo.

python live_screen_detect.py --window CPH2747 --imgsz 960 --res 2354x1080

pause
