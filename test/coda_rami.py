"""N122 (01/01/2027, schizzo approvato dall'utente): la coda dei quiz nel layout nuovo (07-rami12coda.ts, pezzo coda-rami.js). Solo la vista, con righe finte dentro l'app vera.
- V1 tutti gli argomenti in vista, per piano, «Adesso» in cima; con un piano solo nessun nome; V2 il menu di ogni stato, «Togli» in fondo e non in rosso (non si perde niente), con le domande che restano;
- V3 «Il prossimo» su al più una riga, e solo quella che dice chi chiama; fermi o al limite, nessuno risulta generare; V4 anello: totale = somma delle righe, chi è tolto lascia le sue pronte;
- V5 il fuoco non si perde se la coda va avanti o se l’argomento esce; ciò che si legge non salta, neanche se i testi vanno a capo o sono grandi; V6 60 argomenti disegnati in meno di 200 ms a CPU 4 volte più lenta;
- V7 44 px, niente tagliato né fuori, testo ≥ 13 px, contrasto ≥ 4,5: 320, 360, 820, 1180 px, due temi, testo 1 e 1,3, 1 e 60 argomenti. NON prova il motore: chi è «il prossimo» davvero lo prova l'aggancio."""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete
srv, BASE = servi(); err = []; FOTO = os.environ.get('FOTO')
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
    if not c: err.append(m)
AVVIO = """async () => { await caricaChunk('crea-rami.js', () => typeof CreaRami !== 'undefined'); await caricaChunk('coda-rami.js', () => typeof CodaRami !== 'undefined'); window.__fatto = []; window.__casi = {
  R: (piano, n, titolo, pronte, serve, stato, x = {}) => ({ chiave: piano + '|U' + n, piano, titolo, pronte, serve, stato, ...x }), P: [{ id: 'b', nome: 'Biologia' }, { id: 'f', nome: 'Fisica' }] };
  const { R, P } = __casi; __casi.dodici = () => ({ piani: P, prossimo: 'b|U4', minuti: 38, righe: [R('b', 1, 'La cellula eucariote', 12, 12, 'pronta'), R('b', 2, 'Membrana plasmatica', 7, 12, 'corso', { fase: 'scrivo le domande' }), R('b', 3, 'Mitosi', 2, 12, 'corso'), R('b', 4, 'Apoptosi', 6, 10, 'coda'), R('b', 5, 'Meiosi', 0, 12, 'coda'), R('b', 6, 'Respirazione cellulare', 0, 14, 'coda'), R('b', 7, 'Sintesi delle proteine', 0, 14, 'coda'),
    R('f', 1, 'Moto circolare uniforme', 0, 10, 'coda'), R('f', 2, 'Lavoro ed energia', 5, 14, 'coda'), R('f', 3, 'Pressione nei fluidi', 0, 10, 'coda'), R('f', 4, 'Legge di Stevino', 0, 8, 'coda'), R('f', 5, 'Equazione di stato dei gas perfetti', 0, 12, 'coda')] });
  __casi.due = () => ({ piani: [P[0]], prossimo: 'b|U2', minuti: 6, righe: [R('b', 1, 'Mitosi', 4, 12, 'corso'), R('b', 2, 'Apoptosi', 0, 10, 'coda')] });
  __casi.limite = () => ({ piani: P, limite: '18:40', righe: [R('b', 1, 'Mitosi', 6, 12, 'corso'), R('b', 2, 'Apoptosi', 0, 10, 'coda'), R('f', 1, 'Pressione nei fluidi', 0, 10, 'coda')] });
  __casi.guai = () => ({ piani: [P[0], { ...P[1], manca: 'Il libro di Fisica non si scarica. Il resto va avanti. File non trovato.' }], prossimo: 'b|U4', minuti: 9, righe: [R('b', 1, 'Membrana plasmatica', 9, 12, 'corso', { esce: 'pausa' }), R('b', 2, 'Apoptosi', 7, 10, 'corta'), R('b', 3, 'Mitosi', 3, 12, 'pausa'), R('b', 4, 'Meiosi', 0, 12, 'coda'), R('b', 5, 'Trascrizione', 1, 12, 'errore', { motivo: 'Testo troppo lungo' }), R('b', 6, 'Sintesi', 4, 12, 'tolta'), R('f', 1, 'Lavoro ed energia', 5, 14, 'libro'), R('f', 2, 'Pressione nei fluidi', 0, 10, 'libro')] });
  __casi.fine = () => ({ piani: P, carte: 30, righe: [R('b', 1, 'Mitosi', 12, 12, 'pronta'), R('f', 1, 'Lavoro ed energia', 14, 14, 'pronta')] });
  __casi.uno = () => ({ piani: [P[0]], minuti: 3, righe: [R('b', 1, 'Mitosi', 4, 12, 'corso')] });
  __casi.sessanta = () => ({ piani: [...P, { id: 'c', nome: 'Primo parziale', sotto: 'Chimica' }], prossimo: 'b|U3', minuti: 200, righe: Array.from({ length: 60 }, (_, i) => R('bfc'[Math.floor(i / 20)], i + 1, 'Argomento con un titolo di lunghezza normale ' + (i + 1), i < 2 ? 3 : 0, 12, i < 2 ? 'corso' : 'coda')) });
  window.__apri = (c, x = {}) => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); document.querySelectorAll('dialog').forEach(d => d.remove()); const s = k => r => __fatto.push(k + ' ' + (r && r.titolo || r || '')); __fatto.length = 0;
    window.__v = CodaRami.crea({ prima: s('prima'), pausa: s('pausa'), riprendi: s('riprendi'), togli: s('togli'), libro: s('libro'), ferma: s('ferma'), riparti: s('riparti'), aggiungi: s('aggiungi'), torna: s('torna') }); foglio({ titolo: 'Coda dei quiz', corpo: __v.el, senzaBozza: true }); window.__d = { ...__casi[c](), ...x }; __v.mostra(__d); }; }"""
