"""
OCR для карточек Isaac Four Souls через Google Cloud Vision.

Задача: по картинке карты получить распознанный текст, чтобы не заполнять всё руками в Card Editor.

Что делает скрипт:
- берёт изображения из папки (по умолчанию: server/database/images_cards/images)
- отправляет в Google Cloud Vision OCR (document_text_detection)
- сохраняет результат в JSONL + (опционально) вытаскивает "примерный" заголовок/описание

Важно:
- Это ВНЕ игрового кода и НЕ трогает сервер/клиент.
- Ключи и приватные данные в репозиторий не добавляем.

Установка:
  python -m venv .venv
  .venv\\Scripts\\activate
  pip install -r ocr_cards_gcv.requirements.txt

Настройка Google Cloud:
  1) Создай проект в Google Cloud
  2) Включи API "Cloud Vision API"
  3) Создай Service Account и скачай JSON ключ
  4) Укажи переменную окружения:
     setx GOOGLE_APPLICATION_CREDENTIALS "F:\\path\\to\\gcv-key.json"

Запуск (пример):
  python ocr_cards_gcv.py --input "F:\\TBOIFS\\server\\database\\images_cards\\images" --glob "*.jpg" --limit 20
"""

from __future__ import annotations

import argparse
import json
import os
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional, Iterable

from google.cloud import vision  # type: ignore


@dataclass
class OcrResult:
    file: str
    card_id: str
    text: str
    title_guess: Optional[str] = None
    first_lines: Optional[list[str]] = None


def iter_images(input_dir: Path, glob_pattern: str) -> Iterable[Path]:
    yield from sorted(input_dir.glob(glob_pattern))


def card_id_from_filename(p: Path) -> str:
    # Твои файлы сейчас выглядят как "b2-blue_baby.jpg" или "10th-keeper's_resting_place.jpg"
    return p.stem


def guess_title(text: str) -> Optional[str]:
    # Супер-простой эвристический "заголовок": первая непустая строка
    for line in (ln.strip() for ln in text.splitlines()):
        if line:
            # Иногда OCR пишет капсом, иногда с мусором — лучше оставить как есть для ручной правки.
            return line[:120]
    return None


def ocr_image(client: vision.ImageAnnotatorClient, image_path: Path) -> str:
    content = image_path.read_bytes()
    image = vision.Image(content=content)
    response = client.document_text_detection(image=image)
    if response.error and response.error.message:
        raise RuntimeError(f"GCV OCR error for {image_path.name}: {response.error.message}")
    annotation = response.full_text_annotation
    return annotation.text if annotation and annotation.text else ""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=str, default=str(Path("server/database/images_cards/images")))
    parser.add_argument("--glob", type=str, default="*.jpg")
    parser.add_argument("--out", type=str, default=str(Path("ocr_out_cards.jsonl")))
    parser.add_argument("--limit", type=int, default=0, help="0 = без лимита")
    parser.add_argument("--min-chars", type=int, default=20, help="минимум символов OCR, чтобы сохранить")
    args = parser.parse_args()

    input_dir = Path(args.input)
    if not input_dir.exists():
        raise SystemExit(f"Input dir not found: {input_dir}")

    # Попросим пользователя проверить переменную — иначе google lib бросит неочевидную ошибку.
    if not os.environ.get("GOOGLE_APPLICATION_CREDENTIALS"):
        raise SystemExit(
            "Не задана переменная GOOGLE_APPLICATION_CREDENTIALS.\n"
            "Пример (Windows):\n"
            '  setx GOOGLE_APPLICATION_CREDENTIALS "F:\\\\path\\\\to\\\\gcv-key.json"\n'
            "Затем перезапусти терминал."
        )

    client = vision.ImageAnnotatorClient()

    out_path = Path(args.out)
    count = 0
    saved = 0

    with out_path.open("w", encoding="utf-8") as f:
        for img_path in iter_images(input_dir, args.glob):
            count += 1
            if args.limit and count > args.limit:
                break

            try:
                text = ocr_image(client, img_path)
            except Exception as e:
                rec = OcrResult(
                    file=str(img_path),
                    card_id=card_id_from_filename(img_path),
                    text="",
                    title_guess=None,
                    first_lines=[f"OCR_ERROR: {type(e).__name__}: {e}"],
                )
                f.write(json.dumps(asdict(rec), ensure_ascii=False) + "\n")
                continue

            if len(text.strip()) < args.min_chars:
                continue

            lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
            rec = OcrResult(
                file=str(img_path),
                card_id=card_id_from_filename(img_path),
                text=text,
                title_guess=guess_title(text),
                first_lines=lines[:8],
            )
            f.write(json.dumps(asdict(rec), ensure_ascii=False) + "\n")
            saved += 1

    print(f"Done. scanned={count}, saved={saved}, out={out_path}")


if __name__ == "__main__":
    main()



