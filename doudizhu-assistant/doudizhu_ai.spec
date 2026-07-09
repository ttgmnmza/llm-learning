# -*- mode: python ; coding: utf-8 -*-

import os
from PyInstaller.utils.hooks import collect_all

block_cipher = None
proj_root = os.path.abspath('.')

# 完整收集 PyQt6 和 torch (解决 DLL 收集不完整问题)
pyqt6_datas, pyqt6_binaries, pyqt6_hiddenimports = collect_all('PyQt6')
torch_datas, torch_binaries, torch_hiddenimports = collect_all('torch')

a = Analysis(
    ['main.py'],
    pathex=[proj_root],
    binaries=pyqt6_binaries + torch_binaries,
    datas=[
        ('assets/models', 'assets/models'),
        ('assets/pics',   'assets/pics'),
    ] + pyqt6_datas + torch_datas,
    hiddenimports=[
        # douzero - env
        'douzero',
        'douzero.env',
        'douzero.env.env',
        'douzero.env.game',
        'douzero.env.game2',
        'douzero.env.game3',
        'douzero.env.move_generator',
        'douzero.env.move_detector',
        'douzero.env.move_selector',
        'douzero.env.utils',
        'douzero.env.moves_generator2',
        # douzero - dmc (延迟导入，PyInstaller 静态分析检测不到)
        'douzero.dmc',
        'douzero.dmc.models',
        'douzero.dmc.dmc',
        'douzero.dmc.utils',
        'douzero.dmc.env_utils',
        'douzero.dmc.file_writer',
        'douzero.dmc.arguments',
        # douzero - evaluation
        'douzero.evaluation',
        'douzero.evaluation.deep_agent',
    ] + pyqt6_hiddenimports + torch_hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=['rthook_torch.py'],
    excludes=[
        'matplotlib',
        'tkinter',
        'pytest',
        'ipython',
        'jupyter',
        'notebook',
        'rlcard',
    ],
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
    name='DouDizhuAI',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='DouDizhuAI',
)
