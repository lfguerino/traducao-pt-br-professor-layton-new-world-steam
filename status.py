"""Show translation coverage per category."""
import glob, json, collections
from cats import cat
rows = json.load(open('textmaster_all.json', encoding='utf-8'))
tr = {}
for f in glob.glob('pt_br_*.json'): tr.update({int(k): v for k, v in json.load(open(f, encoding='utf-8')).items()})
tot = collections.Counter(); done = collections.Counter()
for r in rows:
    w = len(r['en_US'].split()); c = cat(r['Id']); tot[c] += w
    if r['Id'] in tr: done[c] += w
T = sum(tot.values())
for c in tot: print(f'{c:10} {done[c]:6}/{tot[c]:6} palavras ({done[c]*100//max(tot[c],1)}%)')
print(f'TOTAL {sum(done.values())}/{T} = {sum(done.values())*100/T:.1f}%')
