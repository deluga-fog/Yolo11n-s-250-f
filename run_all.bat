@echo off
setlocal
set PY=D:\AI\python\python.exe
if not exist "%PY%" set PY=python
cd /d "%USERPROFILE%\Desktop"

echo [1/5] Downloading scripts...
curl -L -o yolo_repo.zip "https://github.com/deluga-fog/Yolo11n-s-250-f/archive/refs/heads/arena/c5727afa-yolo11n-s-250-f.zip" || goto fail
tar -xf yolo_repo.zip || goto fail
if not exist yolo ren "Yolo11n-s-250-f-arena-c5727afa-yolo11n-s-250-f" yolo
cd yolo || goto fail

echo [2/5] Installing packages...
"%PY%" -m pip install -r requirements.txt || goto fail

echo [3/5] Building dataset...
"%PY%" prepare_dataset.py "C:\Users\Timur\Desktop\clean_photos" dataset_v2 35 || goto fail

echo [4/5] Training, 10-30 min...
"%PY%" train.py --data dataset_v2/data.yaml || goto fail

echo [5/5] Exporting int8...
"%PY%" export_int8.py --model runs/cs_v2/weights/best.pt --data dataset_v2/data.yaml || goto fail

echo DONE. Model: %CD%\runs\cs_v2\weights
goto end
:fail
echo FAILED - see errors above
:end
pause
