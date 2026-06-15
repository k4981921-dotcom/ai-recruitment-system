"""
AI Recruitment System — Backend Utilities
Clean version: experience parsing, skill extraction, scoring, text extraction.
"""

import re
import io
import json
import logging
import datetime
from pathlib import Path

import numpy as np

# ── Optional dependencies ─────────────────────────────────────────────────────
try:
    import pdfplumber
    PDF_BACKEND = "pdfplumber"
except ImportError:
    try:
        import fitz
        PDF_BACKEND = "pymupdf"
    except ImportError:
        PDF_BACKEND = None

try:
    from docx import Document as DocxDocument
    DOCX_OK = True
except ImportError:
    DOCX_OK = False

try:
    import requests as _requests
    OLLAMA_OK = True
except ImportError:
    OLLAMA_OK = False

logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger(__name__)

OLLAMA_URL    = "http://localhost:11434/api/generate"
OLLAMA_MODEL  = "tinyllama"
GROQ_API_KEY  = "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"
GROQ_MODEL    = "llama-3.1-8b-instant"
GROQ_URL      = "https://api.groq.com/openai/v1/chat/completions"
_skills_cache = {}

# ═══════════════════════════════════════════════════════════════════════════════
# SKILL TAXONOMY
# ═══════════════════════════════════════════════════════════════════════════════
SKILL_TAXONOMY = {
    "python":              [r"\bpython\b"],
    "javascript":          [r"\bjavascript\b", r"\bnodejs\b", r"\bnode\.js\b"],
    "java":                [r"\bjava\b(?!script)"],
    "c++":                 [r"c\+\+", r"\bcpp\b"],
    "c#":                  [r"\bc#\b", r"\bcsharp\b"],
    "r":                   [r"\br programming\b", r"\br language\b", r"\brstudio\b"],
    "php":                 [r"\bphp\b"],
    "scala":               [r"\bscala\b"],
    "go":                  [r"\bgolang\b", r"\bgo programming\b"],
    "rust":                [r"\brust programming\b", r"\brust lang\b"],
    "typescript":          [r"\btypescript\b"],
    "kotlin":              [r"\bkotlin\b"],
    "swift":               [r"\bswift\b(?!ly)"],
    "sql":                 [r"\bsql\b(?!\s*server)"],
    "mysql":               [r"\bmysql\b"],
    "postgresql":          [r"\bpostgresql\b", r"\bpostgres\b"],
    "oracle":              [r"\boracle\s+database\b", r"\boracle\s+db\b",
                            r"\boracle\b(?=\s+dba|\s+sql|\s+forms|\s+apex|\s+rac)"],
    "sql server":          [r"\bsql\s+server\b", r"\bmssql\b", r"\bt-sql\b"],
    "mongodb":             [r"\bmongodb\b"],
    "redis":               [r"\bredis\b"],
    "cassandra":           [r"\bcassandra\b"],
    "elasticsearch":       [r"\belasticsearch\b"],
    "sqlite":              [r"\bsqlite\b"],
    "pl/sql":              [r"\bpl/sql\b", r"\bplsql\b"],
    "database design":     [r"\bdatabase\s+design\b", r"\bschema\s+design\b", r"\berd\b"],
    "database admin":      [r"\bdba\b", r"\bdatabase\s+administrator\b",
                            r"\bdatabase\s+administration\b"],
    "data modeling":       [r"\bdata\s+model(?:ing|ling)\b"],
    "etl":                 [r"\betl\b", r"\bdata\s+pipeline\b", r"\bdata\s+integration\b"],
    "data warehousing":    [r"\bdata\s+warehouse\b", r"\bdwh\b", r"\bsnowflake\b",
                            r"\bredshift\b", r"\bbigquery\b"],
    "nosql":               [r"\bnosql\b", r"\bno-sql\b"],
    "stored procedures":   [r"\bstored\s+proc(?:edure)?s?\b"],
    "query optimization":  [r"\bquery\s+optim(?:ization|isation)\b", r"\bquery\s+tuning\b"],
    "machine learning":    [r"\bmachine\s+learning\b", r"\bml\s+(?:model|engineer|pipeline)\b"],
    "deep learning":       [r"\bdeep\s+learning\b"],
    "nlp":                 [r"\bnlp\b", r"\bnatural\s+language\s+processing\b"],
    "computer vision":     [r"\bcomputer\s+vision\b"],
    "tensorflow":          [r"\btensorflow\b"],
    "pytorch":             [r"\bpytorch\b"],
    "scikit-learn":        [r"\bscikit-learn\b", r"\bsklearn\b"],
    "keras":               [r"\bkeras\b"],
    "pandas":              [r"\bpandas\b"],
    "numpy":               [r"\bnumpy\b"],
    "spark":               [r"\bapache\s+spark\b", r"\bpyspark\b", r"\bspark\s+sql\b"],
    "aws":                 [r"\baws\b", r"\bamazon\s+web\s+services\b"],
    "azure":               [r"\bazure\b", r"\bmicrosoft\s+azure\b"],
    "gcp":                 [r"\bgcp\b", r"\bgoogle\s+cloud\b"],
    "docker":              [r"\bdocker\b"],
    "kubernetes":          [r"\bkubernetes\b", r"\bk8s\b"],
    "linux":               [r"\blinux\b", r"\bubuntu\b", r"\bcentos\b"],
    "git":                 [r"\bgit\b(?!hub|lab)", r"\bgithub\b", r"\bgitlab\b"],
    "ci/cd":               [r"\bci/cd\b", r"\bjenkins\b", r"\bgithub\s+actions\b"],
    "networking":          [r"\bnetwork(?:ing)?\s+engineer\b", r"\bccna\b", r"\bccnp\b",
                            r"\bcisco\b", r"\bospf\b", r"\bbgp\b", r"\bvlan\b"],
    "firewall":            [r"\bfirewall\b", r"\bfortinet\b", r"\bsophos\b",
                            r"\bpfsense\b", r"\bfortigate\b"],
    "tableau":             [r"\btableau\b"],
    "power bi":            [r"\bpower\s*bi\b"],
    "excel":               [r"\bms\s+excel\b", r"\bmicrosoft\s+excel\b",
                            r"\badvanced\s+excel\b", r"\bexcel\s+(?:vba|macro|pivot|formula)\b"],
    "data analysis":       [r"\bdata\s+anal(?:ysis|ytics)\b"],
    "statistics":          [r"\bstatistics\b", r"\bstatistical\s+anal\b"],
    "communication":       [r"\bcommunication\s+skills?\b", r"\bwritten\s+communication\b",
                            r"\bverbal\s+communication\b"],
    "leadership":          [r"\bleadership\s+skills?\b", r"\bteam\s+lead\b",
                            r"\bteam\s+leader\b"],
    "agile":               [r"\bagile\b", r"\bscrum\b", r"\bkanban\b"],
}

