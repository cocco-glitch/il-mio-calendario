"""Leva 3 del laboratorio a 0 token (13/12/2026): numeri scritti all'italiana nelle domande (sempre in italiano), regola di lingua.
«8.3» → «8,3» (decimale); «1,440» o «25,000» con fonte inglese → «1440» / «25.000» (migliaia). Esclusi: numeri di sezione e intervalli di pagine.
Misura a 0 token sulle 455 domande giudicate: quante ne toccherebbe, quante bocciate dal giudice citano la notazione dei numeri.
Uso: python3 test/corpus/lab/leva3.py"""
import json, re, os, collections
QUI = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(QUI, '..', '..', 'artifacts', 'lab', 'giudicate.jsonl')
DEC = re.compile(r'(?<![\d.,])(\d+)\.(\d+)(?![\d.,])')            # 8.3 (un solo punto: niente 1.2.3)
MIG = re.compile(r'(?<![\d.,])(\d{1,3})((?:,\d{3})+)(?![\d,])')   # 1,440 · 25,000 (gruppi da 3)
NOTA = re.compile(r'punto decimale|virgola|separatore|notazione (numerica|dei numeri)|decimal', re.I)
def campi(r): return [r['domanda']] + list(r['opzioni'] or []) + list(r['risposte'] or [])
R = [json.loads(l) for l in open(D, encoding='utf-8')]
tab = collections.Counter(); es = []
for r in R:
    t = ' '.join(campi(r)); d = DEC.findall(t); m = MIG.findall(t) if r['lingua'] == 'en' else []
    if not (d or m): continue
    tab[(r['lingua'], 'toccate')] += 1
    if not r['giudizio']['verdetto']:
        tab[(r['lingua'], 'bocciate')] += 1
        if NOTA.search(r['giudizio']['nota'] or ''): tab[(r['lingua'], 'bocciate per la notazione')] += 1; es.append(r['giudizio']['nota'][:140])
    if r['giudizio']['italiano'] == 0: tab[(r['lingua'], 'italiano = 0')] += 1
tot = collections.Counter(r['lingua'] for r in R)
for l in ('it', 'en'): print(l, 'domande', tot[l], {k[1]: v for k, v in tab.items() if k[0] == l})
for e in es: print(' ·', e)
