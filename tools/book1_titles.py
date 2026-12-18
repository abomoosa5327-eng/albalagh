#!/usr/bin/env python3
"""ترجمة عناوين أجزاء كتاب «الإسلام دين رسل الله» (٨ عناوين عربية) إلى لغة الصفحة.
العناوين مش موجودة في المصدر كعناوين، فهي ترجمة احتياطية مسجَّلة في titles_log.md."""
import json, os, re, sys, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('v', os.path.join(HERE, 'vision_parts.py'))
v = importlib.util.module_from_spec(spec); spec.loader.exec_module(v)

AR_TITLES = [
 'تعريف الإسلام: الاستسلام لله وحده',
 'الإسلام دين الله الذي جاء به الأنبياء جميعًا',
 'الإيمان بالرسل وكتبهم وخاتمهم والقرآن الكريم',
 'الإيمان بالملائكة واليوم الآخر والقدر',
 'عيسى عليه السلام عبد الله ورسوله',
 'الإسلام دين الفطرة والمساواة',
 'وجوب الإيمان بالله وبالإسلام وبمحمد ﷺ',
 'كيف يدخل الإنسان في الإسلام (الشهادتان)',
]
NAMES = {'af':'Afrikaans','da':'Danish','ff':'Fulah (Fulfulde)','fi':'Finnish','hi':'Hindi','hr':'Croatian',
 'ig':'Igbo','kmr':'Kurmanji Kurdish (Latin script)','kn':'Kannada','lt':'Lithuanian','mg':'Malagasy',
 'mn':'Mongolian (Cyrillic)','mnk':'Mandinka (Latin script)','mos':'Mooré (Mossi, Latin script)','my':'Burmese',
 'ne':'Nepali','om':'Oromo (Latin script)','prs':'Dari Persian','si':'Sinhala','sn':'Shona','ta':'Tamil',
 'te':'Telugu','ur':'Urdu','uz':'Uzbek (Latin script)','wo':'Wolof (Latin script)','yo':'Yoruba'}
CACHE = '/tmp/b1titles.json'

def ask_lang(lang):
    prompt = ('Translate each of these 8 Arabic section headings into ' + NAMES[lang] +
              '. They are headings of one short book about Islam. Keep them short and natural, as headings. '
              'Do not add commentary. Reply JSON only: {"titles":["...","..."]} with exactly 8 strings in order.\n\n' +
              '\n'.join(f'{i+1}. {t}' for i, t in enumerate(AR_TITLES)))
    txt = v.ask([], prompt)
    m = re.search(r'\{.*\}', txt, re.S)
    if not m: return None, txt[:200]
    try:
        ts = json.loads(m.group(0))['titles']
    except Exception as e:
        return None, 'parse ' + str(e) + ' ' + txt[:200]
    if len(ts) != 8 or any(not isinstance(t, str) or len(t.strip()) < 3 for t in ts):
        return None, 'bad list ' + txt[:200]
    return [re.sub(r'\s+', ' ', t).strip() for t in ts], 'ok'

if __name__ == '__main__':
    cache = json.load(open(CACHE, encoding='utf-8')) if os.path.exists(CACHE) else {}
    for lang in sys.argv[1:]:
        if lang in cache: print(lang, 'cached'); continue
        ts, msg = ask_lang(lang)
        if ts:
            cache[lang] = ts
            json.dump(cache, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            print(lang, 'OK', ' | '.join(t[:28] for t in ts[:3]))
        else:
            print(lang, 'FAIL', msg)
