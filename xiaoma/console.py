"""Console output helpers."""

from __future__ import annotations

import sys


def safe_text(value: object) -> str:
    """Return text that can be written to the current console encoding."""
    text = str(value)
    encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
    try:
        text.encode(encoding)
        return text
    except UnicodeEncodeError:
        return text.encode(encoding, errors="replace").decode(encoding)


def safe_print(*values: object, sep: str = " ", end: str = "\n") -> None:
    """Print without crashing on legacy Windows consoles."""
    print(sep.join(safe_text(v) for v in values), end=end)
