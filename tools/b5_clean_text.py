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
        for i, l in enumerate(keep):
            m = re.match(r'^(\s*)(\d{1,4})\s+(\S.*)$', l)
            if m and abs(int(m.group(2)) - (pi + 1)) <= 3 and len(m.group(3)) > 3 and not re.match(r'^\d', m.group(3)):
                keep[i] = m.group(1) + m.group(3)
                break
        newpages.append('\n'.join(keep))
    txt = BIDI.sub('', '\f'.join(newpages))
    txt = re.sub(r'([A-Za-zÀ-ÿ])-\n([a-zà-ÿ])', r'\1\2', txt)
    open(out, 'w', encoding='utf-8').write(txt)
    return txt

if __name__ == '__main__':
    t = clean(sys.argv[1], sys.argv[2], sys.argv[3:])
    print('cleaned', sys.argv[2], len(t), 'chars')
