"""GHC installer / uninstaller (Tkinter, stdlib only; PythonVista 3.15.3 x86, Vista SP2+).

Per-user install: no administrator rights needed (shortcuts and the Run key are per-user).
The same exe is copied to <dir>\\uninstall.exe and run with --uninstall to remove everything.
"""
import argparse
import ctypes
import http.client
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import zipfile
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import legacy_browser
import python_runtime
import setup_translations
from setup_translations import t

try:
    from _build_info import VERSION, RUNTIME_VERSION
except ImportError:
    VERSION = "dev"
    RUNTIME_VERSION = "3.15.3"

IS_WIN = sys.platform == "win32"
if IS_WIN:
    import winreg

APP_NAME = "GHC Multi-AI"
SETUP_NAME = "General Harness Core"
EXE_NAME = "GHC.exe"
DEFAULT_DIR = r"C:\GHC"
MANIFEST = "install.json"
UNINSTALLER = "uninstall.exe"
LNK_NAME = APP_NAME + ".lnk"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_VALUE = "GHC"
UNINSTALL_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\GHC"
UNINSTALL_ROOT = r"Software\Microsoft\Windows\CurrentVersion\Uninstall"
INVENTORY_RELATIVE = os.path.join("skill", "sys-installed-apps", "inventory.md")
SKILL_DATA_MARKER = "<!-- GHC-SKILL-DATA -->"
INVENTORY_TEMPLATE_MARKER = "<!-- GHC-INVENTORY-TEMPLATE -->"
RELEASE_API = "https://api.github.com/repos/azevedosgustavo/GHC/releases/tags/%s"
MAX_RELEASE_BYTES = 2 * 1024 * 1024
RELEASE_TIMEOUT = 5
NOWIN = 0x08000000 if IS_WIN else 0  # CREATE_NO_WINDOW
DETACHED = 0x00000008 if IS_WIN else 0
CSIDL_PROGRAMS, CSIDL_DESKTOP = 0x02, 0x10


# --- helpers ---------------------------------------------------------
def resource(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


def run(cmd):
    # stdin must be redirected: windowed PyInstaller apps have no valid stdin handle
    return subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, creationflags=NOWIN)


def special_folder(csidl):
    buf = ctypes.create_unicode_buffer(260)
    ctypes.windll.shell32.SHGetFolderPathW(None, csidl, None, 0, buf)
    return buf.value


def pinned_dir():
    return os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Internet Explorer",
                        "Quick Launch", "User Pinned", "TaskBar")


def app_running():
    if not IS_WIN:
        return False
    out = run(["tasklist", "/FI", "IMAGENAME eq " + EXE_NAME, "/NH"]).stdout
    return EXE_NAME.lower() in out.decode("mbcs", "replace").lower()


def stop_app():
    if IS_WIN:
        run(["taskkill", "/F", "/IM", EXE_NAME])


def validate_dir(dest):
    if not os.path.isabs(dest):
        return t("validation.absolute", path=DEFAULT_DIR)
    dest = os.path.normpath(dest)
    if os.path.dirname(dest) == dest:
        return t("validation.root", path=DEFAULT_DIR)
    if os.path.exists(dest):
        if not os.path.isdir(dest):
            return t("validation.file")
        if os.listdir(dest) and not os.path.isfile(os.path.join(dest, MANIFEST)):
            return t("validation.not_empty")
    return None


def load_manifest(dest):
    try:
        with open(os.path.join(dest, MANIFEST), encoding="utf-8") as f:
            return json.load(f)
    except (IOError, ValueError):
        return None


