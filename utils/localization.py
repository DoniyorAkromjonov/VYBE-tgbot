from __future__ import annotations

import json
from pathlib import Path
from typing import Any

LOCALES_DIR = Path(__file__).resolve().parent.parent / "locales"


def text(locale: str, key: str, **values: Any) -> str:
    """Return a localized template, allowing placeholders such as ``{language}``."""
    locale = locale if locale in {"en", "ru", "uz"} else "en"
    data = json.loads((LOCALES_DIR / f"{locale}.json").read_text(encoding="utf-8"))
    return data.get(key, key).format(**values)
