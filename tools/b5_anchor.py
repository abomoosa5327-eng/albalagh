#!/usr/bin/env python3
"""تقطيع الكتاب الخامس بلغة معيّنة على ٦ أجزاء بمراسي الآيات العربية المضمّنة في نص الترجمة."""
import json, re, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import bn_align as A

def paras(text):
    out=[]
    for b in re.split(r'\n\s*\n', text):
        s=' '.join(x.strip() for x in b.split('\n') if x.strip())
        s=re.sub(r'\s+',' ',s).strip()
        if len(s)>=40: out.append(s)
    return out

def build(ar_parts, txt_path, drop_intro=True):
    txt=open(txt_path,encoding='utf-8',errors='ignore').read()
    blocks=paras(txt)
    runs=[set(A.runs(b)) for b in blocks]
    flat={}
    for i,rs in enumerate(runs):
        for r in rs: flat.setdefault(r,i)
    bounds=[]
    for part in ar_parts:
        idx=None
        for b in part['blocks']:
            for r in A.runs(b['text']):
                if r in flat: idx=flat[r]; break
            if idx is not None: break
        bounds.append(idx)
    return blocks, bounds

if __name__=='__main__':
    ar=json.load(open('books/din-alislam.json',encoding='utf-8'))['locales']['ar']['parts']
    arch=[sum(len(b['text']) for b in p['blocks']) for p in ar]
    for lang in sys.argv[1:]:
        p=f'/tmp/b5_{lang}_c.txt'
        if not os.path.exists(p): print(lang,'no text'); continue
        blocks,bounds=build(ar,p)
        print(f'{lang}: blocks={len(blocks)} bounds={bounds}')