def extract_payload(dest, progress=lambda i, n: None):
    """Extracts payload.zip into dest; returns relative file paths."""
    root = os.path.normcase(os.path.realpath(dest))
    files = []
    with zipfile.ZipFile(resource("payload.zip")) as z:
        infos = z.infolist()
        for i, info in enumerate(infos, 1):
            target = os.path.realpath(os.path.join(dest, info.filename))
            if not os.path.normcase(target).startswith(root + os.sep):
                raise ValueError(t("validation.invalid_package", path=info.filename))
            rel = os.path.relpath(target, os.path.realpath(dest))
            is_skill = os.path.normpath(info.filename).split(os.sep)[0].lower() == "skill"
            if info.filename.endswith("/"):
                os.makedirs(target, exist_ok=True)
            else:
                os.makedirs(os.path.dirname(target), exist_ok=True)
                if is_skill:
                    try:
                        out = open(target, "xb")
                    except FileExistsError:
                        if not os.path.isfile(target):
                            raise ValueError(t("validation.invalid_skill", path=target))
                    else:
                        try:
                            with out, z.open(info) as src:
                                shutil.copyfileobj(src, out)
                        except (OSError, EOFError, zipfile.BadZipFile, RuntimeError):
                            os.remove(target)
                            raise
                else:
                    with z.open(info) as src, open(target, "wb") as out:
                        shutil.copyfileobj(src, out)
                    files.append(rel)
            progress(i, len(infos))
    return files


def verify_runtime(exe):
    """Checks the installed application without requiring a system Python."""
    with tempfile.TemporaryDirectory() as temp:
        report = os.path.join(temp, "runtime-check.txt")
        env = os.environ.copy()
        env.pop("PYTHONHOME", None)
        env.pop("PYTHONPATH", None)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        # Output goes to DEVNULL: orphan grandchildren holding pipes would block a timed-out wait.
        proc = subprocess.Popen([exe, "--self-test", report], cwd=temp,
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, creationflags=NOWIN, env=env)
        try:
            proc.wait(timeout=60)
        except subprocess.TimeoutExpired:
            subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, creationflags=NOWIN)
            proc.kill()
            raise RuntimeError(t("validation.check_timeout"))
        if os.path.isfile(report):
            with open(report, encoding="utf-8") as f:
                details = f.read(4096)
        else:
            details = t("validation.no_report")
        if proc.returncode != 0 or details != "OK":
            raise RuntimeError(t("validation.check_failed", code=proc.returncode, details=details))


