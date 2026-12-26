"""26/12/2026: una modifica «a blocco» (Stato.atomico: risposte di un quiz, eliminazione con «Annulla», Ricalcola) si perdeva se l'app si chiudeva mentre la scriveva: la copia d'emergenza partiva solo per i salvataggi
semplici. A processore 6 volte più lento: 32 giri su 60 con una perdita. Qui la scrittura è tenuta aperta, come su un dispositivo molto lento, e l'app si chiude in tre modi:
  1. chiusura normale (ricarica, cambio pagina): parte `pagehide`, la copia d'emergenza salva tutto. Non si perde niente.
  1b. app in secondo piano e poi tolta dalla memoria (iPhone): solo `visibilitychange`, simulato. Anche ciò che si scrive mentre va dietro, o quando è già dietro, deve esserci.
  2. app uccisa di colpo (SIGKILL a tutto il browser: batteria, memoria finita, «termina»): nessun evento, la copia non parte. Si perde il blocco che si stava scrivendo, tutto intero e mai a metà; ciò che c'era prima resta,
     ciò che era confermato resta. La finestra è il tempo della scrittura (misure in CONSTRAINTS.md).
USI elenca ogni chiamata a Stato.atomico in src/ con la forma dei suoi dati (tipi e operazioni): qui si prova la scrittura con quella forma, non la schermata che la chiede. Una chiamata nuova che non è nell'elenco fa fallire la prova.
Nel job «Fumo WebKit» (motore di iPhone e iPad) girano 1 e 1b, dove la pagina si chiude col browser perché `chrome://crash` lì non c'è; la 2 uccide i processi di Chromium e gira solo negli E2E.
Dati inventati, nessuna rete. Uso: python3 test/blocco_chiuso.py"""
import glob, os, re, shutil, signal, subprocess, sys, tempfile
from playwright.sync_api import sync_playwright, Error
from comune import chiudi_rete, servi
srv, BASE = servi(os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))); err = []; WK = os.environ.get('IMC_BROWSER') == 'webkit'
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → ' + str(d)[:400]), flush=True)
    if not c: err.append(m)
# uso → (file, chiamate, [(tipo, operazione)]): c = cambia, e = elimina, n = nuovo, r = rimette una lapide, l = lapide leggera
USI = {
    'appunto, «Annulla» rimette le carte': ('07-appunti.ts', 1, 'carta r, carta r'),
    'elimina con «Annulla» (elimina, poi rimette)': ('04-componenti.ts', 2, 'carta e, memoria e, appunto r'),
    'Ricalcola e il suo «Annulla»': ('07-ricalcola.ts', 1, 'pacchetto c, pacchetto c, progresso e, progresso e'),
    'sessione di Studia ora, e «Riprova»': ('07-studiaoraui.ts', 2, 'sessioneora c'),
    'libro dalle fonti': ('07-fontistudioui.ts', 1, 'libro c'),
    'risposta di un quiz': ('07-quizsessione.ts', 1, 'quizsessione c, sessioneora c'),
    'carta sostituita che torna, e «Annulla»': ('07-importacarte.ts', 2, 'carta r, memoria c, memoria c, carta c'),
    'fine del quiz': ('07-finequizui.ts', 1, 'sessioneora c, progresso c, carta n, quizesito n'),
    'archivio delle domande': ('07-archivioquizscrivi.ts', 1, 'quiz c, qdom n, qdom n, qdom l'),
    'verifica dello studio (lavori, domanda)': ('07-studioverificaui.ts', 2, 'libro c, modq n'),
    'collegamento del programma': ('07-preparazione.ts', 1, 'syllabusconcetto n'),
}
trovate = {}
for f in sorted(glob.glob('src/**/*.ts', recursive=True)):
    n = len(re.findall(r'\bStato\.atomico\(', open(f, encoding='utf-8').read()))
    if n: trovate[os.path.basename(f)] = n
ok(trovate == {f: n for f, n, _ in USI.values()}, 'ogni chiamata a Stato.atomico in src/ è nell’elenco della prova', trovate)

