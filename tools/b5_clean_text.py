#!/usr/bin/env python3
"""تنظيف نص PDF قبل التقطيع: أرقام صفحات، ترويسات، محارف تحكم، وصل الكلمات المقطوعة."""
import re, sys

BIDI = re.compile('[\u202a-\u202e\u2066-\u2069\u200e\u200f\u061c\u200b\u200c\u200d\ufeff]')
PAGENUM = re.compile(r'^\s*\d{1,4}\s*$')

def clean(path, out, drop_headers=()):
    txt = open(path, encoding='utf-8', errors='ignore').read()
    pages = txt.split('\f')
    newpages = []
    for pi, page in enumerate(pages):
        keep = []
        for l in page.split('\n'):
            s = l.strip()
            if PAGENUM.match(s):
                continue
            if s and any(s == h or (len(s) < 90 and h in s and len(h) > 8 and len(s) - len(h) < 12) for h in drop_headers):
                continue
            keep.append(l)
        seen = 0
        for i, l in enumerate(keep):
            if not l.strip():
                continue
            seen += 1
            if seen > 2:
                break
            m = re.match(r'^(\s*)(\d{1,4})\s+([A-Za-zÀ-ÿ\u0600-\u06FF\u0400-\u04FF\u0900-\u097F\u0E00-\u0E7F].*)$', l)
            if m and len(m.group(3)) > 3:
                keep[i] = m.group(1) + m.group(3)
        newpages.append('\n'.join(keep))
    txt = BIDI.sub('', '\f'.join(newpages)).replace('\f', '\n\n')
    txt = re.sub(r'([A-Za-zÀ-ÿ])-\n([a-zà-ÿ])', r'\1\2', txt)
    # تصليح الحروف الكبيرة المتباعدة (small caps) في العناوين
    for _ in range(4):
        txt = re.sub(r'\b([A-Z]) ([A-Z]{2,})\b', r'\1\2', txt)
    txt = re.sub(r'\bN °', 'N°', txt)
    # أرقام صفحات التصقت بأول السطر داخل المتن
    txt = re.sub(r'(?m)^(\s*)\d{1,3} (?=[a-zà-ÿ\u0600-\u06FF])', r'\1', txt)
    open(out, 'w', encoding='utf-8').write(txt)
    return txt

if __name__ == '__main__':
    t = clean(sys.argv[1], sys.argv[2], sys.argv[3:])
    print('cleaned', sys.argv[2], len(t), 'chars')
