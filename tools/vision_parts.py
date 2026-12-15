#!/usr/bin/env python3
"""تمريرة رؤية: صور صفحات PDF ← Gemini يحدد بدايات الفصول فقط. النص من استخراجنا."""
import pymupdf, base64, json, os, sys, subprocess

KEY_PATH = '/home/sandbox/.vault/gemini-api-key-albalagh-ocr-f60c42/password'
MODEL = 'gemini-flash-lite-latest'

def key():
    return open(KEY_PATH).read().strip()

def page_images(pdf, first, last, dpi=110):
    doc = pymupdf.open(pdf)
    out = []
    for p in range(first-1, min(last, doc.page_count)):
        pix = doc[p].get_pixmap(dpi=dpi)
        out.append((p+1, base64.b64encode(pix.tobytes('jpeg')).decode()))
    return out

def ask(parts, prompt):
    body = {'contents':[{'parts':[{'text':prompt}] + [{'inline_data':{'mime_type':'image/jpeg','data':d}} for _,d in parts]}]}
    import urllib.request, urllib.error
    payload = json.dumps(body).encode()
    req = urllib.request.Request(
        f'https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={key()}',
        data=payload, headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=110) as r:
            j = json.loads(r.read().decode())
        return j['candidates'][0]['content']['parts'][0]['text']
    except urllib.error.HTTPError as e:
        return 'HTTP ' + str(e.code) + ' ' + e.read().decode()[:300]
    except Exception as e:
        return 'ERR ' + str(e)[:300]

if __name__ == '__main__':
    pdf = sys.argv[1]; first, last = int(sys.argv[2]), int(sys.argv[3])
    imgs = page_images(pdf, first, last)
    prompt = ('These are consecutive pages of a book PDF, page numbers ' + str(first) + '..' + str(last) +
              '. Identify where each main CHAPTER starts. Reply as JSON only: '
              '{"chapters":[{"title":"...","page":N}]} using the page numbers I gave you.')
    print(ask(imgs, prompt))
