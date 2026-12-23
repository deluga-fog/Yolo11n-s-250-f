#!/usr/bin/env python3
"""Обучение YOLO11 (n, s, m) на собранном датасете + валидация.

Поддерживает модели:
  - yolo11n (Nano, 2.6M)   - ультралёгкая, 150+ FPS на Snapdragon 8 Elite
  - yolo11s (Small, 9.4M)  - золотая середина точности и скорости (рекомендуется!)
  - yolo11m (Medium, 20M)  - максимальная точность на дальних дистанциях
  - all / n,s,m           - обучить все по очереди

Запуск:
  python train.py --model s --imgsz 960
  python train.py --model all --imgsz 960
  python train.py --model yolo11s.pt --batch 8 --epochs 150 --imgsz 960
"""
import argparse
import sys
from pathlib import Path
from ultralytics import YOLO


MODEL_MAP = {
    "n": "yolo11n.pt",
    "nano": "yolo11n.pt",
    "yolo11n": "yolo11n.pt",
    "yolo11n.pt": "yolo11n.pt",

    "s": "yolo11s.pt",
    "small": "yolo11s.pt",
    "yolo11s": "yolo11s.pt",
    "yolo11s.pt": "yolo11s.pt",

    "m": "yolo11m.pt",
    "medium": "yolo11m.pt",
    "yolo11m": "yolo11m.pt",
    "yolo11m.pt": "yolo11m.pt",
}

# Рекомендованные безопасные батчи для GTX 1660 Ti (6 GB VRAM) при imgsz=960 в FP32 (AMP отключен)
DEFAULT_BATCH_960 = {
    "yolo11n.pt": 8,
    "yolo11s.pt": 4,
    "yolo11m.pt": 2,
}


def parse_model_list(model_arg: str):
    arg = model_arg.strip().lower()
    if arg in ("all", "n,s,m", "n,s", "s,m"):
        if arg == "n,s":
            return ["yolo11n.pt", "yolo11s.pt"]
        if arg == "s,m":
            return ["yolo11s.pt", "yolo11m.pt"]
        return ["yolo11n.pt", "yolo11s.pt", "yolo11m.pt"]

    tokens = [t.strip() for t in arg.split(",") if t.strip()]
    resolved = []
    for t in tokens:
        if t in MODEL_MAP:
            resolved.append(MODEL_MAP[t])
        elif t.endswith(".pt") or Path(t).exists():
            resolved.append(t)
        else:
            print(f"Предупреждение: неизвестная модель '{t}', пробуем загрузить как есть.")
            resolved.append(t)
    return resolved


def train_single_model(model_path: str, data: str, imgsz: int, epochs: int,
                       patience: int, batch: int, name_prefix: str,
                       multi_scale: bool = False, cache: str = "ram",
                       workers: int = 4) -> Path:
    base_name = Path(model_path).stem
    run_name = f"{name_prefix}_{base_name}_{imgsz}"

    # Если batch не задан вручную (-1), выбираем безопасный дефолт под 1660 Ti (6GB)
    if batch == -1:
        if imgsz >= 800:
            actual_batch = DEFAULT_BATCH_960.get(model_path, 8)
            # При multi_scale размер кадра может вырастать до 1.5x (до 1440px), уменьшаем батч
            if multi_scale:
                actual_batch = max(2, actual_batch // 2)
        else:
            actual_batch = 16
    else:
        actual_batch = batch

    print("\n" + "=" * 70)
    print(f" НАЧАЛО ОБУЧЕНИЯ: {base_name.upper()} (imgsz={imgsz}, batch={actual_batch}, epochs={epochs}, multi_scale={multi_scale})")
    print("=" * 70)

    model = YOLO(model_path)
    model.train(
        data=data,
        imgsz=imgsz,
        epochs=epochs,
        patience=patience,
        batch=actual_batch,
        multi_scale=multi_scale,
        cos_lr=True,
        close_mosaic=10,
        cache=cache,
        workers=workers,
        project="runs",
        name=run_name,
    )

    best = Path(model.trainer.save_dir) / "weights" / "best.pt"
    print(f"\n=== Валидация лучшей модели: {best} ===")
    metrics = YOLO(str(best)).val(data=data, imgsz=imgsz)

    print(f"\n[ГОТОВО] Модель: {base_name}")
    print(f"Веса сохранены: {best}")
    return best


def main():
    p = argparse.ArgumentParser(description="Обучение YOLO11 n, s, m на датасете")
    p.add_argument("--data", default="dataset_v2/data.yaml", help="путь к data.yaml")
    p.add_argument("--model", default="s", help="n, s, m, all или имя файла весов")
    p.add_argument("--imgsz", type=int, default=960, help="разрешение картинки (по умолчанию 960)")
    p.add_argument("--batch", type=int, default=-1, help="размер батча (-1 = автоподбор под 1660 Ti)")
    p.add_argument("--epochs", type=int, default=150, help="максимум эпох")
    p.add_argument("--patience", type=int, default=30, help="early stopping (эпох без улучшений)")
    p.add_argument("--multi_scale", action="store_true", help="мультимасштабное обучение (+/- 50% размера)")
    p.add_argument("--name", default="cs_v2", help="префикс имени прогона")
    p.add_argument("--cache", default="ram", help="кэширование датасета в ОЗУ: ram, disk, false")
    p.add_argument("--workers", type=int, default=4, help="число воркеров DataLoader (по умолчанию 4 под ядра i7)")
    args = p.parse_args()

    models_to_train = parse_model_list(args.model)
    print(f"Список моделей для обучения: {', '.join(models_to_train)}")
    print(f"Разрешение входного изображения (imgsz): {args.imgsz}")
    print(f"Multi-scale: {args.multi_scale}")
    print(f"Кэш в ОЗУ: {args.cache} | Воркеры: {args.workers}")

    trained_bests = []
    for m in models_to_train:
        best_path = train_single_model(
            model_path=m,
            data=args.data,
            imgsz=args.imgsz,
            epochs=args.epochs,
            patience=args.patience,
            batch=args.batch,
            name_prefix=args.name,
            multi_scale=args.multi_scale,
            cache=args.cache,
            workers=args.workers,
        )
        trained_bests.append(best_path)

    # Сохраняем пути к лучшим моделям в файл
    if trained_bests:
        Path("last_run.txt").write_text(str(trained_bests[-1]), encoding="utf-8")
        all_runs_text = "\n".join(str(p) for p in trained_bests)
        Path("last_runs.txt").write_text(all_runs_text, encoding="utf-8")

        print("\n" + "=" * 70)
        print(" ВСЕ МОДЕЛИ УСПЕШНО ОБУЧЕНЫ!")
        print("=" * 70)
        for b in trained_bests:
            print(f"  * {b}")
        print("\nСледующий шаг: запуск экспорта (export_all.py)")


if __name__ == "__main__":
    main()
