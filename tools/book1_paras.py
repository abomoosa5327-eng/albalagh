#!/usr/bin/env python3
"""يستخرج فقرات PDF «الإسلام دين رسل الله» (٨ فقرات) بدمج الكتل حتى نهاية الجملة."""
import pymupdf, re, sys, json

JUNK = re.compile(r'(byenah\.com|islamhouse|https?://|^\*+$|^\d{1,3}$|v\d+\.\d+|'
                  r'اللَّجْنَة|العِلْمِيَّة|جمعية|خِدْمَةِ|videnskabelige|Komit[eé]|Committee|'
                  r'^\W{0,3}$|الإِسْلاَمُ دِينُ|دين رسل الله\s*$|Islam dini|دﻳﻦ رﺳﻞ اﻟﻠﻪ)', re.I)
END = re.compile(r'[.۔।။!?؟:؛…]["”»)\]\s]*$')

def blocks(pdf):
    doc = pymupdf.open(pdf)
    out = []
    for pg in doc:
        for b in pg.get_text('blocks'):
            t = re.sub(r'\s+', ' ', b[4]).strip()
            if not t or len(t) < 12: continue
            if JUNK.search(t): continue
            out.append(t)
    return out

def paragraphs(pdf, minlen=100):
    bs = blocks(pdf)
    merged, cur = [], ''
    for b in bs:
        cur = (cur + ' ' + b).strip() if cur else b
        if END.search(cur) and len(cur) > minlen:
            merged.append(cur); cur = ''
    if cur.strip(): merged.append(cur.strip())
    return [p for p in merged if len(p) > minlen]

if __name__ == '__main__':
    ar = [334,110,449,278,296,262,231,210]
    arn = [x/sum(ar) for x in ar]
    for f in sys.argv[1:]:
        ps = paragraphs(f)
        lang = f.split('/')[-1][:-4]
        if len(ps) == 8:
            ln = [len(x) for x in ps]; n=[x/sum(ln) for x in ln]
            dev = max(abs(a-b) for a,b in zip(n,arn))
            print(f'{lang:4s} 8  dev {dev:.3f} lens {ln}')
        else:
            print(f'{lang:4s} {len(ps)}  <-- count mismatch  lens {[len(x) for x in ps]}')
