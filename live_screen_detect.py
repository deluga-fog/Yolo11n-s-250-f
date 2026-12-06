#!/usr/bin/env python3
"""Реал-тайм детекция экрана на ПК с помощью обученной модели YOLO11.

Захватывает экран (или видео/зеркало игры через Scrcpy/эмулятор),
прогоняет через обученную модель в реальном времени и рисует боксы голов и тел.

Управление:
  Q или Esc - Выход
  C         - Переключить: Центр экрана (960x960 вокруг прицела) / Весь экран
  + / =     - Увеличить порог уверенности (Confidence)
  -         - Уменьшить порог уверенности (Confidence)

Запуск:
  python live_screen_detect.py
  python live_screen_detect.py --model runs/detect/.../weights/best.pt --imgsz 960
"""
import argparse
import sys
import time
from pathlib import Path
import numpy as np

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


def find_latest_best_model():
    # 1. Проверяем last_run.txt
    if Path("last_run.txt").exists():
        p = Path(Path("last_run.txt").read_text(encoding="utf-8").strip())
        if p.exists():
            return p

    # 2. Ищем последний best.pt в runs/
    candidates = list(Path("runs").rglob("best.pt"))
    if candidates:
        candidates.sort(key=lambda x: x.stat().st_mtime, reverse=True)
        return candidates[0]

    # 3. Ищем в exports/
    for exp in [Path("exports/best.onnx"), Path("exports/best.pt")]:
        if exp.exists():
            return exp

    return None


def main():
    p = argparse.ArgumentParser(description="Real-time screen detection with YOLO11")
    p.add_argument("--model", help="путь к best.pt (если не указан, берется последний)")
    p.add_argument("--imgsz", type=int, default=960, help="разрешение инференса (по умолчанию 960)")
    p.add_argument("--conf", type=float, default=0.35, help="порог confidence (по умолчанию 0.35)")
    p.add_argument("--device", default="0", help="устройство: 0 для GPU, cpu для процессора")
    p.add_argument("--crop_center", action="store_true", help="захватывать только центр экрана 960x960")
    args = p.parse_args()

    # Поиск модели
    model_path = Path(args.model) if args.model else find_latest_best_model()
    if not model_path or not model_path.exists():
        sys.exit(f"Ошибка: модель не найдена! Укажи путь вручную: --model <путь_к_best.pt>")

    print("=" * 70)
    print("      РЕАЛ-ТАЙМ ДЕТЕКЦИЯ ЭКРАНА С YOLO11")
    print("=" * 70)
    print(f"Модель:        {model_path}")
    print(f"Разрешение:    {args.imgsz}x{args.imgsz}")
    print(f"Начальный Conf: {args.conf}")
    print(f"Захват экрана: {'mss (высокая скорость)' if HAS_MSS else 'Pillow (медленнее, рекомендуем: pip install mss)'}")
    print("Горячие клавиши:")
    print("  Q / Esc - Выход")
    print("  C       - Смена режима (Центр экрана / Весь экран)")
    print("  + / -   - Изменение порога уверенности (Confidence)")
    print("=" * 70)

    print("\nЗагрузка модели в память...")
    model = YOLO(str(model_path))

    # Разогрев модели на GPU
    dummy = np.zeros((args.imgsz, args.imgsz, 3), dtype=np.uint8)
    model.predict(dummy, imgsz=args.imgsz, device=args.device, verbose=False)

    sct = mss.mss() if HAS_MSS else None

    # Определение разрешения монитора
    if HAS_MSS:
        monitor = sct.monitors[1]  # Основной монитор
        screen_w, screen_h = monitor["width"], monitor["height"]
    else:
        full_img = ImageGrab.grab()
        screen_w, screen_h = full_img.size

    center_crop = args.crop_center
    crop_size = args.imgsz
    conf_val = args.conf

    fps_list = []
    prev_time = time.time()

    win_name = f"CS Detection Live - {model_path.name} ({args.imgsz}x{args.imgsz})"
    cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(win_name, 960, 540)

    try:
        while True:
            # 1. Захват экрана
            if center_crop:
                # Центр экрана вокруг прицела
                left = max(0, (screen_w - crop_size) // 2)
                top = max(0, (screen_h - crop_size) // 2)
                if HAS_MSS:
                    bbox = {"left": left, "top": top, "width": crop_size, "height": crop_size}
                    frame = np.array(sct.grab(bbox))[:, :, :3]
                else:
                    frame = np.array(ImageGrab.grab(bbox=(left, top, left + crop_size, top + crop_size)))
                    frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            else:
                # Весь экран
                if HAS_MSS:
                    frame = np.array(sct.grab(monitor))[:, :, :3]
                else:
                    frame = np.array(ImageGrab.grab())
                    frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

            # 2. Инференс YOLO
            t0 = time.time()
            results = model.predict(
                frame,
                imgsz=args.imgsz,
                conf=conf_val,
                device=args.device,
                verbose=False
            )
            inf_time_ms = (time.time() - t0) * 1000.0

            # 3. Отрисовка боксов
            annotated_frame = results[0].plot()

            # 4. Расчет FPS
            curr_time = time.time()
            fps = 1.0 / max(1e-5, (curr_time - prev_time))
            prev_time = curr_time
            fps_list.append(fps)
            if len(fps_list) > 30:
                fps_list.pop(0)
            avg_fps = sum(fps_list) / len(fps_list)

            # 5. Информационная плашка
            mode_text = "CENTER 960x960" if center_crop else "FULLSCREEN"
            targets_count = len(results[0].boxes) if results[0].boxes is not None else 0
            cv2.putText(
                annotated_frame,
                f"FPS: {avg_fps:.1f} | Inf: {inf_time_ms:.1f}ms | Conf: {conf_val:.2f} | {mode_text} | Targets: {targets_count}",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 255, 0),
                2,
                cv2.LINE_AA
            )

            cv2.imshow(win_name, annotated_frame)

            # 6. Обработка клавиш
            key = cv2.waitKey(1) & 0xFF
            if key in (27, ord('q'), ord('Q')):
                break
            elif key in (ord('c'), ord('C')):
                center_crop = not center_crop
                print(f"[Режим изменен] Захват: {'ЦЕНТР 960x960' if center_crop else 'ВЕСЬ ЭКРАН'}")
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
        print("\nЗавершено.")


if __name__ == "__main__":
    main()
