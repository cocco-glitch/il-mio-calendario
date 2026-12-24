"""Spiegazione aperta prima di rispondere (22/12/2026, voce 3 di B; l'utente: «una penalità… come avere invalidata la domanda»).
A 360×780, 844×390 e 1024×768, in chiaro e in scuro, con risposta multipla e figura, completamento, sequenza, abbinamento e risposta aperta:
- N1 il primo tocco non apre: avvisa, con «Rispondo prima io» e «Apri lo stesso» (≥ 44 px, in vista); «Rispondo prima io» lascia tutto com'era;
- N2 confermata: «Domanda annullata», domanda, figura e risposte in un solo colore, più chiaro di quello della lezione, e inerti
  (né tocco né Tab né lettori di schermo); la spiegazione resta nel colore pieno e raggiungibile; «Avanti» acceso; nessun segno sulla risposta giusta;
- N3 niente modo di rispondere dopo: tasti a–e e 1–3, tocchi da codice, «Indietro» e ritorno, uscita e ripresa, cambio di modalità bloccato;
- N4 conto: 0 punti ma conta nel totale; nessun voto alla memoria; in «Da rifare» né aggiunta né tolta; le altre giuste si tolgono lo stesso; nel risultato «Annullata»;
- N5 dopo la risposta il tasto apre e chiude come sempre, senza avviso, e la risposta non si annulla più (la correzione è a schermo); in Esame il tasto non c'è;
- N6 nessuno scorrimento laterale, 0 errori JS; contrasto ≥ 4,5:1 sul testo attivo e fra 2,4 e 3,2:1 su quello spento: l'utente lo vuole
  «evidentemente inaccessibile» e una parte disattivata (inert) è esente dal minimo (WCAG 2.2, 1.4.3); sotto 2,4 la domanda non si rileggerebbe;
- N7 «Modifica» prima di rispondere mostra la risposta nell'editor: stesso avviso e stesso annullamento, poi l'editor si apre; dopo la risposta si apre subito.
Servizi simulati: nessuno (domande fisse; fornitori AI bloccati)."""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attendi_async, attesa, FERMO

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
FOTO = os.environ.get('IMC_FOTO', '')
err, js = [], []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
APRI = """async ([quali, modo, verifica]) => {
  const c = { lv: 'Applicativo', e: ['Primo passo della spiegazione.', 'Secondo passo.'], cit: [{ t: 'Frase del libro citata parola per parola, che dice la risposta.', f: 'Manuale, p. 42' }] };
  const Q = { figura: { t: 'mcq', q: 'Quale grandezza è indicata dal cerchio nel grafico, nelle condizioni descritte dal testo?', o: ['La temperatura', 'La pressione', 'Il volume', 'La massa'], img: [{ i: 'fg', cap: 'Figura 1. Schema' }] },
    mcq: { t: 'mcq', q: 'Seconda domanda?', o: ['Prima', 'Seconda', 'Terza', 'Quarta'] }, fill: { t: 'fill', q: 'La capitale della Francia è ___.', a: ['Parigi'], show: 'Parigi' },
    seq: { t: 'sequenza', q: 'Metti in ordine.', sequenzaOk: ['Uno', 'Due', 'Tre'], show: 'Uno → Due → Tre' }, abb: { t: 'abbinamento', q: 'Abbina.', coppieOk: [['Cuore', 'Pompa'], ['Rene', 'Filtra']], show: 'Cuore → Pompa; Rene → Filtra' },
    aperta: { t: 'risposta_aperta_rubrica', q: 'Spiega perché.', rubricaPunti: ['primo punto', 'secondo punto'], show: 'Risposta modello' } };
  const t = trovaScheda('C-3.1.1-1');
  await QuizApp.apri(t.pk, t.m, t.micro, t.s, () => quali.map((k, i) => ({ id: 'an-' + k, sk: t.s.id, ...c, ...Q[k] })), { occh: 'Quiz cumulativo', titolo: 'Tutte le materie', statiche: true, modo: modo || 'neuro', verifica,
    immagini: { fg: '<svg viewBox="0 0 400 300" xmlns="http://www.w3.org/2000/svg"><rect width="400" height="300" fill="none" stroke="var(--ink)"/><circle cx="200" cy="150" r="100" fill="none" stroke="var(--accent)"/></svg>' } }); }"""
