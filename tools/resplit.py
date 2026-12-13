#!/usr/bin/env python3
"""إعادة تقسيم نص لغة على حدود فقرات العربي: نفس عدد البلوكات لكل جزء،
والنص زي ما هو حرفيًا (تجميع/تقطيع بالجمل، مش حذف ولا تأليف).
الاستخدام: python3 tools/resplit.py [--apply] [lang ...]
"""
import json, re, sys

OR, CL = '\uFD3F', '\uFD3E'
SENT = re.compile(r'.+?(?:[.!?؟۔।…]["»”\)\]]*(?=\s|$)|$)', re.S)
CLAUSE = re.compile(r'(?<=[,،;؛:])\s+')

def unit_spans(text, need):
    """وحدات على شكل (بداية، نهاية) في النص الأصلي."""
    spans = [(m.start(), m.end()) for m in SENT.finditer(text) if m.group(0).strip()]
    if len(spans) < need:
        out = []
        for a, b in spans:
            seg = text[a:b]
            pos = [m.end() for m in CLAUSE.finditer(seg)]
            if pos:
                cur = a
                for p in pos:
                    out.append((cur, a + p))
                    cur = a + p
                out.append((cur, b))
            else:
                out.append((a, b))
        spans = out
    guard = 0
    while len(spans) < need and guard < 300:
        guard += 1
        i = max(range(len(spans)), key=lambda k: spans[k][1] - spans[k][0])
        a, b = spans[i]
        if b - a < 8:
            break
        mid = a + (b - a) // 2
        sp = text.rfind(' ', a + 1, mid)
        if sp <= a:
            sp = mid
        spans = spans[:i] + [(a, sp), (sp, b)] + spans[i + 1:]
    return spans


def protected_spans(text):
    """حماية كل نطاق من فاتح قوس لأول غالق ليه — ممنوع القطع جواه."""
    pairs = {'(': ')', '[': ']', OR: CL}
    out = []
    for i, ch in enumerate(text):
        if ch in pairs:
            j = text.find(pairs[ch], i + 1)
            out.append((i, (j + 1) if j > i else len(text)))
    return out

def merge_verses(text, spans):
    """دمج أي وحدات تتقاطع مع ﴿ … ﴾ في وحدة واحدة."""
    verses = [(m.start(), m.end()) for m in re.finditer(OR + r'[\s\S]*?' + CL, text)]
    if not verses:
        return spans
    out = []
    for a, b in spans:
        if out and any(va < b and a < vb for va, vb in verses):
            out[-1] = (out[-1][0], b)
        else:
            out.append((a, b))
    return out

def cut_points(ar_lens, spans, text, prot=()):
    m, n = len(ar_lens), len(spans)
    lens = [b - a for a, b in spans]
    total_ar = sum(ar_lens) or 1
    total_tg = sum(lens) or 1
    cum = [0]
    for L in lens:
        cum.append(cum[-1] + L)
    cuts, prev = [], 0
    for i in range(1, m):
        target = total_tg * (sum(ar_lens[:i]) / total_ar)
        lo, hi = prev + 1, n - (m - i)
        if lo > hi:
            hi = lo
        best_j, best_d = None, None
        for j in range(lo, min(hi, n) + 1):
            pos = spans[j][0] if j < n else len(text)
            if any(a < pos < b for a, b in prot):
                continue
            d = abs(cum[j] - target)
            if best_d is None or d < best_d:
                best_d, best_j = d, j
        if best_j is None:
            best_j = lo
        cuts.append(best_j)
        prev = best_j
    return cuts

def resplit_part(ar_blocks, tg_blocks):
    text = '\n'.join(b['text'].strip() for b in tg_blocks)
    n_ar = len(ar_blocks)
    if len(tg_blocks) == n_ar:
        return [b['text'].strip() for b in tg_blocks], 'ok'
    spans = merge_verses(text, unit_spans(text, n_ar))
    # حماية: الآيات والأقواس والاقتباسات ما تتقسمش من جوه
    prot = protected_spans(text)
    guard = 0
    while len(spans) < n_ar and guard < 400:
        guard += 1
        best = None
        for i, (a, b) in enumerate(spans):
            if b - a < 12:
                continue
            cuts = [(a, p0) for p0, _ in [(a, None)]]  # placeholder
            # الفراغات المسموحة جوه الوحدة = اللي بره مناطق الحماية
            blocked = [(max(a, p0), min(b, p1)) for p0, p1 in prot if p0 < b and a < p1]
            blocked.sort()
            free, cur = [], a
            for p0, p1 in blocked:
                if p0 > cur:
                    free.append((cur, p0))
                cur = max(cur, p1)
            if cur < b:
                free.append((cur, b))
            free = [f for f in free if f[1] - f[0] >= 12]
            if not free:
                continue
            f = max(free, key=lambda x: x[1] - x[0])
            if best is None or (f[1] - f[0]) > best[0]:
                best = (f[1] - f[0], i, f)
        if not best:
            break
        _, i, (fa, fb) = best
        a, b = spans[i]
        mid = fa + (fb - fa) // 2
        sp = text.rfind(' ', fa + 1, mid)
        if sp <= fa:
            sp = mid
        spans = spans[:i] + [(a, sp), (sp, b)] + spans[i + 1:]
    if len(spans) < n_ar:
        return None, 'وحدات أقل من بلوكات العربي'
    cuts = cut_points([len(b['text']) for b in ar_blocks], spans, text, prot)
    segs, prev = [], 0
    for c in cuts + [len(spans)]:
        a = spans[prev][0]
        b = spans[c - 1][1] if c > 0 else a
        segs.append(text[a:b].strip())
        prev = c
    if len(segs) != n_ar or any(not s for s in segs):
        return None, 'تقسيم فاشل'
    if any(seg.count(OR) != seg.count(CL) for seg in segs):
        return None, 'قطع جوه آية'
    joined = re.sub(r'\s+', '', ''.join(segs))
    orig = re.sub(r'\s+', '', text)
    if joined != orig:
        return None, 'النص اتغير'
    return segs, 'ok'

def run(book_path='books/risala-wahida.json', langs=None, apply=False):
    book = json.load(open(book_path, encoding='utf-8'))
    ar = book['locales']['ar']['parts']
    report = []
    for lang, loc in book['locales'].items():
        if lang == 'ar':
            continue
        if langs and lang not in langs:
            continue
        row = {'lang': lang, 'parts': [], 'ok': True}
        for pi, part in enumerate(loc['parts']):
            ar_blocks = ar[pi]['blocks'] if pi < len(ar) else []
            segs, why = resplit_part(ar_blocks, part['blocks'])
            row['parts'].append({'part': pi, 'ar': len(ar_blocks), 'tg': len(part['blocks']),
                                 'resplit': bool(segs), 'why': why})
            if segs is None:
                row['ok'] = False
            elif apply:
                part['blocks'] = [{'type': 'text', 'text': s} for s in segs]
        report.append(row)
    if apply:
        json.dump(book, open(book_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return report

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    apply = '--apply' in sys.argv
    rep = run(langs=args or None, apply=apply)
    for r in rep:
        bad = [p for p in r['parts'] if not p['resplit']]
        print(f"{r['lang']:4s} {'OK ' if not bad else 'FAIL'} " +
              ' '.join(f"{p['tg']}->{p['ar']}" for p in r['parts']))
        for p in bad:
            print('     part', p['part'], p['why'])
    json.dump(rep, open('tools/resplit_report.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
