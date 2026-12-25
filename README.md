# chat-ozvuchka

**Локальная озвучка переписки по ролям: скриншоты или текст → WAV голосами Warcraft III.**

[![CI](https://github.com/jiglibuf/chat-ozvuchka/actions/workflows/ci.yml/badge.svg)](https://github.com/jiglibuf/chat-ozvuchka/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776ab.svg?logo=python&logoColor=white)](pyproject.toml)
[![Offline](https://img.shields.io/badge/offline-local%20CPU-2ea043.svg)](docs/DEPENDENCIES.md)
[![Warcraft III voices](https://img.shields.io/badge/voices-Warcraft%20III-e6b450.svg)](voices.json)

* * *

**chat-ozvuchka** берёт скриншоты переписки (Telegram и похожие мессенджеры), обычный текст
или экспорт Telegram и озвучивает реплики по ролям: каждая сторона получает свой голос, а
на каждый исходный файл получается один WAV и расшифровка `.txt`. Всё считается локально на
CPU: OCR — RapidOCR (ONNX), синтез — Silero TTS (русский + английский), тембр — RVC с
25 голосами героев Warcraft III.

[![Схема: источники → OCR → роли → нормализация → Silero → RVC → WAV](docs/architecture.svg)](docs/architecture.svg)

## Возможности

- **Один файл — один WAV.** Папка со скриншотами или текстами → `out/<имя>.wav` +
  `out/<имя>.txt` для каждого исходника; реплики склеиваются по порядку с паузами.
- **Роли по стороне пузыря.** Левый пузырь — первый голос, правый — второй. В `.txt`,
  `result.json` и HTML-экспорте роли берутся из имён собеседников.
- **Два случайных или заданных голоса.** Без `--voices` на каждый запуск выбираются два
  случайных голоса WC3 (`--seed` делает выбор повторяемым); `--voices jaina,thrall` задаёт
  пару вручную.
- **25 голосов Warcraft III.** Орки, люди, нежить, эльфы и рассказчик — качаются с
  Hugging Face по одному (`wc3 -d`) или все разом.
- **Локальный OCR.** RapidOCR + PP-OCRv6 (детектор + кириллическое распознавание) на CPU;
  шум интерфейса (кнопки, статусы, имена в шапке) отфильтровывается, дубли склеиваются.
- **Аббревиатуры читаются по-человечески.** До синтеза текст проходит NLP-нормализацию
  (`ru-normalizr`) и расширяемый словарь: `1С → один эс`, `API → эй пи ай`,
  `SQL → эс кью эл`, `ООО → о о о`, `25 млн руб. → двадцать пять миллионов рублей`.
- **Русский и английский.** Кириллица идёт в `v5_5_ru`, латиница — в `v3_en`
  (`--pitch` сдвигает тон RVC).
- **Офлайн.** Сеть нужна только на установке (пакеты, модели, голоса). Дальше — без сети.

## Как это работает

1. **Источник.** Скриншот распознаётся RapidOCR отдельным процессом (ONNX, CPU), пузыри
   сортируются по вертикали, сторона пузыря (центр по X) задаёт роль. Текст, `result.json`
   и HTML-экспорт Telegram разбирает `parsers.py` (только стандартная библиотека).
2. **Нормализация.** `voice_tts.normalize_text()`: `ru-normalizr` для чисел, дат, инициалов
   и аббревиатур + собственный `LEXICON` (бренды, смешанные аббревиатуры, склейка предлога
   после OCR вроде `с1С`) + чтение латинских аббревиатур 2–6 букв по буквам. Затем текст
   делится на кириллицу и латиницу.
3. **Синтез.** Silero TTS (`models/silero/v5_5_ru.pt`, `models/silero/v3_en.pt`) выдаёт
   нейтральный WAV на каждую реплику.
4. **Голос.** `rvc_python` конвертирует тембр в выбранный голос героя (`.pth` + `.index`,
   F0 — `rmvpe`, эмбеддинги — `hubert_base`).
5. **Сборка.** Реплики склеиваются с паузой 0.35 с, пик нормализуется, рядом с WAV
   пишется `.txt` с назначенными голосами.

## Быстрый старт

### 1. Что нужно

- Linux (проверено на Fedora 44), CPU без GPU;
- `python3.10`, `curl` и компилятор для сборки `fairseq`/`pyworld`:
  `sudo dnf install python3.10 gcc gcc-c++ python3.10-devel curl`;
- ~4 ГБ на диске: `.venv` (~2.2 ГБ), модели Silero/RVC (~0.6 ГБ), OCR-модели уже в
  репозитории.
- Полный список пакетов, версий, моделей и ссылок — в
  [`docs/DEPENDENCIES.md`](docs/DEPENDENCIES.md).

### 2. Установка

```sh
git clone https://github.com/jiglibuf/chat-ozvuchka.git
cd chat-ozvuchka
./install.sh                      # .venv + пины из requirements.txt + модели + голоса jaina,thrall
```

Другие варианты:

```sh
./install.sh --voices grunt,thrall    # выбрать голоса
./install.sh --all-voices             # все 25 голосов (~3 ГБ)
./install.sh --no-voices              # без голосов, потом: ./tools/wc3 -d jaina
./install.sh --deps-only              # только venv и пакеты
```

Если `huggingface.co` недоступен, загрузка автоматически уйдёт на `hf-mirror.com`; свой
адрес можно задать через `HF_ENDPOINT`.

### 3. Проверка

```sh
./tools/wc3 -l          # 25 голосов и статус загрузки
./tools/smoke.sh        # say → wc3 → ozvuch на тестовом скриншоте (~1.5 мин)
```

### 4. Озвучка переписки

```sh
./tools/ozvuch samples/real1.png                    # два случайных голоса
./tools/ozvuch samples/real1.png --voices jaina,thrall --pitch 0
./tools/ozvuch ~/скриншоты/ --seed 7                # папка → out/<имя>.wav на каждый файл
./tools/ozvuch chat.txt --voices grunt,jaina        # текст, telegram result.json, html-экспорт
```

Готовый WAV и расшифровка: `out/<имя>.wav`, `out/<имя>.txt`.

### 5. Голос и текст отдельно

```sh
./tools/say "Привет! Работал с 1С и SQL." aidar out.wav   # локальный Silero (aidar, baya, kseniya, eugene, xenia)
./tools/wc3 "За Орду!" thrall out.wav                      # Silero → голос Тралла
./tools/wc3 -f out.wav jaina jaina.wav                     # конвертировать готовый WAV
./tools/wc3 -p 2 -f out.wav thrall thrall_high.wav         # сдвиг тона на +2 полутона
./tools/wc3 -d thrall                                      # скачать голос героя
```

## Команды и параметры

**`ozvuch <папка|файлы...>`**

| Параметр | Назначение |
| --- | --- |
| `--voices`, `-v` `v1,v2` | голоса через запятую: первый — «слева»/1-й собеседник, второй — «справа»/2-й |
| `--pitch N` | сдвиг тона RVC в полутонах (по умолчанию `0`) |
| `--seed N` | зерно случайного выбора голосов |
| `--out`, `-o` путь | файл `.wav` (для одного исходника) или папка; по умолчанию `out/` |
| `--keep-temp` | не удалять промежуточные WAV и `jobs.json` |

**`wc3`**

| Команда | Действие |
| --- | --- |
| `wc3 -l` | список 25 голосов (загружен / нет) |
| `wc3 "текст" [голос] [out.wav]` | синтез Silero → RVC-голос (по умолчанию `thrall`) |
| `wc3 -f in.wav <голос> [out.wav]` | конвертировать готовый WAV без синтеза |
| `wc3 -p N ...` | сдвинуть тон на N полутонов |
| `wc3 -d <голос>` | скачать модель голоса с Hugging Face |

**`say`**

```sh
say "текст" [aidar|baya|kseniya|eugene|xenia] [out.wav]     # по умолчанию aidar, out.wav
say -l                                                      # список голосов Silero
```

**Переменные окружения**

| Переменная | Назначение | По умолчанию |
| --- | --- | --- |
| `OZVUCH_PYTHON` | интерпретатор с зависимостями | `.venv/bin/python` |
| `OZVUCH_VOICES_DIR` | каталог с моделями голосов | `models/voices` |
| `HF_ENDPOINT` | зеркало Hugging Face для голосов и базовых моделей RVC | `https://huggingface.co` (фолбэк — `https://hf-mirror.com`) |

Каталог и файлы:

```
ozvuch.py, ocr.py, parsers.py     входной конвейер: OCR, фильтры шума, роли
voice_tts.py, tts_batch.py        Silero TTS + нормализация текста (LEXICON, LATIN_LETTERS)
rvc_convert.py, rvc_batch.py      RVC-конвертация, загрузка голосов, voices.json (25 голосов)
models/ocr/                       ONNX-модели PP-OCRv6 (лежат в git)
models/silero/, models/rvc/       модели Silero и служебные RVC (качает install.sh)
models/voices/                    модели голосов Warcraft III (качает wc3 -d)
tools/                            ozvuch, wc3, say, smoke.sh, make_sample.py
tests/                            unittest-тесты разбора источников
docs/                             DEPENDENCIES.md, architecture.svg
install.sh                        установка всего окружения
```

## Разработка

```sh
python3 -m unittest discover -s tests -t . -v      # 8 тестов парсеров (stdlib)
python3 -m compileall -q ozvuch.py ocr.py voice_tts.py rvc_convert.py tts_batch.py rvc_batch.py parsers.py tools
./tools/smoke.sh                                   # сквозная проверка (нужны .venv и голоса)
```

CI запускает тесты и `compileall` на Python 3.10 и 3.14 (`.github/workflows/ci.yml`).

Вопросы и баги — в [Issues](https://github.com/jiglibuf/chat-ozvuchka/issues); перед PR
загляните в [CONTRIBUTING.md](CONTRIBUTING.md). История версий — [CHANGELOG.md](CHANGELOG.md).

## Диагностика

- **Голос не найден:** `./tools/wc3 -l` показывает «загружен» / «—»; докачать —
  `./tools/wc3 -d <голос>`.
- **OCR не распознал текст:** посмотрите распознанные строки — `./tools/ozvuch shot.png
  --keep-temp` печатает роли и путь к промежуточным файлам; для отладки OCR отдельно:
  `.venv/bin/python ocr.py --debug shot.png`.
- **Аббревиатура читается не так:** добавьте её в `LEXICON` в `voice_tts.py` (ключ —
  строчными) и проверьте нормализацию:
  `.venv/bin/python -c "import voice_tts as v; print(v.normalize_text('1С и SQL'))"`.
- **Скриншоты для теста OCR:** `./tools/make_sample.py` пересоздаёт `samples/chat_light.png`
  и `samples/chat_dark.png` (нужен `pillow`).
- **Долгая загрузка моделей RVC:** проверьте сеть до `huggingface.co` или задайте
  `HF_ENDPOINT=https://hf-mirror.com`.
- **Аудио слишком тихое/громкое:** громкость реплик выравнивается по пику при сборке;
  для отдельных реплик используйте `--keep-temp` и смотрите промежуточные WAV.

## Лицензия

[MIT](LICENSE) © 2026 Lev Sheremet

Голоса Warcraft III — коллекция
[`Warlock700/rvc-warcraft-iii-voices`](https://huggingface.co/collections/Warlock700/rvc-warcraft-iii-voices),
OCR-модели — `metrika-labs/PP-OCRv6_*`, синтез — Silero TTS. Права на игровые образы и
названия принадлежат их владельцам; проект некоммерческий и предназначен для личных
видео-озвучек.
