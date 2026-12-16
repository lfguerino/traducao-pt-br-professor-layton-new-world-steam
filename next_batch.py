"""Print the next N untranslated rows of a category (file order) as Id<TAB>escaped text."""
import glob, json, sys
from cats import cat
c, n = sys.argv[1], int(sys.argv[2]); words = int(sys.argv[3]) if len(sys.argv) > 3 else 10**9
sys.stdout.reconfigure(encoding='utf-8')
rows = json.load(open('textmaster_all.json', encoding='utf-8'))
tr = set()
for f in glob.glob('pt_br_*.json'): tr |= {int(k) for k in json.load(open(f, encoding='utf-8'))}
out = w = 0
for r in rows:
    e = r['en_US']
    if cat(r['Id']) != c or r['Id'] in tr or not e.strip() or e in ('temp', str(r['Id'])) or not any(ch.isalpha() for ch in e): continue
    print(f"{r['Id']}\t{json.dumps(e, ensure_ascii=False)[1:-1]}"); out += 1; w += len(e.split())
    if out >= n or w >= words: break
