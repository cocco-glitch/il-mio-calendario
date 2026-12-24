"""
Wind al leggio mentre legge la lezione (22/12/2026, ok dell'utente: idea A, livello «Viva», leggio.js ≤ 3 KB, respiro e giro oltre i 300 ms
solo mentre la voce parla). Chromium su dist-artefatto/; Claude (sample, tts) e il libro sono simulati: la voce vera la prova l'utente.
- A: a 360×780, 390×844, 1024×768 e 780×360 Wind è nella barra della voce, non copre testo, tasti o figure; niente scorrimento laterale;
     i tasti della barra sono interi (testo non tagliato) e dentro la barra; il testo non parte più in basso di prima.
- B: un solo Wind, sempre lo stesso elemento; dal 23/12 (disegno confermato dall'utente) sta nella barra fissa in cima anche alle domande e a voce spenta.
- C: i 7 gesti partono dal loro evento: paragrafo, chiave (corsivo o nome del concetto), figura, fine, domanda, giusta, sbagliata.
- D: bocca e respiro solo mentre la voce parla: in pausa e a voce spenta nessuna animazione in corso; ogni gesto entra in ≤ 300 ms.
- E: «riduci movimento»: Wind è al leggio, nessuna animazione, la lezione si legge lo stesso.
- F: la faccia è vuota (fill none) in chiaro e in scuro, al leggio e in volo.
- H (23/12): leggio e libro sono fermi davanti a Wind; gli occhi scorrono le righe solo mentre la voce legge, in pausa e con l'interruttore spento no; il viso guarda il libro.
- G: il fuoco resta su Wind quando si sposta; nella barra non si trascina; un tocco porta al campo «Chiedi a Wind», la chat resta tenendo premuto.
"""
import json, os, re, subprocess, sys
from playwright.sync_api import sync_playwright
from comune import servi
RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.environ.get('IMC_LEGGIO_DIST')   # una build fatta altrove (per la prova rossa su main)
if not DIST:
    subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True); DIST = os.path.join(RAD, 'dist-artefatto')
srv, base = servi(DIST)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
ns = {'json': json}; exec(re.search(r"^BIO = .*?(?=^aspetta = )", open(os.path.join(RAD, 'test', 'lezione_rispiega_voce.py')).read(), re.S | re.M).group(0), ns)
VECCHIO = "t = 'Il potenziale a riposo nasce dai gradienti degli ioni [p. 1].\\n\\nI canali del potassio lo rendono negativo [p. 2].'"
TESTO = ('A riposo il *gradiente degli ioni* tiene negativo l’interno del neurone rispetto al liquido che lo circonda [p. 1].\n\n'
         'La Figura 5.1 mostra come gli ioni si distribuiscono ai due lati della membrana [p. 2].\n\n'
         'Così nasce il potenziale di membrana, che la cellula mantiene spendendo energia [p. 2].')
assert VECCHIO in ns['SAMPLE']
SAMPLE = ns['SAMPLE'].replace(VECCHIO, 't = ' + json.dumps(TESTO))
BIO = [ns['BIO'][0], ns['BIO'][1] + '\nFigura 5.1. Distribuzione degli ioni ai due lati della membrana.\n', ns['BIO'][2]]
# registro dei movimenti dei pezzi di Wind: [parte, durata, entrata in ms, infinita]
SPIA = """window.__mossi = []; { const a = Element.prototype.animate; Element.prototype.animate = function (k, o) {
  if (this.closest?.('.masc-tasto')) { const d = typeof o === 'number' ? o : o.duration; __mossi.push([this.getAttribute('class'), d, k.offset ? k.offset[1] * d : d, (o || {}).iterations === Infinity, JSON.stringify(k.transform || '')]); }
  return a.call(this, k, o); }; }"""
COPERTI = """() => { const w = document.querySelector('dialog[open] .masc-tasto'), q = w.getBoundingClientRect(), C = document.querySelector('dialog[open] .visore-corpo').getBoundingClientRect();
  const barra = document.querySelector('.lz-voce'), tocca = r => q.left < r.right - 1 && q.right > r.left + 1 && q.top < Math.min(r.bottom, C.bottom) - 1 && q.bottom > Math.max(r.top, C.top) + 1;
  if (w.parentElement === barra) return [...barra.children].filter(e => e !== w && tocca(e.getBoundingClientRect())).map(e => e.className);
  return [...document.querySelectorAll('.lz :is(button,a,input,textarea,img)')].filter(e => tocca(e.getBoundingClientRect())).map(e => e.textContent.trim().slice(0, 24)); }"""
