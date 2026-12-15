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
    prompt=('These are pages %d..%d of a book PDF. The book body has exactly %d main chapters in total. '
            'Ignore front matter and back matter: cover, dedication, table of contents, foreword, introduction, '
            'publisher/contact pages. Identify where each chapter starts within THESE pages only. '
            'Reply JSON only: {"chapters":[{"title":"...","page":N}]}')
    chunks=[]
    if n<=18:
        chunks=[(1,n)]
    else:
        mid=n//2
        chunks=[(1,mid),(mid+1,n)]
    out=[]
    for a,b in chunks:
        imgs=v.page_images(pdf,a,b,dpi=80)
        txt=v.ask(imgs, prompt%(a,b,want))
        m=re.search(r'\{.*\}',txt,re.S)
        if not m: continue
        try:
            out += json.loads(m.group(0))['chapters']
        except Exception:
            continue
    return out

def build(pdf, tess_lang, want, ar_titles, cache):
    chf=cache+'_ch.json'
    if os.path.exists(chf): ch=json.load(open(chf,encoding='utf-8'))
    else:
        ch=vision_chapters(pdf, want); json.dump(ch,open(chf,'w',encoding='utf-8'),ensure_ascii=False)
    pages=o.ocr_all(pdf, tess_lang, cache)
    paras=[]
    for pno in range(len(pages)):
        for para in re.split(r'\n\s*\n', pages[pno]):
            c=norm_sp(re.sub(r'\s+',' ',para))
            if len(c)>=40: paras.append((pno+1,c))
    starts=[]
    last=-1
    for c in ch:
        idx=None
        k=key(c['title'])[:18]
        for j,(pno,t) in enumerate(paras):
            if j<=last or pno<c['page']: continue
            if pno==c['page'] and k and k in key(t): idx=j; break
            if pno>c['page']: idx=j; break
        if idx is None:
            for j,(pno,t) in enumerate(paras):
                if j>last and pno>=c['page']: idx=j; break
        if idx is None: idx = last+1 if last+1<len(paras) else None
        starts.append(idx); last = idx if idx is not None else last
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
