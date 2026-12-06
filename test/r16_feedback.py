"""R16 «Feedback onesto e azioni distruttive» (06/12/2026): U-067, U-108, U-155, U-113, U-047, U-154, U-192.
- U-067: gli avvisi con un'azione hanno un pulsante vero (Tab + Invio), dentro una zona role=status che non sparisce coi ridisegni.
- U-108: «fatto» su un promemoria ricorrente si annulla dall'avviso e la scadenza torna quella di prima.
- U-155: dopo un errore di /models la stessa chiave non rifà la richiesta per 2 minuti.
- U-113: «Prova» della chiave Gemini senza rete dice «offline», non «Google non accetta la chiave».
- U-047: «Riprogramma ora» delle notifiche offline lo dice; l'assistente che non si carica offre «Riprova» con la stessa frase.
- U-154: errori AI in italiano (IA.leggibile), niente «Failed to fetch» o «JSON».
- U-192: passo 4 del Centro con una riga per domanda e gli avvisi per tipo, col conteggio."""
import functools, http.server, os, re, threading
from playwright.sync_api import sync_playwright

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=root))
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
def aspetta(pg, js, t=3000):
    try: pg.wait_for_function(js, timeout=t); return True
    except Exception: return False
def clic(loc):
    if loc.count() == 0: return False
    loc.first.click(); return True
