# chat-ozvuchka

**Локальная озвучка переписки по ролям: скриншоты или текст → WAV голосами Warcraft III.**

[![CI](https://github.com/jiglibuf/chat-ozvuchka/actions/workflows/ci.yml/badge.svg)](https://github.com/jiglibuf/chat-ozvuchka/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776ab.svg?logo=python&logoColor=white)](pyproject.toml)
[![Windows · Linux](https://img.shields.io/badge/platform-Windows%20%C2%B7%20Linux-0078d4.svg?logo=windows)](docs/DEPENDENCIES.md)
[![Offline](https://img.shields.io/badge/offline-local%20CPU-2ea043.svg)](docs/DEPENDENCIES.md)
[![Warcraft III voices](https://img.shields.io/badge/voices-Warcraft%20III-e6b450.svg)](voices.json)

* * *

**chat-ozvuchka** берёт скриншоты переписки (Telegram и похожие мессенджеры), обычный текст
или экспорт Telegram и озвучивает реплики по ролям: каждая сторона получает свой голос, а
на каждый исходный файл получается один WAV и расшифровка `.txt`. Всё считается локально на
CPU: OCR — RapidOCR (ONNX), синтез — Silero TTS (русский + английский), тембр — RVC с
25 голосами героев Warcraft III. Работает на Windows (10/11, 64-bit) и Linux — одни и те же
Python-скрипты, отличаются только установочный скрипт и обёртки `.cmd` / `.sh`.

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
- **Windows и Linux.** Одни и те же Python-скрипты; на Windows — `install.ps1` и обёртки
  `.cmd`, на Linux — `install.sh` и `.sh`. Консоль и пайпы принудительно в UTF-8.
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

- **Windows 10/11 (64-bit)** или Linux (проверено на Fedora 44), CPU без GPU;
- **64-bit Python 3.10** (под него собраны `torch 2.4.1+cpu` и `rvc-python 0.1.5`):
  `winget install Python.Python.3.10` на Windows или `sudo dnf install python3.10` на Linux;
  при установке на Windows отметьте «Add python.exe to PATH»;
- Linux: ещё компилятор для сборки `fairseq`/`pyworld` —
  `sudo dnf install gcc gcc-c++ python3.10-devel curl`; на Windows `fairseq` ставится
  готовым колесом, компилятор не нужен;
- ~4 ГБ на диске: `.venv` (~2.2 ГБ), модели Silero/RVC (~0.6 ГБ), OCR-модели (22 МБ) уже в
  репозитории;
- полный список пакетов, версий, моделей и ссылок — в
  [`docs/DEPENDENCIES.md`](docs/DEPENDENCIES.md).

### 2. Установка

**Windows (PowerShell):**

```powershell
git clone https://github.com/jiglibuf/chat-ozvuchka.git
cd chat-ozvuchka
.\install.ps1                     # .venv + пакеты + модели + голоса jaina, thrall
```

Если PowerShell не даёт запускать скрипты, выполните один раз
`powershell -ExecutionPolicy Bypass -File .\install.ps1` или
`Set-ExecutionPolicy -Scope Process Bypass` в этом окне. Варианты те же, что на Linux:
`-Voices grunt,thrall`, `-AllVoices`, `-NoVoices`, `-DepsOnly`.

**Linux/macOS:**

```sh
git clone https://github.com/jiglibuf/chat-ozvuchka.git
cd chat-ozvuchka
./install.sh                      # .venv + пины из requirements.txt + модели + голоса jaina,thrall
```

Другие варианты (Linux):

```sh
./install.sh --voices grunt,thrall    # выбрать голоса
./install.sh --all-voices             # все 25 голосов (~3 ГБ)
./install.sh --no-voices              # без голосов, потом: ./tools/wc3 -d jaina
./install.sh --deps-only              # только venv и пакеты
```

Если `huggingface.co` недоступен, загрузка голосов и базовых моделей RVC автоматически
уйдёт на `hf-mirror.com`; свой адрес можно задать через `HF_ENDPOINT`.
Установка занимает 5–15 минут (основное время — сборка колеса `fairseq` на Linux).

### 3. Проверка

```powershell
.\tools\wc3.cmd -l      # 25 голосов и статус загрузки
.\tools\smoke.cmd       # say → wc3 → ozvuch на тестовом скриншоте (~1.5 мин)
```

На Linux/macOS — то же самое: `./tools/wc3 -l`, `./tools/smoke.sh`.

### 4. Озвучка переписки

Windows:

```powershell
.\tools\ozvuch.cmd samples\real1.png                    # два случайных голоса
.\tools\ozvuch.cmd samples\real1.png --voices jaina,thrall --pitch 0
.\tools\ozvuch.cmd C:\скриншоты --seed 7                # папка → out\<имя>.wav на каждый файл
.\tools\ozvuch.cmd chat.txt --voices grunt,jaina        # текст, telegram result.json, html-экспорт
```

Linux/macOS — те же команды через `./tools/ozvuch`. Готовый WAV и расшифровка:
`out/<имя>.wav`, `out/<имя>.txt` (на Windows — `out\<имя>.wav`, `out\<имя>.txt`).

### 5. Голос и текст отдельно

```powershell
.\tools\say.cmd "Привет! Работал с 1С и SQL." aidar out.wav   # локальный Silero (aidar, baya, kseniya, eugene, xenia)
.\tools\wc3.cmd "За Орду!" thrall out.wav                      # Silero → голос Тралла
.\tools\wc3.cmd -f out.wav jaina jaina.wav                     # конвертировать готовый WAV
.\tools\wc3.cmd -p 2 -f out.wav thrall thrall_high.wav         # сдвиг тона на +2 полутона
.\tools\wc3.cmd -d thrall                                      # скачать голос героя
```

На Linux/macOS: `./tools/say …`, `./tools/wc3 …`.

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
| `OZVUCH_PYTHON` | интерпретатор с зависимостями (обёртки `.sh`) | `.venv/bin/python` |
| `OZVUCH_VOICES_DIR` | каталог с моделями голосов | `models/voices` |
| `HF_ENDPOINT` | зеркало Hugging Face для голосов и базовых моделей RVC | `https://huggingface.co` (фолбэк — `https://hf-mirror.com`) |

На Windows обёртки `tools\*.cmd` запускают `.venv\Scripts\python.exe` напрямую; вручную то же
самое — `.venv\Scripts\python.exe ozvuch.py …`.

Каталог и файлы:

```
ozvuch.py, ocr.py, parsers.py     входной конвейер: OCR, фильтры шума, роли
voice_tts.py, tts_batch.py        Silero TTS + нормализация текста (LEXICON, LATIN_LETTERS)
rvc_convert.py, rvc_batch.py      RVC-конвертация, загрузка голосов, voices.json (25 голосов)
say.py, wc3.py, compat.py         CLI синтеза и голосов героев; UTF-8 в консоли Windows
models/ocr/                       ONNX-модели PP-OCRv6 (лежат в git)
models/silero/, models/rvc/       модели Silero и служебные RVC (качает bootstrap.py)
models/voices/                    модели голосов Warcraft III (качает bootstrap.py / wc3 -d)
tools/                            bootstrap.py, smoke.py, make_sample.py, обёртки .sh и .cmd
tests/                            unittest-тесты парсеров и CLI (stdlib)
docs/                             DEPENDENCIES.md, architecture.svg
install.sh · install.ps1          установка окружения на Linux/macOS и на Windows
```

## Разработка

```sh
python -m unittest discover -s tests -t . -v      # 14 тестов парсеров и CLI (stdlib)
python -m compileall -q ozvuch.py ocr.py voice_tts.py rvc_convert.py say.py wc3.py compat.py tts_batch.py rvc_batch.py parsers.py tools
./tools/smoke.sh                                  # сквозная проверка (нужны .venv и голоса)
```

CI запускает тесты и `compileall` на Python 3.10 и 3.14, под Ubuntu и Windows
(`.github/workflows/ci.yml`).

Вопросы и баги — в [Issues](https://github.com/jiglibuf/chat-ozvuchka/issues); перед PR
загляните в [CONTRIBUTING.md](CONTRIBUTING.md). История версий — [CHANGELOG.md](CHANGELOG.md).

## Диагностика

- **Голос не найден:** `wc3 -l` показывает «загружен» / «—»; докачать — `wc3 -d <голос>`.
- **OCR не распознал текст:** посмотрите распознанные строки — `ozvuch shot.png
  --keep-temp` печатает роли и путь к промежуточным файлам; для отладки OCR отдельно:
  `.venv/bin/python ocr.py --debug shot.png` (Windows:
  `.venv\Scripts\python.exe ocr.py --debug shot.png`).
- **Аббревиатура читается не так:** добавьте её в `LEXICON` в `voice_tts.py` (ключ —
  строчными) и проверьте нормализацию:
  `.venv/bin/python -c "import voice_tts as v; print(v.normalize_text('1С и SQL'))"`.
- **Скриншоты для теста OCR:** `python tools/make_sample.py` пересоздаёт
  `samples/chat_light.png` и `samples/chat_dark.png` (нужен `pillow`).
- **Долгая загрузка моделей RVC:** проверьте сеть до `huggingface.co` или задайте
  `HF_ENDPOINT=https://hf-mirror.com`.
- **Windows: PowerShell не запускает install.ps1** — это политика ExecutionPolicy:
  `powershell -ExecutionPolicy Bypass -File .\install.ps1`.
- **Windows: первый запуск долгий, антивирус ругается** — Defender сканирует большие
  `.pth`/`.pt`/`.onnx` из `models/`; исключите папку проекта из проверки в реальном
  времени, если запуски заметно медленнее, чем на Linux.
- **Аудио слишком тихое/громкое:** громкость реплик выравнивается по пику при сборке;
  для отдельных реплик используйте `--keep-temp` и смотрите промежуточные WAV.

## Лицензия

[MIT](LICENSE) © 2026 Lev Sheremet

Голоса Warcraft III — коллекция
[`Warlock700/rvc-warcraft-iii-voices`](https://huggingface.co/collections/Warlock700/rvc-warcraft-iii-voices),
OCR-модели — `metrika-labs/PP-OCRv6_*`, синтез — Silero TTS. Права на игровые образы и
названия принадлежат их владельцам; проект некоммерческий и предназначен для личных
видео-озвучек.
