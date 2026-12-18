#!/usr/bin/env python3
"""نسخ نص صفحات PDF بموديل الرؤية (بموافقة المستخدم، للغات اللي OCR فشل فيها).
شرط: حرفي، من غير ترجمة أو تلخيص أو تصحيح. الصفحات المشكوكة تترفض."""
import pymupdf, base64, json, os, sys, importlib.util
HERE=os.path.dirname(os.path.abspath(__file__))
spec=importlib.util.spec_from_file_location('v', os.path.join(HERE,'vision_parts.py'))
v=importlib.util.module_from_spec(spec); spec.loader.exec_module(v)
LANGS={'ur':'Urdu','my':'Burmese','ta':'Tamil','te':'Telugu','kmr':'Kurmanji Kurdish (Arabic script)',
       'prs':'Dari Persian'}
def page_jpg(pdf, i, dpi=200):
    d=pymupdf.open(pdf)
    pix=d[i].get_pixmap(dpi=dpi)
    return base64.b64encode(pix.tobytes('jpeg')).decode()
def transcribe(lang, i, img):
    prompt=('Transcribe ALL the text visible in this page image, verbatim, in '+LANGS[lang]+'. '
            'Copy exactly what is printed: same words, same punctuation, same paragraph breaks. '
            'Do not translate, do not summarise, do not correct spelling, do not add or remove anything. '
            'If a line or word is unclear, write [؟] at that spot instead of guessing. '
            'Output only the transcribed text, no commentary.')
    return v.ask([(i+1,img)], prompt)
if __name__=='__main__':
    for lang in sys.argv[1:]:
        pdf=f'/tmp/pdfbook/islam-din-rusul-allah/{lang}.pdf'
        outdir=f'/tmp/vision_b1/{lang}'; os.makedirs(outdir,exist_ok=True)
        d=pymupdf.open(pdf); res=[]
        for i in range(d.page_count):
            f=f'{outdir}/p{i+1}.txt'
            if os.path.exists(f): res.append(open(f,encoding='utf-8').read()); continue
            txt=transcribe(lang,i,page_jpg(pdf,i))
            open(f,'w',encoding='utf-8').write(txt)
            res.append(txt)
        print(lang,'pages',len(res),'chars',[len(t) for t in res])
