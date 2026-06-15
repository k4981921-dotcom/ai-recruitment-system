from retrieval.retriever import search_resumes
import requests
import re
import os
from dotenv import load_dotenv

load_dotenv()
OLLAMA_URL   = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "tinyllama"
GROQ_URL     = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL   = "llama-3.1-8b-instant"
GROQ_API_KEY = os.getenv("GROK_API_KEY")

CV_FOLDERS = ["D:/cvs/cvs", "data/uploaded_resumes"]

SYSTEM_MSG = "You are an HR assistant. Answer only in English. Never invent candidate names or details."


# ═══════════════════════════════════════════════════════════════════════════════
# LLM CALL
# ═══════════════════════════════════════════════════════════════════════════════

def _call_llm(system: str, user: str) -> str:
    if GROQ_API_KEY:
        try:
            r = requests.post(
                GROQ_URL,
                headers={"Authorization": f"Bearer {GROQ_API_KEY}",
                         "Content-Type": "application/json"},
                json={"model": GROQ_MODEL,
                      "messages": [
                          {"role": "system", "content": system},
                          {"role": "user",   "content": user}
                      ],
                      "temperature": 0.0, "max_tokens": 500},
                timeout=20
            )
            data = r.json()
            if "choices" in data and data["choices"]:
                return data["choices"][0]["message"]["content"].strip()
        except Exception:
            pass
    try:
        r = requests.post(
            OLLAMA_URL,
            json={"model": OLLAMA_MODEL,
                  "prompt": f"{system}\n\n{user}",
                  "stream": False,
                  "options": {"num_predict": 500, "temperature": 0.0}},
            timeout=120
        )
        return r.json().get("response", "").strip()
    except Exception:
        return ""


# ═══════════════════════════════════════════════════════════════════════════════
# QUERY PARSING
# ═══════════════════════════════════════════════════════════════════════════════

def extract_query_skills(question: str) -> list:
    try:
        from web.utils import SKILL_TAXONOMY
        q = question.lower()
        found = []
        for skill, patterns in SKILL_TAXONOMY.items():
            for pat in patterns:
                if re.search(pat, q):
                    found.append(skill)
                    break
        return found
    except Exception:
        return []


def extract_query_years(question: str) -> float:
    q = question.lower()
    for pat in [r'(\d+)\+?\s*years?\s+(?:of\s+)?experience',
                r'minimum\s+(\d+)\+?\s*years?',
                r'at\s+least\s+(\d+)\+?\s*years?',
                r'(\d+)\+?\s*yrs?']:
        m = re.search(pat, q)
        if m:
            return float(m.group(1))
    return 0.0


def extract_name_from_query(question: str) -> str:
    q = question.lower().strip()

    # "skills/experience/profile of NAME"
    of_match = re.search(
        r'(?:skills|experience|profile|details|info|background|about)\s+of\s+(.+)', q)
    if of_match:
        name = of_match.group(1).replace("?", "").strip()
        if len(name) > 2:
            return name

    # Trigger phrases
    triggers = ["what about", "tell me about", "show me", "who is",
                "search for", "details of", "info on", "regarding",
                "find me", "look up", "get me", "fetch"]
    for t in triggers:
        if t in q:
            part = q.split(t)[-1].strip().replace("?", "").strip()
            if len(part) > 2:
                return part

    # Short query with no filter keywords = likely a name
    filter_words = ["python", "java", "sql", "network", "experience", "years",
                    "skills", "who", "has", "with", "give", "find", "show",
                    "list", "rank", "best", "top", "senior", "junior",
                    "developer", "engineer", "analyst", "manager"]
    words = q.split()
    if len(words) <= 5 and not any(w in q for w in filter_words):
        return q.strip()

    return ""


# ═══════════════════════════════════════════════════════════════════════════════
# EXPERIENCE DISPLAY
# ═══════════════════════════════════════════════════════════════════════════════

