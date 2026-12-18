#!/usr/bin/env python3
"""فقرات من OCR حسب كتل الـPDF (الحدود من layout المصدر، النص من OCR)."""
import pymupdf, subprocess, os, re, json, sys
os.environ['TESSDATA_PREFIX']='/tmp/tess'
PACKS={'ne':'nep','kmr':'kmr','hi':'hin','kn':'kan','si':'sin','ta':'tam','te':'tel','my':'mya','ur':'urd'}
END=re.compile(r'[.۔।။!?؟:؛…]["”»)\]\s]*$')
AR=re.compile('[\u0600-\u06FF]')
RTL={'kmr','ur','prs'}
def blocks(lang):
    pdf=f'/tmp/pdfbook/islam-din-rusul-allah/{lang}.pdf'
    d=pymupdf.open(pdf); out=[]
    for pi,pg in enumerate(d):
        H=pg.rect.height
        for b in pg.get_text('blocks'):
            x0,y0,x1,y1,txt=b[0],b[1],b[2],b[3],b[4]
            if y0 < H*0.06 or y1 > H*0.95: continue        # ترويسة/تذييل
            ar=len(AR.findall(txt))/max(1,len(txt))
            if lang not in RTL and ar>0.3: continue          # بلوك عربي (غلاف/بسملة/آية)
            if lang in RTL and re.search(r'(الإِسْلاَمُ|اللَّجْنَة|بِسْمِ|العِلْمِيَّة|جمعية)', txt): continue
            out.append((pi,round(x0),round(y0),round(x1),round(y1)))
    return out
def ocr_region(doc, lang, box, dpi=300):
    pi,x0,y0,x1,y1=box
    pg=doc[pi]; s=dpi/72
    clip=pymupdf.Rect(x0-2,y0-2,x1+2,y1+2)
    pix=pg.get_pixmap(dpi=dpi, clip=clip); img='/tmp/_r.png'; pix.save(img)
    txt=subprocess.run(['tesseract',img,'stdout','-l',PACKS[lang],'--psm','6'],
                       capture_output=True,text=True).stdout
    return re.sub(r'\s+',' ',txt).strip()
def build(lang, first_page=2):
    pdf=f'/tmp/pdfbook/islam-din-rusul-allah/{lang}.pdf'
    doc=pymupdf.open(pdf)
    bs=[b for b in blocks(lang) if b[0]>=first_page]
    texts=[]
    for b in bs:
        t=ocr_region(doc,lang,b)
        if len(t)>25: texts.append(t)
    # دمج استمرار الفقرة عبر الصفحات
    merged,cur=[],''
    for t in texts:
        cur=(cur+' '+t).strip() if cur else t
        if END.search(cur) and len(cur)>100: merged.append(cur); cur=''
    if cur.strip(): merged.append(cur.strip())
    return [p for p in merged if len(p)>100]
if __name__=='__main__':
    for lang in sys.argv[1:]:
        ps=build(lang)
        print(lang,'n=',len(ps),[len(x) for x in ps])
        json.dump(ps,open(f'/tmp/ocrb_{lang}.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
        for i,p in enumerate(ps[:2]): print('   ',i+1,p[:60])
