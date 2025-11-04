@echo off
echo Video Peak Detector - Quick Run
echo ===============================

REM Add FFmpeg to PATH
set "FFMPEG_PATH=%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.0-full_build\bin"
set "PATH=%PATH%;%FFMPEG_PATH%"

REM Check if virtual environment exists
if not exist "venv\Scripts\activate.bat" (
    echo Virtual environment not found!
    echo Please run setup_environment.bat first to create the environment.
    pause
    exit /b 1
)

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Check if video input was provided
if "%1"=="" (
    echo Usage: run.bat "YOUTUBE_URL_OR_FILE_PATH" [max_clips]
    echo.
    echo Examples:
    echo   run.bat "https://youtube.com/watch?v=VIDEO_ID"
    echo   run.bat "path\to\video.mp4" 5
    echo.
    pause
    exit /b 1
)

REM Run the detector
if "%2"=="" (
    python video_peak_detector.py "%1"
) else (
    python video_peak_detector.py "%1" --max-clips %2
)

echo.
echo Press any key to exit...
pause >nul

