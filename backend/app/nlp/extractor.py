"""
Section-Aware NLP Resume Information Extraction Module.
Extracts real candidate details WITHOUT inventing placeholder/fake values:
- Candidate info (name, email, phone, location, LinkedIn, GitHub)
- Categorized technical skills (from 180+ skill dictionary in data/skills.csv)
- Education (degree, institution, graduation year, specialization)
- Experience / Internships (company, role, duration, responsibilities, years)
- Projects (name, technologies, description)
- Certifications
- Warnings (e.g., if no technical skills were detected)
"""

import re
from datetime import datetime
from typing import Any, Dict, List, Tuple

from backend.app.nlp.skill_dictionary import (
    ALL_SKILLS,
    SKILL_CATEGORIES,
    SKILL_TO_CATEGORY,
    get_canonical_skill_name,
)
from backend.app.nlp.text_cleaner import (
    extract_email,
    extract_github,
    extract_linkedin,
    extract_phone,
)

SECTION_HEADERS = {
    "summary": [
        "summary", "professional summary", "profile", "objective",
        "career objective", "about me", "about",
    ],
    "education": [
        "education", "academic background", "academics", "qualifications",
        "educational qualifications",
    ],
    "skills": [
        "skills", "technical skills", "core competencies", "technologies",
        "tech stack", "programming skills", "key skills", "tools & technologies",
        "skills & technologies",
    ],
    "experience": [
        "experience", "work experience", "internship", "internships",
        "professional experience", "employment history", "training",
        "internship experience", "work history", "industrial training",
    ],
    "projects": [
        "projects", "academic projects", "key projects", "personal projects",
        "major projects", "selected projects", "project work",
    ],
    "certifications": [
        "certifications", "certificates", "licenses & certifications",
        "courses & certifications", "courses", "achievements & certifications",
        "awards & certifications",
    ],
    "other": [
        "achievements", "awards", "honors", "publications", "languages",
        "interests", "hobbies", "extra-curricular", "extracurricular",
        "activities", "volunteer", "volunteering", "references", "declaration",
        "soft skills", "strengths", "positions of responsibility",
    ],
}

MONTH_MAP = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}

DEGREE_PATTERNS: List[Tuple[str, str]] = [
    (r"\bph\.?\s*d\.?\b|\bdoctorate\b", "Ph.D."),
    (r"\bm\.?\s*tech\.?\b|\bmaster\s+of\s+technology\b", "M.Tech"),
    (r"\bm\.?\s*e\.?\b|\bmaster\s+of\s+engineering\b", "M.E."),
    (r"\bm\.?\s*s\.?\b|\bmaster\s+of\s+science\b|\bm\.?\s*sc\.?\b", "M.Sc / M.S."),
    (r"\bmca\b|\bmaster\s+of\s+computer\s+applications\b", "MCA"),
    (r"\bb\.?\s*tech\.?\b|\bbachelor\s+of\s+technology\b", "B.Tech"),
    (r"\bb\.?\s*e\.?\b|\bbachelor\s+of\s+engineering\b", "B.E."),
    (r"\bb\.?\s*sc\.?\b|\bbachelor\s+of\s+science\b|\bb\.?\s*s\.?\b", "B.Sc / B.S."),
    (r"\bbca\b|\bbachelor\s+of\s+computer\s+applications\b", "BCA"),
    (r"\bdiploma\b", "Diploma"),
    (r"\b(?:hsc|12th|higher\s+secondary|intermediate|senior\s+secondary)\b", "Higher Secondary (12th)"),
]

KNOWN_CITIES = [
    "Bangalore", "Bengaluru", "Hyderabad", "Mumbai", "Pune", "Chennai", "Delhi",
    "New Delhi", "Noida", "Gurgaon", "Gurugram", "Kolkata", "Ahmedabad", "Jaipur",
    "Kochi", "Coimbatore", "Indore", "Chandigarh", "Lucknow", "Bhopal", "Nagpur",
    "Visakhapatnam", "San Francisco", "New York", "Seattle", "Austin", "Boston",
    "Chicago", "San Jose", "London", "Toronto", "Remote",
]

