"""«Metti in ordine» e «Abbinamento» (22/12/2026, voci 1 e 2 di B, bozza e direzione dell'utente).
A 360×780, 844×390 e 1024×768, in chiaro e in scuro, con testi corti e lunghi:
SEQUENZA
- S1 prima di rispondere ogni voce usa tutta la larghezza (prima stava nella colonna stretta della lettera);
- S2 dopo, ogni riga ha il segno ✓ o ✗ oltre al colore, e la parola per i lettori di schermo;
- S3 nessuno scorrimento laterale; il segno non copre il testo; contrasto dei testi ≥ 4,5:1.
ABBINAMENTO (l'utente: «una diramazione simile alle nostre mappe concettuali»)
- A1 due colonne di caselle, pulsanti veri da almeno 44 px, nessun menu a tendina, niente scorrimento laterale;
- A2 due tocchi fanno un ramo che parte dal bordo della voce e arriva al bordo della casella; il nome dice a chi è collegata;
- A3 «Verifica» è attivo solo con tutte collegate; ritoccare una casella collegata scioglie il legame;
- A4 toccare una casella già presa sposta il legame; con testi uguali a destra ogni casella vale per sé e la risposta è giusta;
- A5 da tastiera (Invio) il fuoco resta sulla casella; A6 uscita a metà: alla ripresa i legami ci sono ancora;
- A7 dopo la risposta: ramo giusto continuo con ✓, sbagliato tratteggiato con ✗, «Va con «…»» sulla voce sbagliata; segni mai sovrapposti; contrasto;
- A8 `picked` resta la lista JSON dei testi a destra; una risposta salvata prima del 22/12 (solo `picked`, anche con due voci uguali) si rilegge;
- A9 ruotando lo schermo i rami seguono le caselle.
0 errori JS. Servizi simulati: nessuno (domande fisse; fornitori AI bloccati)."""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attendi_async, abbina, FERMO

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
FOTO = os.environ.get('IMC_FOTO', '')
err, js = [], []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
APRI = """async quale => {
  const l = ' con una descrizione distesa su più righe, per vedere come va a capo', c = { lv: 'Applicativo', e: ['Primo passo.', 'Secondo passo.'], cit: [{ t: 'Frase del libro citata parola per parola.', f: 'Manuale, p. 42' }] };
  const cp = [['Cuore', 'Pompa'], ['Rene', 'Filtra'], ['Polmone', 'Scambia gas'], ['Fegato', 'Metabolizza']];
  const Q = { seq: { t: 'sequenza', q: 'Metti in ordine le fasi della mitosi.', sequenzaOk: ['Profase', 'Metafase', 'Anafase', 'Telofase'] },
    seqlunga: { t: 'sequenza', q: 'Metti in ordine gli eventi.', sequenzaOk: ['Uno', 'Due', 'Tre', 'Quattro', 'Cinque', 'Sei', 'Sette'].map(x => x + l) },
    abb: { t: 'abbinamento', q: 'Abbina organo e funzione.', coppieOk: cp },
    abblunga: { t: 'abbinamento', q: 'Abbina ogni voce alla sua descrizione.', coppieOk: ['Uno', 'Due', 'Tre', 'Quattro', 'Cinque', 'Sei'].map(x => [x + ' termine composto', x + l]) },
    abbdoppi: { t: 'abbinamento', q: 'Abbina ogni opera al secolo.', coppieOk: [['Commedia', 'Trecento'], ['Decameron', 'Trecento'], ['Furioso', 'Cinquecento']] } };
  const t = trovaScheda('C-3.1.1-1'), due = { t: 'mcq', q: 'Seconda domanda?', o: ['Prima', 'Seconda', 'Terza', 'Quarta'] };
  await QuizApp.apri(t.pk, t.m, t.micro, t.s, () => [{ id: 'ti-1', sk: t.s.id, ...c, ...Q[quale], show: (Q[quale].sequenzaOk || Q[quale].coppieOk.map(x => x.join(' → '))).join(Q[quale].coppieOk ? '; ' : ' → ') }, { id: 'ti-2', sk: t.s.id, ...c, ...due }], { occh: 'Quiz cumulativo · 2 domande', titolo: 'Tutte le materie' }); }"""
