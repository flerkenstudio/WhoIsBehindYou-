@echo off
REM EXPERIMENTAL: builds dist\WhoIsBehindYou.exe (large, ~1GB+ because of torch)
cd /d "%~dp0"
call venv\Scripts\activate
pip install pyinstaller
pyinstaller --noconsole --onefile --name WhoIsBehindYou ^
  --collect-all ultralytics ^
  --collect-data cv2 ^
  gui\dashboard.py
copy /Y config.json dist\config.json
echo Done. Copy yolov8n.pt next to the exe (or keep internet on for first run).
pause
