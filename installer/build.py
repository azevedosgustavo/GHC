"""Builds GHC and a versioned setup with PythonVista 3.15.3 x86 and PyInstaller 6.22.3.

The PyInstaller source must have the repository patch applied and its bootloader rebuilt.
The Universal CRT x86 redistributables are bundled with the GHC application and setup.

    python build.py --app ..\\app --ucrt-dir C:\\path\\to\\ucrt\\DLLs\\x86
"""
import argparse
from datetime import datetime
import importlib.metadata
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
RUNTIME_PACKAGES = ("pypdf", "python-docx", "openpyxl", "reportlab", "Pillow", "chardet",
                    "lxml", "et-xmlfile", "typing-extensions")
UCRT_COMPONENTS = ("conio", "convert", "environment", "filesystem", "heap", "locale",
                   "math", "multibyte", "private", "process", "runtime", "stdio",
                   "string", "time", "utility")
UCRT_CORE_COMPONENTS = (
    "console-l1-1-0", "console-l1-2-0", "datetime-l1-1-0", "debug-l1-1-0",
    "errorhandling-l1-1-0", "fibers-l1-1-0", "file-l1-1-0", "file-l1-2-0",
    "file-l2-1-0", "handle-l1-1-0", "heap-l1-1-0", "interlocked-l1-1-0",
    "libraryloader-l1-1-0", "localization-l1-2-0", "memory-l1-1-0",
    "namedpipe-l1-1-0", "processenvironment-l1-1-0", "processthreads-l1-1-0",
    "processthreads-l1-1-1", "profile-l1-1-0", "rtlsupport-l1-1-0",
    "string-l1-1-0", "synch-l1-1-0", "synch-l1-2-0", "sysinfo-l1-1-0",
    "timezone-l1-1-0", "util-l1-1-0", "xstate-l2-1-0")


def validate_build_python():
    expected = (3, 15, 3)
    if sys.version_info[:3] != expected or struct.calcsize("P") != 4:
        raise RuntimeError("O setup deve ser compilado com Python %s de 32 bits." %
                           ".".join(str(part) for part in expected))
    shim = os.path.join(sys.base_prefix, "api-ms-win-core-path-l1-1-0.dll")
    if not os.path.isfile(shim):
        raise RuntimeError("DLL de compatibilidade do PythonVista ausente: %s" % shim)


def validate_pythonvista_bootloader():
    import pefile
    import PyInstaller

    if PyInstaller.__version__ != "6.22.3":
        raise RuntimeError("O build PythonVista requer PyInstaller 6.22.3 adaptado.")
    path = os.path.join(os.path.dirname(PyInstaller.__file__), "bootloader",
                        "Windows-32bit-intel", "runw.exe")
    pe = pefile.PE(path)
    try:
        imports = {entry.dll.lower(): {item.name for item in entry.imports if item.name}
                   for entry in pe.DIRECTORY_ENTRY_IMPORT}
        kernel = imports.get(b"kernel32.dll", set())
        psapi = imports.get(b"psapi.dll", set())
        if (pe.FILE_HEADER.Machine != 0x14c or
                (pe.OPTIONAL_HEADER.MajorSubsystemVersion,
                 pe.OPTIONAL_HEADER.MinorSubsystemVersion) > (6, 0) or
                b"K32EnumProcessModules" in kernel or b"K32GetModuleFileNameExW" in kernel or
                not {b"EnumProcessModules", b"GetModuleFileNameExW"}.issubset(psapi)):
            raise RuntimeError("Bootloader PyInstaller não adaptado para compatibilidade com o Vista.")
    finally:
        pe.close()


