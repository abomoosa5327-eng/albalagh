#!/usr/bin/env python3
"""تقطيع تلقائي لكل لغات الكتاب الخامس: عناوين الفصول من بدايات الصفحات، وإلا من الجسم بترتيب ١..٦."""
import re, glob, os, json

NUMH = re.compile(r'^\s*(\d{1,2})\s*[-.)]\s*(\S.{2,95})$')

def page_heads(txt):
    out=[]
    for i,p in enumerate(txt.split('\f')):
        ls=[x.strip() for x in p.split('\n') if x.strip()]
        if not ls: continue
        m=NUMH.match(ls[0])
        if m and 1<=int(m.group(1))<=6: out.append((int(m.group(1)), i, ls[0]))
    return out

def body_heads(lines):
    out=[]; expect=1
    for i,l in enumerate(lines):
        m=NUMH.match(l.strip())
        if not m: continue
        n=int(m.group(1))
        if n!=expect: continue
        if l.strip().endswith('.'): continue
        out.append((n,i,l.strip())); expect+=1
        if expect>6: break
    return out

def cut_toc(lines):
    for i,l in enumerate(lines):
        if re.search(r'\.{5,}\s*\d{1,3}\s*$', l) and i>len(lines)*0.55: return i
    return len(lines)

def paras(text, minlen=40):
    out=[]
    for b in re.split(r'\n\s*\n', text):
        s=' '.join(x.strip() for x in b.split('\n') if x.strip())
        s=re.sub(r'\s+',' ',s).strip()
        if len(s)>=minlen: out.append(s)
    return out

def build(lang, path):
    txt=open(path,encoding='utf-8',errors='ignore').read()
    ph=page_heads(txt)
    if len(ph)>=4:
        # استخدم أرقام الصفحات: كل فصل يبدأ في صفحة
        pages=txt.split('\f')
        starts=[]
        for n,pi,head in ph:
            if n not in [x[0] for x in starts]: starts.append((n,pi,head))
        starts.sort()
        parts=[]
        first=starts[0][1]
        intro='\n'.join('\n'.join(pages[:first]).split('\n'))
        ps=paras(intro)
        while ps and len(ps[0])<150: ps.pop(0)
        if ps: parts.append({'title':'Intro','blocks':ps})
        for i,(n,pi,head) in enumerate(starts):
            end=starts[i+1][1] if i+1<len(starts) else len(pages)
            seg='\n'.join(pages[pi:end])
            ps=paras(seg)
            if ps: parts.append({'title':re.sub(r'\s+',' ',head)[:90],'blocks':ps[1:] or ps})
        return parts, 'page'
    lines=txt.split('\n'); toc=cut_toc(lines); lines=lines[:toc]
    bh=body_heads(lines)
    if len(bh)>=4:
        parts=[]
        intro='\n'.join(lines[:bh[0][1]])
        ps=paras(intro)
        while ps and len(ps[0])<150: ps.pop(0)
        if ps: parts.append({'title':'Intro','blocks':ps})
        for i,(n,pos,head) in enumerate(bh):
            end=bh[i+1][1] if i+1<len(bh) else len(lines)
            ps=paras('\n'.join(lines[pos:end]))
            if ps: parts.append({'title':head[:90],'blocks':ps[1:] or ps})
        return parts, 'body'
    return None, 'none'

if __name__=='__main__':
    res={}
    for f in sorted(glob.glob('/tmp/b5_*.txt')):
        lang=os.path.basename(f)[3:-4]
        if lang in ('ar','fa'): continue
        parts,how=build(lang,f)
        if parts:
            res[lang]={'parts':len(parts),'blocks':sum(len(p['blocks']) for p in parts),
                       'chars':sum(len(b) for p in parts for b in p['blocks']),'how':how,
                       'titles':[p['title'][:40] for p in parts]}
            json.dump(parts, open(f'/tmp/b5_{lang}_built.json','w',encoding='utf-8'), ensure_ascii=False, indent=1)
        else:
            res[lang]={'parts':0,'how':how}
        r=res[lang]
        print(f"{lang:4s} {r['how']:5s} parts={r.get('parts',0)} blocks={r.get('blocks',0)} chars={r.get('chars',0)}")
        for t in r.get('titles',[])[:8]: print('      -',t)
    json.dump(res, open('tools/b5_auto_report.json','w',encoding='utf-8'), ensure_ascii=False, indent=1)
