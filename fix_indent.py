with open('D:/ai-recruitment-system/web/utils.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Fix line 274 (index 273) - change 3 spaces to 4 spaces
if lines[273] == '   edu_headers = [\n':
    lines[273] = '    edu_headers = [\n'
    with open('D:/ai-recruitment-system/web/utils.py', 'w', encoding='utf-8') as f:
        f.writelines(lines)
    print('SUCCESS - fixed indentation')
else:
    print('NOT FOUND:', repr(lines[273]))