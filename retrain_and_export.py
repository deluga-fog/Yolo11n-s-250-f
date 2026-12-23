#!/usr/bin/env python3
"""Полный автоматический пайплайн:
1. Сборка датасета из C:\\Users\\Timur\\Desktop\\clean_photos
2. Чистовое обучение YOLO11s (960px, RAM cache, 4 воркера под i7)
3. Экспорт в Qualcomm QNN (Snapdragon 8 Elite / HTP v81) с фиксом IR version 13
4. Экспорт стандартного ONNX для ПК и X-AnyLabeling
"""
import sys
import subprocess
from pathlib import Path

WORK = Path("E:/yolo")
PHOTOS_DIR = Path("C:/Users/Timur/Desktop/clean_photos")
DATASET_DIR = Path("dataset_v2")
PYTHON_EXE = sys.executable


def run_step(title: str, cmd: list) -> bool:
    print("\n" + "=" * 75)
    print(f" {title}")
    print("=" * 75)
    print("Команда:", " ".join(str(c) for c in cmd))
    res = subprocess.run(cmd)
    if res.returncode != 0:
        print(f"\n[ОШИБКА] Шаг завершился с кодом: {res.returncode}")
        return False
    return True


def main():
    print("======================================================================")
    print("   ПЕРЕОБУЧЕНИЕ YOLO11s НА НОВОМ ДАТАСЕТЕ И ЭКСПОРТ QNN IR-13")
    print("======================================================================")

    # 1. Проверка папки с фото
    if not PHOTOS_DIR.exists():
        print(f"\n[ОШИБКА] Папка с фото не найдена: {PHOTOS_DIR}")
        print("Проверь, что фото лежат в C:\\Users\\Timur\\Desktop\\clean_photos")
        input("\nНажми Enter для выхода...")
        sys.exit(1)

    # 2. Подготовка датасета
    step1_ok = run_step(
        "[1/4] Подготовка датасета (LabelMe JSON -> YOLO txt)...",
        [PYTHON_EXE, "prepare_dataset.py", str(PHOTOS_DIR), str(DATASET_DIR), "35"]
    )
    if not step1_ok:
        input("\nНажми Enter для выхода...")
        sys.exit(1)

    # 3. Обучение YOLO11s
    step2_ok = run_step(
        "[2/4] Обучение YOLO11s (960px, RAM cache, 4 ядра i7)...",
        [
            PYTHON_EXE, "train.py",
            "--data", f"{DATASET_DIR}/data.yaml",
            "--model", "s",
            "--imgsz", "960",
            "--batch", "4",
            "--epochs", "60",
            "--cache", "ram",
            "--workers", "4"
        ]
    )
    if not step2_ok:
        input("\nНажми Enter для выхода...")
        sys.exit(1)

    # 4. Экспорт QNN IR 13
    step3_ok = run_step(
        "[3/4] Экспорт в Qualcomm QNN (Snapdragon 8 Elite, HTP v81, IR 13)...",
        [PYTHON_EXE, "export_qnn.py", "--imgsz", "960", "--htp", "81"]
    )
    if not step3_ok:
        input("\nНажми Enter для выхода...")
        sys.exit(1)

    # 5. Экспорт ПК ONNX
    print("\n" + "=" * 75)
    print(" [4/4] Экспорт стандартного ONNX для ПК и X-AnyLabeling...")
    print("=" * 75)
    try:
        from ultralytics import YOLO
        last_run = Path("last_run.txt")
        if last_run.exists():
            pt_path = last_run.read_text(encoding="utf-8").strip()
            if Path(pt_path).exists():
                m = YOLO(pt_path)
                m.export(format="onnx", imgsz=960, opset=18)
                print("[+] ONNX для ПК успешно обновлен.")
    except Exception as e:
        print(f"[i] Предупреждение по экспорту ПК ONNX: {e}")

    # Итог
    export_qnn_path = Path("exports/best_qnn.onnx").resolve()
    print("\n" + "=" * 75)
    print(" [УСПЕШНО] МОДЕЛЬ ПОЛНОСТЬЮ ПЕРЕОБУЧЕНА И ГОТОВА!")
    print("=" * 75)
    print(f"\nФайл для телефона (StandoffCV):\n  {export_qnn_path}")
    print("\nСкопируй этот файл на телефон в:")
    print("  /data/user/0/com.standoffcv/cache/models/best_qnn.onnx")
    print("======================================================================\n")
    input("Нажми Enter для завершения...")


if __name__ == "__main__":
    main()
