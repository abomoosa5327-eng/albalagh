#!/usr/bin/env python3
"""يبني لغات كتاب «الإسلام دين رسل الله» من PDF:
- عنوان الكتاب من سطر العنوان في المصدر
- 8 فقرات (بنية العربي) مع شيل الترويسة المتكررة
- عناوين الأجزاء: ترجمة مسجَّلة (المصدر مافيهوش عناوين) من /tmp/b1titles.json"""
import pymupdf, re, json, os, sys
from collections import Counter

JUNK = re.compile(r'(byenah\.com|islamhouse|https?://|^\*+$|^\d{1,3}$|v\d+\.\d+|'
                  r'اللَّجْنَة|العِلْمِيَّة|جمعية|خِدْمَةِ|videnskabelige|Komit[eé]|Committee|'
                  r'^\W{0,3}$|الإِسْلاَمُ دِينُ|دﻳﻦ رﺳﻞ اﻟﻠﻪ)', re.I)
END = re.compile(r'[.۔।။!?؟:؛…]["”»)\]\s]*$')
AR = re.compile('[\u0600-\u06FF]')
AR_SHAPE = [334,110,449,278,296,262,231,210]
TITLE_OVERRIDE = {'kmr': 'ئیسالم ئایینێ پێغەمبەرێن خودێیە'}   # سطر العنوان في ص2 (سطر ص1 معكوس حرفيًا)

def lines_of(pdf):
    doc = pymupdf.open(pdf); out = []
    for pi, pg in enumerate(doc):
        for b in pg.get_text('dict')['blocks']:
            for ln in b.get('lines', []):
                t = ''.join(s['text'] for s in ln['spans']).strip()
                if not t: continue
                size = max(s['size'] for s in ln['spans'])
                out.append((pi, size, re.sub(r'\s+', ' ', t)))
    return out

def source_title(pdf, lang=''):
    if lang in TITLE_OVERRIDE: return TITLE_OVERRIDE[lang]
    L = lines_of(pdf)
    if not L: return ''
    cands = [(pi, s, t) for pi, s, t in L[:80]
             if len(AR.findall(t))/max(1,len(t)) < 0.2 and len(t) > 3 and not JUNK.search(t)]
    if not cands: return ''
    best = max(s for _, s, _ in cands)
    lines = [t for pi, s, t in cands if s >= best - 0.6]
    # لو العنوان مقطوع على كذا سطر، نجمعهم بترتيب ظهورهم
    return re.sub(r'\s+', ' ', ' '.join(lines)).strip(' .')

def blocks(pdf):
    doc = pymupdf.open(pdf); out = []
    for pg in doc:
        for b in pg.get_text('blocks'):
            t = re.sub(r'\s+', ' ', b[4]).strip()
            if not t or len(t) < 12 or JUNK.search(t): continue
            out.append(t)
    return out

def norm(s): return re.sub(r'\W+', ' ', s.lower()).strip()

def strip_headers(bs, title):
    """يشيل ترويسة العنوان المتكررة (بأي نافذة من كلمات العنوان) من بداية/وسط الكتل"""
    tw = norm(title).split()
    pats = set()
    for n in range(len(tw), 2, -1):
        for i in range(0, len(tw) - n + 1):
            pats.add(' '.join(tw[i:i+n]))
    pats = sorted(pats, key=len, reverse=True)
    out = []
    for b in bs:
        nb = norm(b)
        for p in pats:
            if len(p.split()) >= 3 and nb.startswith(p):
                # شيل نفس عدد الحروف من النص الأصلي
                words = b.split()
                k = len(p.split())
                b = ' '.join(words[k:]).strip()
                nb = norm(b)
                break
        out.append(b)
    return out

def paragraphs(pdf, title='', minlen=100):
    bs = blocks(pdf)
    i = 0
    while i < len(bs) and len(bs[i]) < minlen: i += 1
    bs = strip_headers(bs[i:], title)
    merged, cur = [], ''
    for b in bs:
        cur = (cur + ' ' + b).strip() if cur else b
        if END.search(cur) and len(cur) > minlen:
            merged.append(cur); cur = ''
    if cur.strip(): merged.append(cur.strip())
    return [p for p in merged if len(p) > minlen]

def shape_dev(ps):
    ln = [len(x) for x in ps]; n = [x/sum(ln) for x in ln]; a=[x/sum(AR_SHAPE) for x in AR_SHAPE]
    return max(abs(x-y) for x, y in zip(n, a))

def build(lang, pdf, titles, maxdev=0.12):
    title = source_title(pdf, lang)
    ps = paragraphs(pdf, title)
    if len(ps) != 8: return None, f'{len(ps)} paragraphs'
    dev = shape_dev(ps)
    if dev > maxdev: return None, f'shape dev {dev:.3f}'
    if len(titles) != 8: return None, 'titles missing'
    return {'title': title, 'parts': [{'title': titles[i], 'blocks': [{'text': ps[i]}]} for i in range(8)]}, f'ok dev {dev:.3f}'

if __name__ == '__main__':
    cache = json.load(open('/tmp/b1titles.json', encoding='utf-8'))
    pdir = '/tmp/pdfbook/islam-din-rusul-allah'
    for lang in sys.argv[1:]:
        res, msg = build(lang, f'{pdir}/{lang}.pdf', cache.get(lang, []))
        print(f'{lang:4s} {msg}')
        if res:
            print('     title:', res['title'][:70])
            for i, p in enumerate(res['parts']): print(f'     {i+1}: {p["blocks"][0]["text"][:70]!r}')
            json.dump(res, open(f'/tmp/b1_{lang}.json','w',encoding='utf-8'), ensure_ascii=False, indent=1)
