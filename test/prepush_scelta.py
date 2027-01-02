"""26/12/2026: il pre-push non aveva scelto altro_account con 06-drive.ts cambiato. Il criterio delle co-modifiche era spento (git rifiutava il formato e l'errore spariva) e un diff fallito valeva «niente da provare».
Qui: un progetto finto con la sua storia git, poi un git finto che fallisce, e il gancio vero senza git, Python o script. Nessun browser, nessuna rete. Uso: python3 test/prepush_scelta.py"""
import os, re, select, shutil, subprocess, sys, tempfile, time
RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(RADICE, 'scripts')); import prepush
err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → ' + str(d)[:400]))
    if not c: err.append(m)
_, py, _ = prepush.voci_tutti(); mancano = sorted({t for l in prepush.LEGATI.values() for t in l} - set(py)); ok(not mancano, 'ogni test legato a un file esiste in tutti.sh', mancano)
# 02/01/2027 (N136): '03-modello.ts' era scritto due volte in LEGATI: Python tiene l'ultima senza dire niente, e le prove dell'unione aggiunte alla prima non giravano mai
riga = next(r for r in open(prepush.__file__, encoding='utf-8') if r.startswith('LEGATI = ')); nomi = re.findall(r"'([\w-]+\.(?:ts|json|py|js))'", riga); doppi = sorted({n for n in nomi if nomi.count(n) > 1})
ok(len(nomi) >= 20 and not doppi, 'nessun file è scritto due volte in LEGATI (%d)' % len(nomi), doppi or nomi)
# 01/01 (N127): salto_in_ci, 1 secondo, rosso solo in CI. Chi legge TUTTI i test o tutti i sorgenti può cadere per qualunque file: coi punti non si prevede, quindi sta fra i fissi (gli ultimi due, 38 s, con il sì di B: meno di una CI persa)
TUTTO = re.compile(r"(?:os\.walk|glob\.glob)\((?:QUI \+ '/\*\.py'|SRC\)|'src/\*\*/\*\.ts'|os\.path\.join\((?:QUI, '\.\.'|RADICE|RAD), 'src')")
largo = {t for t in py if TUTTO.search(open(os.path.join(RADICE, 'test', t + '.py'), encoding='utf-8').read())}; fissi_ora = {*prepush.STATICI, *prepush.SEMPRE}
ok(len(largo) >= 9 and largo <= fissi_ora, 'chi legge tutti i test o tutti i sorgenti gira a ogni spinta (%d)' % len(largo), sorted(largo - fissi_ora))
# 27/12: la velocità gira per prima; si rimisura solo se è la macchina (oltre il limite anche la versione online), al più 3 volte
V, L, S = '  ok  oggi', 'FAIL oggi < 130 ms: oltre il limite, con la base sotto: 1.40 volte la base', 'FAIL errori < 200 ms: macchina lenta, misura non valida (anche la base è oltre il limite)'
for nome, esiti, atteso in (('verde subito', [(0, V)], (True, 1)), ('più lenta dell’online: rosso al primo colpo', [(1, L), (0, V)], (False, 1)), ('una non valida e una più lenta insieme: rosso al primo colpo', [(1, S + '\n' + L), (0, V)], (False, 1)),
        ('non valida, poi verde', [(1, S), (0, V)], (True, 2)), ('non valida, poi più lenta', [(1, S), (1, L), (0, V)], (False, 2)), ('tre non valide: rosso', [(1, S)] * 4, (False, 3)), ('non valida, ma anche un errore', [(1, S + '\nTypeError: x'), (0, V)], (False, 1)), ('esce con errore senza dire perché', [(1, ''), (0, V)], (False, 1))):
    n = []; r = prepush.velocita(['prestazioni'], lambda t: (n.append(t), subprocess.CompletedProcess(t, esiti[len(n) - 1][0], esiti[len(n) - 1][1], ''))[1]); ok((r, len(n)) == atteso, 'velocità, %s' % nome, [r, len(n)])
