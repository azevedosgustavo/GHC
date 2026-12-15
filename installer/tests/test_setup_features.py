import hashlib
import io
import json
import os
import string
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "installer"))
import installer
import legacy_browser
import setup_translations as translations


class SetupFeaturesTest(unittest.TestCase):
    def setUp(self):
        self.addCleanup(translations.select, "pt-BR")
        translations.select("pt-BR")
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.settings = os.path.join(self.temp.name, "config", "settings.json")
        patcher = mock.patch.object(installer, "settings_path", return_value=self.settings)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_translation_files_have_same_keys_and_placeholders(self):
        portuguese = translations.load("pt-BR")
        english = translations.load("en-US")
        self.assertEqual(portuguese.keys(), english.keys())
        formatter = string.Formatter()
        for section in portuguese:
            self.assertEqual(portuguese[section].keys(), english[section].keys())
            for key, text in portuguese[section].items():
                fields = {field for _, field, _, _ in formatter.parse(text) if field}
                translated = {field for _, field, _, _ in formatter.parse(english[section][key])
                              if field}
                self.assertEqual(fields, translated, section + "." + key)

    def test_detect_user_interface_language(self):
        kernel = mock.Mock()
        with mock.patch.object(translations.sys, "platform", "win32"), \
                mock.patch.object(translations.ctypes, "windll", mock.Mock(kernel32=kernel),
                                  create=True):
            for langid, expected in ((0x0416, "pt-BR"), (0x0816, "pt-BR"),
                                     (0x0409, "en-US"), (0x040c, "en-US")):
                kernel.GetUserDefaultUILanguage.return_value = langid
                self.assertEqual(translations.detect(), expected)
            kernel.GetUserDefaultUILanguage.return_value = 0
            with self.assertRaises(OSError):
                translations.detect()

    def test_missing_translation_falls_back_to_english(self):
        with mock.patch.object(translations, "labels", {}):
            self.assertEqual(translations.t("setup.complete"), "Installation complete.")

    def test_initial_language_preserves_other_settings_and_existing_preference(self):
        os.makedirs(os.path.dirname(self.settings))
        with open(self.settings, "w", encoding="utf-8") as target:
            json.dump({"theme": "dark", "model": "chosen"}, target)
        installer.save_initial_language("en-US")
        with open(self.settings, encoding="utf-8") as source:
            self.assertEqual(json.load(source), {"theme": "dark", "model": "chosen",
                                                 "language": "en-US"})
        installer.save_initial_language("pt-BR")
        with open(self.settings, encoding="utf-8") as source:
            self.assertEqual(json.load(source)["language"], "en-US")

    def test_invalid_settings_are_not_overwritten(self):
        os.makedirs(os.path.dirname(self.settings))
        with open(self.settings, "w", encoding="utf-8") as target:
            target.write("{broken")
        with self.assertRaises(ValueError):
            installer.save_initial_language("en-US")
        with open(self.settings, encoding="utf-8") as source:
            self.assertEqual(source.read(), "{broken")

    def test_silent_setup_saves_detected_language_without_browser_prompt(self):
        version = (6, 1, 7601, 1, 1)
        with mock.patch.object(translations, "detect", return_value="en-US"), \
                mock.patch.object(installer.python_runtime, "windows_version", return_value=version), \
                mock.patch.object(installer, "install", return_value=[]) as install, \
                mock.patch.object(legacy_browser, "has_browser") as browser, \
                mock.patch.object(installer.messagebox, "askyesno") as prompt:
            self.assertEqual(installer.main(["--silent", "--dir", self.temp.name]), 0)
        self.assertEqual(install.call_args.args[1]["language"], "en-US")
        browser.assert_not_called()
        prompt.assert_not_called()

    def test_uninstaller_uses_saved_language(self):
        installer.save_initial_language("pt-BR")
        with mock.patch.object(translations, "detect", return_value="en-US"), \
                mock.patch.object(installer, "run_uninstall_gui") as uninstall:
            self.assertEqual(installer.main(["--uninstall", "--dir", self.temp.name]), 0)
        uninstall.assert_called_once_with(self.temp.name)
        self.assertEqual(translations.language, "pt-BR")

    def test_browser_check_only_on_supported_vista_and_windows_7(self):
        for version, expected in (((6, 0, 6001, 1, 1), False),
                                  ((6, 0, 6002, 2, 1), True),
                                  ((6, 1, 7601, 1, 1), True),
                                  ((6, 2, 9200, 0, 1), False),
                                  ((10, 0, 22631, 0, 1), False)):
            self.assertEqual(legacy_browser.needs_check(version), expected)

    def test_registry_discovers_browsers_in_each_hive_and_view(self):
        import winreg

        class Key:
            def __init__(self, kind, value):
                self.kind = kind
                self.value = value

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

        executable = os.path.join(self.temp.name, "firefox.exe")
        with open(executable, "wb"):
            pass

        for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            for view in (winreg.KEY_WOW64_32KEY, winreg.KEY_WOW64_64KEY):
                for browser_name in ("Mozilla Firefox", "Supermium"):
                    def open_key(parent, path, _reserved=0, access=winreg.KEY_READ):
                        if parent == hive and path == legacy_browser.REGISTRY_PATH and access & view:
                            return Key("root", browser_name)
                        if isinstance(parent, Key) and path == browser_name:
                            return Key("name", browser_name)
                        if isinstance(parent, Key) and path == browser_name + r"\shell\open\command":
                            return Key("command", executable)
                        raise FileNotFoundError()

                    def query_value(key, _name):
                        return ('"%s" "%%1"' % key.value if key.kind == "command"
                                else key.value, winreg.REG_SZ)

                    with self.subTest(hive=hive, view=view, browser=browser_name), \
                            mock.patch.object(winreg, "OpenKey", side_effect=open_key), \
                            mock.patch.object(winreg, "QueryInfoKey", return_value=(1, 0, 0)), \
                            mock.patch.object(winreg, "EnumKey", return_value=browser_name), \
                            mock.patch.object(winreg, "QueryValueEx", side_effect=query_value):
                        self.assertTrue(legacy_browser.has_browser())
        with mock.patch.object(winreg, "OpenKey", side_effect=PermissionError("denied")):
            with self.assertRaises(PermissionError):
                legacy_browser.has_browser()

    def test_download_verifies_before_start_and_cleans_failed_download(self):
        data = b"official installer"
        digest = hashlib.sha256(data).hexdigest()

        def response(*_args, **_kwargs):
            return io.BytesIO(data)

        for valid in (False, True):
            directory = os.path.join(self.temp.name, "valid" if valid else "invalid")
            os.mkdir(directory)
            expected = digest if valid else "0" * 64
            with mock.patch.object(legacy_browser, "windows_architecture", return_value=32), \
                    mock.patch.dict(legacy_browser.ASSETS, {32: ("browser.exe", expected)}), \
                    mock.patch.object(legacy_browser.tempfile, "mkdtemp", return_value=directory), \
                    mock.patch.object(legacy_browser.urllib.request, "urlopen", side_effect=response), \
                    mock.patch.object(legacy_browser.os, "startfile", create=True) as start:
                if valid:
                    path = legacy_browser.download_and_start()
                    start.assert_called_once()
                    with open(path, "rb") as source:
                        self.assertEqual(source.read(), data)
                else:
                    with self.assertRaises(ValueError):
                        legacy_browser.download_and_start()
                    start.assert_not_called()
                    self.assertFalse(os.path.exists(directory))

    def test_windows_architecture_detects_wow64(self):
        kernel = mock.Mock()
        kernel.GetCurrentProcess.return_value = -1

        def detect_wow64(_process, result):
            import ctypes
            ctypes.cast(result, ctypes.POINTER(ctypes.c_int))[0] = 1
            return 1

        with mock.patch.object(legacy_browser.sys, "maxsize", 2**31 - 1), \
                mock.patch.object(legacy_browser.ctypes, "windll", mock.Mock(kernel32=kernel),
                                  create=True):
            kernel.IsWow64Process.side_effect = detect_wow64
            self.assertEqual(legacy_browser.windows_architecture(), 64)
            kernel.IsWow64Process.side_effect = None
            kernel.IsWow64Process.return_value = 1
            self.assertEqual(legacy_browser.windows_architecture(), 32)
            kernel.IsWow64Process.return_value = 0
            with self.assertRaises(OSError):
                legacy_browser.windows_architecture()

    def test_browser_prompt_respects_detection_and_failure(self):
        wizard = object.__new__(installer.Wizard)
        wizard.version = (6, 1, 7601, 1, 1)
        with mock.patch.object(legacy_browser, "has_browser", return_value=True), \
                mock.patch.object(installer.messagebox, "askyesno") as prompt:
            self.assertFalse(wizard._offer_browser())
            prompt.assert_not_called()
        with mock.patch.object(legacy_browser, "has_browser", side_effect=PermissionError("denied")), \
                mock.patch.object(installer.messagebox, "showwarning") as warning, \
                mock.patch.object(installer.messagebox, "askyesno") as prompt:
            self.assertFalse(wizard._offer_browser())
            warning.assert_called_once()
            prompt.assert_not_called()
        with mock.patch.object(legacy_browser, "has_browser", return_value=False), \
                mock.patch.object(installer.messagebox, "askyesno", return_value=False), \
                mock.patch.object(installer.threading, "Thread") as thread:
            self.assertFalse(wizard._offer_browser())
            thread.assert_not_called()

    def test_browser_download_started_only_after_consent(self):
        wizard = object.__new__(installer.Wizard)
        wizard.version = (6, 0, 6002, 2, 1)
        wizard.cancel = mock.Mock()
        wizard.msg = mock.Mock()
        with mock.patch.object(legacy_browser, "has_browser", return_value=False), \
                mock.patch.object(installer.messagebox, "askyesno", return_value=True), \
                mock.patch.object(installer.Wizard, "protocol"), \
                mock.patch.object(installer.Wizard, "after"), \
                mock.patch.object(installer.threading, "Thread") as thread:
            self.assertTrue(wizard._offer_browser())
            self.assertEqual(thread.call_args.kwargs["target"], wizard._download_browser)
            thread.return_value.start.assert_called_once()


if __name__ == "__main__":
    unittest.main()
