#!/usr/bin/env python3
"""مطابقة فقرات الـPDF ببلوكات الكتاب الحالية (لكل لغة) + تقرير تغطية.
الاستخدام: python3 tools/align_pdf.py [lang ...]
"""
import sys, re, json, glob, os, unicodedata

sys.path.insert(0, os.path.dirname(__file__))
from pdfextract import extract, trim_front

BOOK = 'books/risala-wahida.json'
PDFDIR = '/tmp/pdf3'
OR, CL = '\uFD3F', '\uFD3E'

def norm(s):
    s = unicodedata.normalize('NFC', s)
    s = re.sub('[\u200b-\u200f\u202a-\u202e\ufeff\u2066-\u2069]', '', s)
    s = s.replace('\u00a0', ' ')
    s = re.sub(r'[«»"“”\(\)\[\]{}،؛,.;:!?؟\-–—]', ' ', s)
    return re.sub(r'\s+', ' ', s).strip().lower()

def toks(s):
    return {w for w in norm(s).split() if len(w) >= 4}

def overlap(a, b):
    ta, tb = toks(a), toks(b)
    if not ta or not tb: return 0.0
    return len(ta & tb) / min(len(ta), len(tb))

def align(lang, book, win=25, thresh=0.45):
    pdf = os.path.join(PDFDIR, '21180_%s.pdf' % lang)
    if not os.path.exists(pdf):
        return {'lang': lang, 'error': 'no pdf'}
    paras, dropped, kept, total = extract(pdf)
    body, cut = trim_front(paras, lang)
    loc = book['locales'][lang]
    blocks = [(pi, bi, b['text']) for pi, p in enumerate(loc['parts']) for bi, b in enumerate(p['blocks'])]
    rows = []
    last = 0
    for pi, bi, text in blocks:
        best, bi_idx = 0.0, -1
        for j in range(last, min(len(body), last + win)):
            o = overlap(text, body[j])
            if o > best:
                best, bi_idx = o, j
        ok = best >= thresh
        rows.append({'part': pi, 'block': bi, 'verse': OR in text, 'score': round(best, 3),
                     'pdf': bi_idx if ok else -1})
        if ok:
            last = bi_idx + 1
    matched = sum(1 for r in rows if r['pdf'] >= 0)
    low = [r for r in rows if r['pdf'] < 0 and not r['verse']]
    return {'lang': lang, 'pdf_paras': len(body), 'blocks': len(rows),
            'matched': matched, 'unmatched_nonverse': len(low),
            'coverage': round(matched / max(1, len(rows)), 3)}

if __name__ == '__main__':
    book = json.load(open(BOOK, encoding='utf-8'))
    langs = sys.argv[1:] or list(book['locales'].keys())
    out = []
    for l in langs:
        r = align(l, book)
        out.append(r)
        print(json.dumps(r, ensure_ascii=False))
    json.dump(out, open('tools/align3_report.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
