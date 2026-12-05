#!/usr/bin/env python3
"""Сборка датасета из папки clean_photos (разметка LabelMe .json рядом с фото).

Что делает:
  - находит все фото; старые кадры (video_1_Record_2026-06-15_*) -> весь train
  - новые фото -> train, кроме последних VAL_COUNT по имени -> val (честная проверка на новых сценах)
  - конвертит LabelMe-разметку (.json) в YOLO .txt (id x_center y_center w h, нормированные)
  - если .json нет, но есть YOLO .txt рядом - берёт его
  - фото без разметки НЕ попадают в датасет (перечисляются в отчёте)
  - пишет data.yaml и печатает статистику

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

IMG_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
NAMES = ["Terrorist", "Counter-Terrorist", "Terrorist Head", "Counter-Terrorist Head"]
OLD_PREFIX = "video_1_Record_2026-06-15"  # кадры из исходного видео


def norm(s):
    return str(s).lower().replace(" ", "").replace("-", "").replace("_", "")


NAME2ID = {norm(n): i for i, n in enumerate(NAMES)}
unknown = Counter()


def clamp(v):
    return min(max(v, 0.0), 1.0)


def json_to_yolo(jp):
    """LabelMe json -> список YOLO-строк. None = битый/неполный json."""
    try:
        d = json.loads(jp.read_text(encoding="utf-8", errors="replace"))
    except Exception:
        return None
    W, H = d.get("imageWidth"), d.get("imageHeight")
    if not W or not H:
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
    """Готовый YOLO .txt -> валидированные строки (None если файла нет)."""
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
old = [p for p in imgs if p.name.startswith(OLD_PREFIX)]
new = sorted((p for p in imgs if not p.name.startswith(OLD_PREFIX)), key=lambda p: p.name)
print(f"Всего фото: {len(imgs)} | старых: {len(old)} | новых: {len(new)}")

val_new = new[-VAL_COUNT:] if len(new) > VAL_COUNT else new[len(new) * 4 // 5:]
val_stems = {p.stem for p in val_new}
print(f"В val отложено {len(val_new)} новых фото (последние по имени)")

stats = {s: [0, Counter()] for s in ("train", "val")}
nolabel, background, badjson = [], [], []


def emit(img, split):
    d = OUT / "images" / split
    d.mkdir(parents=True, exist_ok=True)
    name = img.name
    if (d / name).exists():
        name = f"{img.parent.name}_{img.name}"
    shutil.copy2(img, d / name)

    lines = json_to_yolo(img.with_suffix(".json"))
    if lines is None:
        if img.with_suffix(".json").exists():
            badjson.append(img.with_suffix(".json").name)
        lines = txt_to_yolo(img.with_suffix(".txt"))
    if lines is None:
        nolabel.append(img.name)
        lines = []
    elif not lines and img.with_suffix(".json").exists():
        background.append(img.name)

    for ln in lines:
        stats[split][1][int(ln.split()[0])] += 1
    ld = OUT / "labels" / split
    ld.mkdir(parents=True, exist_ok=True)
    (ld / (Path(name).stem + ".txt")).write_text(
        "\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    stats[split][0] += 1


for img in old:
    emit(img, "train")
for img in new:
    emit(img, "val" if img.stem in val_stems else "train")

(OUT / "data.yaml").write_text(
    "path: .\ntrain: images/train\nval: images/val\n\nnames:\n"
    + "".join(f"  {i}: {n}\n" for i, n in enumerate(NAMES)), encoding="utf-8")

print("\n===== ИТОГ =====")
for s in ("train", "val"):
    n, c = stats[s]
    print(f"{s}: {n} изображений, {sum(c.values())} аннотаций")
    for i in range(len(NAMES)):
        print(f"  {NAMES[i]:22s} {c.get(i, 0)}")
print(f"\nФон (разметка есть, объектов нет): {len(background)}")
print(f"БЕЗ разметки (НЕ попали в датасет): {len(nolabel)}")
if nolabel:
    print("  первые:", *nolabel[:10])
if badjson:
    print(f"(!) битые json: {len(badjson)} -> {badjson[:5]}")
if unknown:
    print(f"(!) НЕИЗВЕСТНЫЕ имена классов: {dict(unknown)}")
print("Готово ->", OUT)
