# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['../src/jd_renamer/app.py'],
    pathex=['../src'],
    binaries=[],
    datas=[
        ('../src/jd_renamer/resources/icon.png', 'jd_renamer/resources'),
        ('../src/jd_renamer/resources/logo.png', 'jd_renamer/resources'),
        ('../src/jd_renamer/resources/icon.ico', 'jd_renamer/resources'),
        ('../src/jd_renamer/resources/icon.ico', '.'),
    ],
    hiddenimports=['jd_renamer', 'PySide6.QtNetwork'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='JD_Renamer',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='../src/jd_renamer/resources/icon.ico',
)
coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='JD_Renamer',
)
