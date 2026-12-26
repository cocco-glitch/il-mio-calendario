"""24/12/2026: il verdetto della prova dei tempi (comune_base.verdetto, usato da prestazioni.py). Misure vere di «primo disegno mese» del 24/12, senza browser:
stesso codice su macchina libera, su macchina 1,75 volte più lenta (CPU 7x) e app rallentata apposta di 45 ms, che la prova di prima (solo < 200 ms) dava verde."""
import os, shutil, socket, subprocess, sys, tempfile
for k in [k for k in os.environ if k.startswith('GIT_')]: del os.environ[k]   # lanciato da un gancio di git: qui sotto si fanno repo di prova, mai comandi su quello vero
import comune_base
from comune_base import verdetto, LIMITE, RAPPORTO
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
def caso(nome, nuove, vecchie, verde, parola, *a):
    v, m = verdetto(nuove, vecchie, *a); ok(v is verde and parola in m, '%s: %s, «%s»' % (nome, 'verde' if v else 'rosso', m))
ok((LIMITE, RAPPORTO) == (200, 1.25), 'limite 200 ms e rapporto 1,25: si cambiano solo con una decisione scritta in CONSTRAINTS.md')
caso('stesso codice, macchina libera', [146], [144], True, '1.01')
caso('app +45 ms, sotto i 200', [167], [120.5], False, 'RALLENTAMENTO')
caso('app +45 ms, il caso più piccolo misurato', [165], [129], False, 'RALLENTAMENTO')
caso('stesso codice, macchina lenta', [255], [240.5], False, 'macchina lenta, misura non valida')
caso('lenta la macchina e anche l’app', [330], [240], False, 'RALLENTAMENTO')
caso('la goccia: poco più della base, ma oltre il limite', [205], [190], False, 'oltre il limite')
caso('proprio 200', [200], [199], False, 'oltre il limite')
caso('rapporto proprio 1,25', [150], [120], True, '1.25')
caso('una pagina lentissima non decide', [140, 142, 900, 141, 139], [138, 141, 140, 142, 139], True, '1.01')
caso('senza base, sotto', [150], [], True, 'senza base'); caso('senza base, sopra', [227], [], False, 'senza base')
# esempio costruito (non misurato): stesso codice, la macchina rallenta a metà giro. Dividere le due mediane darebbe 1,65: un rallentamento che non c'è
A, B = [110, 112, 114, 190, 192, 194, 196], [109, 111, 113, 115, 191, 193, 195]
ok(sorted(A)[3] / sorted(B)[3] > RAPPORTO, 'l’esempio inganna davvero il rapporto fra le mediane (%.2f)' % (sorted(A)[3] / sorted(B)[3])); caso('macchina che rallenta a metà giro', A, B, True, '1.01')
# 25/12: «Oggi», tetto 130 e rallentamento ripetuto in almeno 8 coppie su 10. Le prime due sono misure vere: lo stesso codice su macchina rumorosa (il rosso falso di prima, 3 pagine)
caso('Oggi, stesso codice, macchina rumorosa', [122, 76, 64, 82, 82, 61, 83, 76, 76, 65], [59, 77, 79, 74, 59, 81, 75, 162, 59, 76], True, 'volte la base', 130, 8)
caso('Oggi, app 1,6 volte più lenta, sotto il tetto', [112] * 10, [70] * 10, False, 'RALLENTAMENTO', 130, 8)
caso('Oggi, più lenta in 8 pagine su 10', [100] * 8 + [70] * 2, [70] * 10, False, 'RALLENTAMENTO', 130, 8)
caso('Oggi, più lenta in 7 pagine su 10: può essere il caso', [100] * 7 + [70] * 3, [70] * 10, True, '1.43', 130, 8)
caso('Oggi, 6 pagine lentissime: decide il tetto', [140] * 6 + [70] * 4, [70] * 10, False, 'oltre il limite', 130, 8)
ok(not any(verdetto([n] * 10, [b] * 10, 130, 8)[0] for n in range(130, 300, 5) for b in range(40, 300, 5)), 'Oggi: mai verde da 130 ms in su, qualunque sia la base')
ok(not any(verdetto([n], [b])[0] for n in range(200, 400, 5) for b in range(60, 400, 5)), 'mai verde da 200 ms in su, qualunque sia la base')
# 24/12: da dove arriva la base in CI. Il passo dei test ha la rete chiusa (rete_chiusa.py): lì `git fetch` fallisce sempre, e la base dev'esserci già (scarica_base.sh)
D = tempfile.mkdtemp(); QUI = os.path.dirname(os.path.abspath(__file__)); SCARICA = os.path.join(QUI, 'ci', 'scarica_base.sh')
def git(dove, *a): return subprocess.run(['git', '-c', 'user.name=prova', '-c', 'user.email=prova@example.com', *a], cwd=dove, capture_output=True, text=True, check=True).stdout.strip()
def scarica(dove, **amb): r = subprocess.run(['bash', SCARICA], cwd=dove, env={**os.environ, 'ATTESE': '0 0 0', **amb}, capture_output=True, text=True); return r.returncode, r.stdout
finto = os.path.join(D, 'finto'); os.makedirs(finto)
with open(os.path.join(finto, 'git'), 'w') as f: f.write('#!/bin/bash\n[ "$1" = fetch ] || { echo abc1234; exit 0; }\nn=$(cat "$CONTO" 2>/dev/null || echo 0); echo $((n + 1)) > "$CONTO"; [ $n -lt $GUASTI ] && { echo "fatal: rete giù" >&2; exit 128; }; exit 0\n')
os.chmod(os.path.join(finto, 'git'), 0o755); via = finto + os.pathsep + os.environ['PATH']
for guasti, atteso, giri in ((0, 0, 1), (2, 0, 3), (99, 1, 4)):
    conto = os.path.join(D, 'conto%d' % guasti); u, t = scarica(D, PATH=via, GUASTI=str(guasti), CONTO=conto)
    with open(conto) as f: n = int(f.read())
    ok((u, n) == (atteso, giri) and (guasti == 0 or 'fatal: rete giù' in t) and ('::error::' in t) == bool(atteso), 'base, git che fallisce %d volte: %d tentativi, %s' % (guasti, n, 'rosso, col motivo di git' if u else 'scaricata'))
