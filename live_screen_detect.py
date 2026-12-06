#!/usr/bin/env python3
"""Реал-тайм детекция экрана на ПК с помощью обученной модели YOLO11.

Специально настроен на захват окна телефона/Scrcpy: "CPH2747" (OnePlus / Standoff 2).
Автоматически отслеживает перемещение и размер окна на экране!

Управление:
  Q или Esc - Выход
  W         - Переключить: Захват окна CPH2747 / Весь монитор / Центр
  S         - Вкл/Выкл АВТО-СНИМКИ при уверенности ~40% (сразу в clean_photos в 2354x1080)
  Пробел    - Сделать ручной снимок текущего кадра
  + / =     - Увеличить порог уверенности (Confidence)
  -         - Уменьшить порог уверенности (Confidence)

Запуск:
  python live_screen_detect.py --window CPH2747
"""
import argparse
import ctypes
from ctypes import wintypes
import sys
import time
from datetime import datetime
from pathlib import Path
import numpy as np

# Включаем правильную поддержку DPI в Windows (чтобы координаты окна были пиксель-в-пиксель)
if sys.platform == "win32":
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

try:
    import cv2
except ImportError:
    sys.exit("Ошибка: не установлен opencv-python (pip install opencv-python)")

try:
    import mss
    HAS_MSS = True
except ImportError:
    HAS_MSS = False

from PIL import ImageGrab
from ultralytics import YOLO


def find_windows_by_substring(substr: str):
    if sys.platform != "win32":
        return []

    user32 = ctypes.windll.user32
    results = []

    def enum_proc(hwnd, lParam):
        if user32.IsWindowVisible(hwnd):
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buff = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buff, length + 1)
                title = buff.value
                if substr.lower() in title.lower():
                    results.append((hwnd, title))
        return True

    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows(WNDENUMPROC(enum_proc), 0)
    return results


def get_client_rect(hwnd):
    if sys.platform != "win32":
        return None
    user32 = ctypes.windll.user32
    rect = wintypes.RECT()
    # Получаем размер клиентской области (без рамок и шапки окна)
    user32.GetClientRect(hwnd, ctypes.byref(rect))
    pt = wintypes.POINT(0, 0)
    user32.ClientToScreen(hwnd, ctypes.byref(pt))

    w = rect.right - rect.left
    h = rect.bottom - rect.top
    if w <= 0 or h <= 0:
        return None
    return pt.x, pt.y, w, h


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


def get_default_clean_photos_dir() -> Path:
    candidates = [
        Path(r"C:\Users\Timur\Desktop\clean_photos"),
        Path.home() / "Desktop" / "clean_photos",
        Path("clean_photos"),
    ]
    for c in candidates:
        if c.exists() and c.is_dir():
            return c
    return Path.home() / "Desktop" / "clean_photos"


def parse_res(res_str: str):
    try:
        parts = res_str.lower().replace("х", "x").split("x")
        return int(parts[0].strip()), int(parts[1].strip())
    except Exception:
        return 2354, 1080


