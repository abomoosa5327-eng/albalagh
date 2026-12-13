#!/usr/bin/env python3
"""تنظيف ميكانيكي آمن للنصوص: فراغات زايدة، مسافة قبل ترقيم، محارف صفرية، نهايات أسطر."""
import json, glob, re, sys, collections

ZW = re.compile('[\u200b\u200c\u200d\u2060\ufeff]')
SP_BEFORE = re.compile(r'(\S)[ \t]+([,.;،؛])')
SP_AFTER_OPEN = re.compile(r'([«“‘\uFD3F\(\[])[ \t]+')
SP_BEFORE_CLOSE = re.compile(r'[ \t]+([»”’\uFD3E\)\]])')
MULTI_SP = re.compile(r'[ \t]{2,}')
MULTI_NL = re.compile(r'\n{3,}')
WS_EDGE = re.compile(r'^[ \t]+|[ \t]+$', re.M)

def fix(t):
    o = t
    t = ZW.sub('', t)
    t = MULTI_SP.sub(' ', t)
    t = SP_BEFORE.sub(r'\1\2', t)
    t = SP_AFTER_OPEN.sub(r'\1', t)
    t = SP_BEFORE_CLOSE.sub(r'\1', t)
    t = MULTI_NL.sub('\n\n', t)
    t = WS_EDGE.sub('', t)
    return t.strip(), (t != o)

def main(apply=False):
    total = 0
    for f in sorted(glob.glob('books/*.json')):
        b = json.load(open(f, encoding='utf-8'))
        changed = 0; langs = collections.Counter()
        for lang, loc in b['locales'].items():
            for p in loc.get('parts', []):
                if p.get('title'):
                    p['title'], ch = fix(p['title'])
                    if ch: changed += 1; langs[lang] += 1
                for blk in p.get('blocks', []):
                    if blk.get('text'):
                        blk['text'], ch = fix(blk['text'])
                        if ch: changed += 1; langs[lang] += 1
            if loc.get('title'):
                loc['title'], ch = fix(loc['title'])
                if ch: changed += 1
        print(f'{b["slug"]:26s} بلوكات اتظفت: {changed}  | لغات: {len(langs)}')
        total += changed
        if apply and changed:
            json.dump(b, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('TOTAL cleaned blocks:', total)
    return total

main('--apply' in sys.argv)
