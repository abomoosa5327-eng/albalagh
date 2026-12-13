#!/usr/bin/env python3
"""مقارنة أدوات استخراج نص الـPDF: سرعة + جودة (تشابه مع نص الموقع كمرجع)."""
import subprocess, time, re, json, sys, unicodedata
sys.path.insert(0, 'tools')
from align_pdf import norm, toks

PDF = {'ar': '/tmp/pdf3/21180_ar.pdf', 'de': '/tmp/pdf3/21180_de.pdf'}
WEB = json.load(open('books/risala-wahida.json', encoding='utf-8'))

def webtext(lang):
    loc = WEB['locales'][lang]
    return ' '.join(b['text'] for p in loc['parts'] for b in p['blocks'])

def coverage(extracted, ref):
    """نسبة كلمات المرجع اللي لقيناها في النص المستخرج (0-1)."""
    a = toks(ref); b = toks(extracted)
    if not a: return 0.0
    return len(a & b) / len(a)

def t_pdftotext_layout(path):
    return subprocess.run(['pdftotext', '-layout', path, '-'], capture_output=True, text=True).stdout

def t_pdftotext_raw(path):
    return subprocess.run(['pdftotext', '-raw', path, '-'], capture_output=True, text=True).stdout

def t_mutool(path):
    return subprocess.run(['mutool', 'draw', '-F', 'txt', '-o', '-', path], capture_output=True, text=True).stdout

def t_pymupdf_blocks(path):
    import pymupdf
    d = pymupdf.open(path)
    out = []
    for pg in d:
        for b in pg.get_text('blocks'):
            out.append(b[4])
    return '\n'.join(out)

def t_pymupdf_text(path):
    import pymupdf
    d = pymupdf.open(path)
    return '\n'.join(pg.get_text() for pg in d)

def t_pdfplumber(path):
    import pdfplumber
    out = []
    with pdfplumber.open(path) as pdf:
        for pg in pdf.pages:
            out.append(pg.extract_text() or '')
    return '\n'.join(out)

TOOLS = [('pdftotext -layout', t_pdftotext_layout), ('pdftotext -raw', t_pdftotext_raw),
         ('mutool', t_mutool), ('pymupdf blocks', t_pymupdf_blocks),
         ('pymupdf text', t_pymupdf_text), ('pdfplumber', t_pdfplumber)]

res = {}
for lang, path in PDF.items():
    ref = webtext(lang)
    for name, fn in TOOLS:
        t0 = time.time()
        try:
            txt = fn(path)
            dt = time.time() - t0
            res.setdefault(name, {})[lang] = {
                'sec': round(dt, 2), 'chars': len(txt.strip()),
                'coverage': round(coverage(txt, ref), 3)}
        except Exception as e:
            res.setdefault(name, {})[lang] = {'error': str(e)[:80]}

print(f"{'tool':20s} {'lang':4s} {'sec':>6s} {'chars':>8s} {'cov':>6s}")
for name, per in res.items():
    for lang, v in per.items():
        if 'error' in v:
            print(f'{name:20s} {lang:4s}  ERR {v["error"]}')
        else:
            print(f'{name:20s} {lang:4s} {v["sec"]:6.2f} {v["chars"]:8d} {v["coverage"]:6.3f}')
json.dump(res, open('tools/extract_bench.json', 'w'), ensure_ascii=False, indent=1)
