@echo off
echo Video Peak Detector - GUI Launcher
echo ==================================

REM Add FFmpeg to PATH
set "FFMPEG_PATH=%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.0-full_build\bin"
set "PATH=%PATH%;%FFMPEG_PATH%"

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Check if GUI dependencies are available
python -c "import tkinter" 2>nul
if %errorlevel% neq 0 (
    echo ERROR: tkinter not available
    echo Please ensure Python was installed with tkinter support
    pause
    exit /b 1
)

REM Launch the GUI
echo Starting Video Peak Detector GUI...
echo Note: If the GUI starts processing automatically, please check that you don't have a YouTube URL in your clipboard.
python video_peak_detector_gui.py

REM Keep window open if there's an error
if %errorlevel% neq 0 (
    echo.
    echo An error occurred. Press any key to exit...
    pause >nul
)

