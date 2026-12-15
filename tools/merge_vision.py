#!/usr/bin/env python3
"""يدمج لغة مبنية بالرؤية+OCR في كتاب ٣ بعد تنظيف النص وضبط العناوين والتحقق من النسب."""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
BOOK = os.path.join(HERE, '..', 'books', os.environ.get('BOOK_SLUG', 'risala-wahida') + '.json')


def source_has_zwj(lang):
    """هل محرف ZWNJ/ZWJ موجود في طبقة نص الـPDF الأصلي؟ (الأصل هو الحكم)"""
    try:
        import pymupdf
        d = pymupdf.open(f'/tmp/pdfbook/risala-wahida/{lang}.pdf')
        t = ''.join(pg.get_text() for pg in d)
        return (t.count('\u200c') + t.count('\u200d')) > 0
    except Exception:
        return False

def clean(t, keep=False):
    if keep:
        t = t.replace('\u200b', '').replace('\u200e', '').replace('\u200f', '')
    else:
        t = t.replace('\u200b', '').replace('\u200c', '').replace('\u200d', '').replace('\u200e', '').replace('\u200f', '')
    t = re.sub(r'^[\s\-–—\.·]{2,}', '', t)
    t = re.sub(r'[\.·]{4,}', '', t)
    t = re.sub(r'\s{2,}', ' ', t).strip()
    return t

JUNK = re.compile(r'(Page\s*\d+|\d{1,2}[.:]\d{2}\s*(AM|PM)|https?://|www\.|\bjust\.one\b|\bPDF\b)', re.I)
CJK = re.compile(r'[\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7a3]')

def junk(t, lang):
    if JUNK.search(t): return True
    if lang in ('zh', 'ja', 'ko'):
        if not CJK.search(t) and len(t) < 60: return True   # سطر لاتيني/أرقام قصير جوه نص صيني
    return False

def good(t, minlen=40):
    if len(t) < minlen: return False
    if len(t) < minlen * 2 and not re.search(r'[.!?:;。។।]$', t): return False
    return True

def short_title(t, fallback):
    t = clean(t)
    t = re.split(r'[.!?:;\n]', t)[0].strip()
    if len(t) > 70:
        t = t[:70].rsplit(' ', 1)[0]
    if '(' in t and ')' not in t:
        t = t[:t.index('(')].strip()
    return (t.rstrip(' -–—:,;') or fallback)


def page_of(text, pages_norm, start=0):
    """صفحة أول فقرة (1-based) بالبحث عن مقطع مميز منها في نص OCR"""
    k = re.sub(r'[^\w]+', '', text).lower()
    for L in (60, 40, 25):
        probe = k[:L]
        if len(probe) < 20: continue
        for i in range(max(0, start), len(pages_norm)):
            if probe in pages_norm[i]: return i + 1
    return None

def verify_boundaries(lang, parts, ch, tol=1):
    """كل جزء لازم يبدأ بين صفحة فصله وصفحة الفصل اللي بعده (مش داخل الفصل اللي بعده)"""
    import os
    cache = f'/tmp/ocr/{lang}/pages.json'
    if not os.path.exists(cache):
        return None, 'no-ocr-cache'
    pages = json.load(open(cache, encoding='utf-8'))
    pages_norm = [re.sub(r'[^\w]+', '', p).lower() for p in pages]
    bad = []
    for i, part in enumerate(parts):
        if not part['blocks'] or i >= len(ch):
            continue
        pg = page_of(part['blocks'][0]['text'], pages_norm, start=(ch[i].get('page') or 1) - 1)
        start = ch[i].get('page')
        nxt = ch[i + 1].get('page') if i + 1 < len(ch) else len(pages) + 1
        if pg is None:
            bad.append((i + 1, '?', start)); continue
        # صفحات فاضية (صور/فاصل) بين بداية الفصل وأول فقرة مقبولة
        empty_gap = all(len(pages[k - 1].strip()) < 30 for k in range(start, pg)) if start and pg > start else False
        if start and pg < start:
            bad.append((i + 1, pg, start))
        elif nxt and pg >= nxt and not empty_gap:
            bad.append((i + 1, pg, f'داخل الفصل اللي بعده ({nxt})'))
    return bad, 'ok'