def release_changelog(version):
    """Returns release notes when reachable; an unavailable changelog is optional."""
    if not isinstance(version, str) or not re.fullmatch(r"v?\d+\.\d+\.\d+", version):
        return None
    tag = version if version.startswith("v") else "v" + version
    request = urllib.request.Request(
        RELEASE_API % tag,
        headers={"User-Agent": "GHC-Setup", "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(request, timeout=RELEASE_TIMEOUT) as response:
            data = response.read(MAX_RELEASE_BYTES + 1)
        if len(data) > MAX_RELEASE_BYTES:
            return None
        release = json.loads(data.decode("utf-8"))
    except (http.client.HTTPException, OSError, UnicodeError, ValueError):
        return None
    if not isinstance(release, dict) or release.get("tag_name") != tag:
        return None
    body = release.get("body")
    if not isinstance(body, str):
        return None
    return body.strip() or None


def completion_message(updated, notes, changelog):
    if updated:
        if not changelog:
            text = t("setup.updated")
        else:
            text = t("setup.updated") + "\n\n" + t("setup.release_notes") + "\n\n" + changelog
    else:
        text = t("setup.complete")
    if notes:
        text += "\n\n" + "\n".join(notes)
    return text


def settings_path():
    return os.path.join(os.path.expanduser("~"), ".copilot-harness", "settings.json")


def read_settings():
    try:
        with open(settings_path(), encoding="utf-8") as source:
            data = json.load(source)
    except FileNotFoundError:
        return {}
    if not isinstance(data, dict):
        raise ValueError(t("setup.settings_invalid"))
    return data


def save_initial_language(language):
    settings = read_settings()
    if "language" in settings:
        return
    settings["language"] = language
    directory = os.path.dirname(settings_path())
    os.makedirs(directory, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".settings-", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as target:
            json.dump(settings, target, ensure_ascii=False)
        os.replace(temporary, settings_path())
    finally:
        if os.path.exists(temporary):
            os.remove(temporary)


def _registry_text(key, name, default=""):
    try:
        value = winreg.QueryValueEx(key, name)[0]
    except OSError:
        return default
    if isinstance(value, str):
        return value.strip() or default
    if isinstance(value, (int, float)):
        return str(value)
    return default


def _application_path(key):
    location = _registry_text(key, "InstallLocation")
    if location:
        return os.path.expandvars(location)
    icon = _registry_text(key, "DisplayIcon")
    if icon:
        if icon.startswith('"') and '"' in icon[1:]:
            icon = icon[1:icon.find('"', 1)]
        else:
            match = re.match(r"^(.*?\.exe)(?:,\s*-?\d+)?$", icon, re.IGNORECASE)
            if match:
                icon = match.group(1)
        return os.path.expandvars(icon)
    return "Not provided by registry"


def _excluded_application(name, key):
    release_type = _registry_text(key, "ReleaseType")
    if _registry_text(key, "SystemComponent") in ("1", "True", "true"):
        return True
    excluded = re.compile(
        r"\b(redistributable|hotfix|security update|update rollup|service pack|"
        r"driver(?: package)?|kb\d+)\b", re.IGNORECASE)
    return bool(excluded.search(name) or excluded.search(release_type))


def installed_applications():
    if not IS_WIN:
        return []
    applications = {}
    views = [winreg.KEY_READ]
    wow64 = getattr(winreg, "KEY_WOW64_64KEY", 0)
    if wow64:
        views.append(winreg.KEY_READ | wow64)
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for access in views:
            try:
                root = winreg.OpenKey(hive, UNINSTALL_ROOT, 0, access)
            except OSError:
                continue
            with root:
                index = 0
                while True:
                    try:
                        subkey = winreg.EnumKey(root, index)
                    except OSError:
                        break
                    index += 1
                    try:
                        key = winreg.OpenKey(root, subkey, 0, winreg.KEY_READ)
                    except OSError:
                        continue
                    with key:
                        name = _registry_text(key, "DisplayName")
                        if not name or _excluded_application(name, key):
                            continue
                        version = _registry_text(key, "DisplayVersion", "Unknown")
                        path = _application_path(key)
                    identity = (name.casefold(), version.casefold(), os.path.normcase(path))
                    applications[identity] = {"name": name, "version": version, "path": path}
    return sorted(applications.values(), key=lambda item: item["name"].casefold())


def _inventory_cell(value):
    return str(value).replace("\r", " ").replace("\n", " ").replace("|", r"\|")


def _inventory_contents(applications):
    lines = [
        SKILL_DATA_MARKER,
        "",
        "# Installed applications inventory",
        "",
        "Generated by GHC setup. Entries are data and may become outdated.",
        "The `sys-installed-apps` skill may maintain this file.",
        "",
        "Generated: " + time.strftime("%Y-%m-%d %H:%M:%S"),
        "",
        "| Name | Version | Path | Last used |",
        "| --- | --- | --- | --- |",
    ]
    if applications:
        for app in applications:
            lines.append("| %s | %s | %s | %s |" %
                         (tuple(_inventory_cell(app[key]) for key in ("name", "version", "path")) +
                          ("Not recorded",)))
    else:
        lines.append("| No installed applications found | Unknown | Not provided by registry | Not recorded |")
    return "\n".join(lines) + "\n"


def create_initial_inventory(dest):
    directory = os.path.join(dest, "skill", "sys-installed-apps")
    path = os.path.join(dest, INVENTORY_RELATIVE)
    os.makedirs(directory, exist_ok=True)
    if os.path.isfile(path):
        with open(path, "rb") as existing:
            data_marker = existing.readline().decode("ascii", "ignore").strip()
            template_marker = existing.readline().decode("ascii", "ignore").strip()
            if data_marker != SKILL_DATA_MARKER or template_marker != INVENTORY_TEMPLATE_MARKER:
                return False
    contents = _inventory_contents(installed_applications())
    fd, temporary = tempfile.mkstemp(prefix=".inventory-", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as output:
            output.write(contents)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.remove(temporary)
    return True


# --- Windows integration ---------------------------------------------
def _vq(s):
    return '"' + s.replace('"', '""') + '"'


def shortcut_vbs(lnks, target, workdir):
    """VBScript that creates every .lnk in `lnks` pointing at `target`."""
    lines = ['Set sh = CreateObject("WScript.Shell")']
    for lnk in lnks:
        lines += ["Set l = sh.CreateShortcut(%s)" % _vq(lnk),
                  "l.TargetPath = %s" % _vq(target),
                  "l.WorkingDirectory = %s" % _vq(workdir),
                  "l.Description = %s" % _vq(APP_NAME),
                  "l.IconLocation = %s" % _vq(target + ",0"),
                  "l.Save"]
    return "\r\n".join(lines) + "\r\n"


def pin_vbs(lnk, verb):
    folder, name = os.path.split(lnk)
    return ('Set app = CreateObject("Shell.Application")\r\n'
            "Set it = app.NameSpace(%s).ParseName(%s)\r\n"
            "it.InvokeVerb %s\r\n") % (_vq(folder), _vq(name), _vq(verb))


def run_vbs(text):
    fd, path = tempfile.mkstemp(suffix=".vbs")
    os.close(fd)
    try:
        with open(path, "w", encoding="utf-16") as f:  # BOM: WSH reads it as Unicode
            f.write(text)
        r = run(["cscript", "//nologo", path])
        if r.returncode != 0:
            raise RuntimeError(r.stderr.decode("mbcs", "replace") or r.stdout.decode("mbcs", "replace"))
    finally:
        os.remove(path)


def pin_to_taskbar(lnk):
    """Best effort. Windows 7 honours the 'taskbarpin' verb; newer versions may ignore it."""
    try:
        run_vbs(pin_vbs(lnk, "taskbarpin"))
    except (RuntimeError, OSError):
        pass
    d = pinned_dir()
    pinned = os.path.join(d, LNK_NAME)
    if not os.path.exists(pinned) and os.path.isdir(d):
        shutil.copy2(lnk, pinned)
    return os.path.exists(pinned)


def unpin_from_taskbar(lnk):
    try:
        if os.path.exists(lnk):
            run_vbs(pin_vbs(lnk, "taskbarunpin"))
    except (RuntimeError, OSError):
        pass
    try:
        os.remove(os.path.join(pinned_dir(), LNK_NAME))
    except OSError:
        pass


def set_autostart(exe, enabled):
    if not IS_WIN:
        return
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if enabled:
            winreg.SetValueEx(k, RUN_VALUE, 0, winreg.REG_SZ, '"%s" --minimized' % exe)
        else:
            try:
                winreg.DeleteValue(k, RUN_VALUE)
            except OSError:
                pass


def register_uninstall(dest, size_kb):
    if not IS_WIN:
        return
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY) as k:
        un = os.path.join(dest, UNINSTALLER)
        for name, val in (("DisplayName", APP_NAME), ("DisplayVersion", VERSION),
                          ("Publisher", "GHC"), ("InstallLocation", dest),
                          ("DisplayIcon", os.path.join(dest, EXE_NAME)),
                          ("UninstallString", '"%s" --uninstall' % un)):
            winreg.SetValueEx(k, name, 0, winreg.REG_SZ, val)
        winreg.SetValueEx(k, "EstimatedSize", 0, winreg.REG_DWORD, size_kb)
        winreg.SetValueEx(k, "NoModify", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(k, "NoRepair", 0, winreg.REG_DWORD, 1)


def unregister_uninstall():
    if IS_WIN:
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY)
        except OSError:
            pass


# --- install / uninstall ---------------------------------------------
def remove_files(dest, rel_files):
    for rel in rel_files:
        try:
            os.remove(os.path.join(dest, rel))
        except OSError:
            pass
    for root, dirs, _ in os.walk(dest, topdown=False):
        for d in dirs:
            try:
                os.rmdir(os.path.join(root, d))
            except OSError:
                pass


def save_manifest(dest, files, shortcuts, taskbar):
    path = os.path.join(dest, MANIFEST)
    fd, temporary = tempfile.mkstemp(prefix=".install-", dir=dest)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"version": VERSION, "files": files, "shortcuts": shortcuts,
                       "taskbar": taskbar}, f)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.remove(temporary)


class RuntimeRecoveryError(Exception):
    pass


def install_experimental_runtime(dest, files, version, log):
    runtime = os.path.join(dest, "python-runtime")
    with tempfile.TemporaryDirectory(prefix=".ghc-runtime-", dir=dest) as temp:
        candidate, release = python_runtime.prepare_runtime(version, temp, log)
        new_files = []
        for root, _, names in os.walk(candidate):
            for name in names:
                new_files.append(os.path.join("python-runtime", os.path.relpath(
                    os.path.join(root, name), candidate)))
        old_files = [f for f in files if f.split(os.sep)[0].lower() != "python-runtime"]
        backup = os.path.join(dest, os.path.basename(temp) + "-backup")
        os.replace(runtime, backup)
        try:
            os.replace(candidate, runtime)
            verify_runtime(os.path.join(dest, EXE_NAME))
            updated = old_files + new_files
            save_manifest(dest, updated, [], False)
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError):
            try:
                if os.path.exists(runtime):
                    os.replace(runtime, candidate)
                os.replace(backup, runtime)
            except OSError as e:
                raise RuntimeRecoveryError(t("runtime.restore_failed", path=backup, error=e)) from e
            raise
        try:
            shutil.rmtree(backup)
        except OSError as e:
            log(t("runtime.backup_failed", path=backup, error=e))
        return updated, release


