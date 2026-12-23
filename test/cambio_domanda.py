"""I3 (23/12/2026, proposta approvata dall'utente): cambiare domanda nel quiz e concetto nella lezione.
- A il contenuto nuovo entra in 150 ms (opacità e 4 px, niente altro); Indietro e Avanti non si muovono. - B con «riduci movimento» niente.
- C doppio tocco su «Salta»/«Avanti»: avanti di una domanda sola, nessuna risposta data per sbaglio alla domanda nuova; finito il riposo (400 ms) si tocca di nuovo.
- D ridisegnare la stessa domanda (certezza, risposta) non la fa rientrare. - E lezione: idem in avanti e indietro. 360×780; quiz di due materie.
Chromium su dist, rete chiusa. Servizi simulati: nessuno (lezione già scritta)."""
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete, MASCOTTE_SPENTA, FERMO

srv, _ = servi(); URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner'); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
D = [{'id': 'd%d' % i, 't': 'mcq', 'lv': 'Base', 'q': q, 'o': ['Giusta %d' % i, 'Altra', 'Terza', 'Quarta'], 'e': ['Perché sì.'], 'ew': ['', '', ''], 'r': 'Libro'} for i, q in enumerate(
    ['Quale nervo innerva il deltoide?', 'Which statistic estimates the spread?', 'Quale osso forma la fronte?', 'What does the median split?', 'Quale valvola sta a sinistra?'])]
APRI = """D => { void QuizApp.apri({ id: 'x' }, 'Prova', 'x', { id: 'cambio', titolo: 'P', k: 1, n: 5 }, () => JSON.parse(JSON.stringify(D)), { occh: 'P', titolo: 'P', modo: 'esame', statiche: true }); }"""
# registra ogni animazione avviata: chi, quanto dura, che proprietà
SPIA = """() => { window.__an = []; const v = Element.prototype.animate; if (v.__spia) return; Element.prototype.animate = function (k, o) { __an.push({ c: this.className || this.tagName, nav: !!this.closest('.qz-nav, .lz-nav') || !!this.querySelector('.qz-nav, .lz-nav'),
  ms: typeof o === 'number' ? o : o.duration, p: [...new Set(k.flatMap(x => Object.keys(x)))].sort().join() }); return v.call(this, k, o); }; Element.prototype.animate.__spia = 1; }"""
NUM = "() => +document.querySelector('.qz-metro').querySelectorAll('span').length && [...document.querySelectorAll('.qz-metro span')].findIndex(x => x.classList.contains('ora'))"
LIBERO = "() => ![...document.querySelectorAll('.visore *')].some(e => e.style.pointerEvents === 'none')"   # finito il riposo dopo il cambio
def pagina(b, rid=False):
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block', reduced_motion='reduce' if rid else 'no-preference'); chiudi_rete(ctx, forza=True); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.evaluate(SPIA); return pg
def doppio(pg, sel):
    # un pezzo che arriva tardi può spostare il pulsante dopo lo scorrimento: si tocca quando sta fermo da 5 disegni, dentro lo schermo
    pg.wait_for_function(FERMO); pg.wait_for_function("""s => { const e = document.querySelector(s), y = () => Math.round(e.getBoundingClientRect().top); if (e.getBoundingClientRect().bottom > innerHeight || y() < 0) { e.scrollIntoView({ block: 'nearest', behavior: 'instant' }); window.__fy = 0; return false; }
      window.__fy = window.__py === y() ? (window.__fy || 0) + 1 : 0; window.__py = y(); return window.__fy >= 5; }""", arg=sel)
    r = pg.locator(sel).bounding_box(); pg.mouse.dblclick(r['x'] + r['width'] / 2, r['y'] + r['height'] / 2)
LEZ = """() => { const S = (c, p) => ({ concetto: c, pagine: [p], livello: 'media', testo: 'Spiegazione di ' + c + ' [p. ' + p + '].', domande: [{ q: 'Perché ' + c + '?', giusta: 'Perché sì [p. ' + p + '].', perche: true, esiti: [] }] });
  return Promise.all([Stato.salva({ id: 'l-c', type: 'libro', updatedAt: 0, nome: 'Libro', materia: 'Fisica', fonte: 'auto', mappa: null, pdf: [{ nome: 'c.pdf', id: 'locale-c', versione: 'v1', pagine: 4 }] }), TestoPdf.inCache('bib:locale-c', 'eol', ['uno', 'due', 'tre', 'quattro'].map(x => 'Pagina ' + x + ' con abbastanza testo per essere letta come una pagina vera del libro.')) ])
    .then(() => caricaMotoreStudio()).then(() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')).then(() => { Stato.salva({ id: Lezione.idDi('l-c', [1, 2, 3, 4]), type: 'lezione', v: 1, updatedAt: 0, fileId: 'l-c', pagine: [1, 2, 3, 4], titolo: 'L', livello: 'media', pos: 0, schermate: [S('forza', 1), S('energy', 2), S('lavoro', 3), S('power', 4)] }, true); void Lezione.apri('l-c', [1, 2, 3, 4]); }); }"""

