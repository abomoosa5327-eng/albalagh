#!/usr/bin/env python3
"""يشغّل مسار الرؤية+OCR على لغات كتاب ٣ ويحفظ الناتج في /tmp/vparts/<lang>.json مع الحكم."""
import json, os, sys, re, importlib.util, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
BOOK = os.path.join(HERE, '..', 'books', os.environ.get('BOOK_SLUG', 'risala-wahida') + '.json')
PDFDIR = os.environ.get('PDF_DIR', '/tmp/pdfbook/risala-wahida')
OUT = '/tmp/vparts'
TESS = '/tmp/tess'
TESS_CODE = {'km':'khm','kn':'kan','fi':'fin','ug':'uig','ja':'jpn','ko':'kor','ml':'mal','ne':'nep',
             'ta':'tam','bn':'ben','tl':'eng','sr':'srp','sk':'slk','zh':'chi_sim','no':'nor','sq':'sqi',
             'sv':'swe','bg':'bul','tg':'tgk','pl':'pol','fr':'fra','lg':'eng','as':'asm','mk':'mkd'}

def load(n, p):
    s = importlib.util.spec_from_file_location(n, os.path.join(HERE, p))
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m

def tess_ready(code):
    os.makedirs(TESS, exist_ok=True)
    f = os.path.join(TESS, code + '.traineddata')
    if not os.path.exists(f):
        url = f'https://github.com/tesseract-ocr/tessdata_fast/raw/main/{code}.traineddata'
        urllib.request.urlretrieve(url, f)
    return f

def main(langs):
    vb = load('vb', 'vision_build.py')
    ar = json.load(open(BOOK, encoding='utf-8'))['locales']['ar']['parts']
    arch = [sum(len(b['text']) for b in p['blocks']) for p in ar]
    os.makedirs(OUT, exist_ok=True)
    for lang in langs:
        pdf = os.path.join(PDFDIR, lang + '.pdf')
        res = {'lang': lang, 'pdf': pdf}
        try:
            if not os.path.exists(pdf):
                res['verdict'] = 'no-pdf'; json.dump(res, open(f'{OUT}/{lang}.json','w'), ensure_ascii=False); print(lang, 'no-pdf', flush=True); continue
            tess_ready(TESS_CODE[lang])
            parts, ch = vb.build(pdf, TESS_CODE[lang], len(ar), [p['title'] for p in ar], f'/tmp/ocr/{lang}')
            res['chapters'] = [{'title': c['title'], 'page': c['page']} for c in ch]
            res['parts'] = parts
            ratios = []
            for i, p in enumerate(parts):
                cl = sum(len(b['text']) for b in p['blocks'])
                ratios.append(round(cl / max(1, arch[i]), 2))
            res['ratios'] = ratios
            lim_ok = all(0.2 <= r <= (8 if arch[i] < 600 else 6) for i, r in enumerate(ratios))
            res['verdict'] = 'ok' if (lim_ok and len(parts) == len(ar) and all(p['blocks'] for p in parts)) else 'fail'
        except Exception as e:
            res['verdict'] = 'error'; res['error'] = repr(e)[:300]
        json.dump(res, open(f'{OUT}/{lang}.json', 'w', encoding='utf-8'), ensure_ascii=False)
        print(lang, res['verdict'], res.get('ratios'), flush=True)

if __name__ == '__main__':
    main(sys.argv[1:])
