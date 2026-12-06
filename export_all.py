#!/usr/bin/env python3
"""Полный экспорт обученной модели (YOLO11 n / s / m) в форматы:
  1. ONNX            (работает на Windows! для X-AnyLabeling, ПК, TensorRT)
  2. config.yaml     (готовый конфиг для разметки в X-AnyLabeling)
  3. TFLite Float32  (для CS v2 Android приложения, требует Linux или экспорт агентом)
  4. TFLite INT8     (для NPU инференса, требует Linux или экспорт агентом)

Запуск:
  python export_all.py --model runs/detect/.../weights/best.pt --imgsz 960
  python export_all.py --all --imgsz 960
"""
import argparse
import shutil
import sys
from pathlib import Path
from ultralytics import YOLO
import yaml


def calculate_anchors(imgsz: int) -> int:
    return (imgsz // 8) ** 2 + (imgsz // 16) ** 2 + (imgsz // 32) ** 2


def generate_anylabeling_config(out_yaml: Path, model_name: str, onnx_rel_path: str, imgsz: int, class_names: list):
    cfg = {
        "type": "yolov8",
        "name": f"cs-{model_name}-{imgsz}",
        "display_name": f"CS {model_name.upper()} {imgsz}x{imgsz} (T/CT/Heads)",
        "model_path": onnx_rel_path,
        "input_width": imgsz,
        "input_height": imgsz,
        "confidence_threshold": 0.35,
        "score_threshold": 0.35,
        "nms_threshold": 0.45,
        "iou_threshold": 0.45,
        "classes": class_names,
    }
    with open(out_yaml, "w", encoding="utf-8") as f:
        yaml.dump(cfg, f, allow_unicode=True, sort_keys=False)


def export_single_model(model_pt: Path, data_yaml: Path, imgsz: int, base_export_dir: Path):
    if not model_pt.exists():
        print(f"Ошибка: файл {model_pt} не найден!")
        return

    model_name = model_pt.parent.parent.name
    target_dir = base_export_dir / f"{model_name}_{imgsz}"
    target_dir.mkdir(parents=True, exist_ok=True)

    print("\n" + "=" * 75)
    print(f" ЭКСПОРТ МОДЕЛИ: {model_pt} (imgsz={imgsz})")
    print(f" Папка назначения: {target_dir}")
    print("=" * 75)

    anchors = calculate_anchors(imgsz)
    print(f"[*] Число анкоров для imgsz={imgsz}: {anchors}")
    print(f"[*] Ожидаемый шейп выхода: [1, 8, {anchors}] (1 батч, 4 bbox + 4 класса, {anchors} боксов)")

    # 1. Загрузка классов из data.yaml
    class_names = [
        "Terrorist",
        "Counter-Terrorist",
        "Terrorist Head",
        "Counter-Terrorist Head",
    ]
    if data_yaml.exists():
        try:
            with open(data_yaml, "r", encoding="utf-8") as f:
                d = yaml.safe_load(f)
                if "names" in d and isinstance(d["names"], (list, dict)):
                    names = d["names"]
                    if isinstance(names, dict):
                        class_names = [names[k] for k in sorted(names.keys())]
                    else:
                        class_names = list(names)
        except Exception as e:
            print(f"Предупреждение при чтении data.yaml: {e}")

    model = YOLO(str(model_pt))

    # 2. Экспорт ONNX (ПЕРВЫМ ДЕЛОМ - работает на Windows на 100%)
    print("\n[1/3] Экспорт ONNX (для X-AnyLabeling и ПК)...")
    try:
        onnx_exported = model.export(format="onnx", imgsz=imgsz, opset=18)
        onnx_dest = target_dir / f"{model_pt.stem}.onnx"
        shutil.copy2(onnx_exported, onnx_dest)
        print(f"  [+] УСПЕШНО: {onnx_dest} ({onnx_dest.stat().st_size / 1024 / 1024:.2f} МБ)")
    except Exception as e:
        print(f"  [-] Ошибка при экспорте ONNX: {e}")

    # 3. Генерация конфига для X-AnyLabeling
    cfg_path = target_dir / "config.yaml"
    generate_anylabeling_config(cfg_path, model_name, f"{model_pt.stem}.onnx", imgsz, class_names)
    print(f"  [+] Сгенерирован конфиг для X-AnyLabeling: {cfg_path}")

    # 4. Экспорт Float32 TFLite (с защитой от ограничения Google LiteRT на Windows)
    print("\n[2/3] Экспорт Float32 TFLite (для Android)...")
    try:
        f32_exported = model.export(format="tflite", imgsz=imgsz)
        f32_dest = target_dir / f"{model_pt.stem}_float32.tflite"
        shutil.copy2(f32_exported, f32_dest)
        print(f"  [+] УСПЕШНО: {f32_dest} ({f32_dest.stat().st_size / 1024 / 1024:.2f} МБ)")
    except AssertionError as e:
        print(f"  [i] На Windows Google LiteRT не поддерживает экспорт TFLite ({e}).")
        print("      -> Скинь этот best.pt агенту в чат, и он моментально сконвертирует его в TFLite на Linux!")
    except Exception as e:
        print(f"  [i] TFLite пропущен на Windows: {e}")

    # 5. Экспорт INT8 TFLite
    print("\n[3/3] Экспорт INT8 TFLite (для Hexagon NPU)...")
    try:
        int8_exported = model.export(format="tflite", int8=True, data=str(data_yaml), imgsz=imgsz)
        int8_dest = target_dir / f"{model_pt.stem}_int8.tflite"
        shutil.copy2(int8_exported, int8_dest)
        print(f"  [+] УСПЕШНО: {int8_dest} ({int8_dest.stat().st_size / 1024 / 1024:.2f} МБ)")
    except AssertionError as e:
        print(f"  [i] На Windows Google LiteRT не поддерживает экспорт INT8 TFLite ({e}).")
    except Exception as e:
        print(f"  [i] INT8 TFLite пропущен на Windows: {e}")

    # 6. Памятка для Android
    readme_path = target_dir / "README_APP_INTEGRATION.txt"
    readme_content = f"""ИНФОРМАЦИЯ ДЛЯ ИНТЕГРАЦИИ В ANDROID (STANDOFFCV):
------------------------------------------------------------
Модель: {model_name}
Входное разрешение (imgsz): {imgsz}x{imgsz}
Входной тензор: [1, 3, {imgsz}, {imgsz}] (float32, нормализация 0.0 - 1.0)
Выходной тензор: [1, 8, {anchors}] (float32)

Формат выходов:
  - 8 каналов:
    * 0..3: bounding box [cx, cy, w, h] в координатах {imgsz}
    * 4: скор Terrorist (0)
    * 5: скор Counter-Terrorist (1)
    * 6: скор Terrorist Head (2)
    * 7: скор Counter-Terrorist Head (3)
  - {anchors} боксов (НЕ 8400! При разрешении {imgsz} число анкоров = {anchors})

ВАЖНО: В Android детекторах не хардкодьте размер массива 8400!
Используйте динамическое определение: output[0][0].length
------------------------------------------------------------
"""
    readme_path.write_text(readme_content, encoding="utf-8")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", help="путь к best.pt (если не указан, берется из last_run.txt)")
    p.add_argument("--all", action="store_true", help="экспортировать все модели из last_runs.txt")
    p.add_argument("--data", default="dataset_v2/data.yaml")
    p.add_argument("--imgsz", type=int, default=960)
    p.add_argument("--out", default="exports")
    args = p.parse_args()

    models_to_export = []
    if args.all and Path("last_runs.txt").exists():
        lines = Path("last_runs.txt").read_text(encoding="utf-8").strip().splitlines()
        models_to_export = [Path(l.strip()) for l in lines if l.strip()]
    elif args.model:
        models_to_export = [Path(args.model)]
    elif Path("last_run.txt").exists():
        path_str = Path("last_run.txt").read_text(encoding="utf-8").strip()
        if path_str:
            models_to_export = [Path(path_str)]

    if not models_to_export:
        print("Ошибка: не указана модель для экспорта (--model) и не найден last_run.txt")
        return

    base_out = Path(args.out)
    for m in models_to_export:
        export_single_model(m, Path(args.data), args.imgsz, base_out)

    print("\n" + "=" * 75)
    print(f" ЭКСПОРТ ЗАВЕРШЕН! Файлы лежат в папке '{base_out}'")
    print("=" * 75)


if __name__ == "__main__":
    main()
