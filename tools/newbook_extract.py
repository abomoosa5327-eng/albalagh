#!/usr/bin/env python3
"""يستخرج كتاب «الإسلام: نبذة موجزة» (21126) من صفحة byenah لكل لغة → books/islam-brief.json
القاعدة: ٤٥ نقطة مرقّمة في المصدر، وبعض الأرقام ساقطة في المصدر → النقطة بلا رقم بتاخد الرقم الناقص في مكانها.
٥ أقسام × ٩ نقاط بعناوين محايدة «القسم ١..٥» بلغة الصفحة."""
import json, re, glob

AR_D = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
NUM = re.compile(r'^\s*(?:[-•*–]\s*)?\(?(\d{1,3})\)?\s*[.:\-–)]\s*(.*)$', re.S)
PROMO = re.compile(r'(islamhouse\.com|twitter|facebook|instagram|youtube|www\.|©|all right|حقوق محفوظة|تحميل الكتاب|تنزيل الكتاب|Download the book|Other translations|Otras traducciones|Diğer mealler|wasu fassarori|其它翻译|باشقا تەرجىمىلەر|Други преводи|اسلام هاوس|islam house)', re.I)

SECTION_TITLES = {
 'ar': ['القسم ١','القسم ٢','القسم ٣','القسم ٤','القسم ٥'],
 'en': ['Section 1','Section 2','Section 3','Section 4','Section 5'],
 'fr': ['Partie 1','Partie 2','Partie 3','Partie 4','Partie 5'],
 'es': ['Sección 1','Sección 2','Sección 3','Sección 4','Sección 5'],
 'pt': ['Seção 1','Seção 2','Seção 3','Seção 4','Seção 5'],
 'de': ['Abschnitt 1','Abschnitt 2','Abschnitt 3','Abschnitt 4','Abschnitt 5'],
 'nl': ['Deel 1','Deel 2','Deel 3','Deel 4','Deel 5'],
 'ro': ['Secțiunea 1','Secțiunea 2','Secțiunea 3','Secțiunea 4','Secțiunea 5'],
 'it': ['Sezione 1','Sezione 2','Sezione 3','Sezione 4','Sezione 5'],
 'cs': ['Část 1','Část 2','Část 3','Část 4','Část 5'],
 'hr': ['Dio 1','Dio 2','Dio 3','Dio 4','Dio 5'],
 'bs': ['Dio 1','Dio 2','Dio 3','Dio 4','Dio 5'],
 'id': ['Bagian 1','Bagian 2','Bagian 3','Bagian 4','Bagian 5'],
 'ms': ['Bahagian 1','Bahagian 2','Bahagian 3','Bahagian 4','Bahagian 5'],
 'tr': ['Bölüm 1','Bölüm 2','Bölüm 3','Bölüm 4','Bölüm 5'],
 'ur': ['حصہ ١','حصہ ٢','حصہ ٣','حصہ ٤','حصہ ٥'],
 'fa': ['بخش ۱','بخش ۲','بخش ۳','بخش ۴','بخش ۵'],
 'ps': ['برخه ۱','برخه ۲','برخه ۳','برخه ۴','برخه ۵'],
 'ku': ['بەش ١','بەش ٢','بەش ٣','بەش ٤','بەش ٥'],
 'hi': ['भाग 1','भाग 2','भाग 3','भाग 4','भाग 5'],
 'bn': ['অংশ ১','অংশ ২','অংশ ৩','অংশ ৪','অংশ ৫'],
 'as': ['অংশ ১','অংশ ২','অংশ ৩','অংশ ৪','অংশ ৫'],
 'tl': ['Bahagi 1','Bahagi 2','Bahagi 3','Bahagi 4','Bahagi 5'],
 'vi': ['Phần 1','Phần 2','Phần 3','Phần 4','Phần 5'],
 'ru': ['Раздел 1','Раздел 2','Раздел 3','Раздел 4','Раздел 5'],
 'ka': ['ნაწილი 1','ნაწილი 2','ნაწილი 3','ნაწილი 4','ნაწილი 5'],
 'am': ['ክፍል 1','ክፍል 2','ክፍል 3','ክፍል 4','ክፍል 5'],
 'ha': ['Sashe 1','Sashe 2','Sashe 3','Sashe 4','Sashe 5'],
 'yo': ['Apá 1','Apá 2','Apá 3','Apá 4','Apá 5'],
 'sw': ['Sehemu 1','Sehemu 2','Sehemu 3','Sehemu 4','Sehemu 5'],
 'uz': ['Bo‘lim 1','Bo‘lim 2','Bo‘lim 3','Bo‘lim 4','Bo‘lim 5'],
 'el': ['Ενότητα 1','Ενότητα 2','Ενότητα 3','Ενότητα 4','Ενότητα 5'],
 'hu': ['Rész 1','Rész 2','Rész 3','Rész 4','Rész 5'],
 'sq': ['Pjesa 1','Pjesa 2','Pjesa 3','Pjesa 4','Pjesa 5'],
 'az': ['Bölmə 1','Bölmə 2','Bölmə 3','Bölmə 4','Bölmə 5'],
 'ru ': ['Раздел 1'],
}