def _exp_display(exp_years: float) -> str:
    if exp_years == 0:
        return "No experience / Fresh graduate"
    months = int(round(exp_years * 12))
    if months < 12:
        return f"{months} month{'s' if months > 1 else ''}"
    elif months < 24:
        extra = months - 12
        return f"1 year{f' {extra} months' if extra >= 3 else ''}"
    else:
        years  = months // 12
        remain = months % 12
        return f"{years} years{f' {remain} months' if remain >= 3 else ''}"


# ═══════════════════════════════════════════════════════════════════════════════
# DATA RETRIEVAL
# ═══════════════════════════════════════════════════════════════════════════════

def get_all_candidates() -> list:
    try:
        from retrieval.retriever import get_all_resumes
        return get_all_resumes()
    except Exception:
        return search_resumes("engineer developer analyst", n_results=50)


def _get_full_text(filename: str, fallback_text: str) -> str:
    """Read full CV from disk. Falls back to ChromaDB text."""
    try:
        from web.utils import extract_text_from_path
        for folder in CV_FOLDERS:
            fpath = os.path.join(folder, filename)
            if os.path.exists(fpath):
                text = extract_text_from_path(fpath)
                if text:
                    return text
    except Exception:
        pass
    return fallback_text


# ═══════════════════════════════════════════════════════════════════════════════
# CV ANALYSIS
# ═══════════════════════════════════════════════════════════════════════════════

def analyze_cv_details(cv_text: str, filename: str,
                       query_skills: list = [], min_years: float = 0) -> dict:
    full_text = _get_full_text(filename, cv_text)

    try:
        from web.utils import (extract_skills, extract_experience_years,
                               extract_education_level, extract_candidate_name)
        skills_all = extract_skills(full_text)
        exp_years  = extract_experience_years(full_text)
        edu        = extract_education_level(full_text)
        name       = extract_candidate_name(full_text, filename)
    except Exception:
        skills_all, exp_years, edu, name = [], 0.0, "unknown", filename

    if query_skills:
        matched     = [s for s in query_skills if s in skills_all]
        missing     = [s for s in query_skills if s not in skills_all]
        skill_score = int((len(matched) / len(query_skills)) * 50) if query_skills else 0
    else:
        matched     = skills_all[:8]
        missing     = []
        skill_score = min(50, len(skills_all) * 6)

    if min_years > 0:
        exp_score = (40 if exp_years >= min_years
                     else int((exp_years / min_years) * 40) if exp_years > 0 else 0)
    else:
        exp_score = min(40, int(exp_years * 6))

    edu_score = {"phd": 10, "masters": 8, "bachelors": 5}.get(edu, 0)
    score     = min(100, skill_score + exp_score + edu_score)
    rec       = "Hire" if score >= 72 else "Consider" if score >= 50 else "Reject"
    exp_str   = _exp_display(exp_years)

    strengths, weaknesses = [], []
    if exp_years > 0:
        strengths.append(f"Has {exp_str} of experience")
    else:
        strengths.append("Fresh graduate / No work experience")
    if matched:
        strengths.append(f"Knows {', '.join(matched[:5])}")
    if not strengths:
        strengths.append("Profile reviewed")
    if missing:
        weaknesses.append(f"Missing skills: {', '.join(missing[:5])}")
    if min_years > 0 and exp_years < min_years:
        weaknesses.append(f"Only {exp_str} vs {min_years:.0f} years required")
    if not weaknesses:
        weaknesses.append("No significant gaps identified")

    return {
        "filename":           filename,
        "name":               name,
        "score":              score,
        "recommendation":     rec,
        "experience_years":   exp_years,
        "experience_display": exp_str,
        "education_level":    edu,
        "skills_matched":     matched,
        "skills_missing":     missing,
        "strengths":          strengths,
        "weaknesses":         weaknesses,
        "reasoning":          (f"{name} has {exp_str} of experience "
                               f"with skills in {', '.join(skills_all[:5]) or 'various areas'}."),
    }


# ═══════════════════════════════════════════════════════════════════════════════
# FILTERING & RANKING
# ═══════════════════════════════════════════════════════════════════════════════