ROLE_WORDS = [
    "intern", "engineer", "developer", "analyst", "scientist", "researcher",
    "trainee", "assistant", "lead", "architect", "consultant", "specialist",
    "associate", "programmer", "fellow",
]

INSTITUTION_WORDS = [
    "university", "institute", "college", "school", "academy", "polytechnic",
    "iit", "nit", "iiit", "bits", "vit", "srm", "mit", "vtu", "anna", "manipal",
]

HEADER_IGNORE_WORDS = {
    "resume", "curriculum", "vitae", "cv", "email", "phone", "mobile",
    "tel", "contact", "address", "linkedin", "github", "portfolio", "page",
    "summary", "objective", "education", "skills", "experience", "projects",
}

DURATION_PATTERN = re.compile(
    r"(?:(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
    r"jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
    r"\s*)?(20\d{2}|19\d{2})\s*[-–—to]+\s*"
    r"(?:(present|current|ongoing|till\s*date)|"
    r"(?:(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
    r"jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
    r"\s*)?(20\d{2}|19\d{2}))",
    re.IGNORECASE,
)


def _match_section_header(line: str) -> str:
    """Returns canonical section key if a line looks like a standalone section header."""
    cleaned = re.sub(r"[:\-–—•*|#]+", " ", line).strip().lower()
    cleaned = re.sub(r"\s+", " ", cleaned)
    if not cleaned or len(cleaned) > 42 or len(cleaned.split()) > 4:
        return ""
    for section, aliases in SECTION_HEADERS.items():
        if cleaned in aliases:
            return section
    return ""


def split_into_sections(text: str) -> Dict[str, List[str]]:
    """Splits resume lines into named sections while preserving order."""
    sections: Dict[str, List[str]] = {"header": []}
    current = "header"
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        sec = _match_section_header(line)
        if sec:
            current = sec
            sections.setdefault(current, [])
            continue
        sections.setdefault(current, []).append(line)
    return sections


def _strip_bullet(line: str) -> str:
    return re.sub(r"^[•●▪◦\-*–—>]+\s*", "", line).strip()


def extract_candidate_name(text: str, email: str = "") -> str:
    """Extracts candidate full name from the top lines of the resume."""
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    for line in lines[:6]:
        if _match_section_header(line):
            continue
        if any(tok in line.lower() for tok in ("@", "http", "linkedin", "github", "www.", "+91")):
            continue
        if re.search(r"\d{3,}", line):
            continue
        # Remove trailing pipe/comma metadata if someone writes "Name | Location"
        candidate = re.split(r"[|,]", line)[0].strip()
        alpha_only = re.sub(r"[^a-zA-Z.\s]", "", candidate).strip()
        words = [w for w in alpha_only.split() if len(w) >= 1]
        if 1 < len(words) <= 4 and not any(w.lower().strip(".") in HEADER_IGNORE_WORDS for w in words):
            # Avoid picking a role headline like "Artificial Intelligence Engineer"
            if any(w.lower() in ROLE_WORDS for w in words):
                continue
            return " ".join(w.title() if not w.isupper() or len(w) > 2 else w for w in words)

    if email:
        local = email.split("@")[0]
        parts = re.sub(r"[^a-zA-Z]+", " ", local).strip().split()
        if 1 <= len(parts) <= 3:
            return " ".join(p.title() for p in parts)
    return ""


def extract_location(text: str) -> str:
    """Extracts candidate city/state/location from header lines or full text."""
    header_text = "\n".join(text.splitlines()[:8])
    for search_zone in (header_text, text):
        for city in KNOWN_CITIES:
            pattern = (
                rf"\b{re.escape(city)}"
                rf"(?:\s*,\s*(?:India|USA|United States|UK|United Kingdom|Canada|"
                rf"[A-Z]{{2}}\b))?"
            )
            match = re.search(pattern, search_zone, re.IGNORECASE)
            if match:
                val = match.group(0).strip(" ,|.")
                val = re.split(r"\s+(?:email|phone|linkedin|github|tel)\b", val, flags=re.IGNORECASE)[0]
                return val.strip(" ,|.")
    return ""


