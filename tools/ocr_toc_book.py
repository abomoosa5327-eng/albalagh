#!/usr/bin/env python3
"""OCR كامل + تقطيع الفصول بمطابقة عناوين الفهرس في نص الصفحات."""
import pymupdf, subprocess, re, os, sys, json

TESS='/tmp/tess'
def ensure(code):
    os.makedirs(TESS,exist_ok=True)
    p=f'{TESS}/{code}.traineddata'
    if not os.path.exists(p) or os.path.getsize(p)<100000:
        subprocess.run(['curl','-sL','-o',p,f'https://github.com/tesseract-ocr/tessdata_fast/raw/main/{code}.traineddata'],check=False)
    return os.path.exists(p)

def ocr_all(pdf, lang, cache_dir):
    os.makedirs(cache_dir,exist_ok=True)
    cache=f'{cache_dir}/pages.json'
    if os.path.exists(cache):
        return json.load(open(cache,encoding='utf-8'))
    doc=pymupdf.open(pdf); out=[]
    for pno in range(doc.page_count):
        pix=doc[pno].get_pixmap(dpi=200); img=f'/tmp/_o{pno}.png'; pix.save(img)
        t=subprocess.run(['tesseract',img,'stdout','--tessdata-dir',TESS,'-l',lang],capture_output=True,text=True).stdout
        try: os.remove(img)
        except OSError: pass
        out.append(t)
    json.dump(out,open(cache,'w',encoding='utf-8'),ensure_ascii=False)
    return out

def norm(t):
    return re.sub(r'[^\w\u0600-\u06FF]+','',t).lower()

def toc_titles(pages, probe=6):
    """أسطر الفهرس: الأولوية لسطور تنتهي برقم، وإلا ناخد صفحة الفهرس نفسها بأسطرها القصيرة"""
    titles=[]
    for p in pages[:probe]:
        for line in p.split('\n'):
            s=line.strip()
            m=re.match(r'^(.*?)\s*[\.\s]{2,}\s*\d{1,3}\s*$', s)
            if m:
                t=re.sub(r'\s+',' ',m.group(1)).strip(' .')
                if len(t)>=8: titles.append(t)
    if titles: return titles, 0
    KEYS=['содржина','содержание','indice','índice','sommaire','contents','table of contents',
          'فهرس','محتويات','المحتويات','içindekiler','目录','目錄','สารบัญ','មាតិកា','daftar isi',
          'inhoud','treść','sadržaj','tartalom','cuprins','περιεχόμενα','mundarija','nội dung','o daɗde']
    for p_i, p in enumerate(pages[:probe]):
        low=p.lower()
        if any(k in low for k in KEYS):
            lines=[re.sub(r'\s+',' ',l).strip() for l in p.split('\n')]
            cand=[l for l in lines if 8 <= len(l) <= 80 and not any(k in l.lower() for k in KEYS)]
            if cand: return cand, p_i
    # صفحة الفهرس = أكتر صفحة فيها أسطر قصيرة
    best=None; bestn=0
    for i,p in enumerate(pages[:probe]):
        lines=[re.sub(r'\s+',' ',l).strip() for l in p.split('\n')]
        cand=[l for l in lines if 8 <= len(l) <= 80]
        if len(cand) > bestn: bestn=len(cand); best=cand
    return (best or []), 0

def build(pdf, lang, want, cache_dir):
    pages=ocr_all(pdf, lang, cache_dir)
    titles, toc_page = toc_titles(pages)
    titles=[re.sub(r'\s*[\"\'“”«»\(\)\-–—\d]{1,3}\s*$','',t).strip() for t in titles]
    titles=[t for t in titles if len(t)>=8]
    if len(titles)<want:
        return None, f'toc-{len(titles)}'
    titles=titles[:want]
    starts=[]
    for t in titles:
        k=norm(t)[:26]
        pos=None
        for i,p in enumerate(pages):
            if i <= toc_page: continue
            if k and k in norm(p):
                pos=i; break
        starts.append(pos)
    return {'titles':titles,'starts':starts,'pages':len(pages)}, 'ok'

if __name__=='__main__':
    pdf, lang, want = sys.argv[1], sys.argv[2], int(sys.argv[3])
    cache=f'/tmp/ocr/{os.path.basename(pdf)[:-4]}'
    res,how=build(pdf,lang,want,cache)
    print(how)
    if res:
        for t,s in zip(res['titles'],res['starts']): print(f'  p{s} | {t[:50]}')
