# DarkPad

A dark, tabbed notepad for Windows. This is the everyday editor greybord actually uses.

## Features

- Dark theme and a frameless, rounded window
- Multiple tabs
- Open, save, and save-as for plain text or HTML
- Text styles, plus bullet lists, numbered lists, and checkboxes
- Keyboard shortcuts: `Ctrl+S` save, `Ctrl+Shift+7` bullets, `Ctrl+Shift+8` numbers, `Ctrl+Shift+9` checkbox

Windows only. Built with Python and [PySide6](https://pypi.org/project/PySide6/).

## Run from source

```powershell
pip install PySide6
python darkpad.py
```

## Build a Windows exe

[PyInstaller](https://pyinstaller.org/) is already configured in `DarkPad.spec` (windowed, with `darkpad.ico`):

```powershell
pip install pyinstaller PySide6
pyinstaller DarkPad.spec
```

The exe lands in `dist\DarkPad.exe`.

## Credit

Made by greybord.