MIS = """() => { const cv = document.createElement('canvas').getContext('2d', { willReadFrequently: true }), $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
  const rgb = c => { cv.clearRect(0, 0, 1, 1); cv.fillStyle = c; cv.fillRect(0, 0, 1, 1); return [...cv.getImageData(0, 0, 1, 1).data]; };
  const lum = c => { const v = c.slice(0, 3).map(x => (x /= 255) <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4); return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]; };
  const fondo = e => { for (; e; e = e.parentElement) { const c = rgb(getComputedStyle(e).backgroundColor); if (c[3] > 250) return c; } return [255, 255, 255, 255]; };
  const con = e => { const a = lum(rgb(getComputedStyle(e).color)), b = lum(fondo(e)); return (Math.max(a, b) + .05) / (Math.min(a, b) + .05); };
  const tok = n => { const e = document.createElement('i'); e.style.color = 'var(' + n + ')'; document.body.append(e); const c = rgb(getComputedStyle(e).color).join(); e.remove(); return c; };
  const col = s => $$(s).map(e => rgb(getComputedStyle(e).color).join()), tenue = tok('--tenue'), spento = $('.qz-spenta') && rgb(getComputedStyle($('.qz-domanda')).color).join(), testo = tok('--testo'), c = $('.visore-corpo');
  const sp = '.qz-domanda, .qz-domanda *, .qz-opz-b > span, .qz-nodo > span, .qz-fig figcaption';
  return { sw: Math.max(c.scrollWidth - c.clientWidth, document.documentElement.scrollWidth - innerWidth), spenti: col(sp).filter(x => x !== spento || x === tenue).length, chiaro: $$(sp).map(con), n: $$(sp).length,
    pieni: col('.qz-spiega blockquote').every(x => x === testo) && $$('.qz-spiega blockquote').length > 0, contrasto: Math.min(...$$('.qz-spiega blockquote, .qz-nulla, .qz-nulla b').map(con)),
    inerti: $$('.qz-domanda, .qz-fig, .qz-opz, .qz-abb, .qz-seq, .qz-fill, .qz-app #qz-ans').every(e => e.closest('[inert]')), libera: !$('.qz-spiega')?.closest('[inert]') && !$('.qz-nav').closest('[inert]'),
    segni: $$('.qz-opz-b.ok, .qz-spunta, .qz-verdetto, .qz-tag').length, linea: $('.qz-fig circle') && rgb(getComputedStyle($('.qz-fig circle')).stroke).join() === spento }; }"""
FUOCHI = "() => [...document.querySelectorAll('.qz-app :is(button, input, textarea, select)')].filter(e => !e.disabled && !e.closest('[inert]') && e.offsetParent).map(e => e.dataset.az || e.dataset.cert || e.textContent.trim())"
def vista(pg, s): return pg.evaluate("s => [...document.querySelectorAll(s)].map(e => { const q = e.getBoundingClientRect(), p = document.elementFromPoint(q.left + q.width / 2, q.top + q.height / 2); return [Math.round(q.height), !!p && e.contains(p)]; })", s)

def apri(b, w, h, tema, quali, modo=None, prima=None):
    ctx = b.new_context(viewport={'width': w, 'height': h}, color_scheme=tema, service_workers='block', locale='it-IT', device_scale_factor=2 if FOTO else 1)
    pg = ctx.new_page(); pg.set_default_timeout(8000); pg.on('pageerror', lambda e: js.append(str(e)))
    for host in ['api.groq.com', 'generativelanguage.googleapis.com', 'api.xkiro.com', 'api.cohere.com', 'router.requesty.ai']:
        pg.route('https://' + host + '/**', lambda route: route.abort())
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    attendi_async(pg, "async () => { await Banca.carica(3); return !!trovaScheda('C-3.1.1-1'); }", timeout=15000)
    if prima: pg.evaluate(prima)
    pg.evaluate(APRI, [quali, modo, bool(prima)]); pg.wait_for_selector('.qz-domanda'); pg.wait_for_selector('.qz-memoria')   # l'etichetta la mette quiz-pilota.js un istante dopo
    pg.wait_for_function("() => [...document.styleSheets].some(s => /quiz-sessione/.test(s.href || ''))"); pg.wait_for_function(FERMO)
    return ctx, pg
