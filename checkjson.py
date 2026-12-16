import glob,json,sys
bad=0
for f in sorted(glob.glob('pt_br_*.json')):
    try: json.load(open(f,encoding='utf-8'))
    except Exception as e: print(f,e); bad+=1
print('json ok' if not bad else f'{bad} bad')
