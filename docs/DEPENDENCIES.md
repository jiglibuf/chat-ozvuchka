# Зависимости и установка

Всё, что нужно для работы `chat-ozvuchka`: системные требования, Python-пакеты с точными
версиями, файлы моделей и откуда они берутся. Проект рассчитан на Linux, CPU, без GPU.

## 1. Что нужно поставить один раз

| Что | Зачем | Как поставить (Fedora) |
| --- | --- | --- |
| Python **3.10** | под него собраны колёса `torch 2.4.1+cpu` и `rvc-python 0.1.5` | `sudo dnf install python3.10` (или `uv python install 3.10`) |
| `gcc`, `gcc-c++`, `python3.10-devel` | `pip` собирает из исходников `fairseq` и `pyworld` (зависимости `rvc-python`) | `sudo dnf install gcc gcc-c++ python3.10-devel` |
| `curl` | загрузка моделей в `install.sh` | `sudo dnf install curl` |
| ~4 ГБ на диске | 1 venv (~2.2 ГБ с torch) + модели (~1 ГБ) + все голоса (~3 ГБ, опционально) | — |
| `uv` (необязательно) | ставятся пины в разы быстрее `pip` | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |

`ffmpeg`, `sox`, браузер, GPU и Tesseract **не нужны**: OCR работает на ONNX, RVC-инференс
читает WAV напрямую, синтез идёт на CPU.

## 2. Python-пакеты (`requirements.txt`)

Точные версии проверены на Python 3.10 (Linux x86_64). Все пакеты — только из `requirements.txt`;
`torch`/`torchaudio` берутся из индекса PyTorch CPU (`https://download.pytorch.org/whl/cpu`).

| Пакет | Версия | Роль в проекте |
| --- | --- | --- |
| `torch` | `2.4.1+cpu` | инференс Silero TTS и RVC |
| `torchaudio` | `2.4.1+cpu` | загрузка/сохранение WAV в RVC-пайплайне |
| `rvc-python` | `0.1.5` | конвертация тембра (RVC v2) в голоса Warcraft III; подтягивает `faiss-cpu`, `fairseq`, `librosa`, `pyworld` и др. |
| `numpy` | `1.23.5` | массивы сэмплов; версия подобрана под `rvc-python` |
| `rapidocr` | `3.10.1` | OCR-движок (детектор + распознаватель PP-OCRv6) |
| `onnxruntime` | `1.23.2` | CPU-инференс OCR-моделей |
| `pillow` | `12.3.0` | чтение PNG/JPG, синтетические скриншоты в `tools/make_sample.py` |
| `ru-normalizr` | `1.3.0` | NLP-нормализация русского текста: числа, даты, аббревиатуры, инициалы |
| `requests` | `2.34.2` | загрузка голосов героев с Hugging Face |
| `setuptools` | `<81` | нужен `pkg_resources` внутри зависимостей `rvc-python` |

Установка вручную (без `install.sh`):

```sh
python3.10 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install \
  --extra-index-url https://download.pytorch.org/whl/cpu \
  -r requirements.txt
```

С `uv` то же самое быстрее:

```sh
uv venv --python python3.10 .venv
uv pip install --python .venv/bin/python \
  --extra-index-url https://download.pytorch.org/whl/cpu \
  -r requirements.txt
```

## 3. Файлы моделей

| Файл | Размер | Откуда | Кто качает |
| --- | --- | --- | --- |
| `models/ocr/PP-OCRv6_det_small.onnx` | 9.9 МБ | [metrika-labs/PP-OCRv6_small_det_onnx](https://huggingface.co/metrika-labs/PP-OCRv6_small_det_onnx) | **лежит в репозитории** |
| `models/ocr/PP-OCRv6_rec_small_cyrillic.onnx` | 12.5 МБ | [metrika-labs/PP-OCRv6_small_rec_cyrillic_onnx](https://huggingface.co/metrika-labs/PP-OCRv6_small_rec_cyrillic_onnx) | **лежит в репозитории** |
| `models/silero/v5_5_ru.pt` | 145 МБ | `https://models.silero.ai/models/tts/ru/v5_5_ru.pt` | `install.sh` |
| `models/silero/v3_en.pt` | 57 МБ | `https://models.silero.ai/models/tts/en/v3_en.pt` | `install.sh` |
| `models/rvc/hubert_base.pt` | 190 МБ | `Daswer123/RVC_Base` на Hugging Face | `install.sh` |
| `models/rvc/rmvpe.pt` | 181 МБ | `Daswer123/RVC_Base` на Hugging Face | `install.sh` |
| `models/voices/<репо>/*.pth` + `*.index` | ~120 МБ на голос, 25 голосов ≈ 3 ГБ | [коллекция `Warlock700/rvc-warcraft-iii-voices`](https://huggingface.co/collections/Warlock700/rvc-warcraft-iii-voices) | `wc3 -d <голос>` / `install.sh --voices` / `--all-voices` |

Служебные модели RVC (`hubert_base.pt`, `rmvpe.pt`) кладутся в `models/rvc/`, а `install.sh`
делает на них симлинки внутри пакета `rvc_python` (`base_model/` и `lib/base_model/`) — при
переустановке пакета достаточно повторить `./install.sh` ещё раз (он не перекачивает то, что
уже лежит).

Голоса героев хранятся в `models/voices/`. Если модели голосов уже есть в другом месте,
можно указать каталог переменной `OZVUCH_VOICES_DIR`.

### Зеркало Hugging Face

Если `huggingface.co` недоступен, модели RVC и голоса качаются с зеркала автоматически
(фолбэк — `https://hf-mirror.com`). Можно задать свой адрес:

```sh
HF_ENDPOINT=https://hf-mirror.com ./install.sh --voices jaina,thrall
```

Silero-модели качаются с `models.silero.ai`; при желании файлы `v5_5_ru.pt` и `v3_en.pt`
можно перенести на машину вручную в `models/silero/`.

## 4. Один шаг — `install.sh`

```sh
./install.sh                      # venv + пакеты + модели + голоса jaina,thrall
./install.sh --voices grunt,thrall
./install.sh --all-voices         # все 25 голосов (≈3 ГБ)
./install.sh --no-voices          # только окружение, голоса потом: wc3 -d <голос>
./install.sh --deps-only          # только venv и pip-пакеты
```

Скрипт идемпотентен: уже скачанные модели и голоса пропускаются, `.venv` пересоздаётся
только если его нет.

## 5. Проверка установки

```sh
./tools/wc3 -l                    # список 25 голосов и статус загрузки
./tools/smoke.sh                  # сквозная проверка: say → wc3 → ozvuch (~1.5 мин)
python3 -m unittest discover -s tests -t . -v   # 8 тестов разбора, без тяжёлых зависимостей
```
