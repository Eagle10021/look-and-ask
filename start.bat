@echo off
rem One-command start (Windows). Double-click for everything on this laptop, or:
rem   start.bat two rtx3060      start.bat three apu      start.bat single --cuda
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
    py -3.12 -m venv .venv || (echo Python 3.12 not found. Run installer\install.bat first. & pause & exit /b 1)
)
if not exist .venv\.deps-v2 (
    .venv\Scripts\python -m pip install -q -r requirements\base.txt || goto fail
    .venv\Scripts\python -m pip install -q -r requirements\llm_vision.txt -r requirements\stt.txt -r requirements\ocr.txt -r requirements\orchestrator.txt -r requirements\webui.txt -r requirements\piper.txt || goto fail
    echo ok> .venv\.deps-v2
)
.venv\Scripts\python -m scripts.start %*
pause
exit /b
:fail
echo Install failed.
pause
