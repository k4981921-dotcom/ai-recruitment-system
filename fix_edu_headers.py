with open('D:/ai-recruitment-system/web/utils.py', 'r', encoding='utf-8') as f:
    content = f.read()

old = '''    edu_headers = [
        "education", "academic background", "qualifications",
        "academic qualifications", "certifications", "training",
        "courses", "academic", "strengths", "skills", "hobbies", "languages"
    ]'''

new = '''    edu_headers = [
        "education", "academic background", "qualifications",
        "academic qualifications", "certifications",
        "courses", "academic", "hobbies", "references"
    ]'''

if old in content:
    content = content.replace(old, new)
    with open('D:/ai-recruitment-system/web/utils.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print('SUCCESS')
else:
    # Try to find it
    idx = content.find('edu_headers = [')
    print('NOT FOUND, checking:', repr(content[idx:idx+200]))
