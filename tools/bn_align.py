#!/usr/bin/env python3
"""يطابق لغة جديدة على أجزاء العربي باستخدام آيات/نصوص عربية مضمّنة كمراسي."""
import re, json, sys, subprocess, unicodedata

AR = re.compile(r'[\u0600-\u06FF\u0750-\u077F][\u0600-\u06FF\u0750-\u077F\s\.\-\u060C\u061B\u061F\u0640]*')
DIA = re.compile(r'[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]')

def norm_ar(s):
    s = DIA.sub('', s)
    s = re.sub(r'[^\u0600-\u06FF]', '', s)
    return s

def runs(text, minlen=25):
    out = []
    for m in AR.finditer(text):
        n = norm_ar(m.group(0))
        if len(n) >= minlen:
            out.append(n)
    return out

def fetch(url):
    return subprocess.run(['curl','-sL','-A','Mozilla/5.0',url], capture_output=True, text=True).stdout

def inner_div(doc, div_id):
    i = doc.find(f'id="{div_id}"')
    if i < 0: return ''
    start = doc.find('>', i) + 1
    depth = 1
    for m in re.finditer(r'<(/?)div\b', doc[start:]):
        depth += -1 if m.group(1) else 1
        if depth == 0: return doc[start:start+m.start()]
    return doc[start:]

def blocks_of(doc):
    import html as H
    seg = inner_div(doc, 'full_description_content')
    out = []
    for m in re.finditer(r'<(h[1-6]|p|li)\b[^>]*>(.*?)</\1>', seg, re.S):
        t = re.sub(r'<br\s*/?>', ' ', m.group(2))
        t = re.sub(r'<[^>]+>', '', t)
        t = H.unescape(t).replace('\u00ad','')
        t = re.sub(r'\s+', ' ', t).strip()
        if t and len(t) > 1: out.append(t)
    return out

def align(ar_parts, tr_blocks):
    """يرجّع حدود الأجزاء في الترجمة عبر مطابقة المقاطع العربية"""
    tr_runs = [set(runs(b)) for b in tr_blocks]
    flat = {}
    for i, rs in enumerate(tr_runs):
        for r in rs: flat.setdefault(r, i)
    bounds = []
    for pi, part in enumerate(ar_parts):
        anchor_idx = None
        for b in part['blocks']:
            for r in runs(b['text']):
                if r in flat:
                    anchor_idx = flat[r]; break
            if anchor_idx is not None: break
        bounds.append(anchor_idx)
    return bounds
