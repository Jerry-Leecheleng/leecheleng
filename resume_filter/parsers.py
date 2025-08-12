import re
from dataclasses import dataclass
from typing import Iterable, List, Optional, Tuple

from .utils import normalize_text

_DEGREE_ORDER = ["高中", "中专", "大专", "本科", "硕士", "博士"]
_DEGREE_ALIASES = {
    "学士": "本科",
    "bachelor": "本科",
    "master": "硕士",
    "硕士研究生": "硕士",
    "博士研究生": "博士",
    "phd": "博士",
    "msc": "硕士",
    "bs": "本科",
    "ba": "本科",
    "ma": "硕士",
    "mba": "硕士",
    "technician": "中专",
    "associate": "大专",
}


def compare_degree(degree_a: Optional[str], degree_b: Optional[str]) -> int:
    """Compare two degrees by seniority. Returns -1 if a<b, 0 if equal, 1 if a>b.
    None is treated as lowest.
    """
    if degree_a == degree_b:
        return 0
    def idx(d: Optional[str]) -> int:
        if d is None:
            return -1
        try:
            return _DEGREE_ORDER.index(d)
        except ValueError:
            return -1
    ia, ib = idx(degree_a), idx(degree_b)
    return (ia > ib) - (ia < ib)


def detect_degree(text: str) -> Optional[str]:
    """Detect highest degree keyword in resume text."""
    if not text:
        return None
    norm = normalize_text(text)
    found: List[str] = []
    for d in _DEGREE_ORDER:
        if d in text:
            found.append(d)
    # English/aliases search in normalized text
    for alias, canonical in _DEGREE_ALIASES.items():
        if alias in norm:
            found.append(canonical)
    if not found:
        return None
    # Return highest by order
    best = None
    for d in found:
        if best is None or compare_degree(d, best) > 0:
            best = d
    return best


def estimate_years_experience(text: str) -> float:
    """Heuristically estimate total years of experience in resume.

    Strategy:
    1) Look for patterns like "X年(工作)?经验" and take the max.
    2) Else, compute span between earliest and latest year (1990..current) capped to [0, 50].
    """
    if not text:
        return 0.0
    # Pattern 1: X年经验
    num_matches = re.findall(r"(\d{1,2}(?:\.\d+)?)\s*年(?:工作)?经验", text)
    numeric = [float(n) for n in num_matches]
    if numeric:
        return float(max(numeric))
    # Pattern 2: Years span
    years = [int(y) for y in re.findall(r"(?<!\d)(19|20)\d{2}(?!\d)", text)]
    # The regex above only captures the century; fix to capture full year range
    years = []
    for m in re.finditer(r"(?<!\d)((?:19|20)\d{2})(?!\d)", text):
        try:
            years.append(int(m.group(1)))
        except Exception:
            continue
    if years:
        earliest, latest = min(years), max(years)
        span = max(0.0, float(latest - earliest))
        if span > 50:
            return 0.0
        return span
    return 0.0


_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(r"(?:(?:\+?86[- ]?)?1[3-9]\d{9})|(?:\+?\d{1,3}[- ]?\d{6,12})")


def extract_emails(text: str) -> List[str]:
    return list(dict.fromkeys(_EMAIL_RE.findall(text)))  # dedupe preserving order


def extract_phones(text: str) -> List[str]:
    return list(dict.fromkeys(_PHONE_RE.findall(text)))


@dataclass
class SkillMatchResult:
    matched_skills: List[str]
    missing_skills: List[str]


def find_skills(text: str, skills: Iterable[str]) -> SkillMatchResult:
    """Find skills by simple substring case-insensitive match for ASCII; supports Chinese as-is."""
    if not text:
        return SkillMatchResult(matched_skills=[], missing_skills=list(skills))
    norm = normalize_text(text)
    matched: List[str] = []
    miss: List[str] = []
    for skill in skills:
        s_norm = normalize_text(skill)
        if s_norm and s_norm in norm:
            matched.append(skill)
        else:
            # Also try raw Chinese match if any
            if any("\u4e00" <= ch <= "\u9fff" for ch in skill):
                if skill in text:
                    matched.append(skill)
                else:
                    miss.append(skill)
            else:
                miss.append(skill)
    return SkillMatchResult(matched_skills=matched, missing_skills=miss)