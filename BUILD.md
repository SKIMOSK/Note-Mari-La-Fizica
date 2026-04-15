# Building the Kilometer Case app as an `.exe`

## Prerequisites
- Python 3.10+ (3.12 recommended)
- Tk runtime (bundled with the official Windows Python installer; on Linux
  install `python3-tk` / `python3.12-tk`)

## Install dependencies
```
pip install -r requirements.txt
```

## Build the Windows executable
PyInstaller must run on Windows to produce a Windows `.exe`:
```
pyinstaller --onefile --windowed --name KilometerCase main.py
```
The bundled binary appears at `dist\KilometerCase.exe`.

Flags:
- `--onefile`    - single self-contained executable
- `--windowed`   - no console window (GUI only)
- `--name`       - output binary name

## Run from source (any OS)
```
python main.py
```
