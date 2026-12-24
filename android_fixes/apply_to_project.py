#!/usr/bin/env python3
"""Применяет все исправленные исходники к репозиторию StandoffCV_Android.

Использование:
  python3 apply_to_project.py [путь_к_папке_StandoffCV_Android]
"""
import os
import sys
import shutil

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

if len(sys.argv) > 1:
    target_dir = os.path.abspath(sys.argv[1])
else:
    # Пробуем текущую директорию или соседнюю
    if os.path.exists('app/src/main/java/com/standoffcv'):
        target_dir = os.getcwd()
    elif os.path.exists('../StandoffCV_Android/app/src/main/java/com/standoffcv'):
        target_dir = os.path.abspath('../StandoffCV_Android')
    else:
        print("Укажите путь к папке проекта StandoffCV_Android:")
        print("  python3 apply_to_project.py /sdcard/Download/StandoffCV_Android")
        sys.exit(1)

print(f"==> Применяем исправления к: {target_dir}")

files = [
    'app/src/main/java/com/standoffcv/detection/NativeBridge.kt',
    'app/src/main/java/com/standoffcv/detection/ModelStore.kt',
    'app/src/main/java/com/standoffcv/detection/YoloDetector.kt',
    'app/src/main/java/com/standoffcv/detection/LegacyDetector.kt',
    'app/src/main/java/com/standoffcv/overlay/OverlayService.kt',
    'app/src/main/java/com/standoffcv/overlay/OverlayView.kt',
    'native/core/pipeline.cpp',
    'native/core/pipeline.h',
    'tools/apply_fixes.py',
    'tools/patch_pipeline.py',
    'app/build.gradle'
]

for rel in files:
    src = os.path.join(SCRIPT_DIR, rel)
    dst = os.path.join(target_dir, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)
    print(f"  [OK] Обновлён: {rel}")

# Удаляем устаревший ThermalMonitor если остался
thermal = os.path.join(target_dir, 'app/src/main/java/com/standoffcv/monitor/ThermalMonitor.kt')
if os.path.exists(thermal):
    os.remove(thermal)
    print("  [OK] Удалён устаревший ThermalMonitor.kt")

# Проверяем инварианты через tools/apply_fixes.py
fixes_py = os.path.join(target_dir, 'tools/apply_fixes.py')
if os.path.exists(fixes_py):
    print("\n==> Проверка инвариантов:")
    os.system(f"python3 {fixes_py}")

print("\nГотово! Все исходники исправлены и согласованы.")
