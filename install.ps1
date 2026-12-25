# Установка chat-ozvuchka на Windows (PowerShell 5.1+ / 7).
#
#   .\install.ps1                        # всё + голоса jaina, thrall
#   .\install.ps1 -Voices thrall,grunt   # свои голоса
#   .\install.ps1 -AllVoices             # все 25 голосов (~3 ГБ)
#   .\install.ps1 -NoVoices              # без голосов, потом: tools\wc3.cmd -d jaina
#   .\install.ps1 -DepsOnly              # только .venv и пакеты
#
# Нужны: 64-bit Python 3.10 (python.org или winget install Python.Python.3.10) и curl (в Windows 10+ есть).
# Остальное поставится само. Диск: ~4 ГБ.

param(
    [string]$Voices = "jaina,thrall",
    [switch]$AllVoices,
    [switch]$NoVoices,
    [switch]$DepsOnly
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root
$TorchIndex = "https://download.pytorch.org/whl/cpu"

function Log($msg) { Write-Host "==> $msg" -ForegroundColor Cyan }

# ---------- 1. Python 3.10 ----------
$BasePy = $null
try {
    $p = (& py -3.10 -c "import sys; print(sys.executable)" 2>$null)
    if ($LASTEXITCODE -eq 0 -and $p) { $BasePy = $p.Trim() }
} catch {}
if (-not $BasePy) {
    $candidates = @("python", "python3")
    foreach ($c in $candidates) {
        $cmd = Get-Command $c -ErrorAction SilentlyContinue
        if ($cmd) {
            $ver = (& $cmd.Source -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null)
            if ($ver -and $ver.Trim() -eq "3.10") { $BasePy = $cmd.Source; break }
        }
    }
}
if (-not $BasePy) {
    throw "Не найден Python 3.10. Установите 64-bit Python 3.10: winget install Python.Python.3.10 (или с python.org), затем откройте новое окно PowerShell."
}
Log "Python 3.10: $BasePy"

# ---------- 2. .venv и пакеты ----------
$Py = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Py)) {
    Log "создаю .venv"
    & $BasePy -m venv (Join-Path $Root ".venv")
    if ($LASTEXITCODE -ne 0) { throw "не удалось создать .venv" }
}

function Pip([string[]]$PipArgs) {
    & $Py -m pip @PipArgs
    if ($LASTEXITCODE -ne 0) { throw ("pip завершился с ошибкой: " + ($PipArgs -join " ")) }
}

Log "pip (24.0 — более новые версии не принимают omegaconf 2.0.6 из rvc-python)"
Pip @("install", "pip==24.0", "wheel")

Log "torch + torchaudio (CPU, 2.4.1+cpu) — ~200 МБ"
Pip @("install", "--extra-index-url", $TorchIndex, "torch==2.4.1+cpu", "torchaudio==2.4.1+cpu")

Log "numpy 1.23.5 и setuptools"
Pip @("install", "numpy==1.23.5", "setuptools<81")

# fairseq 0.12.2 на PyPI есть только исходниками и на Windows не собирается —
# ставим готовое колесо (Python 3.10, win_amd64), затем обычный requirements.txt.
Log "fairseq 0.12.2 (готовое колесо для Windows)"
$FairseqUrls = @(
    "https://github.com/daswer123/fairseq-windows-prebuild/releases/download/0.12.2/fairseq-0.12.2-cp310-cp310-win_amd64.whl",
    "https://huggingface.co/Jmica/rvc/resolve/main/fairseq-0.12.2-cp310-cp310-win_amd64.whl",
    "https://hf-mirror.com/Jmica/rvc/resolve/main/fairseq-0.12.2-cp310-cp310-win_amd64.whl"
)
$FairseqOk = $false
foreach ($u in $FairseqUrls) {
    Write-Host "  $u"
    & $Py -m pip install $u
    if ($LASTEXITCODE -eq 0) { $FairseqOk = $true; break }
}
if (-not $FairseqOk) { throw "не удалось поставить колесо fairseq. Проверьте сеть или скачайте fairseq-0.12.2-cp310-cp310-win_amd64.whl вручную и установите: .venv\Scripts\python.exe -m pip install <файл>" }

Log "остальные пакеты из requirements.txt (rvc-python, rapidocr, ru-normalizr …)"
Pip @("install", "--extra-index-url", $TorchIndex, "-r", (Join-Path $Root "requirements.txt"))

if ($DepsOnly) { Log "готово (-DepsOnly)"; exit 0 }

# ---------- 3. модели и голоса ----------
$VoiceArg = $Voices
if ($AllVoices) { $VoiceArg = "all" }
if ($NoVoices) { $VoiceArg = "none" }

Log "модели Silero, RVC и голоса ($VoiceArg)"
& $Py (Join-Path $Root "tools\bootstrap.py") --voices $VoiceArg
if ($LASTEXITCODE -ne 0) { throw "не удалось скачать модели" }

Log "готово."
Write-Host ""
Write-Host "Проверка:      .\tools\wc3.cmd -l"
Write-Host "Сквозной тест: .\tools\smoke.cmd"
Write-Host "Озвучка:       .\tools\ozvuch.cmd samples\real1.png --voices jaina,thrall"
Write-Host "               .\tools\ozvuch.cmd <папка со скриншотами>"
