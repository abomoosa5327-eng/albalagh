import json, re, sys, html
book = sys.argv[1] if len(sys.argv) > 1 else 'books/risala-wahida.json'
b = json.load(open(book, encoding='utf-8'))
import os
bid = os.path.basename(book).replace('.json','')
TAG = re.compile(r'<[^>]+>')
def plain(t):
    t = re.sub(r'<br\s*/?>', '\n', t)
    t = TAG.sub('', t)
    return html.unescape(t)
cases = []
for lang, loc in b['locales'].items():
    for i, part in enumerate(loc['parts']):
        exp = '\n'.join(plain(bl['text']) for bl in part['blocks'])
        cases.append({'key': f'{lang}:{i+1}', 'lang': lang, 'part': i+1,
                      'page': f'/home/sandbox/albalagh/dist/book/{bid}/{i+1}/index.html',
                      'expected': exp})
json.dump(cases, open(sys.argv[2] if len(sys.argv)>2 else '/tmp/copy_cases.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('cases', len(cases), 'book', bid)