ok(prepush.velocita([], None), 'velocità: niente da misurare, si va avanti')
D = tempfile.mkdtemp(prefix='imc-prepush-'); P = os.path.join(D, 'p'); VERO = shutil.which('git'); PULITO = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
def git(*a): return subprocess.run([VERO, '-c', 'user.name=prova', '-c', 'user.email=prova@example.com', '-c', 'core.hooksPath=/dev/null', *a], cwd=P, env=PULITO, capture_output=True, text=True, check=True).stdout.strip()
def scrivi(f, t):
    os.makedirs(os.path.dirname(os.path.join(P, f)), exist_ok=True)
    with open(os.path.join(P, f), 'w', encoding='utf-8') as x: x.write(t)
TEST = ['forma_rami', 'alfa', 'beta', 'gamma', 'delta', 'epsi', 'zeta', 'set_pilota', 'rami_installa', 'prestazioni'] + prepush.PIANO + prepush.ACCESSO; os.makedirs(P); git('init', '-q', '-b', 'main')
os.makedirs(P + '/scripts'); shutil.copy(prepush.__file__, P + '/scripts/prepush.py'); scrivi('test/tutti.sh', 'MJS=""\nPY="%s"\nNON_BLOCCANTI=""\n' % ' '.join(TEST)); scrivi('test/durate-ci.txt', ''.join('%s %d m\n' % (t, 0 if t in ('alfa', 'beta') else 5) for t in TEST))
for t in TEST: scrivi('test/%s.py' % t, '# prova\n')
scrivi('test/zeta.py', "import os, runpy\nos.environ['PARTE'] = '2'; runpy.run_path(os.path.join('test', 'epsi.py'), run_name='__main__')\n")
git('add', '-A'); git('commit', '-qm', 'i test')   # a parte: nati insieme al file, sarebbero legati tutti e il legame non varrebbe niente
PIANO = ['src/07-pianificatore.ts', 'src/su-richiesta/07-adattapiano.ts', 'src/su-richiesta/07-contiricalcolo.ts', 'src/su-richiesta/07-motorepiano.ts', 'src/su-richiesta/07-ricalcola.ts']   # chi calcola il piano
scrivi('src/cosa.ts', 'const a = 1;\n'); scrivi('src/06-drive.ts', 'const d = 1;\n'); scrivi('src/su-richiesta/07-setpilota.ts', 'const s = 1;\n'); [scrivi(f, 'const p = 1;\n') for f in PIANO]; scrivi('chunks.json', '{}\n'); scrivi('docs/x.md', 'a\n'); git('add', '-A'); git('commit', '-qm', 'inizio')
scrivi('src/cosa.ts', 'const a = 2;\n'); scrivi('test/alfa.py', '# prova due\n'); git('commit', '-qam', 'insieme'); BASE = git('rev-parse', 'HEAD'); git('update-ref', 'refs/remotes/origin/main', BASE)
def giro(base, fino, stdin=None, guasto='', dove=None, sporco=''):
    """Lo script vero sul progetto finto. guasto = il comando di git che fallisce. Dal gancio la cartella sta sul commit spinto, come dev'essere (N78.e); dove = un altro commit; sporco = un file lasciato con modifiche non salvate."""
    if stdin: git('switch', '-q', '--detach', dove or stdin.split()[1])
    if sporco: scrivi(sporco, 'non salvato\n')
    f = os.path.join(D, 'finto'); os.makedirs(f, exist_ok=True)
    with open(f + '/git', 'w') as x: x.write('#!/bin/bash\nif [ "$1" = "%s" ]; then echo "fatal: guasto finto" >&2; exit 128; fi\nexec "%s" "$@"\n' % (guasto or 'nessuno', VERO))
    os.chmod(f + '/git', 0o755); a = ['--gancio', '--elenco'] if stdin else [base, '--fino', fino, '--elenco']
    r = subprocess.run([sys.executable, 'scripts/prepush.py', *a], cwd=P, env=dict(PULITO, PATH=f + os.pathsep + os.environ['PATH']), input=stdin or '', capture_output=True, text=True)
    if sporco: git('checkout', '-q', '--', sporco) if git('ls-files', sporco) else os.remove(os.path.join(P, sporco))
    if stdin: git('switch', '-q', 'main')
    return r.returncode, r.stdout + r.stderr
