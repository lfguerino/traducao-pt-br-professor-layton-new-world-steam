"""Re-wrap PT lines much longer than the English original; writes pt_br_zz_rewrap.json (applied last)."""
import glob, json
R = {r['Id']: r['en_US'] for r in json.load(open('textmaster_all.json', encoding='utf-8'))}
tr = {}
for f in sorted(glob.glob('pt_br_*.json')):
    if 'zz_rewrap' not in f: tr.update({int(k): v for k, v in json.load(open(f, encoding='utf-8')).items()})
def split(line):
    mid = len(line) // 2
    sp = [i for i, c in enumerate(line) if c == ' ']
    if not sp: return [line]
    i = min(sp, key=lambda s: abs(s - mid))
    return [line[:i], line[i+1:]]
out = {}
for i, pt in tr.items():
    le = max(len(l) for l in R[i].split('\n'))
    lim = max(le * 1.3 + 6, 30)
    if '<' in pt: continue
    lines, changed = [], False
    for l in pt.split('\n'):
        if len(l) > lim: lines += split(l); changed = True
        else: lines.append(l)
    if changed: out[str(i)] = '\n'.join(lines)
json.dump(out, open('pt_br_zz_rewrap.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(out), 'textos reajustados')
