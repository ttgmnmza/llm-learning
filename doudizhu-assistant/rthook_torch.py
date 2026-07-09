import os
import sys

# PyInstaller runtime hook: set up DLL search paths for torch
if sys.platform == 'win32':
    _base = getattr(sys, '_MEIPASS', os.path.dirname(sys.executable))
    _torch_lib = os.path.join(_base, 'torch', 'lib')
    if os.path.exists(_torch_lib):
        os.add_dll_directory(_torch_lib)
    # Pre-load MSVC runtime to ensure consistent versions
    import ctypes
    for _dll in ('msvcp140.dll', 'vcruntime140.dll', 'vcruntime140_1.dll'):
        try:
            ctypes.CDLL(_dll)
        except OSError:
            pass