AVVISI = "() => Array.from(document.querySelectorAll('#avvisi .avviso'), x => x.textContent)"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    modelli = []
    def rete(r):
        if '/models' in r.request.url: modelli.append(r.request.url)
        r.abort()
    ctx.route('https://**/*', rete)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar')

    # U-067: azione vera, raggiungibile con la tastiera, zona annunciata
    pg.evaluate("() => { window.__az = 0; avviso('Prova azione', 8000, undefined, [{ testo: 'Annulla', fn: () => { window.__az++; } }]); }")
    zona = pg.evaluate("() => { const z = document.getElementById('avvisi'); return z && [z.getAttribute('role'), z.getAttribute('aria-live')]; }")
    ok(zona == ['status', 'polite'], 'U-067: #avvisi è role=status, aria-live=polite (%s)' % zona)
    bt = pg.locator('#avvisi .avviso', has_text='Prova azione').locator('button.avviso-azione', has_text='Annulla')
    ok(bt.count() == 1, 'U-067: l’azione è un pulsante «Annulla»')
    pg.evaluate("() => document.activeElement && document.activeElement.blur()")
    for _ in range(60):
        pg.keyboard.press('Tab')
        if pg.evaluate("() => document.activeElement && document.activeElement.classList.contains('avviso-azione')"): break
    ok(pg.evaluate("() => document.activeElement && document.activeElement.textContent") == 'Annulla', 'U-067: «Annulla» si raggiunge con Tab')
    pg.keyboard.press('Enter')
    ok(pg.evaluate("window.__az") == 1, 'U-067: Invio sul pulsante esegue l’azione')
    pg.evaluate("() => avviso('Vecchio stile · tocca per annullare', 6000, () => { window.__az = 10; })")
    v = pg.locator('#avvisi .avviso', has_text='Vecchio stile')
    ok(v.locator('button.avviso-azione', has_text='Annulla').count() == 1 and 'tocca per' not in v.inner_text(), 'U-067: i vecchi «· tocca per annullare» diventano un pulsante')
    pg.evaluate("() => { avviso('Con annulla', 8000, undefined, [{ testo: 'Annulla', fn: () => {} }]); avviso('Semplice uno'); avviso('Semplice due'); }")
    ok(pg.locator('#avvisi .avviso', has_text='Con annulla').count() == 1, 'U-067: due avvisi semplici dopo non cacciano l’avviso con «Annulla» (%s)' % pg.evaluate(AVVISI))
    pg.evaluate("() => disegna()")
    ok(pg.evaluate("() => !!document.getElementById('avvisi') && document.getElementById('avvisi').isConnected"), 'U-067: la zona avvisi resta dopo un ridisegno')

    # U-108: fatto su un ricorrente → Annulla riporta la scadenza
    pg.evaluate("() => { Stato.salva({ id: 'r16-ric', type: 'task', updatedAt: 0, titolo: 'Ricorrente', priorita: 0, fatto: false, scadenza: '2026-12-10', rrule: { freq: 'D', interval: 1 } }); spuntaTask(Stato.prendi('r16-ric')); }")
    ok(aspetta(pg, "() => Array.from(document.querySelectorAll('#avvisi .avviso')).some(a => a.textContent.includes('Prossima scadenza'))"), 'U-108: avviso «Prossima scadenza»')
    ok(pg.evaluate("Stato.prendi('r16-ric').scadenza") == '2026-12-11', 'U-108: la spunta sposta la scadenza al giorno dopo')
    ok(clic(pg.locator('#avvisi .avviso', has_text='Prossima scadenza').locator('button.avviso-azione', has_text='Annulla')), 'U-108: l’avviso ha «Annulla»')
    t = pg.evaluate("(() => { const t = Stato.prendi('r16-ric'); return [t.scadenza, t.fatto]; })()")
    ok(t == ['2026-12-10', False], 'U-108: Annulla riporta la scadenza di prima (%s)' % t)
    pg.evaluate("() => { Stato.salva({ id: 'r16-sem', type: 'task', updatedAt: 0, titolo: 'Semplice', priorita: 0, fatto: false }); spuntaTask(Stato.prendi('r16-sem')); }")
    aspetta(pg, "() => Array.from(document.querySelectorAll('#avvisi .avviso')).some(a => a.textContent.includes('Fatto: Semplice'))")
    clic(pg.locator('#avvisi .avviso', has_text='Fatto: Semplice').locator('button.avviso-azione', has_text='Annulla'))
    ok(pg.evaluate("Stato.prendi('r16-sem').fatto") is False, 'U-108: Annulla toglie il «fatto» di un promemoria semplice')

    # U-155: errore di /models ricordato per la stessa chiave
    pg.evaluate("() => { IA.impostaChiave('groq', 'gsk_' + 'x'.repeat(48)); IA.azzera('groq'); }")
    modelli.clear()
    pg.evaluate("async () => { await IA.disponibili('groq'); await IA.disponibili('groq'); await IA.disponibili('groq'); }")
    ok(len(modelli) == 1, 'U-155: tre richieste dei modelli dopo un errore → 1 sola in rete (%d)' % len(modelli))
    pg.evaluate("() => IA.azzera('groq')"); modelli.clear()
    pg.evaluate("async () => { await IA.disponibili('groq'); }")
    ok(len(modelli) == 1, 'U-155: chiave cambiata (azzera) → si riprova subito')

    # U-154: errori AI in italiano
    L = lambda m: pg.evaluate("m => typeof IA.leggibile === 'function' ? IA.leggibile(new Error(m)) : m", m)
    ok('connessione' in L('Failed to fetch'), 'U-154: «Failed to fetch» → connessione (%s)' % L('Failed to fetch'))
    ok('non era leggibile' in L('JSON non valido'), 'U-154: «JSON non valido» → risposta non leggibile')
    ok('limite gratuito' in L('HTTP 429'), 'U-154: HTTP 429 → limite gratuito')
    ok(L('Chiave AI non valida: controllala.') .startswith('chiave AI non valida'), 'U-154: i messaggi del router restano (minuscola iniziale, senza punto)')

    # U-113: Prova della chiave Gemini senza rete
    pg.evaluate("() => IA.impostaChiave('gemini', 'AIza' + 'y'.repeat(35))")
    ctx.set_offline(True)
    msg = pg.evaluate("async () => (await IA.provaFornitore('gemini')).msg")
    ok('offline' in msg and 'non accetta' not in msg, 'U-113: Prova Gemini offline dice offline (%s)' % msg)
    pg.evaluate("() => { UI.altroSez = 'studio'; vai('altro'); }")   # percorso vero: Altro › Studio › Spiegazioni AI › Gemini › Prova
    gem = pg.locator('details.chiave-ai', has_text='Chiave Gemini')   # U-113 parte M: un componente unico per fornitore, Gemini si apre col suo titolo
    gem.locator(':scope > summary').click()
    gem.get_by_role('button', name='Prova chiave Gemini', exact=True).click()
    aspetta(pg, "() => Array.from(document.querySelectorAll('#avvisi .avviso')).some(a => /offline|non accetta/.test(a.textContent))", 8000)
    ok(any('offline' in a for a in pg.evaluate(AVVISI)), 'U-113: il pulsante Prova Gemini offline dice offline')
    ok(not any('non accetta' in a for a in pg.evaluate(AVVISI)), 'U-113: il pulsante Prova Gemini non dice più «Google non accetta la chiave» senza rete')

    # U-047: Riprogramma ora offline
    pg.evaluate("() => { const i = imp(); i.ntfy = true; i.ntfyTopic = 'imc-r16'; Stato.salva(i); UI.altroSez = 'calendario'; vai('altro'); }")
    clic(pg.get_by_role('button', name='Riprogramma ora'))
    ok(aspetta(pg, "() => Array.from(document.querySelectorAll('#avvisi .avviso')).some(a => a.textContent.includes('Sei offline'))"), 'U-047: «Riprogramma ora» offline dice «Sei offline» (prima: nessuna risposta)')
    ctx.set_offline(False)

    # U-047: assistente non caricato → Riprova con la stessa frase
    pg.route('**/assistente.js*', lambda r: r.abort())
    pg.evaluate("() => { Assistente.chiedi('crea un quiz sulle leve'); }")
    aspetta(pg, "() => Array.from(document.querySelectorAll('#avvisi .avviso')).some(a => a.textContent.includes('non si è caricato'))", 8000)
    riprova = pg.locator('#avvisi .avviso', has_text='non si è caricato').locator('button.avviso-azione', has_text='Riprova')
    ok(riprova.count() == 1, 'U-047: assistente non caricato → avviso con «Riprova»')
    pg.unroute('**/assistente.js*')
    ok(clic(riprova) and aspetta(pg, "() => typeof AssistenteAI !== 'undefined'", 8000), 'U-047: «Riprova» carica l’assistente')

    # U-192: passo 4 del Centro, errori per domanda e avvisi per tipo
    CRE = {'id': 'cre-biologia-3.3', 'type': 'creazione', 'updatedAt': 0, 'materia': 'bio', 'nomeMateria': 'Biologia', 'step': '3.3', 'intensita': 'standard',
           'piano': {'step': '3.3', 'blocchi': ['A'], 'avvisi': [], 'schede': [{'n': 1, 'micro': ['3.3.1'], 'categoria': 'prioritaria', 'blocco': 'Membrane'}]},
           'schede': [{'n': 1, 'stato': 'arrivata', 'parteId': 'prq-biologia-3.3-s1'}], 'esiti': {},
           'fonti': {'libri': [], 'slide': [], 'guide': [], 'indici': [], 'quiz': [], 'vietati': []}}
    PARTE = {'id': 'prq-biologia-3.3-s1', 'type': 'parteq', 'updatedAt': 0, 'quiz': [{'id': 'biologia-3.3-S01-%02d' % (k + 1), 'scheda': 'S01', 'domanda': 'D%d?' % k, 'concetto': 'osmosi'} for k in range(6)]}
    pg.evaluate("""([cre, parte]) => { for (const t of ['creazione', 'parteq']) for (const r of Stato.tutti(t)) Stato.elimina(r.id);
      Stato.salva(cre, true); Stato.salva(parte, true); conStrumentiQuiz(() => CentroUI.apri()); }""", [CRE, PARTE])
    pg.wait_for_selector('.centro-zona', timeout=10000)
    ok('Passo 4 di 7' in pg.locator('.centro-passo').inner_text(), 'U-192: il Centro apre al passo 4 (Controllo)')
    righe = pg.get_by_label('Problemi da rifare').locator('li').all_inner_texts()
    print('     righe:', [r[:70] for r in righe])
    dom = [r for r in righe if not r.startswith('⛔ scheda ')]
    ok(len(dom) == 6 and len(righe) - len(dom) <= 1, 'U-192: una riga per domanda (6 domande → %d righe, più %d della scheda)' % (len(dom), len(righe) - len(dom)))
    ok(bool(dom) and all(re.match(r'^⛔ S01 · \d+: ', r) for r in dom), 'U-192: ogni riga si chiama «S01 · n», non con l’id tecnico')
    ok(bool(righe) and all(r.count(' — ') == 0 for r in righe), 'U-192: niente formato «id — messaggio» ripetuto')
    h3 = pg.locator('.centro-zona h3.centro-sotto', has_text='Da rifare'); titolo = h3.first.inner_text() if h3.count() else ''

    ok('6 domande' in titolo, 'U-192: il titolo conta le domande (%s)' % titolo)
    ok(pg.locator('.centro-zona').inner_text().count('Da sistemare a mano (le patch non bastano):') == 0, 'U-192: gli errori da sistemare a mano non sono ripetuti in una seconda lista')
    av = pg.get_by_label('Avvisi di qualità').locator('li').all_inner_texts()
    if av:
        n = [int(m.group(1)) for m in (re.search(r' · (\d+) domand', a) for a in av) if m]
        ok(len(n) >= len(av) - 1 and n == sorted(n, reverse=True) and not any('domanda: scheda' in a for a in av), 'U-192: avvisi per tipo, dal più frequente (%s)' % n)

    ok(not pagina_err, 'nessun errore di pagina (%s)' % pagina_err[:2])
    b.close()

print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
