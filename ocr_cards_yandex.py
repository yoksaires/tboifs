"""
OCR карточек через Yandex Cloud Vision.

Что делает:
- Берёт картинки из папки (по умолчанию: server/database/images_cards/images)
- Отправляет в Yandex Vision API (TEXT_DETECTION)
- Собирает распознанный текст и сохраняет в JSONL: ocr_out_cards_yandex.jsonl

Нужны две вещи:
- API‑ключ Яндекс.Клауда
- ID каталога (folderId), в котором включён Vision

Переменные окружения:
- YC_VISION_API_KEY  — API‑ключ
- YC_FOLDER_ID       — ID каталога
"""

from __future__ import annotations

import argparse
import base64
import json
import os
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterable, Optional

import requests


API_ENDPOINT = "https://vision.api.cloud.yandex.net/vision/v1/batchAnalyze"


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
  # Имя файла без расширения: b2-blue_baby.jpg -> b2-blue_baby
  return p.stem


def guess_title(text: str) -> Optional[str]:
  for line in (ln.strip() for ln in text.splitlines()):
    if line:
      return line[:120]
  return None


def call_yc_vision_ocr(api_key: str, folder_id: str, image_bytes: bytes) -> str:
  headers = {
    "Authorization": f"Api-Key {api_key}",
    "Content-Type": "application/json",
  }

  content_b64 = base64.b64encode(image_bytes).decode("utf-8")

  body = {
    "folderId": folder_id,
    "analyze_specs": [
      {
        "content": content_b64,
        "features": [
          {
            "type": "TEXT_DETECTION",
            "text_detection_config": {
              # Основные языки наших карт
              "language_codes": ["en", "ru"]
            },
          }
        ],
      }
    ],
  }

  resp = requests.post(API_ENDPOINT, headers=headers, data=json.dumps(body))
  resp.raise_for_status()
  data = resp.json()

  # Формат ответа Vision: results[0].results[0].textDetection...
  try:
    text_detection = (
      data["results"][0]["results"][0]["textDetection"]
    )
  except (KeyError, IndexError) as e:
    raise RuntimeError(f"Unexpected YC Vision response format: {e}, data={data!r}")

  # Собираем все строки текста
  lines: list[str] = []
  for page in text_detection.get("pages", []):
    for block in page.get("blocks", []):
      for line in block.get("lines", []):
        fragments = line.get("fragments", [])
        line_text = "".join(frag.get("text", "") for frag in fragments).strip()
        if line_text:
          lines.append(line_text)

  return "\n".join(lines)


def main() -> None:
  parser = argparse.ArgumentParser()
  parser.add_argument("--input", type=str, default=str(Path("server/database/images_cards/images")))
  parser.add_argument("--glob", type=str, default="*.jpg")
  parser.add_argument("--out", type=str, default=str(Path("ocr_out_cards_yandex.jsonl")))
  parser.add_argument("--limit", type=int, default=0, help="0 = без лимита")
  parser.add_argument("--min-chars", type=int, default=20, help="минимум символов OCR, чтобы сохранить")
  args = parser.parse_args()

  input_dir = Path(args.input)
  if not input_dir.exists():
    raise SystemExit(f"Input dir not found: {input_dir}")

  api_key = os.environ.get("YC_VISION_API_KEY")
  folder_id = os.environ.get("YC_FOLDER_ID")

  if not api_key or not folder_id:
    raise SystemExit(
      "Нужно задать переменные окружения YC_VISION_API_KEY и YC_FOLDER_ID.\n"
      "Пример (PowerShell):\n"
      '  setx YC_VISION_API_KEY "ваш_api_ключ"\n'
      '  setx YC_FOLDER_ID "id_каталога"\n'
      "Затем перезапусти терминал."
    )

  out_path = Path(args.out)
  count = 0
  saved = 0

  with out_path.open("w", encoding="utf-8") as f:
    for img_path in iter_images(input_dir, args.glob):
      count += 1
      if args.limit and count > args.limit:
        break

      try:
        image_bytes = img_path.read_bytes()
        text = call_yc_vision_ocr(api_key, folder_id, image_bytes)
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