ROLE_INDICATORS = {
    "data scientist":         ["data scientist", "ml engineer", "machine learning engineer"],
    "data analyst":           ["data analyst", "business analyst", "bi analyst"],
    "software engineer":      ["software engineer", "software developer", "backend developer",
                               "frontend developer", "full stack", "fullstack"],
    "devops":                 ["devops", "site reliability", "sre", "platform engineer"],
    "data engineer":          ["data engineer", "etl developer", "pipeline engineer"],
    "database administrator": ["database administrator", "dba", "db admin"],
    "database developer":     ["database developer", "sql developer", "pl/sql developer"],
    "data warehouse":         ["data warehouse", "dwh engineer", "etl engineer", "bi engineer"],
    "network engineer":       ["network engineer", "network administrator", "ccna", "ccnp"],
    "fresh graduate":         ["fresh graduate", "recent graduate", "entry level",
                               "junior developer", "intern", "trainee"],
    "manager":                ["manager", "director", "head of", "vp of"],
    "general":                [],
}

HIRING_MODES = {
    "experienced": {"label": "Experienced Hire",  "min_exp": 3, "exp_weight": 0.20,
                    "skill_weight": 0.40, "sem_weight": 0.25, "role_weight": 0.15},
    "mid":         {"label": "Mid-Level Hire",     "min_exp": 1, "exp_weight": 0.15,
                    "skill_weight": 0.42, "sem_weight": 0.28, "role_weight": 0.15},
    "fresh":       {"label": "Fresh Graduate",     "min_exp": 0, "exp_weight": 0.05,
                    "skill_weight": 0.50, "sem_weight": 0.30, "role_weight": 0.15},
}


