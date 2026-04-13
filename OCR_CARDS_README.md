## OCR карточек по изображениям (Google Cloud Vision)

Цель: распознавать текст с изображений карт, чтобы не заполнять всё вручную через `card-editor.html`.

Скрипт: `ocr_cards_gcv.py` (лежит в корне проекта `TBOIFS`).

### 1) Подготовка (Google Cloud)

- Создай проект в Google Cloud
- Включи **Cloud Vision API**
- Создай **Service Account** и скачай JSON ключ
- Задай переменную окружения (Windows):

```powershell
setx GOOGLE_APPLICATION_CREDENTIALS "F:\path\to\gcv-key.json"
```

Закрой/открой терминал заново, чтобы переменная подхватилась.

### 2) Установка зависимостей

```powershell
cd F:\TBOIFS
python -m venv .venv
.venv\Scripts\activate
pip install -r ocr_cards_gcv.requirements.txt
```

### 3) Запуск OCR

По умолчанию входная папка уже настроена на:
`server/database/images_cards/images`

Пример:

```powershell
cd F:\TBOIFS
.venv\Scripts\activate
python ocr_cards_gcv.py --limit 20
```

Результат: файл `ocr_out_cards.jsonl` в корне.

### 4) Формат результата

`ocr_out_cards.jsonl` — это JSON Lines, по одной записи на строку:

- `card_id`: берётся из имени файла (без расширения), например `b2-blue_baby`
- `text`: полный распознанный текст
- `title_guess`: грубая эвристика (первая непустая строка)
- `first_lines`: первые строки для быстрого просмотра

### 5) Дальше

Можно сделать следующий шаг:
- автозаполнение Card Editor (вставка в поля)
- или генерацию `cards.json` из OCR + ручная правка