def _skill_regex(skill: str) -> str:
    """Builds a precise boundary regex that handles c++, c#, node.js, and avoids false positives."""
    if skill == "c++":
        return r"(?<![a-z0-9_])c\+\+(?![a-z0-9_])"
    if skill == "c#":
        return r"(?<![a-z0-9_])c#(?![a-z0-9_])"
    if skill == "c":
        # Match standalone uppercase C only (e.g., "C, C++, Python"), never lowercase "c" or "c/o" or "C."
        return r"(?<![a-zA-Z0-9_+#/.-])C(?![a-zA-Z0-9_+#/.-])"
    if skill == "r":
        # Match standalone uppercase R only inside clear token boundaries (avoid R&D, B.Tech, etc.)
        return r"(?<![a-zA-Z0-9_+#/.-])R(?![a-zA-Z0-9_+#/&.-])"
    if skill == "go":
        # Match "Go" / "Golang" carefully so normal English verb "go" isn't counted
        return r"(?<![a-zA-Z0-9_])(?:Golang|Go(?=\s*[,/|;\n]))(?![a-zA-Z0-9_])"
    escaped = re.escape(skill)
    return rf"(?<![a-zA-Z0-9_]){escaped}(?![a-zA-Z0-9_])"


def extract_skills(text: str, skills_section_only: bool = False) -> Dict[str, Any]:
    """
    Matches resume text against data/skills.csv (180+ skills across 11 categories).
    Uses case-sensitive matching for ambiguous single-letter skills (C, R, Go) to prevent false positives.
    """
    found_raw = set()
    text_lower = text.lower()

    for skill in ALL_SKILLS:
        if skill in {"c", "r", "go"}:
            # For ambiguous short names, only match inside likely technical contexts
            if skills_section_only or re.search(_skill_regex(skill), text):
                if re.search(_skill_regex(skill), text):
                    # Verify 'C' or 'R' is near other skills/punctuation rather than middle of a sentence
                    if skill in {"c", "r"} and not skills_section_only:
                        m = re.search(_skill_regex(skill), text)
                        if m:
                            window = text[max(0, m.start() - 25):min(len(text), m.end() + 25)]
                            if any(sep in window for sep in (",", "|", "/", ";", ":", "•", "Python", "Java", "SQL", "C++")):
                                found_raw.add(skill)
                    else:
                        found_raw.add(skill)
        else:
            if re.search(_skill_regex(skill), text_lower):
                found_raw.add(skill)

    # Deduplicate alias pairs (e.g., react.js + react -> React)
    categorized: Dict[str, List[str]] = {cat: [] for cat in SKILL_CATEGORIES.keys()}
    flat_canonical: List[str] = []
    seen_canonical = set()

    for raw in sorted(found_raw):
        category = SKILL_TO_CATEGORY.get(raw, "Other")
        canonical = get_canonical_skill_name(raw)
        if canonical.lower() in seen_canonical:
            continue
        seen_canonical.add(canonical.lower())
        categorized.setdefault(category, []).append(canonical)
        flat_canonical.append(canonical)

    for cat in categorized:
        categorized[cat].sort()
    flat_canonical.sort()

    return {
        "categorized_skills": categorized,
        "flat_skills": flat_canonical,
        "skill_count": len(flat_canonical),
    }