BARRA = """() => { const b = document.querySelector('.lz-voce').getBoundingClientRect(); return [...document.querySelectorAll('.lz-voce > :not(.masc-tasto, .lz-riga), .lz-riga > *')].filter(e => { const r = e.getBoundingClientRect();
  return r.left < b.left - .5 || r.right > b.right + .5 || r.bottom > b.bottom + .5 || e.scrollWidth > e.clientWidth + 1; }).map(e => e.textContent || e.className); }"""
CORRE = """() => document.querySelector('dialog[open] .masc-tasto').getAnimations({ subtree: true }).filter(a => a.playState === 'running').length"""
AL = "() => !!document.querySelector('.lz-voce > .masc-tasto .lg')"
# dove partiva il testo prima (main 345cc0d7, misurato il 22/12) con la stessa lezione
PRIMA = {(360, 780): 289, (390, 844): 289, (1024, 768): 296, (780, 360): 292}
CAMPO = 48   # 23/12: in verticale la barra ha una riga in più, il campo «Chiedi a Wind» (44 px e 4 di spazio)

def apri(b, w, h, **k):
    ctx = b.new_context(viewport={'width': w, 'height': h}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', **k)
    for s in (SAMPLE, ns['TTS'], SPIA, "try { localStorage.setItem('imc-mascotte', '1'); } catch (e) {}"): ctx.add_init_script(s)
    pg = ctx.new_page(); pg.errori = []; pg.on('pageerror', lambda e: pg.errori.append(str(e))); pg.set_default_timeout(10000)
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate(ns['LIBRO'], ['lz-bio', 'Fisiologia', 'Fisiologia', BIO])
    pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')")
    pg.evaluate("() => { localStorage.setItem('imc-ascolta', '1'); Lezione.apri('lz-bio', [1, 2, 3], { titolo: 'Membrana', concetti: ['potenziale di membrana', 'pompa sodio potassio'] }); }")
    pg.wait_for_selector('.lz-dom .lz-q'); pg.wait_for_selector('.lz-voce'); pg.wait_for_selector('.lz-testo > .lz-fig'); pg.evaluate("() => __accendi()")
    pg.wait_for_function("() => __s.letture.length === 1"); return ctx, pg

def aspetta(pg, js, m, arg=None, ms=6000):
    try: pg.wait_for_function(js, arg=arg, timeout=ms); esito = True
    except Exception as e: esito = False; print('      ', str(e)[:90])
    ok(esito, m)
def mosso(pg, da, parte, dentro=''):
    return pg.wait_for_function("([d, p, t]) => __mossi.slice(d).some(m => m[0].includes(p) && m[4].includes(t))", arg=[da, parte, dentro], timeout=9000)
def gesto(pg, nome, da, *prove):
    try:
        for p in prove: mosso(pg, da, *p)
        partito = True
    except Exception as e: partito = False; print('      ', str(e)[:60], pg.evaluate("d => __mossi.slice(d)", da))
    ok(partito, 'C gesto «%s»' % nome)
quanti = lambda pg: pg.evaluate("() => __mossi.length")
passo = lambda pg: pg.evaluate("() => __passo()")

with sync_playwright() as pw:
    b = pw.chromium.launch()
    for (w, h) in PRIMA:
        ctx, pg = apri(b, w, h, color_scheme='dark' if w in (390, 1024) else 'light'); n = f'{w}x{h}'
        aspetta(pg, AL, f'A {n}: Wind è al leggio')
        if not pg.evaluate(AL): ctx.close(); continue
        passo(pg); pg.wait_for_function("() => !!document.querySelector('.lz-testo p.ora')")
        pg.wait_for_function("() => !document.querySelector('.masc-tasto').getAnimations().length")
        ok(pg.evaluate(COPERTI) == [], f'A {n}: nulla sotto Wind ({pg.evaluate(COPERTI)})')
        ok(pg.evaluate(BARRA) == [], f'A {n}: comandi interi e dentro la barra ({pg.evaluate(BARRA)})')
        pg.evaluate("() => { document.querySelector('.lz-voce [data-az=pausa]').click(); }")
        ok(pg.evaluate(BARRA) == [], f'A {n}: anche con «Riprendi» ({pg.evaluate(BARRA)})')
        y = pg.evaluate("() => Math.round(document.querySelector('.lz > .lz-testo').getBoundingClientRect().top)")
        ok(y <= PRIMA[(w, h)] + (CAMPO if h > w else 0), f'A {n}: il testo parte a {y} px (prima {PRIMA[(w, h)]}, col campo +{CAMPO if h > w else 0})')
        ok(pg.evaluate("() => { const c = document.querySelector('dialog[open] .visore-corpo'); return c.scrollWidth <= c.clientWidth; }"), f'A {n}: niente scorrimento laterale')
        ok(pg.evaluate("() => [...document.querySelectorAll('dialog[open] .m-a')].every(e => getComputedStyle(e).fill === 'none')"), f'F {n}: faccia vuota')
        ok(not pg.errori, f'A {n}: 0 errori di pagina {pg.errori[:2]}'); ctx.close()

    # gesti e voce, telefono in verticale
    ctx, pg = apri(b, 360, 780); aspetta(pg, AL, 'C Wind al leggio')
    if pg.evaluate(AL):
        pg.evaluate("() => { window.__w = document.querySelector('.masc-tasto'); }")
        k = quanti(pg); passo(pg); gesto(pg, 'paragrafo', k, ('lg-corpo', '-2.2px')); gesto(pg, 'parola chiave (corsivo)', k, ('lg-stella', '1.17'), ('lg-corpo', '2.3px'))
        f = pg.evaluate("() => { const r = [...CSS.highlights.get('lz-detto')][0].toString(); return r; }")
        ok('gradiente' in f and len(f) < len(TESTO.split('\n')[0]), 'C il cenno arriva con l’evidenziatore sul corsivo («%s»)' % f)
        aspetta(pg, "() => new Set(window.__b = [...(window.__b || []), document.querySelector('.lg').dataset.b]).size >= 3", 'D la bocca cambia forma mentre parla')
        ok(pg.evaluate(CORRE) >= 1, 'D respiro in corso mentre parla')
        # 22/12 («l'artefatto lagga»): la barra dei paragrafi aveva una transizione di 180 ms riavviata ogni 120 ms, cioè un'animazione senza fine (21% → 15% di processore a 4×)
        aspetta(pg, "() => { const e = document.querySelector('.lz-traccia .ora i'), x = new DOMMatrix(getComputedStyle(e).transform).a; return x > .05 && x < 1; }", 'D il tratto del paragrafo avanza con la voce')
        ok(pg.evaluate("() => document.querySelector('.lz-traccia .ora i').getAnimations().length === 0 && getComputedStyle(document.querySelector('.lz-traccia .ora i')).transitionDuration === '0s'"), 'D e senza animazioni continue sulla barra')
        OCCHI = "() => document.querySelector('.lgo').getAnimations().filter(a => a.playState === 'running' && a.effect.getTiming().iterations === Infinity).length"
        ok(pg.evaluate(OCCHI) == 1 and pg.evaluate("() => { const l = document.querySelector('.lg > .lg-libro'); return !!l && !l.getAnimations({ subtree: true }).length; }"), 'H mentre legge: gli occhi scorrono, leggio e libro fermi')
        aspetta(pg, "() => document.querySelector('.lg').dataset.f === 'parla' && getComputedStyle(document.querySelector('.lg-occhi')).opacity === '1'", 'H occhi aperti (finito il cenno alla parola chiave, che sorride)')
        # CI 51439072539: a fine riga e nei gesti il livello degli occhi allargava il tasto di 2 px. Fermati i movimenti in ogni punto, così non dipende dall'attimo
        largo = pg.evaluate("""() => { const t = document.querySelector('.masc-tasto'), o = document.querySelector('.lgo'), g = new Animation(new KeyframeEffect(o, { transform: ['none', 'rotate(9deg)'] }, { duration: 1500, composite: 'add' })); g.play();   // non o.animate(): lo conta la spia dei gesti
          const a = o.getAnimations(), prima = a.map(x => x.currentTime); let m = 0; a.forEach(x => x.pause()); for (let ms = 0; ms < 1500; ms += 50) { a.forEach(x => { x.currentTime = ms; }); m = Math.max(m, t.scrollWidth - t.clientWidth, t.scrollHeight - t.clientHeight); }
          g.cancel(); a.forEach((x, k) => { if (x !== g) { x.currentTime = prima[k]; x.play(); } }); return m; }""")
        ok(largo == 0, 'H gli occhi in movimento non allargano il tasto di Wind (%s px)' % largo)
        pg.locator('.lz-voce [data-az=pausa]').click(); k = quanti(pg)
        aspetta(pg, '() => (' + CORRE + ')() === 0 && document.querySelector(".lg").dataset.b === undefined', 'D in pausa Wind è fermo, bocca chiusa', ms=900)
        ok(quanti(pg) == k, 'D in pausa nessun movimento nuovo')
        # 23/12: in pausa arrivano due aspetti da un altro dispositivo: il secondo ridisegna il corpo, e alla ripresa respira quello nuovo
        ARRIVA = "x => { window.__vecchio = document.querySelector('.lg-corpo'); Stato.unisci([{ ...structuredClone(imp()), updatedAt: Date.now() + x[0], aspettoWind: { testa: x[1] } }]); }"
        pg.evaluate(ARRIVA, [60000, 'Laurea']); aspetta(pg, "() => !!document.querySelector('.lg .wa')", 'L aspetto arrivato in lezione: Wind al leggio si veste')
        pg.evaluate(ARRIVA, [120000, 'Stella']); aspetta(pg, "() => !__vecchio.isConnected", 'L un secondo aspetto lo ridisegna')
        pg.locator('.lz-voce [data-az=pausa]').click(); aspetta(pg, '() => (' + CORRE + ')() > 0', 'D «Riprendi»: torna a respirare')
        aspetta(pg, "() => document.querySelector('.lg-corpo').getAnimations().some(a => a.playState === 'running')", 'L e respira il disegno nuovo, non quello tolto')
        k = quanti(pg); passo(pg); gesto(pg, 'figura', k, ('lg-dx', '42deg'))
        k = quanti(pg); passo(pg); gesto(pg, 'parola chiave (nome del concetto)', k, ('lg-stella', '1.17'))
        ok(pg.evaluate("() => getComputedStyle(document.querySelector('.lz-voce')).position") == 'sticky', 'B mentre legge la barra resta fissa')
        pg.evaluate("() => { document.querySelector('dialog[open] .visore-corpo').scrollTop = 260; document.querySelector('.lz-testo .linguetta').focus(); }")
        aspetta(pg, "() => document.activeElement.getBoundingClientRect().top >= document.querySelector('.lz-voce').getBoundingClientRect().bottom", 'G il fuoco non finisce sotto la barra fissa', ms=2000)
        k = quanti(pg); passo(pg); gesto(pg, 'fine', k, ('lg-giro', '1turn')); gesto(pg, 'domanda', k, ('lg-corpo', 'rotate(9deg)'))
        aspetta(pg, '() => (' + CORRE + ')() === 0', 'D a voce finita Wind è fermo', ms=2500)
        pg.locator('.masc-tasto').focus()
        pg.locator('.lz-dom .qz-opz').first.scroll_into_view_if_needed(); pg.evaluate("() => { const c = document.querySelector('dialog[open] .visore-corpo'); c.scrollTop = c.scrollHeight; }")
        aspetta(pg, "() => { const r = __w.getBoundingClientRect(), c = document.querySelector('dialog[open] .visore-corpo').getBoundingClientRect(); return __w.closest('.lz-bar') && r.top >= c.top && r.bottom <= c.top + 200; }", 'B alle domande Wind resta nella barra, in cima e in vista')
        aspetta(pg, '() => !__w.getAnimations().length && !(' + COPERTI + ')().length', 'B e non copre comandi')
        ok(pg.evaluate("() => document.querySelectorAll('.masc-tasto').length === 1 && document.querySelector('.masc-tasto') === __w"), 'B un solo Wind, sempre lo stesso')
        ok(pg.evaluate("() => document.activeElement === __w"), 'G il fuoco resta su Wind')
        k = quanti(pg); pg.locator('.lz-q .qz-opz-b', has_text='Dalla concentrazione').click(); gesto(pg, 'giusta', k, ('lg-stella', '1.2'), ('lg-sx', '-9px'))
        pg.evaluate("() => { document.querySelector('dialog[open] .visore-corpo').scrollTop = 0; }"); aspetta(pg, AL, 'B tornando su è ancora al leggio')
        pg.wait_for_function("() => !__w.getAnimations().length")
        q = pg.locator('.masc-tasto').bounding_box(); x, y = q['x'] + 36, q['y'] + 38
        pg.mouse.move(x, y); pg.mouse.down(); pg.mouse.move(x + 90, y + 200, steps=4); pg.mouse.up()
        pg.wait_for_function("() => __w.getBoundingClientRect().width === 72")   # la pressione (button:active) torna a riposo
        q2, ls = pg.locator('.masc-tasto').bounding_box(), pg.evaluate("() => localStorage.getItem('imc-wind-lettore')")
        ok(q2 == q and ls is None, 'G al leggio non si trascina (%s → %s, %s)' % (q, q2, ls))   # se aprisse la chat, il foglio coprirebbe il 🔊 toccato qui sotto
        lenti = pg.evaluate("() => __mossi.filter(m => !m[3] && m[2] > 300).map(m => [m[0], m[1]])")
        ok(all(x[0] == 'lg-giro' for x in lenti), 'D ogni gesto entra in ≤ 300 ms, tranne il giro mentre la voce parla (%s)' % lenti)
        pg.locator('[data-az=ascolta]').first.click()
        aspetta(pg, "() => __w.parentElement.matches('.lz-bar') && !document.querySelector('.lg') && !document.querySelector('.lz-voce')", 'B voce spenta: niente leggio, Wind resta nella barra')
        aspetta(pg, '() => (' + CORRE + ')() === 0', 'D voce spenta: fermo')
        pg.locator('[data-az=ascolta]').first.click(); aspetta(pg, AL, 'B riaccesa, torna al leggio')
        pg.wait_for_function("() => !__w.getAnimations().length"); pg.locator('.masc-tasto').click(); aspetta(pg, "() => document.activeElement.matches('.lz-chiedi input') && !document.querySelector('.masc-chat')", 'G tocco = il campo «Chiedi a Wind»')
        pg.locator('.masc-tasto').dispatch_event('contextmenu'); pg.wait_for_function("() => performance.now() - lungoAppena >= 500"); pg.locator('.lungo-menu .lungo-voce', has_text='Scrivi').click(); aspetta(pg, "() => !!document.querySelector('.masc-chat')", 'G tenuto premuto, «Scrivi» apre la chat')
        ok(not pg.errori, 'C 0 errori di pagina %s' % pg.errori[:2])
    ctx.close()
    ctx, pg = apri(b, 360, 780); aspetta(pg, AL, 'H occhi spenti: Wind al leggio')
    pg.evaluate("() => { localStorage.setItem('imc-wind-occhi', '0'); document.querySelector('.lz-voce [data-az=pausa]').click(); document.querySelector('.lz-voce [data-az=pausa]').click(); }"); passo(pg)
    aspetta(pg, "() => document.querySelector('.lg').dataset.f === 'parla'", 'H occhi spenti: legge lo stesso, a occhi aperti'); ok(pg.evaluate(OCCHI) == 0, 'H occhi spenti: gli occhi non scorrono'); ctx.close()
    # risposta sbagliata, e movimento ridotto
    ctx, pg = apri(b, 1024, 768); aspetta(pg, AL, 'C 1024: Wind al leggio')
    if pg.evaluate(AL):
        k = quanti(pg); pg.locator('.lz-q .qz-opz-b', has_text='Dal colore').click(); gesto(pg, 'sbagliata', k, ('lg-corpo', 'rotate(-7deg)'))
    ctx.close()
    ctx, pg = apri(b, 360, 780, reduced_motion='reduce'); aspetta(pg, AL, 'E riduci movimento: Wind al leggio')
    if pg.evaluate(AL):
        for inizio in ('A riposo', 'La Figura', 'Così nasce'):
            passo(pg); pg.wait_for_function("t => { const p = document.querySelector('.lz-testo p.ora'), r = CSS.highlights.get('lz-detto'); return p && p.textContent.startsWith(t) && r && p.contains([...r][0].startContainer); }", arg=inizio)
        ok(quanti(pg) == 0 and pg.evaluate(CORRE) == 0, 'E riduci movimento: nessuna animazione (%s)' % pg.evaluate("() => __mossi"))
        ok(pg.evaluate("() => document.querySelector('.lz-testo p.ora').textContent.startsWith('Così nasce')"), 'E e la lezione si legge lo stesso')
    ctx.close(); b.close()
srv.shutdown()
print('TUTTO OK' if not err else f'{len(err)} FALLITI')
sys.exit(1 if err else 0)