# ciò che la forma del tipo pretende (FORMA_REC in src/03-modello.ts): senza, Stato.salva rifiuta il record
BASI = """() => { window.__base = { memoria: { er: 'x' }, sessioneora: { voci: [] }, pacchetto: { contenuto: { tipo: 'piano', id: 'p', titolo: 'P', giorni: [{ data: '2027-01-08', voci: [{ k: 'v' }] }] } } }; }"""
SEMINA = """async usi => { const p = (t, x) => ({ type: t, updatedAt: 0, ...__base[t], nota: 'Prima', ...x });
  for (const [k, forma] of usi) for (const [i, x] of forma.split(', ').entries()) { const [t, op] = x.split(' '); if (op !== 'n') await Stato.salva(p(t, { id: k + '-' + i, ...(op === 'r' ? { deleted: true } : {}) })); }
  await Stato.scritto(); }"""
APRI = "() => { const v = DB.salva; window.__apri = null; const f = new Promise(k => { window.__apri = k; }); DB.salva = async l => { await f; return v.call(DB, l); }; }"
# la modifica: ogni record porta «Dopo»; il risultato è ciò che l'app ha in memoria, da ritrovare uguale alla riapertura
FAI = """([k, forma]) => { const f = () => forma.split(', ').forEach((x, i) => { const [t, op] = x.split(' '), id = k + '-' + i;
    if (op === 'e') return Stato.elimina(id); if (op === 'l') return Stato.salva({ id, type: t, updatedAt: 0, deleted: true }, true);
    const r = { id, type: t, updatedAt: 0, ...__base[t], ...Stato.prendi(id), nota: 'Dopo' }; delete r.deleted; Stato.salva(r, true); });
  window.__fatto = 0; Stato.atomico(f).then(() => { window.__fatto = 1; }); }"""
LEGGI = "([k, forma]) => JSON.stringify(forma.split(', ').map((_, i) => { const r = Stato.rec.get(k + '-' + i); return r ? [r.type, !!r.deleted, r.nota || '', r.updatedAt] : null; }))"
OPZ = dict(locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); LISTA = [['u%d' % i, f] for i, (_, _, f) in enumerate(USI.values())]; NOMI = list(USI)

# playwright non sa nascondere una pagina: si cambia visibilityState e si manda l'evento vero
DIETRO = """([quando, via]) => { const f = () => { const r = { ...Stato.prendi('s-0'), nota: 'Dopo' }; if (via === 'a blocco') void Stato.atomico(() => { Stato.salva(r, true); }); else void Stato.salva(r, true); };
  if (quando === 'scriveva già') f(); if (quando === 'scrive mentre va dietro') document.addEventListener('visibilitychange', f);
  Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'hidden' }); Object.defineProperty(document, 'hidden', { configurable: true, get: () => true });
  document.dispatchEvent(new Event('visibilitychange', { bubbles: true })); if (quando === 'scrive quando è già dietro') f(); }"""
def muori(g):
    """La pagina muore senza nessun evento di chiusura, il browser resta: come quando il telefono la toglie dalla memoria."""
    try: g.goto('chrome://crash')
    except Error as e: print('      pagina morta: %s' % str(e).split(chr(10))[0][:60])

def uccidi(d):
    """SIGKILL a tutti i processi del profilo: nessun evento di chiusura arriva alla pagina."""
    for q in subprocess.run(['pgrep', '-f', d], capture_output=True, text=True).stdout.split():
        try: os.kill(int(q), signal.SIGKILL)
        except ProcessLookupError: print('      processo %s già finito' % q)
def apri(p, d):
    for x in glob.glob(d + '/Singleton*'): os.remove(x)
    c = p.chromium.launch_persistent_context(d, **OPZ); chiudi_rete(c, forza=True); c.add_init_script('(' + BASI + ')()'); g = c.pages[0]; g.goto(BASE + 'index.html'); g.wait_for_selector('.tabbar'); return c, g
def ammazza(p, c, d):
    uccidi(d)
    try: c.close()
    except Error as e: print('      browser ucciso: %s' % str(e)[:60])
    return apri(p, d)

