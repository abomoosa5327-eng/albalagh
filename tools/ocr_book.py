#!/usr/bin/env python3
"""OCR لكتاب PDF: الحدود من هندسة الصفحات (حجم الخط) والنص من tesseract."""
import pymupdf, subprocess, re, os, sys, json, importlib.util

HERE=os.path.dirname(os.path.abspath(__file__))
spec=importlib.util.spec_from_file_location('pp', os.path.join(HERE,'pdf_parts.py')); pp=importlib.util.module_from_spec(spec); spec.loader.exec_module(pp)

TESS='/tmp/tess'
def ensure_lang(code):
    os.makedirs(TESS, exist_ok=True)
    p=f'{TESS}/{code}.traineddata'
    if not os.path.exists(p) or os.path.getsize(p) < 100000:
        subprocess.run(['curl','-sL','-o',p,
          f'https://github.com/tesseract-ocr/tessdata_fast/raw/main/{code}.traineddata'], check=False)
    return os.path.exists(p) and os.path.getsize(p) > 100000

def ocr_page(doc, pno, lang, dpi=200):
    pix = doc[pno].get_pixmap(dpi=dpi)
    img = f'/tmp/_ocr_{pno}.png'
    pix.save(img)
    r = subprocess.run(['tesseract', img, 'stdout', '--tessdata-dir', TESS, '-l', lang],
                       capture_output=True, text=True)
    try: os.remove(img)
    except OSError: pass
    return r.stdout

def clean(t):
    t = re.sub(r'[ \t]{2,}', ' ', t)
    t = re.sub(r'\s+([.،؛:؟!])', r'\1', t)
    return t.strip()

def build(pdf, want, tess_lang, dpi=200):
    if not ensure_lang(tess_lang): return None, f'no-tessdata-{tess_lang}'
    doc = pymupdf.open(pdf)
    heads, sz = pp.chapters(doc, want)
    if not heads: return None, 'no-heading-geometry'
    hs = [h for h in heads if len(h[1]) > 8][:want]
    if len(hs) < want: return None, f'heads-{len(hs)}'
    parts=[]
    for i,(pno,title) in enumerate(hs):
        end = hs[i+1][0] if i+1 < len(hs) else doc.page_count + 1
        txt=[]
        for p in range(pno-1, min(end-1, doc.page_count)):
            txt.append(ocr_page(doc, p, tess_lang, dpi))
        text='\n'.join(txt)
        blocks=[]
        for para in re.split(r'\n\s*\n', text):
            c=clean(para)
            if len(c) >= 40 and not re.match(r'^\d{1,4}$', c): blocks.append({'text':c})
        parts.append({'title':title.strip(),'blocks':blocks})
    return parts, f'ocr-{tess_lang}'

if __name__=='__main__':
    pdf, want, lang = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    parts, how = build(pdf, want, lang)
    if not parts: print(how); sys.exit(1)
    print(how, 'parts', len(parts), 'blocks', sum(len(p['blocks']) for p in parts))
    for p in parts: print('  ', p['title'][:40], len(p['blocks']))
