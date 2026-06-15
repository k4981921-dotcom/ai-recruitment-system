with open('D:/ai-recruitment-system/web/utils.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Find extract_experience_years function
start = None
end = None
for i, line in enumerate(lines):
    if 'def extract_experience_years(text: str) -> float:' in line:
        start = i
    if start and i > start + 5 and line.startswith('def ') and 'extract_experience' not in line:
        end = i
        break

print(f'Function at lines {start}-{end}')

new_func = '''def extract_experience_years(text: str) -> float:
    """
    Extract years of WORK experience.
    1. Explicit mentions take priority ("7 years of experience")
    2. Two-column layouts: explicit mentions only
    3. Single-column: sum date ranges from full text, exclude education spans
    """
    tl = text.lower()

    # Fresh graduate signals
    fresh_signals = ["fresh graduate", "no work experience", "no professional experience",
                     "recent graduate", "0 years experience"]
    if any(s in tl for s in fresh_signals):
        return 0.0

    # Pattern 1: Explicit mentions e.g. "7 years of experience"
    explicit_hits = []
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

    # Two-column layout: only trust explicit mentions
    if _is_two_column_layout(text):
        return float(max(explicit_hits)) if explicit_hits else 0.0

    # Single-column: search full text for date ranges
    cy  = datetime.datetime.now().year
    tln = tl.replace("_", " ")
    tln = re.sub(r"-{2,}", "-", tln)
    tln = re.sub(r"\\u2013", "-", tln)
    mon = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"
    month_map = {"jan":1,"feb":2,"mar":3,"apr":4,"may":5,"jun":6,
                 "jul":7,"aug":8,"sep":9,"oct":10,"nov":11,"dec":12}

    date_hits = []

    # Pattern 2: "March 2024 - Present" or "June 2020 - April 2023"
    dp1 = (r"(" + mon + r")\\s+(20\\d{2}|19\\d{2})"
           r"\\s*[-\\u2013]?\\s*(?:(" + mon + r")\\s+)?(20\\d{2}|19\\d{2}|present|current|now)")
    for m in re.finditer(dp1, tln):
        try:
            sm    = month_map.get(m.group(1)[:3], 1)
            sy    = int(m.group(2))
            e_str = m.group(4).strip() if m.group(4) else m.group(3)
            if not e_str:
                continue
            em = month_map.get(m.group(3)[:3], 12) if m.group(3) and m.group(3)[:3] in month_map else 12
            if e_str in ("present", "current", "now"):
                ey = cy
                em = datetime.datetime.now().month
            else:
                try:
                    ey = int(e_str)
                except:
                    continue
            dur_months = (ey - sy) * 12 + (em - sm)
            # Only count realistic job durations (1 month to 15 years)
            if 1 <= dur_months <= 180:
                date_hits.append(round(dur_months / 12, 2))
        except Exception:
            pass

    # Pattern 3: Plain year ranges "2019 - 2023"
    dp2 = r"(20\\d{2}|19\\d{2})\\s*[-\\u2013to]+\\s*(20\\d{2}|19\\d{2}|present|current|now)"
    for m in re.finditer(dp2, tln):
        try:
            s, e_str = int(m.group(1)), m.group(2).strip()
            if e_str == m.group(1):
                continue
            e = cy if e_str in ("present", "current", "now") else int(e_str)
            dur = e - s
            # Filter out education spans (typically 3-5 years)
            # and unrealistic durations
            if 0 < dur <= 15:
                date_hits.append(float(dur))
        except Exception:
            pass

    # If explicit mentions found, trust them
    if explicit_hits:
        return float(max(explicit_hits))

    if not date_hits:
        return 0.0

    # Sum all job durations (total career experience)
    # Filter to realistic individual job durations (<= 15 years)
    job_hits = [h for h in date_hits if h <= 15]
    if not job_hits:
        return 0.0

    # Remove duplicates (same duration appearing twice)
    job_hits_rounded = [round(h, 1) for h in job_hits]
    unique_hits = list(dict.fromkeys(job_hits_rounded))

    if len(unique_hits) > 1:
        return float(min(sum(unique_hits), 40))
    return float(unique_hits[0])

'''

if start is not None and end is not None:
    lines[start:end] = [new_func]
    with open('D:/ai-recruitment-system/web/utils.py', 'w', encoding='utf-8') as f:
        f.writelines(lines)
    print('SUCCESS')
else:
    print(f'NOT FOUND: start={start}, end={end}')
