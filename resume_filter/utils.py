import re
from typing import Optional

import chardet


def normalize_text(text: str) -> str:
    """Normalize text for robust matching: lowercase latin, collapse spaces, unify punctuation.

    This keeps Chinese characters unchanged while lowercasing ASCII letters.
    """
    if not text:
        return ""
    # Lowercase only ASCII
    lowered = text.translate(str.maketrans({
        **{chr(c): chr(c).lower() for c in range(ord('A'), ord('Z') + 1)}
    }))
    # Normalize whitespace
    lowered = re.sub(r"[\u00A0\s]+", " ", lowered).strip()
    return lowered


def read_text_file_with_encoding(file_path: str) -> str:
    """Read text from a file with best-effort encoding detection (utf-8/gbk/gb2312/big5/auto).

    Falls back to binary sniff with chardet if common encodings fail.
    """
    tried = ["utf-8", "gbk", "gb2312", "big5", "utf-16"]
    for enc in tried:
        try:
            with open(file_path, "r", encoding=enc, errors="strict") as f:
                return f.read()
        except Exception:
            continue
    # Fallback to detection
    with open(file_path, "rb") as f:
        raw = f.read()
    detected: Optional[str] = None
    try:
        detected = chardet.detect(raw).get("encoding")  # type: ignore[assignment]
    except Exception:
        detected = None
    encoding = detected or "utf-8"
    try:
        return raw.decode(encoding, errors="ignore")
    except Exception:
        return raw.decode("utf-8", errors="ignore")