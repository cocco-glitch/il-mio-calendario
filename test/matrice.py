# Fase 5 del brief: matrice obiettivo → concetto → pagine → domande → risultato nella vista Padronanza (0 chiamate AI).
# Ospite, scheda C-3.1.1-1 della banca: un concetto verificato male (da studiare) → aprendo la scheda la lista diventa la matrice
# (una riga per concetto del focus con pagine citate, numero di domande, stato e motivo), riepilogo dei buchi, azione «Verifica»
# sul concetto debole che apre la mini-verifica; accessibilità e niente sforamento a 375 px.
import os, re, http.server, threading, functools
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, apri_pieghe, attesa
RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'
srv, _ = servi(RADICE)
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
URL = ruolo_url(URL, 'owner')  # K-12: proprietario locale esplicito (senza ?ruolo=owner la prova locale gira come utente qualunque)
err, rete_ai = [], []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

SK = 'C-3.1.1-1'
with sync_playwright() as p:
    ctx = p.chromium.launch().new_context(bypass_csp=True, viewport={'width': 375, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome')
    ctx.route(re.compile(r'https://(api\.groq\.com|generativelanguage\.googleapis\.com|api\.xkiro\.com|api\.cohere\.com|router\.requesty\.ai)/.*'),
              lambda r: (rete_ai.append(r.request.url), r.abort()))
    # 08/12 (run 47945866523): da proprietario i pacchetti del sito arrivano dopo l'avvio (Studio.caricaDalSito) e ognuno ridisegna;
    # prima del loro arrivo il titolo della scheda è il suo id, dopo è quello vero. Il cancello li tiene fermi fino al clic:
    # la gara della CI (scheda aperta e poi richiusa dal ridisegno) diventa il caso di ogni giro, senza attese fisse.
    ctx.add_init_script("""(() => { const f = window.fetch; let apri; window.__cancello = new Promise(r => { apri = r; });
      window.__apriCancello = () => apri(); window.fetch = (u, o) => /studio\\/indice\\.json/.test(String(u)) ? window.__cancello.then(() => f(u, o)) : f(u, o); })()""")
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.on('console', lambda m: print('   [console]', m.type, m.text[:200]) if m.type in ('error', 'warning') else None)
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    et = pg.evaluate("""async sk => { await caricaMotoreStudio(); const B = await Banca.carica(3), et = Concetti.etichette(B.schede[sk].focus);
      const m = Concetti.aggiorna(undefined, { id: 'mem-con-prova', chiave: Concetti.chiave(sk, et[0]), sk, etichetta: et[0], ripiego: false, nEt: et.length },
        [{ ok: false }, { ok: false }, { ok: false }], ymd(new Date())); Stato.salva(m, true); return et; }""", SK)
    ok(len(et) >= 2, 'scheda con %d concetti nel focus' % len(et))
    pg.evaluate("UI.studioVista = 'statistiche'; vai('studio')")
    # la sezione si riempie a richiesta (chunk del motore): si tocca la scheda solo a sezione completa
    pg.wait_for_function("() => { const s = document.querySelector('.pad-sezione'); return !!(s && s.querySelector('.pad-scheda') && !/Carico…/.test(s.textContent)); }", timeout=15000)
    apri_pieghe(pg)   # 19/12: Progressi piega gli approfondimenti
    scheda = pg.locator('.pad-scheda').first
    # 08/12 (run 47945866523: aperta False dopo il clic): si segna la scheda cliccata e main, per distinguere ridisegno completo
    # (main nuovo), sezione riempita di nuovo (scheda cliccata sparita, main uguale) e clic che non apre (scheda cliccata chiusa)
    scheda.evaluate("d => { d.dataset.cliccata = '1'; window.__main = document.querySelector('main'); }")
    ok(pg.evaluate("sk => trovaScheda(sk) === null", SK), 'al clic i pacchetti del sito non sono ancora arrivati (scheda senza titolo)')
    scheda.locator('summary').click()
    pg.evaluate("() => window.__apriCancello()")
    # tutti i pacchetti, non solo il primo con la scheda: ognuno ridisegna e ricostruisce la matrice (suite locale 08/12: le righe
    # lette tra due ridisegni erano 0 → IndexError). Il salvataggio notifica in microtask: dopo l'ultimo non arrivano altri ridisegni.
    n_pk = pg.evaluate("async () => (await (await fetch('studio/indice.json')).json()).length")
    pg.wait_for_function("n => Stato.tutti('pacchetto').filter(p => p.daSito && !p.deleted).length >= n", arg=n_pk, timeout=15000)
    ok(pg.evaluate("sk => trovaScheda(sk) !== null", SK), 'arrivati i %d pacchetti del sito: la scheda ha il titolo vero' % n_pk)
    # fine vera del riempimento: righe della matrice oppure riga di stato senza «⏳» (errore della banca). In CI 2 rossi su ~22 giri
    # a 10 s fissi senza sapere perché: ora, se manca, si stampa lo stato completo (scheda aperta, matrice avviata, testo di stato).
    CORPO = """const d = document.querySelector('.pad-scheda'), st = d && d.querySelector('p[role=status]');
      const x = { righe: document.querySelectorAll('.pad-matrice > li').length, aperta: !!(d && d.open), avviata: !!(d && d.dataset.matrice),
        schede: document.querySelectorAll('.pad-scheda').length, stato: st ? st.textContent : null,
        cliccata: (c => c ? (c.open ? 'aperta' : 'chiusa') : 'sparita')(document.querySelector('.pad-scheda[data-cliccata]')),
        mainUguale: document.querySelector('main') === window.__main };"""
    STATO_MATRICE = '() => { ' + CORPO + ' return x; }'
    attesa(lambda: pg.wait_for_function('() => { ' + CORPO + " return x.righe > 0 || !!(x.stato && !x.stato.startsWith('⏳')); }", timeout=20000))   # l'esito lo dice il controllo che segue
    sm = pg.evaluate(STATO_MATRICE)
    ok(sm['righe'] > 0, 'la scheda aperta diventa la matrice (%s)' % sm)
    if not sm['righe']:
        raise SystemExit(1)
    righe = scheda.locator('.pad-matrice > li')
    testi = [righe.nth(i).inner_text() for i in range(righe.count())]
    ok(righe.count() >= len(et), 'una riga per concetto del focus (%d righe, %d concetti)' % (righe.count(), len(et)))
    ok(all('Pagine:' in t and 'Domande:' in t for t in testi), 'ogni riga: pagine citate e numero di domande')
    ok(et[0] in testi[0] and 'da studiare' in testi[0].lower() and 'Verifica' in testi[0], 'concetto debole: stato, motivo e azione «Verifica» (%s)' % testi[0].replace('\n', ' | ')[:160])
    ok(any(re.search(r'(p+\.|slide) \d+', t) for t in testi), 'pagine o slide dalle citazioni delle domande (%s)' % [t.split('\n')[1][:60] for t in testi[:2]])
    st = scheda.locator('[role=status]').inner_text()
    ok(re.search(r'\d+ concett[oi] da sistemare su \d+', st) is not None, 'riepilogo dei buchi della scheda (%s)' % st)
    ok(all('%' not in t for t in testi if 'non verificato' in t.lower()), 'nessuna percentuale per i concetti mai verificati')
    senza = pg.evaluate("[...document.querySelectorAll('.pad-sezione button, .pad-sezione summary')].filter(b => !(b.getAttribute('aria-label') || b.textContent.trim())).length")
    ok(senza == 0, 'nessun controllo senza nome (%d)' % senza)
    ok(not pg.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth"), 'nessuno sforamento orizzontale a 375 px')
    pg.screenshot(path='test/matrice.png', full_page=False)
    scheda.get_by_role('button', name='Verifica ' + et[0]).click()
    pg.wait_for_selector('.qz-domanda', timeout=8000)
    occh = pg.locator('.qz-occhiello').first.inner_text()
    ok('verifica dei concetti' in occh.lower() and '2 domande' in occh.lower(), '«Verifica» apre la mini-verifica del concetto (%s)' % occh)
    ok(not rete_ai, 'zero chiamate AI (%s)' % rete_ai)

print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
