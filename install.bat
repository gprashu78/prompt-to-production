@echo off
echo ========================================
echo Tanker OCR Desktop - AUTO INSTALL
echo ========================================
echo.

REM Check if Python exists
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python not found! Download from python.org
    echo Make sure to check "Add Python to PATH" during install
    pause
    exit /b 1
)

REM Install packages one by one with error handling
echo Installing pandas...
pip install pandas --quiet
if %errorlevel% neq 0 (
    echo Pandas install failed. Trying pip3...
    pip3 install pandas --quiet
)

echo Installing openpyxl...
pip install openpyxl --quiet

echo Installing Pillow...
pip install Pillow --quiet

echo Installing pytesseract...
pip install pytesseract --quiet

echo Installing easyocr...
pip install easyocr --quiet

echo Installing reportlab...
pip install reportlab --quiet

echo ========================================
echo ✅ Installation COMPLETE!
echo ========================================
echo Run: python main.py
pause
