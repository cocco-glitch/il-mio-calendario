"""23/12/2026 (voce dell'utente, disegno confermato): «Chiedi a Wind» nella lezione. Wind sta in una barra in cima, con il campo; la risposta va in un riquadro a parte.
Build vera dell'artefatto in Chromium. Simulati al confine: `sample` (nessuna AI vera), `tts` del visore, il testo del PDF già in memoria locale.
- A voce spenta: una riga (Wind, campo, tasto audio), un solo Wind e non sopra il testo; B con la voce: barra dei comandi e campo insieme, la voce si ferma quando chiedi e
  riprende dallo stesso paragrafo; C la risposta: domanda, testo, linguetta che apre il libro, la lezione non cambia, si torna dov'eri;
- D Annulla: niente risposta in ritardo, lo dice, e la domanda dopo parte solo quando la prima è finita (mai due insieme); E errore: «Prova di nuovo» rifà la stessa domanda;
- N si torna dov'eri anche se scorri col campo già attivo o a domanda cominciata, con la rotella e col dito;
- F cambiando concetto la risposta va via; G Wind: un tocco porta al campo, tenendo premuto restano le scorciatoie; H iPad in orizzontale: barra, testo e risposta in tre colonne;
- I nessun controllo tagliato né scorrimento laterale a 360, 390, 402, 412, 430 px, anche con testo 1,25; M «Negli appunti» e «Flashcard»: un appunto solo per lezione, un mazzo solo (quello dell'unità se la lezione è del piano), mai da un indizio o da un «manca»; L senza chiave il campo c'è e dà un passaggio del libro, zero chiamate.
Uso: python3 test/chiedi_barra.py"""
import os, json, re, subprocess
from playwright.sync_api import sync_playwright
from comune import FERMO, attesa, servi, ruolo_url
QUI = os.path.dirname(os.path.abspath(__file__)); RAD = os.path.join(QUI, '..')
if not os.environ.get('IMC_TEST_DIST') or not os.path.exists(os.path.join(RAD, 'dist-artefatto', 'index.html')): subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto')); srv2, base2 = servi(os.path.join(RAD, 'dist')); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
# la voce finta è quella di test/lezione_rispiega_voce.py
TTS = re.search(r'^TTS = """(.*?)"""', open(os.path.join(QUI, 'lezione_rispiega_voce.py'), encoding='utf8').read(), re.S | re.M).group(1)
PAG = ['Il glicine è una pianta rampicante che fiorisce in primavera. I suoi fusti si avvolgono ai sostegni e con gli anni diventano legnosi e pesanti.',
       'La potatura del glicine si fa due volte: in estate si accorciano i getti nuovi, in inverno si lasciano due o tre gemme per ramo.',
       'Supply contracts for flower markets are signed in autumn. A late frost can cut the harvest by one third, so growers insure the crop.']
SAMPLE = """window.__ch = []; window.__fuori = 0; window.__insieme = 0; window.__ris = []; window.claude = { use: async c => c === 'tts' ? window.__tts || null : c !== 'sample' ? null : async (turni, o) => {
  const p = turni.map(t => typeof t.content === 'string' ? t.content : JSON.stringify(t.content)).join('\\n'), r = t => ({ text: t, modelTierApplied: o.modelTier, modelApplied: null });
  if (!p.includes('ti fa una domanda')) return r(window.__scrivi ? await new Promise(ok => { window.__testo = ok; }) : '{}');
  window.__dati = JSON.parse(p.split('\\n=== DATI')[1]); window.__ch.push(window.__dati.domanda); window.__insieme = Math.max(window.__insieme, ++window.__fuori);
  try { const x = window.__ris.shift(); if (x === 'attendi') return r(JSON.stringify(await new Promise(ok => { window.__libera = ok; }))); if (window.__guasto) throw Object.assign(new Error('rete assente'), window.__guasto === true ? { code: 'network' } : window.__guasto); return r(JSON.stringify(x)); }
  finally { window.__fuori--; } } };"""
METTI = """async P => { const mk = (n, c, t) => ({ concetto: c, pagine: [n], livello: 'media', testo: t, domande: [{ q: 'Quando si pota?', opts: ['Due volte', 'Mai'], giusta: 'Due volte', spieg: 'x [p. 2].', esiti: [1] }] });
  await Stato.salva({ id: 'l-gli', type: 'libro', updatedAt: 0, nome: 'Il glicine', materia: 'Giardinaggio', fonte: 'auto', mappa: null, pdf: [{ nome: 'g.pdf', id: 'locale-l-gli', versione: 'v1', pagine: 3 }] }, true); await TestoPdf.inCache('bib:locale-l-gli', 'eol', P);
  await caricaMotoreStudio(); await caricaChunk('lezione.js', () => typeof Lezione !== 'undefined'); const id = Lezione.idDi('l-gli', [1, 2, 3]); window.__id = id;
  await Stato.salva({ id, type: 'lezione', v: 1, updatedAt: 0, fileId: 'l-gli', pagine: [1, 2, 3], titolo: 'Il glicine', materia: 'Giardinaggio', livello: 'media', pos: 0, schermate: [
    mk(1, 'La pianta', 'Il glicine si avvolge ai sostegni [p. 1].\\n\\nCon gli anni i fusti diventano legnosi [p. 1].\\n\\nPer questo il sostegno deve reggere molto peso [p. 1].'), mk(2, 'La potatura', 'La potatura si fa due volte [p. 2].')] }, true);
  void Lezione.apri('l-gli', [1, 2, 3]); }"""
