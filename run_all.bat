@echo off
setlocal
set WORK=E:\yolo
cd /d %WORK% 2>nul || (mkdir %WORK% && cd /d %WORK%)

if not exist %WORK%\temp mkdir %WORK%\temp
set TEMP=%WORK%\temp
set TMP=%WORK%\temp
set PIP_CACHE_DIR=%WORK%\pip-cache
set PY=python
set IMGSZ=960

echo [1/5] Downloading scripts...
if exist repo rmdir /s /q repo
if exist "Yolo11n-s-250-f-arena-c5727afa-yolo11n-s-250-f" rmdir /s /q "Yolo11n-s-250-f-arena-c5727afa-yolo11n-s-250-f"
curl -L -o repo.zip "https://github.com/deluga-fog/Yolo11n-s-250-f/archive/refs/heads/arena/c5727afa-yolo11n-s-250-f.zip" || goto fail
tar -xf repo.zip || goto fail
ren "Yolo11n-s-250-f-arena-c5727afa-yolo11n-s-250-f" repo || goto fail
copy /y repo\*.py . >nul || goto fail
copy /y repo\requirements.txt . >nul || goto fail

echo [2/5] Checking packages and CUDA...
%PY% -m pip install -r requirements.txt || goto fail
%PY% -c "import torch; print('CUDA:', torch.cuda.is_available(), torch.__version__)" || goto fail

echo [3/5] Building dataset...
%PY% prepare_dataset.py "C:\Users\Timur\Desktop\clean_photos" dataset_v2 35 || goto fail

echo [4/5] Training (imgsz=%IMGSZ%)...
%PY% train.py --data dataset_v2/data.yaml --imgsz %IMGSZ% || goto fail

echo [5/5] Exporting int8 (imgsz=%IMGSZ%)...
set /p BEST=<last_run.txt
%PY% export_int8.py --model "%BEST%" --data dataset_v2/data.yaml --imgsz %IMGSZ% || goto fail

echo DONE. Model: %BEST%
goto end
:fail
echo FAILED - see errors above
:end
pause
