"""Language identification. Rule: real tags win; title hints are only suggestions."""
from __future__ import annotations

ISO_LANGUAGE_MAP: dict[str, str] = {
    "en": "English", "eng": "English",
    "ja": "Japanese", "jpn": "Japanese", "jp": "Japanese",
    "zh": "Chinese", "zho": "Chinese", "chi": "Chinese",
    "zh-hans": "Chinese (Simplified)", "zh-hant": "Chinese (Traditional)",
    "cmn": "Chinese (Mandarin)", "yue": "Chinese (Cantonese)",
    "hak": "Chinese (Hakka)", "nan": "Chinese (Min Nan)",
    "ko": "Korean", "kor": "Korean",
    "fr": "French", "fra": "French", "fre": "French",
    "es": "Spanish", "spa": "Spanish",
    "de": "German", "deu": "German", "ger": "German",
    "pt": "Portuguese", "por": "Portuguese",
    "it": "Italian", "ita": "Italian",
    "ru": "Russian", "rus": "Russian",
    "ar": "Arabic", "ara": "Arabic",
    "hi": "Hindi", "hin": "Hindi",
    "th": "Thai", "tha": "Thai",
    "vi": "Vietnamese", "vie": "Vietnamese",
    "id": "Indonesian", "ind": "Indonesian",
    "tl": "Tagalog", "tgl": "Tagalog",
}

# Only used for suggestions when NO language tag exists. Never applied silently.
TITLE_HINTS: dict[str, str] = {
    "english": "eng", "dub": "eng", "eng": "eng",
    "japanese": "jpn", "jpn": "jpn",
    "mandarin": "cmn", "cantonese": "yue", "chinese": "zh",
    "korean": "kor",
}


def normalize_code(code: str | None) -> str | None:
    """Normalize a raw ffprobe/ISO code to a canonical key (lowercase, base tag)."""
    if not code:
        return None
    c = code.strip().lower().replace("_", "-")
    if c in ISO_LANGUAGE_MAP:
        return c
    base = c.split("-")[0]
    if base in ISO_LANGUAGE_MAP:
        return base
    return c or None


def display_name(code: str | None) -> str:
    if not code:
        return "Unknown"
    return ISO_LANGUAGE_MAP.get(normalize_code(code), f"Unknown ({code})")


def suggest_from_title(track_title: str | None) -> str | None:
    """Return a *suggestion only* from a track title. Caller must show it for
    confirmation; it must never be persisted as a confirmed language."""
    if not track_title:
        return None
    t = track_title.lower()
    for hint, code in TITLE_HINTS.items():
        if hint in t:
            return code
    return None