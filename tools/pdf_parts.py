#!/usr/bin/env python3
"""تقطيع كتاب PDF على فصوله عبر أحجام الخط (PyMuPDF) — بدل تخمين العناوين النصية."""
import pymupdf, re, json, sys, os

BIDI = re.compile('[\u202a-\u202e\u2066-\u2069\u200e\u200f\u061c\u200b-\u200d\ufeff\ue000-\uf8ff]')
PAGENUM = re.compile(r'^\s*\d{1,4}\s*$')
NUMHEAD = re.compile(r'^\s*(\d{1,2})\s*[-.)]\s*(.+)$')

def clean(t):
    t = BIDI.sub('', t)
    t = re.sub(r'\(\s*\d{1,3}\s*\)', '', t)
    t = re.sub(r'-\n([a-zà-ÿ])', r'\1', t)
    t = re.sub(r'\s*\n\s*', ' ', t)
    t = re.sub(r'\s{2,}', ' ', t)
    t = re.sub(r'\s+([.،؛:؟!])', r'\1', t)
    return t.strip()

def heading_spans(doc):
    """أكبر حجم خط يُستخدم في عناوين الفصول"""
    hist = {}
    spans = []
    for pno in range(doc.page_count):
        d = doc[pno].get_text('dict')
        for b in d['blocks']:
            for l in b.get('lines', []):
                for s in l['spans']:
                    t = s['text'].strip()
                    if not t: continue
                    sz = round(s['size'], 1)
                    hist[sz] = hist.get(sz, 0) + len(t)
                    spans.append((pno + 1, sz, t, b['bbox'][1]))
    if not spans: return [], []
    body = max(hist.items(), key=lambda x: x[1])[0]
    cand = sorted({sz for sz in hist if sz > body + 2}, reverse=True)
    return cand, spans

def chapters(doc, want=6):
    cand, spans = heading_spans(doc)
    for sz in cand:
        heads = []
        for pno, s, t, y in spans:
            if s != sz: continue
            if len(t) < 4: continue
            heads.append((pno, t))
        # اجمع سطور العنوان المتتالية على نفس الصفحة
        merged = []
        for pno, t in heads:
            if merged and merged[-1][0] == pno:
                merged[-1] = (pno, merged[-1][1] + ' ' + t)
            else:
                merged.append((pno, t))
        if len(merged) >= want:
            return merged, sz
    return [], None

def norm_key(t):
    t = re.sub(r'[^\w\u0600-\u06FF]+', '', t)
    return t.lower()

def toc_heads(doc, want):
    """احتياطي: فهرس مطبوع فيه نقاط وأرقام صفحات، ونلاقي كل عنوان في المتن"""
    full = []
    for pno in range(doc.page_count):
        full.append(doc[pno].get_text('text'))
    text = '\n'.join(full)
    ents = []
    for m in re.finditer(r'^(.*?)[\s.]{4,}\s*(\d{1,3})\s*$', text, re.M):
        title = re.sub(r'\s+', ' ', m.group(1)).strip(' .')
        if len(title) < 6: continue
        ents.append(title)
    seen = []
    for t in ents:
        k = norm_key(t)
        if k and k not in [norm_key(x) for x in seen]:
            seen.append(t)
    heads = []
    for title in seen:
        k = norm_key(title)[:28]
        if len(k) < 8: continue
        for pno, ptxt in enumerate(full):
            if k in norm_key(ptxt):
                heads.append((pno + 1, title)); break
        if len(heads) >= want: break
    return heads

def build(pdf, want=6):
    doc = pymupdf.open(pdf)
    heads, sz = chapters(doc, want)
    if not heads:
        heads = toc_heads(doc, want)
        sz = 'toc'
        if not heads: return None, 'no-headings'
    # اختر أول ٦ عناوين بعد صفحة الغلاف/المقدمة
    hs_all = [h for h in heads if len(h[1]) > 8]
    first = next((i for i, h in enumerate(hs_all) if NUMHEAD.match(h[1])), 0)
    hs = hs_all[first:first + want]
    if len(hs) < want: return None, f'heads-{len(hs)}'
    pages = [h[0] for h in hs]
    parts = []
    for i, (pno, title) in enumerate(hs):
        end = pages[i + 1] if i + 1 < len(pages) else doc.page_count + 1
        blocks = []
        for p in range(pno - 1, min(end - 1, doc.page_count)):
            txt = doc[p].get_text('text')
            for para in re.split(r'\n\s*\n', txt):
                c = clean(para)
                if len(c) < 40: continue
                if PAGENUM.match(c): continue
                if re.search(r'\.{5,}\s*\d{1,3}\s*$', c): continue      # سطر فهرس
                c = re.sub(r'^\d{1,4}\s+', '', c)                          # رقم صفحة ملتصق
                blocks.append(c)
        # احذف عنوان الفصل من أول بلوك
        if blocks and blocks[0].startswith(clean(title)[:20]):
            blocks = blocks[1:]
        parts.append({'title': title.strip(), 'blocks': blocks, 'pages': [pno, end - 1]})
    return parts, f'font-{sz}'

if __name__ == '__main__':
    for lang in sys.argv[1:]:
        pdf = f'pdfs/b5/{lang}.pdf'
        if not os.path.exists(pdf): print(lang, 'no-pdf'); continue
        parts, how = build(pdf)
        if not parts: print(f'{lang}: {how}'); continue
        print(f'{lang}: {how} parts={len(parts)} blocks={sum(len(p["blocks"]) for p in parts)}')
        for p in parts: print(f'   p{p["pages"][0]}-{p["pages"][1]} | {p["title"][:50]} | blocks {len(p["blocks"])}')
