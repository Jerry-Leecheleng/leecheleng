from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional

from .parsers import (SkillMatchResult, compare_degree, detect_degree,
                      estimate_years_experience, extract_emails,
                      extract_phones, find_skills)
from .utils import normalize_text


@dataclass
class Criteria:
    required_skills: List[str]
    optional_skills: List[str]
    min_optional_skills: int
    degree_minimum: Optional[str]  # e.g. 本科/硕士/博士, or None to ignore
    min_years_experience: Optional[float]
    include_keywords: List[str]
    exclude_keywords: List[str]
    locations: List[str]

    @staticmethod
    def from_json_file(path: str) -> "Criteria":
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return Criteria(
            required_skills=data.get("required_skills", []),
            optional_skills=data.get("optional_skills", []),
            min_optional_skills=int(data.get("min_optional_skills", 0)),
            degree_minimum=data.get("degree_minimum"),
            min_years_experience=data.get("min_years_experience"),
            include_keywords=data.get("include_keywords", []),
            exclude_keywords=data.get("exclude_keywords", []),
            locations=data.get("locations", []),
        )


@dataclass
class Evaluation:
    file_path: str
    matched: bool
    matched_required_skills: List[str]
    missing_required_skills: List[str]
    matched_optional_skills: List[str]
    degree_detected: Optional[str]
    years_experience_estimate: float
    include_keyword_hits: List[str]
    exclude_keyword_hits: List[str]
    location_hits: List[str]
    emails: List[str]
    phones: List[str]

    def to_row(self) -> Dict[str, object]:
        return asdict(self)


def evaluate_resume(text: str, criteria: Criteria, file_path: str) -> Evaluation:
    norm = normalize_text(text)

    # Skills
    req_res: SkillMatchResult = find_skills(text, criteria.required_skills)
    opt_res: SkillMatchResult = find_skills(text, criteria.optional_skills)

    # Degree and experience
    degree = detect_degree(text)
    years = estimate_years_experience(text)

    # Keywords
    include_hits = [kw for kw in criteria.include_keywords if (kw in text or normalize_text(kw) in norm)]
    exclude_hits = [kw for kw in criteria.exclude_keywords if (kw in text or normalize_text(kw) in norm)]

    # Locations
    loc_hits = [loc for loc in criteria.locations if loc and loc in text]

    # Contacts
    emails = extract_emails(text)
    phones = extract_phones(text)

    # Decision
    required_ok = len(req_res.missing_skills) == 0
    optional_ok = len(opt_res.matched_skills) >= criteria.min_optional_skills
    degree_ok = True
    if criteria.degree_minimum:
        degree_ok = compare_degree(degree, criteria.degree_minimum) >= 0
    years_ok = True
    if criteria.min_years_experience is not None:
        years_ok = years >= float(criteria.min_years_experience)
    include_ok = True if not criteria.include_keywords else (len(include_hits) >= 1)
    exclude_ok = len(exclude_hits) == 0

    matched = all([required_ok, optional_ok, degree_ok, years_ok, include_ok, exclude_ok])

    return Evaluation(
        file_path=file_path,
        matched=matched,
        matched_required_skills=req_res.matched_skills,
        missing_required_skills=req_res.missing_skills,
        matched_optional_skills=opt_res.matched_skills,
        degree_detected=degree,
        years_experience_estimate=years,
        include_keyword_hits=include_hits,
        exclude_keyword_hits=exclude_hits,
        location_hits=loc_hits,
        emails=emails,
        phones=phones,
    )