# 01/01 (N127): a pari punti sceglieva l'ordine casuale degli insiemi di Python: stesso commit, prove diverse, e un rosso non si ripeteva. Trenta prove alla pari, posto per cinque, quattro semi diversi
SEMI = """import os, sys, tempfile; sys.path.insert(0, sys.argv[1]); import prepush as p
with tempfile.TemporaryDirectory() as d:
    nomi = ['prova%02d' % i for i in range(30)]; p.TESTI = d
    for i, n in enumerate(nomi): open(os.path.join(d, n + '.py'), 'w').write('parolaunica%02d comune' % i)
    p.git = lambda *a, **k: '\\n'.join('+ parolaunica%02d' % i for i in range(30)); p.comodifiche = lambda fino: {}
    print(' '.join(p.scegli(['src/x.ts'], nomi[::-1], {n: 20 for n in nomi}, 100.0, rango='a..b')[0]))"""
liste = [subprocess.run([sys.executable, '-c', SEMI, os.path.join(RADICE, 'scripts')], env=dict(PULITO, PYTHONHASHSEED=x), capture_output=True, text=True).stdout.strip() for x in '1234']
ok(liste == ['prova00 prova01 prova02 prova03 prova04'] * 4, 'a pari punti decide il nome: stesso commit, stesse prove', liste)
def cambia(f, t): scrivi(f, t); git('commit', '-qam', 'cambia ' + f); return git('rev-parse', 'HEAD')
gm0 = cambia('test/epsi.py', '# prova due\n'); rc, t = giro(BASE, gm0); ok(rc == 0 and '    epsi ' in t and '    zeta ' in t, 'una prova che ne lancia un’altra (runpy) entra quando entra lei (01/01, di G: forma_rami)', t); BASE = gm0
uno = cambia('src/cosa.ts', 'const a = 3;\n'); rc, t = giro(BASE, uno); ok(rc == 0 and '1× con cosa.ts' in t and '    alfa ' in t, 'il test cambiato in passato insieme al file viene scelto', t)
due = cambia('src/06-drive.ts', 'const d = 2;\n'); rc, t = giro(uno, due); fuori = [x for x in prepush.ACCESSO if '    %s ' % x not in t]; ok(rc == 0 and not fuori, 'con 06-drive.ts cambiato girano tutti i test dell’accesso', [fuori, t])
# 01/01 (N127): la scala dell'argomento (be3c1073) aveva tolto una funzione che forma_rami chiama: 22 s, non scelta su 146, rossa solo in CI. Gira con ogni file del layout a rami, anche nuovo, coi pezzi che carica, con 07-studio.ts e coi dati di prova
for f in ('src/su-richiesta/07-rami2voci.ts', 'src/su-richiesta/07-raminuovissimo.ts', 'src/su-richiesta/07-studionuovo.ts', 'src/su-richiesta/07-mascotte.ts', 'src/su-richiesta/07-materiali.ts', 'src/su-richiesta/07-sessionestudio.ts', 'src/07-studio.ts', 'test/forma_base.js'):
    scrivi(f, '// x\n'); git('add', '-A'); git('commit', '-qm', 'rami'); fr = git('rev-parse', 'HEAD'); rc, t = giro(due, fr); ok(rc == 0 and '    forma_rami ' in t, 'con %s cambiato gira forma_rami' % f.split('/')[-1], t); due = fr
sp = cambia('src/su-richiesta/07-setpilota.ts', 'const s = 2;\n'); rc, t = giro(due, sp); ok(rc == 0 and '    set_pilota ' in t and '    forma_rami ' not in t, 'con 07-setpilota.ts cambiato gira set_pilota (26/12: rosso solo in CI), e non forma_rami', t)
ch = cambia('chunks.json', '{"x.js": {}}\n'); rc, t = giro(sp, ch); ok(rc == 0 and '    rami_installa ' in t, 'con chunks.json cambiato gira rami_installa: conta i pezzi del layout nuovo (31/12: rosso solo in CI)', t); sp = ch
for f in PIANO:
    pc = cambia(f, 'const p = 2;\n'); rc, t = giro(sp, pc); ok(rc == 0 and 'tagli_simulazione' in prepush.PIANO and all('    %s ' % x in t or x in re.search(r'  fissi: (.*)', t).group(1).split(', ') for x in prepush.PIANO), 'con ' + f.split('/')[-1] + ' cambiato girano ' + ', '.join(prepush.PIANO) + ' (26/12 e 01/01: rossi solo in CI)', t); sp = pc