def _extract_specialization(line: str) -> str:
    """Pulls specialization phrase from an education line."""
    patterns = [
        r"(?:specialization\s+in|specializing\s+in|major\s+in|branch[:\s]+)\s*([A-Za-z &/\-]+)",
        r"\bin\s+([A-Za-z &/\-]+(?:Intelligence|Learning|Science|Engineering|Technology|Applications|Statistics|Analytics|Robotics|Systems|Security))",
        r"\(([^)]*(?:AI|ML|Artificial|Data|CS|Computer|IT|Cyber|NLP|Vision)[^)]*)\)",
    ]
    for pat in patterns:
        match = re.search(pat, line, re.IGNORECASE)
        if match:
            spec = match.group(1).strip(" ,|-.:")
            spec = re.split(r"\s+(?:cgpa|gpa|percentage|20\d{2}|19\d{2})\b", spec, flags=re.IGNORECASE)[0]
            if 2 <= len(spec) <= 70:
                return spec.strip(" ,|-.")
    return ""


def extract_education(text: str, sections: Dict[str, List[str]] | None = None) -> List[Dict[str, str]]:
    """Extracts structured education records from the Education section (or full text fallback)."""
    sections = sections or split_into_sections(text)
    edu_lines = sections.get("education", [])
    search_lines = edu_lines if edu_lines else text.splitlines()

    entries: List[Dict[str, str]] = []
    i = 0
    while i < len(search_lines):
        line = _strip_bullet(search_lines[i])
        if not line:
            i += 1
            continue

        matched_degree = ""
        for pat, label in DEGREE_PATTERNS:
            if re.search(pat, line, re.IGNORECASE):
                matched_degree = label
                break

        if matched_degree:
            # Combine with next 1-2 lines if they carry institution/year/GPA
            block_lines = [line]
            for j in range(1, 3):
                if i + j < len(search_lines):
                    nxt = _strip_bullet(search_lines[i + j])
                    if not nxt:
                        continue
                    is_new_degree = any(re.search(p, nxt, re.IGNORECASE) for p, _ in DEGREE_PATTERNS)
                    if is_new_degree:
                        break
                    block_lines.append(nxt)
            block_text = " | ".join(block_lines)

            # Graduation year: prefer end year of a range (e.g., 2021-2025 -> 2025)
            range_match = DURATION_PATTERN.search(block_text)
            if range_match:
                grad_year = range_match.group(5) or range_match.group(3) or range_match.group(2)
            else:
                years = re.findall(r"\b(19\d{2}|20\d{2})\b", block_text)
                grad_year = years[-1] if years else ""

            # Institution: find line or segment containing university/college/institute keyword
            institution = ""
            for bl in block_lines:
                for seg in re.split(r"[|•]", bl):
                    s = seg.strip()
                    if any(iw in s.lower() for iw in INSTITUTION_WORDS):
                        # Remove trailing year/GPA/CGPA
                        s = re.sub(r",?\s*(?:expected|graduated|cgpa|gpa|percentage|20\d{2}|19\d{2}).*$", "", s, flags=re.IGNORECASE).strip(" ,|-.")
                        if s:
                            institution = s
                            break
                if institution:
                    break

            specialization = _extract_specialization(block_text)
            score_match = re.search(r"(?:cgpa|gpa|score|percentage)[:\s]*([0-9]+(?:\.[0-9]+)?(?:\s*/\s*(?:10|4(?:\.0)?)|%)?)", block_text, re.IGNORECASE)
            grade = score_match.group(1).strip() if score_match else ""

            entries.append({
                "degree": matched_degree,
                "institution": institution,
                "graduation_year": str(grad_year).title() if grad_year else "",
                "specialization": specialization,
                "grade": grade,
            })
            i += len(block_lines)
            continue

        i += 1

    return entries


def _duration_to_months(match: re.Match) -> int:
    start_m_str = (match.group(1) or "").lower()
    start_y = int(match.group(2))
    present_str = match.group(3)
    end_m_str = (match.group(4) or "").lower()
    end_y_str = match.group(5)

    start_m = MONTH_MAP.get(start_m_str, 1)
    if present_str:
        now = datetime.now()
        end_y, end_m = now.year, now.month
    elif end_y_str:
        end_y = int(end_y_str)
        end_m = MONTH_MAP.get(end_m_str, 12 if not start_m_str else start_m)
    else:
        return 0

    months = (end_y - start_y) * 12 + (end_m - start_m)
    # Inclusive counting when both months are specified (e.g., Jan 2024 - Jun 2024 = 6 months)
    if start_m_str and (end_m_str or present_str):
        months += 1
    return max(0, min(months, 240))