# contrasto (WCAG) di ogni testo di un gruppo con il primo fondo pieno che ha dietro; larghezza oltre lo schermo
MIS = """s => { const cv = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
  const rgb = c => { cv.clearRect(0, 0, 1, 1); cv.fillStyle = c; cv.fillRect(0, 0, 1, 1); return [...cv.getImageData(0, 0, 1, 1).data]; };
  const lum = c => { const v = c.slice(0, 3).map(x => (x /= 255) <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4); return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]; };
  const fondo = e => { for (; e; e = e.parentElement) { const c = rgb(getComputedStyle(e).backgroundColor); if (c[3] > 250) return c; } return [255, 255, 255, 255]; };
  const c = document.querySelector('.visore-corpo');
  return { sw: Math.max(c.scrollWidth - c.clientWidth, document.documentElement.scrollWidth - innerWidth),
    contrasti: [...document.querySelectorAll(s)].map(e => { const a = lum(rgb(getComputedStyle(e).color)), b = lum(fondo(e)); return +((Math.max(a, b) + .05) / (Math.min(a, b) + .05)).toFixed(2); }) }; }"""

def apri(b, w, h, tema, quale):
    ctx = b.new_context(viewport={'width': w, 'height': h}, color_scheme=tema, service_workers='block', locale='it-IT', device_scale_factor=2 if FOTO else 1)
    pg = ctx.new_page(); pg.set_default_timeout(15000); pg.on('pageerror', lambda e: js.append(str(e)))
    for host in ['api.groq.com', 'generativelanguage.googleapis.com', 'api.xkiro.com', 'api.cohere.com', 'router.requesty.ai']:
        pg.route('https://' + host + '/**', lambda route: route.abort())
    pg.add_init_script("try { localStorage.setItem('imc-quiz-modo', 'neuro'); } catch (e) {}")
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    attendi_async(pg, "async () => { await Banca.carica(3); return !!trovaScheda('C-3.1.1-1'); }", timeout=15000)
    pg.evaluate(APRI, quale); pg.wait_for_selector('.qz-cert [data-cert]')
    pg.wait_for_function("() => [...document.styleSheets].some(s => /quiz-sessione/.test(s.href || ''))"); pg.wait_for_function(FERMO)
    return ctx, pg
def foto(pg, n):
    if FOTO:
        pg.evaluate("() => { document.querySelectorAll('#avvisi .avviso').forEach(e => e.remove()); document.querySelector('.qz-carta')?.scrollIntoView(); }"); pg.wait_for_function(FERMO)
        pg.screenshot(path=os.path.join(FOTO, 'quiz-tipi-' + n + '.png'))
MISURE = [(360, 780, 'light'), (360, 780, 'dark'), (844, 390, 'light'), (1024, 768, 'light')]