def sections(lang):
    t = SECTION_TITLES.get(lang)
    return t if t else ['Section 1','Section 2','Section 3','Section 4','Section 5']

META = re.compile(r'(written by|geschrieben von|napisao|napisala|escrito|escrit[oa] por|r[eé]dig[eé]|verfasst|\u0430\u0432\u0442\u043e\u0440|\u043d\u0430\u043f\u0438\u0441\u0430\u043b|autore|auteur|yazar|muallif|prof\.|professor|fakultet|faculdade|facultad|universidade|university|universitet|universidad|king saud|kralj saud|jami|tsangayar|farfesa|babban malamin|rijad|riad|riyadh|kraljevina|kingdom)', re.I)

def chunks(text):
    """يرجّع [(رقم, نص)] — النقطة اللي رقمها ساقط في المصدر بتتعرف من فجوة الترقيم اللي بعدها"""
    lines = []
    for raw in text.split('\n'):
        line = raw.strip().translate(AR_D)
        if not line or line.startswith('#') or line.startswith('!['):
            continue
        m = NUM.match(line)
        if m and 1 <= int(m.group(1)) <= 60:
            lines.append((int(m.group(1)), m.group(2).strip()))
        else:
            lines.append((None, line))
    out = []
    for i, (n, body) in enumerate(lines):
        if n is not None:
            out.append([n, [body]])
            continue
        nxt = None
        for n2, _ in lines[i+1:]:
            if n2 is not None:
                nxt = n2; break
        cur = out[-1][0] if out else 0
        is_item = out and nxt is not None and nxt > cur + 1
        if is_item and len(body) > 60 and not PROMO.search(body):
            out.append([cur + 1 if out else 1, [body]])
        elif out and len(body) > 40 and not PROMO.search(body):
            out[-1][1].append(body)
    if out and out[0][0] == 2:
        # الترقيم بدأ من ٢ → النقطة ١ هي آخر سطر طويل قبلها
        pre = [ln for n, ln in lines if n is None and len(ln) > 60 and not PROMO.search(ln)]
        if pre:
            out.insert(0, [1, [pre[-1]]])
    if out:
        lines_last = out[-1][1]
        for i, ln in enumerate(lines_last):
            if i > 0 and META.search(ln) and len(ln) < 260:
                out[-1][1] = lines_last[:i]
                break
    return [(n, re.sub(r'\s+', ' ', ' '.join(ls)).replace('*', '').strip()) for n, ls in out]

