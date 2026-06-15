with open('D:/ai-recruitment-system/web/utils.py', 'r', encoding='utf-8') as f:
    content = f.read()

old_fn = '''def _ollama_available() -> bool:'''

# Find start and end of the whole skill extraction block
start = content.find('# ── Skill extraction cache')
if start == -1:
    start = content.find('_skills_cache: dict = {}')
if start == -1:
    start = content.find('def _ollama_available')

end = content.find('\ndef detect_role', start)

if start == -1 or end == -1:
    print(f'NOT FOUND: start={start}, end={end}')
    # Show what we have
    idx = content.find('def extract_skills')
    print(repr(content[idx:idx+100]))
else:
    new_block = '''# ── Skill extraction (Groq API — fast cloud LLM) ─────────────────────────────
_skills_cache: dict = {}
GROQ_API_KEY = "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"  # ← paste your Groq API key here
GROQ_MODEL   = "llama3-8b-8192"  # fast and accurate
GROQ_URL     = os.getenv("GROK_API_KEY")


def _groq_available() -> bool:
    return bool(GROQ_API_KEY)


def _extract_skills_groq(text: str) -> list:
    """Use Groq API to extract skills dynamically. Cached per CV."""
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
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": GROQ_MODEL,
                "messages": [
                    {"role": "system", "content": prompt},
                    {"role": "user", "content": f"CV TEXT:\\n{text[:2000]}"}
                ],
                "temperature": 0.0,
                "max_tokens": 300
            },
            timeout=15
        )
        raw = response.json()["choices"][0]["message"]["content"].strip()
        match = re.search(r\'\\[.*?\\]\', raw, re.DOTALL)
        if match:
            skills = _json.loads(match.group())
            result = list(dict.fromkeys(
                str(s).lower().strip() for s in skills
                if 2 <= len(str(s)) <= 50
            ))
            _skills_cache[key] = result
            return result
    except Exception as e:
        logger.warning(f"Groq skill extraction failed: {e}")
    return []


def _extract_skills_taxonomy(text: str) -> list:
    """Fallback: keyword matching using SKILL_TAXONOMY."""
    tl = text.lower()
    found = []
    for skill, patterns in SKILL_TAXONOMY.items():
        for pat in patterns:
            if re.search(pat, tl):
                found.append(skill)
                break
    return list(dict.fromkeys(found))


def extract_skills(text: str) -> list:
    """
    Extract skills from CV text.
    - Groq API key set: uses LLaMA3 via Groq (fast, catches any skill, cached)
    - No API key: falls back to SKILL_TAXONOMY matching
    """
    if _groq_available():
        skills = _extract_skills_groq(text)
        if skills:
            return skills
    return _extract_skills_taxonomy(text)

'''
    content = content[:start] + new_block + content[end:]
    with open('D:/ai-recruitment-system/web/utils.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print('SUCCESS - Groq skill extraction added')
