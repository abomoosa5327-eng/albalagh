import re,subprocess,statistics
DROP=re.compile(r'ISBN|©|All rights reserved|جميع الحقوق|حقوق الطبع|@|تغريدة|tweet|quranenc|byenah|Osoul|الأصول|فهرس|Índice|INDICE|Table of Contents|Contents|Sommaire|Inhalt|目次|목차|目录|Содержание|İçindekiler|المحتويات|DEDICATORIA|إهداء|Dedicatoria|Dédicace|Widmung',re.I)
PAGENO=re.compile(r'^\s*[\-–—]?\s*\d{1,3}\s*[\-–—]?\s*$')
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
            if not s or s in rep or PAGENO.match(s):
                if buf: paras.append(' '.join(buf)); buf=[]
                continue
            buf.append(s)
            if END.search(s) and len(s) < med*0.72:
                paras.append(' '.join(buf)); buf=[]
        if buf: paras.append(' '.join(buf)); buf=[]
    if buf: paras.append(' '.join(buf))
    paras=[re.sub(r'\s+',' ',x).strip() for x in paras if len(x.strip())>2]
    return paras,dropped,len(kept),len(pages)
if __name__=='__main__':
    import sys
    for path in sys.argv[1:]:
        paras,dropped,kept,total=extract(path)
        print('==',path.split('/')[-1],f'pages {kept}/{total} paras {len(paras)} chars {sum(len(x) for x in paras)}')
        for x in paras[1:3]: print('   |',x[:80])
