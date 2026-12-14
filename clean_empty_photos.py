#!/usr/bin/env python3
"""Очистка и умный прогон датасета clean_photos от пустых фонов.

Режимы работы:
  1. Сортировка по существующей разметке:
     Находит фото БЕЗ разметки (или где 0 рамок) и перемещает их в папку _empty_photos.
  2. ИИ-прогон свежей моделью (YOLO11s на 960px):
     Прогоняет все фото через новую обученную модель:
     - Если враги/головы найдены: создает/обновляет разметку LabelMe .json
     - Если кадр пустой (стена, пол, небо): перемещает в _empty_photos.

Запуск:
  python clean_empty_photos.py
  python clean_empty_photos.py --dir "C:\\Users\\Timur\\Desktop\\clean_photos" --ai
"""
import argparse
import json
import shutil
import sys
from pathlib import Path
from PIL import Image

try:
    from ultralytics import YOLO
    HAS_YOLO = True
except ImportError:
    HAS_YOLO = False


IMG_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
CLASS_NAMES = [
    "Terrorist",
    "Counter-Terrorist",
    "Terrorist Head",
    "Counter-Terrorist Head",
]


def get_default_photos_dir() -> Path:
    candidates = [
        Path(r"C:\Users\Timur\Desktop\clean_photos"),
        Path.home() / "Desktop" / "clean_photos",
        Path("clean_photos"),
    ]
    for c in candidates:
        if c.exists() and c.is_dir():
            return c
    return Path.home() / "Desktop" / "clean_photos"


def find_latest_best_model():
    if Path("last_run.txt").exists():
        p = Path(Path("last_run.txt").read_text(encoding="utf-8").strip())
        if p.exists():
            return p
    candidates = list(Path("runs").rglob("best.pt"))
    if candidates:
        candidates.sort(key=lambda x: x.stat().st_mtime, reverse=True)
        return candidates[0]
    return None


def count_labels_in_json(json_path: Path) -> int:
    try:
        data = json.loads(json_path.read_text(encoding="utf-8", errors="replace"))
        shapes = data.get("shapes", [])
        return len(shapes)
    except Exception:
        return 0


def create_labelme_json(out_path: Path, img_filename: str, img_w: int, img_h: int, boxes):
    shapes = []
    for box in boxes:
        cls_id = int(box.cls[0])
        cls_name = CLASS_NAMES[cls_id] if cls_id < len(CLASS_NAMES) else f"class_{cls_id}"
        x1, y1, x2, y2 = box.xyxy[0].tolist()
        shapes.append({
            "label": cls_name,
            "points": [[round(x1, 1), round(y1, 1)], [round(x2, 1), round(y2, 1)]],
            "group_id": None,
            "shape_type": "rectangle",
            "flags": {}
        })

    data = {
        "version": "5.0.1",
        "flags": {},
        "shapes": shapes,
        "imagePath": img_filename,
        "imageData": None,
        "imageHeight": img_h,
        "imageWidth": img_w,
    }
    out_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def mode_filter_by_annotations(photos_dir: Path, keep_bg_count: int = 30):
    print("\n" + "=" * 70)
    print(" [РЕЖИМ 1] СОРТИРОВКА ПО СУЩЕСТВУЮЩЕЙ РАЗМЕТКЕ (.json)")
    print(f" Папка: {photos_dir}")
    print("=" * 70)

    empty_dir = photos_dir / "_empty_photos"
    empty_dir.mkdir(exist_ok=True)

    img_files = sorted([p for p in photos_dir.iterdir() if p.suffix.lower() in IMG_EXTS])
    print(f"Всего изображений в папке: {len(img_files)}")

    with_labels = []
    without_labels = []

    for img_p in img_files:
        json_p = img_p.with_suffix(".json")
        if json_p.exists():
            cnt = count_labels_in_json(json_p)
            if cnt > 0:
                with_labels.append(img_p)
            else:
                without_labels.append(img_p)
        else:
            without_labels.append(img_p)

    print(f"  * Фото с разметкой (есть цели): {len(with_labels)}")
    print(f"  * Пустых фото (нет целей / нет .json): {len(without_labels)}")

    if not without_labels:
        print("\nПустых фото не обнаружено! Все фото уже размечены.")
        return

    # Оставляем несколько фото как полезный фоновый шум для YOLO
    to_keep_as_bg = without_labels[:keep_bg_count]
    to_move = without_labels[keep_bg_count:]

    print(f"\nДействие:")
    print(f"  - Оставляем в датасете полезный фон: {len(to_keep_as_bg)} фото (для снижения ложных сработок)")
    print(f"  - Перемещаем пустые фото в '{empty_dir.name}': {len(to_move)} фото")

    for p in to_move:
        dest_img = empty_dir / p.name
        shutil.move(str(p), str(dest_img))
        json_p = p.with_suffix(".json")
        if json_p.exists():
            shutil.move(str(json_p), str(empty_dir / json_p.name))

    print(f"\n[ГОТОВО] Перемещено {len(to_move)} пустых файлов в папку {empty_dir}.")
    print(f"В рабочей папке осталось {len(with_labels) + len(to_keep_as_bg)} отборных фото!")