BENE = {'esito': 'libro', 'prove': [{'p': '2', 'frase': 'in inverno si lasciano due o tre gemme per ramo'}], 'risposta': 'In inverno restano due o tre gemme per ramo [p. 2].'}
FOTO = "() => { const { updatedAt, ...r } = Stato.prendi(window.__id); return JSON.stringify(r); }"
DUE = "() => { const a = document.querySelector('dialog[open] .masc-tasto'), r = a && a.getBoundingClientRect(); return [document.querySelectorAll('.masc-tasto').length, !!a?.closest('.lz-bar'), !!r && ![...document.querySelectorAll('.lz-testo p')].some(p => { const q = p.getBoundingClientRect(); return q.right > r.left && q.left < r.right && q.bottom > r.top && q.top < r.bottom; })]; }"
FUORI = """() => { const c = document.querySelector('dialog[open] .visore-corpo'), nome = e => e.getAttribute('aria-label') || e.textContent, largo = c.scrollWidth - c.clientWidth, D = e => e.getBoundingClientRect().right;
  // con testo 1,1 la pagina è larga 327,27 px: WebKit dice 327 di vista e 328 di contenuto. 1 px conta solo se qualcosa supera davvero il bordo
  return [largo === 1 && ![...c.querySelectorAll('*')].some(e => D(e) > D(c) + .3) ? 0 : largo, ...[...document.querySelectorAll('.lz-bar :is(button, input), .lz-risp button')].filter(e => e.checkVisibility()).filter(e => { const r = e.getBoundingClientRect(), x = (r.left + r.right) / 2, y = (r.top + r.bottom) / 2;
    if (y > innerHeight - 24) return false; const mio = (a, b) => e.contains(document.elementFromPoint(x + a, y + b));   // il bersaglio vero, con l'area allargata da ::after
    return r.left < 0 || r.right > innerWidth + .5 || !mio(0, -21) || !mio(0, 21) || !mio(-20, 0) || !mio(20, 0) || e.matches('.btn, .chip') && e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e, '::after').content === 'none'; }).map(e => { const r = e.getBoundingClientRect(); return nome(e) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height); })]; }"""
CORPO, CAMPO, RISP = "document.querySelector('dialog[open] .visore-corpo')", '.lz-chiedi input', '.lz-risp'

def pagina(b, w=360, h=780, voce=False, scala=1, url=base, tema='light', metti=METTI):
    ctx = b.new_context(viewport={'width': w, 'height': h}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', color_scheme=tema)
    if url == base: ctx.add_init_script(SAMPLE)
    ctx.add_init_script("localStorage.setItem('imc-mascotte', '1');" + (TTS + "\nlocalStorage.setItem('imc-ascolta', '1');" if voce else ''))
    pg = ctx.new_page(); pg.errs = []; pg.on('pageerror', lambda e: pg.errs.append(str(e))); pg.goto(ruolo_url(url + 'index.html', 'owner') if url == base else url + 'index.html'); pg.wait_for_selector('.tabbar')
    if scala != 1: pg.evaluate("s => document.documentElement.style.setProperty('--scala', s)", str(scala))
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())"); pg.evaluate(metti, PAG); pg.locator('.lz-testo', has_text='avvolge').wait_for(); pg.locator('.lz-bar .masc-tasto').wait_for(); return pg
def chiedi(pg, q, *ris):
    pg.evaluate('r => { window.__ris = r; }', list(ris)); pg.locator(CAMPO).fill(q); pg.keyboard.press('Enter')
ch = lambda pg: pg.evaluate('window.__ch')

