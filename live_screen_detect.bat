@echo off
chcp 65001 >nul
setlocal
set WORK=E:\yolo
cd /d %WORK% 2>nul || (mkdir %WORK% && cd /d %WORK%)

echo ======================================================================
echo    ПРЯМОЙ АППАРАТНЫЙ ЗАХВАТ ОКНА CPH2747 (STANDOFF 2) С YOLO11s
echo ======================================================================
echo.

echo [1/2] Проверка сверхбыстрого движка захвата BetterCam (DirectX GPU)...
python -c "import bettercam" 2>nul || (
    echo Установка BetterCam (аппаратный захват DirectX до 240 FPS)...
    python -m pip install bettercam
)

echo [2/2] Проверка MSS...
python -c "import mss" 2>nul || (
    python -m pip install mss
)

echo.
echo ======================================================================
echo Запуск прямого захвата окна CPH2747 (OnePlus)...
echo ======================================================================
echo   * Захватывается ТОЛЬКО игра Standoff 2 (без рабочего стола и зеркал)
echo   * Движок: BetterCam (DirectX GPU) / MSS
echo.
echo Горячие клавиши в окне:
echo   [W]       - Переключить: Окно CPH2747 / Весь экран / Центр прицела
echo   [S]       - Вкл/Выкл АВТО-СНИМКИ (сразу в clean_photos в 2354x1080)
echo   [Пробел]  - Ручной снимок кадра
echo   [+ / -]   - Подкрутить уверенность (Confidence)
echo   [Q / Esc] - Выход
echo ======================================================================
echo.

python live_screen_detect.py --window CPH2747 --imgsz 960 --res 2354x1080

pause
