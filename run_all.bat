@echo off
setlocal
set WORK=E:\yolo
cd /d %WORK% 2>nul || (mkdir %WORK% && cd /d %WORK%)

REM keep pip cache and temp off C:
if not exist %WORK%\temp mkdir %WORK%\temp
set TEMP=%WORK%\temp
set TMP=%WORK%\temp
set PIP_CACHE_DIR=%WORK%\pip-cache

echo [1/6] Downloading scripts...
curl -L -o repo.zip "https://github.com/deluga-fog/Yolo11n-s-250-f/archive/refs/heads/arena/c5727afa-yolo11n-s-250-f.zip" || goto fail
tar -xf repo.zip || goto fail
if not exist repo ren "Yolo11n-s-250-f-arena-c5727afa-yolo11n-s-250-f" repo
copy /y repo\*.py . >nul || goto fail
copy /y repo\requirements.txt . >nul || goto fail

echo [2/6] Creating venv on E:...
python --version >nul 2>&1 || (echo Python not found in PATH & goto fail)
if not exist venv python -m venv venv || goto fail
set PY=%WORK%\venv\Scripts\python.exe

echo [3/6] Installing packages + torch CUDA (download ~3 GB)...
"%PY%" -m pip install -r requirements.txt || goto fail
"%PY%" -m pip install torch==2.14.1 torchvision --index-url https://download.pytorch.org/whl/cu126 || goto fail
"%PY%" -c "import torch; print('CUDA:', torch.cuda.is_available(), torch.__version__)" || goto fail

echo [4/6] Building dataset...
"%PY%" prepare_dataset.py "C:\Users\Timur\Desktop\clean_photos" dataset_v2 35 || goto fail

echo [5/6] Training...
"%PY%" train.py --data dataset_v2/data.yaml || goto fail

echo [6/6] Exporting int8...
"%PY%" export_int8.py --model runs/cs_v2/weights/best.pt --data dataset_v2/data.yaml || goto fail

echo DONE. Model: %WORK%\runs\cs_v2\weights
goto end
:fail
echo FAILED - see errors above
:end
pause