with sync_playwright() as p:
    b = p.chromium.launch()
    # ---------- A, C, D, E, F, G: telefono, voce spenta ----------
    pg = pagina(b, 360, 560); prima = pg.evaluate(FOTO); ok(pg.evaluate(DUE) == [1, True, True], 'A un solo Wind, nella barra e mai sopra il testo (%s)' % pg.evaluate(DUE))
    alta = pg.locator('.lz-bar').bounding_box()['height']; ok(alta <= 72 and pg.locator('.lz-bar [data-az=ascolta]').is_visible() and not pg.locator('.lz-voce').count(), 'A a voce spenta una riga: Wind, campo e tasto audio (%d px)' % alta)
    # due fotogrammi: l'evento «scroll» arriva col disegno; col campo toccato prima (solo un test ci riesce) la posizione non era ancora segnata: rosso sulla CI il 23/12
    pg.evaluate('() => { ' + CORPO + '.scrollTop = 90; return new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); }'); y = pg.evaluate(CORPO + '.scrollTop'); top = pg.locator('.lz-bar').bounding_box()['y']; c = pg.locator('dialog[open] .visore-corpo').bounding_box()['y']
    ok(y > 40 and 0 <= top - c <= 16, 'A scorrendo la barra resta in cima (scorso di %d px)' % y)
    chiedi(pg, 'Quante gemme si lasciano in inverno?', 'attendi'); pg.wait_for_function('() => window.__libera'); t = pg.locator(RISP).inner_text(); ok('Quante gemme si lasciano' in t and 'Cerco nelle pagine' in t, 'C mentre cerca si vedono la domanda e che cosa sta facendo')
    pg.evaluate('r => window.__libera(r)', BENE); pg.locator('.lz-rt .linguetta').wait_for(); t = pg.locator(RISP).inner_text(); ok('due o tre gemme per ramo' in t and 'p. 2' in t and 'La lezione non cambia' in t, 'C la risposta con la sua pagina: «%s»' % t.replace('\n', ' ')[:120])
    ok(pg.evaluate(FOTO) == prima and pg.locator('.lz-testo p').count() == 3 and pg.locator('.lz-testo ' + RISP).count() == 0, 'C la lezione è identica, la risposta sta fuori dal suo testo')
    pg.evaluate("() => caricaChunk('lettore.js', () => typeof Lettore !== 'undefined').then(() => { const v = Lettore.apri; Lettore.apri = (l, f, n) => { window.__ap = [f.nome, n]; Lettore.apri = v; }; })"); pg.locator('.lz-rt .linguetta').click(); attesa(pg.wait_for_function, '() => window.__ap', timeout=4000)
    ok(pg.evaluate('window.__ap') == ['g.pdf', 2], 'C la linguetta della risposta apre il libro a p. 2 (%s)' % pg.evaluate('window.__ap'))
    pg.locator('.lz-azioni .btn', has_text='Torna alla lezione').click(); ok(not pg.locator(RISP).is_visible() and abs(pg.evaluate(CORPO + '.scrollTop') - y) < 2, 'C «Torna alla lezione» riporta dov\'eri (%s, %s)' % (y, pg.evaluate(CORPO + '.scrollTop')))
    # D
    pg.evaluate('() => { window.__ch = []; window.__libera = null; }'); chiedi(pg, 'Prima domanda sul glicine?', 'attendi'); pg.wait_for_function('() => window.__libera'); pg.locator('.lz-azioni .btn', has_text='Annulla').click()
    ok(not pg.locator(RISP).is_visible() and attesa(pg.locator('.avviso', has_text='può aver usato la tua quota').wait_for, timeout=3000), 'D «Annulla» chiude e dice che la quota può essere spesa')
    pg.locator(CAMPO).fill('Seconda domanda sul glicine?'); pg.evaluate('r => { window.__ris = [r]; }', BENE); pg.keyboard.press('Enter'); pg.wait_for_function(FERMO); a = ch(pg)
    pg.evaluate("r => window.__libera({ ...r, risposta: 'RITARDO [p. 2].' })", BENE); pg.locator('.lz-rt .linguetta').wait_for(); t = pg.locator(RISP).inner_text()
    ok(a == ['Prima domanda sul glicine?'] and ch(pg) == ['Prima domanda sul glicine?', 'Seconda domanda sul glicine?'] and pg.evaluate('window.__insieme') == 1, 'D la seconda parte solo quando la prima è finita: mai due insieme (%s)' % a)
    ok('RITARDO' not in t and 'Seconda domanda' in t and 'due o tre gemme' in t, 'D la risposta annullata non compare')
    # voce 25 (23/12): un'altra domanda senza «Annulla» scarta la prima, e lo dice; una terza scarta la seconda, che non era ancora partita: niente quota
    QUOTA = pg.locator('.avviso', has_text='può aver usato la tua quota'); VIA = "() => document.querySelectorAll('.avviso').forEach(x => x.remove())"
    pg.evaluate(VIA); pg.evaluate('() => { window.__ch = []; window.__libera = null; }'); chiedi(pg, 'Una domanda sul glicine?', 'attendi'); pg.wait_for_function('() => window.__libera'); pg.locator(CAMPO).fill('Due domande sul glicine?'); pg.keyboard.press('Enter')
    ok(attesa(QUOTA.wait_for, timeout=3000), 'D un\'altra domanda senza «Annulla»: dice che la prima può aver usato la quota'); pg.evaluate(VIA)
    pg.evaluate('r => { window.__ris = [r]; }', BENE); pg.locator(CAMPO).fill('Quante gemme si lasciano?'); pg.keyboard.press('Enter'); a = attesa(pg.locator('.avviso', has_text='Domanda annullata').wait_for, timeout=3000); n = QUOTA.count(); pg.evaluate('r => window.__libera(r)', BENE); pg.locator('.lz-rt .linguetta').wait_for()
    ok(a and n == 0 and ch(pg) == ['Una domanda sul glicine?', 'Quante gemme si lasciano?'], 'D la domanda in attesa scartata non parte e non parla di quota (%s)' % ch(pg)); pg.evaluate(VIA)
    # E
    pg.evaluate('() => { window.__ch = []; }'); pg.evaluate('() => { window.__guasto = true; }'); chiedi(pg, 'Quante gemme tengo in inverno?', BENE); pg.locator('.lz-azioni .btn', has_text='Prova di nuovo').wait_for(timeout=60000); t = pg.locator(RISP).inner_text(); n = len(ch(pg))
    pg.evaluate('r => { window.__guasto = false; window.__ris = [r]; }', BENE); pg.locator('.lz-azioni .btn', has_text='Prova di nuovo').click(); ok(attesa(pg.locator('.lz-rt .linguetta').wait_for, timeout=5000) and 'non è riuscito a rispondere' in t and ch(pg) == ['Quante gemme tengo in inverno?'] * (n + 1), 'E errore detto a parole, «Prova di nuovo» rifà la stessa domanda (%s, %d → %s)' % (t.replace('\n', ' '), n, ch(pg)))
    # voce 51: limite del piano di Claude, detto a parole e senza altre chiamate
    pg.evaluate("() => { window.__ch = []; window.__guasto = { code: 'rate_limited', reason: 'usage_limit' }; }"); chiedi(pg, 'Quante gemme tengo?', BENE); pg.locator('.lz-rt').wait_for(state='detached'); pg.locator('.lz-azioni .btn', has_text='Prova di nuovo').wait_for(); t = pg.locator(RISP).inner_text(); pg.evaluate('() => { window.__guasto = false; }')
    ok('rispondere: hai raggiunto il limite di utilizzo del tuo piano di Claude. Riprova più tardi.' in t and len(ch(pg)) == 1, 'E limite del piano: lo dice, una chiamata sola (%s)' % t.replace('\n', ' ')[:150])
    # le frasi d'errore: nomi propri con la maiuscola, niente gergo, e «riprovo» solo se qualcuno riprova davvero
    t = pg.evaluate("async () => { const w = [], prova = async (code, message) => { window.__guasto = { code, message }; try { await IA.chiedi([{ role: 'user', content: 'ti fa una domanda\\n=== DATI{\"domanda\":\"x\"}\\n=== DATI' }], 'genera', {}); w.push('nessun errore'); } catch (e) { w.push(IA.leggibile(e)); } }; await prova('not_granted', 'x'); await prova('altro', 'guasto strano'); await prova('rate_limited', 'x'); window.__guasto = false; return w; }")
    ok(t == ['questa pagina non ha il permesso di usare Claude: tocca «Consenti» quando il visore lo chiede', 'Claude ha dato un errore: guasto strano', 'troppe richieste ravvicinate a Claude: riprova tra un minuto'], 'E gli altri errori di Claude, a parole (%s)' % t)
    # F
    pg.locator('.lz-nav .btn', has_text='Avanti').click(); pg.locator('.lz-testo', has_text='due volte').wait_for(); ok(not pg.locator(RISP).is_visible() and pg.evaluate(DUE)[:2] == [1, True], 'F al concetto dopo la risposta va via, Wind resta nella barra')
    # G
    pg.locator('.masc-tasto').click(); ok(pg.evaluate("() => document.activeElement.matches('.lz-chiedi input')") and not pg.locator('.masc-chat').count(), 'G un tocco su Wind porta al campo'); pg.locator('.masc-tasto').dispatch_event('contextmenu'); ok(attesa(pg.locator('.lungo-menu .lungo-voce').first.wait_for, timeout=3000), 'G tenendolo premuto ci sono le scorciatoie'); ok(not pg.errs, 'A–G nessun errore di pagina %s' % pg.errs[:2]); pg.context.close()
    # ---------- N: dov'eri, con gesti veri (23/12): rotella e dito, prima del campo, col campo attivo e a domanda cominciata ----------
    # Tocchi a coordinate: click() e tap() di Playwright portano prima l'elemento in vista e scorrono loro la lezione. Il dito passa da CDP, che su WebKit non c'è
    # evaluate e non wait_for_function: una promessa conta subito come vera (vedi attendi_async in comune.py)
    quieto = lambda: pg.evaluate("() => new Promise(r => { const c = document.querySelector('dialog[open] .visore-corpo'); let y = c.scrollTop, k = 0; const f = () => { k = c.scrollTop === y ? k + 1 : 0; y = c.scrollTop; if (k > 12) r(); else requestAnimationFrame(f); }; f(); })")
    for dito in (False, True)[:1 if os.environ.get('IMC_BROWSER') == 'webkit' else 2]:
        for caso in ('prima di toccare il campo', 'col campo attivo', 'a domanda cominciata'):
            pg = pagina(b, 360, 560); q = pg.locator(CAMPO).bounding_box(); pg.evaluate('r => { window.__ris = [r]; }', BENE); cdp = pg.context.new_cdp_session(pg) if dito else None
            def scorri(d):
                da = pg.evaluate(CORPO + '.scrollTop')
                if dito:
                    for k, y in [('touchStart', 450)] + [('touchMove', 450 - (d + 15) * min(j, 10) / 10) for j in range(1, 19)] + [('touchEnd', 0)]: cdp.send('Input.dispatchTouchEvent', {'type': k, 'touchPoints': [{'x': 180, 'y': y}] if y else []})
                else: pg.mouse.move(180, 400); pg.mouse.wheel(0, d)
                pg.wait_for_function('y => ' + CORPO + '.scrollTop !== y', arg=da); quieto()
            scorri(40); y0 = pg.evaluate(CORPO + '.scrollTop')
            tocca = lambda: (pg.mouse.click(q['x'] + 40, q['y'] + q['height'] / 2), pg.wait_for_function("() => document.activeElement.matches('.lz-chiedi input')"))
            if caso != 'prima di toccare il campo':
                tocca()
                if caso == 'a domanda cominciata': pg.keyboard.type('Quante gemme'); quieto()
                scorri(100)   # non la stessa distanza: scrivendo la lezione torna in cima, e lo stesso valore non direbbe quale dei due si ritrova
            y = pg.evaluate(CORPO + '.scrollTop')
            if caso == 'prima di toccare il campo': tocca()
            pg.keyboard.type(' si lasciano?' if caso == 'a domanda cominciata' else 'Quante gemme si lasciano?'); pg.keyboard.press('Enter'); pg.locator('.lz-rt .linguetta').wait_for(); pg.locator('.lz-azioni .btn', has_text='Torna alla lezione').click(); quieto(); z = pg.evaluate(CORPO + '.scrollTop')
            ok(y > 20 and abs(z - y) < 2 and (caso == 'prima di toccare il campo' or abs(y - y0) > 20) and not pg.errs, 'N %s, %s: si torna dov\'eri (%d → %d)' % ('dito' if dito else 'rotella', caso, y, z)); pg.context.close()
    for nome, dove in (('campo', CAMPO), ('tasto «Ascolta la lezione»', '.lz-bar [data-az=ascolta]')):
        for gesto in ('rotella', 'Pag giù'):
            pg = pagina(b, 360, 560); pg.evaluate('r => { window.__ris = [r]; }', BENE); pg.evaluate("s => document.querySelector(s).focus({ preventScroll: true })", dove); pg.mouse.move(180, 400); pg.mouse.wheel(0, 90) if gesto == 'rotella' else pg.keyboard.press('PageDown')
            pg.wait_for_function('() => ' + CORPO + '.scrollTop > 0'); quieto(); y = pg.evaluate(CORPO + '.scrollTop'); q = pg.locator(CAMPO).bounding_box(); pg.mouse.click(q['x'] + 40, q['y'] + q['height'] / 2)
            pg.wait_for_function("() => document.activeElement.matches('.lz-chiedi input')"); pg.keyboard.type('Quante gemme si lasciano?'); pg.keyboard.press('Enter'); pg.locator('.lz-rt .linguetta').wait_for(); pg.locator('.lz-azioni .btn', has_text='Torna alla lezione').click(); quieto(); z = pg.evaluate(CORPO + '.scrollTop')
            ok(y > 20 and abs(z - y) < 2 and not pg.errs, 'N fuoco su %s, %s: si torna dov\'eri (%d → %d)' % (nome, gesto, y, z)); pg.context.close()
    # il punto giusto è quello che hai davanti alla prima lettera: se tocchi il campo mentre la pagina scorre ancora, vale dove si ferma
    pg = pagina(b, 360, 560); pg.evaluate('r => { window.__ris = [r]; }', BENE); q = pg.locator(CAMPO).bounding_box(); pg.evaluate("() => document.querySelector('.lz-bar [data-az=ascolta]').focus({ preventScroll: true })"); pg.mouse.move(q['x'] + 40, q['y'] + q['height'] / 2)
    pg.keyboard.press('PageDown'); pg.wait_for_function('() => ' + CORPO + '.scrollTop > 0'); pg.mouse.down(); pg.mouse.up(); quieto(); y = pg.evaluate(CORPO + '.scrollTop'); pg.keyboard.type('Quante gemme si lasciano?'); pg.keyboard.press('Enter'); pg.locator('.lz-rt .linguetta').wait_for()
    pg.locator('.lz-azioni .btn', has_text='Torna alla lezione').click(); quieto(); z = pg.evaluate(CORPO + '.scrollTop'); ok(y > 20 and abs(z - y) < 2, 'N campo toccato mentre la pagina scorre ancora: si torna dove si è fermata (%d → %d)' % (y, z))
    # un tocco su Wind porta al campo e non sposta la lezione
    pg.mouse.move(180, 400); pg.mouse.wheel(0, -30); pg.wait_for_function('y => ' + CORPO + '.scrollTop !== y', arg=z); quieto(); y = pg.evaluate(CORPO + '.scrollTop'); q = pg.locator('.lz-bar .masc-tasto').bounding_box(); pg.mouse.click(q['x'] + q['width'] / 2, q['y'] + q['height'] / 2)
    pg.wait_for_function("() => document.activeElement.matches('.lz-chiedi input')"); quieto(); z = pg.evaluate(CORPO + '.scrollTop'); ok(y > 20 and abs(z - y) < 2 and not pg.errs, 'N un tocco su Wind porta al campo e la lezione resta dov\'è (%d → %d)' % (y, z)); pg.context.close()
    # ---------- B: voce accesa ----------
    pg = pagina(b, voce=True); pg.locator('.lz-voce [data-az=pausa]').wait_for(); pg.evaluate('() => __accendi()'); pg.wait_for_function('() => __s.letture.length'); pg.wait_for_function("() => document.querySelector('.lz-voce-n').textContent.startsWith('Paragrafo 2') || (__passo(), false)", polling=250, timeout=12000)
    pg.locator(CAMPO).focus(); fermo = pg.evaluate("() => __s.ev.includes('pause')"); pg.locator(CAMPO).press_sequentially('Q'); ok(not fermo and pg.evaluate("() => __s.ev.filter(x => x === 'pause').length") == 1 and pg.locator('.lz-voce-n').inner_text() == 'In pausa per la tua domanda', 'B la voce si ferma quando scrivi, non quando passi col tasto Tab, e la barra dice perché')
    chiedi(pg, 'Quante gemme si lasciano?', BENE); pg.locator('.lz-rt .linguetta').wait_for(); k = pg.locator('.lz-azioni .btn').first; t = k.inner_text(); n = pg.evaluate('() => __s.letture.length'); k.click(); ok(t == 'Riprendi dal paragrafo 2' and attesa(pg.wait_for_function, "() => __s.ev.includes('resume')", timeout=3000), 'B «%s»: la voce riprende da lì (letture %d → %d)' % (t, n, pg.evaluate('() => __s.letture.length')))
    ok(attesa(pg.wait_for_function, "() => document.querySelector('.lz-voce-n').textContent.startsWith('Paragrafo 2')", timeout=3000) and pg.locator('.lz-voce [data-az=pausa]').inner_text() == 'Pausa', 'B la barra torna a dire il paragrafo')
    pg.locator('.lz-voce [data-az=pausa]').click(); n = pg.evaluate("() => __s.ev.filter(x => x === 'resume').length"); chiedi(pg, 'E in estate?', BENE); pg.locator('.lz-rt .linguetta').wait_for(); pg.locator('.lz-nav .btn', has_text='Avanti').click(); pg.locator('.lz-testo', has_text='due volte').wait_for()
    ok(pg.evaluate("() => __s.ev.filter(x => x === 'resume').length") == n and pg.locator('.lz-voce [data-az=pausa]').inner_text() == 'Riprendi', 'B se la pausa l\'avevi messa tu, cambiare concetto non fa ripartire la voce')
    # B2 (D, 23/12): la voce riparte da sola solo se l'aveva fermata la domanda
    P = pg.locator('.lz-voce [data-az=pausa]'); R = lambda: pg.evaluate("() => __s.ev.filter(x => x === 'resume').length + __s.letture.length"); stato = lambda: (P.inner_text(), R())
    n = R(); pg.evaluate('() => { window.__libera = null; }'); chiedi(pg, 'E in autunno?', 'attendi'); pg.wait_for_function('() => window.__libera'); pg.locator('.lz-azioni .btn', has_text='Annulla').click(); pg.wait_for_function(FERMO)
    ok(stato() == ('Riprendi', n), 'B2 pausa messa da te, domanda e «Annulla»: resta in pausa (%s, prima %d)' % (stato(), n)); pg.evaluate('r => window.__libera(r)', BENE)
    leggi = lambda: P.inner_text() == 'Riprendi' and P.click(); leggi(); pg.wait_for_function("() => document.querySelector('.lz-voce [data-az=pausa]').textContent === 'Pausa'")
    pg.locator(CAMPO).press_sequentially('z'); a = P.inner_text(); P.click(); c = P.inner_text(); P.click(); pg.locator('.lz-nav .btn', has_text='Indietro').click(); pg.locator('.lz-testo', has_text='avvolge').wait_for(); pg.wait_for_function(FERMO)
    ok((a, c, P.inner_text()) == ('Riprendi', 'Pausa', 'Riprendi'), 'B2 scritto e lasciato perdere, ripresa e pausa a mano: al cambio di concetto resta in pausa (%s)' % [a, c, P.inner_text()])
    leggi(); pg.wait_for_function("() => document.querySelector('.lz-voce [data-az=pausa]').textContent === 'Pausa'"); pg.evaluate('() => { window.__libera = null; }'); chiedi(pg, 'E in primavera?', 'attendi'); pg.wait_for_function('() => window.__libera'); a = P.inner_text(); pg.locator('.lz-azioni .btn', has_text='Annulla').click()
    ok(a == 'Riprendi' and P.inner_text() == 'Pausa', 'B2 se l\'aveva fermata la domanda, «Annulla» la fa ripartire'); pg.evaluate('r => window.__libera(r)', BENE); ok(not pg.errs, 'B nessun errore di pagina %s' % pg.errs[:2]); pg.context.close()
    # ---------- M: appunti e flashcard ----------
    pg = pagina(b); T = lambda t: pg.locator('.lz-azioni .btn', has_text=t); chiedi(pg, 'Quante gemme si lasciano?', BENE); T('Negli appunti').click(); T('Flashcard').click()
    ok(T('Salvato negli appunti').is_disabled() and T('Flashcard creata').is_disabled(), 'M i due pulsanti dicono che è fatto e non si ripetono')
    chiedi(pg, 'E in estate che cosa si accorcia?', {'esito': 'libro', 'prove': [{'p': '2', 'frase': 'in estate si accorciano i getti nuovi'}], 'risposta': 'In estate si accorciano i getti nuovi [p. 2].'}); pg.locator('.lz-rt', has_text='getti nuovi').wait_for(); T('Negli appunti').click(); T('Flashcard').click()
    VEDI = "() => ({ ap: Appunti.tutti().filter(a => !a.deleted).map(a => [a.titolo, a.testo]), carte: Carte.carte().filter(c => !c.deleted).map(c => [c.f, c.r, c.ctx, Stato.prendi(c.mazzo).nome, Stato.prendi(Stato.prendi(c.mazzo).padre)?.nome]) })"; x = pg.evaluate(VEDI)
    ok(len(x['ap']) == 1 and x['ap'][0][0] == 'Domande a Wind · Il glicine' and x['ap'][0][1] == 'Risposte di Wind dalle pagine di «Il glicine».\n\n## Quante gemme si lasciano?\n\nIn inverno restano due o tre gemme per ramo [p. 2].\n\n## E in estate che cosa si accorcia?\n\nIn estate si accorciano i getti nuovi [p. 2].\n', 'M un appunto solo, le due risposte in ordine con la pagina e il libro (%s)' % x['ap'])
    ok(sorted(c[0] for c in x['carte']) == ['E in estate che cosa si accorcia?', 'Quante gemme si lasciano?'] and all(c[2:] == ['La pianta', 'Il glicine', 'Dalle lezioni'] and '[p. 2]' in c[1] and 'Dal libro «Il glicine»' in c[1] for c in x['carte']), 'M due flashcard con pagina, libro e concetto, nel mazzo della lezione (%s)' % x['carte'][:1])
    chiedi(pg, 'Quanto costa il glicine?', {'esito': 'manca', 'prove': [], 'risposta': ''}); pg.locator('.lz-rt', has_text='non c’è').wait_for(); ok(T('Negli appunti').count() == 0 and T('Flashcard').count() == 0, 'M se il libro non risponde non c\'è niente da salvare')
    chiedi(pg, 'Scusa, sono in ansia e non riesco a leggere', {'esito': 'persona', 'prove': [], 'risposta': ''}); pg.locator('.lz-rt', has_text='persona di fiducia').wait_for(); t = pg.locator(RISP).inner_text(); ok('112' in t and 'Nelle pagine' not in t and 'Dalle pagine' not in t and T('Negli appunti').count() == 0 and T('Flashcard').count() == 0, 'M frase personale: una risposta per te, niente pagine e niente da salvare (%s)' % t.replace('\n', ' ')[:140])
    chiedi(pg, 'Quante gemme si lasciano?', BENE); pg.locator('.lz-rt .linguetta').wait_for(); T('Negli appunti').click(); ok(pg.evaluate(VEDI)['ap'] == x['ap'], 'M la stessa risposta salvata due volte resta una')
    # i dati del caso dello studente: la risposta passa al primo colpo
    n = pg.evaluate('window.__ch.length'); chiedi(pg, 'Ho 40 gemme su un ramo: va bene?', {'esito': 'libro', 'prove': BENE['prove'], 'conti': [], 'risposta': 'No: con 40 gemme ne tieni troppe, in inverno restano due o tre [p. 2].'})
    pg.locator('.lz-rt', has_text='Dal tuo messaggio').wait_for(); pg.wait_for_function(FERMO); r = pg.locator('.lz-rt > *').all_inner_texts(); ok(pg.evaluate('window.__ch.length') == n + 1 and r[-1].strip() == 'Dal tuo messaggio, non dal libro: 40.' and pg.evaluate(FUORI) == [0], 'M un caso con un numero dello studente: una chiamata, e una riga sua in fondo (%s)' % r)
    if os.environ.get('FOTO'): pg.screenshot(path=os.environ['FOTO'] + '/riga.png')
    # lo stesso appunto di lezione arrivato da un altro dispositivo con un'altra risposta: non si perde niente
    z = pg.evaluate("() => { const a = Appunti.tutti()[0], b = JSON.parse(JSON.stringify(a)); b.testo = 'Risposte di Wind dalle pagine di «Il glicine».\\n\\n## Dal telefono?\\n\\nSì [p. 2].\\n'; b.vt = {}; for (const k of ['titolo', 'testo']) b.vt[k] = { h: impronta(JSON.stringify(b[k])), v: { altro: 1 } }; b.updatedAt += 5; Stato.unisci([b]); return Appunti.tutti().filter(a => !a.deleted).map(a => a.testo).join('|'); }"); ok('Dal telefono?' in z and 'Quante gemme' in z, 'M due dispositivi: restano tutte e due le risposte (%s)' % z.replace('\n', ' ')[:200])
    pg.evaluate("async () => { for (const a of Appunti.tutti()) if (a.alt) await Stato.elimina(a.id); }")
    chiedi(pg, 'parola ' * 55, 'attendi'); pg.locator(RISP + ' .lz-qt').wait_for(); y = pg.locator(RISP + ' .lz-qt').evaluate('e => e.clientHeight / parseFloat(getComputedStyle(e).lineHeight)'); ok(y < 3.3, 'M una domanda lunga occupa al più 3 righe (%.1f)' % y); pg.evaluate("() => document.querySelectorAll('.avviso').forEach(x => x.remove())")
    # eliminato l'appunto si riparte da capo; lezione del piano: il mazzo dell'unità, lo stesso di «Flashcard» in Studio
    pg.evaluate("async () => { await Stato.elimina(Appunti.tutti()[0].id); }"); pg.keyboard.press('Escape'); pg.locator('dialog[open]').wait_for(state='detached'); ok(attesa(pg.locator('.avviso', has_text='può aver usato la tua quota').wait_for, timeout=3000), 'M lezione chiusa a metà risposta: lo dice'); pg.evaluate('r => window.__libera && window.__libera(r)', BENE); pg.evaluate("async () => { const z = Lezione.prendi(window.__id); z.piano = 'GIA~p1~U2~L1'; await Stato.salva(z, true); void Lezione.apri('l-gli', [1, 2, 3]); }"); pg.locator('.lz-bar .masc-tasto').wait_for()
    chiedi(pg, 'Quante gemme si lasciano?', BENE); T('Negli appunti').click(); T('Flashcard').click(); y = pg.evaluate("() => ({ ap: Appunti.tutti().filter(a => !a.deleted).map(a => [a.testo.split('## ').length, a.sub]), carte: Carte.carteDi(mazzoPiano('ai-p1', 'U2')).map(c => c.f) })")
    ok(y == {'ap': [[2, 'GIA~p1~U2~L1']], 'carte': ['Quante gemme si lasciano?']}, 'M appunto eliminato: si riparte da capo; lezione del piano: mazzo e appunto della sua unità (%s)' % y); ok(not pg.errs, 'M nessun errore di pagina %s' % pg.errs[:2]); pg.context.close()
    # voce 43: memoria del dispositivo piena, il pulsante non dice «Salvato»; tornato lo spazio, si salva
    pg = pagina(b); chiedi(pg, 'Quante gemme si lasciano?', BENE); pg.locator('.lz-rt .linguetta').wait_for()
    pg.evaluate("() => { const p = IDBObjectStore.prototype.put; window.__pieno = true; IDBObjectStore.prototype.put = function () { if (window.__pieno) throw new DOMException('piena', 'QuotaExceededError'); return p.apply(this, arguments); }; }"); T('Negli appunti').click()
    a = attesa(T('Non ancora salvato').wait_for, timeout=5000); t = pg.locator('.lz-azioni').inner_text(); ok(a and 'Salvato negli appunti' not in t and pg.locator('.avviso', has_text='non salvat').count() == 1, 'M memoria piena: «Non ancora salvato» e l\'avviso con «Riprova» (%s)' % t.replace('\n', ' '))
    pg.evaluate('() => { window.__pieno = false; }'); pg.locator('.avviso button', has_text='Riprova').click(); ok(attesa(pg.wait_for_function, '() => Stato.nonSalvati === 0', timeout=5000) and pg.evaluate("async () => (await DB.uno('ap-lz-' + Carte.hash(window.__id)))?.testo.includes('due o tre gemme')"), 'M tornato lo spazio, «Riprova» salva l\'appunto'); ok(not pg.errs, 'M nessun errore a memoria piena %s' % pg.errs[:2]); pg.context.close()
    # ---------- O: sequenze (23/12, voci 26–32) ----------
    PRONTA = "() => { const r = document.querySelector('.lz-risp'); return r && !r.hidden && !r.querySelector('.scheletro'); }"; PRIMA = lambda: [x['domanda'] for x in pg.evaluate('__dati.scambi_prima')]
    pg = pagina(b); chiedi(pg, 'Quante gemme si lasciano?', BENE); pg.wait_for_function(PRONTA); chiedi(pg, 'E in inverno le gemme?', BENE); pg.wait_for_function(PRONTA); ok(PRIMA() == ['Quante gemme si lasciano?'], 'O la domanda dopo porta con sé quella di prima (%s)' % PRIMA())
    chiedi(pg, 'Sono in ansia', {'esito': 'persona', 'prove': [], 'risposta': 'Capisco.'}); pg.wait_for_function(PRONTA); x = {'esito': 'libro', 'prove': BENE['prove'], 'risposta': 'Restano due o tre gemme per ramo, in tutto 112 [p. 2].'}; chiedi(pg, 'Quante gemme si lasciano per ramo?', x, x); pg.wait_for_function(PRONTA); t = pg.locator(RISP).inner_text()
    ok('Sono in ansia' not in PRIMA() and '112' not in t, 'O una frase personale non entra nelle domande dopo, e il 112 non passa per un numero del libro (%s; %s)' % (PRIMA(), t.replace('\n', ' ')[:120])); pg.context.close()
    pg = pagina(b); chiedi(pg, 'Quante gemme si lasciano?', 'attendi'); pg.wait_for_function('() => window.__libera'); pg.locator('.lz-nav .btn', has_text='Avanti').click(); pg.locator('.lz-testo', has_text='due volte').wait_for(); a = attesa(pg.locator('.avviso', has_text='può aver usato la tua quota').wait_for, timeout=3000)
    pg.evaluate('r => window.__libera(r)', BENE); chiedi(pg, 'Quante gemme per ramo?', BENE); pg.wait_for_function(PRONTA); ok(a and 'Quante gemme per ramo?' in pg.locator(RISP).inner_text() and PRIMA() == [], 'O cambio di concetto a domanda in corso: lo dice, la risposta vecchia non compare e si riparte da zero'); pg.context.close()
    for corso in (False, True):
        pg = pagina(b); pg.evaluate('() => { window.__scrivi = true; }'); chiedi(pg, 'Quante gemme si lasciano?', 'attendi' if corso else BENE); pg.wait_for_function('() => window.__libera' if corso else PRONTA); pg.locator('.lz-livelli button').first.click(); pg.wait_for_function('() => window.__testo')
        if corso: pg.evaluate('r => window.__libera(r)', BENE)
        pg.wait_for_function(PRONTA); a = 'due o tre gemme' in pg.locator(RISP).inner_text(); chiedi(pg, 'Quante gemme per ramo?', BENE); pg.wait_for_function(PRONTA); c = 'due o tre gemme' in pg.locator(RISP).inner_text(); pg.evaluate("() => window.__testo('Il glicine si avvolge ai sostegni, in breve [p. 1].')"); pg.locator('.lz-testo', has_text='in breve').wait_for()
        ok(a and c and 'due o tre gemme' in pg.locator(RISP).inner_text() and pg.evaluate(FUORI) == [0] and not pg.errs, 'O cambio di livello con la %s: la risposta resta, e si può chiedere mentre Wind scrive' % ('domanda in corso' if corso else 'risposta aperta')); pg.context.close()
    pg = pagina(b, metti=METTI.replace(', esiti: [1]', '')); chiedi(pg, 'Quante gemme si lasciano?', BENE); pg.wait_for_function(PRONTA); pg.locator('dialog[open] button', has_text='Mai').first.click(); a = attesa(pg.locator('.lz-ripara').first.wait_for, timeout=6000); ok(a and 'due o tre gemme' in pg.locator(RISP).inner_text() and not pg.errs, 'O risposta sbagliata a una verifica: Wind rispiega e la risposta di prima resta %s' % pg.errs[:2])
    pg.locator('.lz-err').click(); pg.wait_for_function("() => document.querySelectorAll('dialog[open]').length + document.querySelectorAll('.foglio-sfondo').length > 1"); pg.keyboard.press('Escape'); ok('due o tre gemme' in pg.locator(RISP).inner_text() and not pg.errs, 'O «C\'è un errore?» aperto e chiuso: la risposta resta %s' % pg.errs[:2]); pg.context.close()
    # ---------- H: iPad in orizzontale ----------
    for w, h in ((1024, 768), (1180, 820)):
        pg = pagina(b, w, h, tema='dark'); chiedi(pg, 'Quante gemme si lasciano?', BENE); pg.locator('.lz-rt .linguetta').wait_for(); x = [pg.locator(s).first.bounding_box() for s in ('.lz-bar', '.lz-testo', RISP)]
        ok(x[0]['x'] + x[0]['width'] <= x[1]['x'] and x[1]['x'] + x[1]['width'] <= x[2]['x'] and pg.evaluate(FUORI) == [0], 'H %d px: barra, testo e risposta affiancati (%s) %s' % (w, [round(r['x']) for r in x], pg.evaluate(FUORI)))
        pg.set_viewport_size({'width': h, 'height': w}); pg.wait_for_function(FERMO); x = [pg.locator(s).first.bounding_box() for s in ('.lz-bar', RISP, '.lz-testo')]; ok(x[0]['y'] < x[1]['y'] < x[2]['y'] and 'due o tre gemme' in pg.locator(RISP).inner_text(), 'H girato in verticale: la risposta passa sopra il testo e resta'); pg.context.close()
    # ---------- I: misure ----------
    for w, h, voce, scala in [(w, 780, v, s) for w in (360, 390, 402, 412, 430) for v, s in ((False, 1), (True, 1.25))] + [(780, 360, False, 1), (780, 360, True, 1), (900, 700, True, 1)]:
        pg = pagina(b, w, h, voce, scala, tema='dark' if voce else 'light')
        if voce: pg.locator('.lz-voce [data-az=pausa]').wait_for()
        a = pg.evaluate(FUORI); chiedi(pg, 'Quante gemme si lasciano?', BENE); pg.locator('.lz-rt .linguetta').wait_for(); pg.wait_for_function(FERMO); z = pg.evaluate(FUORI); ok(a == [0] and z == [0] and not pg.errs, 'I %dx%d, voce %s, testo %s: niente tagliato, bersagli da 44 px (%s %s)' % (w, h, 'accesa' if voce else 'spenta', scala, a[:4], z[:4])); pg.context.close()
    # voce 2.1.b (F, 23/12): il suggerimento «Chiedi a Wind…» si legge intero, anche a voce spenta col testo grande
    for w in (360, 390, 402, 412, 430):
        for scala in (1, 1.1, 1.25):   # le misure di Altro › Aspetto
            pg = pagina(b, w, 780, False, scala); x = pg.evaluate("() => { const c = document.querySelector('.lz-chiedi input'), t = document.createElement('canvas').getContext('2d'); t.font = getComputedStyle(c).font; return [Math.ceil(t.measureText(c.placeholder).width), c.clientWidth]; }"); f = pg.evaluate(FUORI)
            ok(x[0] <= x[1] and f == [0], 'I %d px, voce spenta, testo %s: «Chiedi a Wind…» intero (%d px in %d) e niente tagliato %s' % (w, scala, x[0], x[1], f[:3])); pg.context.close()
    # ---------- L: app installata, senza chiave ----------
    pg = pagina(b, url=base2); pg.evaluate("() => { window.__ai = 0; for (const k of ['chiedi', 'testo']) { const f = IA[k]; IA[k] = (...a) => { window.__ai++; return f(...a); }; } }"); pg.locator(CAMPO).fill('Quante gemme si lasciano per ramo in inverno?'); pg.keyboard.press('Enter'); pg.locator('.lz-rt .linguetta').wait_for(); t = pg.locator(RISP).inner_text()
    ok('Ne parla' in t and 'due o tre gemme per ramo' in t and 'non una risposta di Wind' in t and pg.evaluate('window.__ai') == 0 and not pg.errs, 'L senza chiave: un passaggio del libro, detto come tale, zero chiamate (%s)' % t.replace('\n', ' ')[:140]); pg.context.close()
    # voce 47: app installata con una chiave (Gemini finto): risponde Wind dalle pagine; quota finita e chiave sbagliata dette a parole
    for stato, che in ((200, 'due o tre gemme per ramo'), (429, 'limite gratuito raggiunto'), (401, 'controllala in Altro'), (0, 'non riesco a collegarmi: controlla la rete e riprova.')):
        pg = pagina(b, url=base2); R = []
        def finto(route):
            u = route.request.url; R.append(u); m = u.endswith('/models')
            if not stato: route.abort(); return
            corpo = {'data': [{'id': 'gemini-3.1-flash-lite'}]} if m else {'choices': [{'message': {'content': json.dumps(BENE)}}]} if stato == 200 else {'error': {'message': 'no'}}
            route.fulfill(status=200 if m else stato, content_type='application/json', headers={'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*'}, body=json.dumps(corpo))
        pg.route('https://generativelanguage.googleapis.com/**', finto); pg.evaluate("() => { const k = 'AIza' + 'x'.repeat(35); localStorage.setItem('imc-ai-keys', JSON.stringify({ v: 2, chiavi: { gemini: k } })); localStorage.setItem('imc-gemini-chiave', k); }")
        pg.locator(CAMPO).fill('Quante gemme si lasciano per ramo?'); pg.keyboard.press('Enter'); a = attesa(pg.locator(RISP, has_text=che).wait_for, timeout=20000); t = pg.locator(RISP).inner_text(); n = pg.locator('.lz-azioni .btn', has_text='Flashcard' if stato == 200 else 'Prova di nuovo').count()
        ok(a and n == 1 and 'non una risposta di Wind' not in t and 'incerto' not in t and any('completions' in u for u in R) and not pg.errs, 'L con la chiave, risposta %d: %s' % (stato, t.replace('\n', ' ')[:170])); pg.context.close()
    # voce 48 (23/12): la lezione arriva con la sync, il testo del libro no: non è una scansione
    pg = pagina(b, url=base2, metti=METTI.replace("await TestoPdf.inCache('bib:locale-l-gli', 'eol', P);", '')); pg.locator(CAMPO).fill('Quante gemme si lasciano per ramo?'); pg.keyboard.press('Enter'); pg.locator('.lz-rt p').first.wait_for(); t = pg.locator('.lz-rt').inner_text()
    ok('non ho il testo del libro' in t and 'immagini' not in t and not pg.errs, 'L senza il testo del libro lo dice, e non lo chiama scansione (%s)' % t); b.close()
srv.shutdown(); srv2.shutdown(); print('TUTTO OK' if not err else '%d ERRORI' % len(err)); raise SystemExit(bool(err))