def foto(pg, n):
    if FOTO:
        pg.evaluate("() => document.querySelectorAll('#avvisi .avviso').forEach(e => e.remove())"); pg.wait_for_function(FERMO); pg.screenshot(path=os.path.join(FOTO, 'quiz-annullata-' + n + '.png'))
P0 = "() => Stato.tutti('quizsessione')[0].stato.P[0]"
def annulla(pg):
    pg.click('[data-az=fonti]'); pg.click('[data-az=fontisi]'); pg.wait_for_selector('.qz-spiega')

def aspetto(b):
    for w, h, tema in [(360, 780, 'light'), (360, 780, 'dark'), (844, 390, 'light'), (1024, 768, 'light')]:
        for q in ('figura', 'fill', 'seq', 'abb', 'aperta') if w == 360 and tema == 'light' else ('figura', 'abb'):
            n = f'{w}×{h} {tema} {q}'; ctx, pg = apri(b, w, h, tema, [q, 'mcq'])
            prima = pg.evaluate("() => document.querySelector('.qz-carta').innerText")
            pg.click('[data-az=fonti]'); pg.wait_for_function(FERMO); r = vista(pg, '.qz-chiede button'); foto(pg, f'{q}-{w}-{tema}-1')
            ok(pg.locator('.qz-spiega').count() == 0 and 'annulla la domanda' in pg.inner_text('.qz-chiede') and len(r) == 2 and all(a >= 44 and v for a, v in r) and 'Rispondo prima io' == pg.evaluate("() => document.activeElement.textContent"),
               f'N1 {n}: avviso al posto della spiegazione, 2 tasti in vista {r}, fuoco su «Rispondo prima io»')
            pg.locator('.qz-chiede button').first.click(); ok(pg.locator('.qz-chiede').count() == 0 and pg.evaluate("() => document.querySelector('.qz-carta').innerText") == prima and not pg.evaluate(P0).get('annullata'), f'N1 {n}: «Rispondo prima io» lascia tutto com’era')
            annulla(pg); pg.wait_for_function(FERMO); m = pg.evaluate(MIS); foto(pg, f'{q}-{w}-{tema}-2')
            ok('Domanda annullata' in pg.inner_text('.qz-nulla') and m['n'] > 0 and m['spenti'] == 0 and m['linea'] in (None, True), f"N2 {n}: {m['n']} testi spenti in un solo colore, figura compresa ({m['spenti']} fuori, {m['linea']})")
            ok(vista(pg, '.qz-spiega .qz-etich')[0][1] and (h > 390 or vista(pg, '.qz-nulla')[0][1]), f'N2 {n}: «Domanda annullata» si legge senza scorrere')
            ok(m['inerti'] and m['libera'] and m['pieni'] and m['segni'] == 0, f"N2 {n}: domanda e risposte inerti, spiegazione piena e libera, nessun segno sulla giusta ({m['inerti']}, {m['libera']}, {m['pieni']}, {m['segni']})")
            ok('Tocca' not in pg.inner_text('.qz-dx'), f'N2 {n}: nessun invito a toccare le risposte')
            f = pg.evaluate(FUOCHI); ok(set(f) <= {'modo', 'ascolta', 'fonti', 'modifica', 'avanti'} and pg.inner_text('[data-az=avanti]').startswith('Avanti') and 'neutro' not in pg.get_attribute('[data-az=avanti]', 'class'), f'N2 {n}: si raggiungono solo {f}; «Avanti» acceso')
            ok(m['sw'] <= 0 and m['contrasto'] >= 4.5 and min(m['chiaro']) >= 2.4 and max(m['chiaro']) <= 3.2, f"N6 {n}: laterale {m['sw']}, contrasto attivo {m['contrasto']:.2f}, spento {min(m['chiaro']):.2f}–{max(m['chiaro']):.2f}")
            ctx.close()