# ═══════════════════════════════════════════════════════════════════════════════
# 1. TEXT EXTRACTION
# ═══════════════════════════════════════════════════════════════════════════════

def _clean_text(text: str) -> str:
    text = re.sub(r'\x00', '', text)
    text = re.sub(r'[ \t]{3,}', '  ', text)
    text = re.sub(r'\n{4,}', '\n\n\n', text)
    text = re.sub(r'[^\x20-\x7E\n]', ' ', text)
    return text.strip()


def extract_text_from_pdf(file_bytes: bytes) -> str:
    text = ""
    if PDF_BACKEND == "pdfplumber":
        try:
            with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
                text = "\n".join(p.extract_text(x_tolerance=2, y_tolerance=2) or ""
                                 for p in pdf.pages)
        except Exception as e:
            logger.warning(f"pdfplumber failed: {e}")
    elif PDF_BACKEND == "pymupdf":
        try:
            doc = fitz.open(stream=file_bytes, filetype="pdf")
            text = "\n".join(page.get_text() for page in doc)
            doc.close()
        except Exception as e:
            logger.warning(f"PyMuPDF failed: {e}")
    else:
        logger.error("No PDF library installed. Run: pip install pdfplumber")
    return _clean_text(text)


def extract_text_from_docx(file_bytes: bytes) -> str:
    if not DOCX_OK:
        return ""
    try:
        doc = DocxDocument(io.BytesIO(file_bytes))
        parts = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    t = cell.text.strip()
                    if t and t not in parts:
                        parts.append(t)
        return _clean_text("\n".join(parts))
    except Exception as e:
        logger.error(f"DOCX extraction failed: {e}")
        return ""


def extract_text(file_bytes: bytes, filename: str) -> str:
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        return extract_text_from_pdf(file_bytes)
    elif ext in (".docx", ".doc"):
        return extract_text_from_docx(file_bytes)
    return _clean_text(file_bytes.decode("utf-8", errors="ignore"))


def extract_text_from_path(filepath: str) -> str:
    p = Path(filepath)
    if not p.exists():
        return ""
    return extract_text(p.read_bytes(), p.name)


# ═══════════════════════════════════════════════════════════════════════════════
# 2. INFORMATION EXTRACTION
# ═══════════════════════════════════════════════════════════════════════════════

def extract_candidate_name(text: str, filename: str = "") -> str:
    lines = [l.strip() for l in text.split('\n') if l.strip()]
    for line in lines[:8]:
        if re.search(r'[@\d/\\|]', line):
            continue
        if len(line.split()) > 6:
            continue
        words = line.split()
        if 2 <= len(words) <= 4 and all(w[0].isupper() for w in words if w.isalpha()):
            bad = ["engineer", "developer", "analyst", "manager", "officer",
                   "summary", "objective", "experience", "education", "skills",
                   "profile", "curriculum", "vitae", "resume", "contact"]
            if not any(b in line.lower() for b in bad):
                return line
    name = Path(filename).stem
    name = re.sub(r'[_\-]', ' ', name)
    name = re.sub(r'\s+', ' ', name).strip().title()
    return name


def _is_two_column_layout(text: str) -> bool:
    """Detect two-column PDF layout by checking average line length."""
    lines = [l for l in text.split('\n') if l.strip()]
    if not lines:
        return False
    avg_len     = sum(len(l) for l in lines[:50]) / max(len(lines[:50]), 1)
    short_lines = sum(1 for l in lines[:50] if len(l.strip()) < 25)
    return avg_len < 45 or short_lines > len(lines[:50]) * 0.4


def _extract_work_section(text: str) -> str:
    """Extract only the work experience section. Returns full text if not found."""
    work_headers = [
        "work experience", "professional experience", "employment history",
        "career history", "work history", "positions held",
        "professional background", "experience summary", "experience"
    ]
    edu_headers = [
        "education", "academic background", "qualifications",
        "academic qualifications", "certifications",
        "courses", "academic", "hobbies", "references"
    ]
    lines      = text.split("\n")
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
        return "\n".join(lines[work_start:work_end])
    return text


