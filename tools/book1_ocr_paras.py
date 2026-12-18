#!/usr/bin/env python3
"""فقرات من OCR مع كشف فواصل الفقرات من مسافات السطور (TSV)."""
import pymupdf, subprocess, os, re, json, statistics, sys
os.environ['TESSDATA_PREFIX']='/tmp/tess'
PACKS={'hi':'hin','kn':'kan','si':'sin','ta':'tam','te':'tel','my':'mya','ur':'urd'}
def page_paras(pdf, lang, dpi=300, gap=1.35):
    d=pymupdf.open(pdf); out=[]
    for i,pg in enumerate(d):
        img=f'/tmp/_p_{lang}_{i}.png'
        pg.get_pixmap(dpi=dpi).save(img)
        tsv=subprocess.run(['tesseract',img,'stdout','-l',PACKS[lang],'--psm','6','tsv'],
                           capture_output=True,text=True).stdout
        os.remove(img)
        rows=[]
        for line in tsv.splitlines()[1:]:
            f=line.split('\t')
            if len(f)<12 or f[0]!='5': continue   # level 5 = word
            try: top,bot=int(f[7]),int(f[8])
            except: continue
            rows.append((top,bot,f[11]))
        if not rows: continue
        # اجمع الكلمات في سطور
        lines={}
        for top,bot,txt in rows:
            key=round(top/8)
            lines.setdefault(key,[]).append((top,bot,txt))
        items=sorted(((min(v)[0],max(x[1] for x in v),' '.join(x[2] for x in sorted(v))) for k,v in lines.items()))
        hs=[b-t for t,b,_ in items if b>t]
        lh=statistics.median(hs) if hs else 12
        paras,cur=[],[]; prev=None
        for t,b,txt in items:
            if prev is not None and t-prev > lh*gap and cur:
                paras.append(' '.join(cur)); cur=[]
            cur.append(txt); prev=b
        if cur: paras.append(' '.join(cur))
        out.append(paras)
    return out
if __name__=='__main__':
    for lang in sys.argv[1:]:
        pages=page_paras(f'/tmp/pdfbook/islam-din-rusul-allah/{lang}.pdf',lang)
        flat=[re.sub(r'\s+',' ',p).strip() for pg in pages for p in pg]
        print(lang,'paras per page',[len(p) for p in pages])
        json.dump(pages,open(f'/tmp/ocr_pp_{lang}.json','w',encoding='utf-8'),ensure_ascii=False)
