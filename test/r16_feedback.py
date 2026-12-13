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
from comune import servi, ruolo_url, classico, scegli_materia

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
srv, _ = servi(root)
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
url = ruolo_url(url, 'owner')  # K-12: proprietario locale esplicito (senza ?ruolo=owner la prova locale gira come utente qualunque)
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
    ctx = classico(b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome'))
    modelli = []
    def rete(r):
        if '/models' in r.request.url: modelli.append(r.request.url)
        r.abort()
    ctx.route('https://**/*', rete)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar')

    # U-067: azione vera, raggiungibile con la tastiera, zona annunciata
    pg.evaluate("() => { window.__az = 0; avviso('Prova azione', 60000, undefined, [{ testo: 'Annulla', fn: () => { window.__az++; } }]); }")
    zona = pg.evaluate("() => { const z = document.getElementById('avvisi'); return z && [z.getAttribute('role'), z.getAttribute('aria-live')]; }")
    ok(zona == ['status', 'polite'], 'U-067: #avvisi è role=status, aria-live=polite (%s)' % zona)
    bt = pg.locator('#avvisi .avviso', has_text='Prova azione').locator('button.avviso-azione', has_text='Annulla')
    ok(bt.count() == 1, 'U-067: l’azione è un pulsante «Annulla»')
    pg.evaluate("() => document.activeElement && document.activeElement.blur()")
    # Oggi si disegna a pezzi: prima di «Annulla» ci sono da 16 a oltre 60 fermate di Tab. Il tetto fisso di 60 (e l'avviso da 8 s,
    # che poteva sparire prima) davano rossi casuali. 300 serve solo a non girare all'infinito: il ciclo si ferma appena arriva.
    for _ in range(300):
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
    pg.evaluate("() => document.querySelectorAll('details.chiavi-gratuite').forEach(d => d.open = true)")   # 14/12: gratuite in una riga chiusa sotto Claude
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

    # Interventi 1–2 dell'allineamento R16: errori dell'AI (IA.leggibile) e di Google (Drive.leggibile/avvisa) in italiano.
    # Servizi simulati: le funzioni dell'app che parlano con l'AI o con Drive lanciano gli errori veri del browser e di Google.
    GREZZO = re.compile(r'Failed to fetch|\b(Drive|Calendar|HTTP) \d{3}|rateLimit|notFound|backendError|TypeError|Error:', re.I)
    pg.evaluate("""() => {
      window.__finto = (o, k, v) => { const d = Object.getOwnPropertyDescriptor(o, k); (window.__rip = window.__rip || []).push([o, k, d]);
        if (d && !d.configurable) o[k] = v; else Object.defineProperty(o, k, { value: v, configurable: true, writable: true }); };   // le funzioni globali si riassegnano
      window.__ripristina = () => { for (const [o, k, d] of (window.__rip || []).reverse()) !d ? delete o[k] : d.configurable ? Object.defineProperty(o, k, d) : (o[k] = d.value); window.__rip = []; };
      window.__n = 0; }""")
    def pulisci():
        pg.evaluate("() => { __ripristina(); document.querySelectorAll('.visore, .foglio-sfondo, dialog, .audio-pillola').forEach(x => x.remove()); document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove()); window.__n = 0; }")
    def attendi(js, arg=None, t=6000):
        try: pg.wait_for_function(js, arg=arg, timeout=t); return True
        except Exception: return False
    def avviso_con(t, ms=6000):
        attendi("t => Array.from(document.querySelectorAll('#avvisi .avviso')).some(a => a.textContent.includes(t))", t, ms)
        return next((a for a in pg.evaluate(AVVISI) if t in a), '')
    def italiano(s, atteso):
        return bool(s) and atteso in s and not GREZZO.search(s)
    def riprova_in(t):
        bt = pg.locator('#avvisi .avviso', has_text=t).locator('button.avviso-azione', has_text='Riprova')
        return bt.count() == 1 and clic(bt) and attendi("() => window.__n >= 2", None, 4000)
    pulisci()

    # Il traduttore unico degli errori di Google (Drive, Calendar)
    D = lambda m, cls='Error': pg.evaluate("([m, c]) => typeof Drive.leggibile === 'function' ? Drive.leggibile(new window[c](m)) : m", [m, cls])
    for m, cls, atteso in [('Failed to fetch', 'TypeError', 'Connessione assente'), ('NOLOGIN', 'Error', 'Accedi a Google (Altro › Dati e backup › Google Drive)'),
                           ('Drive 403: {"reason":"rateLimitExceeded"}', 'Error', 'Troppe richieste a Google'), ('Drive 429: x', 'Error', 'Troppe richieste a Google'),
                           ('Drive 404: {"reason":"notFound"}', 'Error', 'File non trovato su Drive'), ('Drive 503: backendError', 'Error', 'Google ha un guasto momentaneo')]:
        ok(italiano(D(m, cls), atteso), 'Drive.leggibile: «%s» → «%s» (%s)' % (m, atteso, D(m, cls)))
    ok(D('Il file dati.json su Drive non è leggibile: non lo sovrascrivo.') == 'Il file dati.json su Drive non è leggibile: non lo sovrascrivo.', 'Drive.leggibile: i messaggi già in italiano restano uguali')

    # erroreGC (Altro › Google Calendar) usa lo stesso traduttore
    pg.evaluate("() => erroreGC(new Error('Calendar 503: backendError'))")
    a = avviso_con('Google Calendar non aggiornato')
    ok(italiano(a, 'guasto momentaneo'), 'erroreGC: Calendar 503 → «guasto momentaneo» (%s)' % a)
    pulisci()

    # 05-editor: allegato non caricato → avviso in italiano con «Riprova» che ricarica lo stesso file
    pg.evaluate("() => { __finto(Drive, 'caricaAllegato', () => { window.__n++; return Promise.reject(new Error('Drive 503: backendError')); }); apriEvento(); }")
    pg.wait_for_selector('.foglio input[type=file]', state='attached')
    pg.locator('.foglio input[type=file]').first.set_input_files({'name': 'schema.pdf', 'mimeType': 'application/pdf', 'buffer': b'%PDF-1.4'})
    a = avviso_con('non caricato')
    ok(italiano(a, 'guasto momentaneo') and 'non caricato' in a, 'editor: allegato non caricato → «guasto momentaneo» (%s)' % a)
    ok(riprova_in('non caricato'), 'editor: «Riprova» ricarica lo stesso allegato')
    pulisci()

    # 07-appunti: salva su Drive senza rete → «Connessione assente» con «Riprova»
    pg.evaluate("""() => { __finto(Drive, 'collegato', true); __finto(Drive, 'pronto', true);
      __finto(Appunti, 'suDrive', () => { window.__n++; return Promise.reject(new TypeError('Failed to fetch')); });
      Stato.salva({ id: 'r16-app', type: 'appunto', updatedAt: 0, titolo: 'Leve', testo: 'Guadagno meccanico', creato: '2026-12-06' }, true);
      chiediDrive(Stato.prendi('r16-app'), true); }""")
    clic(pg.locator('dialog .dialogo button', has_text='Salva su Drive'))
    a = avviso_con('Appunto non salvato')
    ok(italiano(a, 'Connessione assente'), 'appunti: salvataggio su Drive offline → «Connessione assente» (%s)' % a)
    ok(riprova_in('Appunto non salvato'), 'appunti: «Riprova» rifà il salvataggio su Drive')
    pulisci()
    pg.evaluate("""() => { __finto(Drive, 'pronto', true); __finto(window, 'scegliFileDrive', async () => [{ id: 'f1', name: 'leve.md', mimeType: 'text/markdown', url: '' }]);
      __finto(Appunti, 'importaDrive', () => Promise.reject(new Error('Drive 404: {"reason":"notFound"}'))); importaAppunti(); }""")
    clic(pg.locator('dialog .dialogo button', has_text='File .md'))
    a = avviso_con('Import non riuscito')
    ok(italiano(a, 'File non trovato su Drive'), 'appunti: import da Drive con file sparito → «File non trovato su Drive» (%s)' % a)
    pulisci()

    # 07-spiegazioni: chiavi AI su Drive con la quota di Google finita
    pg.evaluate("""() => { __finto(Drive, 'collegato', true); __finto(Drive, 'pronto', true);
      __finto(Drive, 'preparaCartelle', () => { window.__n++; return Promise.reject(new Error('Drive 403: {"reason":"userRateLimitExceeded"}')); }); Spiega.salvaSuDrive(); }""")
    clic(pg.locator('dialog .dialogo button', has_text='Sì, per gli altri'))
    a = avviso_con('Chiavi non salvate')
    ok(italiano(a, 'Troppe richieste a Google'), 'spiegazioni: chiavi su Drive con 403 di quota → «Troppe richieste a Google» (%s)' % a)
    ok(riprova_in('Chiavi non salvate'), 'spiegazioni: «Riprova» rifà il salvataggio delle chiavi')
    pulisci()

    # 06-drive: selettore «Scegli dal Drive» con Drive guasto
    pg.evaluate("() => { __finto(Drive, 'cerca', () => Promise.reject(new Error('Drive 500: backendError'))); scegliFileDrive({ titolo: 'Prova errori' }); }")
    attendi("() => !!document.querySelector('.foglio .vuoto')")
    pg.locator('.foglio input').first.fill('leve'); pg.wait_for_timeout(800)
    t = pg.locator('.foglio .vuoto').first.inner_text() if pg.locator('.foglio .vuoto').count() else ''
    ok(italiano(t, 'guasto momentaneo'), 'selettore Drive: ricerca con Drive 500 → «guasto momentaneo» (%s)' % t)
    pulisci()

    # 07-creaquiz: fonti cercate con Drive guasto e file sparito durante la lettura
    pg.evaluate("() => { __finto(Drive, 'pronto', true); __finto(Trova, 'fonti', () => Promise.reject(new Error('Drive 503: backendError'))); CreaQuiz.nuovo({ argomento: 'leve del corpo umano' }); }")
    clic(pg.locator('button', has_text='Cerca le fonti nel Drive'))
    attendi("() => /guasto|Drive 503/.test(document.body.textContent)")
    t = pg.evaluate("() => (Array.from(document.querySelectorAll('.visore *, .foglio *')).find(x => x.children.length === 0 && /guasto|Drive 503/.test(x.textContent)) || {}).textContent || ''")
    ok(italiano(t, 'guasto momentaneo'), 'crea quiz: cerca le fonti con Drive 503 → «guasto momentaneo» (%s)' % t)
    pulisci()
    passi = pg.evaluate("""async () => { __finto(Drive, 'scaricaTesto', () => Promise.reject(new Error('Drive 404: {"reason":"notFound"}'))); const p = [];
      await CreaQuiz.interni.leggi({ id: 'f1', name: 'Dispensa leve', mimeType: 'text/plain', modifiedTime: '', punti: 0, perche: [] }, ['leve'], 2000, t => p.push(t)); return p.join(' | '); }""")
    ok(italiano(passi, 'File non trovato su Drive'), 'crea quiz: fonte sparita da Drive → «File non trovato su Drive» (%s)' % passi)
    pulisci()

    # 07-importadrive: «Quiz già pronti su Drive» con Drive guasto
    pg.evaluate("() => { __finto(Drive, 'pronto', true); __finto(Drive, 'cercaCartelle', () => Promise.reject(new Error('Drive 502: Bad Gateway'))); ImportaDrive.apri(); }")
    STATO = "() => (Array.from(document.querySelectorAll('.foglio [role=status]')).find(x => /guasto|Drive/.test(x.textContent)) || {}).textContent || ''"
    attendi(STATO, None, 10000); t = pg.evaluate(STATO)
    ok(italiano(t, 'guasto momentaneo'), 'quiz pronti su Drive: elenco con Drive 502 → «guasto momentaneo» (%s)' % t)
    pulisci()

    # 07-tabelle: righe dal Google Sheet e file nella cella link con Drive guasto
    pg.evaluate("() => caricaChunk('tabelle.js', () => typeof vistaTabelleUI !== 'undefined')")   # 09/12: l'editor delle tabelle è nel chunk tabelle.js
    pg.evaluate("""() => { __finto(Drive, 'pronto', true); __finto(Drive, 'esportaCsv', () => Promise.reject(new Error('Drive 429: rateLimitExceeded')));
      __finto(window, 'scegliFileDrive', () => Promise.reject(new TypeError('Failed to fetch')));
      const t = { id: 'r16-tab', type: 'tabella', updatedAt: 0, nome: 'Fonti', colonne: [{ id: 'c1', nome: 'File', tipo: 'link' }], righe: [{ id: 'r1', c: {} }], sheet: { id: 'S1', nome: 'Foglio', url: '' } };
      Stato.salva(t, true); const v = h('div.visore'); v.appendChild(vistaTabella(Stato.prendi('r16-tab'))); document.body.appendChild(v); }""")
    clic(pg.locator('.visore button[aria-label="Altre azioni"]'))
    clic(pg.locator('dialog .dialogo button', has_text='Importa righe dal Google Sheet'))
    a = avviso_con('Righe non importate')
    ok(italiano(a, 'Troppe richieste a Google'), 'tabelle: righe dal Google Sheet con 429 → «Troppe richieste a Google» (%s)' % a)
    clic(pg.locator('.visore .cella-link button'))
    clic(pg.locator('dialog .dialogo button', has_text='Scegli file dal Drive'))
    attendi("() => Array.from(document.querySelectorAll('#avvisi .avviso')).some(a => /Connessione|Failed/.test(a.textContent))")
    a = next((x for x in pg.evaluate(AVVISI) if 'Connessione' in x or 'Failed' in x), '')
    ok(italiano(a, 'Connessione assente'), 'tabelle: file nella cella senza rete → «Connessione assente» (%s)' % a)
    pulisci()

    # 07-studio: «Scarica i PDF del libro» con Drive guasto
    k = pg.evaluate("""() => { for (const pk of Studio.pkStep()) for (const mat of pk.materie || []) if (pk.risorse && pk.risorse.libri && pk.risorse.libri[mat.m])
      for (const sub of mat.sotto || mat.sottostep || []) return sub.k; return null; }""")
    if k:
        pg.evaluate("""(k) => { __finto(Drive, 'pronto', true); __finto(Studio, 'pdfPagina', () => Promise.reject(new Error('Drive 500: backendError'))); UI.studioSub = k; vai('studio'); }""", k)
        clic(pg.get_by_role('button', name='Scarica i PDF del libro (apertura immediata)'))
        a = avviso_con('PDF non scaricati')
        ok(italiano(a, 'guasto momentaneo'), 'studio: PDF del libro con Drive 500 → «guasto momentaneo» (%s)' % a)
        pg.evaluate("() => { UI.studioSub = null; }")
    else: ok(False, 'studio: nessun sottostep con un libro per provare «Scarica i PDF del libro»')
    pulisci()

    # 07-pianiai: «Crea» del Piano intelligente senza rete
    # D19: profilo già compilato (il questionario del primo piano ha il suo test, profilo_studio.py)
    pg.evaluate("() => { localStorage.setItem('imc-profilo-bio', JSON.stringify({ cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 45 })); __finto(Pianificatore, 'creaPiano', () => Promise.reject(new TypeError('Failed to fetch'))); PianiAI.apri(); }")
    pg.wait_for_selector('.foglio'); scegli_materia(pg, '.pai-base', 'Fisica')   # U-035 M: la materia si sceglie
    pg.locator('.foglio button', has_text='Crea').last.click()
    attendi("() => /Piano non creato|Errore:/.test(document.querySelector('.foglio').textContent)", None, 15000)
    t = pg.evaluate("() => (Array.from(document.querySelectorAll('.foglio *')).find(x => x.children.length === 0 && /Piano non creato|Errore:/.test(x.textContent)) || {}).textContent || ''")
    ok(italiano(t, 'connessione assente'), 'piano intelligente: «Crea» senza rete → «Piano non creato: connessione assente…» (%s)' % t)
    pulisci()

    # 07-quizapp: spiegazione AI breve (micro-chiamata) e media senza rete / col limite gratuito finito
    pg.evaluate("() => { localStorage.setItem('imc-quiz-modo', 'neuro'); const t = trovaScheda('C-3.1.1-1'); QuizApp.apri(t.pk, t.m, t.micro, t.s); }")
    pg.wait_for_selector('.qz-domanda', timeout=8000)
    pg.click('[data-cert="2"]'); pg.locator('.qz-opz-b').first.click()
    pg.evaluate("() => __finto(IA, 'testo', () => Promise.reject(new TypeError('Failed to fetch')))")
    pg.click('[data-ai=breve]')
    attendi("() => /⚠️/.test((document.querySelector('.qz-ai') || {}).textContent || '')")
    t = pg.inner_text('.qz-ai') if pg.locator('.qz-ai').count() else ''
    ok(italiano(t, 'Connessione assente'), 'quiz: spiegazione breve senza rete → «Connessione assente» (%s)' % t.strip()[:120])
    pg.evaluate("() => __finto(IA, 'testo', () => Promise.reject(new Error('HTTP 429')))")
    pg.click('[data-ai=media]')
    attendi("() => /Limite|HTTP 429/.test((document.querySelector('.qz-ai') || {}).textContent || '')")
    t = pg.inner_text('.qz-ai') if pg.locator('.qz-ai').count() else ''
    ok(italiano(t, 'Limite gratuito raggiunto'), 'quiz: spiegazione media con 429 → «Limite gratuito raggiunto» (%s)' % t.strip()[:120])
    pulisci()

    # 07-spiegazioni: richiesta di spiegazione da un quiz HTML aperto nell'app (iframe), AI che non risponde in tempo
    pg.evaluate("""() => { __finto(IA, 'testo', () => Promise.reject(new DOMException('signal timed out', 'TimeoutError')));
      // R6 U-040: i quiz HTML passano da iframeQuiz (quiz-host.html): un srcdoc con script inline ora è bloccato dalla CSP dell'app
      const f = iframeQuiz('iframe.visore-frame', { id: 'r16-frame' }, '<script>addEventListener("message", e => { if (e.data && e.data.imc === "spiega-risposta") window.__r = e.data; }); parent.postMessage({ imc: "spiega-chiedi", k: 1, l: "breve", d: { q: "Che cos’è una leva di primo genere?", corretta: "Fulcro tra forza e resistenza", opts: [] } }, "*");<\\/script>');
      document.body.appendChild(f); }""")
    attendi("() => { const f = document.getElementById('r16-frame'); return !!(f && f.contentWindow && f.contentWindow.__r); }", None, 8000)
    r = pg.evaluate("() => { const f = document.getElementById('r16-frame'); const r = f && f.contentWindow && f.contentWindow.__r; f && f.remove(); return r ? String(r.errore || r.testo || '') : ''; }")
    ok(italiano(r, 'non ha risposto in tempo'), 'quiz HTML: spiegazione con l’AI in ritardo → «non ha risposto in tempo» (%s)' % r)
    pulisci()

    # su-richiesta/07-assistenteai: l'AI dell'assistente senza rete
    pg.evaluate("() => { __finto(IA, 'chiedi', () => Promise.reject(new TypeError('Failed to fetch'))); Assistente.chiedi('zorblat quintesso frabule'); }")
    attendi("() => /L'AI non ha risposto/.test((document.querySelector('dialog .dialogo-titolo') || {}).textContent || '')", None, 10000)
    t = pg.evaluate("() => (document.querySelector('dialog .dialogo-titolo') || {}).textContent || ''")
    ok(italiano(t, 'connessione assente'), 'assistente: AI senza rete → «L’AI non ha risposto (connessione assente…)» (%s)' % t)
    pulisci()

    # 07-creaquiz: generazione in sottofondo, «Aggiungi una domanda», «Rigenera tutte» e Creaquiz Leggero con l'AI che non risponde
    pg.evaluate("""async () => { await caricaChunk('quiz-cervello.js', () => typeof CervelloQuiz !== 'undefined');
      __finto(CervelloQuiz, 'generaInCoda', () => Promise.reject(new TypeError('Failed to fetch')));
      CreaQuiz.avvia({ argomento: 'Leve r16', materia: 'Fisica', cosa: 'misto', extra: '', fonti: [], nMcq: 2, nFill: 0, testoIncollato: 'Le leve di primo genere hanno il fulcro tra forza e resistenza.' }); }""")
    PILL = "() => (document.querySelector('.audio-pillola .audio-stato') || {}).textContent || ''"
    attendi("() => /⚠️/.test((document.querySelector('.audio-pillola .audio-stato') || {}).textContent || '')", None, 8000)
    t = pg.evaluate(PILL)
    ok(italiano(t, 'Connessione assente'), 'crea quiz: generazione senza rete → «Connessione assente» nella pillola (%s)' % t)
    pulisci()
    pg.evaluate("""async () => { await caricaChunk('quiz-cervello.js', () => typeof CervelloQuiz !== 'undefined');
      __finto(CervelloQuiz, 'crea', () => Promise.reject(new Error('HTTP 503')));
      __finto(CervelloQuiz, 'rigeneraTutte', () => Promise.reject(new Error('HTTP 429')));
      const d = { id: 'r16-q1', t: 'mcq', q: 'Dove sta il fulcro?', o: ['Tra forza e resistenza', 'Fuori', 'Sopra', 'Sotto'] };
      const r = { id: 'qc-r16', type: 'qcreato', updatedAt: 0, titolo: 'Leve r16', argomento: 'Leve r16', materia: 'Fisica', cosa: 'misto', creato: '2026-12-06T10:00:00Z',
        applicazioni: ['Leve di primo genere'], fonti: [], domande: [], scartate: 0, modelli: [], daRivedere: [{ domanda: d, motivo: 'distrattori deboli' }] };
      Stato.salva(r, true); CreaQuiz.apri(Stato.prendi('qc-r16')); }""")
    STQ = "() => (document.querySelector('.visore p.tenue[role=status]') || {}).textContent || ''"
    clic(pg.locator('.visore summary', has_text='Leve di primo genere'))   # percorso vero: Mappa delle applicazioni › voce scoperta
    clic(pg.locator('.visore button', has_text='Aggiungi una domanda su questa applicazione'))
    attendi("() => /guasto|HTTP 503/.test((document.querySelector('.visore p.tenue[role=status]') || {}).textContent || '')")
    t = pg.evaluate(STQ)
    ok(italiano(t, 'Il servizio AI ha un guasto momentaneo'), 'crea quiz: «Aggiungi una domanda» con 503 → «guasto momentaneo» (%s)' % t)
    clic(pg.locator('.visore button', has_text='Rigenera tutte'))
    attendi("() => /Limite|HTTP 429/.test((document.querySelector('.visore p.tenue[role=status]') || {}).textContent || '')")
    t = pg.evaluate(STQ)
    ok(italiano(t, 'Limite gratuito raggiunto'), 'crea quiz: «Rigenera tutte» con 429 → «Limite gratuito raggiunto» (%s)' % t)
    pulisci()
    pg.evaluate("() => { __finto(IA, 'testo', () => Promise.reject(new TypeError('Failed to fetch'))); CreaQuiz.leggero({ titolo: 'Leve r16', testo: 'Le leve di primo genere hanno il fulcro tra forza e resistenza.' }); }")
    clic(pg.locator('.visore .cql-altre')); clic(pg.locator('.tendina-menu [role=menuitem]', has_text='AI'))   # 11/12: l'AI sta in «Altre fonti»
    clic(pg.locator('.foglio button', has_text='Genera domande'))
    LEG = "() => (Array.from(document.querySelectorAll('.visore .tenue.piccolo')).find(x => /Connessione|Failed/.test(x.textContent)) || {}).textContent || ''"   # ⚠️ diventa un'icona
    attendi(LEG); t = pg.evaluate(LEG).strip()
    ok(italiano(t, 'Connessione assente'), 'Creaquiz Leggero: «Genera domande» senza rete → «Connessione assente» (%s)' % t)
    pulisci()

    # 06-drive: indicatore di sincronizzazione con Drive guasto (servizi simulati: login Google finto, Drive che risponde 503)
    ctx2 = classico(b.new_context(service_workers='block', locale='it-IT'))
    ctx2.route('https://**/*', lambda r: r.abort())   # prima la regola generale: le route registrate dopo hanno la precedenza
    ctx2.route('https://accounts.google.com/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto'))
    CORS = {'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'access-control-allow-methods': '*'}
    ctx2.route('https://www.googleapis.com/**', lambda r: r.fulfill(status=204, headers=CORS) if r.request.method == 'OPTIONS' else
               r.fulfill(status=503, content_type='application/json', headers=CORS, body='{"error":{"code":503,"message":"backendError"}}'))
    pg2 = ctx2.new_page()
    pg2.add_init_script("""localStorage.setItem('imc-email', JSON.stringify('prova@example.com'));
      window.google = { accounts: { oauth2: { initTokenClient: () => ({ requestAccessToken() { setTimeout(() => this.callback({ access_token: 'tok', expires_in: 3600 }), 0); } }), revoke: (t, cb) => cb && cb() } } };""")
    pg2.goto(url); pg2.wait_for_selector('.tabbar')
    pg2.evaluate("() => Drive.sincronizza(true)")
    try: pg2.wait_for_function("() => Drive.stato.sync === 'errore'", timeout=8000)
    except Exception: pass
    t = pg2.evaluate("() => descrSync().testo")
    ok(italiano(t, 'guasto momentaneo'), 'sincronizzazione: Drive 503 → «Errore sync: Google ha un guasto momentaneo…» (%s)' % t[:140])
    ctx2.close()

    ok(not pagina_err, 'nessun errore di pagina (%s)' % pagina_err[:2])
    b.close()

print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
