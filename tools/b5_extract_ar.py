#!/usr/bin/env python3
"""الكتاب الخامس 24628 — استخراج النسخة العربية من صفحة byenah (نص الويب)."""
import re, html, json, sys

SRC = sys.argv[1] if len(sys.argv) > 1 else '/tmp/p_ar5b.html'
s = open(SRC, encoding='utf-8', errors='ignore').read()
s = re.sub(r'<(script|style)[\s\S]*?</\1>', ' ', s, flags=re.I)

start = s.find('id="t1"')
start = s.rfind('<h1', 0, start) if start > 0 else 0
end = s.find('مقترحات و ملاحظات')
if end < 0: end = s.find('برنامج بيان الإسلام')
body = s[start:end if end > 0 else len(s)]

def clean(t):
    t = re.sub(r'</(p|div|li|tr|h[1-6])>', '\n\n', t, flags=re.I)
    t = re.sub(r'<br\s*/?>', '\n', t)
    t = re.sub(r'<[^>]+>', '', t)
    t = html.unescape(t)
    t = re.sub('[\u200e\u200f\u202a-\u202e\u2066-\u2069\u200b-\u200d\ufeff\ufffd]', '', t)
    t = t.replace('\xa0', ' ')
    t = re.sub(r'[ \t]+', ' ', t)
    t = re.sub(r'\n[ \t]+', '\n', t)
    return t.strip()

STOP = re.compile(r'(مشاركة|مقترحات|برنامج بيان الإسلام|حقوق الطبع|bamarni@|اللك تروني)')
heads = list(re.finditer(r'<(h[1-4])[^>]*>([\s\S]*?)</\1>', body))
sections = []
for i, m in enumerate(heads):
    title = re.sub(r'\s+', ' ', clean(m.group(2))).strip()
    seg_end = heads[i+1].start() if i+1 < len(heads) else len(body)
    text = clean(body[m.end():seg_end])
    if STOP.search(title):
        continue
    sections.append({'level': m.group(1), 'title': title, 'text': text})

parts = []
for sec in sections:
    paras = [p.strip() for p in re.split(r'\n{2,}', sec['text']) if p.strip() and not STOP.search(p)]
    if sec['level'] in ('h1', 'h2'):
        if not paras and not sec['title']:
            continue
        parts.append({'title': sec['title'] or 'الجزء الأول', 'blocks': paras})
        continue
    # h3: عنوان فرعي جوه الجزء الحالي → بلوك عنوان + نصه
    if not parts:
        parts.append({'title': 'الجزء الأول', 'blocks': []})
    if sec['title']:
        parts[-1]['blocks'].append(sec['title'])
    parts[-1]['blocks'].extend(paras)

FRONT = re.compile(r'^(إعداد\s*/|راجعه|الشيخ\s*/|الطبعة|فهرسة|ردمك|حقوق)')
for p in parts:
    p['blocks'] = [b for b in p['blocks'] if not FRONT.match(b.strip())]
parts = [p for p in parts if p['blocks']]
print('sections:', len(sections), '| parts:', len(parts))
for p in parts:
    print(f"  - {p['title'][:70]} | blocks={len(p['blocks'])} chars={sum(len(b) for b in p['blocks'])}")
# تصحيحات ترقيم مسجّلة (أخطاء مطبعية في المصدر نفسه، مش تغيير نص)
FIXES = [
    ('لتضع\nأجنحتها لطالب العلم رضاً بما يصنع) (1).', 'لتضع\nأجنحتها لطالب العلم رضاً بما يصنع (1).'),
    ('(صحيح الجامع (5/302).', '(صحيح الجامع (5/302)).'),
]
log = []
for p in parts:
    for i, b in enumerate(p['blocks']):
        for a, c in FIXES:
            if a in b:
                p['blocks'][i] = b.replace(a, c)
                log.append({'part': p['title'], 'from': a[:40], 'to': c[:40]})
for p in parts:
    p['title'] = re.sub(r'\s+([:،؛.])', r'\1', p['title']).strip()
    p['blocks'] = [{'text': b} for b in p['blocks']]
if log:
    import os
    cl = 'tools/corrections_log.json'
    old = json.load(open(cl, encoding='utf-8')) if os.path.exists(cl) else []
    if isinstance(old, dict): old = old.get('corrections', [])
    old.extend([dict(x, book='din-alislam', kind='paren-typo') for x in log])
    json.dump(old, open(cl, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('punctuation fixes logged:', len(log))
json.dump({'slug': 'din-alislam', 'order': 5, 'defaultLang': 'ar',
           'locales': {'ar': {'title': 'دين الإسلام', 'parts': parts}}},
          open('books/din-alislam.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('written books/din-alislam.json')
