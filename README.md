# YOLO11 CS-Detector (T / CT / Heads) для OnePlus 15

Детектор персонажей Counter-Strike на YOLO11 для запуска на телефоне (Hexagon NPU, Snapdragon 8 Elite Gen 5).

## Классы

| id | Класс |
|----|-------|
| 0 | Terrorist |
| 1 | Counter-Terrorist |
| 2 | Terrorist Head |
| 3 | Counter-Terrorist Head |

## Текущее состояние

- `yolo11_tflite_models.zip` — первая версия моделей (`yolo11n_int8`, `yolo11s_int8`), обучена на 201 кадре из **одного** видео, int8, вход 640×640.
- Датасет: релиз `efghj` → `dataset.zip` (473 МБ). Известные ограничения: один видео-источник, ~28% боксов < 16 px (дальние цели).
- Второй датасет (v2): `clean_photos` на ПК, ~350 фото (старые + новые сцены) — собирается скриптом ниже.

## Пайплайн обучения новой модели (на ПК с GPU)

```bash
pip install -r requirements.txt
python -c "import torch; print(torch.cuda.is_available())"   # должно быть True
```

1. **Собрать датасет** из папки с LabelMe-разметкой (.json рядом с фото):

   ```bash
   python prepare_dataset.py "C:\Users\Timur\Desktop\clean_photos" dataset_v2 35
   ```

   Старые кадры (одно видео) целиком идут в train; последние 35 новых фото — в val
   (честная проверка на новых сценах). Смотри в отчёте строки
   «БЕЗ разметки» (недоразмеченные фото!) и «НЕИЗВЕСТНЫЕ имена классов».

2. **Обучить** (transfer learning с COCO-весов, ~10–20 мин):

   ```bash
   python train.py --data dataset_v2/data.yaml
   ```

3. **Экспортировать int8 и проверить просадку качества:**

   ```bash
   python export_int8.py --model runs/cs_v2/weights/best.pt --data dataset_v2/data.yaml
   ```

   Для полного int8 (int8-вход под Hexagon NPU): `pip install tensorflow` перед экспортом,
   либо Qualcomm AI Hub (компиляция под Snapdragon 8 Elite Gen 5).

## Запуск на телефоне (важно)

- Выход модели `1×8×8400`, **без встроенного NMS**: transpose → порог по confidence → NMS делается в приложении.
- Для Hexagon NPU нужен полный int8 (int8-вход) + QNN delegate (Qualcomm AI Engine Direct) или сборка через AI Hub. Обычный tflite-экспорт Ultralytics имеет float32-вход и на NPU почти не ускоряется.
- Вход: 640×640, RGB, нормализация 0–1.

## Метрики

| Версия | Датасет | mAP50 | mAP50-95 | Комментарий |
|--------|---------|-------|----------|-------------|
| v1 (n/s) | 201 кадр, 1 видео | ? | ? | val из того же видео — завышен |
| v2 | +150 новых фото | _заполнить после прогона_ | | val на новых сценах — честный |

## Заметки

- Лицензия: Ultralytics — AGPL-3.0; производные модели подпадают под неё (для закрытого продукта нужна Enterprise).
- Датасеты и веса — в релизах GitHub, не в git (бинарники раздувают историю).
