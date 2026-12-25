@echo off
setlocal
set "ROOT=%~dp0.."
set "PY=%~dp0..\.venv\Scripts\python.exe"
if not exist "%PY%" (
  echo Не найден %PY%. Сначала запустите в PowerShell: .\install.ps1 1>&2
  exit /b 1
)
"%PY%" "%ROOT%\tools\smoke.py" %*