def sequenza(b):
    for w, h, tema in MISURE:
        for quale in ('seq', 'seqlunga'):
            n = f'{w}×{h} {tema} {quale}'; ctx, pg = apri(b, w, h, tema, quale)
            larg = pg.evaluate("() => [...document.querySelectorAll('[data-seq] > span')].map(e => e.offsetWidth / e.closest('.qz-opz').offsetWidth)")
            ok(min(larg) > .9, f'S1 {n}: le voci usano la larghezza ({min(larg):.2f})')
            pg.locator('.qz-cert [data-cert]').nth(1).click(); pg.locator('[data-seq]').first.click(); foto(pg, f'{quale}-{w}-{tema}-1')
            # ordine con almeno un errore e almeno un giusto: prima la prima voce, poi le altre dall'ultima
            pg.locator('[data-az=seqreset]').click()
            tot = pg.locator('[data-seq]').count()
            for i in [0] + list(range(tot - 1, 0, -1)): pg.locator(f'[data-seq="{i}"]').click()
            pg.wait_for_selector('.qz-verdetto'); pg.wait_for_function(FERMO); foto(pg, f'{quale}-{w}-{tema}-2')
            r = pg.evaluate("""() => [...document.querySelectorAll('.qz-seq li')].map(e => { const s = e.querySelector('svg'), q = s?.getBoundingClientRect(), g = document.createRange(); g.setStart(e, 0); g.setEnd(e, 1); const t = g.getBoundingClientRect();
              return { ok: e.classList.contains('ok'), segno: s?.querySelector('path').getAttribute('d') || '', parola: e.querySelector('.solo-lettori')?.textContent || '', libero: !!q && t.right <= q.left + .5 }; })""")
            ok(len(r) == tot and {x['segno'] for x in r if x['ok']} != {x['segno'] for x in r if not x['ok']} and all(x['segno'] and x['parola'] == ('Giusto.' if x['ok'] else 'Sbagliato.') for x in r) and any(x['ok'] for x in r) and any(not x['ok'] for x in r),
               f'S2 {n}: ogni riga ha segno e parola del suo esito ({[(x["ok"], x["parola"]) for x in r][:3]})')
            m = pg.evaluate(MIS, '.qz-seq li, .qz-seq li .tenue')
            ok(m['sw'] <= 0 and all(x['libero'] for x in r), f"S3 {n}: niente scorrimento laterale, testo libero dal segno (laterale {m['sw']})")
            ok(min(m['contrasti']) >= 4.5, f"S3 {n}: contrasto minimo {min(m['contrasti'])}")
            ctx.close()

# capi dei rami a confronto con i bordi delle caselle (scarto massimo in px); segni e loro distanza minima
RAMI = """() => { const f = document.querySelector('.qz-abb'), o = f.getBoundingClientRect(), r = e => { const q = e.getBoundingClientRect(); return { x: q.left - o.left, y: q.top - o.top, r: q.right - o.left, m: (q.top + q.bottom) / 2 - o.top }; };
  const S = [...f.querySelectorAll('[data-abb^=s]')], D = [...f.querySelectorAll('[data-abb^=d]')], sg = S.map(e => e.querySelector('svg')).filter(Boolean).map(e => e.getBoundingClientRect());
  const vic = (l, y, x, k) => Math.min(...l.map(e => { const q = r(e); return Math.abs(q[k] - x) + Math.abs(q.m - y); }));
  return { scarti: [...f.querySelectorAll('.qz-rami path')].map(p => { const n = p.getAttribute('d').match(/-?[\\d.]+/g).map(Number); return Math.max(vic(S, n[1], n[0], 'r'), vic(D, n[7], n[6], 'x')); }),
    tratti: [...f.querySelectorAll('.qz-rami path')].map(p => [p.classList.contains('ok') ? 'ok' : p.classList.contains('ko') ? 'ko' : '', getComputedStyle(p).strokeDasharray]),
    alti: Math.min(...[...S, ...D].map(e => e.offsetHeight)), segni: Math.min(99, ...sg.flatMap((a, i) => sg.slice(i + 1).map(b => Math.abs(a.top - b.top)))), nomi: S.map(e => e.getAttribute('aria-label') || e.textContent) }; }"""
