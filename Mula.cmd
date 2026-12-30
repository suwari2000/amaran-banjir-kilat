@echo off
setlocal
pushd "%~dp0" || exit /b 1
chcp 65001 >nul
py -3 -c "import sys;sys.exit(sys.version_info[:2] < (3,9))" >nul 2>&1
if not errorlevel 1 (
    py -3 -X utf8 mula.py
    goto tamat
)
python -c "import sys;sys.exit(sys.version_info[:2] < (3,9))" >nul 2>&1
if not errorlevel 1 (
    python -X utf8 mula.py
    goto tamat
)
echo Pasang Python 3.12 atau lebih baharu dari https://www.python.org/downloads/windows/
echo Kemudian buka semula Mula.cmd
:tamat
if errorlevel 1 pause
popd
endlocal
