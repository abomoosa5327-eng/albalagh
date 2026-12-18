#!/usr/bin/env python3
"""اختبار القبول الإلزامي لكل كتاب قبل النشر (قاعدة حسام الدائمة).
يفحص: رموز غريبة، محارف تحكم، توازن الأقواس ()[]﴿﴾، مسافات مكررة.
الاستخدام: python3 tools/acceptance.py books/*.json
exit 1 لو فيه أي لغة فيها خطأ واحد.
"""
import json,re,sys

# قوائم الترقيم في الأصل مكتوبة "1)" — مش خطأ أقواس (أرقام لاتينية أو هندية أو خميرية ១) وغيرها)
DIG='0-9\u0660-\u0669\u06f0-\u06f9\u0966-\u096f\u09e6-\u09ef\u0a66-\u0a6f\u0ae6-\u0aef\u0b66-\u0b6f\u0be6-\u0bef\u0c66-\u0c6f\u0ce6-\u0cef\u0d66-\u0d6f\u0e50-\u0e59\u0ed0-\u0ed9\u17e0-\u17e9'
LIST=re.compile(r'(?:^|(?<=[\s;؛,،]))([' + DIG + r']{1,2})\)(?=\s)')
LISTSTART=re.compile(r'^([' + DIG + r']{1,2})\)')
# لغات بتستخدم حرف v ككلمة (التشيكي وغيره): ممنوع نعتبره رمز غريب
LATIN_V={'cs','sk','pl','sl','hr','bs','sv','tr','vi','hu','ro','sq','de','nl','en','es','pt','fr','it','id','sw','ha','uz','tl','yo','om','ln','lg','rw','ak','bm','af','da','no','fi','et','lv','lt','ca','gl','eu','mt','is','cy','ga'}
BAD={'Oslash':re.compile('\u00d8'),
     'zwsp':re.compile('[\u200b\u200c\u200d\ufeff]'),
     'ctrl':re.compile('[\x00-\x08\x0b\x0c\x0e-\x1f]'),
     'dblspace':re.compile(r'  +')}
# Ø حرف نرويجي/دنماركي أصلي مش رمز ترميز فاسد
OSLASH_OK={'no','da','fo'}
STRAYV=re.compile(r'(?:^|\s)v\s+[A-Za-z«"(\[]')
PAIRS={')':'(',']':'[','\uFD3E':'\uFD3F'}

def _balanced(t):
    st=[]
    for ch in t:
        if ch in '([' or ch=='\uFD3F': st.append(ch)
        elif ch in PAIRS:
            if st and st[-1]==PAIRS[ch]: st.pop()
            else: return False
    return not st

def unbalanced(t):
    """بلوك فيه قوس مش متوازن. الترقيم (1) مستثنى: بنقبل البلوك لو اتوازن بعد شيل ترقيم القوائم."""
    if _balanced(t): return False
    return not _balanced(LIST.sub(lambda m:m.group(1)+' ', LISTSTART.sub(lambda m:m.group(1)+' ',t)))

def check(path):
    d=json.load(open(path,encoding='utf-8')); out=[]
    for l,loc in d['locales'].items():
        blocks=[b['text'] for p in loc['parts'] for b in p['blocks']]
        txt='\n'.join(blocks)
        c={k:len(v.findall(txt)) for k,v in BAD.items()}
        if l in OSLASH_OK: c['Oslash']=0
        if l not in LATIN_V: c['stray-v']=len(STRAYV.findall(txt))
        # توازن الأقواس: بلوك مش متوازن يُقبل لو اتوازن مع اللي بعده (اقتباس ممتد) — مع استثناء ترقيم القوائم
        part_bad=0
        for part in loc['parts']:
            bs=[b['text'] for b in part['blocks']]
            i=0
            while i < len(bs):
                t=bs[i]
                if unbalanced(t):
                    joined=t
                    ok=False
                    for j in range(i+1, min(i+3, len(bs))):
                        joined = joined + ' ' + bs[j]
                        if not unbalanced(joined): ok=True; i=j; break
                    if not ok: part_bad+=1
                i+=1
        c['paren']=part_bad
        out.append((l,c))
    return out

if __name__=='__main__':
    bad=0
    for path in sys.argv[1:]:
        rows=check(path)
        fails=[(l,c) for l,c in rows if any(c.values())]
        print(f'{path}: locales={len(rows)} failing={len(fails)}')
        for l,c in fails[:8]: print('   ',l,{k:v for k,v in c.items() if v})
        bad+=len(fails)
    print('TOTAL FAILING LOCALES:',bad)
    sys.exit(1 if bad else 0)
