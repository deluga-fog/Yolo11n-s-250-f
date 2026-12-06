#!/usr/bin/env python3
"""Реал-тайм детекция экрана с прямым аппаратным захватом окна CPH2747 (OnePlus / Scrcpy).

Особенности прямого захвата:
  1. Напрямую привязывается к окну "CPH2747" (без захвата лишнего монитора и без зеркальных коридоров!).
  2. Поддерживает сверхбыстрый движок BetterCam (DirectX Desktop Duplication API) до 240 FPS.
  3. Если BetterCam не установлен, автоматически переключается на оптимизированный MSS по координатам окна.
  4. Следит за окном: если его двигать или менять размер, захват автоматически подстраивается.
  5. Авто-снимки (по клавише S) сложных моментов (~40% conf) в 2354x1080 прямо в clean_photos.

Управление:
  Q или Esc - Выход
  W         - Переключить: Прямой захват CPH2747 / Весь экран / Центр 960x960
  S         - Вкл/Выкл АВТО-СНИМКИ в clean_photos
  ПРОБЕЛ    - Ручной снимок текущего кадра
  + / =     - Увеличить Confidence (+0.05)
  -         - Уменьшить Confidence (-0.05)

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

# Включаем корректный Per-Monitor DPI Aware в Windows (координаты пиксель-в-пиксель)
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

# 1. Попытка подключить сверхбыстрый DirectX захват BetterCam (240 FPS)
HAS_BETTERCAM = False
try:
    import bettercam
    HAS_BETTERCAM = True
except ImportError:
    pass

# 2. Подключение MSS как универсального движка
HAS_MSS = False
try:
    import mss
    HAS_MSS = True
except ImportError:
    pass

from PIL import ImageGrab
from ultralytics import YOLO


def find_windows_by_substring(substr: str):
    """Находит окно по части названия (например 'CPH2747' или 'scrcpy')."""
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
    """Возвращает экранные координаты клиентской области окна (без рамки и заголовка)."""
    if sys.platform != "win32":
        return None
    user32 = ctypes.windll.user32
    rect = wintypes.RECT()
    if not user32.GetClientRect(hwnd, ctypes.byref(rect)):
        return None
    pt = wintypes.POINT(0, 0)
    if not user32.ClientToScreen(hwnd, ctypes.byref(pt)):
        return None

    w = rect.right - rect.left
    h = rect.bottom - rect.top
    if w <= 10 or h <= 10:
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
    p = argparse.ArgumentParser(description="Прямой высокоскоростной захват окна CPH2747 с YOLO11s")
    p.add_argument("--window", default="CPH2747", help="название окна (по умолчанию CPH2747)")
    p.add_argument("--model", help="путь к best.pt")
    p.add_argument("--imgsz", type=int, default=960, help="разрешение детекции (960)")
    p.add_argument("--conf", type=float, default=0.35, help="порог confidence (0.35)")
    p.add_argument("--device", default="0", help="устройство (0 - GPU)")
    p.add_argument("--autosnap", action="store_true", help="включить авто-сбор фото при старте")
    p.add_argument("--raw_dir", help="папка clean_photos")
    p.add_argument("--res", default="2354x1080", help="разрешение фото (2354x1080)")
    args = p.parse_args()

    model_path = Path(args.model) if args.model else find_latest_best_model()
    if not model_path or not model_path.exists():
        sys.exit("Ошибка: модель best.pt не найдена! Укажи: --model <путь_к_best.pt>")

    target_w, target_h = parse_res(args.res)
    raw_dir = Path(args.raw_dir) if args.raw_dir else get_default_clean_photos_dir()
    raw_dir.mkdir(parents=True, exist_ok=True)

    debug_dir = Path("auto_snapshots") / "annotated"
    debug_dir.mkdir(parents=True, exist_ok=True)

    # Инициализация движка захвата
    backend_name = "MSS"
    bcam = None
    sct = None

    if HAS_BETTERCAM:
        try:
            bcam = bettercam.create(output_color="BGR")
            backend_name = "BetterCam (DirectX GPU)"
            print("[+] Активирован сверхбыстрый движок: BetterCam (DirectX 240 FPS)")
        except Exception as e:
            print(f"[-] Не удалось запустить BetterCam ({e}), используем MSS...")
            bcam = None

    if bcam is None:
        if HAS_MSS:
            sct = mss.mss()
            backend_name = "MSS (Fast GDI)"
            print("[+] Активирован движок: MSS")
        else:
            backend_name = "PIL ImageGrab"
            print("[!] Используется стандартный PIL ImageGrab")

    print("=" * 75)
    print("      ПРЯМАЯ ДЕТЕКЦИЯ ОКНА CPH2747 (STANDOFF 2) С YOLO11s")
    print("=" * 75)
    print(f"Целевое окно:   '{args.window}' (Scrcpy / OnePlus)")
    print(f"Движок захвата: {backend_name}")
    print(f"Модель:         {model_path.name}")
    print(f"Разрешение:     {args.imgsz}x{args.imgsz}")
    print(f"Порог Conf:     {args.conf}")
    print(f"Сохранение в:   {raw_dir.resolve()} ({target_w}x{target_h})")
    print("=" * 75)

    print("\nЗагрузка модели на видеокарту...")
    model = YOLO(str(model_path))

    # Прогрев GPU
    dummy = np.zeros((args.imgsz, args.imgsz, 3), dtype=np.uint8)
    model.predict(dummy, imgsz=args.imgsz, device=args.device, verbose=False)

    capture_mode = "window"
    target_window_sub = args.window
    cached_hwnd = None
    cached_title = ""
    last_window_check = 0.0

    conf_val = args.conf
    auto_snap = args.autosnap
    snap_count = 0
    last_snap_time = 0.0
    snap_cooldown = 1.0
    last_notify_text = ""
    notify_until = 0.0

    fps_list = []
    prev_time = time.time()
    last_valid_frame = None

    win_name = f"ПРЯМАЯ ДЕТЕКЦИЯ: [{args.window}] - {model_path.stem}"
    cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(win_name, 1177, 540)

    try:
        while True:
            frame = None
            mode_desc = ""

            # 1. Прямой захват окна CPH2747
            if capture_mode == "window":
                now = time.time()
                # Периодическая проверка наличия окна
                if not cached_hwnd or (now - last_window_check > 1.5):
                    last_window_check = now
                    hwnds = find_windows_by_substring(target_window_sub)
                    if not hwnds and target_window_sub.lower() != "scrcpy":
                        hwnds = find_windows_by_substring("scrcpy")

                    if hwnds:
                        cached_hwnd, cached_title = hwnds[0]
                    else:
                        cached_hwnd = None

                if cached_hwnd and ctypes.windll.user32.IsWindow(cached_hwnd):
                    coords = get_client_rect(cached_hwnd)
                    if coords:
                        gx, gy, gw, gh = coords
                        mode_desc = f"ПРЯМОЙ ЗАХВАТ: {cached_title} ({gw}x{gh})"

                        # Захват через BetterCam (DirectX)
                        if bcam is not None:
                            try:
                                grab_box = (gx, gy, gx + gw, gy + gh)
                                b_frame = bcam.grab(region=grab_box)
                                if b_frame is not None:
                                    frame = b_frame
                                elif last_valid_frame is not None:
                                    frame = last_valid_frame
                            except Exception:
                                pass

                        # Если BetterCam не отработал — захватываем через MSS по точным координатам окна
                        if frame is None and sct is not None:
                            try:
                                bbox = {"left": max(0, gx), "top": max(0, gy), "width": gw, "height": gh}
                                frame = np.array(sct.grab(bbox))[:, :, :3]
                            except Exception:
                                pass

                        # Fallback на ImageGrab
                        if frame is None:
                            try:
                                frame = np.array(ImageGrab.grab(bbox=(gx, gy, gx + gw, gy + gh)))
                                frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
                            except Exception:
                                pass

            # Если окно свёрнуто или выбран режим Center / Fullscreen
            if frame is None or frame.size == 0:
                if capture_mode == "window":
                    # Окно CPH2747 не найдено — рисуем экран ожидания
                    idle_screen = np.zeros((540, 1177, 3), dtype=np.uint8)
                    cv2.putText(idle_screen, f"ОЖИДАНИЕ ОКНА '{target_window_sub}'...", (220, 240),
                                cv2.FONT_HERSHEY_SIMPLEX, 1.1, (0, 200, 255), 2, cv2.LINE_AA)
                    cv2.putText(idle_screen, "Открой или разверни окно CPH2747 (Standoff 2) на рабочем столе", (180, 290),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (200, 200, 200), 2, cv2.LINE_AA)
                    cv2.putText(idle_screen, "[W] - Переключить на весь экран | [Q] - Выход", (300, 340),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2, cv2.LINE_AA)
                    cv2.imshow(win_name, idle_screen)
                    k = cv2.waitKey(100) & 0xFF
                    if k in (27, ord('q'), ord('Q')):
                        break
                    elif k in (ord('w'), ord('W')):
                        capture_mode = "fullscreen"
                    continue

                # Режимы Fullscreen / Center
                if sct is not None:
                    mon = sct.monitors[1]
                    sw, sh = mon["width"], mon["height"]
                else:
                    sw, sh = ImageGrab.grab().size

                if capture_mode == "center":
                    mode_desc = f"ЦЕНТР ЭКРАНА 960x960"
                    cx = max(0, (sw - args.imgsz) // 2)
                    cy = max(0, (sh - args.imgsz) // 2)
                    if sct is not None:
                        bbox = {"left": cx, "top": cy, "width": args.imgsz, "height": args.imgsz}
                        frame = np.array(sct.grab(bbox))[:, :, :3]
                    else:
                        frame = np.array(ImageGrab.grab(bbox=(cx, cy, cx + args.imgsz, cy + args.imgsz)))
                        frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
                else:
                    mode_desc = f"ВЕСЬ МОНИТОР ({sw}x{sh})"
                    if sct is not None:
                        frame = np.array(sct.grab(sct.monitors[1]))[:, :, :3]
                    else:
                        frame = np.array(ImageGrab.grab())
                        frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

            last_valid_frame = frame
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

            # 3. Анализ боксов и авто-снимок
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

            annotated_frame = results[0].plot()

            # Сохранение снимка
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

                last_notify_text = f"АВТО-СНИМОК -> clean_photos ({int(trigger_conf*100)}%)"
                notify_until = time.time() + 1.8
                print(f"[+] Авто-снимок сохранен в clean_photos: {raw_filename.name}")

            # 4. Расчет FPS
            curr_time = time.time()
            fps = 1.0 / max(1e-5, (curr_time - prev_time))
            prev_time = curr_time
            fps_list.append(fps)
            if len(fps_list) > 30:
                fps_list.pop(0)
            avg_fps = sum(fps_list) / len(fps_list)

            # 5. Отрисовка информационной панели
            targets_count = len(boxes) if boxes is not None else 0
            snap_text = f"АВТО-СБОР: ВКЛ ({snap_count})" if auto_snap else "АВТО-СБОР: ВЫКЛ [S]"
            snap_color = (0, 255, 255) if auto_snap else (180, 180, 180)

            # Строка 1: FPS и режим
            cv2.putText(
                annotated_frame,
                f"FPS: {avg_fps:.1f} | Инференс: {inf_time_ms:.1f}ms | Conf: {conf_val:.2f} | {mode_desc} | Целей: {targets_count}",
                (20, 35),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.75,
                (0, 255, 0),
                2,
                cv2.LINE_AA
            )

            # Строка 2: Горячие клавиши
            cv2.putText(
                annotated_frame,
                f"{snap_text} | [W] Переключить режим | [Пробел] Снимок | [+/-] Порог | Движок: {backend_name}",
                (20, 70),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.62,
                snap_color,
                2,
                cv2.LINE_AA
            )

            # Всплывающее уведомление о сохранении
            if time.time() < notify_until:
                cv2.putText(
                    annotated_frame,
                    f"[СОХРАНЕНО] {last_notify_text}",
                    (20, 110),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.80,
                    (0, 140, 255),
                    2,
                    cv2.LINE_AA
                )

            cv2.imshow(win_name, annotated_frame)

            # 6. Обработка клавиш
            key = cv2.waitKey(1) & 0xFF
            if key in (27, ord('q'), ord('Q')):
                break
            elif key in (ord('w'), ord('W')):
                if capture_mode == "window":
                    capture_mode = "center"
                elif capture_mode == "center":
                    capture_mode = "fullscreen"
                else:
                    capture_mode = "window"
                print(f"[Режим] Переключено на: {capture_mode}")
            elif key in (ord('s'), ord('S')):
                auto_snap = not auto_snap
                status = "ВКЛЮЧЕН" if auto_snap else "ВЫКЛЮЧЕН"
                print(f"[Авто-сбор] {status}")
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
                last_notify_text = f"РУЧНОЙ СНИМОК -> clean_photos ({target_w}x{target_h})"
                notify_until = time.time() + 1.8
                print(f"[+] Снимок сохранен: {raw_filename.name}")
            elif key in (ord('+'), ord('=')):
                conf_val = min(0.95, round(conf_val + 0.05, 2))
            elif key in (ord('-'), ord('_')):
                conf_val = max(0.10, round(conf_val - 0.05, 2))

    finally:
        if sct:
            sct.close()
        cv2.destroyAllWindows()
        print(f"\nЗавершено. Сохранено снимков: {snap_count}")


if __name__ == "__main__":
    main()
