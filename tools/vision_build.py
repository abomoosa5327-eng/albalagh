#!/usr/bin/env python3
"""يبني أجزاء لغة من PDF: الرؤية تحدد الفصول، والنص من OCR/طبقة النص."""
import json, re, sys, os, importlib.util
HERE=os.path.dirname(os.path.abspath(__file__))
def load(n,p):
    s=importlib.util.spec_from_file_location(n, os.path.join(HERE,p)); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
v=load('v','vision_parts.py'); o=load('o','ocr_toc_book.py'); acc=load('acc','acceptance.py')

PAIRS={')':'(',']':'[','\uFD3E':'\uFD3F'}; OPEN=set(PAIRS.values()); CLOSE=set(PAIRS)
def sanitize(t):
    out=[]; st=[]
    for ch in t:
        if ch in OPEN: st.append((ch,len(out))); out.append(ch)
        elif ch in CLOSE:
            if st and st[-1][0]==PAIRS[ch]: st.pop(); out.append(ch)
        else: out.append(ch)
    if st:
        drop={i for _,i in st}; out=[c for i,c in enumerate(out) if i not in drop]
    return ''.join(out)
def norm_sp(t):
    t=re.sub(r'[\u00a0\u2000-\u200a\t]',' ',t); return re.sub(r'\s{2,}',' ',t).strip()
def key(t): return re.sub(r'[^\w]+','',t).lower()

def vision_chapters(pdf, want):
    import pymupdf
    doc=pymupdf.open(pdf); n=doc.page_count
    imgs=v.page_images(pdf,1,n,dpi=100)
    prompt=('These are all pages of a book PDF numbered 1..%d. Identify where each of the %d main chapters starts. '
            'Reply JSON only: {"chapters":[{"title":"...","page":N}]}'%(n,want))
    txt=v.ask(imgs,prompt)
    m=re.search(r'\{.*\}',txt,re.S)
    return json.loads(m.group(0))['chapters']

def build(pdf, tess_lang, want, ar_titles, cache):
    ch=vision_chapters(pdf, want)
    pages=o.ocr_all(pdf, tess_lang, cache)
    paras=[]
    for pno in range(len(pages)):
        for para in re.split(r'\n\s*\n', pages[pno]):
            c=norm_sp(re.sub(r'\s+',' ',para))
            if len(c)>=40: paras.append((pno+1,c))
    starts=[]
    for i,c in enumerate(ch):
        k=key(c['title'])[:18]
        idx=None; used=starts[-1] if starts else -1
        for j,(pno,t) in enumerate(paras):
            if j<=used: continue
            if pno < c['page']: continue
            if pno == c['page'] and k and k in key(t): idx=j; break
            if pno == c['page'] and k and j>used and i>0 and not any(key(x['title'])[:18] in key(t) for x in ch[:i]):
                continue
            if pno > c['page']: idx=j; break
        if idx is None:
            for j,(pno,t) in enumerate(paras):
                if j>used and pno>=c['page']: idx=j; break
        if idx is None: idx = used+1 if used+1 < len(paras) else None
        starts.append(idx)
    starts=[s for s in starts]
    parts=[]
    for i,s in enumerate(starts):
        e=len(paras)
        for j in range(i+1,len(starts)):
            if starts[j] is not None and starts[j] > (s if s is not None else -1): e=starts[j]; break
        blocks=[{'text':t} for pno,t in paras[s:e]] if s is not None else []
        blocks=[b for b in blocks if acc.unbalanced(b['text'])==False or True]
        # دمج/تنظيف
        merged=[]; k2=0
        while k2 < len(blocks):
            t=blocks[k2]['text']; m2=0
            while acc.unbalanced(t) and k2+1 < len(blocks) and m2<3:
                k2+=1; m2+=1; t=t+' '+blocks[k2]['text']
            merged.append({'text':t}); k2+=1
        for b in merged:
            if acc.unbalanced(b['text']): b['text']=sanitize(b['text'])
            b['text']=norm_sp(b['text'])
        parts.append({'title':ar_titles[i] if i<len(ar_titles) else ch[i]['title'],'blocks':merged})
    return parts, ch
