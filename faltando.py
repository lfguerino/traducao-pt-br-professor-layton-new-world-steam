"""Auditoria: lista textos com palavras ainda sem tradução (fora créditos/licenças e nomes próprios)."""
import glob, json, re, sys
from cats import cat
sys.stdout.reconfigure(encoding='utf-8')
R = json.load(open('textmaster_all.json', encoding='utf-8'))
tr = {}
for f in glob.glob('pt_br_*.json'):
    tr.update({int(k): v for k, v in json.load(open(f, encoding='utf-8')).items()})
NAME_IDS = lambda i: 20000 <= i < 41000 or 75000000 <= i < 75001000   # listas de nomes de personagens/robôs
falta = []
for r in R:
    i, e = r['Id'], r['en_US']
    if i in tr or cat(i) in ('creditos', 'licenca'): continue
    if not re.search(r'[A-Za-z]{2}', re.sub(r'<[^>]*>|\{[^}]*\}', '', e)): continue   # só símbolos/números
    if e.strip() in ('temp',) or re.fullmatch(r'\d+(_en_US)?|https?://\S+', e.strip()): continue
    if NAME_IDS(i) and '\n' not in e and len(e.split()) <= 3: continue
    if 2000 <= i < 2400 and e in ('English (US)', 'English (UK)', 'Français', 'Italiano', 'Deutsch', 'Español', '2D', '3D'): continue
    if re.search(r'[぀-ヿ一-鿿]', e): continue                       # seletor de idioma bilíngue
    falta.append((cat(i), i, e))
for c, i, e in falta: print(c, i, repr(e[:100]))
print(len(falta), 'textos com palavras sem tradução')
