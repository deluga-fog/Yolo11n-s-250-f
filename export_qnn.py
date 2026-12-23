#!/usr/bin/env python3
"""Экспорт обученной YOLO11 в формат Qualcomm QNN (Snapdragon 8 Elite / HTP v81)
с автоматическим понижением IR version до 13 для совместимости с ONNX Runtime Android.

Запуск:
  python export_qnn.py
  python export_qnn.py --model runs/detect/runs/cs_v2_yolo11s_960/weights/best.pt
"""
import argparse
import shutil
import sys
from pathlib import Path
from ultralytics import YOLO
import onnx


def find_latest_model() -> Path:
    if Path("last_run.txt").exists():
        p = Path(Path("last_run.txt").read_text(encoding="utf-8").strip())
        if p.exists():
            return p
    candidates = list(Path("runs").glob("**/weights/best.pt"))
    if candidates:
        candidates.sort(key=lambda x: x.stat().st_mtime, reverse=True)
        return candidates[0]
    return Path("best.pt")


def export_qnn(model_pt: Path, data_yaml: Path, imgsz: int = 960, htp_gen: str = "81") -> Path:
    if not model_pt.exists():
        print(f"[ОШИБКА] Файл модели {model_pt} не найден!")
        sys.exit(1)

    print("=" * 75)
    print(f" ЭКСПОРТ В QUALCOMM QNN ДЛЯ SNAPDRAGON 8 ELITE (HTP v{htp_gen})")
    print(f" Модель: {model_pt}")
    print(f" Разрешение: {imgsz}x{imgsz}")
    print("=" * 75)

    model = YOLO(str(model_pt))

    print("\n[1/3] Компиляция QNN через Ultralytics...")
    qnn_kwargs = {
        "format": "qnn",
        "name": htp_gen,
        "imgsz": imgsz,
    }
    if data_yaml.exists():
        qnn_kwargs["data"] = str(data_yaml)
        qnn_kwargs["split"] = "train"

    exported_file = model.export(**qnn_kwargs)
    qnn_path = Path(exported_file)
    print(f"  [+] QNN файл создан: {qnn_path} ({qnn_path.stat().st_size / (1024*1024):.2f} МБ)")

    print("\n[2/3] Фиксация IR version 13 и очистка preflight метаданных...")
    m = onnx.load(str(qnn_path))
    old_ir = m.ir_version
    m.ir_version = 13
    orig_props = len(m.metadata_props)
    to_remove = [i for i, p in enumerate(m.metadata_props) if "compatibility" in p.key.lower()]
    for i in reversed(to_remove):
        del m.metadata_props[i]
    removed = len(to_remove)
    onnx.save(m, str(qnn_path))
    print(f"  [+] Заголовок обновлен: IR {old_ir} -> IR 13")
    print(f"  [+] Удалены preflight метки несовместимости (удалено записей: {removed})")

    print("\n[3/3] Копирование готовой модели в папку exports...")
    exports_dir = Path("exports")
    exports_dir.mkdir(exist_ok=True)
    final_dest = exports_dir / "best_qnn.onnx"
    shutil.copy2(qnn_path, final_dest)

    print("\n" + "=" * 75)
    print(" ГОТОВО К УСТАНОВКЕ НА ТЕЛЕФОН!")
    print(f" Файл: {final_dest.resolve()}")
    print("=" * 75)
    return final_dest


def main():
    p = argparse.ArgumentParser(description="Экспорт YOLO11 в QNN (HTP v81) IR 13")
    p.add_argument("--model", type=str, default="", help="Путь к best.pt")
    p.add_argument("--data", type=str, default="dataset_v2/data.yaml", help="Путь к data.yaml для калибровки")
    p.add_argument("--imgsz", type=int, default=960, help="Разрешение картинки")
    p.add_argument("--htp", type=str, default="81", help="Поколение HTP (79 для Snapdragon 8 Elite SM8750 8 Elite)")
    args = p.parse_args()

    model_path = Path(args.model) if args.model else find_latest_model()
    data_path = Path(args.data)
    export_qnn(model_path, data_path, args.imgsz, args.htp)


if __name__ == "__main__":
    main()