def extract_experience(text: str, sections: Dict[str, List[str]] | None = None) -> Dict[str, Any]:
    """
    Extracts work/internship experience strictly from Experience/Internship sections
    so Education years (e.g., 2021-2025) are NEVER miscounted as work experience!
    """
    sections = sections or split_into_sections(text)
    exp_lines = sections.get("experience", [])
    summary_text = " ".join(sections.get("summary", []) + sections.get("header", []))

    total_months = 0
    entries: List[Dict[str, str]] = []

    if exp_lines:
        current_entry: Dict[str, Any] | None = None
        for raw_line in exp_lines:
            is_bullet = bool(re.match(r"^[•●▪◦\-*–—>]\s+", raw_line))
            line = _strip_bullet(raw_line)
            if not line:
                continue

            dur_match = DURATION_PATTERN.search(line)
            has_role_kw = any(re.search(rf"\b{rw}\b", line, re.IGNORECASE) for rw in ROLE_WORDS)

            # Start a new entry when line is non-bullet and looks like a role/company/date header
            if not is_bullet and (dur_match or ("|" in line and len(line) < 120) or (has_role_kw and len(line) < 95)):
                if current_entry:
                    entries.append({
                        "role": current_entry["role"],
                        "company": current_entry["company"],
                        "duration": current_entry["duration"],
                        "responsibilities": " ".join(current_entry["bullets"]).strip(),
                    })

                duration_str = ""
                if dur_match:
                    duration_str = dur_match.group(0).strip()
                    total_months += _duration_to_months(dur_match)
                    line_wo_dur = line.replace(duration_str, "").strip(" |,-–—()")
                else:
                    line_wo_dur = line

                # Also check explicit duration like "(6 months)"
                if not dur_match:
                    m_dur = re.search(r"(\d+)\s*months?", line, re.IGNORECASE)
                    if m_dur:
                        duration_str = m_dur.group(0)
                        total_months += int(m_dur.group(1))
                        line_wo_dur = line_wo_dur.replace(duration_str, "").strip(" |,-–—()")

                role, company = "", ""
                parts = [p.strip(" ,-–—") for p in re.split(r"[|•]|,\s+(?=[A-Z])|\s+[-–—]\s+|\s+at\s+", line_wo_dur) if p.strip()]
                if len(parts) >= 2:
                    role, company = parts[0], parts[1]
                elif len(parts) == 1:
                    if has_role_kw:
                        role = parts[0]
                    else:
                        company = parts[0]

                current_entry = {
                    "role": role,
                    "company": company,
                    "duration": duration_str,
                    "bullets": [],
                }
            elif current_entry:
                # Attach company/duration if previous line only had the role
                if dur_match and not current_entry["duration"]:
                    current_entry["duration"] = dur_match.group(0).strip()
                    total_months += _duration_to_months(dur_match)
                    leftover = line.replace(current_entry["duration"], "").strip(" |,-–—()")
                    if leftover and not current_entry["company"] and not is_bullet:
                        current_entry["company"] = leftover
                    elif leftover:
                        current_entry["bullets"].append(leftover)
                elif not current_entry["company"] and not is_bullet and len(line) < 60:
                    current_entry["company"] = line
                else:
                    current_entry["bullets"].append(line)
            else:
                # First line inside experience section didn't match header heuristics
                current_entry = {
                    "role": line[:80],
                    "company": "",
                    "duration": "",
                    "bullets": [],
                }

        if current_entry:
            entries.append({
                "role": current_entry["role"],
                "company": current_entry["company"],
                "duration": current_entry["duration"],
                "responsibilities": " ".join(current_entry["bullets"]).strip(),
            })

    # Compute years from summary/experience explicit mentions (e.g. "2 years of experience", "6 months internship")
    exp_zone = " ".join(exp_lines) + " " + summary_text
    if total_months == 0:
        yr_matches = re.findall(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)\s*(?:of\s+)?(?:experience|exp)?", exp_zone, re.IGNORECASE)
        if yr_matches:
            # Avoid matching age or random numbers by looking specifically near "experience" or keeping reasonable bound
            for val in re.findall(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)\s+(?:of\s+)?(?:hands-on\s+|practical\s+|industry\s+|software\s+|ml\s+|ai\s+)?exp", exp_zone, re.IGNORECASE):
                total_months = max(total_months, int(round(float(val) * 12)))
        if total_months == 0:
            mo_matches = re.findall(r"(\d+)\s*\+?\s*months?", " ".join(exp_lines), re.IGNORECASE)
            if mo_matches:
                total_months = max(int(m) for m in mo_matches)

    years = round(total_months / 12.0, 1) if total_months > 0 else 0.0
    return {
        "years_of_experience": years,
        "history": entries[:6],
    }


