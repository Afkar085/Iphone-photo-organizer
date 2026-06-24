@echo off
setlocal

echo =============================================
echo  Building iPhone Photo Importer (Windows)
echo =============================================

if not exist venv (
    echo Creating virtual environment...
    python -m venv venv
)

call venv\Scripts\activate.bat

echo Installing dependencies...
python -m pip install --upgrade pip >nul
pip install -r requirements.txt
pip install pyinstaller

echo Building standalone executable...
pyinstaller --noconfirm --onefile --windowed ^
    --name "iPhonePhotoImporter" ^
    --collect-all pillow_heif ^
    --collect-all hachoir ^
    main.py

echo.
echo =============================================
echo  Build complete.
echo  Executable: dist\iPhonePhotoImporter.exe
echo =============================================

endlocal
pause
