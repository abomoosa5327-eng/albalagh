#!/usr/bin/env python3
"""خط إنتاج متوازٍ: استخراج → مطابقة → تقطيع → تنظيف → بوابة قبول، لدفعة (كتاب، لغة)."""
import json, re, os, sys, subprocess, concurrent.futures as cf

sys.path.insert(0, os.path.dirname(__file__))
import bn_align as A

BOOKS = {
 'islam-din-rusul-allah': '22262', 'khalq-wa-ghaya': '22267', 'risala-wahida': '21180',
 'islam-brief': '21126', 'din-alislam': '24628',
}
OUT = '/tmp/pipe_out'
PROMO = re.compile(r'(islamhouse|twitter|facebook|instagram|youtube|t\.me/|www\.|https?://|©|all right|حقوق محفوظة)', re.I)

def is_verse(t): return bool(re.search(r'[\u0600-\u06FF]{25,}', t))
def shortish(t): return len(t) < 80 and not is_verse(t)

def clean_block(t):
    t = t.replace('\u00ad', '')
    t = re.sub(r'\s+', ' ', t)
    t = re.sub(r'\(\s*\d{1,3}\s*\)', '', t)          # علامات الحواشي
    t = re.sub(r'\s+([.،؛:؟!])', r'\1', t)
    t = re.sub(r'\s{2,}', ' ', t)
    t = re.sub(r'[\u0000-\u001f\u007f\ue000-\uf8ff\u202a-\u202e\u2066-\u2069\ufeff]', '', t)
    return t.strip()

def stage_fetch(job):
    slug, lang = job
    bid = BOOKS[slug]
    doc = A.fetch(f'https://byenah.com/{lang}/discover-islam/{bid}')
    blocks = A.blocks_of(doc)
    m = re.search(r'<h2[^>]*>(.*?)</h2>', doc, re.S)
    title = re.sub(r'<[^>]+>', '', m.group(1)).strip() if m else ''
    title = re.sub(r'\s*\([^)]*\)\s*$', '', title).strip()
    return job, blocks, title

def stage_process(job, blocks, ar_parts):
    slug, lang = job
    blocks = [clean_block(b) for b in blocks if b and len(b) > 3 and not PROMO.search(b)]
    if not blocks: return None, 'no-blocks'
    bounds = A.align(ar_parts, blocks)
    n = len(ar_parts)
    cuts = [0] * n
    for i, a in enumerate(bounds):
        if a is None: continue
        c = a
        for j in range(a, max(-1, a - 5), -1):
            if j > 0 and shortish(blocks[j - 1]): c = j - 1; break
        cuts[i] = c
    known = [i for i, c in enumerate(cuts) if bounds[i] is not None]
    for i in range(n):
        if bounds[i] is None:
            pk = max([k for k in known if k < i], default=None)
            nk = min([k for k in known if k > i], default=None)
            lo = cuts[pk] if pk is not None else 0
            hi = cuts[nk] if nk is not None else len(blocks)
            span = (nk if nk is not None else n) - (pk if pk is not None else -1)
            cuts[i] = lo + round((hi - lo) * ((i - (pk if pk is not None else -1)) / max(1, span)))
    cuts[0] = 0
    for i in range(1, n): cuts[i] = max(cuts[i], cuts[i - 1] + 1)
    parts = []
    for i in range(n):
        s = cuts[i]; e = cuts[i + 1] if i + 1 < n else len(blocks)
        bs = [b for b in blocks[s:e] if b and len(b) > 3]
        if bs and shortish(bs[0]): bs = bs[1:]
        parts.append({'title': ar_parts[i]['title'], 'blocks': [{'text': b} for b in bs]})
    # دمج أي بلوك مش متوازن مع اللي بعده (بحد أقصى ٣ دمجات)
    try:
        import importlib.util as iu
        spec = iu.spec_from_file_location('acc', os.path.join(os.path.dirname(__file__), 'acceptance.py'))
        acc = iu.module_from_spec(spec); spec.loader.exec_module(acc)
    except Exception:
        acc = None
    if acc:
        for p in parts:
            out = []; i = 0
            bs = p['blocks']
            while i < len(bs):
                t = bs[i]['text']; merges = 0
                while acc.unbalanced(t) and i + 1 < len(bs) and merges < 3:
                    i += 1; merges += 1; t = t + ' ' + bs[i]['text']
                out.append({'text': t}); i += 1
            p['blocks'] = out
    return parts, None

def gate(parts, ar_parts):
    flags = []
    if len(parts) != len(ar_parts): flags.append('parts-count')
    for i, (p, ap) in enumerate(zip(parts, ar_parts)):
        ch = sum(len(b['text']) for b in p['blocks'])
        ach = sum(len(b['text']) for b in ap['blocks'])
        if ch == 0: flags.append(f'p{i+1}-empty')
        elif ach and not (0.45 <= ch / ach <= 4.5): flags.append(f'p{i+1}-ratio{ch/ach:.2f}')
    ar_blocks = sum(len(p['blocks']) for p in ar_parts)
    got = sum(len(p['blocks']) for p in parts)
    if ar_blocks and got < 0.5 * ar_blocks: flags.append(f'blocks-low {got}/{ar_blocks}')
    blocks = [b['text'] for p in parts for b in p['blocks']]
    if any(not b.strip() for b in blocks): flags.append('empty-block')
    if any(re.search(r'\(\s*\d{1,3}\s*\)', b) for b in blocks): flags.append('footnote-marks')
    return flags

def run(slug, langs, workers=8):
    ar_parts = json.load(open(f'books/{slug}.json', encoding='utf-8'))['locales']['ar']['parts']
    jobs = [(slug, l) for l in langs]
    os.makedirs(f'{OUT}/{slug}', exist_ok=True)
    results = {}
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        fetched = list(ex.map(stage_fetch, jobs))
    titles = {}
    for (job, blocks, title) in fetched:
        titles[job[1]] = title
        parts, err = stage_process(job, blocks, ar_parts)
        if err:
            results[job[1]] = {'status': 'fail', 'error': err}; continue
        flags = gate(parts, ar_parts)
        results[job[1]] = {'status': 'pass' if not flags else 'review', 'flags': flags,
                           'parts': len(parts), 'blocks': sum(len(p['blocks']) for p in parts),
                           'chars': sum(len(b['text']) for p in parts for b in p['blocks'])}
        json.dump({'title': title, 'parts': parts}, open(f'{OUT}/{slug}/{job[1]}.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return results

if __name__ == '__main__':
    import time
    slug = sys.argv[1]; langs = sys.argv[2].split(',')
    t0 = time.time()
    res = run(slug, langs)
    dt = time.time() - t0
    ok = sum(1 for r in res.values() if r['status'] == 'pass')
    print(f'{slug}: {len(langs)} langs in {dt:.1f}s — pass {ok}, review {len(langs)-ok}')
    for l, r in res.items(): print(f'  {l:5s} {r["status"]:6s} {r.get("flags") or ""} blocks={r.get("blocks")}')
