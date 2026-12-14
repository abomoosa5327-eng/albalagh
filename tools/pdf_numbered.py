#!/usr/bin/env python3
"""يستخرج نقاط كتاب «الإسلام نبذة موجزة» (٤٥ نقطة) من نص PDF لأي لغة."""
import re, sys, json

PATTERNS = [r'(?m)^\s*(\d{1,2})\.\s', r'(?m)^\s*(\d{1,2})\s*-\s', r'(?m)^\s*(\d{1,2})\)\s']
BIDI = re.compile('[\u202a-\u202e\u2066-\u2069\u200e\u200f\u061c\u200b-\u200d\ufeff\ue000-\uf8ff]')
PROMO = re.compile(r'(islamhouse|twitter|facebook|instagram|youtube|www\.|https?://|©|all right|حقوق محفوظة|'
                   r'komité|committee|committee|اللجنة|هيئة)', re.I)

def clean(t):
    t = BIDI.sub('', t)
    t = re.sub(r'\(\s*\d{1,3}\s*\)', '', t)
    t = re.sub(r'\s+', ' ', t)
    t = re.sub(r'\s+([.،؛:؟!])', r'\1', t)
    return t.strip()

def extract(path):
    raw = open(path, encoding='utf-8', errors='ignore').read()
    best, bestn = None, 0
    for p in PATTERNS:
        n = len(re.findall(p, raw))
        if n > bestn: best, bestn = p, n
    if not best: return []
    ms = list(re.finditer(best, raw))
    items = []
    for i, m in enumerate(ms):
        s = m.end(); e = ms[i+1].start() if i+1 < len(ms) else len(raw)
        body = clean(raw[s:e])
        num = int(m.group(1))
        if not body: continue
        if PROMO.search(body) and len(body) < 300: continue
        items.append((num, body))
    # إزالة التكرار: نفس الرقم مرة تانية (فهرس/ترويسة) نأخذ الأطول
    seen = {}
    for num, body in items:
        if num in seen:
            if len(body) > len(seen[num]): seen[num] = body
        else: seen[num] = body
    out = []
    expected = 1
    for num in sorted(seen):
        if num != expected and num > expected:
            pass
        out.append((num, seen[num]))
        expected = num + 1
    return out

if __name__ == '__main__':
    items = extract(sys.argv[1])
    print(f'{sys.argv[1]}: {len(items)} items, chars {sum(len(b) for _,b in items)}')
    for n, b in items[:3]: print(f'  {n}: {b[:80]}')
    for n, b in items[-2:]: print(f'  {n}: {b[:80]}')
