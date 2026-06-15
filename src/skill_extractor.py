"""
Dynamic Skill Extractor using Ollama phi3.
Replaces hardcoded SKILL_TAXONOMY with LLM-based extraction.
"""

import re
import json
import requests
import logging

logger = logging.getLogger(__name__)

OLLAMA_URL   = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "phi3"

# Fallback taxonomy when Ollama is offline
FALLBACK_SKILLS = [
    "python", "java", "javascript", "typescript", "c++", "c#", "php", "scala",
    "go", "rust", "kotlin", "swift", "sql", "mysql", "postgresql", "mongodb",
    "redis", "oracle", "sqlite", "elasticsearch", "sql server", "nosql",
    "machine learning", "deep learning", "nlp", "computer vision", "tensorflow",
    "pytorch", "keras", "scikit-learn", "pandas", "numpy", "spark",
    "aws", "azure", "gcp", "docker", "kubernetes", "linux", "git", "ci/cd",
    "networking", "firewall", "cisco", "ccna", "ccnp", "vlan", "ospf", "bgp",
    "tableau", "power bi", "excel", "data analysis", "statistics",
    "agile", "scrum", "devops", "terraform", "ansible",
    "html", "css", "react", "angular", "vue", "node.js", "django", "flask",
    "spring", "rest api", "graphql", "microservices",
    "data warehousing", "etl", "database admin", "stored procedures",
    "pl/sql", "query optimization", "data modeling",
]


def extract_skills_with_ollama(cv_text: str) -> list:
    """
    Use Ollama phi3 to extract all technical and professional skills
    from CV text dynamically.
    """
    # Use first 1500 chars to keep prompt fast
    cv_short = cv_text[:1500]

    prompt = f"""Extract all technical and professional skills from this CV.
Return ONLY a JSON array of skill strings. No explanation, no markdown, no extra text.
Example: ["python", "machine learning", "aws", "sql", "project management"]

CV TEXT:
{cv_short}

Return ONLY the JSON array:"""

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model":   OLLAMA_MODEL,
                "prompt":  prompt,
                "stream":  False,
                "options": {"num_predict": 300, "temperature": 0.0}
            },
            timeout=60
        )
        raw = response.json().get("response", "").strip()

        # Extract JSON array from response
        match = re.search(r'\[.*?\]', raw, re.DOTALL)
        if match:
            skills = json.loads(match.group())
            # Clean and normalize
            cleaned = []
            for s in skills:
                s = str(s).lower().strip()
                if 2 <= len(s) <= 50:
                    cleaned.append(s)
            return list(dict.fromkeys(cleaned))  # deduplicate

        logger.warning("Ollama returned no valid JSON array, using fallback")
        return _fallback_extract(cv_text)

    except requests.exceptions.Timeout:
        logger.warning("Ollama timeout, using fallback skill extraction")
        return _fallback_extract(cv_text)
    except Exception as e:
        logger.warning(f"Ollama error: {e}, using fallback")
        return _fallback_extract(cv_text)


def _fallback_extract(cv_text: str) -> list:
    """
    Fallback: simple keyword matching when Ollama is unavailable.
    """
    tl = cv_text.lower()
    found = []
    for skill in FALLBACK_SKILLS:
        # Use word boundary matching
        pattern = r'\b' + re.escape(skill) + r'\b'
        if re.search(pattern, tl):
            found.append(skill)
    return found


def extract_skills_from_jd(jd_text: str) -> list:
    """
    Extract required skills from a job description using Ollama.
    """
    jd_short = jd_text[:1000]

    prompt = f"""Extract all required technical skills from this job description.
Return ONLY a JSON array. No explanation, no markdown.
Example: ["python", "aws", "docker", "sql"]

JOB DESCRIPTION:
{jd_short}

Return ONLY the JSON array:"""

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model":   OLLAMA_MODEL,
                "prompt":  prompt,
                "stream":  False,
                "options": {"num_predict": 200, "temperature": 0.0}
            },
            timeout=60
        )
        raw = response.json().get("response", "").strip()
        match = re.search(r'\[.*?\]', raw, re.DOTALL)
        if match:
            skills = json.loads(match.group())
            return [str(s).lower().strip() for s in skills if 2 <= len(str(s)) <= 50]
        return _fallback_extract(jd_text)
    except Exception as e:
        logger.warning(f"JD skill extraction failed: {e}")
        return _fallback_extract(jd_text)


def match_skills(cv_skills: list, jd_skills: list) -> tuple:
    """
    Compare CV skills against JD skills.
    Returns (matched, missing) lists.
    """
    if not jd_skills:
        return cv_skills, []

    cv_set = set(s.lower() for s in cv_skills)
    jd_set = set(s.lower() for s in jd_skills)

    matched = []
    missing = []

    for skill in jd_set:
        # Check exact match or partial match
        found = False
        for cv_skill in cv_set:
            if skill in cv_skill or cv_skill in skill:
                matched.append(skill)
                found = True
                break
        if not found:
            missing.append(skill)

    return matched, missing


def check_ollama_available() -> bool:
    """Check if Ollama is running."""
    try:
        r = requests.get("http://localhost:11434/api/tags", timeout=3)
        return r.status_code == 200
    except Exception:
        return False
