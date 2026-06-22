# -*- mode: python ; coding: utf-8 -*-
# PyInstaller build spec for the Pneumonia CDSS.
# Build on Windows with:  pyinstaller pneumonia_cdss.spec
# Produces dist/PneumoniaCDSS/PneumoniaCDSS.exe (offline desktop app).

from PyInstaller.utils.hooks import collect_submodules, collect_data_files

block_cipher = None

datas = [
    ("app/data/treatment_rules.json", "app/data"),
    ("models", "models"),
    ("assets", "assets"),
]
# Bundle data files for libraries that ship resources.
datas += collect_data_files("timm")

hiddenimports = (
    collect_submodules("timm")
    + collect_submodules("pydicom")
    + ["sklearn.utils._typedefs", "sklearn.neighbors._partition_nodes"]
)

a = Analysis(
    ["main.py"],
    pathex=["."],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=["matplotlib", "tkinter", "pytest"],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="PneumoniaCDSS",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,        # windowed app (no console)
)
coll = COLLECT(
    exe, a.binaries, a.zipfiles, a.datas,
    strip=False, upx=True, upx_exclude=[],
    name="PneumoniaCDSS",
)
