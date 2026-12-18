#!/usr/bin/env python3
"""فقرات من طبقة نص الـPDF: حدود الفقرة = كتلة بتبدأ بسطر بارز (indent)؛
الكتل غير البارزة بتكمل الفقرة اللي قبلها (استمرار صفحة)."""
import pymupdf, re, sys, json, statistics
AR=re.compile('[\u0600-\u06FF]')
JUNK=re.compile(r'(byenah|islamhouse|https?://|^\*+$|^\d{1,3}$|v\d+\.\d+|Komit|Committee|^\W{0,3}$|'
                r'اللَّجْنَة|العِلْمِيَّة|جمعية|خِدْمَةِ|الإِسْلاَمُ|بِسْمِ)',re.I)
def build(pdf, minlen=100):
    doc=pymupdf.open(pdf)
    xs=[]
    for pg in doc:
        for b in pg.get_text('dict')['blocks']:
            for ln in b.get('lines',[]):
                if ''.join(s['text'] for s in ln['spans']).strip(): xs.append(round(ln['bbox'][0],0))
    left=min(set(xs), key=lambda v:(xs.count(v)*-1, v)) if xs else 40
    th=left+8
    paras=[]; cur=''
    for pg in doc:
        H=pg.rect.height
        for b in pg.get_text('dict')['blocks']:
            lines=[]
            for ln in b.get('lines',[]):
                t=''.join(s['text'] for s in ln['spans']).strip()
                if not t: continue
                if ln['bbox'][1]<H*0.05 or ln['bbox'][3]>H*0.95: continue
                if JUNK.search(t): continue
                if len(AR.findall(t))/max(1,len(t))>0.3: continue
                lines.append((ln['bbox'][0],re.sub(r'\s+',' ',t)))
            if not lines: continue
            indented = lines[0][0] >= th
            txt=' '.join(t for _,t in lines)
            if indented and cur: paras.append(cur); cur=txt
            else: cur=(cur+' '+txt).strip() if cur else txt
    if cur: paras.append(cur)
    return [re.sub(r'\s+',' ',p).strip() for p in paras if len(p)>minlen]
if __name__=='__main__':
    ARS=[334,110,449,278,296,262,231,210]
    for lang in sys.argv[1:]:
        ps=build(f'/tmp/pdfbook/islam-din-rusul-allah/{lang}.pdf')
        if len(ps)==8:
            ln=[len(x) for x in ps]; n=[x/sum(ln) for x in ln]; a=[x/sum(ARS) for x in ARS]
            print(f'{lang:4s} n=8 dev={max(abs(x-y) for x,y in zip(n,a)):.3f} lens={ln}')
        else:
            print(f'{lang:4s} n={len(ps)} lens={[len(x) for x in ps]}')
        json.dump(ps,open(f'/tmp/bb_{lang}.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
