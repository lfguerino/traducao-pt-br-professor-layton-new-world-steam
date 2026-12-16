"""Generate PT titles for numbered daily-puzzle series ('<Series> NN') from the translated series names."""
import glob, json, re, sys
rows = json.load(open('textmaster_all.json', encoding='utf-8'))
tr = {}
for f in glob.glob('pt_br_*.json'):
    if f != 'pt_br_series.json': tr.update({int(k): v for k, v in json.load(open(f, encoding='utf-8')).items()})
en2pt = {}
for r in rows:
    if r['Id'] in tr and 5000 <= r['Id'] < 6000: en2pt[r['en_US']] = tr[r['Id']]
out, miss = {}, set()
for r in rows:
    m = re.fullmatch(r'(.+) (\d{2})', r['en_US'])
    if m and 9500000 <= r['Id'] < 9700000:
        if m[1] in en2pt: out[str(r['Id'])] = f"{en2pt[m[1]]} {m[2]}"
        else: miss.add(m[1])
json.dump(out, open('pt_br_series.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(out), 'titles; missing series:', miss)
