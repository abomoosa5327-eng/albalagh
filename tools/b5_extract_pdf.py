#!/usr/bin/env python3
"""الكتاب الخامس — استخراج لغة من PDF باستخدام فهرس الملف نفسه (سطور منقّطة) لتحديد الفصول."""
import re, sys, json

def lines_of(path): return open(path, encoding='utf-8', errors='ignore').read().split('\n')

TOC = re.compile(r'^\s*(.+?)\s*\.{3,}\s*(\d{1,3})\s*$')

def parse_toc(ls):
    toc = []
    for i, l in enumerate(ls):
        m = TOC.match(l.strip())
        if m:
            toc.append((i, m.group(1).strip(), int(m.group(2))))
    return toc

def top_level(toc):
    """فصول المستوى الأول: لكل رقم ١..٦ نأخذ أول ظهور في الكتاب (أصغر صفحة)، + عنوان المقدمة"""
    by_num = {}
    intro = None
    for i, t, p in toc:
        s = t.strip()
        m = re.match(r'^(\d{1,2})\s*[-.)]\s*\S', s)
        if m:
            n = int(m.group(1))
            if 1 <= n <= 6 and (n not in by_num or p < by_num[n][2]):
                by_num[n] = (i, s, p)
        elif intro is None and re.match(r'^(introducci|introduction|intro\b|presentaci|pr[eé]ambule|proleg|مقدم)', s, re.I) and len(s) < 60:
            intro = (i, s, p)
    out = []
    if intro: out.append(intro)
    for n in sorted(by_num): out.append(by_num[n])
    out.sort(key=lambda x: x[2])
    return out

def paras(text):
    out = []
    for block in re.split(r'\n\s*\n', text):
        b = ' '.join(x.strip() for x in block.split('\n') if x.strip())
        b = re.sub(r'\s+', ' ', b).strip()
        if len(b) > 25: out.append(b)
    return out

def main(lang, txt):
    ls = lines_of(txt)
    toc = parse_toc(ls)
    print(f'{lang}: TOC entries={len(toc)}')
    top = top_level(toc)
    for _, t, p in top: print(f'   p{p:>3} | {t[:70]}')
    if len(top) < 5:
        print('  !! TOC too thin'); return None
    # جسم الكتاب = قبل أول سطر في الفهرس
    body_end = min(i for i, _, _ in toc)
    body = ls[:body_end]
    # ابحث عن أول ظهور لكل عنوان في الجسم
    marks = []
    cursor = 0
    for _, title, page in top:
        key = re.sub(r'\s+', ' ', title)[:45]
        found = None
        for i in range(cursor, len(body)):
            cand = re.sub(r'\s+', ' ', body[i].strip())
            if cand.startswith(key[:35]) and len(cand) < 200:
                found = i; break
        if found is not None:
            marks.append((found, title)); cursor = found + 1
    print(f'  located {len(marks)} of {len(top)} headings in body')
    parts = []
    # مقدمة = من أول فقرة طويلة لحد أول عنوان
    if marks:
        head_txt = '\n'.join(body[:marks[0][0]])
        ps = paras(head_txt)
        while ps and len(ps[0]) < 120: ps.pop(0)
        if ps: parts.append({'title': 'Intro', 'blocks': ps})
    for idx, (pos, title) in enumerate(marks):
        end = marks[idx+1][0] if idx+1 < len(marks) else len(body)
        ps = paras('\n'.join(body[pos:end]))
        if ps: parts.append({'title': re.sub(r'\s+',' ',title)[:90], 'blocks': ps[1:] if len(ps)>1 else ps})
    return parts

if __name__ == '__main__':
    lang, txt = sys.argv[1], sys.argv[2]
    parts = main(lang, txt)
    if parts:
        print(f'  parts={len(parts)} blocks={sum(len(p["blocks"]) for p in parts)} chars={sum(len(b) for p in parts for b in p["blocks"])}')
        json.dump(parts, open(f'/tmp/b5_{lang}_parts.json','w',encoding='utf-8'), ensure_ascii=False, indent=1)
