#!/usr/bin/env python3
"""Обучение YOLO11n на собранном датасете + валидация.

Старт с предобученных весов COCO (yolo11n.pt) - это НЕ дообучение старой модели,
а новая модель; transfer learning на сотнях фото даёт в разы лучший результат,
чем обучение со случайных весов.

Запуск:
  python train.py --data dataset_v2/data.yaml
  python train.py --data dataset_v2/data.yaml --model yolo11s.pt --name cs_v2_s
"""
import argparse
from pathlib import Path

from ultralytics import YOLO


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--data", default="dataset_v2/data.yaml", help="data.yaml из prepare_dataset.py")
    p.add_argument("--model", default="yolo11n.pt", help="стартовые веса: yolo11n.pt (телефон) или yolo11s.pt")
    p.add_argument("--name", default="cs_v2", help="имя прогона")
    p.add_argument("--epochs", type=int, default=150)
    p.add_argument("--imgsz", type=int, default=640)
    p.add_argument("--patience", type=int, default=30, help="early stopping")
    args = p.parse_args()

    model = YOLO(args.model)
    model.train(
        data=args.data,
        imgsz=args.imgsz,
        epochs=args.epochs,
        patience=args.patience,
        batch=-1,          # автоподбор под видеокарту
        cos_lr=True,
        close_mosaic=10,   # без мозаики на последних 10 эпохах
        project="runs",
        name=args.name,
    )

    best = Path(model.trainer.save_dir) / "weights" / "best.pt"
    Path("last_run.txt").write_text(str(best), encoding="utf-8")
    print("\n=== Валидация best.pt (float32) ===")
    YOLO(str(best)).val(data=args.data)
    print(f"\nГотово. Веса: {best}")
    print(f"Следующий шаг: python export_int8.py --model \"{best}\" --data {args.data}")


if __name__ == "__main__":
    main()
