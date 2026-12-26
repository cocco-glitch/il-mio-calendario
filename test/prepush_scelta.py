"""26/12/2026: il pre-push non aveva scelto altro_account con 06-drive.ts cambiato. Il criterio delle co-modifiche era spento (git rifiutava il formato e l'errore spariva) e un diff fallito valeva «niente da provare».
Qui: un progetto finto con la sua storia git, poi un git finto che fallisce. Nessun browser, nessuna rete. Uso: python3 test/prepush_scelta.py"""
import os, shutil, subprocess, sys, tempfile
RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(RADICE, 'scripts')); import prepush
err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → ' + str(d)[:400]))
    if not c: err.append(m)
_, py, _ = prepush.voci_tutti(); mancano = sorted({t for l in prepush.LEGATI.values() for t in l} - set(py)); ok(not mancano, 'ogni test legato a un file esiste in tutti.sh', mancano)
D = tempfile.mkdtemp(prefix='imc-prepush-'); P = os.path.join(D, 'p'); VERO = shutil.which('git'); PULITO = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
def git(*a): return subprocess.run([VERO, '-c', 'user.name=prova', '-c', 'user.email=prova@example.com', '-c', 'core.hooksPath=/dev/null', *a], cwd=P, env=PULITO, capture_output=True, text=True, check=True).stdout.strip()
def scrivi(f, t):
    os.makedirs(os.path.dirname(os.path.join(P, f)), exist_ok=True)
    with open(os.path.join(P, f), 'w', encoding='utf-8') as x: x.write(t)
TEST = ['alfa', 'beta', 'gamma', 'delta', 'epsi', 'zeta'] + prepush.ACCESSO; os.makedirs(P); git('init', '-q', '-b', 'main')
os.makedirs(P + '/scripts'); shutil.copy(prepush.__file__, P + '/scripts/prepush.py'); scrivi('test/tutti.sh', 'MJS=""\nPY="%s"\nNON_BLOCCANTI=""\n' % ' '.join(TEST)); scrivi('test/durate-ci.txt', ''.join('%s 5 m\n' % t for t in TEST))
for t in TEST: scrivi('test/%s.py' % t, '# prova\n')
git('add', '-A'); git('commit', '-qm', 'i test')   # a parte: nati insieme al file, sarebbero legati tutti e il legame non varrebbe niente
scrivi('src/cosa.ts', 'const a = 1;\n'); scrivi('src/06-drive.ts', 'const d = 1;\n'); scrivi('docs/x.md', 'a\n'); git('add', '-A'); git('commit', '-qm', 'inizio')
scrivi('src/cosa.ts', 'const a = 2;\n'); scrivi('test/alfa.py', '# prova due\n'); git('commit', '-qam', 'insieme'); BASE = git('rev-parse', 'HEAD'); git('update-ref', 'refs/remotes/origin/main', BASE)
def giro(base, fino, stdin=None, guasto=''):
    """Lo script vero sul progetto finto. guasto = il comando di git che fallisce."""
    f = os.path.join(D, 'finto'); os.makedirs(f, exist_ok=True)
    with open(f + '/git', 'w') as x: x.write('#!/bin/bash\nif [ "$1" = "%s" ]; then echo "fatal: guasto finto" >&2; exit 128; fi\nexec "%s" "$@"\n' % (guasto or 'nessuno', VERO))
    os.chmod(f + '/git', 0o755); a = ['--gancio', '--elenco'] if stdin else [base, '--fino', fino, '--elenco']
    r = subprocess.run([sys.executable, 'scripts/prepush.py', *a], cwd=P, env=dict(PULITO, PATH=f + os.pathsep + os.environ['PATH']), input=stdin or '', capture_output=True, text=True); return r.returncode, r.stdout + r.stderr
def cambia(f, t): scrivi(f, t); git('commit', '-qam', 'cambia ' + f); return git('rev-parse', 'HEAD')
uno = cambia('src/cosa.ts', 'const a = 3;\n'); rc, t = giro(BASE, uno); ok(rc == 0 and '1× con cosa.ts' in t and '    alfa ' in t, 'il test cambiato in passato insieme al file viene scelto', t)
due = cambia('src/06-drive.ts', 'const d = 2;\n'); rc, t = giro(uno, due); fuori = [x for x in prepush.ACCESSO if '    %s ' % x not in t]; ok(rc == 0 and not fuori, 'con 06-drive.ts cambiato girano tutti i test dell’accesso', [fuori, t])
RIGA = 'refs/heads/x %s refs/heads/x %s\n'
for nome, g in (('diff', 'diff'), ('log', 'log')):
    for come, stdin in (('a mano', None), ('dal gancio', RIGA % (due, uno))):
        rc, t = giro(uno, due, stdin, g); ok(rc != 0 and 'ROSSO' in t and 'guasto finto' in t and 'niente da provare' not in t, 'git %s fallisce, %s: rosso, col motivo' % (nome, come), [rc, t])
rc, t = giro('inventata', due); ok(rc != 0 and 'niente da provare' not in t, 'una base che non esiste: rosso', [rc, t])
rc, t = giro(due, due); ok(rc == 0 and 'niente da provare' in t, 'nessun file cambiato: come prima, niente da provare', [rc, t])
tre = cambia('docs/x.md', 'b\n'); rc, t = giro(due, tre); ok(rc == 0 and 'nessuno di codice: niente da provare' in t, 'solo documenti: come prima, niente da provare', [rc, t])
rc, t = giro(None, None, RIGA % (due, '1' * 40)); ok(rc == 0 and 'E2E scelti' in t, 'ramo remoto che qui non si conosce: si confronta con main, come prima', [rc, t])
shutil.rmtree(D, ignore_errors=True); print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK'); sys.exit(1 if err else 0)
