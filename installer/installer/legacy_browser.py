"""Optional browser discovery and verified Supermium download for older Windows."""
import ctypes
import hashlib
import http.client
import os
import re
import shutil
import sys
import tempfile
import time
import urllib.request

from setup_translations import t

REGISTRY_PATH = r"Software\Clients\StartMenuInternet"
RELEASE = "v150-r350"
ASSETS = {
    32: ("supermium_150_32_setup.exe",
         "16b16956326ea3f6d7494f2b2a3bb5b50ae686cd39d4029151b9d7208b4b70a7"),
    64: ("supermium_150_64_setup.exe",
         "6cc1dbda23c7e6fcff4639a742ad41a002f000a8ed6bc1a3ce058f123e1bd2c7"),
}
BASE_URL = "https://github.com/win32ss/supermium/releases/download/" + RELEASE + "/"
MAX_BYTES = 512 * 1024 * 1024
DOWNLOAD_TIMEOUT = 300


def needs_check(version):
    return version[:2] == (6, 1) or (version[:2] == (6, 0) and version[3] >= 2)


def has_browser():
    import winreg
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for view in (winreg.KEY_WOW64_32KEY, winreg.KEY_WOW64_64KEY):
            try:
                root = winreg.OpenKey(hive, REGISTRY_PATH, 0, winreg.KEY_READ | view)
            except FileNotFoundError:
                continue
            with root:
                for index in range(winreg.QueryInfoKey(root)[0]):
                    name = winreg.EnumKey(root, index)
                    try:
                        with winreg.OpenKey(root, name) as key:
                            try:
                                display = winreg.QueryValueEx(key, "")[0] or name
                            except FileNotFoundError:
                                display = name
                        with winreg.OpenKey(root, name + r"\shell\open\command") as key:
                            command = os.path.expandvars(winreg.QueryValueEx(key, "")[0])
                    except FileNotFoundError:
                        continue
                    match = re.match(r'\s*"([^"]+\.exe)"|\s*(.+?\.exe)(?:\s|$)', command, re.I)
                    if not match:
                        continue
                    executable = match.group(1) or match.group(2)
                    if (re.search(r"firefox|supermium", name + " " + str(display) + " " + executable,
                                  re.IGNORECASE) and os.path.isfile(executable)):
                        return True
    return False


def windows_architecture():
    if sys.maxsize > 2**32:
        return 64
    wow64 = ctypes.c_int()
    kernel = ctypes.windll.kernel32
    if not kernel.IsWow64Process(kernel.GetCurrentProcess(), ctypes.byref(wow64)):
        raise OSError(t("browser.architecture"))
    return 64 if wow64.value else 32


def download_and_start():
    filename, expected = ASSETS[windows_architecture()]
    directory = tempfile.mkdtemp(prefix="ghc-supermium-")
    destination = os.path.join(directory, filename)
    try:
        request = urllib.request.Request(BASE_URL + filename, headers={"User-Agent": "GHC-Setup"})
        digest = hashlib.sha256()
        size = 0
        deadline = time.monotonic() + DOWNLOAD_TIMEOUT
        with urllib.request.urlopen(request, timeout=30) as response, open(destination, "xb") as target:
            while True:
                chunk = response.read(65536)
                if time.monotonic() > deadline:
                    raise TimeoutError(t("browser.timeout"))
                if not chunk:
                    break
                size += len(chunk)
                if size > MAX_BYTES:
                    raise ValueError(t("browser.too_large"))
                digest.update(chunk)
                target.write(chunk)
        if digest.hexdigest() != expected:
            raise ValueError(t("browser.integrity"))
        os.startfile(destination)
    except (OSError, ValueError, http.client.HTTPException):
        shutil.rmtree(directory)
        raise
    return destination
