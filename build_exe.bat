@echo off
setlocal
cd /d "%~dp0"

python -m pip install -r requirements.txt
if errorlevel 1 exit /b %errorlevel%

python -m PyInstaller --clean --noconfirm --windowed --onedir --name QuanLyCLB main.py
if errorlevel 1 exit /b %errorlevel%

if not exist "dist\QuanLyCLB\data" mkdir "dist\QuanLyCLB\data"
copy /Y "data\*.json" "dist\QuanLyCLB\data\"
if errorlevel 1 exit /b %errorlevel%

if exist "Danh_sach_sinh_vien.csv" copy /Y "Danh_sach_sinh_vien.csv" "dist\QuanLyCLB\"
echo.
echo Build completed: dist\QuanLyCLB\QuanLyCLB.exe
echo Copy the whole dist\QuanLyCLB folder when distributing the application.
endlocal
