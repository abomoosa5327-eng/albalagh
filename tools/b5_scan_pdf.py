#!/usr/bin/env python3
"""مسح سريع لكل لغات الكتاب الخامس: عدد الصفحات، الفقرات، والفصول المكتشفة من بدايات الصفحات."""
import re, sys, glob, os, json

def scan(path):
    txt = open(path, encoding='utf-8', errors='ignore').read()
    pages = txt.split('\f')
    heads = []
    for i, p in enumerate(pages):
        ls = [x.strip() for x in p.split('\n') if x.strip()]
        if not ls: continue
        h = ls[0]
        if re.match(r'^\d{1,2}\s*[-.)]\s*\S', h) and len(h) < 110:
            heads.append((i+1, h[:70]))
    paras = [b for b in re.split(r'\n\s*\n', txt) if len(b.strip()) > 120]
    return {'pages': len(pages), 'paras': len(paras), 'chars': len(txt), 'heads': heads}

if __name__ == '__main__':
    out = {}
    for f in sorted(glob.glob('/tmp/b5_*.txt')):
        lang = os.path.basename(f)[3:-4]
        if lang in ('es',) and False: pass
        r = scan(f); out[lang] = r
        print(f"{lang:4s} pages={r['pages']:3d} paras={r['paras']:4d} chars={r['chars']:6d} pageHeads={len(r['heads'])}")
        for p, h in r['heads'][:8]:
            print(f'      p{p:3d} {h}')
    json.dump(out, open('tools/b5_scan.json','w',encoding='utf-8'), ensure_ascii=False, indent=1)
