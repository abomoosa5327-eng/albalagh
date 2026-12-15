#!/usr/bin/env python3
"""يستخرج عنوان كل جزء من المصدر نفسه (طبقة نص الـPDF أو OCR) بدل العنوان العربي المنسوخ.

الاستخدام: BOOK_SLUG=din-alislam python3 tools/fix_titles.py [--apply] [lang ...]
بدون --apply بيطبع تقرير بس (dry run).
"""
import json, os, re, sys, glob

AR = re.compile('[\u0600-\u06FF]')
HERE = os.path.dirname(os.path.abspath(__file__))
BOOK = os.path.join(HERE, '..', 'books', os.environ.get('BOOK_SLUG', 'din-alislam') + '.json')
PDFDIR = os.environ.get('PDF_DIR', os.path.join(HERE, '..', 'pdfs', 'b5'))
TAG = os.environ.get('CACHE_TAG', '_b5')

def norm(t):
    return re.sub(r'[^\w]+', '', t).lower()

def load_pages(lang):
    """صفحات المصدر: طبقة نص الـPDF لو مليانة، وإلا كاش OCR"""
    pdf = os.path.join(PDFDIR, lang + '.pdf')
    pages = None
    if os.path.exists(pdf):
        try:
            import pymupdf
            d = pymupdf.open(pdf)
            tl = [p.get_text() for p in d]
            if sum(len(t.strip()) for t in tl) > 5000:
                pages = tl
        except Exception:
            pages = None
    if pages is None:
        cache = f'/tmp/ocr/{lang}{TAG}/pages.json'
        if os.path.exists(cache):
            pages = json.load(open(cache, encoding='utf-8'))
    return pages

def page_of(text, pages_norm):
    k = norm(text)
    for L in (60, 40, 25):
        probe = k[:L]
        if len(probe) < 20:
            continue
        for i, pg in enumerate(pages_norm):
            if probe in pg:
                return i
    return None

PAGENUM = re.compile(r'^\s*[\d\u0660-\u0669\u06f0-\u06f9]{1,4}\s*$')

def heading_from(pages, pi, min_arabic_free=True):
    """أول سطر مناسب في الصفحة يصلح عنوانًا"""
    if pi is None or pi >= len(pages):
        return None
    lines = [re.sub(r'\s+', ' ', l).strip() for l in pages[pi].split('\n')]
    for l in lines[:8]:
        if not l or PAGENUM.match(l):
            continue
        if len(l) < 6 or len(l) > 120:
            continue
        if min_arabic_free and len(AR.findall(l)) > max(3, len(l) * 0.5):
            continue          # سطر عربي جوه صفحة مش عربية
        if re.match(r'^[•\-–—*]', l):
            continue
        return l
    return None

def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    apply_ = '--apply' in sys.argv
    b = json.load(open(BOOK, encoding='utf-8'))
    report = {'changed': [], 'kept': [], 'exceptions': []}
    for lang, loc in b['locales'].items():
        if args and lang not in args:
            continue
        body = ' '.join(bl['text'] for p in loc['parts'] for bl in p['blocks'][:2])
        if len(AR.findall(body)) / max(1, len(body)) > 0.3:
            continue          # نصه عربي أصلًا
        ar_parts = [i for i, p in enumerate(loc['parts']) if len(AR.findall(p['title'])) > 3]
        if not ar_parts:
            continue
        pages = load_pages(lang)
        if not pages:
            report['exceptions'].append((lang, 'مفيش مصدر نصي (لا طبقة نص ولا OCR)'))
            continue
        pages_norm = [norm(p) for p in pages]
        for i in ar_parts:
            part = loc['parts'][i]
            if not part['blocks']:
                report['exceptions'].append((lang, f'جزء {i+1} فاضي'))
                continue
            pi = page_of(part['blocks'][0]['text'], pages_norm)
            if pi is None:
                report['exceptions'].append((lang, f'جزء {i+1}: مش لاقي صفحته في المصدر'))
                continue
            h = heading_from(pages, pi)
            if not h:
                report['exceptions'].append((lang, f'جزء {i+1}: مفيش سطر يصلح عنوان في صفحة {pi+1}'))
                continue
            if norm(h) in norm(part['blocks'][0]['text'])[:200]:
                # العنوان هو نفسه بداية الفقرة → مقبول
                pass
            report['changed'].append((lang, i + 1, part['title'][:26], h[:50]))
            if apply_:
                part['title'] = h
    print('== مقترحات التغيير:', len(report['changed']))
    for r in report['changed'][:40]:
        print('  ', r)
    print('== استثناءات:', len(report['exceptions']))
    for r in report['exceptions'][:20]:
        print('  ', r)
    if apply_:
        json.dump(b, open(BOOK, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('اتكتب الملف')

if __name__ == '__main__':
    main()
