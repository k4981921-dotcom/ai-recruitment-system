"""
Replaces extract_experience_years in web/utils.py with a version that:
1. Prioritizes explicit mentions ("7 years of experience")
2. Detects two-column PDF layouts and uses only explicit mentions for those
3. Falls back to date-range calculation for single-column CVs
"""

with open('D:/ai-recruitment-system/web/utils.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Find the function boundaries
start = content.find('def _extract_work_section(text: str) -> str:')
if start == -1:
    start = content.find('def extract_experience_years(text: str) -> float:')

end = content.find('\ndef extract_education_level(text: str)', start)

print(f'Replacing from {start} to {end}')

new_functions = '''def _is_two_column_layout(text: str) -> bool:
    """
    Detect if a CV uses a two-column layout.
    Two-column PDFs have short lines mixed with content from both columns.
    """
    lines = [l for l in text.split('\\n') if l.strip()]
    if not lines:
        return False
    # Check average line length — two-column layouts have many short lines
    avg_len = sum(len(l) for l in lines[:50]) / max(len(lines[:50]), 1)
    short_lines = sum(1 for l in lines[:50] if len(l.strip()) < 25)
    return avg_len < 45 or short_lines > len(lines[:50]) * 0.4


def _extract_work_section(text: str) -> str:
    """
    Extract only the work/professional experience section from CV text.
    Returns full text if section not clearly detected.
    """
    work_headers = [
        "work experience", "professional experience", "employment history",
        "career history", "work history", "positions held",
        "professional background", "experience summary", "experience"
    ]
    edu_headers = [
        "education", "academic background", "qualifications",
        "academic qualifications", "certifications", "training",
        "courses", "academic", "strengths", "skills", "hobbies", "languages"
    ]

    lines      = text.split("\\n")
    work_start = None
    work_end   = len(lines)

    for i, line in enumerate(lines):
        ls = line.strip().lower()
        if not ls:
            continue
        if work_start is None:
            if any(ls == wh or ls.startswith(wh) for wh in work_headers) and len(ls) < 40:
                work_start = i
        else:
            if any(ls == eh or ls.startswith(eh) for eh in edu_headers) and len(ls) < 40:
                work_end = i
                break

    if work_start is not None and work_end > work_start:
        return "\\n".join(lines[work_start:work_end])
    return text


def extract_experience_years(text: str) -> float:
    """
    Extract years of WORK experience only.
    Strategy:
    1. Always check for explicit mentions first ("7 years of experience")
    2. For two-column layouts: trust explicit mentions only (date ranges unreliable)
    3. For single-column layouts: calculate from date ranges in work section
    """
    tl = text.lower()

    # Fresh graduate signals
    fresh_signals = ["fresh graduate", "no work experience", "no professional experience",
                     "recent graduate", "0 years experience"]
    if any(s in tl for s in fresh_signals):
        return 0.0

    explicit_hits = []

    # Pattern 1: Explicit mentions e.g. "7 years of experience"
    explicit_patterns = [
        r\'(\\d+)\\+?\\s*years?\\s+of\\s+(?:professional\\s+)?experience\',
        r\'(\\d+)\\+?\\s*years?\\s+(?:in|of|working)\',
        r\'experience\\s*[:\\-]?\\s*(\\d+)\\+?\\s*years?\',
        r\'(\\d+)\\+?\\s*yrs?\\s+(?:of\\s+)?experience\',
        r\'(\\d+)\\+?\\s*years?\\s+experience\',
    ]
    for pat in explicit_patterns:
        for m in re.finditer(pat, tl):
            val = int(m.group(1))
            if 0 < val <= 40:
                explicit_hits.append(val)

    # If two-column layout detected: trust explicit mentions only
    # Date ranges from two-column PDFs are unreliable (columns mix together)
    if _is_two_column_layout(text):
        if explicit_hits:
            return float(max(explicit_hits))
        return 0.0

    # For single-column: use work section for date-based calculation
    work_text = _extract_work_section(tl)
    cy  = datetime.datetime.now().year
    tln = work_text.replace("_", " ")
    tln = re.sub(r"-{2,}", "-", tln)
    tln = re.sub(r"\\u2013", "-", tln)
    mon = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"

    date_hits = []

    # Pattern 2: "Oct 2025   Dec 2025" or "Jan 2020 - Mar 2023"
    dp1 = (r"(" + mon + r")\\s+(20\\d{2}|19\\d{2})"
           r"\\s*[-\\u2013]?\\s*(?:(" + mon + r")\\s+)?(20\\d{2}|19\\d{2}|present|current|now)")
    month_map = {"jan":1,"feb":2,"mar":3,"apr":4,"may":5,"jun":6,
                 "jul":7,"aug":8,"sep":9,"oct":10,"nov":11,"dec":12}
    for m in re.finditer(dp1, tln):
        try:
            sm    = month_map.get(m.group(1)[:3], 1)
            sy    = int(m.group(2))
            e_str = m.group(4).strip()
            em    = month_map.get(m.group(3)[:3], 12) if m.group(3) else 12
            if e_str in ("present", "current", "now"):
                ey = cy
                em = datetime.datetime.now().month
            else:
                ey = int(e_str)
            dur_months = (ey - sy) * 12 + (em - sm)
            if 0 < dur_months <= 180:
                date_hits.append(round(dur_months / 12, 2))
        except Exception:
            pass

    # Pattern 3: Plain year ranges "2019 - 2023" or "2020 to present"
    dp2 = r"(20\\d{2}|19\\d{2})\\s*[-\\u2013to]+\\s*(20\\d{2}|19\\d{2}|present|current|now)"
    for m in re.finditer(dp2, tln):
        try:
            s, e_str = int(m.group(1)), m.group(2).strip()
            if e_str == m.group(1):
                continue
            e = cy if e_str in ("present", "current", "now") else int(e_str)
            dur = e - s
            if 0 < dur <= 15:
                date_hits.append(float(dur))
        except Exception:
            pass

    all_hits = explicit_hits + date_hits

    if not all_hits:
        return 0.0

    # If we have explicit mentions, trust them over date calculations
    if explicit_hits:
        return float(max(explicit_hits))

    # Sum job durations from date ranges
    job_hits = [h for h in date_hits if h <= 15]
    if not job_hits:
        return float(max(date_hits))
    if len(job_hits) > 1:
        return float(min(sum(job_hits), 40))
    return float(job_hits[0])

'''

if start != -1 and end != -1:
    content = content[:start] + new_functions + content[end:]
    with open('D:/ai-recruitment-system/web/utils.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print('SUCCESS')
else:
    print(f'NOT FOUND: start={start}, end={end}')
