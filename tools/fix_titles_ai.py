#!/usr/bin/env python3
"""عناوين الأجزاء من المصدر عبر نداء نصي واحد لكل لغة.

BOOK_SLUG=din-alislam python3 tools/fix_titles_ai.py [--apply] [lang ...]
"""
import json, os, re, sys, importlib.util

AR = re.compile('[\u0600-\u06FF]')
HERE = os.path.dirname(os.path.abspath(__file__))
BOOK = os.path.join(HERE, '..', 'books', os.environ.get('BOOK_SLUG', 'din-alislam') + '.json')
PDFDIR = os.environ.get('PDF_DIR', os.path.join(HERE, '..', 'pdfs', 'b5'))
TAG = os.environ.get('CACHE_TAG', '_b5')

spec = importlib.util.spec_from_file_location('v', os.path.join(HERE, 'vision_parts.py'))
v = importlib.util.module_from_spec(spec); spec.loader.exec_module(v)

def norm(t):
    return re.sub(r'[^\w]+', '', t).lower()

def load_pages(lang):
    # الأولوية للـOCR لأنه هو اللي اتبنى منه النص فعلًا (طبقة النص ممكن تكون ترميز قديم بايظ)
    cache = f'/tmp/ocr/{lang}{TAG}/pages.json'
    if os.path.exists(cache):
        return json.load(open(cache, encoding='utf-8'))
    pdf = os.path.join(PDFDIR, lang + '.pdf')
    if os.path.exists(pdf):
        try:
            import pymupdf
            d = pymupdf.open(pdf)
            tl = [p.get_text() for p in d]
            if sum(len(t.strip()) for t in tl) > 5000:
                return tl
        except Exception:
            pass
    return None

def page_of(part, pages_norm):
    """صفحة الجزء: بندوّر بمقاطع من أول بلوك (وبعدين من بلوكات تانية لو الأول متنضّف)"""
    for blk in part['blocks'][:4]:
        k = norm(blk['text'])
        for L in (60, 40, 30, 20, 14):
            probe = k[:L]
            if len(probe) < 14:
                continue
            for i, pg in enumerate(pages_norm):
                if probe in pg:
                    return i
    return None


def repeated_first_lines(pages, ratio=0.3):
    """أسطر تظهر كأول سطر في صفحات كتير = ترويسة متكررة مش عنوان"""
    from collections import Counter
    c = Counter()
    for pg in pages:
        for l in pg.split('\n'):
            l = re.sub(r'\s+', ' ', l).strip()
            if l:
                c[l.lower()] += 1
                break
    n = max(1, len(pages))
    return {k for k, v in c.items() if v > max(2, n * ratio)}

def pick_heading(pages, pi, headers, lang):
    if pi is None or pi >= len(pages):
        return None
    lines = [re.sub(r'\s+', ' ', l).strip() for l in pages[pi].split('\n') if l.strip()]
    for l in lines[:5]:
        if len(l) < 6 or len(l) > 95:
            continue
        if re.match(r'^[\d\u0660-\u0669]{1,4}$', l):
            continue
        if l.lower() in headers:
            continue
        if len(AR.findall(l)) > max(2, len(l) * 0.4):
            continue
        # عنوان فعلي: بيبدأ برقم أو قصير نسبيًا
        if re.match(r'^\d{1,2}\s*[-.)]', l) or len(l) <= 60:
            return re.sub(r'^\d{1,2}\s*[-.)]\s*', '', l).strip()
    return None

def ask_titles(lang, snippets):
    """snippets: [(part_index, text_head)]"""
    body = '\n\n'.join(f'--- PART {i+1} ---\n{t}' for i, t in snippets)
    prompt = ('For each PART below you get numbered candidate lines taken from the top of the page where that part starts. '
              'Pick the line that is the chapter HEADING (a title, usually short, often numbered); ignore running headers, '
              'page numbers, footers and body sentences. Return the chosen line verbatim, in its own language and script, '
              'without the leading number you were given. If none of the candidates is a heading, use null. '
              'Do not translate, do not invent, do not shorten. '
              'Reply JSON only: {"titles":[{"part":1,"title":"..."}]}\n\n' + body)
    txt = v.ask([], prompt)
    m = re.search(r'\{.*\}', txt, re.S)
    if not m:
        return {}
    try:
        rows = json.loads(m.group(0))['titles']
    except Exception:
        return {}
    out = {}
    for r in rows:
        p = r.get('part')
        t = (r.get('title') or '').strip()
        if isinstance(p, int) and t and t.lower() != 'null' and 4 <= len(t) <= 140:
            out[p] = re.sub(r'\s+', ' ', t)
    return out

def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    apply_ = '--apply' in sys.argv
    b = json.load(open(BOOK, encoding='utf-8'))
    changed, exceptions = [], []
    for lang, loc in b['locales'].items():
        if args and lang not in args:
            continue
        body = ' '.join(bl['text'] for p in loc['parts'] for bl in p['blocks'][:2])
        if len(AR.findall(body)) / max(1, len(body)) > 0.3:
            continue
        ar_parts = [i for i, p in enumerate(loc['parts']) if len(AR.findall(p['title'])) > 3]
        if not ar_parts:
            continue
        pages = load_pages(lang)
        if not pages:
            exceptions.append((lang, 'مفيش مصدر نصي'))
            continue
        pages_norm = [norm(p) for p in pages]
        snips = []
        for i in ar_parts:
            part = loc['parts'][i]
            if not part['blocks']:
                exceptions.append((lang, f'جزء {i+1} فاضي'))
                continue
            pi = page_of(part, pages_norm)
            if pi is None:
                exceptions.append((lang, f'جزء {i+1}: صفحته مش موجودة'))
                continue
            lines = [re.sub(r'\s+', ' ', l).strip() for l in pages[pi].split('\n') if l.strip()][:6]
            cand = '\n'.join(f'   {n+1}) {l[:90]}' for n, l in enumerate(lines))
            snips.append((i, cand))
        if not snips:
            continue
        headers = repeated_first_lines(pages)
        titles = {}
        for i, _ in snips:
            part = loc['parts'][i]
            pi = page_of(part, pages_norm)
            h = pick_heading(pages, pi, headers, lang)
            if h:
                titles[i + 1] = h
        for i, _ in snips:
            t = titles.get(i + 1)
            if not t:
                exceptions.append((lang, f'جزء {i+1}: مفيش عنوان واضح'))
                continue
            low = t.lower()
            if any(k in low for k in ('предисловие', 'preface', 'préface', 'introduc', 'مقدمة', 'prologo', 'prólogo')):
                exceptions.append((lang, f'جزء {i+1}: العنوان «{t[:30]}» مقدمة — حدّ الجزء مش مضبوط'))
                continue
            old = loc['parts'][i]['title']
            if t == old:
                continue
            changed.append((lang, i + 1, old[:24], t[:44]))
            if apply_:
                loc['parts'][i]['title'] = t
    print('== تغييرات:', len(changed))
    for r in changed:
        print('  ', r)
    print('== استثناءات:', len(exceptions))
    for r in exceptions:
        print('  ', r)
    if apply_:
        json.dump(b, open(BOOK, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('اتكتب')

if __name__ == '__main__':
    main()
