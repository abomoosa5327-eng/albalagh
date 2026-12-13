import re,subprocess,statistics
DROP=re.compile(r'ISBN|©|All rights reserved|جميع الحقوق|حقوق الطبع|@|تغريدة|tweet|quranenc|byenah|Osoul|الأصول|فهرس|Índice|INDICE|Table of Contents|Contents|Sommaire|Inhalt|目次|목차|目录|Содержание|İçindekiler|المحتويات|DEDICATORIA|إهداء|Dedicatoria|Dédicace|Widmung',re.I)
PAGENO=re.compile(r'^\s*[\-–—]?\s*[\d\u0660-\u0669\u06f0-\u06f9]{1,3}\s*[\-–—]?\s*$')
INVIS=re.compile('[\u200b-\u200f\u202a-\u202e\ufeff\u2066-\u2069]')
END=re.compile(r'[.!?؟۔።।。:：]\s*$')
def extract(path):
    t=subprocess.run(['pdftotext','-layout',path,'-'],capture_output=True,text=True).stdout
    pages=t.split('\f')
    kept=[];dropped=0
    for p in pages:
        s=p.strip()
        if len(s)<120 or DROP.search(s[:400]): dropped+=1; continue
        kept.append(p)
    lines=[l.rstrip() for p in kept for l in p.split('\n')]
    from collections import Counter
    c=Counter(l.strip() for l in lines if l.strip())
    rep={l for l,n in c.items() if len(kept)>2 and n>=max(3,len(kept)*0.4) and len(l)<70}
    paras=[];buf=[]
    for p in kept:
        pl=[l for l in p.split('\n')]
        lens=[len(l.strip()) for l in pl if len(l.strip())>20]
        med=statistics.median(lens) if lens else 60
        for l in pl:
            s=l.strip()
            if not s or s in rep or PAGENO.match(INVIS.sub('',s)):
                if buf: paras.append(' '.join(buf)); buf=[]
                continue
            buf.append(s)
            if END.search(s) and len(s) < med*0.72:
                paras.append(' '.join(buf)); buf=[]
        if buf: paras.append(' '.join(buf)); buf=[]
    if buf: paras.append(' '.join(buf))
    paras=[re.sub(r'\s+',' ',x).strip() for x in paras if len(x.strip())>2]
    paras=[x for x in paras if not re.fullmatch(r'[\d\s\W]{1,6}', INVIS.sub('',x))]
    return paras,dropped,len(kept),len(pages)

SCRIPTS = {
 'latin': r'A-Za-z\u00c0-\u024f',
 'ethiopic': r'\u1200-\u137f',
 'bengali': r'\u0980-\u09ff',
 'sinhala': r'\u0d80-\u0dff',
 'thai': r'\u0e00-\u0e7f',
 'gujarati': r'\u0a80-\u0aff',
 'arabic': r'\u0600-\u06ff',
}
SCRIPT_OF = {
 'de':'latin','en':'latin','es':'latin','fr':'latin','it':'latin','nl':'latin','pt':'latin',
 'sv':'latin','cs':'latin','bs':'latin','hr':'latin','sq':'latin','hu':'latin','id':'latin',
 'sw':'latin','ha':'latin','vi':'latin','tr':'latin','uz':'latin','tl':'latin','yo':'latin',
 'om':'latin','ln':'latin','lg':'latin','rw':'latin','ak':'latin','bm':'latin',
 'am':'ethiopic','bn':'bengali','as':'bengali','si':'sinhala','th':'thai','gu':'gujarati',
 'ar':'arabic','ur':'arabic','ps':'arabic','ug':'arabic','ku':'arabic',
}

def script_ratio(text, script):
    rng = SCRIPTS.get(script, SCRIPTS['latin'])
    letters = re.findall(r'[^\W\d_]', text)
    if not letters: return 0.0
    ok = sum(1 for ch in letters if re.match('[' + rng + ']', ch))
    return ok / len(letters)

def trim_front(paras, lang, minlen=160, need=0.75):
    """يشيل الغلاف/بيانات النشر في أول الملف: بيبدأ من أول فقرة طويلة بلغة الملف."""
    script = SCRIPT_OF.get(lang, 'latin')
    for i, p in enumerate(paras):
        if len(p) >= minlen and script_ratio(p, script) >= need:
            return paras[i:], i
    return paras, 0

if __name__=='__main__':
    import sys
    for path in sys.argv[1:]:
        paras,dropped,kept,total=extract(path)
        print('==',path.split('/')[-1],f'pages {kept}/{total} paras {len(paras)} chars {sum(len(x) for x in paras)}')
        for x in paras[1:3]: print('   |',x[:80])
