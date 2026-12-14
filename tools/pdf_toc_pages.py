#!/usr/bin/env python3
"""حدود الفصول من الفهرس المطبوع + إزاحة الترقيم: هندسة الصفحات + نص (أو OCR)."""
import pymupdf, re, sys, json, os, subprocess, importlib.util

HERE=os.path.dirname(os.path.abspath(__file__))
TESS='/tmp/tess'

def ensure_lang(code):
    os.makedirs(TESS, exist_ok=True)
    p=f'{TESS}/{code}.traineddata'
    if not os.path.exists(p) or os.path.getsize(p) < 100000:
        subprocess.run(['curl','-sL','-o',p,
          f'https://github.com/tesseract-ocr/tessdata_fast/raw/main/{code}.traineddata'], check=False)
    return os.path.exists(p) and os.path.getsize(p) > 100000

def page_text(doc, pno, ocr_lang=None):
    t = doc[pno].get_text('text')
    if len(t.strip()) > 80 or not ocr_lang: return t
    pix = doc[pno].get_pixmap(dpi=200); img=f'/tmp/_p{pno}.png'; pix.save(img)
    r = subprocess.run(['tesseract', img, 'stdout','--tessdata-dir',TESS,'-l',ocr_lang],
                       capture_output=True, text=True)
    try: os.remove(img)
    except OSError: pass
    return r.stdout

LEAD = re.compile(r'^(.*?)[\s.]{3,}\s*(\d{1,3})\s*$')
NUM = re.compile(r'^\s*(\d{1,2})\s*[-.)]\s*(.+)$')

def toc_entries(pages):
    ents=[]
    for pno, txt in enumerate(pages):
        for line in txt.split('\n'):
            m=LEAD.match(line.strip())
            if not m: continue
            title=re.sub(r'\s+',' ',m.group(1)).strip(' .')
            if len(title)<6: continue
            n=NUM.match(title)
            ents.append({'page':pno,'title':title,'num':int(n.group(1)) if n else None,'printed':int(m.group(2))})
    return ents

def page_offset(pages):
    """إزاحة الترقيم: رقم الصفحة المطبوع اللي بيلاقي نفسه في نص الصفحة"""
    diffs={}
    for pno, txt in enumerate(pages):
        for m in re.finditer(r'^\s*(\d{1,3})\s*$', txt, re.M):
            n=int(m.group(1))
            d=pno+1-n
            diffs[d]=diffs.get(d,0)+1
    if not diffs: return 0
    return max(diffs.items(), key=lambda x:x[1])[0]

def build(pdf, want, ocr_lang=None, probe=6):
    doc=pymupdf.open(pdf)
    pages=[page_text(doc,p,ocr_lang) for p in range(min(probe+4, doc.page_count))]
    ents=toc_entries(pages)
    chaps={}
    for e in ents:
        if e['num'] and 1<=e['num']<=want and e['num'] not in chaps:
            chaps[e['num']]=e
    if len(chaps)<want: return None, f'toc-chapters-{len(chaps)}'
    off=page_offset(pages)
    starts={n: chaps[n]['printed']+off-1 for n in chaps}
    return {'starts':starts,'offset':off}, 'ok'

if __name__=='__main__':
    pdf, want = sys.argv[1], int(sys.argv[2])
    lang = sys.argv[3] if len(sys.argv)>3 else None
    res,how = build(pdf, want, lang)
    print(how, res if res else '')