def regole(b):
    # «Da rifare» con due domande sbagliate in passato: la prima si annulla (resta), la seconda si indovina (se ne va)
    prima = """() => { const t = trovaScheda('C-3.1.1-1'); Domande.registra(t.s.id, 'x', { imc: 'quiz-risultato', pct: 0, giuste: 0, totale: 2, livelli: [], debole: null, errori: false,
      sbagliate: [['Quale grandezza è indicata dal cerchio nel grafico, nelle condizioni descritte dal testo?', 'La temperatura', ''], ['Seconda domanda?', 'Prima', '']] }); }"""
    ctx, pg = apri(b, 360, 780, 'light', ['figura', 'mcq'], prima=prima); aperte = lambda: pg.evaluate("() => Domande.aperte().map(x => [x.q.split(' ')[0], x.volte]).sort()")
    base = aperte(); annulla(pg)
    for k in 'abcd123': pg.keyboard.press(k)
    pg.evaluate("() => document.querySelectorAll('.qz-opz-b').forEach(e => e.click())")
    x = pg.evaluate(P0); ok(x['annullata'] and x['picked'] is None and x['ok'] is None and not x.get('cert'), f"N3: tasti e tocchi non rispondono (picked {x['picked']}, ok {x['ok']}, certezza {x.get('cert')})")
    pg.click('[data-az=modo]'); ok('annullata' in pg.inner_text('.qz-nulla') and pg.locator('.qz-aiuti').count() == 1, 'N3: la modalità non si cambia più (in Esame si potrebbe rispondere)')
    pg.click('[data-az=avanti]'); pg.click('[data-az=prec]'); ok(pg.locator('.qz-nulla').count() == 1 and pg.locator('.qz-opz[inert]').count() == 1, 'N3: «Indietro» la ritrova annullata')
    pg.click('[data-az=fonti]'); ok(pg.locator('.qz-spiega').count() == 1 and pg.locator('.qz-chiede').count() == 0, 'N3: la spiegazione si riapre senza altri avvisi')
    pg.evaluate('Stato.scritto()'); pg.locator('.visore-testa button', has_text='Chiudi').click(); pg.reload(); pg.wait_for_selector('.tabbar')
    pg.evaluate("async () => { await caricaChunk('quiz-sessione.js', () => typeof SessioneQuiz !== 'undefined'); await SessioneQuiz.riprendi(Stato.tutti('quizsessione')[0].id); }"); pg.wait_for_selector('.qz-domanda')
    ok(pg.locator('.qz-nulla').count() == 1 and pg.locator('.qz-opz[inert]').count() == 1, 'N3: uscita e ripresa la ritrovano annullata')
    pg.get_by_role('button', name='Domande · 1', exact=True).click(); ok(attesa(lambda: pg.locator('dialog.qz-pannello[open] button', has_text='1 · Annullata').wait_for()), 'N3: nell’elenco «Domande» è «Annullata», una sola resta da fare'); pg.keyboard.press('Escape')
    pg.click('[data-az=avanti]'); ok(pg.locator('.qz-metro .nulla').count() == 1 and '1 annullata' in pg.get_attribute('.qz-metro', 'aria-label'), 'N3: il righello la segna e la dice')
    pg.click('[data-cert="3"]'); pg.locator('.qz-opz-b', has_text='Prima').click(); pg.wait_for_selector('.qz-verdetto.ok')
    pg.click('[data-az=fonti]'); ok(pg.locator('.qz-spiega').count() == 1 and pg.locator('.qz-chiede').count() == 0, 'N5: dopo la risposta la spiegazione si apre come sempre')
    ok(pg.locator('#avvisi .avviso-azione').count() == 0 and pg.locator('.qz-opz-b:not(:disabled)').count() == 0 and pg.evaluate("() => Stato.tutti('quizsessione')[0].stato.P[1].picked") is not None,
       'N5: con la correzione a schermo nessun avviso offre di annullare la risposta')
    pg.click('[data-az=avanti]'); pg.wait_for_selector('.qz-punti')
    foto(pg, 'risultato-360'); t = pg.inner_text('.qz-carta'); ok(pg.inner_text('.qz-punti').replace(' ', '').replace('\n', '') == '1/2' and '50%' in t and 'Annullata · Quale' in t, 'N4: 1 su 2, 50%%, «Annullata» nel risultato (%s)' % pg.inner_text('.qz-punti'))
    st = pg.evaluate("() => [Stato.prendi('sq-an-figura') || null, Stato.prendi('sq-an-mcq')?.n]"); ok(st == [None, 1], f'N4: nessun voto alla memoria per l’annullata, uno per l’altra ({st})')
    ok(base == [['Quale', 1], ['Seconda', 1]] and attesa(lambda: aperte() == [['Quale', 1]] or 1 / 0), f'N4: «Da rifare»: l’annullata resta com’era, la giusta se ne va ({base} → {aperte()})')
    ok(pg.locator('.qz-solido').count() == 0, 'N4: con una domanda annullata il risultato non dice «Tutto solido»')
    d = pg.evaluate("() => Stato.tutti('quizesito')[0]?.risultato"); ok(d and d['totale'] == 2 and len(d['dettagli']) == 1 and not d['sbagliate'], 'N4: conta nel totale, non tra le sbagliate né nei concetti')
    ctx.close()
    # «Modifica»: prima di rispondere l'editor mostrerebbe la risposta corretta
    ctx, pg = apri(b, 360, 780, 'light', ['figura', 'mcq']); editor = lambda: pg.locator('.ed-giusta').count(); AN = "() => !!Stato.tutti('quizsessione')[0].stato.P[%d].annullata"
    pg.click('[data-az=modifica]'); pg.wait_for_function(FERMO); foto(pg, 'modifica-360-1')
    ok(editor() == 0 and 'annulla la domanda' in pg.inner_text('.qz-chiede') and 'Modific' in pg.inner_text('.qz-chiede') and all(x >= 44 and v for x, v in vista(pg, '.qz-chiede button')) and pg.get_attribute('[data-az=fonti]', 'aria-expanded') == 'false', 'N7: «Modifica» prima di rispondere avvisa, l’editor non si apre')
    pg.locator('.qz-chiede button').first.click(); ok(pg.locator('.qz-chiede').count() == 0 and not pg.evaluate(AN % 0), 'N7: «Rispondo prima io» chiude l’avviso, niente annullato')
    pg.click('[data-az=modifica]'); pg.click('[data-az=fonti]'); ok('Aprirla' in pg.inner_text('.qz-chiede'), 'N7: da un avviso all’altro cambia il testo, non si chiude'); pg.click('[data-az=modifica]')
    pg.locator('.qz-chiede button').nth(1).click(); pg.wait_for_selector('.ed-giusta'); ok(pg.evaluate(AN % 0), 'N7: confermata, la domanda è annullata e l’editor si apre')
    pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('.ed-giusta')"); ok(pg.locator('.qz-nulla').count() == 1, 'N7: chiuso l’editor la domanda resta annullata')
    pg.click('[data-az=avanti]'); pg.click('[data-cert="3"]'); pg.locator('.qz-opz-b', has_text='Prima').click(); pg.wait_for_selector('.qz-verdetto.ok')
    pg.click('[data-az=modifica]'); pg.wait_for_selector('.ed-giusta'); ok(pg.locator('.qz-chiede').count() == 0 and not pg.evaluate(AN % 1), 'N7: dopo la risposta l’editor si apre subito, niente annullato'); ctx.close()
    ctx, pg = apri(b, 360, 780, 'light', ['figura', 'mcq'], 'esame'); ok(pg.locator('[data-az=fonti]').count() == 0, 'N5: in Esame il tasto non c’è'); ctx.close()

with sync_playwright() as p:
    b = p.chromium.launch(); aspetto(b); regole(b)
    ok(not js, 'zero errori JS (%s)' % js[:3])
print('TUTTO OK' if not err else '%d FALLITI: %s' % (len(err), err)); srv.shutdown(); sys.exit(1 if err else 0)
