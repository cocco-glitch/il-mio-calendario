"""
«A lezione con Wind», blocco L2 — domande e padronanza (15/12/2026, scheda docs/scouting/2026-12-15-lezione-con-wind.md, D2/D3).
Chromium 360 px su dist-artefatto/, `sample` finto del visore. Nessun servizio vero: Claude, Drive e il libro sono simulati.
- domande dalla risposta di Claude, a 0 token: 2-5 a scelta multipla valide (la giusta tra le opzioni, anche data come lettera),
  le non valide scartate, opzioni senza doppioni e in ordine stabile ma non sempre con la giusta in testa, «perché…?» in fondo;
- per ogni schermata una chiamata `default` (Manuale escluso) con le pagine del concetto; prima la risposta, poi la soluzione;
- sbagliata: rossa, scossa e detta a parole, la giusta evidenziata, la spiegazione con la linguetta «p. N»; giusta: spunta;
- «perché…?» a risposta libera giudicata da Claude (una chiamata), con la risposta attesa dal libro;
- Wind consiglia quando il concetto ha 1 giusta, «Avanti» sempre attivo; domande non pronte → «Prova di nuovo»;
- esiti nel record della lezione (ripresi senza nuove chiamate) e, a «Fine», in Cattura.salva sulla scheda (verifica: padronanza
  `con:` per concetto, il punteggio della scheda non cambia), una volta sola; senza scheda resta tutto nella lezione e lo dice.
"""
import json, os, subprocess
from playwright.sync_api import sync_playwright
from comune import servi, MASCOTTE_SPENTA, attesa, fermo, provate

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
subprocess.run(['git', 'checkout', '-q', 'studio/pacchetti'], cwd=RAD, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

STAT = ['A sampling distribution is the distribution of a statistic over all possible samples of the same size drawn from a population.',
        'The central limit theorem states that the sampling distribution of the mean approaches a normal distribution as sample size grows.',
        'The standard error is the standard deviation of the sampling distribution; it shrinks with the square root of the sample size.']
D1 = {'domande': [
    {'q': 'Che cos\'è una distribuzione campionaria?', 'opts': ['La distribuzione di una statistica tra tutti i campioni possibili', 'La distribuzione dei dati di un solo campione', 'La distribuzione della popolazione', 'Un campione molto grande'],
     'giusta': 'La distribuzione di una statistica tra tutti i campioni possibili', 'spieg': 'È la definizione del libro [p. 1].'},
    {'q': 'I campioni hanno…', 'opts': ['dimensioni diverse', 'la stessa dimensione', 'una sola unità', 'dimensioni diverse'], 'giusta': 'B', 'spieg': 'Stessa dimensione [p. 1].'},
    {'q': 'Domanda senza la giusta tra le opzioni', 'opts': ['a', 'b', 'c'], 'giusta': 'd'}],
    'perche': {'q': 'Perché una statistica ha una distribuzione?', 'attesa': 'Perché il suo valore cambia da un campione all\'altro [p. 1].'}}
D2 = {'domande': [
    {'q': 'Cosa dice il teorema del limite centrale?', 'opts': ['La media dei campioni tende a una normale', 'La varianza cresce con n', 'Ogni campione è normale', 'Nulla sulla media'],
     'giusta': 'La media dei campioni tende a una normale', 'spieg': 'Lo dice il teorema [p. 2].'},
    {'q': 'L\'errore standard al crescere di n…', 'opts': ['cala', 'cresce', 'resta uguale', 'si annulla'], 'giusta': 'cala', 'spieg': 'Cala con la radice di n [p. 3].'}],
    'perche': {'q': 'Perché l\'errore standard cala?', 'attesa': 'Perché medie di campioni più grandi variano meno [p. 3].'}}

SAMPLE = """window.__chiamate = []; window.__failDom = 0; window.claude = { use: async c => c !== 'sample' ? null : async (turni, o) => {
  const p = turni.map(t => t.content).join('\\n'); window.__chiamate.push({ p, tier: o.modelTier });
  let t;
  if (p.includes('Dividi queste pagine')) t = JSON.stringify({ concetti: [{ titolo: 'Sampling distribution', pagine: ['1'] }, { titolo: 'Central limit theorem, standard error', pagine: ['2', '3'] }] });
  else if (p.includes('Riscrivi SOLO le opzioni')) t = JSON.stringify({ domande: JSON.parse(p.slice(p.indexOf('[{"q":'), p.lastIndexOf(']') + 1)).map(d => ({ opts: d.opts.map(o => o === d.giusta ? o : o + ' secondo una lettura diversa e incompleta'), giusta: d.giusta })) });   // L4-a: riparazione finta riuscita
  else if (p.includes('domande di verifica')) {
    if (window.__failDom > 0) { window.__failDom--; throw Object.assign(new Error('rete assente'), { code: 'network' }); }
    t = JSON.stringify(p.includes('«Sampling distribution»') ? %s : %s);
  } else if (p.includes('ha sbagliato')) { await new Promise(r => setTimeout(r, 400)); t = 'Rispiegazione del punto [p. 1].'; }   // L3 (test proprio: lezione_ripara.py)
  else if (p.includes('Valuta la risposta')) t = JSON.stringify(/varia/.test(p) ? { ok: true, commento: 'Hai colto l\\'idea centrale.' } : { ok: false, commento: 'Manca il motivo: il valore cambia tra i campioni.' });
  else if (p.includes('«Sampling distribution»')) t = 'Una distribuzione campionaria descrive come varia una statistica tra i campioni [p. 1].';
  else t = 'La media dei campioni tende a una normale [p. 2].\\n\\nL\\'errore standard cala con la radice di n [p. 3].';
  return { text: t, modelTierApplied: o.modelTier, modelApplied: null }; } };""" % (json.dumps(provate(D1, 'Una distribuzione campionaria descrive come varia una statistica tra i campioni')), json.dumps(provate(D2, 'La media dei campioni tende a una normale', "L'errore standard cala con la radice di n")))
DOM = "window.__chiamate.filter(c => c.p.includes('domande di verifica')).length"
ULT = "(() => { const c = window.__chiamate.filter(c => c.p.includes('domande di verifica')); return c[c.length - 1]; })()"

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(SAMPLE); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    # una scheda dello Studio (corso proprio, come in preparazione.py): la lezione aperta da lì aggiorna la sua padronanza
    pg.evaluate("""() => Stato.salva({ id: 'pk-lz-corso', type: 'pacchetto', updatedAt: 0, contenuto: { tipo: 'step', id: 'lz-corso', step: 98, titolo: 'Corso lezione',
      aggiornato: '', proprio: true, risorse: { libri: {}, quiz: {} }, materie: [{ m: 'S', nome: 'Statistica', libro: '', sottostep: [{ k: 'S98.1', n: '98.1',
      titolo: 'Distribuzioni', posizione: '', microstep: [{ n: '98.1.1', schede: [{ id: 'lz-sk-1', titolo: 'Distribuzioni campionarie', pagine: '1–3' }] }] }] }] } }, true)""")
    pg.wait_for_function("() => !!trovaScheda('lz-sk-1')", timeout=10000)
    pg.evaluate("""(s) => Promise.all([Stato.salva({ id: 'lz-stat', type: 'libro', updatedAt: 0, nome: 'Statistics sample', materia: 'Statistics', fonte: 'auto', mappa: null,
        pdf: [{ nome: 'stat.pdf', id: 'locale-lzstat', versione: 'v1', pagine: 3 }] }), TestoPdf.inCache('bib:locale-lzstat', 'eol', s)])""", STAT)
    pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined').then(caricaMotoreStudio).then(() => caricaChunk('testo-wind.js', () => typeof TestoWind !== 'undefined')).then(() => caricaChunk('studio-verifica.js', () => typeof Numeri !== 'undefined'))")
    pg.evaluate("() => { window.__cat = []; const o = Cattura.salva; Cattura.salva = (...a) => { window.__cat.push(JSON.parse(JSON.stringify(a.slice(0, 2)))); return o(...a); }; }")

    # 1. domande dalla risposta di Claude, a 0 token
    d = pg.evaluate("(j) => [DomandeLezione.da(j), DomandeLezione.da(j), DomandeLezione.da({ domande: Array.from({ length: 8 }, (_, i) => ({ q: 'D' + i, opts: ['x', 'y', 'z'], giusta: 'y' })) }), DomandeLezione.da('niente')]", D1)
    a, a2, tante, vuote = d
    ok(len(a) == 3 and [x.get('perche') is True for x in a] == [False, False, True], 'domandeDa: 2 a scelta valide + «perché» in fondo, la non valida scartata (%s)' % [x['q'][:20] for x in a])
    ok(a[1]['giusta'] == 'la stessa dimensione' and len(a[1]['opts']) == 3, 'domandeDa: giusta data come lettera riparata, opzione doppia tolta (%s)' % a[1])
    ok(a[0]['opts'] == a2[0]['opts'] and set(a[0]['opts']) == set(D1['domande'][0]['opts']), 'domandeDa: opzioni in ordine stabile, nessuna persa')
    ok(any(x['opts'][0] != x['giusta'] for x in tante), 'domandeDa: la giusta non sta sempre in testa')
    ok(len(tante) == 5 and vuote == [], 'domandeDa: al massimo 5 a scelta; risposta senza JSON → nessuna domanda')
    v = pg.evaluate("() => DomandeLezione.da({ domande: [{ q: 'Quanto vale v_o?', opts: ['v_o = 0', 'x_0', 't_{0}'], giusta: 'v_o = 0', spieg: 'v_o è la velocità iniziale' }] })[0]")
    ok(v['q'] == 'Quanto vale v₀?' and v['giusta'] == 'v₀ = 0' and v['giusta'] in v['opts'] and 't₀' in v['opts'] and v['spieg'].startswith('v₀'), 'domandeDa: «v_o», «x_0», «t_{0}» → «v₀», «x₀», «t₀» in domanda, opzioni, giusta e spiegazione (%s)' % v)
    ok(a[2]['giusta'].startswith('Perché il suo valore cambia'), 'domandeDa: la risposta attesa del «perché» resta per il confronto')

    # 2. lezione legata alla scheda: domande sotto la spiegazione, una chiamata `default` con le pagine del concetto
    pg.evaluate("() => { Lezione.apri('lz-stat', [1, 2, 3], { titolo: 'Distribuzioni', voce: 'lz-sk-1' }); }")
    pg.wait_for_selector('.lz-dom .lz-q', timeout=10000)
    ok(pg.evaluate(DOM) == 1, 'domande: una chiamata per la schermata')
    c = pg.evaluate(ULT)
    ok(c['tier'] == 'default' and 'Solo JSON' in c['p'] and STAT[0][:40] in c['p'] and STAT[2][:40] not in c['p'], 'domande: livello default, JSON, solo le pagine del concetto')
    ok('dopo il verdetto: non dire se è giusto o sbagliato' in c['p'] and pg.evaluate("carattereWind('nota')") in c['p'] and pg.evaluate("carattereWind('errore')") not in c['p'], '«spieg» con il carattere ma senza verdetto: la legge anche chi ha risposto giusto')
    ok(pg.locator('.lz-dom h3').inner_text().strip() == 'Verifica', 'sezione «Verifica» sotto la spiegazione')
    q = pg.locator('.lz-dom .lz-q')
    ok(q.count() == 3 and q.nth(0).locator('.qz-opz-b').count() == 4 and q.nth(2).locator('textarea').count() == 1, 'domande: 2 a scelta (4 e 3 opzioni) + «perché» con campo libero')
    ok(pg.locator('.lz-dom .qz-box').count() == 0 and pg.locator('.lz-dom').inner_text().find('È la definizione') < 0, 'prima la risposta: nessuna soluzione visibile')
    ok(pg.locator('.lz-nav .btn', has_text='Avanti').is_enabled(), '«Avanti» attivo anche senza risposte')

    # 3. sbagliata: rossa, scossa, detta a parole; la giusta evidenziata; spiegazione con la linguetta
    q0 = q.nth(0)
    pg.evaluate("() => { window.__anim = []; document.addEventListener('animationstart', e => window.__anim.push(e.animationName), true); }")
    q0.locator('.qz-opz-b', has_text='La distribuzione della popolazione').click()
    ok(q0.locator('.qz-opz-b.ko').count() == 1 and q0.locator('.qz-opz-b.ok', has_text='tutti i campioni possibili').count() == 1, 'sbagliata: la scelta in rosso, la giusta evidenziata')
    ok(attesa(lambda: pg.wait_for_function("() => window.__anim.includes('scossa') && window.__anim.includes('evidenzia')", timeout=3000)), 'sbagliata: scossa sulla scelta ed evidenziatore sulla giusta')
    ok(q0.locator('.qz-verdetto').inner_text().startswith('Sbagliata'), 'sbagliata detta a parole (%s)' % q0.locator('.qz-verdetto').inner_text())
    ok(q0.locator('.qz-box button.linguetta', has_text='p. 1').count() == 1, 'soluzione con la linguetta «p. 1» che apre il libro')
    ok(q0.locator('.qz-opz-b:not([disabled])').count() == 0, 'risposta data: opzioni ferme')
    ok('verificato' not in pg.locator('.lz-consiglio').inner_text(), 'nessun consiglio di proseguire senza una giusta')

    # 4. giusta: spunta disegnata; Wind consiglia di proseguire
    q1 = q.nth(1)
    q1.locator('.qz-opz-b', has_text='la stessa dimensione').click()
    ok(q1.locator('.qz-opz-b.ok .qz-spunta').count() == 1 and q1.locator('.qz-verdetto').inner_text().startswith('Giusta'), 'giusta: spunta e «Giusta»')
    ok('Concetto verificato' in pg.locator('.lz-consiglio').inner_text(), 'Wind consiglia di proseguire con 1 giusta (%s)' % pg.locator('.lz-consiglio').inner_text())

    # 5. «perché…?» a risposta libera giudicata da Claude
    q2 = q.nth(2)
    q2.locator('textarea').fill('Perché la statistica varia da un campione all\'altro')
    q2.get_by_role('button', name='Controlla').click()
    pg.wait_for_function("() => !!document.querySelectorAll('.lz-dom .lz-q')[2].querySelector('.qz-verdetto')", timeout=5000)
    g = [x for x in pg.evaluate("window.__chiamate") if 'Valuta la risposta' in x['p']]
    ok(len(g) == 1 and 'varia da un campione' in g[0]['p'] and 'Perché il suo valore cambia' in g[0]['p'] and g[0]['tier'] == 'default', 'perché: una chiamata con la risposta e quella attesa dal libro')
    ok(q2.locator('.qz-verdetto').inner_text().startswith('Giusta') and 'idea centrale' in q2.inner_text() and 'Risposta attesa' in q2.inner_text(), 'perché: giudizio, commento e risposta attesa')
    ok(pg.evaluate("document.documentElement.scrollWidth <= 360"), '360 px senza scorrimento laterale')
    os.makedirs(os.path.join(RAD, 'test', 'artifacts'), exist_ok=True)
    # (Chromium senza schermo fa avanzare le animazioni solo quando disegna: si aspetta la fine con il polling a fotogrammi)
    pg.wait_for_function(fermo('.lz-dom', sotto=True), timeout=3000)
    q1.scroll_into_view_if_needed()
    pg.screenshot(path=os.path.join(RAD, 'test', 'artifacts', 'lezione_l2.png'))
    q2.scroll_into_view_if_needed(); pg.screenshot(path=os.path.join(RAD, 'test', 'artifacts', 'lezione_l2_perche.png'))
    sp = pg.evaluate("(() => { const s = document.querySelector('.lz-dom .qz-spunta').getBoundingClientRect(), b = document.querySelector('.lz-dom .qz-opz-b.ok').getBoundingClientRect(); return [s.left, s.right, b.left, b.right]; })()")
    ok(sp[1] <= sp[3] + 0.5 and sp[3] <= 360, 'spunta dentro il riquadro della risposta (%s)' % sp)
    idl = pg.evaluate("Lezione.tutte()[0].id")
    ok(pg.evaluate("(id) => Lezione.prendi(id).schermate[0].domande.map(d => d.esiti)", idl) == [[0], [1], [1]], 'esiti salvati nel record della lezione')

    # 6. schermata 2: domande non pronte → «Prova di nuovo»
    pg.evaluate("window.__failDom = 1")
    pg.locator('.lz-nav .btn', has_text='Avanti').click()
    pg.wait_for_selector('.lz-dom button:has-text("Prova di nuovo")', timeout=10000)
    ok('non pronte' in pg.locator('.lz-dom').inner_text(), 'domande non pronte dette a parole')
    pg.locator('.lz-dom button', has_text='Prova di nuovo').click()
    pg.wait_for_selector('.lz-dom .lz-q', timeout=10000)
    ok(STAT[2][:40] in pg.evaluate(ULT)['p'], 'schermata 2: domande sulle sue pagine')
    pg.locator('.lz-dom .lz-q').nth(1).locator('.qz-opz-b', has_text='cala').click()

    # 7. «Fine»: esiti in Cattura.salva sulla scheda, verifica → padronanza per concetto
    pg.locator('.lz-nav .btn', has_text='Fine').click()
    pg.wait_for_function("() => window.__cat.length === 1", timeout=5000)
    sk, r = pg.evaluate("window.__cat[0]")
    ok(sk == 'lz-sk-1' and r.get('verifica') is True and r['totale'] == 4 and r['giuste'] == 3 and r['pct'] == 75, 'Fine: Cattura.salva sulla scheda, verifica 3/4 (%s %s/%s)' % (sk, r.get('giuste'), r.get('totale')))
    ok({e['concetto'] for e in r['dettagli']} == {'Sampling distribution', 'Central limit theorem standard error'} and 'Sampling distribution' in r['focus'], 'Fine: ogni esito col suo concetto (focus = concetti della lezione)')
    ok(attesa(lambda: pg.wait_for_function("() => Stato.tutti('memoria').filter(m => m.sk === 'lz-sk-1' && /^con:/.test(m.er || '')).length === 2", timeout=8000)), 'padronanza: 2 concetti aggiornati sulla scheda')
    nota = pg.evaluate("(Studio.prog('lz-sk-1') || {}).nota || ''")
    ok('Lezione ' in nota and 'Verifica concetti' not in nota and '3/4' in nota, 'nota della scheda: «Lezione gg/mm: 3/4», non «Verifica concetti» (%r)' % nota)
    ok(pg.evaluate("(id) => Lezione.prendi(id).schermate.every(s => s.domande.every(d => (d.inviati || 0) === (d.esiti || []).length))", idl), 'esiti segnati come inviati')

    # 8. riaperta: risposte al loro posto, nessuna chiamata nuova; «Fine» di nuovo non rimanda gli stessi esiti
    n0 = pg.evaluate("window.__chiamate.length")
    pg.evaluate("() => { Lezione.apri('lz-stat', [1, 2, 3], { voce: 'lz-sk-1' }); }")
    pg.wait_for_selector('.lz-dom .qz-opz-b.ok', timeout=10000)
    ok(pg.evaluate("window.__chiamate.length") == n0, 'riaperta: risposte e soluzioni senza nuove chiamate')
    pg.locator('.lz-nav .btn', has_text='Fine').click()
    pg.wait_for_selector('.lz', state='detached', timeout=5000)
    ok(pg.evaluate("window.__cat.length") == 1, 'Fine di nuovo: nessun esito inviato due volte')

    # 9. lezione senza scheda: gli esiti restano nella lezione, e lo dice
    pg.evaluate("() => { Lezione.apri('lz-stat', [1], { titolo: 'Solo p. 1', concetti: ['sampling distribution'] }); }")
    pg.wait_for_selector('.lz-dom .lz-q', timeout=10000)
    pg.locator('.lz-dom .lz-q').nth(0).locator('.qz-opz-b', has_text='tende a una normale').click()
    pg.locator('.lz-nav .btn', has_text='Fine').click()
    pg.wait_for_function("() => /scheda di Studio/.test(document.getElementById('avvisi').textContent)", timeout=5000)
    ok(pg.evaluate("window.__cat.length") == 1, 'senza scheda: nessun Cattura.salva, avviso che la padronanza non cambia')
    # 10. (23/12: le domande stanno in testo-wind.js) il file non arriva: la lezione non si apre a metà, lo dice e si riprova; poi domande e «Perché…?» funzionano
    c2 = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); c2.add_init_script(SAMPLE); c2.add_init_script(MASCOTTE_SPENTA)
    c2.route('**/testo-wind.js*', lambda r: r.abort()); p2 = c2.new_page(); p2.on('pageerror', lambda e: perr.append(str(e))); p2.goto(base + 'index.html'); p2.wait_for_selector('.tabbar')
    p2.evaluate("""(s) => Promise.all([Stato.salva({ id: 'l2', type: 'libro', updatedAt: 0, nome: 'Statistics sample', materia: 'Statistics', fonte: 'auto', mappa: null, pdf: [{ nome: 's.pdf', id: 'locale-l2', versione: 'v1', pagine: 1 }] }),
      TestoPdf.inCache('bib:locale-l2', 'eol', s), caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')]).then(() => { Stato.salva({ id: Lezione.idDi('l2', [1]), type: 'lezione', v: 1, updatedAt: 0, fileId: 'l2', pagine: [1], titolo: 'T', materia: 'Statistics', livello: 'media', pos: 0,
      schermate: [{ concetto: 'Sampling', pagine: [1], livello: 'media', testo: 'Una statistica varia [p. 1].', domande: [{ q: 'Quale?', opts: ['a', 'b', 'c'], giusta: 'a', spieg: 'x [p. 1].', esiti: [] }, { q: 'Perché?', giusta: 'Cambia [p. 1].', perche: true, esiti: [] }] }] }); void Lezione.apri('l2', [1]); })""", STAT[:1])
    p2.wait_for_function("() => /Non riesco a preparare la lezione/.test(document.querySelector('.visore')?.textContent || '')"); ok(p2.locator('.lz').count() == 0, 'file mancante: lo dice, niente lezione a metà')
    c2.unroute('**/testo-wind.js*'); p2.locator('.visore .btn', has_text='Prova di nuovo').click(); q = p2.locator('.lz-dom .lz-q'); q.nth(1).wait_for()
    # 11 (26/12). scritta e non ancora corretta: l'app si chiude, la risposta è ancora lì (prima spariva; anche se Wind non riusciva a leggerla)
    q.nth(1).locator('textarea').press_sequentially('La statistica varia'); p2.evaluate("async () => { await Stato.scritto(); }"); p2.reload(); p2.wait_for_selector('.tabbar'); p2.evaluate("caricaChunk('lezione.js', () => typeof Lezione !== 'undefined').then(() => { void Lezione.apri('l2', [1]); })"); q.nth(1).locator('textarea').wait_for()
    r = q.nth(1).locator('textarea').input_value(); ok(r == 'La statistica varia', 'risposta scritta e non corretta: dopo la chiusura è ancora lì (%r)' % r)
    q.nth(1).locator('textarea').fill(''); p2.evaluate("async () => { await Stato.scritto(); }"); D = "() => { const d = Stato.prendi(Lezione.idDi('l2', [1])).schermate[0].domande[1]; return [d.risposta, d.giudizio, (d.esiti || []).length]; }"; r = p2.evaluate(D); ok(r[0] == '' and r[2] == 0, 'svuotata apposta: resta vuota (%s)' % r)
    p3 = c2.new_page(); p3.on('pageerror', lambda e: perr.append(str(e))); p3.goto(base + 'index.html'); p3.wait_for_selector('.tabbar'); p3.evaluate("caricaChunk('lezione.js', () => typeof Lezione !== 'undefined').then(() => { void Lezione.apri('l2', [1]); })"); altra = p3.locator('.lz-dom .lz-q').nth(1).locator('textarea'); altra.fill('Dalla seconda finestra')
    q.nth(1).locator('textarea').fill('La statistica varia'); q.nth(1).locator('.btn', has_text='Controlla').click(); ok(attesa(lambda: q.nth(1).locator('.qz-verdetto.ok').wait_for(timeout=8000)) and p2.evaluate('window.__chiamate.length') == 1, 'tornata la rete: la lezione si apre e Wind giudica il «Perché…?», una chiamata')
    # corretta qui, mentre nell'altra finestra si scrive ancora: testo e giudizio restano insieme
    v = p2.evaluate(D); ok(v[0] == 'La statistica varia' and v[2] == 1, 'corretta: testo, giudizio, un esito (%s)' % v); p3.wait_for_function("g => Stato.prendi(Lezione.idDi('l2', [1])).schermate[0].domande[1].giudizio === g", arg=v[1]); altra.press_sequentially(' e altro'); p3.evaluate("async () => { await Stato.scritto(); }"); r = p3.evaluate(D); ok(r == v, 'scrivere nell’altra finestra non cambia la risposta già corretta (%s → %s)' % (v, r)); c2.close()
    ok(not perr, 'nessun errore di pagina (%s)' % perr[:2])
    b.close()
srv.shutdown()
print('LEZIONE L2: %d controlli falliti' % len(err) if err else 'TUTTO OK lezione domande')
raise SystemExit(1 if err else 0)
