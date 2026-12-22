import json
import os
import string
import tempfile
import unittest
from unittest import mock

from harness import resources, settings, tray, uiTranslations
from harness.model_router import AUTO_MODEL


def _flatten(mapping, prefix=""):
    items = {}
    for key, value in mapping.items():
        full = "%s.%s" % (prefix, key) if prefix else key
        if isinstance(value, dict):
            items.update(_flatten(value, full))
        else:
            items[full] = value
    return items


def _placeholders(text):
    formatter = string.Formatter()
    return {field for _, field, _, _ in formatter.parse(text) if field is not None}


class UiTranslationsTests(unittest.TestCase):
    def tearDown(self):
        uiTranslations.select("pt-BR")

    def test_locale_files_have_identical_keys_and_placeholders(self):
        with open(resources.locale_path("ui", "pt-BR"), encoding="utf-8") as f:
            pt = _flatten(json.load(f))
        with open(resources.locale_path("ui", "en-US"), encoding="utf-8") as f:
            en = _flatten(json.load(f))
        self.assertEqual(set(pt), set(en))
        for key in pt:
            self.assertEqual(_placeholders(pt[key]), _placeholders(en[key]),
                             msg="Placeholder mismatch for key: " + key)

    def test_loads_only_active_language_at_startup(self):
        calls = []
        original = uiTranslations._load_json

        def tracked(category, language):
            calls.append((category, language))
            return original(category, language)

        with mock.patch.object(uiTranslations, "_load_json", side_effect=tracked):
            catalog = uiTranslations.TranslationCatalog("ui", "pt-BR")
            self.assertEqual(calls, [("ui", "pt-BR")])
            self.assertEqual(catalog.t("tray.open"), "Abrir")
            self.assertEqual(calls, [("ui", "pt-BR")])

    def test_missing_key_falls_back_lazily_to_en_us(self):
        def fake_load(category, language):
            if language == "pt-BR":
                return {"tray": {"open": "Abrir"}}
            return {"tray": {"open": "Open", "exit": "Exit"}}

        with mock.patch.object(uiTranslations, "_load_json", side_effect=fake_load) as loader:
            catalog = uiTranslations.TranslationCatalog("ui", "pt-BR")
            self.assertEqual(loader.call_count, 1)
            self.assertEqual(catalog.t("tray.open"), "Abrir")
            self.assertEqual(loader.call_count, 1)
            self.assertEqual(catalog.t("tray.exit"), "Exit")
            self.assertEqual(loader.call_count, 2)
            self.assertEqual(catalog.t("tray.nonexistent"), "tray.nonexistent")

    def test_missing_or_corrupt_active_file_falls_back_to_en_us(self):
        def fake_load(category, language):
            if language == "pt-BR":
                raise OSError("missing")
            return {"tray": {"open": "Open"}}

        with mock.patch.object(uiTranslations, "_load_json", side_effect=fake_load):
            catalog = uiTranslations.TranslationCatalog("ui", "pt-BR")
            self.assertEqual(catalog.language, "en-US")
            self.assertEqual(catalog.t("tray.open"), "Open")

    def test_init_from_settings_defaults_to_en_us_without_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = os.path.join(tmp, "settings.json")
            with mock.patch.object(settings, "SETTINGS_FILE", missing):
                selected = uiTranslations.init_from_settings()
                self.assertEqual(selected, "en-US")
                self.assertEqual(uiTranslations.t("tray.open"), "Open")

    def test_init_from_settings_honors_pt_br_and_invalid_values(self):
        self.assertEqual(uiTranslations.init_from_settings({"language": "pt-BR"}), "pt-BR")
        self.assertEqual(uiTranslations.t("tray.open"), "Abrir")
        self.assertEqual(uiTranslations.init_from_settings({"language": "fr-FR"}), "en-US")
        self.assertEqual(uiTranslations.t("tray.open"), "Open")

    def test_locale_path_respects_meipass(self):
        with mock.patch.object(resources.sys, "_MEIPASS", r"C:\bundle", create=True):
            self.assertEqual(
                resources.locale_path("ui", "en-US"),
                os.path.join(r"C:\bundle", "locales", "ui", "en-US.json"))

    def test_tray_uses_translation_labels(self):
        uiTranslations.select("en-US")
        instance = tray.Tray("GHC", lambda: None, lambda: None)
        self.assertEqual(instance._label("open", "tray.open"), "Open")
        self.assertEqual(instance._label("check_updates", "tray.check_updates"), "Check for updates")
        self.assertEqual(instance._label("exit", "tray.exit"), "Exit")
        custom = tray.Tray("GHC", lambda: None, lambda: None, labels={"open": "Custom Open"})
        self.assertEqual(custom._label("open", "tray.open"), "Custom Open")

    def test_model_display_mapping_preserves_internal_auto_model(self):
        from harness import gui

        uiTranslations.select("en-US")
        self.assertEqual(gui._model_display(AUTO_MODEL), "Automatic (GHC)")
        self.assertEqual(gui._model_value("Automatic (GHC)"), AUTO_MODEL)
        self.assertEqual(gui._model_display("gpt-4o"), "gpt-4o")
        self.assertEqual(gui._model_value("gpt-4o"), "gpt-4o")


if __name__ == "__main__":
    unittest.main()
