@echo off
chcp 65001 >nul
setlocal
set WORK=E:\yolo
cd /d %WORK% 2>nul || (mkdir %WORK% && cd /d %WORK%)

title CS Detection Live - CPH2747 (YOLO11s)

echo ======================================================================
echo    ПРЯМОЙ ЗАХВАТ ОКНА CPH2747 (STANDOFF 2) С МОДЕЛЬЮ YOLO11s
echo ======================================================================
echo.

python -c "import mss" 2>nul || (
    echo Установка MSS...
    python -m pip install mss
)

echo Запуск детектора окна CPH2747...
echo.
echo Управление в окне:
echo   [W]       - Сменить режим (Окно CPH2747 / Весь экран / Центр)
echo   [S]       - Вкл/Выкл АВТО-СНИМКИ (сразу в clean_photos в 2354x1080)
echo   [Пробел]  - Ручной снимок кадра
echo   [+ / -]   - Изменить порог уверенности (Confidence)
echo   [Q / Esc] - Выход
echo ======================================================================
echo.

python live_screen_detect.py --window CPH2747 --imgsz 960 --res 2354x1080

if errorlevel 1 (
    echo.
    echo ======================================================================
    echo Программа завершилась с ошибкой. Смотри текст выше!
    echo ======================================================================
)

pause