RIGA = 'refs/heads/x %s refs/heads/x %s\n'
for nome, g in (('diff', 'diff'), ('log', 'log')):
    for come, stdin in (('a mano', None), ('dal gancio', RIGA % (due, uno))):
        rc, t = giro(uno, due, stdin, g); ok(rc != 0 and 'ROSSO' in t and 'guasto finto' in t and 'niente da provare' not in t, 'git %s fallisce, %s: rosso, col motivo' % (nome, come), [rc, t])
rc, t = giro('inventata', due); ok(rc != 0 and 'niente da provare' not in t, 'una base che non esiste: rosso', [rc, t])
rc, t = giro(due, due); ok(rc == 0 and 'niente da provare' in t, 'nessun file cambiato: come prima, niente da provare', [rc, t])
tre = cambia('docs/x.md', 'b\n'); rc, t = giro(sp, tre); ok(rc == 0 and 'nessuno di codice: niente da provare' in t, 'solo documenti: come prima, niente da provare', [rc, t])
rc, t = giro(None, None, RIGA % (due, '1' * 40)); ok(rc == 0 and 'E2E scelti' in t, 'ramo remoto che qui non si conosce: si confronta con main, come prima', [rc, t])
# 31/12 (N78.e): main spinto da una cartella ferma su un altro commit: provata la versione vecchia, verde. Ora si ferma prima di ogni prova e dice i due hash e che cosa fare
VIA = 'nessuna prova fatta'
rc, t = giro(None, None, RIGA % (due, uno), dove=uno); ok(rc != 0 and VIA in t and due[:12] in t and uno[:12] in t and 'git switch --detach' in t and 'E2E scelti' not in t, 'commit spinto diverso da quello della cartella: fermata, coi due hash e che cosa fare', [rc, t])
rc, t = giro(None, None, RIGA % (due, uno) + RIGA.replace('/x', '/y') % (uno, BASE), dove=due); ok(rc != 0 and VIA in t and 'refs/heads/y' in t, 'due rami insieme, il secondo su un altro commit: fermata, e dice quale', [rc, t])
rc, t = giro(None, None, RIGA % (due, uno), dove=due); ok(rc == 0 and 'E2E scelti' in t, 'stesso commit, cartella pulita: si prova', [rc, t])
for nome, f, ferma in (('file dell’app cambiato', 'src/su-richiesta/07-setpilota.ts', True), ('prova cambiata', 'test/gamma.py', True), ('file nuovo mai aggiunto', 'src/nuovo.ts', True), ('documento cambiato', 'docs/x.md', False), ('pacchetti riscritti dalla build', 'studio/pacchetti/a.json', False)):
    rc, t = giro(None, None, RIGA % (due, uno), sporco=f); ok((rc != 0 and VIA in t and f in t and 'git stash -u' in t) if ferma else (rc == 0 and VIA not in t), 'non salvato, %s: %s' % (nome, 'fermata, e dice quale file' if ferma else 'come prima, si prova'), [rc, t])
