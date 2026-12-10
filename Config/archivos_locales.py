"""Reemplazo de archivos que conserva la DACL del destino en Windows."""
import os


def reemplazar(ruta, temporal):
    if os.name == 'nt':
        import ctypes
        from ctypes import wintypes

        replace = ctypes.WinDLL('kernel32', use_last_error=True).ReplaceFileW
        replace.argtypes = (wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.LPCWSTR,
                            wintypes.DWORD, wintypes.LPVOID, wintypes.LPVOID)
        replace.restype = wintypes.BOOL
        if not replace(str(ruta), str(temporal), None, 0, None, None):
            raise ctypes.WinError(ctypes.get_last_error())
    else:
        os.replace(temporal, ruta)