def extract_experience_years(text: str) -> float:
    """
    Extract years of WORK experience.
    1. Explicit mentions take priority ("7 years of experience")
    2. Two-column layouts: explicit mentions only (date ranges unreliable)
    3. Single-column: sum month-year date ranges, filter education outliers
    """
    tl = text.lower()

    # Fresh graduate signals
    fresh_signals = ["fresh graduate", "no work experience", "no professional experience",
                     "recent graduate", "0 years experience"]
    if any(s in tl for s in fresh_signals):
        return 0.0

    # Pattern 1: Explicit mentions e.g. "7 years of experience"
    explicit_hits = []
    for pat in [r'(\d+)\+?\s*years?\s+of\s+(?:professional\s+)?experience',
                r'(\d+)\+?\s*years?\s+(?:in|of|working)',
                r'experience\s*[:\-]?\s*(\d+)\+?\s*years?',
                r'(\d+)\+?\s*yrs?\s+(?:of\s+)?experience',
                r'(\d+)\+?\s*years?\s+experience']:
        for m in re.finditer(pat, tl):
            val = int(m.group(1))
            if 0 < val <= 40:
                explicit_hits.append(val)

    # Two-column: only trust explicit mentions
    if _is_two_column_layout(text):
        return float(max(explicit_hits)) if explicit_hits else 0.0

    # Single-column: calculate from month-year date ranges
    cy        = datetime.datetime.now().year
    tln       = tl.replace("_", " ")
    tln       = re.sub(r"-{2,}", "-", tln)
    tln       = re.sub(r"\u2013", "-", tln)
    mon       = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"
    month_map = {"jan":1,"feb":2,"mar":3,"apr":4,"may":5,"jun":6,
                 "jul":7,"aug":8,"sep":9,"oct":10,"nov":11,"dec":12}
    date_hits = []

    # Month-year ranges: "March 2024 - Present", "June 2020 - April 2023"
    dp1 = (r"(" + mon + r")\s+(20\d{2}|19\d{2})"
           r"\s*[-\u2013]?\s*(?:(" + mon + r")\s+)?(20\d{2}|19\d{2}|present|current|now)")
    for m in re.finditer(dp1, tln):
        try:
            sm    = month_map.get(m.group(1)[:3], 1)
            sy    = int(m.group(2))
            e_str = m.group(4).strip() if m.group(4) else (m.group(3) or "")
            if not e_str:
                continue
            if e_str in ("present", "current", "now"):
                ey = cy
                em = datetime.datetime.now().month
            else:
                try:
                    ey = int(e_str)
                    em = month_map.get(m.group(3)[:3], 12) if m.group(3) and m.group(3)[:3] in month_map else 12
                except Exception:
                    continue
            dur_months = (ey - sy) * 12 + (em - sm)
            if 1 <= dur_months <= 180:
                date_hits.append(round(dur_months / 12, 2))
        except Exception:
            pass

    # Plain year ranges only as last resort (avoids education dates)
    if not date_hits:
        dp2 = r"(20\d{2}|19\d{2})\s*[-\u2013to]+\s*(20\d{2}|19\d{2}|present|current|now)"
        for m in re.finditer(dp2, tln):
            try:
                s, e_str = int(m.group(1)), m.group(2).strip()
                if e_str == m.group(1):
                    continue
                e = cy if e_str in ("present", "current", "now") else int(e_str)
                if 0 < e - s <= 15:
                    date_hits.append(float(e - s))
            except Exception:
                pass

    # Explicit mentions always win
    if explicit_hits:
        return float(max(explicit_hits))

    if not date_hits:
        return 0.0

    # Filter outliers — remove durations much longer than the median
    # This catches education spans (e.g. "sep 2021 - aug 2025" = 4 yrs)
    # mixed in with short internships (2-3 months each)
    job_hits = sorted([h for h in date_hits if h <= 15])
    if not job_hits:
        return 0.0

    if len(job_hits) >= 3:
        # Use median as reference — filter anything > 3x the median
        median = job_hits[len(job_hits) // 2]
        if median < 2:  # short internships — filter long outliers
            job_hits = [h for h in job_hits if h <= max(median * 4, 2)]

    # Remove duplicate durations
    unique_hits = list(dict.fromkeys([round(h, 1) for h in job_hits]))

    if len(unique_hits) > 1:
        return float(min(sum(unique_hits), 40))
    return float(unique_hits[0]) if unique_hits else 0.0


def extract_education_level(text: str) -> str:
    tl = text.lower()
    if any(x in tl for x in ["phd", "ph.d", "doctorate", "doctoral"]):
        return "phd"
    if any(x in tl for x in ["master", "msc", "m.sc", "mba", "m.eng", "m.s."]):
        return "masters"
    if any(x in tl for x in ["bachelor", "bsc", "b.sc", "b.eng", "bs ", "ba ",
                               "undergraduate", "degree", "b.e.", "b.tech"]):
        return "bachelors"
    if any(x in tl for x in ["diploma", "associate", "hnd"]):
        return "diploma"
    return "unknown"


# ═══════════════════════════════════════════════════════════════════════════════
# SKILL EXTRACTION (Groq API + Taxonomy fallback)
# ═══════════════════════════════════════════════════════════════════════════════

def _groq_available() -> bool:
    return bool(GROQ_API_KEY)


def _extract_skills_groq(text: str) -> list:
    """Use Groq LLaMA3 to extract skills dynamically. Results cached per CV."""
    import hashlib, requests as _r, json as _json
    key = hashlib.md5(text[:1500].encode()).hexdigest()
    if key in _skills_cache:
        return _skills_cache[key]
    prompt = """Extract all technical and professional skills from this CV.
Return ONLY a JSON array of skill strings. No explanation, no markdown.
Example: ["python", "aws", "docker", "sql", "machine learning", "cisco"]"""
    try:
        response = _r.post(
            GROQ_URL,
            headers={"Authorization": f"Bearer {GROQ_API_KEY}",
                     "Content-Type": "application/json"},
            json={"model": GROQ_MODEL,
                  "messages": [{"role": "system", "content": prompt},
                                {"role": "user", "content": f"CV TEXT:\n{text[:2000]}"}],
                  "temperature": 0.0, "max_tokens": 300},
            timeout=15
        )
        data = response.json()
        if "error" in data:
            logger.warning(f"Groq API error: {data['error']}")
            return []
        if "choices" not in data or not data["choices"]:
            return []
        raw   = data["choices"][0]["message"]["content"].strip()
        match = re.search(r'\[.*?\]', raw, re.DOTALL)
        if match:
            skills = _json.loads(match.group())
            result = list(dict.fromkeys(
                str(s).lower().strip() for s in skills if 2 <= len(str(s)) <= 50
            ))
            _skills_cache[key] = result
            return result
    except Exception as e:
        logger.warning(f"Groq skill extraction failed: {e}")
    return []


def _extract_skills_taxonomy(text: str) -> list:
    tl = text.lower()
    found = []
    for skill, patterns in SKILL_TAXONOMY.items():
        for pat in patterns:
            if re.search(pat, tl):
                found.append(skill)
                break
    return list(dict.fromkeys(found))


def extract_skills(text: str) -> list:
    if _groq_available():
        skills = _extract_skills_groq(text)
        if skills:
            return skills
    return _extract_skills_taxonomy(text)


def detect_role(text: str) -> str:
    tl = text.lower()
    for role, indicators in ROLE_INDICATORS.items():
        if any(ind in tl for ind in indicators):
            return role
    return "general"


def detect_hiring_mode(jd_text: str) -> str:
    tl = jd_text.lower()
    if any(s in tl for s in ["fresh graduate", "no experience required", "entry level",
                               "0 years", "recent graduate", "junior", "trainee"]):
        return "fresh"
    if any(s in tl for s in ["1-3 years", "1 to 3 years", "2 years", "mid level"]):
        return "mid"
    if any(s in tl for s in ["3+ years", "5+ years", "senior", "experienced", "minimum 3"]):
        return "experienced"
    return "experienced"


def parse_job_description(jd_text: str, hiring_mode: str = "auto") -> dict:
    if hiring_mode == "auto":
        hiring_mode = detect_hiring_mode(jd_text)
    skills   = extract_skills(jd_text)
    exp      = _extract_required_years(jd_text)
    role     = detect_role(jd_text)
    mode_cfg = HIRING_MODES.get(hiring_mode, HIRING_MODES["experienced"])
    min_exp  = 0.0 if hiring_mode == "fresh" else (exp if exp > 0 else mode_cfg["min_exp"])
    return {"required_skills": skills, "min_experience": min_exp,
            "preferred_role": role, "hiring_mode": hiring_mode, "mode_cfg": mode_cfg}


def _extract_required_years(text: str) -> float:
    tl = text.lower()
    years = []
    for pat in [r'(\d+)\+?\s*years?\s+of\s+experience',
                r'(\d+)\+?\s*years?\s+experience',
                r'minimum\s+(\d+)\+?\s*years?',
                r'at\s+least\s+(\d+)\+?\s*years?',
                r'(\d+)\+?\s*yrs?\s+of\s+experience']:
        for m in re.findall(pat, tl):
            years.append(int(m))
    return float(max(years)) if years else 0.0


# ═══════════════════════════════════════════════════════════════════════════════
# 3. SCORING
# ═══════════════════════════════════════════════════════════════════════════════

def score_candidate(resume_text: str, jd: dict) -> dict:
    tl         = resume_text.lower()
    mode       = jd.get("hiring_mode", "experienced")
    cfg        = HIRING_MODES.get(mode, HIRING_MODES["experienced"])
    req_skills = jd.get("required_skills", [])
    min_exp    = jd.get("min_experience", 0)
    role       = jd.get("preferred_role", "general")

    cand_skills = extract_skills(tl)
    if req_skills:
        matched   = [s for s in req_skills if s in cand_skills]
        missing   = [s for s in req_skills if s not in cand_skills]
        skill_pct = len(matched) / len(req_skills)
    else:
        matched   = cand_skills
        missing   = []
        skill_pct = min(1.0, len(cand_skills) / 10)

    exp = extract_experience_years(resume_text)
    exp_pct = (1.0 if min_exp == 0 else
               0.0 if exp == 0 else
               1.0 if exp >= min_exp else exp / min_exp)

    edu     = extract_education_level(tl)
    edu_pct = {"phd": 100, "masters": 80, "bachelors": 60,
               "diploma": 40, "unknown": 20}.get(edu, 20) / 100

    detected_role = detect_role(tl)
    role_pct      = 1.0 if detected_role == role else 0.5

    total = (skill_pct * cfg["skill_weight"] + exp_pct * cfg["exp_weight"] +
             edu_pct * 0.10 + role_pct * cfg["role_weight"] +
             skill_pct * cfg["sem_weight"])
    total_score = min(100, int(total * 100))
    rec = "Hire" if total_score >= 72 else "Consider" if total_score >= 50 else "Reject"

    return {
        "total_score": total_score, "experience_years": exp,
        "experience_score": int(exp_pct * 100), "skills_score": int(skill_pct * 100),
        "education_score": int(edu_pct * 100), "education": edu, "education_level": edu,
        "matched_skills": matched, "missing_skills": missing,
        "detected_role": detected_role, "hiring_mode": mode,
        "recommendation": rec, "score": total_score,
    }


# ═══════════════════════════════════════════════════════════════════════════════
# 4. AI REASONING
# ═══════════════════════════════════════════════════════════════════════════════

def generate_candidate_reasoning(filename: str, score_data: dict) -> dict:
    name    = score_data.get("name", Path(filename).stem)
    matched = score_data.get("matched_skills", [])
    missing = score_data.get("missing_skills", [])
    exp     = score_data.get("experience_years", 0)
    min_exp = score_data.get("min_experience", 0)
    score   = score_data.get("total_score", 0)
    rec     = score_data.get("recommendation", "Consider")
    mode    = score_data.get("hiring_mode", "experienced")
    edu     = score_data.get("education_level", "unknown")
    title   = score_data.get("preferred_role", "position").replace("-", " ").title()

    strengths, weaknesses, questions = [], [], []

    if matched:
        strengths.append(f"Demonstrates knowledge of {', '.join(matched[:4])}")
    if exp > 0:
        strengths.append(f"Has {exp:.1f} years of work experience")

    if mode == "fresh":
        if edu in ("bachelors", "masters", "phd"):
            strengths.append(f"Holds a {edu.title()} degree")
        weaknesses.append(f"Has not yet worked with: {', '.join(missing[:4])}" if missing
                          else "No professional experience yet")
    else:
        if exp >= min_exp > 0:
            strengths.append(f"Meets experience requirement ({exp:.1f}/{min_exp:.0f} yrs)")
        elif exp > 0 and min_exp > 0:
            weaknesses.append(f"Only {exp:.1f} yrs experience vs {min_exp:.0f} required")
        if missing:
            weaknesses.append(f"Missing skills: {', '.join(missing[:5])}")

    if score >= 70:
        strengths.append("Strong overall alignment with job requirements")
    if not matched:
        weaknesses.append("Limited evidence of required technical skills")

    if matched:
        questions.append(f"Tell us about a project where you used {matched[0]}.")
    if missing:
        questions.append(f"How familiar are you with {missing[0]}? How would you learn it?")
    questions.append(f"Why are you interested in the {title} position?")

    fit     = "strong" if score >= 72 else "moderate" if score >= 50 else "limited"
    outcome = ("Recommended for hire." if rec == "Hire"
               else "Worth interviewing with reservations." if rec == "Consider"
               else "Does not meet minimum requirements at this time.")
    exp_desc = f"fresh graduate ({edu})" if mode == "fresh" else f"{exp:.1f} years of experience"

    return {
        "strengths":           strengths or ["Profile reviewed"],
        "weaknesses":          weaknesses or ["No significant gaps identified"],
        "interview_questions": questions,
        "summary":             (f"{name} is a {exp_desc} showing a {fit} fit for {title} "
                                f"with a match score of {score}/100. {outcome}"),
        "hiring_note":         outcome,
    }


# ═══════════════════════════════════════════════════════════════════════════════
# 5. PROCESS PIPELINE
# ═══════════════════════════════════════════════════════════════════════════════

def process_resume(file_bytes: bytes, filename: str, jd_text: str,
                   hiring_mode: str = "auto") -> dict:
    text       = extract_text(file_bytes, filename)
    name       = extract_candidate_name(text, filename)
    jd         = parse_job_description(jd_text, hiring_mode)
    score_data = score_candidate(text, jd)
    score_data.update({"name": name, "filename": filename,
                       "min_experience": jd["min_experience"],
                       "preferred_role": jd["preferred_role"]})
    reasoning = generate_candidate_reasoning(filename, score_data)
    return {
        "filename":            filename,
        "name":                name,
        "score":               score_data["total_score"],
        "recommendation":      score_data["recommendation"],
        "skills_matched":      score_data["matched_skills"],
        "skills_missing":      score_data["missing_skills"],
        "experience_years":    score_data["experience_years"],
        "education_level":     score_data["education_level"],
        "detected_role":       score_data["detected_role"],
        "hiring_mode":         jd["hiring_mode"],
        "score_breakdown":     score_data,
        "strengths":           reasoning["strengths"],
        "weaknesses":          reasoning["weaknesses"],
        "interview_questions": reasoning["interview_questions"],
        "summary":             reasoning["summary"],
        "raw_text_preview":    text[:500],
    }


def process_resume_from_path(filepath: str, jd_text: str,
                              hiring_mode: str = "auto") -> dict:
    p = Path(filepath)
    return process_resume(p.read_bytes(), p.name, jd_text, hiring_mode)


# ═══════════════════════════════════════════════════════════════════════════════
# 6. HEALTH CHECK
# ═══════════════════════════════════════════════════════════════════════════════

def check_ollama_health() -> bool:
    if not OLLAMA_OK:
        return False
    try:
        r = _requests.get("http://localhost:11434/api/tags", timeout=3)
        return r.status_code == 200
    except Exception:
        return False