rc, t = giro(None, None, '(delete) %s refs/heads/x %s\n' % ('0' * 40, uno), dove=uno) ; ok(rc == 0 and VIA not in t, 'cancellazione di un ramo: come prima, passa', [rc, t])
rc, t = giro(None, None, 'refs/tags/v1 %s refs/tags/v1 %s\n' % (due, '0' * 40), dove=uno); ok(VIA not in t, 'etichetta: come prima', [rc, t])
# 27/12: l'uscita 2 è arrivata su GitHub a pezzi, e tre spinte di sole prove hanno saltato la velocità senza dirlo. Se l'app del ramo è diversa da main si misura, qualunque cosa contenga l'ultimo pezzo
sola = cambia('test/beta.py', '# prova due\n'); rc, t = giro(None, None, RIGA % (sola, tre)); ok(rc == 0 and '    beta ' in t and '    prestazioni ' in t and "l'app del ramo" in t, 'spinta di una prova sola, app diversa da main: la velocità c’è, col motivo', t)
git('update-ref', 'refs/remotes/origin/main', tre); rc, t = giro(None, None, RIGA % (sola, tre)); ok(rc == 0 and '    beta ' in t and '    prestazioni ' not in t, 'app uguale a main: niente velocità, come prima', t); git('update-ref', 'refs/remotes/origin/main', BASE)
# 27/12 (B): due spinte cadute dopo un'ora per controlli da pochi secondi (un cricchetto, una guardia). I controlli fissi vengono prima, e un rosso lì ferma tutto. Lo script vero, con node, npx e tutti.sh finti che annotano l'ordine
def ordine(rosso='', tipi=0):
    """Fa girare i controlli (senza --elenco). rosso = la voce che cade. Torna (uscita, testo, [gruppi nell'ordine in cui sono finiti])."""
    f = os.path.join(D, 'finti-ordine'); os.makedirs(f, exist_ok=True); diario = os.path.join(D, 'diario'); open(diario, 'w').close()
    for k, t in {'node': 'exit 0', 'npx': 'echo tipi >> "%s"; exit %d' % (diario, tipi)}.items():
        with open(os.path.join(f, k), 'w') as x: x.write('#!/bin/sh\n' + t + '\n')
        os.chmod(os.path.join(f, k), 0o755)
    prima = {n: open(os.path.join(P, n)).read() for n in ('test/tutti.sh', 'test/prestazioni.py')}
    scrivi('test/tutti.sh', 'MJS="uno artefatto_build"\nPY="%s"\nNON_BLOCCANTI=""\necho "$SOLO" >> "%s"\ncase " $SOLO " in *" %s "*) echo " FAIL %s"; exit 1;; esac\n' % (' '.join(TEST + prepush.STATICI), diario, rosso or '-', rosso)); scrivi('test/prestazioni.py', 'open(%r, "a").write("prestazioni\\n")\n' % diario)
    r = subprocess.run([sys.executable, 'scripts/prepush.py', uno], cwd=P, env=dict(PULITO, PATH=f + os.pathsep + os.environ['PATH']), stdin=subprocess.DEVNULL, capture_output=True, text=True); [scrivi(n, t) for n, t in prima.items()]
    return r.returncode, r.stdout + r.stderr, open(diario).read().splitlines()
rc, t, l = ordine(); fissi = [i for i, x in enumerate(l) if x == 'tipi' or 'uno.mjs' in x or 'artefatto_build.mjs' in x or 'csp' in x.split()]; lunghe = [i for i, x in enumerate(l) if 'altro_account' in x.split()]; vel = l.index('prestazioni') if 'prestazioni' in l else -1
ok(rc == 0 and len(fissi) >= 3 and len(lunghe) == 1 and max(fissi) < vel < lunghe[0], 'ordine: tipi, Node e cricchetti, poi la velocità, poi le prove lunghe', [rc, l, t])
girate = sorted(' '.join(x for x in l if x not in ('tipi', 'prestazioni')).split()); ok(girate == sorted(set(girate)) and {'suite-node', 'uno.mjs', 'artefatto_build.mjs', *prepush.STATICI, *prepush.ACCESSO} <= set(girate), 'ordine: ci sono tutte, una volta sola', girate)
for rosso, tipi in (('uno.mjs', 0), ('cricchetto_attese', 0), ('artefatto_build.mjs', 0), ('', 2)):
    rc, t, l = ordine(rosso, tipi); ok(rc != 0 and 'ROSSO' in t and 'prestazioni' not in l and not any('altro_account' in x for x in l) and (rosso or 'FAIL tipi') in t, 'rosso in %s: la spinta si ferma prima di velocità e prove lunghe, e dice quale' % (rosso or 'tipi'), [rc, l, t])
