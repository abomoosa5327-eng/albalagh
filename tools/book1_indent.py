#!/usr/bin/env python3
"""تقسيم فقرات من طبقة نص الـPDF عن طريق بداية الفقرة البارزة (indent)."""
import pymupdf, re, sys, json, statistics
AR=re.compile('[\u0600-\u06FF]')
JUNK=re.compile(r'(byenah\.com|islamhouse|https?://|^\*+$|^\d{1,3}$|v\d+\.\d+|Komit|Committee|^\W{0,3}$)',re.I)
def paras(pdf, indent_thresh=None, minlen=100):
    doc=pymupdf.open(pdf); out=[]; cur=[]
    all_x=[]
    for pg in doc:
        for b in pg.get_text('dict')['blocks']:
            for ln in b.get('lines',[]):
                t=''.join(s['text'] for s in ln['spans']).strip()
                if t and not JUNK.search(t): all_x.append(ln['bbox'][0])
    if not all_x: return []
    left=statistics.mode([round(x) for x in all_x]) if all_x else 40
    th=indent_thresh if indent_thresh is not None else left+8
    for pi,pg in enumerate(doc):
        H=pg.rect.height
        lines=[]
        for b in pg.get_text('dict')['blocks']:
            for ln in b.get('lines',[]):
                t=''.join(s['text'] for s in ln['spans']).strip()
                if not t: continue
                y0=ln['bbox'][1]; y1=ln['bbox'][3]
                if y0<H*0.05 or y1>H*0.95: continue
                if JUNK.search(t): continue
                ar=len(AR.findall(t))/max(1,len(t))
                if ar>0.3: continue
                lines.append((y0,ln['bbox'][0],re.sub(r'\s+',' ',t)))
        lines.sort()
        for y0,x0,t in lines:
            if x0>=th and cur: out.append(' '.join(cur)); cur=[]
            cur.append(t)
    if cur: out.append(' '.join(cur))
    return [re.sub(r'\s+',' ',p).strip() for p in out if len(' '.join(p))>minlen]
if __name__=='__main__':
    ARS=[334,110,449,278,296,262,231,210]
    for lang in sys.argv[1:]:
        ps=paras(f'/tmp/pdfbook/islam-din-rusul-allah/{lang}.pdf')
        if len(ps)==8:
            ln=[len(x) for x in ps]; n=[x/sum(ln) for x in ln]; a=[x/sum(ARS) for x in ARS]
            dev=max(abs(x-y) for x,y in zip(n,a))
            print(f'{lang:4s} n=8 dev={dev:.3f} lens={ln}')
        else:
            print(f'{lang:4s} n={len(ps)} lens={[len(x) for x in ps]}')
