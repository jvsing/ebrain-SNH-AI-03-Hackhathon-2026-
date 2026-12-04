"""Windows Data Protection API through ctypes: bytes that only the current Windows user can read back."""

import sys

if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    _NO_PROMPT = 0x1  # CRYPTPROTECT_UI_FORBIDDEN

    class _Blob(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("data", ctypes.POINTER(ctypes.c_char))]

    def _blob(content: bytes) -> tuple[_Blob, "ctypes.Array[ctypes.c_char]"]:
        buffer = ctypes.create_string_buffer(content, len(content))
        return _Blob(len(content), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_char))), buffer

    def _run(name: str, content: bytes, purpose: bytes) -> bytes:
        crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        function = getattr(crypt32, name)
        pointer = ctypes.POINTER(_Blob)
        function.argtypes = [pointer, ctypes.c_void_p, pointer, ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD]
        function.argtypes += [pointer]
        function.restype = wintypes.BOOL
        kernel32.LocalFree.argtypes = [ctypes.c_void_p]
        kernel32.LocalFree.restype = ctypes.c_void_p
        source, _keep_source = _blob(content)
        entropy, _keep_entropy = _blob(purpose)
        result = _Blob()
        done = function(ctypes.byref(source), None, ctypes.byref(entropy), None, None, _NO_PROMPT, ctypes.byref(result))
        if not done:
            raise OSError(f"{name} failed with Windows error {ctypes.get_last_error()}")
        try:
            return ctypes.string_at(result.data, result.size)
        finally:
            kernel32.LocalFree(result.data)

    def protect(content: bytes, purpose: bytes) -> bytes:
        return _run("CryptProtectData", content, purpose)

    def unprotect(content: bytes, purpose: bytes) -> bytes:
        return _run("CryptUnprotectData", content, purpose)
