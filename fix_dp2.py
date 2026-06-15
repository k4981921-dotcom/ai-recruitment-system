with open('D:/ai-recruitment-system/web/utils.py', 'r', encoding='utf-8') as f:
    content = f.read()

old = '''    # Pattern 3: Plain year ranges "2019 - 2023"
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
            pass'''

new = '''    # Pattern 3: Plain year ranges - ONLY if no month-year ranges found
    # This avoids picking up education dates like "2014-2018"
    if not date_hits:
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
                pass'''

if old in content:
    content = content.replace(old, new)
    with open('D:/ai-recruitment-system/web/utils.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print('SUCCESS')
else:
    idx = content.find('Pattern 3')
    print('NOT FOUND, showing context:')
    print(repr(content[idx:idx+400]))
