#!/usr/bin/env python3
"""إعادة تقسيم نص لغة على حدود فقرات العربي: نفس عدد البلوكات لكل جزء،
والنص زي ما هو حرفيًا (تجميع/تقطيع بالجمل، مش حذف ولا تأليف).
الاستخدام: python3 tools/resplit.py [--apply] [lang ...]
"""
import json, re, sys

OR, CL = '\uFD3F', '\uFD3E'
SENT = re.compile(r'.+?(?:[.!?؟۔।…]["»”\)\]]*(?=\s|$)|$)', re.S)
CLAUSE = re.compile(r'(?<=[,،;؛])\s+')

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

def _balanced(t):
    """نفس منطق اختبار القبول: ترقيم القوائم (1) مش قوس مكسور."""
    import acceptance
    return not acceptance.unbalanced(t)

def cut_points(ar_lens, spans, text, prot=()):
    """نقط القطع: قريبة من نسب العربي + كل بلوك لازم يطلع متوازن الأقواس."""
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
        cands = sorted(range(lo, min(hi, n) + 1), key=lambda j: abs(cum[j] - target))
        chosen = None
        for j in cands:
            start_pos = spans[prev][0] if prev < n else len(text)
            pos = spans[j][0] if j < n else len(text)
            if any(a < pos < b for a, b in prot):
                continue
            if not _balanced(text[start_pos:pos]):
                continue
            chosen = j
            break
        if chosen is None:
            chosen = cands[0]
        cuts.append(chosen)
        prev = chosen
    return cuts

def _safe_cuts(block_text):
    """نقط قطع داخل بلوك بحيث النصين يفضلوا متوازنين."""
    out = []
    for m in re.finditer(r'(?<=[.!?؟۔।…])\s+|(?<=[,،;؛])\s+|(?<=[\)\]»”"])\s+', block_text):
        i = m.end()
        if 0 < i < len(block_text):
            if _balanced(block_text[:i]) and _balanced(block_text[i:]):
                out.append(i)
    return out

def resplit_part(ar_blocks, tg_blocks):
    """مطابقة عدد بلوكات العربي: دمج بلوكات (آمن) وتقسيم عند نقاط متوازنة."""
    texts = [b['text'].strip() for b in tg_blocks if b['text'].strip()]
    n_ar = len(ar_blocks)
    if not texts:
        return None, 'مفيش نص'
    if len(texts) == n_ar:
        return texts, 'ok'
    # 1) لو عندنا بلوكات أكتر: ندمج الأقرب لنسب العربي
    while len(texts) > n_ar:
        total_ar = sum(len(b['text']) for b in ar_blocks) or 1
        total = sum(len(t) for t in texts) or 1
        best_i, best_d = 0, None
        for i in range(len(texts) - 1):
            merged_len = len(texts[i]) + len(texts[i + 1])
            target_i = None
            acc = 0
            for k, b in enumerate(ar_blocks):
                acc += len(b['text'])
                if acc / total_ar * total >= sum(len(t) for t in texts[:i]):
                    target_i = k
                    break
            d = abs(merged_len - (len(ar_blocks[min(target_i or 0, n_ar - 1)]['text'])))
            if best_d is None or d < best_d:
                best_d, best_i = d, i
        texts = texts[:best_i] + [texts[best_i] + ' ' + texts[best_i + 1]] + texts[best_i + 2:]
    # 2) لو بلوكات أقل: نقسم أطول بلوك عند نقطة متوازنة
    guard = 0
    while len(texts) < n_ar and guard < 400:
        guard += 1
        cands = [(len(t), i) for i, t in enumerate(texts) if _safe_cuts(t)]
        if not cands:
            break
        _, i = max(cands)
        t = texts[i]
        cuts = _safe_cuts(t)
        mid = cuts[len(cuts) // 2]
        texts = texts[:i] + [t[:mid].strip(), t[mid:].strip()] + texts[i + 1:]
    if len(texts) != n_ar:
        return None, f'مش قادر أوصل لـ{n_ar} بلوكات (وصلت {len(texts)})'
    if any(not _balanced(t) for t in texts):
        return None, 'قوس مكسور بعد التقسيم'
    return texts, 'ok'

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
