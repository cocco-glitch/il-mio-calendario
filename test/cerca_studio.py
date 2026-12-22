"""Ricerca globale (A177–A178): oltre a eventi e note trova step («Chimica 3.1» → Vai a), appunti, concetti e domande.
Chunk preparazione.js al primo uso della ricerca; esportazione del mazzo spostata nello stesso chunk. Nessuna AI."""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attesa

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'
srv, _ = servi(root)
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
url = ruolo_url(url, 'owner')  # K-12: proprietario locale esplicito (senza ?ruolo=owner la prova locale gira come utente qualunque)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

DATI = '''(() => {
  Appunti.salva(Object.assign(Appunti.nuovo({ titolo: 'Osmosi cellulare', testo: '# Idea\\n- passaggio di acqua\\n' })));
  Stato.salva({ id: 'mc-oss', type: 'memoria', updatedAt: 0, er: 'con:ossidazione', sk: 'C-3.1.1-1', etichetta: 'Ossidazione', d: 5, s: 2, due: '2026-11-20', ultimo: '2026-11-10', n: 1, lapsi: 0, ver: [] }, true);
  Stato.salva({ id: 'qc-1', type: 'qcreato', updatedAt: 0, titolo: 'Redox', materia: 'C', argomento: 'redox', cosa: '', fonti: [], domande: [{ id: 'd1', sk: 'C-3.1.1-1', t: 'mcq', lv: '1', q: 'Che cosa succede nella ossidazione del ferro?', o: ['a', 'b'] }], creato: '2026-11-01', modelli: [], scartate: 0 }, true);
  Stato.scritto();
})()'''

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', bypass_csp=True)
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    ai, chunk = [], []
    for host in ['api.groq.com', 'generativelanguage.googleapis.com', 'router.requesty.ai', 'api.cohere.com', 'api.xkiro.com']:
        pg.route('https://' + host + '/**', lambda route: (ai.append(route.request.url), route.abort()))
    pg.on('request', lambda r: chunk.append(r.url) if 'preparazione.js' in r.url else None)
    pg.clock.install(time='2026-11-12T09:00:00+01:00')
    pg.goto(url); pg.wait_for_function("() => (!!trovaScheda('C-3.1.1-1'))")
    pg.evaluate(DATI)
    pg.evaluate("UI.q = ''; vai('cerca')"); pg.wait_for_selector('input.rapido')
    ok('step, appunti, concetti e domande' in pg.inner_text('main'), 'il messaggio iniziale dichiara cosa si cerca')
    def cerca(t, atteso):
        pg.fill('input.rapido', t)
        # textContent, non innerText: .voce-lista ha content-visibility:auto e prima del primo layout innerText salta le voci
        # (fallimento intermittente: «Concetti · 1 | Domande · 1» senza le voci, presenti nel DOM)
        TESTO = '() => [...document.querySelectorAll("[data-cerca-studio], [data-cerca-domande]")].flatMap(e => [...e.querySelectorAll("h2, .voce-titolo, .voce-sotto")].map(x => x.textContent.trim())).join("\\n")'
        # 19/12: si aspettano tutte le parti attese (concetti e domande arrivano da due fonti, in momenti diversi)
        attesa(lambda: pg.wait_for_function('(aa) => aa.every(a => (' + TESTO + ')().includes(a))', arg=atteso if isinstance(atteso, list) else [atteso], timeout=5000))
        return pg.evaluate(TESTO)
    t = cerca('ossidazione', ['ossidazione del ferro', 'Concetti · 1'])
    ok('Concetti · 1' in t and 'Ossidazione' in t, 'A177: trovato il concetto (%s)' % t.replace('\n', ' | '))
    ok('Domande · ' in t and 'ossidazione del ferro' in t, 'A177: trovata la domanda (U-030: sezione di ArchivioCerca, anche la banca)')
    ok(len(chunk) == 1, 'preparazione.js scaricato una sola volta')
    t = cerca('osmosi', 'Osmosi cellulare')
    ok('Appunti · 1' in t and 'Osmosi cellulare' in t and 'Concetti' not in t, 'A177: trovato l’appunto, niente concetti estranei')
    pg.locator('[data-cerca-studio] button', has_text='Osmosi cellulare').click(); pg.wait_for_selector('.appunto-testo')
    ok('passaggio di acqua' in pg.input_value('.appunto-testo'), 'A177: il risultato apre l’appunto')
    pg.evaluate("document.querySelectorAll('.visore, .foglio-sfondo, .dialogo-sfondo').forEach(e => e.remove())")
    nome = pg.evaluate("nomeMateria('C')")
    t = cerca(nome + ' 3.1', 'Vai a ' + nome + ' 3.1.1')
    ok(('Vai a ' + nome + ' 3.1.1') in t, 'A178: comando rapido Vai a %s 3.1.1 (%s)' % (nome, t.replace('\n', ' | ')[:300]))
    for w, hgt in ((768, 1024), (1280, 800), (360, 800)):
        pg.set_viewport_size({'width': w, 'height': hgt}); pg.wait_for_timeout(100)
        ok(not pg.evaluate('document.documentElement.scrollWidth > innerWidth + 1'), 'risultati senza overflow a %d px' % w)
        pg.screenshot(path='test/cerca-studio-%d.png' % w)
    pg.locator('[data-cerca-studio] button', has_text='Vai a ' + nome + ' 3.1.1').click(); pg.wait_for_timeout(300)
    ok(pg.locator('.foglio-sfondo .foglio').count() == 1 and 'Inizia a studiare' in pg.inner_text('.foglio-sfondo'), 'A178: Vai a apre la scheda dello step')
    pg.evaluate("document.querySelectorAll('.visore, .foglio-sfondo, .dialogo-sfondo').forEach(e => e.remove())")
    # esportazione del mazzo dal chunk (K-13: ora carte-pilota.js): stesso formato Anki di prima
    r = pg.evaluate("""async () => { await caricaChunk('carte-pilota.js', () => typeof esportaMazzo !== 'undefined'); const m = Carte.nuovoMazzo('Esporta'); Carte.riempi(m.id, [{ f: 'uno', r: 'due\\ttre' }]);
      let txt = ''; const o = URL.createObjectURL; URL.createObjectURL = b => { b.text().then(t => txt = t); return 'blob:x'; };
      HTMLAnchorElement.prototype.click = function () {}; esportaMazzo(m); await new Promise(r => setTimeout(r, 50)); URL.createObjectURL = o; return txt; }""")
    ok(r == '#separator:tab\n#html:false\n#columns:Fronte\tRetro\nuno\tdue tre', 'esportazione del mazzo invariata (%r)' % r)
    ok(not ai, 'nessuna richiesta AI')
    b.close()
srv.shutdown()
print('TUTTO OK cerca_studio: step, appunti, concetti, domande' if not err else 'FALLITO: ' + '; '.join(err))
raise SystemExit(1 if err else 0)
