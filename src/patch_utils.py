"""
Run this once to patch web/utils.py to use dynamic skill extraction.
"""

with open('D:/ai-recruitment-system/web/utils.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Add import at top
old_import = 'import re\nimport io'
new_import = '''import re
import io
# Dynamic skill extractor — tries Ollama first, falls back to taxonomy
try:
    import sys
    sys.path.insert(0, 'D:/ai-recruitment-system/src')
    from skill_extractor import (
        extract_skills_with_ollama,
        extract_skills_from_jd,
        match_skills,
        check_ollama_available,
        _fallback_extract,
    )
    DYNAMIC_SKILLS = True
except ImportError:
    DYNAMIC_SKILLS = False'''

if old_import in content:
    content = content.replace(old_import, new_import, 1)
    print('Added import')

# Replace extract_skills function
old_fn = '''def extract_skills(text: str) -> list:
    """Extract skills found in CV text using SKILL_TAXONOMY."""
    tl = text.lower()
    found = []
    for skill, patterns in SKILL_TAXONOMY.items():
        for pat in patterns:
            if re.search(pat, tl):
                found.append(skill)
                break
    return list(dict.fromkeys(found))  # preserve order, deduplicate'''

new_fn = '''def extract_skills(text: str, use_llm: bool = True) -> list:
    """
    Extract skills from CV text.
    If Ollama is available: uses phi3 for dynamic extraction.
    Otherwise: falls back to SKILL_TAXONOMY keyword matching.
    """
    if use_llm and DYNAMIC_SKILLS and check_ollama_available():
        return extract_skills_with_ollama(text)
    # Fallback: taxonomy-based matching
    tl = text.lower()
    found = []
    for skill, patterns in SKILL_TAXONOMY.items():
        for pat in patterns:
            if re.search(pat, tl):
                found.append(skill)
                break
    return list(dict.fromkeys(found))'''

if old_fn in content:
    content = content.replace(old_fn, new_fn)
    print('Replaced extract_skills function')
else:
    print('extract_skills function not found - may need manual update')

with open('D:/ai-recruitment-system/web/utils.py', 'w', encoding='utf-8') as f:
    f.write(content)
print('DONE')
