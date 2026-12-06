#!/usr/bin/env python3
"""Интерактивная проверка и удаление пустых фото с помощью свежей модели YOLO11s.

Что делает:
  1. Свежая модель (YOLO11s на 960px) сканирует все фото в clean_photos.
  2. Находит все подозрительные кадры, где сетка НЕ нашла ни одного врага/головы.
  3. Создает наглядную HTML-галерею (empty_photos_gallery.html).
  4. Запускает интерактивное окно проверки:
     - [D] или [Delete]  -> УДАЛИТЬ это фото (переместить в _deleted_photos)
     - [U] или [Z]       -> ОТКАТ / ВОССТАНОВИТЬ последнее удаленное фото!
     - [Пробел] или [->] -> ОСТАВИТЬ фото в датасете
     - [<-] (Влево)      -> Вернуться к предыдущему фото (с авто-восстановлением)
     - [Q]               -> Выход

Запуск:
  python inspect_empty_photos.py
  python inspect_empty_photos.py --restore   (вернуть ВСЕ удаленные фото обратно)
"""
import argparse
import os
import shutil
import sys
import time
import webbrowser
from pathlib import Path
from PIL import Image

try:
    import cv2
    HAS_CV2 = True
except ImportError:
    HAS_CV2 = False

try:
    from ultralytics import YOLO
    HAS_YOLO = True
except ImportError:
    HAS_YOLO = False


IMG_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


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
    for exp in [Path("exports/best.onnx"), Path("exports/best.pt")]:
        if exp.exists():
            return exp
    return None


def restore_all_deleted_photos(photos_dir: Path):
    trash_dir = photos_dir / "_deleted_photos"
    if not trash_dir.exists():
        print(f"Папка {trash_dir} не найдена. Удаленных фото нет.")
        return

    files_to_restore = list(trash_dir.iterdir())
    if not files_to_restore:
        print("Папка корзины пуста.")
        return

    print("=" * 70)
    print(f"ВОССТАНОВЛЕНИЕ ВСЕХ УДАЛЕННЫХ ФОТО ИЗ {trash_dir.name}")
    print("=" * 70)

    restored = 0
    for f in files_to_restore:
        dest = photos_dir / f.name
        try:
            shutil.move(str(f), str(dest))
            restored += 1
        except Exception as e:
            print(f"Ошибка при восстановлении {f.name}: {e}")

    print(f"\n[УСПЕШНО] Восстановлено {restored} файлов обратно в {photos_dir.resolve()}!")


def generate_html_gallery(empty_photos: list, html_out: Path):
    cards_html = []
    for idx, p in enumerate(empty_photos, 1):
        rel_uri = p.resolve().as_uri()
        cards_html.append(f"""
        <div class="card" id="card-{idx}">
            <div class="card-header">
                <span class="num">#{idx}</span>
                <span class="name" title="{p.name}">{p.name}</span>
            </div>
            <a href="{rel_uri}" target="_blank">
                <img src="{rel_uri}" alt="{p.name}" loading="lazy">
            </a>
            <div class="status">Врагов не найдено (пустой кадр)</div>
        </div>
        """)

    html_content = f"""<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <title>Список пустых фото на проверку ({len(empty_photos)} шт.)</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background: #18191c;
            color: #e0e0e0;
            margin: 0;
            padding: 20px;
        }}
        h1 {{
            color: #ff9800;
            text-align: center;
            margin-bottom: 5px;
        }}
        .sub {{
            text-align: center;
            color: #888;
            margin-bottom: 25px;
            font-size: 15px;
        }}
        .grid {{
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(360px, 1fr));
            gap: 20px;
            max-width: 1800px;
            margin: 0 auto;
        }}
        .card {{
            background: #232529;
            border-radius: 8px;
            overflow: hidden;
            border: 1px solid #333;
            box-shadow: 0 4px 10px rgba(0,0,0,0.3);
            display: flex;
            flex-direction: column;
        }}
        .card-header {{
            padding: 8px 12px;
            background: #2c2f35;
            display: flex;
            align-items: center;
            font-size: 13px;
        }}
        .num {{
            background: #ff5722;
            color: #fff;
            padding: 2px 6px;
            border-radius: 4px;
            font-weight: bold;
            margin-right: 8px;
        }}
        .name {{
            font-family: monospace;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
            color: #ccc;
        }}
        .card img {{
            width: 100%;
            height: 200px;
            object-fit: contain;
            background: #111;
            display: block;
            cursor: pointer;
        }}
        .status {{
            padding: 8px 12px;
            font-size: 12px;
            color: #ff5252;
            text-align: center;
            background: rgba(255, 82, 82, 0.08);
            border-top: 1px solid #333;
        }}
    </style>
</head>
<body>
    <h1>ПРОВЕРКА ПУСТЫХ КАДРОВ</h1>
    <div class="sub">Найдено <b>{len(empty_photos)}</b> фото без обнаруженных врагов и голов. Нажми на картинку, чтобы открыть в полном размере.</div>
    <div class="grid">
        {"".join(cards_html)}
    </div>
</body>
</html>
"""
    html_out.write_text(html_content, encoding="utf-8")
    print(f"[+] Сгенерирована наглядная HTML-галерея: {html_out.resolve()}")