def mode_ai_filter(photos_dir: Path, model_path: Path, imgsz: int = 960, conf: float = 0.35, keep_bg_count: int = 30):
    if not HAS_YOLO:
        sys.exit("Ошибка: ultralytics не установлен!")

    print("\n" + "=" * 70)
    print(" [РЕЖИМ 2] УМНЫЙ ИИ-ПРОГОН СВЕЖЕЙ МОДЕЛЬЮ (YOLO11s)")
    print(f" Папка:   {photos_dir}")
    print(f" Модель:  {model_path}")
    print(f" Разрешение: {imgsz}x{imgsz} | Порог уверенности: {conf}")
    print("=" * 70)

    empty_dir = photos_dir / "_empty_photos"
    empty_dir.mkdir(exist_ok=True)

    img_files = sorted([p for p in photos_dir.iterdir() if p.suffix.lower() in IMG_EXTS])
    print(f"Загрузка модели {model_path.name}...")
    model = YOLO(str(model_path))

    detected_images = []
    empty_images = []

    print(f"\nЗапуск сканирования {len(img_files)} фото на видеокарте...")
    for idx, img_p in enumerate(img_files, 1):
        try:
            with Image.open(img_p) as im:
                w, h = im.size
        except Exception:
            continue

        results = model.predict(str(img_p), imgsz=imgsz, conf=conf, verbose=False)
        boxes = results[0].boxes

        if boxes is not None and len(boxes) > 0:
            detected_images.append(img_p)
            json_p = img_p.with_suffix(".json")
            create_labelme_json(json_p, img_p.name, w, h, boxes)
        else:
            empty_images.append(img_p)

        if idx % 50 == 0 or idx == len(img_files):
            print(f"  Обработано: {idx}/{len(img_files)} (С целями: {len(detected_images)}, Пустых: {len(empty_images)})")

    print("\n" + "=" * 70)
    print(" РЕЗУЛЬТАТЫ ИИ-СКАНИРОВАНИЯ:")
    print(f"  * Фото с обнаруженными целями: {len(detected_images)} (разметка .json создана/обновлена)")
    print(f"  * Пустых фоновых фото:         {len(empty_images)}")
    print("=" * 70)

    # Оставляем немного полезного фона
    to_keep_bg = empty_images[:keep_bg_count]
    to_move = empty_images[keep_bg_count:]

    for p in to_move:
        shutil.move(str(p), str(empty_dir / p.name))
        json_p = p.with_suffix(".json")
        if json_p.exists():
            shutil.move(str(json_p), str(empty_dir / json_p.name))

    print(f"\n[ГОТОВО] {len(to_move)} пустых фото отсеяны в папку {empty_dir.name}.")
    print(f"В папке clean_photos теперь ровно {len(detected_images) + len(to_keep_bg)} чистых кадров с готовой разметкой!")


def main():
    p = argparse.ArgumentParser(description="Очистка датасета от пустых кадров")
    p.add_argument("--dir", help="путь к папке clean_photos")
    p.add_argument("--ai", action="store_true", help="использовать модель для сканирования и авторазметки")
    p.add_argument("--model", help="путь к best.pt")
    p.add_argument("--imgsz", type=int, default=960)
    p.add_argument("--conf", type=float, default=0.35)
    p.add_argument("--bg", type=int, default=30, help="сколько пустых фото оставить как полезный фон (по умолчанию 30)")
    args = p.parse_args()

    photos_dir = Path(args.dir) if args.dir else get_default_photos_dir()
    if not photos_dir.exists():
        sys.exit(f"Ошибка: папка {photos_dir} не найдена! Укажи путь: --dir <путь>")

    if args.ai:
        model_p = Path(args.model) if args.model else find_latest_best_model()
        if not model_p or not model_p.exists():
            sys.exit("Ошибка: не найдена модель для ИИ-прогона! Сначала дождись завершения обучения.")
        mode_ai_filter(photos_dir, model_p, args.imgsz, args.conf, args.bg)
    else:
        mode_filter_by_annotations(photos_dir, args.bg)


if __name__ == "__main__":
    main()
