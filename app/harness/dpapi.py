"""Windows DPAPI wrappers for protecting small pieces of user data."""
import ctypes
from ctypes import wintypes


class DPAPIError(RuntimeError):
    """DPAPI could not protect or unprotect data."""


class DPAPIUnprotectError(DPAPIError):
    """DPAPI could not unprotect the supplied data."""


class _DataBlob(ctypes.Structure):
    _fields_ = [
        ("cbData", ctypes.c_uint32),
        ("pbData", ctypes.POINTER(ctypes.c_ubyte)),
    ]


def _blob(data):
    buffer = ctypes.create_string_buffer(data)
    return _DataBlob(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_ubyte))), buffer


def _crypt(data, unprotect):
    if not isinstance(data, bytes) or not data:
        error = DPAPIUnprotectError if unprotect else DPAPIError
        raise error("DPAPI recebeu dados inválidos.")

    try:
        crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    except (AttributeError, OSError):
        raise DPAPIError("DPAPI não está disponível neste sistema.") from None

    input_blob, input_buffer = _blob(data)
    output_blob = _DataBlob()
    function = crypt32.CryptUnprotectData if unprotect else crypt32.CryptProtectData
    blob_pointer = ctypes.POINTER(_DataBlob)
    if unprotect:
        function.argtypes = [
            blob_pointer,
            ctypes.POINTER(wintypes.LPWSTR),
            blob_pointer,
            ctypes.c_void_p,
            ctypes.c_void_p,
            wintypes.DWORD,
            blob_pointer,
        ]
    else:
        function.argtypes = [
            blob_pointer,
            wintypes.LPCWSTR,
            blob_pointer,
            ctypes.c_void_p,
            ctypes.c_void_p,
            wintypes.DWORD,
            blob_pointer,
        ]
    function.restype = wintypes.BOOL
    local_free = kernel32.LocalFree
    local_free.argtypes = [ctypes.c_void_p]
    local_free.restype = ctypes.c_void_p

    try:
        succeeded = function(
            ctypes.byref(input_blob),
            None,
            None,
            None,
            None,
            0x1,
            ctypes.byref(output_blob),
        )
        if not succeeded:
            code = ctypes.get_last_error()
            error = DPAPIUnprotectError if unprotect else DPAPIError
            action = "descriptografar" if unprotect else "criptografar"
            raise error("Falha ao %s dados com DPAPI (erro Windows %d)." % (action, code))
        if not output_blob.pbData or not output_blob.cbData:
            error = DPAPIUnprotectError if unprotect else DPAPIError
            raise error("DPAPI retornou dados inválidos.")
        return ctypes.string_at(output_blob.pbData, output_blob.cbData)
    finally:
        if output_blob.pbData:
            local_free(output_blob.pbData)
        del input_buffer


def protect_data(data):
    """Protect bytes for the current Windows user, not the whole machine."""
    return _crypt(data, False)


def unprotect_data(data):
    """Unprotect bytes previously protected for the current Windows user."""
    return _crypt(data, True)
