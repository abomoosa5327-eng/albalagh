#!/usr/bin/env python3
"""OCR لصفحات كتاب «الإسلام دين رسل الله» ← نص خام في /tmp/ocr_b1/<lang>.txt"""
import pymupdf, subprocess, os, sys
os.environ['TESSDATA_PREFIX']='/tmp/tess'
os.makedirs('/tmp/ocr_b1',exist_ok=True)
def run(lang, pack, dpi=300):
    pdf=f'/tmp/pdfbook/islam-din-rusul-allah/{lang}.pdf'
    out=f'/tmp/ocr_b1/{lang}.txt'
    if os.path.exists(out) and os.path.getsize(out)>2000:
        print(lang,'cached',os.path.getsize(out)); return
    d=pymupdf.open(pdf); parts=[]
    for i,pg in enumerate(d):
        img=f'/tmp/ocr_b1/_{lang}_{i}.png'
        pg.get_pixmap(dpi=dpi).save(img)
        txt=subprocess.run(['tesseract',img,'stdout','-l',pack,'--psm','6'],
                           capture_output=True,text=True).stdout
        parts.append(txt)
        os.remove(img)
    open(out,'w',encoding='utf-8').write('\n\f\n'.join(parts))
    print(lang,'pages',len(parts),'chars',sum(len(p) for p in parts))
if __name__=='__main__':
    packs={'ne':'nep','hi':'hin','kn':'kan','si':'sin','ta':'tam','te':'tel','my':'mya','ur':'urd'}
    for l in sys.argv[1:]: run(l,packs[l])
