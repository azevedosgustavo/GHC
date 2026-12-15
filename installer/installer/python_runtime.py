"""Windows version detection and preparation of the optional Python runtime."""
import ctypes
import hashlib
import ntpath
import os
import stat
import subprocess
import sys
import urllib.request
import zipfile


class OSVersionInfo(ctypes.Structure):
    _fields_ = [
        ("size", ctypes.c_ulong), ("major", ctypes.c_ulong),
        ("minor", ctypes.c_ulong), ("build", ctypes.c_ulong),
        ("platform", ctypes.c_ulong), ("service_pack", ctypes.c_wchar * 128),
        ("sp_major", ctypes.c_ushort), ("sp_minor", ctypes.c_ushort),
        ("suite", ctypes.c_ushort), ("product_type", ctypes.c_ubyte),
        ("reserved", ctypes.c_ubyte),
    ]


def windows_version():
    if sys.platform != "win32":
        raise RuntimeError("Nao foi possivel identificar a versao do Windows.")
    info = OSVersionInfo()
    info.size = ctypes.sizeof(info)
    status = ctypes.windll.ntdll.RtlGetVersion(ctypes.byref(info))
    if status != 0:
        raise RuntimeError("Nao foi possivel identificar a versao do Windows (codigo %s)." % status)
    if info.product_type not in (1, 2, 3):
        raise RuntimeError("Nao foi possivel identificar o tipo do Windows.")
    return (info.major, info.minor, info.build, info.sp_major, info.product_type)


def supported_windows(version):
    major, minor, _, service_pack = version[:4]
    return (major, minor) > (6, 0) or ((major, minor) == (6, 0) and service_pack >= 2)


def runtime_for_windows(version):
    major, minor = version[:2]
    if version[4] != 1:
        return None
    if (major, minor) == (6, 3):
        return ("3.13.17", "4afd37bc88ed1391209a4c58deb902cd0741a476692412b23d340aff6e9285e7")
    if (major, minor) == (10, 0):
        return ("3.15.2", "8d20269d378040117c9cec11d1ad6c6d17c6b77774424955ee180a0f49c6b41e")
    return None


PIP_URL = ("https://files.pythonhosted.org/packages/3f/06/"
           "3e4420302363fbb71be3c7f35ce042f54bfca330e3e66b3a2e3c4cca579f/"
           "pip-26.2.2-py3-none-any.whl")
PIP_SHA256 = "fd7f4dfa8190e014013b9f08f3e973f4e4c26ffd179a204895533a7254813a70"
PACKAGES = ("pypdf", "python-docx", "openpyxl", "reportlab", "Pillow", "chardet",
            "lxml", "et-xmlfile", "typing-extensions")
NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0


def download(url, destination, expected_sha256):
    digest = hashlib.sha256()
    size = 0
    request = urllib.request.Request(url, headers={"User-Agent": "GHC-Setup"})
    with urllib.request.urlopen(request, timeout=30) as response, open(destination, "wb") as target:
        while True:
            chunk = response.read(65536)
            if not chunk:
                break
            size += len(chunk)
            if size > 80 * 1024 * 1024:
                raise ValueError("Download do runtime excedeu o tamanho permitido.")
            digest.update(chunk)
            target.write(chunk)
    if digest.hexdigest() != expected_sha256:
        raise ValueError("Integridade do download nao confere.")


def extract_runtime(archive, destination):
    with zipfile.ZipFile(archive) as source:
        for info in source.infolist():
            path = info.filename.replace("\\", "/")
            parts = path.split("/")
            if (path.startswith("/") or ntpath.splitdrive(path)[0] or
                    ".." in parts or stat.S_ISLNK(info.external_attr >> 16)):
                raise ValueError("Arquivo invalido no runtime: " + info.filename)
        source.extractall(destination)


def run_checked(command, cwd, timeout):
    env = os.environ.copy()
    env["PYTHONHOME"] = os.path.dirname(os.path.abspath(command[0]))
    env.pop("PYTHONPATH", None)
    env["PYTHONNOUSERSITE"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        result = subprocess.run(command, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                creationflags=NO_WINDOW, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise RuntimeError("Preparacao do runtime excedeu %s segundos." % timeout)
    if result.returncode:
        detail = (result.stderr or result.stdout).decode("utf-8", "replace")[-2000:]
        raise RuntimeError("Falha ao preparar o runtime (codigo %s): %s" %
                           (result.returncode, detail))


def prepare_runtime(version, workspace, log):
    selected = runtime_for_windows(version)
    if not selected:
        raise RuntimeError("Nao ha runtime experimental validado para este Windows.")
    release, digest = selected
    runtime = os.path.join(workspace, "python-runtime")
    archive = os.path.join(workspace, "python.zip")
    wheel = os.path.join(workspace, "pip.whl")
    log("Baixando Python %s experimental..." % release)
    url = "https://www.python.org/ftp/python/%s/python-%s-embed-win32.zip" % (release, release)
    download(url, archive, digest)
    os.makedirs(runtime)
    extract_runtime(archive, runtime)
    # Without the isolated ._pth file Python retains normal script and workspace imports.
    pth = os.path.join(runtime, "python%s._pth" % "".join(release.split(".")[:2]))
    os.remove(pth)
    os.makedirs(os.path.join(runtime, "Lib"), exist_ok=True)
    executable = os.path.join(runtime, "python.exe")
    download(PIP_URL, wheel, PIP_SHA256)
    log("Instalando bibliotecas do runtime experimental...")
    bootstrap = ("import runpy,sys; sys.path.insert(0,sys.argv.pop(1)); "
                 "runpy.run_module('pip',run_name='__main__')")
    command = [executable, "-c", bootstrap, wheel, "--isolated", "install",
               "--disable-pip-version-check", "--no-input", "--no-compile", "--only-binary=:all:",
               "--index-url", "https://pypi.org/simple", "--target",
               os.path.join(runtime, "Lib", "site-packages")] + list(PACKAGES)
    run_checked(command, workspace, 600)
    log("Verificando runtime experimental...")
    check = ("import sys,os,struct,ssl,sqlite3,json,pypdf,docx,openpyxl,reportlab,"
             "PIL,chardet,lxml,et_xmlfile,typing_extensions; "
             "from reportlab.pdfgen import canvas; "
             "assert sys.version.split()[0] == %r; "
             "assert struct.calcsize('P') == 4; "
             "root=os.path.normcase(os.path.realpath(os.path.dirname(sys.executable))); "
             "assert os.path.normcase(os.path.realpath(sys.prefix)) == root; "
             "assert all(os.path.commonpath([root, os.path.normcase(os.path.realpath(m.__file__))]) "
             "== root for m in (pypdf,docx,openpyxl,reportlab,PIL,chardet,lxml,"
             "et_xmlfile,typing_extensions))" % release)
    run_checked([executable, "-c", check], workspace, 60)
    return runtime, release