def main():
    p = argparse.ArgumentParser(description="Real-time screen detection with YOLO11")
    p.add_argument("--window", default="CPH2747", help="название окна для захвата (по умолчанию CPH2747)")
    p.add_argument("--model", help="путь к best.pt (если не указан, берется последний)")
    p.add_argument("--imgsz", type=int, default=960, help="разрешение инференса (по умолчанию 960)")
    p.add_argument("--conf", type=float, default=0.35, help="порог confidence (по умолчанию 0.35)")
    p.add_argument("--device", default="0", help="устройство: 0 для GPU, cpu для процессора")
    p.add_argument("--autosnap", action="store_true", help="включить авто-снимки сразу при старте")
    p.add_argument("--raw_dir", help="папка для чистых фото (по умолчанию clean_photos на рабочем столе)")
    p.add_argument("--res", default="2354x1080", help="разрешение сохраняемых фото (по умолчанию 2354x1080)")
    args = p.parse_args()

    model_path = Path(args.model) if args.model else find_latest_best_model()
    if not model_path or not model_path.exists():
        sys.exit("Ошибка: модель не найдена! Укажи путь вручную: --model <путь_к_best.pt>")

    target_w, target_h = parse_res(args.res)
    raw_dir = Path(args.raw_dir) if args.raw_dir else get_default_clean_photos_dir()
    raw_dir.mkdir(parents=True, exist_ok=True)

    debug_dir = Path("auto_snapshots") / "annotated"
    debug_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 70)
    print("      РЕАЛ-ТАЙМ ДЕТЕКЦИЯ ОКНА CPH2747 С YOLO11")
    print("=" * 70)
    print(f"Целевое окно:    '{args.window}' (OnePlus / Scrcpy)")
    print(f"Модель:          {model_path}")
    print(f"Разрешение:      {args.imgsz}x{args.imgsz}")
    print(f"Порог Conf:      {args.conf}")
    print(f"Папка снимков:   {raw_dir.resolve()} (в {target_w}x{target_h})")
    print("Горячие клавиши:")
    print("  Q / Esc  - Выход")
    print("  W        - Переключить: Окно CPH2747 / Весь экран / Центр")
    print("  S        - Вкл/Выкл АВТО-СНИМКИ при уверенности ~40%")
    print("  ПРОБЕЛ   - Сделать ручной снимок текущего окна")
    print("  + / -    - Изменение порога уверенности (Confidence)")
    print("=" * 70)

    print("\nЗагрузка модели на видеокарту...")
    model = YOLO(str(model_path))

    dummy = np.zeros((args.imgsz, args.imgsz, 3), dtype=np.uint8)
    model.predict(dummy, imgsz=args.imgsz, device=args.device, verbose=False)

    sct = mss.mss() if HAS_MSS else None

    # Режимы захвата: 'window', 'fullscreen', 'center'
    capture_mode = "window" if args.window else "fullscreen"
    window_title_target = args.window
    cached_hwnd = None
    cached_title = ""

    conf_val = args.conf
    auto_snap = args.autosnap
    snap_count = 0
    last_snap_time = 0.0
    snap_cooldown = 1.0
    last_notify_text = ""
    notify_until = 0.0

    fps_list = []
    prev_time = time.time()

    win_name = f"CS Detection Live - {model_path.name} [{args.window}]"
    cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(win_name, 1177, 540)  # Сохраняем пропорции 2354x1080

    try:
        while True:
            frame = None
            mode_desc = ""

            # 1. Попытка захвата окна CPH2747
            if capture_mode == "window":
                # Ищем окно
                if not cached_hwnd or not ctypes.windll.user32.IsWindow(cached_hwnd):
                    hwnds = find_windows_by_substring(window_title_target)
                    if hwnds:
                        cached_hwnd, cached_title = hwnds[0]
                        print(f"[+] Захвачено окно: '{cached_title}'")
                    else:
                        cached_hwnd = None

                if cached_hwnd:
                    coords = get_client_rect(cached_hwnd)
                    if coords:
                        gx, gy, gw, gh = coords
                        mode_desc = f"WINDOW: {cached_title} ({gw}x{gh})"
                        if HAS_MSS:
                            bbox = {"left": gx, "top": gy, "width": gw, "height": gh}
                            frame = np.array(sct.grab(bbox))[:, :, :3]
                        else:
                            frame = np.array(ImageGrab.grab(bbox=(gx, gy, gx + gw, gy + gh)))
                            frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

            # Если окно не найдено или режим 'fullscreen' / 'center'
            if frame is None or frame.size == 0:
                if HAS_MSS:
                    mon = sct.monitors[1]
                    sw, sh = mon["width"], mon["height"]
                else:
                    sw, sh = ImageGrab.grab().size

                if capture_mode == "center":
                    mode_desc = f"CENTER 960x960"
                    cx = max(0, (sw - args.imgsz) // 2)
                    cy = max(0, (sh - args.imgsz) // 2)
                    if HAS_MSS:
                        bbox = {"left": cx, "top": cy, "width": args.imgsz, "height": args.imgsz}
                        frame = np.array(sct.grab(bbox))[:, :, :3]
                    else:
                        frame = np.array(ImageGrab.grab(bbox=(cx, cy, cx + args.imgsz, cy + args.imgsz)))
                        frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
                else:
                    mode_desc = f"FULLSCREEN ({sw}x{sh})"
                    if HAS_MSS:
                        frame = np.array(sct.grab(sct.monitors[1]))[:, :, :3]
                    else:
                        frame = np.array(ImageGrab.grab())
                        frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

            clean_frame = frame.copy()

            # 2. Инференс модели YOLO11s на 960px
            t0 = time.time()
            results = model.predict(
                frame,
                imgsz=args.imgsz,
                conf=conf_val,
                device=args.device,
                verbose=False
            )
            inf_time_ms = (time.time() - t0) * 1000.0

            # 3. Триггер авто-снимка при уверенности ~40% (35% - 50%)
            boxes = results[0].boxes
            trigger_auto_snap = False
            trigger_conf = 0.0

            if auto_snap and boxes is not None and len(boxes) > 0:
                confs = boxes.conf.cpu().numpy()
                uncertain_confs = [c for c in confs if 0.35 <= c <= 0.52]
                if uncertain_confs:
                    now = time.time()
                    if (now - last_snap_time) >= snap_cooldown:
                        trigger_auto_snap = True
                        trigger_conf = float(uncertain_confs[0])
                        last_snap_time = now

            # 4. Отрисовка боксов
            annotated_frame = results[0].plot()

            # Автосохранение кадра
            if trigger_auto_snap:
                snap_count += 1
                stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:19]
                raw_filename = raw_dir / f"auto_{stamp}_conf{int(trigger_conf*100)}.jpg"
                debug_filename = debug_dir / f"auto_{stamp}_conf{int(trigger_conf*100)}_annotated.jpg"

                if clean_frame.shape[1] != target_w or clean_frame.shape[0] != target_h:
                    save_raw = cv2.resize(clean_frame, (target_w, target_h), interpolation=cv2.INTER_LANCZOS4)
                else:
                    save_raw = clean_frame

                cv2.imwrite(str(raw_filename), save_raw, [cv2.IMWRITE_JPEG_QUALITY, 95])
                cv2.imwrite(str(debug_filename), annotated_frame, [cv2.IMWRITE_JPEG_QUALITY, 90])

                last_notify_text = f"AUTO-SNAP -> clean_photos ({int(trigger_conf*100)}%)"
                notify_until = time.time() + 1.8
                print(f"[+] Авто-снимок сохранен в clean_photos: {raw_filename.name}")

            # 5. Расчет FPS
            curr_time = time.time()
            fps = 1.0 / max(1e-5, (curr_time - prev_time))
            prev_time = curr_time
            fps_list.append(fps)
            if len(fps_list) > 30:
                fps_list.pop(0)
            avg_fps = sum(fps_list) / len(fps_list)

            # 6. Информационная плашка
            snap_text = f"AUTO-SNAP: ON ({snap_count})" if auto_snap else "AUTO-SNAP: OFF [S]"
            snap_color = (0, 255, 255) if auto_snap else (180, 180, 180)
            targets_count = len(boxes) if boxes is not None else 0

            # Строка 1
            cv2.putText(
                annotated_frame,
                f"FPS: {avg_fps:.1f} | Inf: {inf_time_ms:.1f}ms | Conf: {conf_val:.2f} | {mode_desc} | Targets: {targets_count}",
                (20, 35),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.75,
                (0, 255, 0),
                2,
                cv2.LINE_AA
            )

            # Строка 2
            cv2.putText(
                annotated_frame,
                f"{snap_text} | Save: {target_w}x{target_h} -> clean_photos | [W] Mode | Space: Snap",
                (20, 70),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.62,
                snap_color,
                2,
                cv2.LINE_AA
            )

            # Всплывающее уведомление
            if time.time() < notify_until:
                cv2.putText(
                    annotated_frame,
                    f"[SAVED] {last_notify_text}",
                    (20, 110),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.80,
                    (0, 140, 255),
                    2,
                    cv2.LINE_AA
                )

            cv2.imshow(win_name, annotated_frame)

            # 7. Клавиши управления
            key = cv2.waitKey(1) & 0xFF
            if key in (27, ord('q'), ord('Q')):
                break
            elif key in (ord('w'), ord('W')):
                # Переключение режимов: window -> center -> fullscreen -> window
                if capture_mode == "window":
                    capture_mode = "center"
                elif capture_mode == "center":
                    capture_mode = "fullscreen"
                else:
                    capture_mode = "window"
                print(f"[Режим изменен] Захват: {capture_mode}")
            elif key in (ord('s'), ord('S')):
                auto_snap = not auto_snap
                status = "ВКЛЮЧЕН" if auto_snap else "ВЫКЛЮЧЕН"
                print(f"[Авто-снимки] Режим авто-снимков: {status}")
            elif key == 32:  # Пробел
                snap_count += 1
                stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:19]
                raw_filename = raw_dir / f"manual_{stamp}.jpg"
                debug_filename = debug_dir / f"manual_{stamp}_annotated.jpg"

                if clean_frame.shape[1] != target_w or clean_frame.shape[0] != target_h:
                    save_raw = cv2.resize(clean_frame, (target_w, target_h), interpolation=cv2.INTER_LANCZOS4)
                else:
                    save_raw = clean_frame

                cv2.imwrite(str(raw_filename), save_raw, [cv2.IMWRITE_JPEG_QUALITY, 95])
                cv2.imwrite(str(debug_filename), annotated_frame, [cv2.IMWRITE_JPEG_QUALITY, 90])
                last_notify_text = f"MANUAL SNAP -> clean_photos ({target_w}x{target_h})"
                notify_until = time.time() + 1.8
                print(f"[+] Ручной снимок сохранен в clean_photos: {raw_filename.name}")
            elif key in (ord('+'), ord('=')):
                conf_val = min(0.95, round(conf_val + 0.05, 2))
                print(f"[Настройка] Confidence: {conf_val}")
            elif key in (ord('-'), ord('_')):
                conf_val = max(0.10, round(conf_val - 0.05, 2))
                print(f"[Настройка] Confidence: {conf_val}")

    finally:
        if sct:
            sct.close()
        cv2.destroyAllWindows()
        print(f"\nЗавершено. Сохранено новых фото: {snap_count}")
        print(f"Все чистые фото лежат в: {raw_dir.resolve()}")


if __name__ == "__main__":
    main()