def extract_projects(text: str, sections: Dict[str, List[str]] | None = None) -> List[Dict[str, str]]:
    """
    Extracts project name, detected technologies, and description from the Projects section.
    Handles PDF line-wrapping where bullet continuations lose their leading '-' marker.
    """
    sections = sections or split_into_sections(text)
    proj_lines = sections.get("projects", [])
    if not proj_lines:
        return []

    projects: List[Dict[str, str]] = []
    current: Dict[str, Any] | None = None
    last_was_open_bullet = False

    for raw_line in proj_lines:
        is_bullet = bool(re.match(r"^[•●▪◦\-*–—>]\s+", raw_line))
        line = _strip_bullet(raw_line)
        if not line:
            continue

        # Explicit "Technologies: ..." or "Tech Stack: ..." line
        tech_match = re.match(
            r"^(?:technologies|tech\s*stack|tools\s*used|tools|stack)\s*[:\-]\s*(.+)",
            line,
            re.IGNORECASE,
        )
        if tech_match and current:
            current["technologies"].append(tech_match.group(1).strip())
            last_was_open_bullet = False
            continue

        # Detect PDF-wrapped continuation lines of a bullet description
        is_continuation = (
            current is not None
            and not is_bullet
            and (
                last_was_open_bullet
                or line[0].islower()
                or line.endswith(".")
                or len(line.split()) == 1
                or (len(current["description"]) > 0 and not current["technologies"] and line.startswith(("TF-IDF", "API", "SQL", "NLP", "CNN", "ML")))
            )
        )

        if is_continuation and current is not None:
            current["description"].append(line)
            last_was_open_bullet = not line.endswith((".", "!", "?"))
            continue

        # Non-bullet title-like line starts a new project
        if not is_bullet and len(line) <= 130:
            if current:
                projects.append(_finalize_project(current))

            name, tech, desc_parts = line, [], []
            if "|" in line:
                parts = [p.strip() for p in line.split("|", 1)]
                name = parts[0]
                tech.append(parts[1])
            elif re.search(r"\s+[–—]\s+", line):
                parts = re.split(r"\s+[–—]\s+", line, maxsplit=1)
                name = parts[0].strip()
                desc_parts.append(parts[1].strip())
            elif ":" in line and len(line.split(":", 1)[0]) <= 65:
                parts = line.split(":", 1)
                name = parts[0].strip()
                desc_parts.append(parts[1].strip())

            current = {
                "name": name,
                "technologies": tech,
                "description": desc_parts,
            }
            last_was_open_bullet = False
        elif current:
            current["description"].append(line)
            last_was_open_bullet = not line.endswith((".", "!", "?"))

    if current:
        projects.append(_finalize_project(current))

    return projects[:6]


