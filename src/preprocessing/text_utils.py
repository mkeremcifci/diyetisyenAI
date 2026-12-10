import re
from typing import Optional

_TR_LOWER_MAP = str.maketrans("IİÇĞÖŞÜ", "ıiçğöşü")
_TR_ASCII_MAP = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")


def tr_lower(text: Optional[str]) -> str:
    """Turkish-aware lowercase normalization."""
    if not text or not isinstance(text, str):
        return ""
    return text.translate(_TR_LOWER_MAP).lower().strip()


def normalize_search_text(text: Optional[str]) -> str:
    """Lowercase, ASCII-folded, whitespace-collapsed string for reliable matching."""
    t = tr_lower(text).translate(_TR_ASCII_MAP)
    t = re.sub(r"[^a-z0-9\s]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def clean_whitespace(text: Optional[str]) -> str:
    if not text or not isinstance(text, str):
        return ""
    return re.sub(r"\s+", " ", text).strip()