# il gancio vero (.githooks/pre-push), con un `git push` vero verso un deposito qui accanto: senza git o Python la spinta si ferma, e il deposito non cambia
LONTANO = os.path.join(D, 'lontano.git'); git('init', '-q', '--bare', LONTANO); os.makedirs(P + '/.githooks'); shutil.copy(os.path.join(RADICE, '.githooks', 'pre-push'), P + '/.githooks/pre-push'); os.chmod(P + '/.githooks/pre-push', 0o755)
def spingi(nome, finti, togli=False, **amb):
    """Spinge su un ramo nuovo. finti = programmi messi davanti nel PATH, col loro testo. Dice (uscita, testo, il ramo è arrivato?)."""
    f = os.path.join(D, 'bin-' + nome); os.makedirs(f)
    for k, t in finti.items():
        with open(os.path.join(f, k), 'w') as x: x.write('#!/bin/sh\n' + t + '\n')
        os.chmod(os.path.join(f, k), 0o755)
    if togli: os.rename(P + '/scripts/prepush.py', P + '/scripts/via.py')
    r = subprocess.run([VERO, '-c', 'core.hooksPath=.githooks', 'push', LONTANO, 'HEAD:refs/heads/' + nome], cwd=P, env=dict(PULITO, PATH=f + os.pathsep + os.environ['PATH'], **amb), capture_output=True, text=True)
    if togli: os.rename(P + '/scripts/via.py', P + '/scripts/prepush.py')
    return r.returncode, r.stdout + r.stderr, bool(git('ls-remote', LONTANO, 'refs/heads/' + nome))
VERDE = 'case "$1" in -c) exit 0;; esac; echo "controlli finti $*"; exit '; NO = 'exit 127'
ok(spingi('buono', {'python3': VERDE + '0'})[::2] == (0, True), 'gancio: controlli verdi, la spinta passa'); x = spingi('rosso', {'python3': VERDE + '1'}); ok(x[0] != 0 and not x[2], 'gancio: controlli rossi, la spinta si ferma', x)
for nome, m, finti, togli in (('senza-python', 'Python', {'python3': NO, 'python': NO}, False), ('python-vecchio', 'Python', {'python3': 'exit 1', 'python': 'exit 1'}, False), ('senza-script', 'prepush.py', {'python3': VERDE + '0'}, True)):
    x = spingi(nome, finti, togli); ok(x[0] != 0 and m in x[1] and 'Nessun controllo fatto' in x[1] and not x[2], 'gancio, %s: spinta fermata, col motivo' % nome, x)
# git che non risponde: push non può partire senza git, quindi qui il gancio si chiama da solo
f = os.path.join(D, 'bin-git'); os.makedirs(f)
with open(f + '/git', 'w') as x: x.write('#!/bin/sh\nexit 128\n')
os.chmod(f + '/git', 0o755); r = subprocess.run(['sh', '.githooks/pre-push'], cwd=P, env=dict(PULITO, PATH=f + os.pathsep + os.environ['PATH']), input='', capture_output=True, text=True); ok(r.returncode != 0 and 'git non dice' in r.stderr, 'gancio, git che non risponde: fermato, col motivo', [r.returncode, r.stdout, r.stderr])
r = subprocess.run([VERO, '-c', 'core.hooksPath=.githooks', 'push', LONTANO, uno + ':refs/heads/altro'], cwd=P, env=PULITO, capture_output=True, text=True); ok(r.returncode != 0 and VIA in r.stdout + r.stderr and not git('ls-remote', LONTANO, 'refs/heads/altro'), 'push vero di un altro commit: fermato, e il deposito non cambia', [r.returncode, r.stdout, r.stderr])
x = spingi('voluto', {'python3': NO, 'python': NO}, PREPUSH='0'); ok(x[0] == 0 and x[2] and 'saltato' in x[1], 'gancio, PREPUSH=0: si salta solo se lo si chiede, anche senza Python', x)
# 27/12 (R58): stanotte il registro della spinta diceva solo «Timeout 30000ms exceeded»: quale attesa fosse scaduta si è saputo dopo 45 minuti di giri. Qui il tutti.sh vero con tre prove finte rosse
Q = os.path.join(D, 'rossi'); os.makedirs(Q + '/test'); shutil.copy(os.path.join(RADICE, 'test/tutti.sh'), Q + '/test/tutti.sh'); subprocess.run(['git', 'init', '-q', Q], env=PULITO)
def finta(nome, testo):
    with open(Q + '/test/' + nome, 'w') as f: f.write(testo)