def _finalize_project(item: Dict[str, Any]) -> Dict[str, str]:
    desc = " ".join(item["description"]).strip()
    tech_text = ", ".join(item["technologies"]).strip()
    if not tech_text:
        detected = extract_skills(f"{item['name']} {desc}")["flat_skills"]
        tech_text = ", ".join(detected[:8])
    return {
        "name": item["name"].strip(" |-.:"),
        "technologies": tech_text,
        "description": desc,
    }


def extract_certifications(text: str, sections: Dict[str, List[str]] | None = None) -> List[str]:
    """Extracts certifications from the Certifications section (no invented defaults)."""
    sections = sections or split_into_sections(text)
    cert_lines = sections.get("certifications", [])
    certs: List[str] = []
    seen = set()

    if cert_lines:
        for raw_line in cert_lines:
            cleaned = _strip_bullet(raw_line)
            if cleaned and len(cleaned) >= 4:
                key = cleaned.lower()
                if key not in seen:
                    seen.add(key)
                    certs.append(cleaned)
    else:
        # Fallback: capture lines explicitly mentioning certified/certificate/specialization
        for raw_line in text.splitlines():
            cleaned = _strip_bullet(raw_line)
            if re.search(r"\b(?:certified|certificate|certification|specialization)\b", cleaned, re.IGNORECASE):
                if 5 <= len(cleaned) <= 110:
                    key = cleaned.lower()
                    if key not in seen:
                        seen.add(key)
                        certs.append(cleaned)

    return certs[:8]


def extract_full_resume_data(text: str, ocr_warning: str | None = None) -> Dict[str, Any]:
    """Runs the complete section-aware NLP pipeline on raw resume text."""
    sections = split_into_sections(text)
    email = extract_email(text)
    phone = extract_phone(text)
    linkedin = extract_linkedin(text)
    github = extract_github(text)
    name = extract_candidate_name(text, email=email)
    location = extract_location(text)

    # Extract skills from full text (and note whether a dedicated skills section exists)
    skills_data = extract_skills(text, skills_section_only=False)
    # Also ensure skills listed inside the dedicated skills section are captured cleanly
    if sections.get("skills"):
        sec_skills = extract_skills("\n".join(sections["skills"]), skills_section_only=True)
        for cat, items in sec_skills["categorized_skills"].items():
            for item in items:
                if item not in skills_data["flat_skills"]:
                    skills_data["flat_skills"].append(item)
                    skills_data["categorized_skills"].setdefault(cat, []).append(item)
        skills_data["flat_skills"].sort()
        for cat in skills_data["categorized_skills"]:
            skills_data["categorized_skills"][cat].sort()
        skills_data["skill_count"] = len(skills_data["flat_skills"])

    education = extract_education(text, sections=sections)
    exp_data = extract_experience(text, sections=sections)
    projects = extract_projects(text, sections=sections)
    certifications = extract_certifications(text, sections=sections)

    warnings: List[str] = []
    if ocr_warning:
        warnings.append(ocr_warning)
    if skills_data["skill_count"] == 0:
        warnings.append(
            "No technical skills could be detected in this resume. "
            "Add a dedicated 'Skills' section listing your tools, languages, and frameworks for accurate job matching."
        )
    if not education:
        warnings.append("No education details were detected. Consider adding your degree, college, and graduation year.")
    if not projects:
        warnings.append("No projects section was detected. Including 2-3 technical projects improves your resume score.")

    return {
        "candidate_info": {
            "name": name,
            "email": email,
            "phone": phone,
            "location": location,
            "linkedin": linkedin,
            "github": github,
        },
        "education": education,
        "skills_by_category": skills_data["categorized_skills"],
        "flat_skills": skills_data["flat_skills"],
        "skill_count": skills_data["skill_count"],
        "years_of_experience": exp_data["years_of_experience"],
        "experience": exp_data["history"],
        "projects": projects,
        "certifications": certifications,
        "warnings": warnings,
        "raw_text": text,
    }
