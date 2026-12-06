#!/usr/bin/env python3
"""Экспорт best.pt в TFLite int8 + ONNX."""
import argparse
from pathlib import Path
from ultralytics import YOLO


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True, help="runs/.../weights/best.pt")
    p.add_argument("--data", default="dataset_v2/data.yaml")
    p.add_argument("--imgsz", type=int, default=960)
    args = p.parse_args()

    model = YOLO(args.model)

    print("\n[1/2] Экспорт ONNX...")
    try:
        onnx_path = model.export(format="onnx", imgsz=args.imgsz, opset=18)
        print("  [+] ONNX сохранён:", onnx_path)
    except Exception as e:
        print("  [-] Ошибка при экспорте ONNX:", e)

    print("\n[2/2] Экспорт TFLite...")
    try:
        tflite_path = model.export(format="tflite", int8=True, data=args.data, imgsz=args.imgsz)
        print("  [+] Экспортировано:", tflite_path)
        print("\n=== Валидация int8 ===")
        YOLO(str(tflite_path)).val(data=args.data)
    except AssertionError as e:
        print(f"\n[i] На Windows Google LiteRT не поддерживает экспорт в TFLite ({e}).")
        print("    -> Скинь этот best.pt агенту в чат Arena, и он сконвертирует его в TFLite на Linux!")
    except Exception as e:
        print(f"\n[i] TFLite пропущен на Windows: {e}")


if __name__ == "__main__":
    main()
