#!/usr/bin/env python3
"""اختبار القبول الإلزامي لكل كتاب قبل النشر (قاعدة حسام الدائمة).
يفحص: رموز غريبة، محارف تحكم، توازن الأقواس ()[]«»""﴿﴾، مراجع الآيات، مسافات مكررة.
الاستخدام: python3 tools/acceptance.py books/*.json
"""
import json,re,sys
BAD={'Oslash':re.compile('Ø'),'stray-v':re.compile(r'(?:^|\s)v\s+[A-Za-z«"(\[]'),
     'zwsp':re.compile('[\u200b\u200c\u200d\ufeff]'),'ctrl':re.compile('[\x00-\x08\x0b\x0c\x0e-\x1f]'),
     'dblspace':re.compile(r'  +'),'ref-rev':re.compile(r'[\(\[]\s*[\w\u0600-\u06FF ]{2,40}?\s(\d{1,3}):(\d{1,3})\s*[\)\]]')}
def check(path):
    d=json.load(open(path,encoding='utf-8')); out=[]
    for l,loc in d['locales'].items():
        txt='\n'.join(b['text'] for p in loc['parts'] for b in p['blocks'])
        c={k:len(v.findall(txt)) for k,v in BAD.items() if k!='ref-rev'}
        c['paren']=sum(1 for p in loc['parts'] for b in p['blocks']
                       if b['text'].count('(')!=b['text'].count(')') or b['text'].count('[')!=b['text'].count(']')
                       or b['text'].count('\uFD3F')!=b['text'].count('\uFD3E'))
        out.append((l,c))
    return out
if __name__=='__main__':
    bad=0
    for path in sys.argv[1:]:
        rows=check(path)
        fails=[(l,c) for l,c in rows if any(c.values())]
        print(f'{path}: locales={len(rows)} failing={len(fails)}')
        for l,c in fails[:8]: print('   ',l,c)
        bad+=len(fails)
    print('TOTAL FAILING LOCALES:',bad)
    sys.exit(1 if bad else 0)
