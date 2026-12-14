#!/usr/bin/env python3
"""يستخرج متن كتاب من صفحة بيان الإسلام للغة معيّنة → JSON بأجزاء وبلوكات."""
import re, sys, json, html, subprocess

def fetch(url):
    out = subprocess.run(['curl','-sL','-A','Mozilla/5.0',url], capture_output=True, text=True).stdout
    return out

def inner_div(doc, div_id):
    i = doc.find(f'id="{div_id}"')
    if i < 0: return ''
    start = doc.find('>', i) + 1
    depth = 1; j = start
    for m in re.finditer(r'<(/?)div\b', doc[start:]):
        depth += -1 if m.group(1) else 1
        if depth == 0:
            j = start + m.start(); break
    return doc[start:j]

def clean(s):
    s = re.sub(r'<br\s*/?>', '\n', s)
    s = re.sub(r'<[^>]+>', '', s)
    s = html.unescape(s)
    s = s.replace('\u00ad','')
    s = re.sub(r'[ \t\u00a0]{2,}', ' ', s)
    s = re.sub(r'\s*\n\s*', ' ', s)
    return s.strip()

PROMO = re.compile(r'(islamhouse|twitter|facebook|instagram|youtube|t\.me/|www\.|https?://|©|all right|حقوق محفوظة|'
                   r'تحميل|تنزيل|Download|Télécharger|Descargar|باشقا تەرجىمىلەر|其它翻译|Други преводи)', re.I)

def blocks_of(doc):
    seg = inner_div(doc, 'full_description_content')
    out = []
    for m in re.finditer(r'<(h[1-6]|p|li)\b[^>]*>(.*?)</\1>', seg, re.S):
        tag = m.group(1); t = clean(m.group(2))
        if not t or len(t) < 2: continue
        if PROMO.search(t) and len(t) < 400: continue
        out.append((tag, t))
    return out

if __name__ == '__main__':
    lang, book_id, outpath = sys.argv[1], sys.argv[2], sys.argv[3]
    doc = fetch(f'https://byenah.com/{lang}/discover-islam/{book_id}')
    bl = blocks_of(doc)
    print(f'{lang}: {len(bl)} blocks, {sum(len(t) for _,t in bl)} chars')
    for tag,t in bl[:6]: print(f'  {tag}: {t[:80]}')
    json.dump(bl, open(outpath,'w',encoding='utf-8'), ensure_ascii=False, indent=1)