with sync_playwright() as p:
    print('1. chiusura normale'); b = p.chromium.launch()
    for (k, forma), nome in zip(LISTA, NOMI):
        c = b.new_context(**OPZ); chiudi_rete(c, forza=True); c.add_init_script('(' + BASI + ')()'); g = c.new_page(); g.goto(BASE + 'index.html'); g.wait_for_selector('.tabbar'); g.evaluate(SEMINA, [[k, forma]]); prima = g.evaluate(LEGGI, [k, forma])
        g.evaluate(APRI); g.evaluate(FAI, [k, forma]); dopo = g.evaluate(LEGGI, [k, forma]); g.reload(); g.wait_for_selector('.tabbar'); r = g.evaluate(LEGGI, [k, forma])
        ok(prima != dopo and r == dopo, nome + ': chiudendo mentre scrive, la modifica c’è ancora', [prima, dopo, r]); c.close()
    c = b.new_context(**OPZ); chiudi_rete(c, forza=True); c.add_init_script('(' + BASI + ')()'); g = c.new_page(); g.goto(BASE + 'index.html'); g.wait_for_selector('.tabbar'); g.evaluate(SEMINA, [['s', 'carta c']]); g.evaluate(APRI)
    g.evaluate("() => { Stato.salva({ ...Stato.prendi('s-0'), nota: 'Dopo' }); }"); g.reload(); g.wait_for_selector('.tabbar'); r = g.evaluate("() => Stato.prendi('s-0').nota"); ok(r == 'Dopo', 'salvataggio semplice: anche lui', r); c.close()
    print('1b. app in secondo piano e poi tolta dalla memoria (il modo normale di uscire su iPhone): arriva solo `visibilitychange`, poi la pagina muore senza `pagehide`')
    for quando in ('scriveva già', 'scrive mentre va dietro', 'scrive quando è già dietro'):
        for via in ('a blocco', 'semplice'):
            c = b.new_context(**OPZ); chiudi_rete(c, forza=True); c.add_init_script('(' + BASI + ')()'); g = c.new_page(); g.goto(BASE + 'index.html'); g.wait_for_selector('.tabbar'); g.evaluate(SEMINA, [['s', 'quizsessione c']]); g.evaluate(APRI)
            g.evaluate(DIETRO, [quando, via])
            if WK: g.close()
            else:
                with g.expect_event('crash'): muori(g)
            w = c.new_page(); w.goto(BASE + 'index.html'); w.wait_for_selector('.tabbar'); r = w.evaluate("() => Stato.prendi('s-0').nota"); ok(r == 'Dopo', via + ', ' + quando + ': alla riapertura la modifica c’è', r); c.close()
    b.close()
    if WK: srv.shutdown(); print('  --  2. app uccisa di colpo: solo in Chromium'); print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK'); sys.exit(1 if err else 0)

    print('2. app uccisa di colpo'); d = tempfile.mkdtemp(prefix='imc-blocco-'); c, g = apri(p, d); g.evaluate(SEMINA, LISTA)
    for (k, forma), nome in zip(LISTA, NOMI):   # la scrittura non è confermata: si perde, ma intera
        prima = g.evaluate(LEGGI, [k, forma]); g.evaluate(APRI); g.evaluate(FAI, [k, forma]); dopo = g.evaluate(LEGGI, [k, forma]); c, g = ammazza(p, c, d); r = g.evaluate(LEGGI, [k, forma])
        ok(prima != dopo and r == prima, nome + ': uccisa prima della conferma, resta tutto com’era (il blocco si perde, mai a metà)', [prima, dopo, r])
    attesi = []
    for k, forma in LISTA: g.evaluate(FAI, [k, forma]); g.wait_for_function('() => window.__fatto'); attesi.append(g.evaluate(LEGGI, [k, forma]))
    c, g = ammazza(p, c, d)
    for (k, forma), nome, a in zip(LISTA, NOMI, attesi): r = g.evaluate(LEGGI, [k, forma]); ok(r == a, nome + ': uccisa subito dopo la conferma, la modifica c’è', [a, r])
    c.close(); shutil.rmtree(d, ignore_errors=True)
srv.shutdown(); print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK'); sys.exit(1 if err else 0)
