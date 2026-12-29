@echo off
py -m pip install PyQt5 python-vlc yt-dlp pyaudiowpatch numpy pyinstaller
py -m PyInstaller --noconfirm --windowed --name "LucPlayList" --icon icone.ico --add-data "DiscImg.png;." lucplaylist.py
echo.
echo Pronto: o programa esta na pasta dist\LucPlayList
pause