def filter_and_rank(all_cvs: list, query_skills: list, min_years: float,
                    name_filter: str = "", n: int = 5) -> list:
    results = []

    for cv in all_cvs:
        fname = cv["filename"].lower()
        text  = cv["text"].lower()

        if name_filter:
            name_words  = [w for w in name_filter.lower().split() if len(w) > 2]
            search_area = fname + " " + text[:2000]
            matches     = sum(1 for w in name_words if w in search_area)
            min_matches = 1 if len(name_words) >= 3 else (2 if len(name_words) == 2 else 1)
            if matches < min_matches:
                continue
            match_score = matches
        else:
            match_score = 0

        details = analyze_cv_details(cv["text"], cv["filename"], query_skills, min_years)

        if query_skills and not name_filter:
            if (not details["skills_matched"] and
                    details["experience_years"] < max(min_years, 1)):
                continue

        if min_years > 0 and not name_filter:
            if details["experience_years"] < min_years * 0.5:
                continue

        results.append((details, cv["text"], match_score))

    if name_filter:
        results.sort(key=lambda x: x[2], reverse=True)
    else:
        results.sort(key=lambda x: x[0]["score"], reverse=True)

    return [(d, t) for d, t, _ in results[:n]]


# ═══════════════════════════════════════════════════════════════════════════════
# PROMPT BUILDING
# ═══════════════════════════════════════════════════════════════════════════════

def build_prompt(question: str, cv_contexts: list, history: list,
                 name_filter: str = "") -> str:
    """
    Build a clean, structured prompt.
    Only sends name/experience/skills — NOT raw CV text (avoids hallucination).
    """
    context_block = ""
    for i, (details, _) in enumerate(cv_contexts[:5]):
        context_block += (
            f"CANDIDATE {i+1}:\n"
            f"  Name: {details['name']}\n"
            f"  File: {details['filename']}\n"
            f"  Experience: {details['experience_display']}\n"
            f"  Skills: {', '.join(details['skills_matched'] or ['not detected'])}\n"
            f"  Education: {details['education_level'].title()}\n\n"
        )

    history_block = ""
    for msg in history[-3:]:
        role = "HR" if msg["role"] == "user" else "Assistant"
        history_block += f"{role}: {msg['content'][:150]}\n"

    if name_filter:
        instruction = (
            f"Find the candidate named '{name_filter}' from the list above and describe them in English.\n"
            f"IMPORTANT: Only use the names exactly as listed above. Do NOT invent names.\n"
            f"If '{name_filter}' is not in the list, respond: "
            f"'I could not find {name_filter} in the database.'"
        )
    else:
        instruction = f"Answer this HR question in English using only the candidates listed: {question}"

    return f"""INSTRUCTIONS: Respond in English only. Use ONLY the candidates listed below. Do NOT invent names or details.

CANDIDATES IN DATABASE:
{context_block}
{f'PREVIOUS CONVERSATION:{chr(10)}{history_block}' if history_block else ''}
{instruction}

ANSWER:"""


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN ENTRY POINT
# ═══════════════════════════════════════════════════════════════════════════════

def stream_hr_answer(question: str, history: list = [], n_results: int = 5):
    query_skills = extract_query_skills(question)
    min_years    = extract_query_years(question)
    name_filter  = extract_name_from_query(question)

    all_cvs = get_all_candidates()

    if all_cvs:
        effective_skills = query_skills if not name_filter else []
        effective_years  = min_years    if not name_filter else 0.0

        ranked      = filter_and_rank(all_cvs, effective_skills, effective_years,
                                      name_filter, n=n_results)
        candidates  = [d for d, _ in ranked]
        cv_contexts = ranked

        yield ("[META]", {
            "cvs_checked": [d["filename"] for d, _ in ranked],
            "candidates":  candidates
        })
        user_prompt = build_prompt(question, cv_contexts, history, name_filter)
    else:
        yield ("[META]", {"cvs_checked": [], "candidates": []})
        user_prompt = question

    answer = _call_llm(SYSTEM_MSG, user_prompt)
    if not answer:
        answer = "No response received. Please check Ollama or Groq API key."
    yield (answer, None)