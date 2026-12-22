"""UI translation loader and cache for GHC (base for sysTranslations)."""
import ctypes
import json
import sys

from .resources import locale_path

SUPPORTED_LANGUAGES = ("pt-BR", "en-US")
FALLBACK_LANGUAGE = "en-US"
LANGUAGE_LABELS = {
    "pt-BR": "Português (Brasil)",
    "en-US": "English (US)",
}


def normalize_language(selected):
    """Return a supported language code or the safe fallback (en-US)."""
    if isinstance(selected, str) and selected in SUPPORTED_LANGUAGES:
        return selected
    return FALLBACK_LANGUAGE


def detect_language():
    """Detect the Windows UI language using a Vista SP2+ compatible Win32 API."""
    if sys.platform != "win32":
        return FALLBACK_LANGUAGE
    try:
        langid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
    except (AttributeError, OSError):
        return FALLBACK_LANGUAGE
    if not langid:
        return FALLBACK_LANGUAGE
    return "pt-BR" if (langid & 0x3FF) == 0x16 else FALLBACK_LANGUAGE


def _load_json(category, language):
    with open(locale_path(category, language), encoding="utf-8") as source:
        data = json.load(source)
    if not isinstance(data, dict):
        raise ValueError("Invalid translations file: %s/%s" % (category, language))
    return data


def _lookup(mapping, key):
    node = mapping
    for part in key.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node if isinstance(node, str) else None


class TranslationCatalog:
    """Loads only the active language JSON on init; lazy-loads fallback only if a key is missing."""

    def __init__(self, category, language=None, fallback_language=FALLBACK_LANGUAGE):
        self.category = category
        self.fallback_language = fallback_language
        self.language = None
        self._labels = None
        self._fallback = None
        if language is not None:
            self.select(language)

    def select(self, selected):
        """Activate a single language and clear any cached fallback data."""
        target = normalize_language(selected)
        try:
            loaded = _load_json(self.category, target)
        except (OSError, ValueError):
            if target != self.fallback_language:
                target = self.fallback_language
                try:
                    loaded = _load_json(self.category, target)
                except (OSError, ValueError):
                    loaded = {}
            else:
                loaded = {}
        self.language = target
        self._labels = loaded
        self._fallback = None
        return self.language

    def _ensure_loaded(self):
        if self._labels is None:
            self.select(self.fallback_language)

    def _ensure_fallback(self):
        if self._fallback is None:
            try:
                self._fallback = _load_json(self.category, self.fallback_language)
            except (OSError, ValueError):
                self._fallback = {}

    def has(self, key):
        self._ensure_loaded()
        if _lookup(self._labels, key) is not None:
            return True
        if self.language != self.fallback_language:
            self._ensure_fallback()
            return _lookup(self._fallback, key) is not None
        return False

    def t(self, key, **values):
        self._ensure_loaded()
        text = _lookup(self._labels, key)
        if text is None and self.language != self.fallback_language:
            self._ensure_fallback()
            text = _lookup(self._fallback, key)
        if text is None:
            return key
        if not values:
            return text
        try:
            return text.format(**values)
        except (KeyError, IndexError, ValueError):
            return text


_ui = TranslationCatalog("ui")


def active_language():
    return _ui.language or FALLBACK_LANGUAGE


def init_from_settings(settings=None):
    """Initialize UI translations from a settings dict or settings.json without crashing."""
    if settings is None:
        from .settings import load_settings
        try:
            settings = load_settings()
        except (OSError, ValueError):
            settings = {}
    selected = settings.get("language") if isinstance(settings, dict) else None
    return select(selected)


def select(language):
    return _ui.select(language)


def t(key, **values):
    return _ui.t(key, **values)
