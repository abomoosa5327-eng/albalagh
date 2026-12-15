#!/usr/bin/env python3
"""إعادة بناء أجزاء لغة من طبقة نص الـPDF بمحاذاة فصول المصدر + عنوان كل فصل من المصدر.

BOOK_SLUG=din-alislam python3 tools/rebuild_from_pdf.py [--apply] lang [lang ...]
"""
import json, os, re, sys, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
BOOK = os.path.join(HERE, '..', 'books', os.environ.get('BOOK_SLUG', 'din-alislam') + '.json')
PDFDIR = os.environ.get('PDF_DIR', os.path.join(HERE, '..', 'pdfs', 'b5'))
spec = importlib.util.spec_from_file_location('v', os.path.join(HERE, 'vision_parts.py'))
v = importlib.util.module_from_spec(spec); spec.loader.exec_module(v)

AR = re.compile('[\u0600-\u06FF]')
PAGENUM = re.compile(r'^\s*[\d\u0660-\u0669\u06f0-\u06f9]{1,4}\s*$')

def pages_of(lang):
    import pymupdf
    d = pymupdf.open(os.path.join(PDFDIR, lang + '.pdf'))
    return [p.get_text() for p in d]

def detect(pages, want, hint):
    heads = []
    for i, t in enumerate(pages):
        lines = [l.strip() for l in t.split('\n') if l.strip()]
        heads.append(f'{i+1}: ' + ' | '.join(lines[:3])[:110])
    prompt = (f'هذه بدايات صفحات كتاب إسلامي (رقم الصفحة: أول ٣ أسطر). الكتاب مقسّم إلى {want} أقسام رئيسية: {hint}. '
              'حدّد صفحة بداية كل قسم بالترتيب. أجب JSON فقط: {"chapters":[{"title":"...","page":N}]}\n\n' + '\n'.join(heads))
    txt = v.ask([], prompt)
    m = re.search(r'\{.*\}', txt, re.S)
    if not m:
        return None
    try:
        ch = json.loads(m.group(0))['chapters']
    except Exception:
        return None
    pgs = [c.get('page') for c in ch]
    if len(ch) != want or not all(isinstance(p, int) for p in pgs):
        return None
    if any(pgs[i] >= pgs[i + 1] for i in range(len(pgs) - 1)):
        return None
    return pgs

def repeated(pages):
    from collections import Counter
    c = Counter()
    for pg in pages:
        for l in pg.split('\n'):
            l = re.sub(r'\s+', ' ', l).strip()
            if l:
                c[l.lower()] += 1
                break
    n = max(1, len(pages))
    return {k for k, v in c.items() if v > max(2, n * 0.15)}

def heading_at(pages, pi, hdrs=None):
    lines = [re.sub(r'\s+', ' ', l).strip() for l in pages[pi].split('\n') if l.strip()]
    cands = []
    for l in lines[:8]:
        if len(l) < 5 or len(l) > 95 or PAGENUM.match(l):
            continue
        if hdrs and l.lower() in hdrs:
            continue
        if len(AR.findall(l)) > max(3, len(l) * 0.5):
            continue
        cands.append(l)
    if not cands:
        return None
    numbered = [l for l in cands if re.match(r'^\d{1,2}\s*[-.)\u06d4]', l)]
    if numbered:
        return re.sub(r'^\d{1,2}\s*[-.)\u06d4]\s*', '', numbered[0]).strip()
    short = [l for l in cands if len(l) <= 55 and not re.search(r'[.:;\u060c\u061b]$', l)]
    if short:
        return short[0]
    return None


def build(lang, want, hint, apply_):
    pages = pages_of(lang)
    pgs = detect(pages, want, hint)
    if not pgs:
        return lang, 'fail', 'كشف الفصول فشل أو العدد مش مطابق'
    hdrs = repeated(pages)
    titles = []
    for p in pgs:
        t = heading_at(pages, p - 1, hdrs)
        titles.append(t)
    if any(not t for t in titles):
        return lang, 'fail', f'عنوان مش موجود عند صفحات {pgs}'
    parts = []
    for i, s in enumerate(pgs):
        e = pgs[i + 1] if i + 1 < len(pgs) else len(pages) + 1
        blocks = []
        for pi in range(s - 1, min(e - 1, len(pages))):
            for para in re.split(r'\n\s*\n', pages[pi]):
                t = re.sub(r'\s+', ' ', para).strip()
                t = re.sub(r'^\d{1,4}\s+', '', t)
                t = re.sub('[\u200b\u200c\u200d\u200e\u200f\ufeff\u202a-\u202e]', '', t)
                t = re.sub(r'\s{2,}', ' ', t).strip()
                if len(t) >= 30 and not PAGENUM.match(t) and not re.search(r'(.)\1{7,}', t):
                    blocks.append({'text': t})
        if not blocks:
            return lang, 'fail', f'الجزء {i+1} فاضي (صفحة {s})'
        parts.append({'title': titles[i], 'blocks': blocks})
    b = json.load(open(BOOK, encoding='utf-8'))
    if apply_:
        b['locales'][lang] = {'title': b['locales']['ar']['title'], 'parts': parts}
        json.dump(b, open(BOOK, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return lang, 'ok', f'صفحات {pgs} | عناوين {[t[:22] for t in titles]} | بلوكات {[len(p["blocks"]) for p in parts]}'

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    apply_ = '--apply' in sys.argv
    b = json.load(open(BOOK, encoding='utf-8'))
    want = len(b['locales']['ar']['parts'])
    hint = ', '.join(p['title'] for p in b['locales']['ar']['parts'])
    for lang in args:
        print(*build(lang, want, hint, apply_), sep=' | ')
