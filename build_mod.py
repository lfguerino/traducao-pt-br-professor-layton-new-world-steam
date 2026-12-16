"""Apply pt_br_*.json translations onto DA_TextMaster (en_US + en_GB) and write legacy files."""
import glob, json, os, re, sys
import textmaster as t

SRC = sys.argv[1]   # legacy dir from retoc to-legacy
OUT = sys.argv[2]   # staging dir for to-zen
REL = 'L5LT_UE/Content/svn_data/Data/Master/DataAsset/DA_TextMaster'
TAG = re.compile(r'<[^>]*>|\{[^}]*\}')

orig = open(f'{SRC}/{REL}.uexp', 'rb').read()
_, rows, _ = t.parse(orig)
by_id = {r['Id']: r for r in rows}

tr = {}
for f in sorted(glob.glob('pt_br_*.json')):
    tr.update({int(k): v for k, v in json.load(open(f, encoding='utf-8')).items()})

errors = 0
for i, pt in tr.items():
    r = by_id.get(i)
    if r is None:
        print(f'[ERRO] Id {i} não existe'); errors += 1; continue
    if sorted(TAG.findall(r['en_US'])) != sorted(TAG.findall(pt)):
        print(f'[ERRO] Id {i} tags diferentes: {TAG.findall(r["en_US"])} vs {TAG.findall(pt)}'); errors += 1
    if pt.count('\n') > r['en_US'].count('\n') + 1:
        print(f'[AVISO] Id {i} tem mais quebras de linha que o original')
if errors: sys.exit(f'{errors} erro(s); nada foi gerado.')

for i, pt in tr.items():
    by_id[i]['en_US'] = by_id[i]['en_GB'] = pt

new = t.build(orig, rows)
ua = t.patch_uasset(open(f'{SRC}/{REL}.uasset', 'rb').read(), len(orig), len(new))
os.makedirs(os.path.dirname(f'{OUT}/{REL}'), exist_ok=True)
open(f'{OUT}/{REL}.uexp', 'wb').write(new)
open(f'{OUT}/{REL}.uasset', 'wb').write(ua)
print(f'{len(tr)} textos traduzidos aplicados ({len(tr)*100//11580}% do inglês). uexp {len(orig)} -> {len(new)} bytes')
