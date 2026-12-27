"""Repair Django tags that an editor or copy-paste has damaged.

Run from the folder with manage.py:  python fix_tags.py
Joins {% %} and {{ }} tags split over lines and, in if/elif tags,
puts spaces around == != <= >= and removes spaces around | filters.
"""
import re
from pathlib import Path

TAG = re.compile(r'\{%.*?%\}|\{\{.*?\}\}', re.DOTALL)


def repair(match):
    tag = re.sub(r'\s*\n\s*', ' ', match.group(0))
    if re.match(r'\{%-?\s*(if|elif)\s', tag):
        tag = re.sub(r'\s*(==|!=|<=|>=)\s*', r' \1 ', tag)
        tag = re.sub(r'\s*\|\s*', '|', tag)
        tag = re.sub(r'(\|\w+)\s*:\s*', r'\1:', tag)
    return tag


fixed = 0
for path in (Path(__file__).parent / 'templates').rglob('*.html'):
    text = path.read_text(encoding='utf-8')
    new = TAG.sub(repair, text)
    if new != text:
        path.write_text(new, encoding='utf-8')
        print('Fixed', path)
        fixed += 1
print(f'Done. {fixed} file(s) changed.')