STATO = "() => Stato.tutti('quizsessione').sort((a, b) => b.updatedAt - a.updatedAt)[0].stato.P[0]"
def abbinamento(b):
    for w, h, tema in MISURE:
        for quale in ('abb', 'abblunga'):
            n = f'{w}×{h} {tema} {quale}'; ctx, pg = apri(b, w, h, tema, quale); tot = pg.locator('[data-abb^=s]').count()
            r = pg.evaluate(RAMI); m = pg.evaluate(MIS, '.qz-nodo, .qz-abb .tenue')
            ok(tot in (4, 6) and pg.locator('.qz-abb select').count() == 0 and r['alti'] >= 44 and m['sw'] <= 0, f"A1 {n}: {tot} voci, casella più bassa {r['alti']} px, laterale {m['sw']}")
            ok(pg.locator('.qz-abb .btn').is_disabled() and not r['scarti'], f'A3 {n}: Verifica spento, nessun ramo')
            testi = pg.evaluate("() => [...document.querySelectorAll('[data-abb^=s]')].map((_, k) => document.querySelector(`[data-abb=d${k}]`).textContent)")
            pg.locator('.qz-cert [data-cert]').nth(1).click()
            # due scambiate, le altre giuste: metà strada, foto, poi tutte
            dest = [1, 0] + list(range(2, tot))
            for k in range(tot - 1): abbina(pg, k, testi[dest[k]])
            r = pg.evaluate(RAMI); ok(len(r['scarti']) == tot - 1 and max(r['scarti']) <= 1.5 and 'collegato a ' + testi[1] in r['nomi'][0], f"A2 {n}: {len(r['scarti'])} rami, capi a {max(r['scarti'] or [99]):.1f} px dai bordi; «{r['nomi'][0]}»")
            ok(pg.locator('.qz-abb .btn').is_disabled(), f'A3 {n}: Verifica spento con {tot - 1} su {tot}'); foto(pg, f'{quale}-{w}-{tema}-1')
            abbina(pg, tot - 1, testi[dest[-1]]); ok(pg.locator('.qz-abb .btn').is_enabled(), f'A3 {n}: Verifica attivo con tutte')
            pg.locator('.qz-abb .btn').click(); pg.wait_for_selector('.qz-verdetto.ko'); pg.wait_for_function(FERMO)
            r = pg.evaluate(RAMI); m = pg.evaluate(MIS, '.qz-nodo, .qz-nodo .tenue, .qz-nodo svg'); foto(pg, f'{quale}-{w}-{tema}-2')
            ok([t[0] for t in r['tratti']] == ['ko', 'ko'] + ['ok'] * (tot - 2) and all((t[1] == 'none') == (t[0] == 'ok') for t in r['tratti']), f"A7 {n}: rami {r['tratti'][1:3]}")
            ok(max(r['scarti']) <= 13.5 and r['segni'] >= 24 and m['sw'] <= 0 and min(m['contrasti']) >= 4.5, f"A7 {n}: rami dal segno ({max(r['scarti']):.1f} px), segni distanti {r['segni']:.0f} px, contrasto {min(m['contrasti'])}")
            vc = pg.evaluate("() => [...document.querySelectorAll('[data-abb^=s] .tenue')].map(e => e.textContent)")
            ok(vc == ['Va con «%s»' % testi[0], 'Va con «%s»' % testi[1]], f'A7 {n}: la destinazione giusta è scritta sulle 2 voci sbagliate')
            if (w, tema, quale) == (360, 'light', 'abb'):
                ok(pg.evaluate(STATO)['picked'] == '["Filtra","Pompa","Scambia gas","Metabolizza"]', 'A8: picked nel formato di sempre (%s)' % pg.evaluate(STATO)['picked'])
            if quale == 'abb' and w == 844:
                pg.set_viewport_size({'width': 390, 'height': 844}); pg.evaluate('() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))'); pg.wait_for_function(FERMO); r = pg.evaluate(RAMI)   # la carta entra scorrendo dopo la rotazione: si misura da ferma
                ok(max(r['scarti']) <= 13.5 and len(r['scarti']) == tot, f"A9: ruotato, rami ai bordi ({max(r['scarti']):.1f} px)")
            ctx.close()
    # gesti, tastiera, testi uguali, ripresa e risposte di prima
    ctx, pg = apri(b, 360, 780, 'light', 'abbdoppi'); v = lambda c: pg.locator(f'[data-abb="{c}"]'); rami = lambda: pg.locator('.qz-rami path').count()
    v('s0').click(); v('d1').click(); y = pg.evaluate("() => +document.querySelector('.qz-rami path').getAttribute('d').match(/[\\d.]+$/)[0]")
    e = v('d1').evaluate('e => e.offsetTop + e.offsetHeight / 2'); ok(abs(y - e) < 1, f'A4 testi uguali: il ramo va alla casella toccata, non alla gemella ({y} e {e})')
    v('d1').click(); ok(rami() == 0 and v('s0').get_attribute('aria-label') == 'Commedia, da collegare', 'A3: ritoccare la casella collegata scioglie il legame')
    v('s0').click(); ok(rami() == 1, 'A3: sciolta, la casella resta scelta e si ricollega con un tocco solo')
    v('s2').click(); v('d1').click(); ok(rami() == 1 and 'collegato a Trecento' in v('s2').get_attribute('aria-label') and 'da collegare' in v('s0').get_attribute('aria-label'), 'A4: una casella già presa sposta il legame')
    v('s2').click(); v('d2').click(); v('s0').focus(); pg.keyboard.press('Enter'); a = pg.evaluate("() => document.activeElement.dataset.abb"); v('d1').focus(); pg.keyboard.press('Enter')
    ok(a == 's0' and pg.evaluate("() => document.activeElement.dataset.abb") == 'd1' and rami() == 2, 'A5: da tastiera si collega e il fuoco resta sulla casella')
    pg.evaluate('Stato.scritto()'); pg.locator('.visore-testa button', has_text='Chiudi').click(); pg.reload(); pg.wait_for_selector('.tabbar')
    pg.evaluate("async () => { const r = Stato.tutti('quizsessione')[0]; await caricaChunk('quiz-sessione.js', () => typeof SessioneQuiz !== 'undefined'); await SessioneQuiz.riprendi(r.id); }"); pg.wait_for_selector('.qz-abb')
    ok(rami() == 2 and v('s0').get_attribute('aria-label') == 'Commedia, collegato a Trecento' and v('s1').get_attribute('aria-label') == 'Decameron, da collegare', 'A6: ripreso a metà, i 2 legami ci sono ancora')
    v('s1').click(); v('d0').click(); pg.locator('.qz-cert [data-cert]').nth(1).click(); ok(rami() == 3, 'A6: dichiarare la certezza non toglie i legami')
    pg.locator('.qz-abb .btn').click(); pg.wait_for_selector('.qz-verdetto'); ok(pg.locator('.qz-verdetto.ok').count() == 1 and pg.locator('.qz-rami .ok').count() == 3, 'A4: testi uguali incrociati, risposta giusta')
    # risposta salvata prima del 22/12: solo `picked`, con la stessa destinazione scelta due volte (il menu a tendina lo permetteva)
    pg.evaluate('Stato.scritto()'); pg.locator('.visore-testa button', has_text='Chiudi').click()
    pg.evaluate("""async () => { const r = JSON.parse(JSON.stringify(Stato.tutti('quizsessione')[0])), x = r.stato.P[0]; delete x.legami; x.picked = '["Cinquecento","Trecento","Cinquecento"]'; x.ok = false; r.stato.cur = 0; r.stato.finito = false; Stato.salva(r, true); await SessioneQuiz.riprendi(r.id); }"""); pg.wait_for_selector('.qz-abb')
    ok(pg.locator('.qz-rami path').count() == 3 and pg.locator('.qz-rami .ko').count() == 1 and 'Va con «Trecento»' in v('s0').inner_text(), 'A8: una risposta di prima si rilegge con i suoi 3 rami, 1 sbagliato')
    ctx.close()

with sync_playwright() as p:
    b = p.chromium.launch()
    sequenza(b); abbinamento(b)
    ok(not js, 'zero errori JS (%s)' % js[:3])
print('TUTTO OK' if not err else '%d FALLITI: %s' % (len(err), err)); srv.shutdown(); sys.exit(1 if err else 0)