def install(dest, opts, log=print, progress=lambda i, n: None):
    """opts: startmenu, desktop, taskbar, autostart (bools). Returns a list of notes."""
    version = None
    if IS_WIN:
        version = python_runtime.windows_version()
        if not python_runtime.supported_windows(version):
            raise ValueError(t("setup.unsupported"))
        if opts.get("experimental_runtime") and version[:2] < (6, 3):
            raise ValueError(t("setup.runtime_unsupported"))
    dest = os.path.normpath(dest)
    err = validate_dir(dest)
    if err:
        raise ValueError(err)
    notes = []
    old = load_manifest(dest)
    if app_running():
        stop_app()
    if old:
        log(t("setup.removing_old"))
        remove_files(dest, old.get("files", []))
        if IS_WIN:
            for lnk in old.get("shortcuts", []):
                if os.path.basename(lnk) in ("Copilot Harness.lnk", "GHC.lnk", "GHC - Multi-AI.lnk"):
                    try:
                        os.remove(lnk)
                    except FileNotFoundError:
                        pass
    os.makedirs(dest, exist_ok=True)
    log(t("setup.copying"))
    files = extract_payload(dest, progress)
    os.makedirs(os.path.join(dest, "skill"), exist_ok=True)
    exe = os.path.join(dest, EXE_NAME)

    save_manifest(dest, files, [], False)

    if IS_WIN:
        log(t("setup.checking"))
        verify_runtime(exe)
        if opts.get("experimental_runtime"):
            try:
                files, release = install_experimental_runtime(dest, files, version, log)
                notes.append(t("setup.runtime_installed", version=release))
            except (OSError, RuntimeError, ValueError, zipfile.BadZipFile,
                    subprocess.SubprocessError) as e:
                notes.append(t("setup.runtime_failed", error=e, version=RUNTIME_VERSION))
        else:
            notes.append(t("setup.runtime_included", version=RUNTIME_VERSION))

    if getattr(sys, "frozen", False):
        shutil.copy2(sys.executable, os.path.join(dest, UNINSTALLER))

    shortcuts = []
    if IS_WIN:
        lnks = []
        if opts.get("startmenu"):
            lnks.append(os.path.join(special_folder(CSIDL_PROGRAMS), LNK_NAME))
        if opts.get("desktop"):
            lnks.append(os.path.join(special_folder(CSIDL_DESKTOP), LNK_NAME))
        taskbar_lnk = os.path.join(dest, LNK_NAME)
        if opts.get("taskbar"):
            lnks.append(taskbar_lnk)
        if lnks:
            log(t("setup.shortcuts"))
            run_vbs(shortcut_vbs(lnks, exe, dest))
            shortcuts = lnks
        if opts.get("taskbar") and not pin_to_taskbar(taskbar_lnk):
            notes.append(t("setup.pin_failed"))
        set_autostart(exe, bool(opts.get("autostart")))
        size_kb = sum(os.path.getsize(os.path.join(dest, f)) for f in files) // 1024
        register_uninstall(dest, size_kb)

    save_manifest(dest, files, shortcuts, bool(opts.get("taskbar")))
    try:
        create_initial_inventory(dest)
    except OSError as e:
        notes.append(t("setup.inventory_failed", error=e))
    if "language" in opts:
        try:
            save_initial_language(opts["language"])
        except (OSError, ValueError, UnicodeError) as e:
            notes.append(t("setup.settings_failed", error=e))
    return notes


