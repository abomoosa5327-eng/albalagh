#!/usr/bin/env python3
"""يقطّع الكتاب الخامس بلغة على فصوله باستخدام عناوين الفهرس المطبوعة جوه الـPDF."""
import re, json, sys, os

LEAD = re.compile(r'^(.*?)[\s.]{3,}\s*(\d{1,3})\s*$')

def toc_entries(lines):
    ents = []
    for i, l in enumerate(lines):
        m = LEAD.match(l.strip())
        if not m: continue
        title = re.sub(r'\s+', ' ', m.group(1)).strip(' .')
        if len(title) < 4: continue
        ents.append((i, title, int(m.group(2))))
    return ents

def find_heading(lines, title, start):
    key = re.sub(r'\s+', ' ', title).strip()
    k = key[:60]
    for i in range(start, len(lines)):
        t = re.sub(r'\s+', ' ', lines[i]).strip()
        if t.startswith(k) and len(t) < len(k) + 40:
            return i
    # مطابقة مرنة: أول ٣٠ حرف
    k2 = key[:30]
    for i in range(start, len(lines)):
        t = re.sub(r'\s+', ' ', lines[i]).strip()
        if t.startswith(k2):
            return i
    return None

def build(txt_path):
    lines = open(txt_path, encoding='utf-8', errors='ignore').read().split('\n')
    ents = toc_entries(lines)
    if not ents: return None, 'no-toc'
    # خذ آخر كتلة فهرس متتابعة
    toc_end = ents[-1][0]
    chaps = []
    for idx, title, page in ents:
        m = re.match(r'^\s*(\d{1,2})\s*[-.)]\s*(.+)$', title)
        if m and 1 <= int(m.group(1)) <= 6:
            chaps.append((int(m.group(1)), title))
    seen = {}
    for n, t in chaps:
        if n not in seen: seen[n] = t
    if len(seen) < 5: return None, f'chapters-found-{len(seen)}'
    starts = {}
    for n in sorted(seen):
        pos = find_heading(lines, seen[n], toc_end)
        if pos is not None: starts[n] = pos
    return {'entries': len(ents), 'chapters': seen, 'starts': starts}, 'ok'

if __name__ == '__main__':
    for lang in sys.argv[1:]:
        p = f'/tmp/b5_{lang}_c.txt'
        if not os.path.exists(p): print(lang, 'no-text'); continue
        res, how = build(p)
        if res is None: print(f'{lang}: {how}'); continue
        print(f'{lang}: toc entries {res["entries"]} chapters {list(res["chapters"])} starts {res["starts"]}')
