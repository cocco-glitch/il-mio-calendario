"""26/12/2026: un test che stampa SALTATO è rosso in CI e resta consentito in locale, col motivo scritto. spiegazioni.py cercava un file di una vecchia macchina: saltava anche in CI e il gruppo era verde.
Qui gira il vero tutti.sh con due test finti. E nessun test legge più file da una cartella personale. Uso: python3 test/salto_in_ci.py"""
import glob, os, re, shutil, subprocess, sys, tempfile
QUI = os.path.dirname(os.path.abspath(__file__)); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → ' + str(d)[:400]))
    if not c: err.append(m)
D = tempfile.mkdtemp(prefix='imc-salto-'); os.makedirs(D + '/test'); os.makedirs(D + '/dist')
with open(os.path.join(QUI, 'tutti.sh'), encoding='utf-8') as f: s = f.read()
with open(D + '/test/tutti.sh', 'w', encoding='utf-8') as f: f.write(re.sub(r'^PY="[^"]*"', 'PY="buono salta"', re.sub(r'^MJS="[^"]*"', 'MJS=""', s, flags=re.M), flags=re.M))
for n, t in (('buono', 'TUTTO OK'), ('salta', 'SALTATO: manca il file di prova'), ('durate-ci', '')):
    with open(D + '/test/' + n + ('.py' if t else '.txt'), 'w') as f: f.write('print(%r)' % t if t else 'buono 1 m\nsalta 1 m\n')
subprocess.run(['git', 'init', '-q', D], check=True)
def giro(ci, solo):
    amb = {k: v for k, v in os.environ.items() if k not in ('GITHUB_ACTIONS', 'GRUPPO', 'DURATE', 'ELENCO') and not k.startswith('GIT_')}; r = subprocess.run(['bash', 'test/tutti.sh'], cwd=D, env=dict(amb, SENZA_BUILD='1', SOLO=solo, **({'GITHUB_ACTIONS': 'true'} if ci else {})), capture_output=True, text=True); return r.returncode, r.stdout + r.stderr
rc, t = giro(False, 'buono salta'); ok(rc == 0 and '1 ok, 0 falliti, 1 saltati' in t and 'manca il file di prova' in t, 'in locale: saltato, col motivo, senza fermare', [rc, t])
rc, t = giro(True, 'buono salta'); ok(rc != 0 and '1 ok, 1 falliti, 0 saltati' in t and 'manca il file di prova' in t, 'in CI: rosso, col motivo', [rc, t])
rc, t = giro(True, 'buono'); ok(rc == 0 and '1 ok, 0 falliti' in t, 'in CI: un test verde resta verde', [rc, t]); shutil.rmtree(D, ignore_errors=True)
CASA = re.compile(r'[\'"`](?:/home/|/Users/|/root/|[A-Z]:[\\\\/])'); fuori = [os.path.basename(f) for f in glob.glob(QUI + '/*.py') + glob.glob(QUI + '/*.mjs') if CASA.search(open(f, encoding='utf-8').read()) and os.path.basename(f) != os.path.basename(__file__)]
ok(not fuori, 'nessun test legge da una cartella personale', fuori); print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK'); sys.exit(1 if err else 0)
