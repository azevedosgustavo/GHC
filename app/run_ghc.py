"""Entry point used to build GHC.exe with PyInstaller."""
import sys
import os


def self_test(report):
    try:
        import ssl
        import tkinter
        import harness.agent
        import harness.attachments
        import harness.auth
        import harness.cli
        import harness.client
        import harness.gui
        import harness.model_router
        import harness.resources
        import harness.storage
        import pypdf
        import docx
        import openpyxl
        import yaml
        import harness.theme
        import harness.tools
        import harness.tray
        import harness.uiTranslations
        import harness.sysTranslations
        import subprocess

        tkinter.Tcl().eval("info patchlevel")
        for name in ("logo.png", "logo-small.png", "ghc.ico", "tray.ico",
                     "attach-light.png", "attach-dark.png", "erase-light.png", "erase-dark.png"):
            path = harness.resources.asset_path(name)
            if not os.path.isfile(path):
                raise RuntimeError("Recurso de imagem ausente: " + path)
        for lang in harness.uiTranslations.SUPPORTED_LANGUAGES:
            path = harness.resources.locale_path("ui", lang)
            if not os.path.isfile(path):
                raise RuntimeError("Recurso de idioma ausente: " + path)
        harness.sysTranslations.prompt("system")
        ssl.create_default_context()
        import tempfile
        # Temp files instead of pipes: a grandchild holding a pipe would block a timed-out wait.
        with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
            proc = subprocess.Popen(
                [harness.tools.python_executable(), "-c",
                 "import json, ssl, sqlite3, docx, openpyxl, pypdf; "
                 "from reportlab.pdfgen import canvas; from PIL import Image; print('OK')"],
                env=harness.tools._python_env(), stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                creationflags=0x08000000 if sys.platform == "win32" else 0)
            try:
                proc.wait(timeout=30)
            except subprocess.TimeoutExpired:
                proc.kill()
                raise RuntimeError("Tempo excedido ao verificar o runtime Python.")
            out.seek(0)
            err.seek(0)
            stdout, stderr = out.read(), err.read()
        if proc.returncode or stdout.strip() != b"OK":
            raise RuntimeError("Falha no runtime Python: " + stderr.decode("utf-8", "replace"))
    except Exception as e:
        with open(report, "w", encoding="utf-8") as f:
            f.write("%s: %s" % (type(e).__name__, e))
        return 1
    with open(report, "w", encoding="utf-8") as f:
        f.write("OK")
    return 0

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--self-test":
        raise SystemExit(self_test(sys.argv[2]))
    from harness.cli import main
    raise SystemExit(main())