finta('csp.py', "print('  ok  primo passo')\ndef aspetta():\n    raise TimeoutError('Timeout 30000ms exceeded.')\n\naspetta()   # la riga da trovare\n"); finta('unita.mjs', "console.log('passo node');\nthrow new Error('rotto node');\n")
def rossi(**amb): return subprocess.run(['bash', 'test/tutti.sh'], cwd=Q, env=dict({k: v for k, v in PULITO.items() if k not in ('DETTAGLI', 'GITHUB_ACTIONS', 'GRUPPO')}, SENZA_BUILD='1', SOLO='csp unita.mjs', **amb), capture_output=True, text=True).stdout
x = rossi(); ok('csp.py:5' in x and 'csp.py:3' in x, 'prova rossa: la riga della prova si legge sempre', x); ok('| ' not in x, 'senza DETTAGLI niente traccia intera', x)
x = rossi(DETTAGLI='40'); ok('| Traceback' in x and '| aspetta()' in x.replace('|     ', '| ') and '|   ok  primo passo' in x, 'DETTAGLI: traccia intera di una prova Python', x); ok('| passo node' in x and 'unita.mjs:2' in x, 'DETTAGLI: anche di una prova Node', x)
ok(prepush.ambiente({}, {})['DETTAGLI'] == '40' and prepush.ambiente({'DETTAGLI': '9'}, {})['DETTAGLI'] == '9', 'la spinta chiede le tracce da sé')
# 27/12 (F): una misura di velocità appesa teneva ferma la spinta per sempre. Finta appesa che lascia un figlio con la stessa uscita aperta (come un browser): finisce lo stesso, col motivo, e il figlio muore
finta('appesa.py', "import subprocess, sys, threading\nprint('  ok  prima misura', flush=True)\np = subprocess.Popen([sys.executable, '-c', 'import threading; threading.Event().wait()'])\nprint('figlio', p.pid, flush=True)\nthreading.Event().wait()\n"); finta('svelta.py', "print('TUTTO OK')\n")
t0 = time.time(); r = prepush.a_tempo([sys.executable, 'test/appesa.py'], Q, 3); durata = time.time() - t0
ok(r.returncode != 0 and durata < 20 and 'tempo scaduto (3 s)' in r.stdout and 'prima misura' in r.stdout, 'velocità appesa: fermata al limite, col motivo e ciò che aveva scritto', [r.returncode, durata, r.stdout])
def finito(pid, secondi=5):
    """Aspetta la fine di un processo non figlio nostro, senza dormire (pidfd: solo Linux, altrove non si controlla)."""
    if not hasattr(os, 'pidfd_open'): return True
    try: d = os.pidfd_open(pid)
    except ProcessLookupError: return True
    try: return bool(select.select([d], [], [], secondi)[0])
    finally: os.close(d)
pid = int(re.search(r'figlio (\d+)', r.stdout).group(1))
ok(finito(pid), 'velocità appesa: anche i suoi processi figli sono finiti', pid)
x = []; ok(not prepush.velocita(['appesa'], lambda t: x.append(1) or r) and len(x) == 1, 'velocità appesa: rosso al primo colpo, non si rimisura', x)
r = prepush.a_tempo([sys.executable, 'test/svelta.py'], Q, 30); ok(r.returncode == 0 and 'TUTTO OK' in r.stdout, 'velocità regolare: il limite non cambia niente', r)
ok(prepush.limite_velocita('p', {'p': 76}) == 300 and prepush.limite_velocita('p', {'p': 200}) == 600, 'limite: il triplo della durata scritta, mai sotto 5 minuti')
shutil.rmtree(D, ignore_errors=True); print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK'); sys.exit(1 if err else 0)
