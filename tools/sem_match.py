#!/usr/bin/env python3
"""مطابقة دلالية فقرة-بفقرة: العربي مرجع، واللغة التانية تتطابق عليه بمثبّتات
(مراجع الآيات + الأرقام + الترتيب) لأن النص نفسه بلغة تانية.
الاستخدام: python3 tools/sem_match.py [lang ...]
"""
import json, re, sys, unicodedata

OR, CL = '\uFD3F', '\uFD3E'
NUM = re.compile(r'\d{1,3}')
QREF = re.compile(r'(\d{1,3})\s*:\s*(\d{1,3})')

def anchors(text):
    """أرقام البلوك + مراجع (سورة:آية) جوه الأقواس المزخرفة."""
    nums = set(int(x) for x in NUM.findall(text))
    q = set()
    for m in re.finditer(OR + r'([\s\S]*?)' + CL, text):
        seg = m.group(1)
        tail = text[m.end():m.end() + 40]
        r = QREF.search(seg) or QREF.search(tail)
        if r:
            q.add((int(r.group(1)), int(r.group(2))))
    return nums, q

def blocks(parts):
    return [(pi, bi, b['text']) for pi, p in enumerate(parts) for bi, b in enumerate(p['blocks'])]

def score(a, b):
    """تشابه المثبّتات: مراجع الآيات أقوى من الأرقام العادية."""
    na, qa = anchors(a)
    nb, qb = anchors(b)
    s = 0.0
    if qa and qb:
        s += 3.0 * len(qa & qb)
        s -= 1.0 * len(qa ^ qb)
    if na and nb:
        s += 0.6 * len(na & nb) - 0.15 * len(na ^ nb)
    return s

def align(ar_parts, tg_parts):
    A, B = blocks(ar_parts), blocks(tg_parts)
    # نفس الجزء أولًا، وبعدين كل الأجزاء كاحتياط
    out = []
    for pi, bi, text in A:
        cands = [j for j, (pj, bj, _) in enumerate(B) if pj == pi]
        best, bj = None, None
        for j in cands:
            s = score(text, B[j][2])
            if best is None or s > best:
                best, bj = s, j
        if best is None or best <= 0:
            out.append({'part': pi, 'block': bi, 'match': None, 'score': 0.0})
        else:
            out.append({'part': pi, 'block': bi, 'match': bj, 'score': round(best, 2)})
    return out

def report(lang, book, sample=10):
    ar = book['locales']['ar']['parts']
    tg = book['locales'][lang]['parts']
    rows = align(ar, tg)
    B = blocks(tg)
    # عيّنة: بلوكات العربي اللي فيها مرجع قرآني
    withref = [r for r in rows if anchors(blocks(ar)[rows.index(r)][2])[1]]
    pick = withref[:sample] if len(withref) >= sample else rows[:sample]
    ok = bad = none = 0
    details = []
    for r in pick:
        if r['match'] is None:
            none += 1; details.append((r['part'], r['block'], 'لا مقابل', '')); continue
        pi, bi, text = blocks(ar)[rows.index(r)]
        tgt = B[r['match']][2]
        qa = anchors(text)[1]; qb = anchors(tgt)[1]
        good = bool(qa) and qa == qb
        ok += good; bad += (not good)
        details.append((r['part'], r['block'], 'مطابق' if good else 'مختلف', f'{qa} vs {qb}'))
    return {'lang': lang, 'ar_blocks': len(rows), 'tg_blocks': len(B),
            'matched': sum(1 for r in rows if r['match'] is not None),
            'sample_ok': ok, 'sample_bad': bad, 'sample_none': none, 'details': details}

if __name__ == '__main__':
    book = json.load(open('books/risala-wahida.json', encoding='utf-8'))
    langs = sys.argv[1:] or [l for l in book['locales'] if l != 'ar']
    out = []
    for l in langs:
        r = report(l, book)
        out.append(r)
        print(f"{l:4s} ar={r['ar_blocks']:3d} tg={r['tg_blocks']:3d} matched={r['matched']:3d} "
              f"عيّنة: مطابق {r['sample_ok']} / مختلف {r['sample_bad']} / بلا مقابل {r['sample_none']}")
        for d in r['details']:
            print('     ', d)
    json.dump(out, open('tools/sem_match_report.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