def fill_numbers(ch):
    """يعطي الأرقام الناقصة للمقاطع اللي جاية بترتيبها"""
    nums = [n for n, _ in ch]
    res = []
    prev = 0
    for n, b in ch:
        if n <= prev:      # رقم مكرر/قديم → نعتبره متابعة
            if res: res[-1] = (res[-1][0], (res[-1][1] + ' ' + b).strip())
            continue
        res.append((n, b)); prev = n
    return res

BYLINE = re.compile(r'(Written by|Escrito por|Escrit[oa] por|Rédigé par|Verfasst von|Написал|Автор|Autore|Autor|Auteur|Yazar|Muallif|Bivši profesor|Professor|Fakultet|Faculdade|Facultad|Universidade|University|Universitet|Universidad|King Saud|Kralj Saud|Rei Saud|Rey Saud|Sarki Su|Kraljevina|Kingdom of Saudi|Rijad|Riad|Riyadh|Riyad)', re.I)
FOOTNOTE = re.compile(r'\s*\[\d+\][^.]{0,400}$')

def strip_tail(text, title=''):
    t = text
    m = BYLINE.search(t[40:]) if len(t) > 120 else None
    if m:
        cut = 40 + m.start()
        if cut > len(t) * 0.35:
            t = t[:cut].rstrip(' ,;.-–—')
    if title and len(title) > 12:
        i = t.find(title)
        if i > len(t) * 0.35:
            t = t[:i].rstrip(' ,;.-–—')
    t = FOOTNOTE.sub('', t).strip()
    return t

def parse(path):
    d = json.load(open(path, encoding='utf-8'))
    lang, text = d['lang'], d['text'] or ''
    title = None
    for line in text.split('\n'):
        s = line.strip()
        if s.startswith('# ') and not s.startswith('## '):
            title = s[2:].strip(); break
    if not title:
        for line in text.split('\n'):
            s = line.strip()
            if s.startswith('## '):
                title = re.sub(r'\s*\([^)]*\)\s*$', '', s[3:]).strip(); break
    ch = chunks(text)
    items = {}
    for n, b in ch:
        if len(b) > 20 and not PROMO.search(b):
            items.setdefault(n, b)
    return lang, title, items

def main():
    ar = parse('/tmp/nb/ar.json')[2]
    out, report = {}, []
    for f in sorted(glob.glob('/tmp/nb/*.json')):
        lang, title, items = parse(f)
        if len(items) < 30:
            continue
        if lang != 'ar' and lang not in ('fa', 'ps', 'ur', 'ug', 'ku'):
            same = sum(1 for n in items if n in ar and items[n][:120] == ar[n][:120])
            if same >= 0.7 * len(items):
                continue
        nums = sorted(items)
        missing = [i for i in range(1, max(nums) + 1) if i not in items]
        last = max(nums)
        blocks = [{'text': f'{n}. ' + (strip_tail(items[n], title or '') if n == last else items[n])} for n in nums]
        # ٥ أقسام × ٩ نقاط
        st = sections(lang)
        parts = []
        for k in range(5):
            seg = blocks[k*9:(k+1)*9]
            if seg:
                parts.append({'title': st[k], 'blocks': seg})
        if len(items) != 45:
            report.append({'lang': lang, 'title': title, 'items': len(items), 'missing': missing,
                           'parts': 0, 'skipped': True})
            continue
        out[lang] = {'title': title or '', 'parts': parts}
        report.append({'lang': lang, 'title': title, 'items': len(items), 'missing': missing,
                       'parts': len(parts)})
    book = {'slug': 'islam-brief', 'order': 4, 'defaultLang': 'ar', 'locales': out}
    json.dump(book, open('books/islam-brief.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(report, open('tools/newbook_report.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('languages written:', len(out))
    for r in report:
        flag = 'OK ' if r['items'] == 45 else 'GAP'
        print(f"  {flag} {r['lang']:4s} items={r['items']:3d} parts={r['parts']} missing={r['missing'][:8]} | {str(r['title'])[:60]}")

main()
