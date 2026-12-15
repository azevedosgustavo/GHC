"""Translations for the setup and uninstaller."""
import ctypes
import json
import os
import sys


def resource_path(language):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "locales", language + ".json")


def load(language):
    with open(resource_path(language), encoding="utf-8") as source:
        labels = json.load(source)
    if not isinstance(labels, dict):
        raise ValueError("Invalid setup translations: " + language)
    return labels


language = "pt-BR"
labels = load(language)


def select(selected):
    global language, labels
    selected = selected if selected in ("pt-BR", "en-US") else "en-US"
    loaded = load(selected)
    language, labels = selected, loaded


def detect():
    if sys.platform != "win32":
        return "en-US"
    langid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
    if not langid:
        raise OSError("GetUserDefaultUILanguage failed")
    return "pt-BR" if langid & 0x3ff == 0x16 else "en-US"


def t(key, **values):
    section, name = key.split(".", 1)
    if section in labels and name in labels[section]:
        text = labels[section][name]
    elif language != "en-US":
        text = load("en-US")[section][name]
    else:
        raise KeyError(key)
    return text.format(**values)
