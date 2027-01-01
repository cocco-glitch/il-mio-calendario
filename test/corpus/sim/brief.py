"""Stampa il prompt del sottoagente per il lotto in attesa (istruzioni di MODELLO.md + elenco dei file). Uso: python3 test/corpus/sim/brief.py [max]"""
import glob, json, os, sys
QUI = os.path.dirname(os.path.abspath(__file__)); SIM = os.path.abspath(os.path.join(QUI, '..', '..', 'artifacts', 'sim'))
sys.path.insert(0, os.path.join(QUI, '..'))
from divieto import controlla
mx = int(sys.argv[1]) if len(sys.argv) > 1 else 99
att = sorted(f for f in glob.glob(os.path.join(SIM, 'attesa', '*.json')) if not os.path.exists(os.path.join(SIM, 'cache', os.path.basename(f)[:-5] + '.txt')))[:mx]
for f in att: x = json.load(open(f, encoding='utf-8')); controlla({'id': os.path.basename(f), 'fonte': x.get('fonte'), 'pagine': [str(y.get('content')) for y in x['m']]})
print(open(os.path.join(QUI, 'MODELLO.md'), encoding='utf-8').read().replace('{SIM}', SIM))
print('\nFile di questo lotto:'); [print('- attesa/' + os.path.basename(f)) for f in att]