T = "() => document.querySelector('.cd').innerText"
GRUPPI = "() => [...document.querySelectorAll('section.cr-g')].map(g => [(g.querySelector('h3, summary').firstChild.textContent), g.querySelectorAll('.cr-r').length])"
MENU = "() => [...document.querySelectorAll('.lungo-menu .lungo-voce')].map(x => x.querySelector('.lungo-t').textContent + (x.matches('.pericolo') ? '!' : ''))"
MALE = """() => { const d = [...document.querySelectorAll('dialog[open]')].pop(), o = [], z = d.querySelector('.foglio').getBoundingClientRect(), cv = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
  const px = s => { cv.fillStyle = '#fff'; cv.fillRect(0, 0, 1, 1); for (const c of s) { cv.fillStyle = c; cv.fillRect(0, 0, 1, 1); } const v = [...cv.getImageData(0, 0, 1, 1).data].slice(0, 3).map(x => (x /= 255) <= .04045 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4); return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]; };
  for (const e of d.querySelectorAll('.cd *')) { const b = e.getBoundingClientRect(), g = getComputedStyle(e), t = e.textContent.slice(0, 30); if (!b.width || !b.height) continue; if (e.matches('button, summary') && (b.height < 43.5 || b.width < 43.5)) o.push('piccolo ' + t + Math.round(b.height));
    if (b.right > z.right + 1 || b.left < z.left - 1) o.push('fuori ' + t); if (e.scrollWidth > e.clientWidth + 1 && g.display !== 'inline' && !e.ownerSVGElement) o.push('tagliato ' + t);
    if (![...e.childNodes].some(n => n.nodeType === 3 && n.data.trim())) continue; const f = parseFloat(g.fontSize) * (e.ownerSVGElement ? e.ownerSVGElement.getBoundingClientRect().width / 200 : 1); if (f < 12.99) o.push('minuto ' + t + ' ' + f.toFixed(1));
    const s = []; for (let p = e; p; p = p.parentElement) s.unshift(getComputedStyle(p).backgroundColor); const a = px(s), c = px([...s, e.ownerSVGElement ? g.fill : g.color]), k = (Math.max(a, c) + .05) / (Math.min(a, c) + .05); if (k < 4.5) o.push('contrasto ' + t + ' ' + k.toFixed(2)); } return o.slice(0, 5); }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce', device_scale_factor=2 if FOTO else 1); chiudi_rete(ctx, forza=True)
    g = ctx.new_page(); g.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar')
    g.evaluate("async () => { await caricaChunk('rami.js', () => typeof Rami !== 'undefined'); localStorage.setItem('imc-rami', '1'); vai('studio'); }"); g.evaluate(AVVIO)
    apri = lambda c, x={}: g.evaluate('([c, x]) => __apri(c, x)', [c, x]); txt = lambda: g.evaluate(T)
    def menu(titolo):
        g.locator('button.cr-r', has=g.locator('b', has_text=titolo)).first.click(); g.wait_for_selector('.lungo-menu'); return g.evaluate(MENU)
    def via(): g.keyboard.press('Escape'); g.wait_for_selector('.lungo-menu', state='detached')
    # V1
    apri('dodici'); v = g.evaluate(GRUPPI); ok(v == [['Adesso', 2], ['Biologia', 4], ['Fisica', 5], ['Pronti', 1]] and 'e altre' not in txt(), 'V1 dodici argomenti tutti in elenco, per piano, «Adesso» in cima', v); ok('Biologia, 7 di 12, scrivo le domande' in txt(), 'V1 chi genera dice di quale piano è')
    apri('due'); ok(g.evaluate(GRUPPI) == [['Adesso', 1], ['Da fare', 1]] and 'Biologia' not in txt(), 'V1 un piano solo: nessun nome', txt())
    # V2
    apri('dodici'); m = menu('Lavoro ed energia'); ok(m == ['Fai prima', 'Metti in pausa', 'Togli dalla coda'], 'V2 chi aspetta', m); ok('Le 5 domande già pronte restano nel quiz' in g.inner_text('.lungo-menu'), 'V2 «Togli» dice che le domande restano'); g.locator('.lungo-voce', has_text='Fai prima').click(); g.wait_for_function('() => __fatto.length'); ok(g.evaluate('__fatto') == ['prima Lavoro ed energia'], 'V2 la voce arriva a chi chiama, sull’argomento giusto', g.evaluate('__fatto'))
    m = menu('Mitosi'); ok(m == ['Metti in pausa', 'Togli dalla coda'] and 'Finisce le domande iniziate' in g.inner_text('.lungo-menu'), 'V2 chi genera: a fine lotto', m); via(); m = menu('Apoptosi'); ok(m == ['Metti in pausa', 'Togli dalla coda'], 'V2 il prossimo: niente «Fai prima»', m); via()
    m = menu('Meiosi'); ok('Non ha ancora domande: puoi rimetterlo quando vuoi' in g.inner_text('.lungo-menu'), 'V2 «Togli» senza domande lo dice'); via()
    apri('guai'); ms = [menu(t) for t in ('Membrana plasmatica',) ]; via(); ms += [menu('Apoptosi')]; via(); ms += [menu('Mitosi')]; via(); ms += [menu('Trascrizione')]; via(); ms += [menu('Lavoro ed energia')]; via()
    ok(ms == [['Riprendi', 'Togli dalla coda'], ['Riprova', 'Togli dalla coda'], ['Riprendi', 'Togli dalla coda'], ['Riprova', 'Togli dalla coda'], ['Riprova il libro', 'Togli dalla coda']], 'V2 chi si ferma, corto, in pausa, errore, libro', ms)
    t = txt(); ok(all(x in t for x in ('9 di 12, finisco le domande iniziate', '7 di 10. Da queste pagine non escono altre domande valide', '1 di 12. Testo troppo lungo', 'Il libro di Fisica non si scarica. Il resto va avanti. File non trovato.', 'In pausa, 3 di 12')), 'V2 ogni stato detto a parole', t)
    g.locator('[data-k=libro-f]').click(); ok(g.evaluate('__fatto') == ['libro f'], 'V2 «Riprova» del libro vale per il piano', g.evaluate('__fatto'))
    # V3
    for c in ('dodici', 'guai', 'sessanta', 'due'): apri(c); n = txt().lower().count('il prossimo'); ok(n == 1, 'V3 «Il prossimo» una volta sola: ' + c, n)
    apri('dodici', {'prossimo': None}); ok('prossimo' not in txt().lower(), 'V3 non certo: non si scrive'); apri('dodici', {'prossimo': 'f|U3'}); ok('Il prossimo, 10 domande' in g.locator('[data-riga="f|U3"]').inner_text(), 'V3 controprova: segue chi chiama, non l’ordine a schermo')
    apri('limite'); t = txt(); ok('Riprendo da solo alle 18:40' in t and 'Adesso' not in t and 'leggo' not in t and 'prossimo' not in t.lower(), 'V3 al limite dell’AI nessuno risulta generare', t)
    g.evaluate("() => { __d.righe.forEach(r => { r.stato = 'pausa'; }); delete __d.limite; __d.ferma = true; __v.mostra(__d); }"); t = txt(); ok('Coda in pausa' in t and 'Riprendi tutto' in t and 'Adesso' not in t, 'V3 ferma: lo dice, e si riprende', t)
    # V4
    N = "() => [...document.querySelectorAll('.cd-anello text')].map(x => x.textContent).join(' ')"; apri('dodici'); n0 = g.evaluate(N); g.evaluate("() => { Object.assign(__d.righe[3], { stato: 'tolta' }); __d.prossimo = 'b|U5'; __v.mostra(__d); }"); n1 = g.evaluate(N); ok([n0, n1] == ['32 di 140 pronte', '32 di 136 pronte'], 'V4 chi è tolto lascia nell’anello le sue pronte', [n0, n1])
    g.evaluate("() => { __d.righe[4].stato = 'tolta'; __v.mostra(__d); }"); ok(g.evaluate(N) == '32 di 124 pronte' and g.locator('[data-riga="b|U5"]').count() == 0, 'V4 tolto senza domande: sparisce', g.evaluate(N))
    apri('fine'); ok('26 domande pronte e 30 flashcard su 2 argomenti' in txt() and 'Torna al piano' in txt(), 'V4 la fine', txt())
    # V5
    F = "() => document.activeElement.dataset.riga || document.activeElement.dataset.k || document.activeElement.tagName"; apri('dodici'); g.focus('[data-riga="f|U2"]'); g.evaluate("() => { __d.righe[1].stato = 'pronta'; __d.righe[1].pronte = 12; __d.righe[3].stato = 'corso'; __d.prossimo = 'b|U5'; __v.mostra(__d); }"); ok(g.evaluate(F) == 'f|U2', 'V5 il fuoco resta mentre la coda va avanti', g.evaluate(F))
    g.evaluate("() => { __d.righe[8].stato = 'tolta'; __v.mostra(__d); }"); ok(g.evaluate(F) == 'f|U3', 'V5 dopo «Togli» il fuoco va alla riga dopo', g.evaluate(F)); g.keyboard.press('Enter'); g.wait_for_selector('.lungo-menu'); ok(g.evaluate(MENU)[0] == 'Fai prima', 'V5 da tastiera si apre il menu'); via(); ok(g.evaluate(F) == 'f|U3', 'V5 Esc riporta il fuoco alla riga', g.evaluate(F))
    apri('sessanta'); salto = g.evaluate("""() => { const sc = document.querySelector('.cd').closest('.foglio-corpo'), r = document.querySelector('[data-riga="f|U30"]'); sc.scrollTop += r.getBoundingClientRect().top - 300; const y = r.getBoundingClientRect().top, o = [y];
      for (let i = 2; i < 8; i++) { __d.righe[i].stato = 'corso'; __d.righe[i - 2].stato = 'pronta'; __d.righe[i - 2].pronte = 12; __v.mostra(__d); o.push(r.getBoundingClientRect().top - y); } return o; }"""); ok(abs(salto[0] - 300) < 2 and max(map(abs, salto[1:])) <= 1, 'V5 ciò che si legge non salta con sei avanzamenti', salto)
    # V5 dove i testi vanno a capo (testo grande, caratteri più larghi): chi comincia a lavorare prende una riga in più, e la testata cambia altezza. La CI del 01/01 lo vedeva e qui no: 18,5 px a ogni avanzamento
    for nome, scala, largo in (('testo 1,3', 1.3, 0), ('caratteri larghi', 1, 2.5), ('testo 1,3 e caratteri larghi', 1.3, 2.5)):
        g.evaluate("([s, l]) => { document.documentElement.style.setProperty('--scala', s); document.head.append(Object.assign(document.createElement('style'), { id: 'largo', textContent: '.cd { letter-spacing: ' + l + 'px; }' })); }", [scala, largo]); apri('sessanta')
        m = g.evaluate("""() => { const sc = document.querySelector('.cd').closest('.foglio-corpo'), r = document.querySelector('[data-riga="f|U30"]'); for (let i = 0; i < 3; i++) sc.scrollTop += (r.getBoundingClientRect().top - 300) / zoomDi(r); const y = r.getBoundingClientRect().top, o = { inizio: y, avanza: [], stessa: [], alte: 0 };
          const alt = k => document.querySelector('[data-riga="' + k + '"]').offsetHeight, va = (dove, k) => { const h = alt(k); __v.mostra(__d); if (alt(k) !== h) o.alte++; o[dove].push(r.getBoundingClientRect().top - y); };
          for (let i = 2; i < 8; i++) { __d.righe[i].stato = 'corso'; __d.righe[i].fase = 'scrivo le domande'; __d.righe[i - 2].stato = 'pronta'; __d.righe[i - 2].pronte = 12; va('avanza', __d.righe[i].chiave); }
          for (const f of ['leggo', 'scrivo le domande e poi controllo le domande sulle pagine del libro', 'leggo']) { __d.righe[7].fase = f; va('stessa', __d.righe[7].chiave); }
          for (const n of ['Non riesco a sincronizzare: se generi anche su un altro dispositivo, le stesse domande mancanti si aggiungono due volte.', '']) { __d.nota = n; va('stessa', __d.righe[7].chiave); } return o; }""")
        ok(m['alte'] >= 2 and abs(m['inizio'] - 300) < 2 and max(map(abs, m['avanza'] + m['stessa'])) <= 1, 'V5 %s: righe che vanno a capo e testata che cambia non spostano ciò che si legge (%d righe cambiano altezza)' % (nome, m['alte']), m)
        g.evaluate("() => { document.getElementById('largo').remove(); document.documentElement.style.removeProperty('--scala'); }")
    # V6
    cdp = ctx.new_cdp_session(g); cdp.send('Emulation.setCPUThrottlingRate', {'rate': 4}); ms = []
    for _ in range(7): ms.append(g.evaluate("() => { document.querySelectorAll('dialog').forEach(d => d.remove()); const t = performance.now(); __apri('sessanta'); document.querySelector('.cd').offsetHeight; return performance.now() - t; }"))
    agg = g.evaluate("() => { const t = performance.now(); for (let i = 0; i < 20; i++) { __d.righe[0].pronte = 3 + i % 9; __v.mostra(__d); document.querySelector('.cd').offsetHeight; } return (performance.now() - t) / 20; }"); cdp.send('Emulation.setCPUThrottlingRate', {'rate': 1}); ms.sort()
    ok(ms[3] < 200, 'V6 60 argomenti a CPU 4x: mediana %.0f ms, massimo %.0f su 7; un avanzamento %.1f ms' % (ms[3], ms[-1], agg), ms)
    # V7
    male = []; n = 0
    for w, hh in ((320, 640), (360, 780), (820, 1180), (1180, 820)):
        g.set_viewport_size({'width': w, 'height': hh})
        for tema in ('chiaro', 'scuro'):
            for sc in (1, 1.3):
                g.evaluate("([t, s]) => { Stato.salva({ ...imp(), tema: t }, true); applicaTema(); document.documentElement.style.setProperty('--scala', s); }", [tema, sc])
                for c in ('uno', 'dodici', 'guai', 'limite', 'sessanta'):
                    apri(c); n += 1; m = g.evaluate(MALE); m and male.append((w, tema, sc, c, m))
                    if FOTO and (c, w, sc) in (('dodici', 360, 1), ('guai', 360, 1.3), ('dodici', 820, 1), ('dodici', 1180, 1)): g.screenshot(path=os.path.join(FOTO, 'coda-%s-%s-%s-%s.png' % (c, w, tema, sc)))
    ok(not male, 'V7 %d combinazioni: 44 px, niente tagliato né fuori, testo e contrasto' % n, male[:4])
    # V8: dai lavori veri alle righe. Due piani con gli stessi codici; «il prossimo» è quello del motore, non il primo a schermo
    v = g.evaluate("""async () => { await caricaChunk('strumenti-quiz.js', () => typeof CodaQuiz !== 'undefined');
      const d = n => Array.from({ length: n }, (_, i) => ({ id: 'd' + i })), l = (id, pianoId, microstep, stato, n, x = {}) => ({ id, stato, risultati: d(n), revisioni: [], ultimoErrore: null, ...x, specifica: { pianoId, microstep, quantita: 10, ...(x.specifica || {}) } });
      const G = (id, materia, ids, x = {}) => ({ p: { id, titolo: 'Piano ' + id, materia }, ids: new Set(ids), unita: new Map(ids.map(i => [i, { titolo: id + i }])), cop: new Map(), quote: new Map(ids.map(i => [i, { quantita: 10 }])), ...x });
      const gruppi = [G('b', 'Biologia', ['U1', 'U2', 'U3', 'U4', 'U5']), G('f', 'Fisica', ['U1', 'U2', 'U3']), G('c', 'Fisica', ['U1', 'U2'], { errore: 'File non trovato.', cop: new Map([['U2', { pronte: 10 }]]) })];
      const lavori = [l('1', 'b', 'U1', 'in_esecuzione', 3), l('2', 'b', 'U2', 'in_pausa', 4), l('3', 'b', 'U3', 'in_pausa', 2), l('4', 'b', 'U4', 'completato', 6), l('5', 'b', 'U5', 'in_coda', 4, { specifica: { quantita: 4, serve: 10 } }), l('6', 'f', 'U1', 'in_coda', 0, { prioritaIl: 5 }), l('7', 'f', 'U2', 'annullato', 5), l('8', 'f', 'U3', 'in_pausa', 1, { ultimoErrore: 'Quattro risposte di fila inutilizzabili: x' })];
      const o = { gruppi, lavori, inVolo: new Set(['3']), primo: '6', pronte: l => CodaQuiz.valideDi(l.risultati, l.revisioni), fase: () => 'scrivo le domande' }, r = CodaRami.dati(o), s = CodaRami.dati({ ...o, primo: undefined }), m = CodaRami.dati({ ...o, lavori: [], gruppi: [gruppi[0]] });
      return { st: r.righe.map(x => x.chiave + ':' + x.stato + (x.esce ? '>' + x.esce : '') + ' ' + x.pronte + '/' + x.serve), primo: r.prossimo, senza: s.prossimo === undefined, piani: r.piani.map(p => p.nome + '/' + (p.sotto || '')), manca: [...new Set(m.righe.map(x => x.stato + '/' + x.motivo))] }; }""")
    ok(v['st'] == ['b|U1:corso 3/10', 'b|U2:pausa 4/10', 'b|U3:corso>pausa 2/10', 'b|U4:corta 6/10', 'b|U5:coda 4/10', 'f|U1:coda 0/10', 'f|U2:tolta 5/10', 'f|U3:errore 1/10', 'c|U1:libro 0/10', 'c|U2:pronta 10/10'], 'V8 dieci argomenti di tre piani, ognuno col suo stato vero', v['st'])
    ok(v['primo'] == 'f|U1' and v['senza'], 'V8 «Il prossimo» è quello che dice il motore, anche di un altro piano; se non è certo non c’è', v)
    ok(v['piani'] == ['Biologia/', 'Fisica/Piano f', 'Fisica/Piano c'] and v['manca'] == ['errore/Non è entrato in coda'], 'V8 due piani della stessa materia si distinguono; chi non è in coda non risulta in attesa', v)
    b.close()
print('CODA RAMI: ' + ('TUTTO OK' if not err else '%d ERRORI' % len(err))); sys.exit(1 if err else 0)