with sync_playwright() as p:
    b = p.chromium.launch(); pg = pagina(b)
    pg.evaluate(APRI, D); pg.locator('.qz-nav').wait_for(); pg.evaluate('() => { __an = []; }')
    pg.locator('[data-az=avanti]').click(); a = pg.evaluate('__an')
    ok(len(a) > 1 and all(x['ms'] == 150 and x['p'] == 'opacity,transform' for x in a), 'A quiz: il contenuto nuovo entra in 150 ms, solo opacità e spostamento (%s)' % a[:3])
    ok(a and not any(x['nav'] for x in a), 'A quiz: Indietro e Avanti fermi')
    f = pg.evaluate("() => [document.activeElement.className, document.querySelector('.visore-corpo').scrollTop, ['INPUT', 'TEXTAREA'].includes(document.activeElement.tagName)]")
    ok('qz-domanda' in f[0] and f[1] == 0 and not f[2], 'F quiz: il fuoco va sulla domanda nuova, la pagina non scorre e la tastiera non si apre (%s)' % f)
    pg.wait_for_function(LIBERO); pg.evaluate('() => { __an = []; }'); pg.locator('.qz-opz-b').first.click(); ok(pg.evaluate('__an.length') == 0, 'D risposta data: la stessa domanda non rientra')
    # C: il secondo tocco cade dove capita, anche su una risposta: si prova con «Avanti» davanti a ogni punto della domanda dopo
    for k in range(3):
        pg.context.close(); pg = pagina(b); pg.evaluate(APRI, D); pg.locator('.qz-nav').wait_for(); pg.evaluate("h => { document.querySelector('.qz-domanda').style.paddingBottom = h + 'px'; }", k * 170)
        doppio(pg, '[data-az=avanti]'); r = pg.evaluate("() => [document.querySelectorAll('.qz-opz-b.on').length, document.querySelector('.qz-stat b').textContent]"); n = pg.evaluate(NUM)
        ok(r[0] == 0 and n == 1, 'C quiz, doppio tocco (%d): domanda 2, nessuna risposta data per sbaglio (domanda %d, %d risposte)' % (k, n + 1, r[0]))
    pg.wait_for_function(LIBERO); pg.locator('[data-az=avanti]').click(); ok(pg.evaluate(NUM) == 2, 'C finito il riposo (400 ms) si va avanti di nuovo')
    # E: lezione
    pg.context.close(); pg = pagina(b); pg.evaluate(LEZ); pg.locator('.lz-nav').wait_for(); pg.wait_for_function(FERMO); POS = "() => document.querySelector('.lz-pos').textContent"
    pg.evaluate('() => { __an = []; }'); pg.locator('.lz-nav .btn', has_text='Avanti').click(); a = pg.evaluate('__an')
    ok(a and all(x['ms'] == 150 and x['p'] == 'opacity,transform' and not x['nav'] for x in a), 'E lezione: il concetto nuovo entra in 150 ms, pulsanti fermi (%s)' % a[:3])
    pg.wait_for_function(LIBERO); doppio(pg, '.lz-nav .btn:last-child'); ok('3 di 4' in pg.evaluate(POS), 'E lezione, doppio «Avanti»: un concetto solo (%s)' % pg.evaluate(POS))
    pg.wait_for_function(LIBERO); doppio(pg, '.lz-nav .btn:first-child'); ok('2 di 4' in pg.evaluate(POS), 'E lezione, doppio «Indietro»: un concetto solo (%s)' % pg.evaluate(POS)); pg.context.close()
    pg = pagina(b, True); pg.evaluate(APRI, D); pg.locator('.qz-nav').wait_for(); pg.evaluate('() => { __an = []; }'); pg.locator('[data-az=avanti]').click(); ok(pg.evaluate('__an.length') == 0 and pg.evaluate(NUM) == 1, 'B «riduci movimento»: si cambia domanda senza movimento'); b.close()
srv.shutdown(); print('TUTTO OK cambio_domanda' if not err else '%d FALLITI: %s' % (len(err), err)); raise SystemExit(1 if err else 0)
