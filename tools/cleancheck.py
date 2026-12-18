#!/usr/bin/env python3
"""فحص نظافة آلي لكل نسخة كتاب-لغة. يعطي PASS/FAIL مع أسباب قابلة للإصلاح."""
import json, glob, re, sys, collections

CTRL = re.compile('[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f\ufffd\ue000-\uf8ff\u200e\u200f\u202a-\u202e]')
TAG  = re.compile(r'<(?!bdi|/bdi)[a-zA-Z/][^>]{0,40}>')
# استثناء معتمد من المستخدم (2026-12-15): علامات تنصيص مطبوعة في المصدر على شكل «<<نص>>»
# أو «>>نص<<» (الباسكية مثلاً). بتتشال قبل فحص الوسوم، وده بيسيب أي HTML حقيقي مكشوف.
QUOTE_PAIR = re.compile(r'<<[^<>]{1,200}>>|>>[^<>]{1,200}<<')
ENT  = re.compile(r'&(?:amp|lt|gt|quot|nbsp|#\d+);')
DBL  = re.compile(r'[^\S\n]{2,}')
SP   = re.compile(r'\s+[,.;،؛]')
LIST = re.compile(r'^\s*(?:[-•*–]\s*)?\(?\d{1,3}\)\s*')
WARN_PAIRS = {'(': ')', '[': ']', '«': '»', '“': '”'}
def warn_bal(t):
    t = re.sub(r'\d{1,3}\)', '', t)
    st=[]
    for ch in t:
        if ch in WARN_PAIRS: st.append(ch)
        elif ch in WARN_PAIRS.values():
            if not st or WARN_PAIRS[st.pop()]!=ch: return False
    return not st
MOJI = re.compile(r'(Ã[\u00a0-\u00bf\u2013-\u2122]|â€[\u0099\u009c\u009d\u2018-\u201d\u2122]|Ð[\u0080-\u00bf]|Ñ[\u0080-\u00bf])')
PAIRS = {'﴿': '﴾'}
def bal(t):
    t = LIST.sub('', t)
    st=[]
    for ch in t:
        if ch in PAIRS: st.append(ch)
        elif ch in PAIRS.values():
            if not st or PAIRS[st.pop()]!=ch: return False
    return not st

def check_book(path):
    b=json.load(open(path,encoding='utf-8'))
    slug=b['slug']; res={}
    for lang,loc in b['locales'].items():
        probs=[]; warns_list=[]
        parts=loc.get('parts') or []
        if not parts: probs.append('مفيش أجزاء')
        for pi,p in enumerate(parts):
            if not p.get('blocks'): probs.append(f'جزء {pi+1} فاضي')
            for bi,blk in enumerate(p.get('blocks') or []):
                t=blk.get('text') or ''
                where=f'p{pi+1}b{bi+1}'
                if not t.strip(): probs.append(f'{where}: بلوك فاضي')
                if CTRL.search(t): probs.append(f'{where}: حرف تحكم/PUA')
                if TAG.search(QUOTE_PAIR.sub(' ', t)): probs.append(f'{where}: وسم HTML')
                if ENT.search(t): probs.append(f'{where}: كيان HTML')
                if DBL.search(t): probs.append(f'{where}: مسافتين')
                if SP.search(t): warns_list.append(f'{where}: مسافة قبل ترقيم')
                if MOJI.search(t): probs.append(f'{where}: ترميز بايظ')
                if not bal(t): probs.append(f'{where}: أقواس غير متوازنة')
        warns=0
        for p in parts:
            for blk in (p.get('blocks') or []):
                if not warn_bal(blk.get('text') or ''): warns+=1
        res[lang]={'ok': not probs, 'problems': probs[:6], 'n': len(probs), 'warns': warns + len(warns_list)}
    return slug, res

tot_ok=tot=0
for f in sorted(glob.glob('books/*.json')):
    slug,res=check_book(f)
    ok=sum(1 for v in res.values() if v['ok']); n=len(res)
    tot_ok+=ok; tot+=n
    print(f'{slug:26s} PASS {ok}/{n}   FAIL {n-ok}')
    for lang,v in res.items():
        if not v['ok']: print(f'    {lang}: {v["n"]} مشكلة | {v["problems"][:3]}')
    w=sum(v.get('warns',0) for v in res.values())
    print(f'   (تحذيرات أقواس/اقتباس مش مؤثرة على النتيجة: {w} بلوك)')
print(f'TOTAL PASS {tot_ok}/{tot}')
