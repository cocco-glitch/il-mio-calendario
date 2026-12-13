"""Stampa il prompt del sottoagente per il lotto in attesa (istruzioni di MODELLO.md + elenco dei file). Uso: python3 test/corpus/sim/brief.py [max]"""
import glob, os, sys
QUI = os.path.dirname(os.path.abspath(__file__)); SIM = os.path.abspath(os.path.join(QUI, '..', '..', 'artifacts', 'sim'))
mx = int(sys.argv[1]) if len(sys.argv) > 1 else 99
att = sorted(f for f in glob.glob(os.path.join(SIM, 'attesa', '*.json')) if not os.path.exists(os.path.join(SIM, 'cache', os.path.basename(f)[:-5] + '.txt')))[:mx]
print(open(os.path.join(QUI, 'MODELLO.md'), encoding='utf-8').read().replace('{SIM}', SIM))
print('\nFile di questo lotto:'); [print('- attesa/' + os.path.basename(f)) for f in att]
