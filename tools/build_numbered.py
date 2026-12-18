#!/usr/bin/env python3
"""يبني لغة كتاب «الإسلام نبذة موجزة» من نص PDF مرقّم: 45 نقطة ← 5 أقسام × 9 نقاط."""
import json, re, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import pdf_numbered as PN

LABEL = {'or': 'ଭାଗ {n}', 'th': 'ส่วนที่ {n}', 'bas': 'Atala {n}', 'sl': 'Del {n}', 'da': 'Del {n}'}

def build(txt_path, lang, title, want=45, per=9):
    items = PN.extract(txt_path)
    d = {n: b for n, b in items}
    missing = [i for i in range(1, want + 1) if i not in d]
    if missing: return None, f'missing points {missing}'
    parts = []
    for p in range(0, want, per):
        blocks = [{'text': f'{n}. {d[n]}'} for n in range(p + 1, p + per + 1)]
        parts.append({'title': LABEL[lang].format(n=p // per + 1), 'blocks': blocks})
    return parts, f'{len(items)} items'

if __name__ == '__main__':
    txt, lang, title = sys.argv[1], sys.argv[2], sys.argv[3]
    parts, msg = build(txt, lang, title)
    print(lang, msg)
    if parts:
        json.dump(parts, open(f'/tmp/parts_{lang}.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(' parts', len(parts), 'blocks', [len(p['blocks']) for p in parts])
