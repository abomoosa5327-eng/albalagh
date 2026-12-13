#!/usr/bin/env python3
"""تدقيق نظافة النصوص: يفحص كل بلوك في كل كتاب/لغة ويطلع مشاكل قابلة للإصلاح الميكانيكي."""
import json, glob, re, sys, unicodedata, collections

ISSUES = collections.OrderedDict()

def add(kind, loc, detail):
    ISSUES.setdefault(kind, []).append((loc, detail))

CTRL = re.compile('[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f\ufffd\ue000-\uf8ff]')
TAG  = re.compile(r'<(?!bdi|/bdi|span|/span)[a-zA-Z/][^>]{0,40}>')
ENT  = re.compile(r'&(?:amp|lt|gt|quot|nbsp|#\d+);')
DOUBLE_SP = re.compile(r'  +')
SPACE_BEFORE_PUNCT = re.compile(r'\s+[,.;:!?،؛؟]')
REPEAT = re.compile(r'\b(\w{2,})\s+\1\b', re.IGNORECASE)
BULLET = re.compile(r'^\s*(?:[•▪◦●■□◆◇‣⁃*·]|[-–—]\s)')
NUMDOT = re.compile(r'^\s*\d+[.)]\s*$')
ARABIC = re.compile('[\u0600-\u06ff]')
LATIN  = re.compile(r'[A-Za-z]')
CJK    = re.compile('[\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af]')
PAIRS  = {'(': ')', '[': ']', '«': '»', '“': '”', '﴿': '﴾'}

def brackets_ok(t):
    st = []
    for ch in t:
        if ch in PAIRS: st.append(ch)
        elif ch in PAIRS.values():
            if not st or PAIRS[st.pop()] != ch: return False
    return not st

def scan(book_file):
    b = json.load(open(book_file, encoding='utf-8'))
    bid = book_file.split('/')[-1].replace('.json', '')
    for lang, loc in b['locales'].items():
        for pi, part in enumerate(loc['parts']):
            if not part['blocks']:
                add('جزء فاضي', f'{bid}/{lang}/{pi+1}', '')
            for bi, blk in enumerate(part['blocks']):
                t = blk['text']; where = f'{bid}/{lang}/p{pi+1}/b{bi+1}'
                if not t.strip(): add('بلوك فاضي', where, repr(t[:40]))
                if CTRL.search(t): add('حروف تحكم/PUA', where, repr(CTRL.findall(t)[:3]))
                if TAG.search(t): add('وسم HTML غريب', where, TAG.search(t).group(0))
                if ENT.search(t): add('كيان HTML', where, ENT.findall(t)[:3])
                if DOUBLE_SP.search(t): add('مسافتين ورا بعض', where, repr(DOUBLE_SP.search(t).group(0)))
                if SPACE_BEFORE_PUNCT.search(t): add('مسافة قبل ترقيم', where, repr(t[max(0,SPACE_BEFORE_PUNCT.search(t).start()-15):SPACE_BEFORE_PUNCT.search(t).end()+5]))
                if REPEAT.search(t): add('كلمة مكررة', where, REPEAT.search(t).group(0))
                if BULLET.match(t): add('نقطة/شرطة في أول البلوك', where, repr(t[:30]))
                if NUMDOT.match(t): add('سطر رقم لوحده', where, repr(t[:20]))
                if not brackets_ok(t): add('أقواس غير متوازنة', where, repr(t[:60]))
                stripped = re.sub(r'<[^>]+>', '', t)
                if len(stripped) > 12 and lang != 'ar' and ARABIC.search(stripped):
                    # العربية مسموحة في الآيات والتعريبات فقط
                    if '﴿' not in t and '(صلى الله عليه وسلم)' not in t and '(سبحانه وتعالى)' not in t and not re.search(r'[\u0600-\u06ff]{4,}\s*[:：]', t):
                        add('عربي جوه لغة تانية', where, repr(stripped[:50]))
                if lang == 'ar' and LATIN.search(stripped) and len(LATIN.findall(stripped)) > 8:
                    add('لاتيني جوه العربي', where, repr(stripped[:50]))

for f in sorted(glob.glob('books/*.json')):
    scan(f)

total = sum(len(v) for v in ISSUES.values())
for kind, items in ISSUES.items():
    by_lang = collections.Counter(w.split('/')[1] for w, _ in items)
    print(f'\n== {kind}: {len(items)}')
    print('   لغات:', dict(by_lang.most_common(8)))
    for w, d in items[:4]:
        print(f'   - {w}: {d}')
print(f'\nTOTAL ISSUES: {total}')
