# PyInstaller spec -- build with:  pyinstaller --noconfirm DataAnalyticsApp.spec
# Produces dist/DataAnalyticsApp/ (a folder containing DataAnalyticsApp.exe on Windows).
import sys

block_cipher = None

a = Analysis(
    ["main.py"],
    pathex=["."],
    binaries=[],
    # Resources the program reads at run time (core/paths.py finds them through sys._MEIPASS).
    datas=[("assets", "assets"), ("sample_data", "sample_data")],
    hiddenimports=["matplotlib.backends.backend_qtagg"],
    hookspath=[],
    runtime_hooks=[],
    # Things the app never uses; leaving them out keeps the download much smaller.
    excludes=["tkinter", "pytest", "IPython", "jupyter", "notebook", "PyQt6.QtWebEngineCore", "PyQt6.QtWebEngineWidgets",
              "PyQt6.QtQml", "PyQt6.QtQuick", "PyQt6.Qt3DCore", "PyQt6.QtMultimedia", "PyQt6.QtBluetooth"],
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,           # one-folder build: starts fast (a one-file build unpacks ~300 MB on every launch)
    name="DataAnalyticsApp",
    debug=False,
    strip=False,
    upx=False,
    console=False,                   # no black console window behind the GUI
    icon="assets/app_icon.ico" if sys.platform == "win32" else None,
)
coll = COLLECT(exe, a.binaries, a.zipfiles, a.datas, strip=False, upx=False, name="DataAnalyticsApp")
