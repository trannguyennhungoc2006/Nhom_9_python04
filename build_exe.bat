@echo off
python -m pip install -r requirements.txt
python -m PyInstaller --clean --noconfirm main.spec