def uninstall(dest, remove_data, log=print):
    dest = os.path.normpath(dest)
    man = load_manifest(dest) or {}
    if app_running():
        stop_app()
    log(t("uninstall.removing_settings"))
    if man.get("taskbar"):
        unpin_from_taskbar(os.path.join(dest, LNK_NAME))
    set_autostart(os.path.join(dest, EXE_NAME), False)
    unregister_uninstall()
    for lnk in man.get("shortcuts", []):
        try:
            os.remove(lnk)
        except OSError:
            pass
    log(t("uninstall.removing_files"))
    remove_files(dest, man.get("files", []))
    if remove_data:
        shutil.rmtree(os.path.join(os.path.expanduser("~"), ".copilot-harness"), ignore_errors=True)
    # the running uninstaller (and manifest) can only be deleted after this process exits
    if IS_WIN:
        cmd = ('ping 127.0.0.1 -n 6 >nul & del /f /q "%s" "%s" & rmdir "%s"'
               % (os.path.join(dest, UNINSTALLER), os.path.join(dest, MANIFEST), dest))
        subprocess.Popen("cmd /c " + cmd, cwd=tempfile.gettempdir(), creationflags=NOWIN | DETACHED,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        for f in (UNINSTALLER, MANIFEST):
            try:
                os.remove(os.path.join(dest, f))
            except OSError:
                pass
        try:
            os.rmdir(dest)
        except OSError:
            pass


def launch(dest):
    subprocess.Popen([os.path.join(dest, EXE_NAME)], cwd=dest, creationflags=DETACHED,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# --- GUI -------------------------------------------------------------
class Wizard(tk.Tk):
    def __init__(self, dest, version):
        super().__init__()
        self.title(t("setup.title", name=SETUP_NAME, version=VERSION))
        self.version = version
        self.resizable(False, False)
        st = ttk.Style(self)
        if "vista" in st.theme_names():
            st.theme_use("vista")  # native Aero look on Windows
        self.q = queue.Queue()
        f = ttk.Frame(self, padding=16)
        f.pack(fill="both", expand=True)
        ttk.Label(f, text=SETUP_NAME, font=("Segoe UI", 16, "bold")).pack(anchor="w")
        ttk.Label(f, text=t("setup.intro")).pack(anchor="w", pady=(0, 10))
        ttk.Label(f, text=t("setup.directory")).pack(anchor="w")
        row = ttk.Frame(f)
        row.pack(fill="x", pady=(2, 10))
        self.dir_var = tk.StringVar(value=dest)
        self.dir_entry = ttk.Entry(row, textvariable=self.dir_var, width=48)
        self.dir_entry.pack(side="left", fill="x", expand=True)
        self.browse = ttk.Button(row, text=t("setup.browse"), command=self._browse)
        self.browse.pack(side="left", padx=(6, 0))
        self.vars = {}
        self.checks = []
        for key, text, default in (
                ("startmenu", t("setup.startmenu"), True),
                ("desktop", t("setup.desktop"), True),
                ("taskbar", t("setup.taskbar"), False),
                ("autostart", t("setup.autostart"), False),
                ("launch", t("setup.launch"), True)):
            self.vars[key] = tk.BooleanVar(value=default)
            c = ttk.Checkbutton(f, text=text, variable=self.vars[key])
            c.pack(anchor="w", pady=1)
            self.checks.append(c)
        if version[:2] >= (6, 3):
            self.vars["experimental_runtime"] = tk.BooleanVar(value=False)
            c = ttk.Checkbutton(
                f, text=t("setup.experimental"),
                variable=self.vars["experimental_runtime"])
            c.pack(anchor="w", pady=1)
            self.checks.append(c)
        self.bar = ttk.Progressbar(f, length=400)
        self.bar.pack(fill="x", pady=(12, 2))
        self.msg = ttk.Label(f, text="")
        self.msg.pack(anchor="w")
        btns = ttk.Frame(f)
        btns.pack(fill="x", pady=(10, 0))
        self.cancel = ttk.Button(btns, text=t("setup.cancel"), command=self.destroy)
        self.cancel.pack(side="right")
        self.go = ttk.Button(btns, text=t("setup.install"), command=self._start)
        self.go.pack(side="right", padx=6)
        self.after(100, self._poll)

    def _browse(self):
        d = filedialog.askdirectory(initialdir=os.path.dirname(self.dir_var.get()) or "C:\\")
        if d:
            self.dir_var.set(os.path.normpath(os.path.join(d, "GHC")) if os.listdir(d) else os.path.normpath(d))

    def _start(self):
        dest = os.path.normpath(self.dir_var.get().strip())
        err = validate_dir(dest)
        if err:
            messagebox.showerror(APP_NAME, err)
            return
        if app_running() and not messagebox.askyesno(
                APP_NAME, t("setup.running", name=APP_NAME)):
            return
        self.opts = {k: v.get() for k, v in self.vars.items()}
        self.opts["language"] = setup_translations.language
        self.dest = dest
        for w in [self.go, self.browse, self.dir_entry] + self.checks:
            w.state(["disabled"])
        threading.Thread(target=self._work, daemon=True).start()

    def _work(self):
        try:
            updated = load_manifest(self.dest) is not None
            notes = install(self.dest, self.opts, log=lambda s: self.q.put(("log", s)),
                            progress=lambda i, n: self.q.put(("pct", 100.0 * i / n)))
            changelog = release_changelog(VERSION) if updated else None
            self.q.put(("done", notes, changelog, updated))
        except Exception as e:
            self.q.put(("error", str(e)))

    def _show_changelog(self, text):
        window = tk.Toplevel(self)
        window.title(t("setup.updated_title"))
        window.geometry("760x520")
        window.transient(self)
        window.columnconfigure(0, weight=1)
        window.rowconfigure(0, weight=1)
        content = ttk.Frame(window, padding=12)
        content.grid(row=0, column=0, sticky="nsew")
        content.columnconfigure(0, weight=1)
        content.rowconfigure(0, weight=1)
        body = tk.Text(content, wrap="word", width=80, height=24)
        scrollbar = ttk.Scrollbar(content, orient="vertical", command=body.yview)
        body.configure(yscrollcommand=scrollbar.set)
        body.insert("1.0", text)
        body.configure(state="disabled")
        body.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        ttk.Button(content, text=t("setup.close"), command=window.destroy).grid(
            row=1, column=0, columnspan=2, sticky="e", pady=(10, 0))
        window.grab_set()
        self.wait_window(window)

    def _poll(self):
        try:
            while True:
                ev = self.q.get_nowait()
                if ev[0] == "log":
                    self.msg.config(text=ev[1])
                elif ev[0] == "pct":
                    self.bar["value"] = ev[1]
                elif ev[0] == "error":
                    messagebox.showerror(APP_NAME, t("setup.failed", error=ev[1]))
                    for w in [self.go, self.browse, self.dir_entry] + self.checks:
                        w.state(["!disabled"])
                elif ev[0] == "done":
                    text = completion_message(ev[3], ev[1], ev[2])
                    if ev[3] and ev[2]:
                        self._show_changelog(text)
                    else:
                        messagebox.showinfo(APP_NAME, text)
                    if self.opts.get("launch"):
                        launch(self.dest)
                    if self._offer_browser():
                        return
                    self._finish()
                    return
                elif ev[0] == "browser_done":
                    if ev[1]:
                        messagebox.showinfo(APP_NAME, t("browser.started", path=ev[1]))
                    else:
                        messagebox.showwarning(APP_NAME, t("browser.failed", error=ev[2]))
                    self._finish()
                    return
        except queue.Empty:
            pass
        self.after(100, self._poll)

    def _offer_browser(self):
        if not legacy_browser.needs_check(self.version):
            return False
        try:
            found = legacy_browser.has_browser()
        except OSError as e:
            messagebox.showwarning(APP_NAME, t("browser.checking_failed", error=e))
            return False
        if found or not messagebox.askyesno(APP_NAME, t("browser.offer")):
            return False
        self.cancel.state(["disabled"])
        self.protocol("WM_DELETE_WINDOW", lambda: None)
        self.msg.config(text=t("browser.downloading"))
        threading.Thread(target=self._download_browser, daemon=True).start()
        self.after(100, self._poll)
        return True

    def _download_browser(self):
        try:
            path = legacy_browser.download_and_start()
            self.q.put(("browser_done", path, None))
        except (OSError, ValueError, http.client.HTTPException) as e:
            self.q.put(("browser_done", None, str(e)))

    def _finish(self):
        self.destroy()


def run_uninstall_gui(dest):
    root = tk.Tk()
    root.withdraw()
    if messagebox.askyesno(APP_NAME, t("uninstall.confirm", name=APP_NAME, path=dest)):
        data = messagebox.askyesno(APP_NAME, t("uninstall.remove_data"))
        try:
            uninstall(dest, data)
            messagebox.showinfo(APP_NAME, t("uninstall.complete"))
        except Exception as e:
            messagebox.showerror(APP_NAME, t("uninstall.failed", error=e))
    root.destroy()


def main(argv=None):
    p = argparse.ArgumentParser(prog="GHC-Setup")
    p.add_argument("--verify-package", metavar="REPORT",
                   help="verificar o pacote em pasta temporaria e gravar o resultado")
    p.add_argument("--uninstall", action="store_true")
    p.add_argument("--silent", action="store_true", help="instala sem interface")
    p.add_argument("--dir", default=DEFAULT_DIR)
    p.add_argument("--startmenu", action="store_true")
    p.add_argument("--desktop", action="store_true")
    p.add_argument("--taskbar", action="store_true")
    p.add_argument("--autostart", action="store_true")
    p.add_argument("--experimental-runtime", action="store_true",
                   help="(silent) usar runtime Python experimental no Windows 8.1 ou superior")
    p.add_argument("--launch", action="store_true", help="(silent) executar ao concluir")
    a = p.parse_args(argv)

    if a.verify_package:
        try:
            with tempfile.TemporaryDirectory() as temp:
                extract_payload(temp)
                verify_runtime(os.path.join(temp, EXE_NAME))
        except (OSError, RuntimeError, ValueError, zipfile.BadZipFile) as e:
            with open(a.verify_package, "w", encoding="utf-8") as f:
                f.write("%s: %s" % (type(e).__name__, e))
            return 1
        with open(a.verify_package, "w", encoding="utf-8") as f:
            f.write("OK")
        return 0

    frozen_uninstaller = getattr(sys, "frozen", False) and \
        os.path.basename(sys.executable).lower() == UNINSTALLER
    language_error = None
    settings_error = None
    try:
        selected_language = setup_translations.detect()
    except OSError as e:
        selected_language = "en-US"
        language_error = e
    if a.uninstall or frozen_uninstaller:
        try:
            selected_language = read_settings().get("language", selected_language)
        except (OSError, ValueError, UnicodeError) as e:
            settings_error = e
    setup_translations.select(selected_language)
    for key, error in (("setup.language_failed", language_error),
                       ("setup.settings_read_failed", settings_error)):
        if error is not None:
            if a.silent:
                print(t(key, error=error), file=sys.stderr)
            else:
                messagebox.showwarning(APP_NAME, t(key, error=error))
    if a.uninstall or frozen_uninstaller:
        dest = os.path.dirname(os.path.abspath(sys.executable)) if getattr(sys, "frozen", False) else a.dir
        if a.silent:
            uninstall(dest, False)
        else:
            run_uninstall_gui(dest)
        return 0
    try:
        version = python_runtime.windows_version()
        if not python_runtime.supported_windows(version):
            raise ValueError(t("setup.unsupported"))
    except (OSError, RuntimeError, ValueError) as e:
        if a.silent:
            print(t("setup.error_prefix", error=e), file=sys.stderr)
        else:
            messagebox.showerror(APP_NAME, str(e))
        return 1
    if a.silent:
        opts = {k: getattr(a, k) for k in ("startmenu", "desktop", "taskbar", "autostart",
                                          "experimental_runtime")}
        opts["language"] = selected_language
        try:
            for note in install(a.dir, opts):
                print(note)
        except ValueError as e:
            print(t("setup.error_prefix", error=e), file=sys.stderr)
            return 1
        if a.launch:
            launch(a.dir)
        return 0
    Wizard(a.dir, version).mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