def merge(lang, rebalance=False):   # الافتراضي: مفيش تحريك حدود — الحدود لازم تيجي من فصول المصدر
    keep_zwj = source_has_zwj(lang)
    if keep_zwj:
        print(lang, 'ZWNJ موجود في المصدر → هيتساب')
    res = json.load(open(f'/tmp/vparts/{lang}.json', encoding='utf-8'))
    if res.get('verdict') not in ('ok', 'fail'):
        print(lang, 'skip', res.get('verdict')); return False
    d = json.load(open(BOOK, encoding='utf-8'))
    ar = d['locales']['ar']['parts']
    arch = [sum(len(b['text']) for b in p['blocks']) for p in ar]
    parts = res['parts']
    minlen = 12 if lang in ('zh', 'ja', 'ko') else 40   # الجملة الصينية/اليابانية قصيرة بالحروف لكن كاملة
    # تنظيف
    for p in parts:
        out = []
        for b in p['blocks']:
            t = clean(b['text'], keep=keep_zwj)
            if good(t, minlen) and not junk(t, lang): out.append({'text': t})
        p['blocks'] = out
    # لو جزء طلع فاضي بسبب طول الفقرات، نعيده بحد أدنى أقل
    for i, p in enumerate(parts):
        if p['blocks']: continue
        raw = res['parts'][i]['blocks']
        alt = []
        for b in raw:
            t = clean(b['text'])
            if len(t) >= 15 and not junk(t, lang): alt.append({'text': t})
        p['blocks'] = alt
    # عناوين قصيرة من عناوين الفصول المكتشفة
    ch = res.get('chapters') or []
    for i, p in enumerate(parts):
        src = ch[i]['title'] if i < len(ch) else ar[i]['title']
        p['title'] = short_title(src, ar[i]['title'])
    # إعادة موازنة الحدود لو جزء صغير جدًا أو كبير جدًا
    if rebalance and len(parts) == len(ar):
        for _ in range(6):
            ratios = [sum(len(b['text']) for b in p['blocks']) / max(1, arch[i]) for i, p in enumerate(parts)]
            floor = 0.12 if lang in ('zh', 'ja', 'ko') else 0.2   # الصيني/الياباني/الكوري أكثف حروفًا من العربي
            lim = [8 if a < 600 else 6 for a in arch]
            bad = [i for i, r in enumerate(ratios) if r < floor or r > lim[i]]
            if not bad: break
            i = bad[0]
            if ratios[i] < floor and i + 1 < len(parts) and len(parts[i + 1]['blocks']) > 1:
                parts[i]['blocks'].append(parts[i + 1]['blocks'].pop(0))
            elif ratios[i] < floor and i + 1 >= len(parts) and i > 0 and len(parts[i - 1]['blocks']) > 1:
                while parts[i - 1]['blocks'] and sum(len(b['text']) for b in parts[i]['blocks']) / max(1, arch[i]) < floor and len(parts[i - 1]['blocks']) > 1:
                    parts[i]['blocks'].insert(0, parts[i - 1]['blocks'].pop())
            elif ratios[i] > lim[i] and i + 1 < len(parts):
                while parts[i]['blocks'] and sum(len(b['text']) for b in parts[i]['blocks']) / max(1, arch[i]) > lim[i] and len(parts[i]['blocks']) > 1:
                    parts[i + 1]['blocks'].insert(0, parts[i]['blocks'].pop())
            else:
                break
    ratios = [round(sum(len(b['text']) for b in p['blocks']) / max(1, arch[i]), 2) for i, p in enumerate(parts)]
    lim = [8 if a < 600 else 6 for a in arch]
    floor = 0.12 if lang in ('zh', 'ja', 'ko') else 0.2
    ok = len(parts) == len(ar) and all(p['blocks'] for p in parts) and all(floor <= r <= lim[i] for i, r in enumerate(ratios))
    print(lang, 'ratios', ratios, 'ok' if ok else 'FAIL')
    # الحدود من المصدر هي الحكم: لو الأجزاء مش فاضية وحدودها مطابقة، النسب مش شرط
    bad, st = verify_boundaries(lang, parts, ch if 'ch' in dir() else res.get('chapters') or [], tol=1)
    if len(parts)!=len(ar):
        print(lang, f'عدد الأجزاء {len(parts)} مش {len(ar)} — مرفوض'); return False
    if any(not p['blocks'] for p in parts):
        print(lang, 'جزء فاضي — مرفوض'); return False
    if bad is None:
        print(lang, 'boundaries: مش قادر أتحقق —', st); return False
    elif bad:
        print(lang, 'boundaries FAIL (part, page, chapter page):', bad)
        return False
    else:
        print(lang, 'boundaries ok')
    d['locales'][lang] = {'title': d['locales']['ar']['title'], 'parts': parts}
    json.dump(d, open(BOOK, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(lang, 'merged; locales', len(d['locales']))
    return True

if __name__ == '__main__':
    args = sys.argv[1:]
    reb = '--rebalance' in args
    for l in [a for a in args if not a.startswith('--')]:
        merge(l, rebalance=reb)