def pyi(*args):
    subprocess.check_call([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean"] + list(args))


def ucrt_files(directory):
    if not directory or not os.path.isdir(directory):
        raise RuntimeError("Informe a pasta x86 da Universal CRT redistribuível do Windows SDK.")
    names = {name.lower(): name for name in os.listdir(directory) if name.lower().endswith(".dll")}
    required = ["ucrtbase.dll"] + ["api-ms-win-crt-%s-l1-1-0.dll" % name for name in UCRT_COMPONENTS]
    required += ["api-ms-win-core-%s.dll" % name for name in UCRT_CORE_COMPONENTS]
    missing = [name for name in required if name not in names]
    if missing:
        raise RuntimeError("Universal CRT incompleta: %s" % ", ".join(missing))
    paths = [os.path.abspath(os.path.join(directory, names[name])) for name in sorted(names)]
    for path in paths:
        with open(path, "rb") as f:
            header = f.read(64)
            if len(header) != 64 or header[:2] != b"MZ":
                raise RuntimeError("DLL Universal CRT inválida: %s" % path)
            f.seek(struct.unpack_from("<I", header, 60)[0])
            if f.read(6) != b"PE\0\0\x4c\x01":
                raise RuntimeError("DLL Universal CRT não é x86: %s" % path)
    return paths


def copy_python_runtime(destination, crt_files=()):
    source = sys.base_prefix
    for name in ("python.exe", "python3.dll", "python%d%d.dll" % sys.version_info[:2], "Lib", "DLLs"):
        if not os.path.exists(os.path.join(source, name)):
            raise RuntimeError("Runtime Python incompleto: %s" % os.path.join(source, name))
    os.makedirs(destination)
    for name in os.listdir(source):
        if name in ("python.exe", "python3.dll", "python%d%d.dll" % sys.version_info[:2],
                    "api-ms-win-core-path-l1-1-0.dll") or (
                name.lower().startswith("vcruntime") and name.lower().endswith(".dll")):
            shutil.copy2(os.path.join(source, name), destination)
    for path in crt_files:
        shutil.copy2(path, os.path.join(destination, os.path.basename(path)))
    ignore = shutil.ignore_patterns("__pycache__", "site-packages", "test", "tests")
    for name in ("Lib", "DLLs"):
        shutil.copytree(os.path.join(source, name), os.path.join(destination, name), ignore=ignore)
    site_packages = os.path.join(destination, "Lib", "site-packages")
    packages = RUNTIME_PACKAGES + (("charset-normalizer",) if sys.version_info[:2] >= (3, 15) else ())
    for package in packages:
        distribution = importlib.metadata.distribution(package)
        if not distribution.files:
            raise RuntimeError("Não foi possível localizar os arquivos do pacote: %s" % package)
        for item in distribution.files:
            relative = os.path.normpath(str(item))
            if (os.path.isabs(relative) or ".." in relative.split(os.sep) or
                    "__pycache__" in relative.split(os.sep) or relative.endswith(".pyc")):
                continue
            src = distribution.locate_file(item)
            if not os.path.isfile(src):
                raise RuntimeError("Arquivo de dependência ausente: %s" % src)
            target = os.path.join(site_packages, relative)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            shutil.copy2(src, target)


def publish_setup(source, destination, version):
    if not re.fullmatch(r"[A-Za-z0-9._-]+", version):
        raise ValueError("Versão inválida para o nome do instalador.")
    os.makedirs(destination, exist_ok=True)
    stem = "GHC-Setup-v%s-%s" % (version, datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
    for number in range(1000):
        path = os.path.join(destination, stem + ("-%d" % number if number else "") + ".exe")
        try:
            target = open(path, "xb")
        except FileExistsError:
            continue
        try:
            with target, open(source, "rb") as src:
                shutil.copyfileobj(src, target)
        except (OSError, ValueError):
            os.remove(path)
            raise
        return path
    raise RuntimeError("Não foi possível criar um nome exclusivo para o instalador.")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--app", default=os.path.join(HERE, "..", "app"))
    p.add_argument("--icon", help="optional .ico for GHC.exe and the installer")
    p.add_argument("--output-dir", default=HERE, help="directory for build and dist outputs")
    p.add_argument("--build-dir", help="directory for temporary build outputs")
    p.add_argument("--dist-dir", help="directory for final outputs")
    p.add_argument("--app-only", action="store_true", help="build the application without the installer")
    p.add_argument("--ucrt-dir", required=True,
                   help="pasta x86 de DLLs redistribuíveis do Windows SDK")
    a = p.parse_args()
    validate_build_python()
    validate_pythonvista_bootloader()
    crt_files = ucrt_files(a.ucrt_dir)
    app = os.path.abspath(a.app)
    output = os.path.abspath(a.output_dir)
    build_root = os.path.abspath(a.build_dir) if a.build_dir else os.path.join(output, "build")
    dist = os.path.abspath(a.dist_dir) if a.dist_dir else os.path.join(output, "dist")
    os.makedirs(build_root, exist_ok=True)
    build = tempfile.mkdtemp(prefix="build-", dir=build_root)

    sys.path.insert(0, app)
    from harness import __version__
    assets = os.path.join(app, "assets")
    icon = ["--icon", os.path.abspath(a.icon) if a.icon else os.path.join(assets, "ghc.ico")]
    shim = ["--add-binary", os.path.join(sys.base_prefix, "api-ms-win-core-path-l1-1-0.dll")
            + os.pathsep + "."]
    for path in crt_files:
        shim += ["--add-binary", path + os.pathsep + "."]
    layout = ["--contents-directory", "."]

    print("== 1/3 GHC.exe (%s)" % __version__)
    pyi("--onedir", "--noconsole", "--name", "GHC", "--paths", app, "--distpath", os.path.join(build, "app"),
        "--workpath", os.path.join(build, "work-app"), "--specpath", build, *icon,
        *layout, *shim,
        "--add-data", assets + os.pathsep + "assets",
        "--add-data", os.path.join(app, "locales") + os.pathsep + "locales",
        os.path.join(app, "run_ghc.py"))
    src = os.path.join(build, "app", "GHC")
    copy_python_runtime(os.path.join(src, "python-runtime"), crt_files)
    shutil.copytree(os.path.join(app, "skill"), os.path.join(src, "skill"))

    if a.app_only:
        os.makedirs(dist, exist_ok=True)
        app_version = __version__ + "-PythonVista"
        name = "GHC-v%s-%s" % (app_version, datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
        result = tempfile.mkdtemp(prefix=name + "-", dir=dist)
        shutil.copytree(src, result, dirs_exist_ok=True)
        print("OK:", os.path.join(result, "GHC.exe"))
        return

    print("== 2/3 payload.zip")
    payload = os.path.join(build, "payload.zip")
    with zipfile.ZipFile(payload, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(src):
            for f in files:
                full = os.path.join(root, f)
                z.write(full, os.path.relpath(full, src))

    print("== 3/3 GHC-Setup.exe")
    info = os.path.join(build, "_build_info.py")
    with open(info, "w") as f:
        f.write('VERSION = %r\nRUNTIME_VERSION = %r\n' %
                (__version__, ".".join(str(part) for part in sys.version_info[:3])))
    setup_dist = os.path.join(build, "setup-dist")
    pyi("--onefile", "--noconsole", "--name", "GHC-Setup", "--distpath", setup_dist,
        "--workpath", os.path.join(build, "work-setup"), "--specpath", build,
        "--paths", build, "--hidden-import", "_build_info",
        "--add-data", payload + os.pathsep + ".",
        "--add-data", os.path.join(HERE, "installer", "locales") + os.pathsep + "locales",
        *icon, *shim,
        os.path.join(HERE, "installer", "installer.py"))
    setup_version = __version__ + "-PythonVista"
    result = publish_setup(os.path.join(setup_dist, "GHC-Setup.exe"), dist, setup_version)
    print("OK:", result)


if __name__ == "__main__":
    main()
