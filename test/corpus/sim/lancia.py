"""Simulatore del motore quiz (13/12/2026 sera, richiesta dell'utente: «spazio di simulazione», modello simulato = sottoagente Haiku).
Lancia in parallelo un processo di coda_vera.py --sim per ogni unità del campione e per ogni variante: ogni processo si ferma alla
prima richiesta nuova, così un lotto del modello simulato risponde a tutte le richieste in attesa insieme (meno sottoagenti, meno token).
Campione fisso = le prime unità dei giri g57 giudicati da Opus (chimica-it seme 57, fisica seme 26, 20 unità × 10): confronto con il vero.
Uso:  python3 test/corpus/sim/lancia.py --variante base [--unita 4] [--q 10] [--extra "--perche sempre"]
Stato: python3 test/corpus/sim/stato.py   ·   Cartella del ponte (locale, ignorata da git): test/artifacts/sim/"""
import argparse, os, subprocess, sys, shlex
QUI = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(QUI, '..', '..', '..'))
SIM = os.path.join(R, 'test', 'artifacts', 'sim')
CAMPIONE = [('chimica-it', ['--seme', '57', '--testo', 'test/artifacts/chimica-it-intero.json']), ('fisica', ['--seme', '26', '--libro', 'fisica'])]
sys.path.insert(0, os.path.join(QUI, '..'))
from divieto import controlla
a = argparse.ArgumentParser(); a.add_argument('--variante', required=True); a.add_argument('--unita', type=int, default=4); a.add_argument('--q', type=int, default=10)
a.add_argument('--chiavi', default='gemini,cohere', help="chiavi finte che l'app vede: decidono il budget delle finestre (g57 fisica: Groq esaurito → gemini,cohere)")
a.add_argument('--extra', default='', help='opzioni in più per coda_vera.py (es. --perche sempre)'); a.add_argument('--dist', default='')
arg = a.parse_args()
controlla([{'libro': l} for l, _ in CAMPIONE])   # ogni processo ricontrolla la sua fonte: qui si dice subito, non in un registro
os.makedirs(os.path.join(SIM, 'log'), exist_ok=True)
env = dict(os.environ, IMC_CHIAVI=arg.chiavi, PYTHONUNBUFFERED='1')
if arg.dist: env['IMC_TEST_DIST'] = arg.dist
for libro, opz in CAMPIONE:
    for i in range(arg.unita):
        et = 'sim-%s-%s-u%d' % (arg.variante, libro, i)
        cmd = [sys.executable, 'test/corpus/coda_vera.py', *opz, '--unita', '20', '--sel', str(i), '--q', str(arg.q), '--etichetta', et,
               '--sim', SIM, '--tetto-min', '900', '--stallo-min', '900', *shlex.split(arg.extra)]
        log = open(os.path.join(SIM, 'log', et + '.log'), 'w')
        p = subprocess.Popen(cmd, cwd=R, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        open(os.path.join(SIM, 'log', et + '.pid'), 'w').write(str(p.pid))
        print(et, p.pid)
