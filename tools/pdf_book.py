#!/usr/bin/env python3
"""خط PDF عام: تحميل PDF اللغة من بيان الإسلام ← تقطيع بحجم الخط ← دمج/تنظيف ← بوابة."""
import json, re, os, sys, subprocess, concurrent.futures as cf, importlib.util

HERE=os.path.dirname(os.path.abspath(__file__))
spec=importlib.util.spec_from_file_location('pp', os.path.join(HERE,'pdf_parts.py')); pp=importlib.util.module_from_spec(spec); spec.loader.exec_module(pp)
spec2=importlib.util.spec_from_file_location('acc', os.path.join(HERE,'acceptance.py')); acc=importlib.util.module_from_spec(spec2); spec2.loader.exec_module(acc)

PAIRS={')':'(',']':'[','\uFD3E':'\uFD3F'}
OPEN=set(PAIRS.values()); CLOSE=set(PAIRS)

def sanitize(t):
    out=[]; st=[]
    for ch in t:
        if ch in OPEN: st.append((ch,len(out))); out.append(ch)
        elif ch in CLOSE:
            if st and st[-1][0]==PAIRS[ch]: st.pop(); out.append(ch)
        else: out.append(ch)
    if st:
        drop={i for _,i in st}; out=[c for i,c in enumerate(out) if i not in drop]
    return ''.join(out)

def norm_spaces(t):
    t=re.sub(r'[\u00a0\u2000-\u200a\t]',' ',t)
    return re.sub(r'\s{2,}',' ',t).strip()

def fetch_pdf(lang, book_id, dest):
    html=subprocess.run(['curl','-sL','-A','Mozilla/5.0',f'https://byenah.com/{lang}/discover-islam/{book_id}'],
                        capture_output=True,text=True).stdout
    m=re.findall(r'https://cdn\.byenah\.com/[^"\' ]+\.pdf', html)
    if not m: return None
    subprocess.run(['curl','-sL','-A','Mozilla/5.0','-o',dest,m[0]],check=False)
    return m[0]

def process(slug, book_id, lang, want, ar_parts, outdir):
    os.makedirs(outdir, exist_ok=True)
    pdf=f'{outdir}/{lang}.pdf'
    if not os.path.exists(pdf) or os.path.getsize(pdf) < 5000:
        if not fetch_pdf(lang, book_id, pdf): return lang, {'status':'no-pdf'}
    parts, how = pp.build(pdf, want)
    if not parts: return lang, {'status':'no-headings','how':how}
    out=[]
    for i,p in enumerate(parts[:want]):
        bs=[{'text':norm_spaces(b)} for b in p['blocks']]
        merged=[]; j=0
        while j < len(bs):
            t=bs[j]['text']; k=0
            while acc.unbalanced(t) and j+1 < len(bs) and k < 3:
                j+=1; k+=1; t=t+' '+bs[j]['text']
            merged.append({'text':t}); j+=1
        for b in merged:
            if acc.unbalanced(b['text']): b['text']=sanitize(b['text'])
            b['text']=norm_spaces(b['text'])
        out.append({'title': ar_parts[i]['title'] if i < len(ar_parts) else p['title'], 'blocks': merged})
    chars=[sum(len(b['text']) for b in p['blocks']) for p in out]
    empty=sum(1 for p in out if not p['blocks'])
    bad=sum(1 for p in out for b in p['blocks'] if acc.unbalanced(b['text']))
    status='pass' if (len(out)==want and not empty and not bad) else 'review'
    json.dump({'title': None, 'parts': out}, open(f'{outdir}/{lang}.json','w',encoding='utf-8'), ensure_ascii=False, indent=1)
    return lang, {'status':status,'parts':len(out),'blocks':sum(len(p['blocks']) for p in out),
                  'chars':sum(chars),'empty_parts':empty,'unbalanced':bad,'how':how}

if __name__=='__main__':
    slug, book_id, want, langs = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4].split(',')
    d=json.load(open(f'books/{slug}.json',encoding='utf-8'))
    ar=d['locales']['ar']['parts']
    outdir=f'/tmp/pdfbook/{slug}'
    res={}
    with cf.ThreadPoolExecutor(max_workers=6) as ex:
        futs=[ex.submit(process, slug, book_id, l, want, ar, outdir) for l in langs]
        for f in cf.as_completed(futs):
            l,r=f.result(); res[l]=r
    ok=[l for l,r in res.items() if r['status']=='pass']
    print(f'{slug}: pass {len(ok)}/{len(langs)}')
    for l in langs:
        r=res.get(l,{}); print(f'  {l:5s} {r.get("status","?"):11s} {r.get("how","")} parts={r.get("parts")} blocks={r.get("blocks")} empty={r.get("empty_parts")} unb={r.get("unbalanced")}')
    json.dump(res, open(f'{outdir}/_report.json','w',encoding='utf-8'), ensure_ascii=False, indent=1)