orig = os.path.join(D, 'orig'); os.makedirs(orig); git(orig, 'init', '-q', '-b', 'main')
for k in ('uno', 'due'): git(orig, 'commit', '-q', '--allow-empty', '-m', k)
git(orig, 'checkout', '-q', '-b', 'ramo'); git(orig, 'commit', '-q', '--allow-empty', '-m', 'tre'); main, prima = git(orig, 'rev-parse', 'main'), git(orig, 'rev-parse', 'main^')
for ramo, attesa in (('ramo', main), ('main', prima)):
    c = os.path.join(D, 'c-' + ramo); git(D, 'clone', '-q', '--depth=1', '--single-branch', '-b', ramo, 'file://' + orig, c); comune_base.REPO = c; u, _ = scarica(c); git(c, 'remote', 'set-url', 'origin', 'file:///non/esiste')
    ok(u == 0 and comune_base.riferimento() == attesa, 'clone a un commit solo su «%s»: la base è %s, senza altra rete' % (ramo, 'origin/main' if ramo == 'ramo' else 'il commit precedente'))
c = os.path.join(D, 'chiusa'); git(D, 'clone', '-q', '--depth=1', '--single-branch', '-b', 'ramo', 'file://' + orig, c); git(c, 'remote', 'set-url', 'origin', 'https://example.invalid/x.git'); comune_base.REPO = c
with socket.socket() as s: s.bind(('127.0.0.1', 0)); porta = s.getsockname()[1]
proxy = subprocess.Popen([sys.executable, os.path.join(QUI, 'ci', 'rete_chiusa.py'), str(porta)], stdout=subprocess.PIPE, text=True); proxy.stdout.readline(); era = {k: os.environ.pop(k, None) for k in ('https_proxy', 'HTTPS_PROXY', 'IMC_BASE_DIST')}; os.environ['https_proxy'] = 'http://127.0.0.1:%d' % porta
dove, motivo = comune_base.base(); proxy.terminate(); proxy.wait(); os.environ.pop('https_proxy'); os.environ.update({k: v for k, v in era.items() if v is not None})
ok(dove is None and '403' in motivo, 'rete chiusa e base mai scaricata: niente base, e il motivo dice perché (%s)' % motivo)
with open(os.path.join(QUI, '..', '.github', 'workflows', 'deploy-pages.yml'), encoding='utf8') as f: w = f.read()
e2e = w[w.index('- name: Base per la prova dei tempi'):]; ok(w.count('scarica_base.sh') == 1 and e2e.index('scarica_base.sh') < e2e.index('rete_chiusa.py 8899') < e2e.index('https_proxy:') < e2e.index('bash test/tutti.sh'), 'nel workflow la base si scarica prima di chiudere la rete e dei test')
shutil.rmtree(D, ignore_errors=True)
print('\nTUTTO OK' if not err else '\nERRORI: %d' % len(err)); raise SystemExit(1 if err else 0)
