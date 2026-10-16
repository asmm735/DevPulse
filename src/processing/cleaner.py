from __future__ import annotations

import re

_CODE_BLOCK = re.compile(r"```.*?```", re.S)
_INLINE_CODE = re.compile(r"`[^`]*`")
_URL = re.compile(r"https?://\S+")
_HTML = re.compile(r"<[^>]+>")
_MD = re.compile(r"[#>*_~|]+")
_WS = re.compile(r"\s+")


def clean_text(text):
    """Strip code, URLs, HTML and markdown noise so VADER only scores prose."""
    if not text:
        return ""
    text = _CODE_BLOCK.sub(" ", text)
    text = _INLINE_CODE.sub(" ", text)
    text = _URL.sub(" ", text)
    text = _HTML.sub(" ", text)
    text = _MD.sub(" ", text)
    return _WS.sub(" ", text).strip()


def is_bot(author):
    return bool(author) and (author.endswith("[bot]") or author.lower() in {"dependabot", "github-actions"})
