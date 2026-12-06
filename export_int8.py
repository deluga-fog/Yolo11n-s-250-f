#!/usr/bin/env python3
"""Экспорт best.pt в TFLite int8 + контроль просадки качества + полный int8 под Hexagon NPU.

Шаги:
  1. Ultralytics-экспорт: int8 с калибровкой на train-датасете (вход/выход float32).
  2. Валидация int8-модели - сравнить mAP с float32 (просадка > 1-2% = повод разбираться).
  3. Если установлен tensorflow - доконвертация в ПОЛНЫЙ int8 (int8-вход),
     который нужен Hexagon NPU (OnePlus 15, Snapdragon 8 Elite Gen 5).
     Альтернатива без tensorflow: Qualcomm AI Hub (pip install qai-hub).

Запуск:
  python export_int8.py --model runs/.../weights/best.pt --data dataset_v2/data.yaml
"""
import argparse
from pathlib import Path

from ultralytics import YOLO


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True, help="runs/.../weights/best.pt")
    p.add_argument("--data", default="dataset_v2/data.yaml")
    p.add_argument("--imgsz", type=int, default=640)
    args = p.parse_args()

    model = YOLO(args.model)
    tflite_path = model.export(format="tflite", int8=True, data=args.data, imgsz=args.imgsz)
    print("Экспортировано:", tflite_path)

    print("\n=== Валидация int8 (сравни mAP50-95 с float32-версией) ===")
    YOLO(str(tflite_path)).val(data=args.data)

    # --- полный int8 (int8-вход) для Hexagon NPU ---
    try:
        import numpy as np
        import tensorflow as tf
        from PIL import Image
        from ultralytics.utils import yaml_load
    except ImportError as e:
        print(f"\nПолный int8 пропущен (нет пакета: {e.name}).")
        print("Варианты: pip install tensorflow  ИЛИ  Qualcomm AI Hub (рекомендуется для Snapdragon).")
        return

    weights = Path(args.model).parent
    saved_model = weights / (Path(args.model).stem + "_saved_model")
    if not saved_model.is_dir():
        print(f"\nНе найден {saved_model} - полный int8 пропущен.")
        return

    cfg = yaml_load(args.data)
    root = Path(cfg.get("path", "."))
    if not root.is_absolute():
        root = (Path(args.data).parent / root).resolve()
    train_dir = root / cfg["train"]
    cal_imgs = sorted(p for p in train_dir.rglob("*")
                      if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"})[:200]
    print(f"\nКалибровка полного int8 на {len(cal_imgs)} изображениях...")

    def representative_dataset():
        for ip in cal_imgs:
            im = Image.open(ip).convert("RGB").resize((args.imgsz, args.imgsz))
            arr = np.asarray(im, dtype=np.float32) / 255.0
            yield [arr[None]]

    conv = tf.lite.TFLiteConverter.from_saved_model(str(saved_model))
    conv.optimizations = [tf.lite.Optimize.DEFAULT]
    conv.representative_dataset = representative_dataset
    conv.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
    conv.inference_input_type = tf.int8      # <- вход int8: дружит с Hexagon NPU
    conv.inference_output_type = tf.float32  # выход float: проще decode+NMS в приложении
    anchors = (args.imgsz // 8) ** 2 + (args.imgsz // 16) ** 2 + (args.imgsz // 32) ** 2
    print("Полный int8 сохранён:", full_path)
    print(f"Выход модели 1x8x{anchors} (для imgsz={args.imgsz}) БЕЗ NMS: transpose -> порог по confidence -> NMS в приложении.")


if __name__ == "__main__":
    main()
