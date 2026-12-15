#!/usr/bin/env python3
"""OCR بالحِتَّة: يعمل صفحات ناقصة ويحفظ الكاش بعد كل صفحة. يشغّل حتى ٩٠ ثانية أو تخلص."""
import json, os, sys, subprocess, time
import pymupdf

TESS = '/tmp/tess'
TESS_CODE = {'km':'khm','kn':'kan','fi':'fin','ug':'uig','ja':'jpn','ko':'kor','ml':'mal','ne':'nep',
             'ta':'tam','bn':'ben','tl':'eng','hi':'hin','ur':'urd','zh':'chi_sim','fa':'fas','prs':'fas','sr':'srp','sk':'slk','zh':'chi_sim','no':'nor','sq':'sqi',
             'sv':'swe','bg':'bul','tg':'tgk','pl':'pol','fr':'fra','lg':'eng','as':'asm','mk':'mkd'}

def fill(lang, budget=85):
    pdfdir = os.environ.get('PDF_DIR', '/tmp/pdfbook/risala-wahida')
    tag = os.environ.get('CACHE_TAG', '')
    pdf = f'{pdfdir}/{lang}.pdf'
    cache_dir = f'/tmp/ocr/{lang}{tag}'
    os.makedirs(cache_dir, exist_ok=True)
    cf = f'{cache_dir}/pages.json'
    doc = pymupdf.open(pdf)
    pages = json.load(open(cf, encoding='utf-8')) if os.path.exists(cf) else [None] * doc.page_count
    if len(pages) != doc.page_count:
        pages = [None] * doc.page_count
    code = TESS_CODE[lang]
    tf = f'{TESS}/{code}.traineddata'
    if not os.path.exists(tf):
        import urllib.request
        os.makedirs(TESS, exist_ok=True)
        urllib.request.urlretrieve(f'https://github.com/tesseract-ocr/tessdata_fast/raw/main/{code}.traineddata', tf)
    t0 = time.time(); done = 0
    for i in range(doc.page_count):
        if pages[i] is not None:
            continue
        if time.time() - t0 > budget:
            break
        pix = doc[i].get_pixmap(dpi=200); img = f'/tmp/_f{i}.png'; pix.save(img)
        if lang == 'ja':   # الصفحة عمودين: نقسمها نصفين ونعمل OCR لكل عمود
            from PIL import Image
            im = Image.open(img); w, h = im.size
            parts = []
            for k, (a, b) in enumerate(((0, w // 2), (w // 2, w))):
                colf = f'/tmp/_col{k}.png'
                im.crop((a, 0, b, h)).save(colf)
                parts.append(subprocess.run(['tesseract', colf, 'stdout', '--tessdata-dir', TESS, '-l', code],
                                            capture_output=True, text=True).stdout)
                os.remove(colf)
            pages[i] = '\n\n'.join(parts)
        else:
            pages[i] = subprocess.run(['tesseract', img, 'stdout', '--tessdata-dir', TESS, '-l', code],
                                      capture_output=True, text=True).stdout
        os.remove(img); done += 1
        json.dump(pages, open(cf, 'w', encoding='utf-8'), ensure_ascii=False)
    left = sum(1 for p in pages if p is None)
    print(lang, 'pages', doc.page_count, 'ocr-ed', done, 'left', left, flush=True)
    return left

if __name__ == '__main__':
    for lang in sys.argv[1:]:
        if fill(lang) == 0:
            pass