def interactive_opencv_review(empty_photos: list, photos_dir: Path):
    if not HAS_CV2:
        print("[-] opencv-python не найден, интерактивный просмотрщик пропущен.")
        return

    trash_dir = photos_dir / "_deleted_photos"
    trash_dir.mkdir(parents=True, exist_ok=True)

    print("\n" + "=" * 75)
    print("      ИНТЕРАКТИВНОЕ ОКНО ПРОВЕРКИ ПУСТЫХ ФОТО С ОТКАТОМ (UNDO)")
    print("=" * 75)
    print("Управление клавишами:")
    print("  [D] или [Delete]     - УДАЛИТЬ это фото (переместить в _deleted_photos)")
    print("  [U] или [Z]          - ОТКАТ / ВОССТАНОВИТЬ последнее удаленное фото!")
    print("  [Пробел] или [->]    - ОСТАВИТЬ фото и перейти к следующему")
    print("  [<-] (Стрелка влево) - Вернуться назад к предыдущему фото")
    print("  [Q] или [Esc]        - Завершить просмотр")
    print("=" * 75 + "\n")

    win_name = "Проверка пустых фото (D = Удалить | U/Z = Откат | Пробел = Оставить | Q = Выход)"
    cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(win_name, 1280, 720)

    idx = 0
    deleted_count = 0
    kept_count = 0

    # История действий для отката: список словарей {action, path, dest, idx}
    action_history = []
    notify_text = ""

    while 0 <= idx < len(empty_photos):
        p = empty_photos[idx]

        # Если фото было перемещено в корзину (например, при откате шагов вперед), проверим наличие
        if not p.exists():
            # Проверим, вдруг оно лежит в корзине
            candidate_trash = trash_dir / p.name
            if candidate_trash.exists():
                idx += 1
                continue

        im = cv2.imread(str(p))
        if im is None:
            idx += 1
            continue

        h, w = im.shape[:2]
        display = im.copy()

        # Верхняя информационная полоса
        cv2.rectangle(display, (0, 0), (w, 85), (20, 20, 25), -1)
        header_text = f"[{idx + 1}/{len(empty_photos)}] {p.name} ({w}x{h})"
        cv2.putText(display, header_text, (25, 32), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (0, 255, 255), 2, cv2.LINE_AA)

        controls_text = "[D] / [Del] - УДАЛИТЬ   |   [U] / [Z] - ОТКАТ НАЗАД   |   [Пробел] - ОСТАВИТЬ   |   [Q] - Выход"
        cv2.putText(display, controls_text, (25, 68), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 0), 2, cv2.LINE_AA)

        # Центр кадра
        cv2.putText(display, "СЕТКА НЕ НАШЛА ЦЕЛЕЙ", (w // 2 - 250, h // 2), cv2.FONT_HERSHEY_SIMPLEX, 1.3, (0, 0, 255), 3, cv2.LINE_AA)

        # Уведомление об откате
        if notify_text:
            cv2.putText(display, notify_text, (w // 2 - 200, h // 2 + 60), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 255), 2, cv2.LINE_AA)

        cv2.imshow(win_name, display)

        key = cv2.waitKey(0) & 0xFF
        notify_text = ""

        if key in (27, ord('q'), ord('Q')):
            print("\nПросмотр прерван пользователем.")
            break

        # ОТКАТ (Клавиша U, Z или Ctrl+Z)
        elif key in (ord('u'), ord('U'), ord('z'), ord('Z'), 26):
            if action_history:
                last_act = action_history.pop()
                last_p = last_act["path"]
                last_idx = last_act["idx"]

                if last_act["action"] == "delete":
                    last_dest = last_act["dest"]
                    try:
                        shutil.move(str(last_dest), str(last_p))
                        json_dest = trash_dir / last_p.with_suffix(".json").name
                        if json_dest.exists():
                            shutil.move(str(json_dest), str(last_p.with_suffix(".json")))
                        deleted_count = max(0, deleted_count - 1)
                        notify_text = f"[ОТКАТ] ВОССТАНОВЛЕНО: {last_p.name}"
                        print(f"  [↺ ОТКАТ] Восстановлено: {last_p.name}")
                    except Exception as e:
                        print(f"  [-] Ошибка при откате {last_p.name}: {e}")
                elif last_act["action"] == "keep":
                    kept_count = max(0, kept_count - 1)
                    notify_text = f"[ОТКАТ] Возврат к: {last_p.name}"

                idx = last_idx
            else:
                print("  [!] История пуста, откатывать нечего.")

        # УДАЛЕНИЕ (Клавиша D, Delete, Backspace)
        elif key in (ord('d'), ord('D'), 127, 8):
            dest = trash_dir / p.name
            try:
                shutil.move(str(p), str(dest))
                json_p = p.with_suffix(".json")
                if json_p.exists():
                    shutil.move(str(json_p), str(trash_dir / json_p.name))
                deleted_count += 1
                action_history.append({"action": "delete", "path": p, "dest": dest, "idx": idx})
                print(f"  [X] УДАЛЕНО: {p.name}")
            except Exception as e:
                print(f"  [-] Ошибка при удалении {p.name}: {e}")
            idx += 1

        # ОСТАВИТЬ (Пробел или стрелка вправо)
        elif key in (32, 83, 100):
            kept_count += 1
            action_history.append({"action": "keep", "path": p, "dest": None, "idx": idx})
            print(f"  [OK] ОСТАВЛЕНО: {p.name}")
            idx += 1

        # НАЗАД (Стрелка влево)
        elif key == 81:
            if action_history:
                # Если предыдущее действие было удалением, стрелка влево автоматически восстанавливает
                last_act = action_history.pop()
                if last_act["action"] == "delete":
                    last_p = last_act["path"]
                    last_dest = last_act["dest"]
                    try:
                        shutil.move(str(last_dest), str(last_p))
                        json_dest = trash_dir / last_p.with_suffix(".json").name
                        if json_dest.exists():
                            shutil.move(str(json_dest), str(last_p.with_suffix(".json")))
                        deleted_count = max(0, deleted_count - 1)
                        print(f"  [↺ ВЕРНУЛИСЬ НАЗАД] Восстановлено: {last_p.name}")
                    except Exception as e:
                        pass
                idx = last_act["idx"]
            else:
                idx = max(0, idx - 1)
        else:
            idx += 1

    cv2.destroyAllWindows()
    print("\n" + "=" * 70)
    print(" ИТОГИ ПРОВЕРКИ:")
    print(f"  * Всего удалено пустых фото:  {deleted_count}")
    print(f"  * Оставлено в датасете:       {kept_count}")
    print(f"  * Папка с удаленными фото:    {trash_dir.resolve()}")
    print("=" * 70)


def main():
    p = argparse.ArgumentParser(description="Инспекция и удаление пустых фото с откатом")
    p.add_argument("--dir", help="папка clean_photos")
    p.add_argument("--model", help="путь к best.pt")
    p.add_argument("--imgsz", type=int, default=960)
    p.add_argument("--conf", type=float, default=0.35)
    p.add_argument("--restore", action="store_true", help="восстановить ВСЕ ранее удаленные фото обратно")
    args = p.parse_args()

    photos_dir = Path(args.dir) if args.dir else get_default_photos_dir()
    if not photos_dir.exists():
        sys.exit(f"Ошибка: папка {photos_dir} не найдена!")

    # Режим полного восстановления
    if args.restore:
        restore_all_deleted_photos(photos_dir)
        return

    cached_list_file = photos_dir / "empty_photos_list.txt"
    empty_photos = []

    # Чтение из кэша недавнего сканирования
    if cached_list_file.exists():
        try:
            lines = cached_list_file.read_text(encoding="utf-8").splitlines()
            for ln in lines:
                candidate = Path(ln.strip())
                if candidate.exists():
                    empty_photos.append(candidate)
            if empty_photos:
                print(f"[+] Найден готовый список недавнего сканирования ({len(empty_photos)} пустых фото)!")
                print("Пропускаем повторное сканирование на GPU...")
        except Exception:
            empty_photos = []

    if not empty_photos:
        model_p = Path(args.model) if args.model else find_latest_best_model()
        if not model_p or not model_p.exists():
            sys.exit("Ошибка: модель для проверки не найдена! Укажи: --model <путь_к_best.pt>")

        print("=" * 70)
        print("      ПОИСК ПУСТЫХ ФОТО С ПОМОЩЬЮ НЕЙРОСЕТИ (YOLO11s)")
        print("=" * 70)
        print(f"Папка с фото: {photos_dir.resolve()}")
        print(f"Модель:       {model_p}")
        print(f"Разрешение:   {args.imgsz}x{args.imgsz}")
        print(f"Порог Conf:   {args.conf}")
        print("=" * 70)

        img_files = sorted([f for f in photos_dir.iterdir() if f.suffix.lower() in IMG_EXTS and not f.name.startswith("_")])
        print(f"\nВсего фото для анализа: {len(img_files)}")
        print("Запуск быстрого сканирования нейросетью на GPU...")

        model = YOLO(str(model_p))
        found_targets_count = 0

        t0 = time.time()
        for idx, img_p in enumerate(img_files, 1):
            res = model.predict(str(img_p), imgsz=args.imgsz, conf=args.conf, verbose=False)
            boxes = res[0].boxes
            if boxes is None or len(boxes) == 0:
                empty_photos.append(img_p)
            else:
                found_targets_count += 1

            if idx % 50 == 0 or idx == len(img_files):
                print(f"  Проверено: {idx}/{len(img_files)} (С целями: {found_targets_count}, Пустых: {len(empty_photos)})")

        total_time = time.time() - t0
        print(f"\nСканирование завершено за {total_time:.1f} сек!")
        print(f"  * Фото с врагами и головами: {found_targets_count}")
        print(f"  * Подозреваемых пустых фото: {len(empty_photos)}")

        try:
            cached_list_file.write_text("\n".join(str(p.resolve()) for p in empty_photos), encoding="utf-8")
        except Exception:
            pass

    if not empty_photos:
        print("\nПоздравляем! Пустых фото не найдено, во всех кадрах есть враги!")
        return

    # 1. Генерируем HTML-галерею
    html_path = photos_dir / "empty_photos_gallery.html"
    generate_html_gallery(empty_photos, html_path)

    # 2. Открываем в браузере
    try:
        webbrowser.open(html_path.resolve().as_uri())
    except Exception:
        pass

    # 3. Интерактивный просмотр с откатом
    interactive_opencv_review(empty_photos, photos_dir)


if __name__ == "__main__":
    main()
