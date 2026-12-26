"""R15 (U-121): cricchetto delle attese fisse negli E2E. Un'attesa fissa (wait_for_timeout, time.sleep, waitForTimeout)
rende il test lento quando la macchina è veloce e instabile quando è lenta: si aspetta una condizione (wait_for_function,
wait_for_selector, expect_*), non un tempo. Il conteggio può solo scendere: se sale, il test fallisce; se scende, abbassa LIMITE.
Uso: python3 test/cricchetto_attese.py [--elenco]   (--elenco: conteggio per file, dal più alto)"""
import os, re, sys
LIMITE = 538   # 26/12/2026: -12 (spiegazioni con l'orologio finto e le attese a condizione). 19/12/2026 notte: -7 (unione con il ramo condiviso: tolto l'aspetto classico). 19/12/2026 notte: -1 (audit n. 13: carte_pilota aspetta le opzioni invece di 150 ms). 19/12/2026 sera: -1 (deboli: tolto il tocco sulla card «Sotto-step più deboli»). 19/12/2026: -4 (Studio a 3 viste: i test nuovi e spostati aspettano condizioni). 09/12/2026 sera: -1 (D10 tolto il test delle note; i test nuovi aspettano condizioni). 09/12/2026: -1 (i test nuovi della notte aspettano condizioni). 08/12/2026: -1 in aspetto (fine della View Transition invece di 500 ms). 06/12/2026, v0.80.1: -1 in calcoli (attesa diventata condizione). R15-b: erano 585 su main 6d2d5fe; la porta 0 ha tolto le 9 attese del server (e 6 commenti che le citavano)
QUI = os.path.dirname(os.path.abspath(__file__))
ATTESA = re.compile(r'\b(?:wait_for_timeout|waitForTimeout)\s*\(|\btime\.sleep\s*\(')
conta = {}
# 14/12 (decisione dell'utente, voce 79): si contano solo i test. Fuori test/corpus (strumenti del laboratorio del motore quiz,
# es. sim/stato.py che interroga i file ogni 3 s) e test/artifacts (prodotti e ambienti locali, es. la .venv con pip e numpy).
FUORI = {os.path.join(QUI, 'corpus'), os.path.join(QUI, 'artifacts')}
for radice, cartelle, files in os.walk(QUI):
    cartelle[:] = [c for c in cartelle if os.path.join(radice, c) not in FUORI]
    for f in files:
        p = os.path.join(radice, f)
        if f.endswith(('.py', '.mjs', '.js')) and os.path.abspath(p) != os.path.abspath(__file__):
            n = len(ATTESA.findall(open(p, encoding='utf-8', errors='replace').read()))
            if n: conta[os.path.relpath(p, os.path.dirname(QUI))] = n
tot = sum(conta.values())
if '--elenco' in sys.argv:
    for k, v in sorted(conta.items(), key=lambda x: -x[1]): print('%5d  %s' % (v, k))
print('attese fisse: %d in %d file (limite %d)' % (tot, len(conta), LIMITE))
if tot > LIMITE:
    print('FAIL: %d attese fisse in più. Aspetta una condizione (wait_for_function/wait_for_selector) invece di un tempo.' % (tot - LIMITE)); sys.exit(1)
if tot < LIMITE: print('nota: sono scese di %d, abbassa LIMITE a %d in test/cricchetto_attese.py' % (LIMITE - tot, tot))
print('TUTTO OK cricchetto attese fisse')
