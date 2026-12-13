#!/usr/bin/env python3
"""بنية الكتاب من العربي كمرجع، ومقارنة كل لغة عليها.
لكل جزء: عدد البلوكات، أنواعها (عنوان/آية/نص)، وتسلسل مراجع الآيات.
الاستخدام: python3 tools/shape.py books/risala-wahida.json
"""
import json, re, sys, unicodedata

OR, CL = '\uFD3F', '\uFD3E'
REF = re.compile(r'(\d{1,3})\s*:\s*(\d{1,3})(?:\s*[-–—]\s*(\d{1,3}))?')

def refs_of(text):
    """مراجع على شكل (سورة, آية) من نص البلوك — أرقام لاتينية أو هندية."""
    out = []
    for m in REF.finditer(text):
        a, b = m.group(1), m.group(2)
        out.append((int(a), int(b)))
    return out

def shape(part):
    rows = []
    for b in part['blocks']:
        t = b['text']
        kind = 'verse' if (OR in t or CL in t) else ('heading' if b.get('type') == 'heading' else 'text')
        rows.append((kind, tuple(refs_of(t))))
    return rows

def main(path):
    book = json.load(open(path, encoding='utf-8'))
    base = book['locales']['ar']['parts']
    bshape = [shape(p) for p in base]
    print(f"# مرجع عربي: {len(base)} جزء، بلوكات {[len(s) for s in bshape]}")
    brefs = [[r for _, refs in s for r in refs] for s in bshape]
    print(f"# مراجع الآيات في العربي: {[len(x) for x in brefs]} (إجمالي {sum(len(x) for x in brefs)})")
    print()
    print(f"{'lang':5s} {'parts':>5s} {'blocks':>28s} {'refs':>5s} {'ref-match':>9s} {'kinds':>6s}")
    report = {'ar_parts': len(base), 'ar_blocks': [len(s) for s in bshape], 'langs': {}}
    for lang, loc in book['locales'].items():
        parts = loc['parts']
        rows = [shape(p) for p in parts]
        counts = [len(r) for r in rows]
        refs = [[r for _, rr in r for r in rr] for r in rows]
        nref = sum(len(x) for x in refs)
        # مطابقة المراجع بالترتيب مع العربي (نسبة)
        same = 0; tot = 0
        for pi in range(min(len(brefs), len(refs))):
            a, b = brefs[pi], refs[pi]
            tot += max(len(a), len(b))
            same += sum(1 for x, y in zip(a, b) if x == y)
        refmatch = round(same / tot, 2) if tot else None
        kinds = round(sum(1 for pi in range(min(len(rows), len(bshape)))
                          for (k1, _), (k2, _) in zip(rows[pi], bshape[pi]) if k1 == k2)
                      / max(1, sum(counts)), 2)
        print(f'{lang:5s} {len(parts):5d} {str(counts):>28s} {nref:5d} {str(refmatch):>9s} {kinds:6.2f}')
        report['langs'][lang] = {'parts': len(parts), 'blocks': counts, 'refs': nref,
                                 'ref_match': refmatch, 'kinds': kinds}
    json.dump(report, open('tools/shape_report.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'books/risala-wahida.json')
