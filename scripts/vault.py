"""Keep the webhook pair in the OS secret store. Standard library only.

Windows: Credential Manager. macOS: Keychain. Linux: Secret Service (secret-tool).
Secrets are never placed on a command line.
"""
import json
import os
import shutil
import subprocess
import sys

# Stable key for existing credentials.
SERVICE = "grokbot-bridge"


def available():
    if os.name == "nt":
        return True
    return shutil.which("security" if sys.platform == "darwin" else "secret-tool") is not None


def _run(args, text=None):
    try:
        return subprocess.run(args, input=text, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None


def _windows():
    import ctypes
    from ctypes import wintypes

    class Credential(ctypes.Structure):
        _fields_ = [("Flags", wintypes.DWORD), ("Type", wintypes.DWORD),
                    ("TargetName", wintypes.LPWSTR), ("Comment", wintypes.LPWSTR),
                    ("LastWritten", wintypes.FILETIME), ("CredentialBlobSize", wintypes.DWORD),
                    ("CredentialBlob", ctypes.POINTER(ctypes.c_char)), ("Persist", wintypes.DWORD),
                    ("AttributeCount", wintypes.DWORD), ("Attributes", ctypes.c_void_p),
                    ("TargetAlias", wintypes.LPWSTR), ("UserName", wintypes.LPWSTR)]

    api = ctypes.WinDLL("advapi32", use_last_error=True)
    pointer = ctypes.POINTER(Credential)
    api.CredReadW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                              ctypes.POINTER(pointer)]
    api.CredReadW.restype = wintypes.BOOL
    api.CredWriteW.argtypes = [pointer, wintypes.DWORD]
    api.CredWriteW.restype = wintypes.BOOL
    api.CredDeleteW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD]
    api.CredDeleteW.restype = wintypes.BOOL
    api.CredFree.argtypes = [ctypes.c_void_p]
    api.CredFree.restype = None
    return ctypes, api, Credential, pointer


def _read(name):
    if os.name == "nt":
        ctypes, api, _, pointer = _windows()
        found = pointer()
        if not api.CredReadW(f"{SERVICE}/{name}", 1, 0, ctypes.byref(found)):
            return None
        try:
            item = found.contents
            return ctypes.string_at(item.CredentialBlob, item.CredentialBlobSize).decode("utf-8")
        finally:
            api.CredFree(found)
    if not available():
        return None
    if sys.platform == "darwin":
        result = _run(["security", "find-generic-password", "-s", SERVICE, "-a", name, "-w"])
    else:
        result = _run(["secret-tool", "lookup", "service", SERVICE, "account", name])
    return result.stdout.strip() if result and result.returncode == 0 else None


def load(name):
    """Return {"url": ..., "key": ...} or None."""
    try:
        data = json.loads(_read(name) or "null")
    except (ValueError, OSError):
        return None
    return data if isinstance(data, dict) else None


def save(name, pair):
    value = json.dumps(pair)
    if os.name == "nt":
        ctypes, api, Credential, _ = _windows()
        data = value.encode("utf-8")
        blob = ctypes.create_string_buffer(data, len(data))
        item = Credential(Type=1, TargetName=f"{SERVICE}/{name}", CredentialBlobSize=len(data),
                          CredentialBlob=ctypes.cast(blob, ctypes.POINTER(ctypes.c_char)),
                          Persist=2, UserName=name)
        if not api.CredWriteW(ctypes.byref(item), 0):
            raise OSError("Credential Manager refused the entry")
    elif sys.platform == "darwin":
        # `security -i` reads commands from stdin, so nothing shows in the process list.
        _run(["security", "-i"], f"add-generic-password -U -s {SERVICE} -a {name} "
                                 f"-X {value.encode('utf-8').hex()}\n")
    else:
        _run(["secret-tool", "store", "--label", "GrokBot Dock",
              "service", SERVICE, "account", name], value)
    if load(name) != pair:
        raise OSError("The secret store did not keep the value")


def delete(name):
    if _read(name) is None:
        return False
    if os.name == "nt":
        _, api, _, _ = _windows()
        return bool(api.CredDeleteW(f"{SERVICE}/{name}", 1, 0))
    if sys.platform == "darwin":
        result = _run(["security", "delete-generic-password", "-s", SERVICE, "-a", name])
    else:
        result = _run(["secret-tool", "clear", "service", SERVICE, "account", name])
    return bool(result and result.returncode == 0)
