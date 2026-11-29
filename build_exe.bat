@echo off
REM Builds StegoApp.exe from this project. Run from the project folder (where main.py is).
python -m pip install -r requirements.txt pyinstaller
if errorlevel 1 goto :fail
python -m PyInstaller --noconfirm --clean --onefile --windowed --name StegoApp --collect-all customtkinter --hidden-import matplotlib.backends.backend_tkagg main.py
if errorlevel 1 goto :fail
echo.
echo Done. Your exe is at: dist\StegoApp.exe
goto :eof
:fail
echo Build failed - see the messages above.
exit /b 1
