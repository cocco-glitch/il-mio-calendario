"""Audit di solidità 17/12 n. 13: cricchetto dei controlli finti negli E2E. Un test che non può fallire non controlla niente.
Si leggono i test con `ast` (stringhe e commenti non contano) e si cercano quattro forme:

  1. ok(True, …)                 un controllo sempre vero. Al suo posto ok(attesa(…), …) (test/comune.py) o un confronto vero.
  2. except …: pass              un errore inghiottito. Un'attesa tollerante si scrive attesa(…); un errore atteso si gestisce.
  3. if X.count(): … ok(…) …     senza else e senza un ok(… X.count() …) subito prima: se X manca, i controlli saltano in
                                 silenzio. Si aggiunge il controllo della presenza prima, o un else con ok(False, …).
  4. ok(attesa(f, …)) con f che restituisce False invece di sollevare: attesa vede sempre «riuscita». Si scrive ok(f(…), …).
  5. wait_for_function("espressione") o wait_for_function("async …"). Un'espressione funziona solo se è vera al primo
                                 controllo: per riprovare Playwright la valuta come stringa e il CSP dell'app (niente
                                 'unsafe-eval') la blocca con EvalError (provato il 19/12, causa dei rossi a caso). Si scrive
                                 "() => espressione". Una funzione async restituisce una promessa, «vera» subito: attendi_async.

Le forme 1-5 hanno tetto 0. In più si contano gli `if … .count()` usati come istruzione (scelte di percorso, per
esempio «se c'è il passo della certezza, toccalo»): sono leciti ma non devono crescere, tetto IF_COUNT (può solo scendere).
I ternari «x.inner_text() if x.count() else ''» dentro un messaggio non contano.
Uso: python3 test/cricchetto_deboli.py [--elenco]   (uscita 1 se una forma supera il suo tetto)"""
import ast, os, re, sys, warnings
FUNZIONE = re.compile(r'^\s*(function\b|\([^()]*\)\s*=>|[A-Za-z_$][\w$]*\s*=>)')   # forma sicura; «async» resta fuori apposta
# 23/12: lo stesso inganno dentro un involucro, «() => (async () => …)()»: torna una promessa, che per Playwright è già vera. Si usa comune.attendi_async
PROMESSA = re.compile(r'^\s*(?:\([^()]*\)|[A-Za-z_$][\w$]*)\s*=>\s*(?:\{\s*return\s+)?(?:\(\s*async\b|(?:DB|CodaQuiz|CopieLocali|caches|indexedDB)\.\w+\([^)]*\)\s*(?:\.then\b|$)|(?:new\s+)?Promise\b)|^[^\'"`]*\.then\(')
# rilievo 2 della revisione di b6f90df (19/12): prima bastava una «(» in testa, e «(a || b) && c» passava per una funzione
for testo, atteso in [('() => x', True), ('(a, b) => a', True), ('x => x', True), ('function () { return 1 }', True),
                      ('(document.body) && x', False), ('(a || b) && c', False), ('async () => x', False), ('document.querySelector(".a")', False)]:
    assert bool(FUNZIONE.match(testo)) == atteso, 'FUNZIONE sbaglia su %r' % testo

IF_COUNT = 92   # 19/12/2026: misura di partenza dopo la pulizia (93 → 92: carte_pilota aspetta le opzioni prima del blocco)
CONTROLLI = {'ok', 'check', 'controlla', 'verifica'}
QUI = os.path.dirname(os.path.abspath(__file__))
# strumenti del laboratorio e ambienti locali (come cricchetto_attese) e test/ci (il proxy che rifiuta tutto: un client che chiude è normale)
FUORI = {os.path.join(QUI, 'corpus'), os.path.join(QUI, 'artifacts'), os.path.join(QUI, 'ci')}


def nome(f):
    return f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None


def chiamate_ok(nodi):
    """True se fra i nodi (senza entrare in funzioni annidate) c'è una chiamata a ok/check/…"""
    pila = list(nodi)
    while pila:
        n = pila.pop()
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)): continue
        if isinstance(n, ast.Call) and nome(n.func) in CONTROLLI: return True
        pila.extend(ast.iter_child_nodes(n))
    return False


def conta_in(test):
    """le espressioni X di X.count() nella condizione"""
    return [n.func.value for n in ast.walk(test) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == 'count' and not n.args]


