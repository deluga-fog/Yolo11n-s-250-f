@echo off
set WORK=E:\yolo
cd /d %WORK% 2>nul || (mkdir %WORK% && cd /d %WORK%)
python export_qnn.py --imgsz 960 --htp 81
pause
