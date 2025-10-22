@echo off
echo ============================================================
echo LEGAL DATA EXTRACTION TOOL - WINDOWS BATCH FILE
echo ============================================================
echo.

echo Checking if Python is installed...
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python from https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during installation
    pause
    exit /b 1
)

echo Python is installed!
echo.

echo Installing dependencies...
python install_dependencies.py
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)

echo.
echo Dependencies installed successfully!
echo.

echo Starting data extraction...
echo This may take several minutes depending on your internet speed...
echo.

python run_extraction.py

echo.
echo ============================================================
echo EXTRACTION COMPLETE!
echo ============================================================
echo.
echo Your data has been saved to the 'data' folder
echo Check the 'logs' folder for detailed information
echo.
pause