def esamina(percorso):
    sorg = open(percorso, encoding='utf-8').read()
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', SyntaxWarning)   # sequenze come '\;' nei vecchi test: non sono affare di questo cricchetto
        albero = ast.parse(sorg, percorso)
    seg = lambda n: ast.get_source_segment(sorg, n) or ''
    trovati = {'ok(True': [], 'except: pass': [], 'if count() silenzioso': [], 'attesa di un aiuto vero/falso': [], 'wait_for_function senza funzione': []}
    n_if = 0
    # aiuti del file che restituiscono False invece di sollevare
    veri_falsi = {f.name for f in ast.walk(albero) if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))
                  and any(isinstance(r, ast.Return) and isinstance(r.value, ast.Constant) and r.value.value is False for r in ast.walk(f))}
    costanti = {}
    for n in ast.walk(albero):
        if isinstance(n, ast.Assign) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str):
            for v in n.targets: costanti.setdefault(nome(v), []).append(n.value.value)
    for n in ast.walk(albero):
        if isinstance(n, ast.Call) and nome(n.func) in CONTROLLI and n.args and isinstance(n.args[0], ast.Constant) and n.args[0].value is True:
            trovati['ok(True'].append(n.lineno)
        if isinstance(n, ast.ExceptHandler) and len(n.body) == 1 and isinstance(n.body[0], ast.Pass):
            trovati['except: pass'].append(n.lineno)
        # l'espressione: subito, o dentro attesa(pg.wait_for_function, …); scritta lì o in una costante del file (23/12, chiedi_barra: era sfuggita così)
        a = n.args if isinstance(n, ast.Call) else []
        x = a[0] if a and nome(n.func) == 'wait_for_function' else a[1] if len(a) > 1 and nome(n.func) == 'attesa' and nome(a[0]) == 'wait_for_function' else None
        if any(not FUNZIONE.match(s) or PROMESSA.search(s) for s in ([x.value] if isinstance(x, ast.Constant) and isinstance(x.value, str) else costanti.get(nome(x), []) if isinstance(x, ast.Name) else [])):
            trovati['wait_for_function senza funzione'].append(n.lineno)
        if isinstance(n, ast.Call) and nome(n.func) == 'attesa' and n.args:
            a = n.args[0]
            f = a.body.func if isinstance(a, ast.Lambda) and isinstance(a.body, ast.Call) else a
            if nome(f) in veri_falsi: trovati['attesa di un aiuto vero/falso'].append(n.lineno)
        # istruzioni if con X.count(): blocchi di istruzioni, per vedere il fratello che precede
        for campo in ('body', 'orelse', 'finalbody', 'handlers'):
            corpo = getattr(n, campo, None)
            if not isinstance(corpo, list): continue
            for i, st in enumerate(corpo):
                if not isinstance(st, ast.If): continue
                xs = conta_in(st.test)
                if not xs: continue
                n_if += 1
                if st.orelse or not chiamate_ok(st.body): continue
                prima = corpo[max(0, i - 3):i]   # la presenza controllata nelle 3 istruzioni prima: ok(X.count() == 1, …)
                # stesso X.count(), o lo stesso selettore (ok(attesa(lambda: pg.wait_for_selector('.sel')), …))
                testi = {seg(x) + '.count()' for x in xs} | {repr(c.value)[1:-1] for x in xs for c in ast.walk(x) if isinstance(c, ast.Constant) and isinstance(c.value, str) and len(c.value) > 3}
                if any(isinstance(p, ast.Expr) and isinstance(p.value, ast.Call) and nome(p.value.func) in CONTROLLI
                       and any(t in seg(p.value) for t in testi) for p in prima):
                    continue
                trovati['if count() silenzioso'].append(st.lineno)
    return trovati, n_if


tot = {'ok(True': 0, 'except: pass': 0, 'if count() silenzioso': 0, 'attesa di un aiuto vero/falso': 0, 'wait_for_function senza funzione': 0}
dove = {k: [] for k in tot}
n_if = 0; per_file_if = {}
for radice, cartelle, files in os.walk(QUI):
    cartelle[:] = sorted(c for c in cartelle if os.path.join(radice, c) not in FUORI)
    for f in sorted(files):
        p = os.path.join(radice, f)
        if not f.endswith('.py') or os.path.abspath(p) == os.path.abspath(__file__): continue
        rel = os.path.relpath(p, os.path.dirname(QUI))
        t, k = esamina(p)
        n_if += k
        if k: per_file_if[rel] = k
        for nome_forma, righe in t.items():
            tot[nome_forma] += len(righe); dove[nome_forma] += ['%s:%d' % (rel, r) for r in righe]

ko = 0
for forma, n in tot.items():
    print('  %s %s: %d (tetto 0)' % ('✓' if n == 0 else '✗', forma, n))
    if n:
        ko += 1
        for d in dove[forma]: print('      ' + d)
print('  %s if … .count() come istruzione: %d (tetto %d)' % ('✓' if n_if <= IF_COUNT else '✗', n_if, IF_COUNT))
if n_if > IF_COUNT:
    ko += 1; print('      salito: un passo che deve esserci si controlla (ok(X.count() == 1, …)), non si salta con if')
elif n_if < IF_COUNT:
    print('      nota: sceso di %d, abbassa IF_COUNT a %d in test/cricchetto_deboli.py' % (IF_COUNT - n_if, n_if))
if '--elenco' in sys.argv:
    for k, v in sorted(per_file_if.items(), key=lambda x: -x[1]): print('%5d  %s' % (v, k))
if ko:
    print('FAIL: %d forme oltre il tetto. Un controllo deve poter fallire (docstring di test/cricchetto_deboli.py).' % ko); sys.exit(1)
print('TUTTO OK cricchetto controlli finti')
