#!/usr/bin/env python3
"""Сборка датасета из папки clean_photos (разметка LabelMe .json).

Что делает:
  - разметку ищет так: .json рядом с фото -> любой .json с тем же именем внутри SRC -> YOLO .txt рядом
  - фото БЕЗ разметки пропускает (перечисляет в отчёте)
  - старые кадры (video_1_Record_2026-06-15_*) -> train
  - новые размеченные -> train, последние VAL_COUNT -> val
  - если новых размеченных нет: val = 20% старых (метрики завышены, но пайплайн работает)
  - пишет data.yaml с абсолютным путём, печатает статистику

Запуск:
  python prepare_dataset.py "C:\\Users\\Timur\\Desktop\\clean_photos" dataset_v2 35
"""
import json
import shutil
import sys
from collections import Counter
from pathlib import Path

SRC = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else None
OUT = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else Path("dataset_v2").resolve()
VAL_COUNT = int(sys.argv[3]) if len(sys.argv) > 3 else 35
if SRC is None or not SRC.is_dir():
    sys.exit('Укажи папку с фото: python prepare_dataset.py "C:\\...\\clean_photos" dataset_v2 35')
if OUT == SRC or OUT in SRC.parents or SRC in OUT.parents:
    sys.exit("Ошибка: OUT не должен совпадать с SRC или вкладываться в неё")

# автоочистка результата прошлого запуска (только если это похоже на наш датасет)
if OUT.exists() and ((OUT / "images").exists() or (OUT / "data.yaml").exists()):
    print("очищаю старый", OUT)
    shutil.rmtree(OUT)

IMG_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
NAMES = ["Terrorist", "Counter-Terrorist", "Terrorist Head", "Counter-Terrorist Head"]
OLD_PREFIX = "video_1_Record_2026-06-15"  # кадры из исходного видео

badjson = []


def norm(s):
    return str(s).lower().replace(" ", "").replace("-", "").replace("_", "")


NAME2ID = {norm(n): i for i, n in enumerate(NAMES)}
unknown = Counter()


def clamp(v):
    return min(max(v, 0.0), 1.0)


def json_to_yolo(jp):
    """LabelMe json -> список YOLO-строк. None = битый json."""
    try:
        d = json.loads(jp.read_text(encoding="utf-8", errors="replace"))
    except Exception:
        badjson.append(jp.name)
        return None
    W, H = d.get("imageWidth"), d.get("imageHeight")
    if not W or not H:
        badjson.append(jp.name)
        return None
    out = []
    for sh in d.get("shapes", []):
        lbl = norm(sh.get("label", ""))
        if lbl not in NAME2ID:
            unknown[sh.get("label", "?")] += 1
            continue
        pts = sh.get("points", [])
        if len(pts) < 2:
            continue
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        x1, x2, y1, y2 = min(xs), max(xs), min(ys), max(ys)
        w, h = (x2 - x1) / W, (y2 - y1) / H
        if w <= 0 or h <= 0:
            continue
        xc, yc = clamp((x1 + x2) / 2 / W), clamp((y1 + y2) / 2 / H)
        out.append(f"{NAME2ID[lbl]} {xc:.6f} {yc:.6f} {min(w, 1):.6f} {min(h, 1):.6f}")
    return out


def txt_to_yolo(tp):
    if not tp.exists():
        return None
    out = []
    for ln in tp.read_text(encoding="utf-8", errors="replace").splitlines():
        p = ln.split()
        if len(p) != 5:
            continue
        try:
            cid, w, h = int(p[0]), float(p[3]), float(p[4])
        except ValueError:
            continue
        if cid in range(len(NAMES)) and 0 < w <= 1.02 and 0 < h <= 1.02:
            out.append(f"{cid} {p[1]} {p[2]} {p[3]} {p[4]}")
    return out


imgs = [p for p in SRC.rglob("*")
        if p.suffix.lower() in IMG_EXT and OUT not in p.resolve().parents]

# индекс всех json по имени файла (на случай, если разметка не рядом с фото)
json_index = {}
for jp in SRC.rglob("*.json"):
    if OUT not in jp.resolve().parents:
        json_index.setdefault(jp.stem, jp)


def get_lines(img):
    sib = img.with_suffix(".json")
    jp = sib if sib.exists() else json_index.get(img.stem)
    if jp is not None:
        lines = json_to_yolo(jp)
        if lines is not None:
            return lines
    return txt_to_yolo(img.with_suffix(".txt"))


labeled_old, labeled_new, unlabeled = [], [], []
for img in imgs:
    lines = get_lines(img)
    if lines is None:
        unlabeled.append(img.name)
    elif img.name.startswith(OLD_PREFIX):
        labeled_old.append((img, lines))
    else:
        labeled_new.append((img, lines))

labeled_old.sort(key=lambda t: t[0].name)
labeled_new.sort(key=lambda t: t[0].name)
print(f"Всего фото: {len(imgs)} | старых размеченных: {len(labeled_old)} "
      f"| новых размеченных: {len(labeled_new)} | без разметки: {len(unlabeled)}")

if labeled_new:
    val_items = labeled_new[-VAL_COUNT:] if len(labeled_new) > VAL_COUNT \
        else labeled_new[len(labeled_new) * 4 // 5:]
else:
    n = max(5, len(labeled_old) // 5)
    val_items = labeled_old[-n:]
    print("(!) новых размеченных нет - val собран из старых кадров того же видео, "
          "метрики будут завышены. Доразметь новые фото и пересобери!")

val_ids = {id(t) for t in val_items}
train_items = [t for t in (labeled_old + labeled_new) if id(t) not in val_ids]
print(f"Разметка: train = {len(train_items)} фото, val = {len(val_items)} фото")

for s in ("train", "val"):
    (OUT / "images" / s).mkdir(parents=True, exist_ok=True)
    (OUT / "labels" / s).mkdir(parents=True, exist_ok=True)

stats = {s: Counter() for s in ("train", "val")}


def emit(img, lines, split):
    d = OUT / "images" / split
    name = img.name
    if (d / name).exists():
        name = f"{img.parent.name}_{img.name}"
    shutil.copy2(img, d / name)
    for ln in lines:
        stats[split][int(ln.split()[0])] += 1
    (OUT / "labels" / split / (Path(name).stem + ".txt")).write_text(
        "\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


for img, lines in train_items:
    emit(img, lines, "train")
for img, lines in val_items:
    emit(img, lines, "val")

(OUT / "data.yaml").write_text(
    f"path: {OUT.as_posix()}\ntrain: images/train\nval: images/val\n\nnames:\n"
    + "".join(f"  {i}: {n}\n" for i, n in enumerate(NAMES)), encoding="utf-8")

print("\n===== ИТОГ =====")
for s, items in (("train", train_items), ("val", val_items)):
    c = stats[s]
    print(f"{s}: {len(items)} изображений, {sum(c.values())} аннотаций")
    for i in range(len(NAMES)):
        print(f"  {NAMES[i]:22s} {c.get(i, 0)}")
n_background = sum(1 for _, l in train_items + val_items if not l)
print(f"\nФон (разметка есть, объектов нет): {n_background}")
print(f"БЕЗ разметки (пропущены): {len(unlabeled)}")
if unlabeled:
    print("  первые:", *unlabeled[:5])
if badjson:
    print(f"(!) битые json: {len(badjson)} -> {badjson[:5]}")
if unknown:
    print(f"(!) НЕИЗВЕСТНЫЕ имена классов: {dict(unknown)}")
print("Готово ->", OUT)
