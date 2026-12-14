#!/usr/bin/env python3
"""يبني لغة واحدة للكتاب الخامس من نص الـPDF بمراسي أسطر محددة (لكل لغة مراسيها)."""
import re, sys, json

def paras(text, minlen=40):
    out=[]
    for block in re.split(r'\n\s*\n', text):
        b=' '.join(x.strip() for x in block.split('\n') if x.strip())
        b=re.sub(r'\s+',' ',b).strip()
        b=b.replace('\xad','')
        if len(b)>=minlen: out.append(b)
    return out

def build(lang, txt_path, anchors, titles, toc_line):
    ls=open(txt_path,encoding='utf-8',errors='ignore').read().split('\n')
    body=ls[:toc_line]
    parts=[]
    intro='\n'.join(body[:anchors[0]])
    ps=paras(intro)
    while ps and len(ps[0])<150: ps.pop(0)
    if ps: parts.append({'title': titles[0], 'blocks': ps})
    for i,a in enumerate(anchors):
        end=anchors[i+1] if i+1<len(anchors) else len(body)
        ps=paras('\n'.join(body[a:end]))
        if ps: parts.append({'title': titles[i+1], 'blocks': ps[1:] if len(ps)>1 else ps})
    return parts

if __name__=='__main__':
    cfg=json.load(open(sys.argv[1],encoding='utf-8'))
    parts=build(cfg['lang'], cfg['txt'], cfg['anchors'], cfg['titles'], cfg['toc_line'])
    print(cfg['lang'],'parts',len(parts),'blocks',sum(len(p['blocks']) for p in parts),'chars',sum(len(b) for p in parts for b in p['blocks']))
    for p in parts: print(f"   {p['title'][:60]} | blocks={len(p['blocks'])} chars={sum(len(b) for b in p['blocks'])}")
    json.dump(parts, open(f"/tmp/b5_{cfg['lang']}_built.json",'w',encoding='utf-8'), ensure_ascii=False, indent=1)
