"""
«A lezione con Wind», blocco L3 — riparazione degli errori (16/12/2026, scheda docs/scouting/2026-12-15-lezione-con-wind.md, punto 4).
Chromium 360 px su dist-artefatto/, `sample` finto del visore. Nessun servizio vero: Claude, il libro e la scheda sono simulati.
- risposta sbagliata → Wind rispiega SUBITO solo quel punto con un'altra via: una chiamata `complex` (l'unica della lezione) con
  domanda, scelta, giusta e le sole pagine del concetto; il testo compare mentre arriva, senza il separatore né il JSON;
- nella stessa risposta una variante della domanda (stesso punto, opzioni diverse), messa subito dopo; la variante sbagliata
  non apre un'altra riparazione; tutto resta nella lezione (riaperta: nessuna chiamata) e la variante conta a «Fine»;
- prerequisiti deboli: concetti precedenti della lezione da studiare/consolidare (padronanza `con:` della scheda) → tasto che
  porta alla loro schermata; riparazione fallita → «Prova di nuovo»;
- MemoriaIA `spiegazioni`: il livello scelto vale per la materia alla lezione dopo; i concetti sbagliati e le linee guida
  della memoria entrano nel prompt delle spiegazioni dei concetti simili.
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
D1 = {'domande': [{'q': 'Che cos\'è una distribuzione campionaria?', 'opts': ['Di una statistica tra i campioni', 'Dei dati di un campione', 'Della popolazione', 'Di un campione grande'],
       'giusta': 'Di una statistica tra i campioni', 'spieg': 'Definizione [p. 1].'}, {'q': 'I campioni hanno…', 'opts': ['dimensioni diverse', 'la stessa dimensione', 'una sola unità', 'nessuna'], 'giusta': 'la stessa dimensione', 'spieg': 'Stessa [p. 1].'}]}
D2 = {'domande': [{'q': 'Cosa dice il teorema del limite centrale?', 'opts': ['La media dei campioni tende a una normale', 'La varianza cresce con n', 'Ogni campione è normale', 'Nulla sulla media'],
       'giusta': 'La media dei campioni tende a una normale', 'spieg': 'Lo dice il teorema [p. 2].'},
      {'q': 'L\'errore standard al crescere di n…', 'opts': ['cala', 'cresce', 'resta uguale', 'si annulla'], 'giusta': 'cala', 'spieg': 'Cala con la radice di n [p. 3].'}]}
VAR = {'q': 'Se raccogli molte medie di campioni grandi, che forma prende il loro istogramma?', 'opts': ['Una campana (normale)', 'Una retta', 'Una forma uniforme', 'Dipende solo dalla popolazione'],
       'giusta': 'Una campana (normale)', 'spieg': 'È il teorema del limite centrale [p. 2].'}
RIP = 'Pensa a tirare un dado tante volte e a fare la media ogni 30 lanci: le medie si ammucchiano a campana [p. 2].\n\n===\n' + json.dumps(VAR)

SAMPLE = """window.__chiamate = []; window.__failRip = 0; window.__tieni = false; window.__via = null; window.claude = { use: async c => c !== 'sample' ? null : async (turni, o) => {
  const p = turni.map(t => t.content).join('\\n'); window.__chiamate.push({ p, tier: o.modelTier });
  let t;
  if (p.includes('Dividi queste pagine')) t = JSON.stringify({ concetti: [{ titolo: 'Sampling distribution', pagine: ['1'] }, { titolo: 'Central limit theorem', pagine: ['2', '3'] }] });
  else if (p.includes('Riscrivi SOLO le opzioni')) t = JSON.stringify({ domande: JSON.parse(p.slice(p.indexOf('[{"q":'), p.lastIndexOf(']') + 1)).map(d => ({ opts: d.opts.map(o => o === d.giusta ? o : o + ' secondo una lettura diversa e incompleta'), giusta: d.giusta })) });   // L4-a: riparazione finta riuscita
  else if (p.includes('domande di verifica')) t = JSON.stringify(p.includes('«Sampling distribution»') ? %s : %s);
  else if (p.includes('ha sbagliato')) {
    if (window.__failRip > 0) { window.__failRip--; throw Object.assign(new Error('rete assente'), { code: 'network' }); }
    t = %s;
    if (o.onText) { o.onText({ text: 'Thinking...', delta: '' }); o.onText({ text: t.slice(0, 40), delta: t.slice(0, 40) }); }
    if (window.__tieni) await new Promise(r => { window.__via = r; });
  } else if (p.includes('«Sampling distribution»')) t = 'Una distribuzione campionaria descrive come varia una statistica tra i campioni [p. 1].';
  else t = 'La media dei campioni tende a una normale [p. 2].\\n\\nL\\'errore standard cala con la radice di n [p. 3].';
  return { text: t, modelTierApplied: o.modelTier, modelApplied: null }; } };""" % (json.dumps(provate(D1, 'Una distribuzione campionaria descrive come varia una statistica tra i campioni')), json.dumps(provate(D2, 'La media dei campioni tende a una normale', "L'errore standard cala con la radice di n")), json.dumps(RIP))
RIPC = "window.__chiamate.filter(c => c.p.includes('ha sbagliato'))"
SPIEGA = "window.__chiamate.filter(c => c.p.includes('Spiega il concetto'))"

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(SAMPLE); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate("""(s) => Promise.all([
      Stato.salva({ id: 'pk-lz-corso', type: 'pacchetto', updatedAt: 0, contenuto: { tipo: 'step', id: 'lz-corso', step: 98, titolo: 'Corso lezione',
        aggiornato: '', proprio: true, risorse: { libri: {}, quiz: {} }, materie: [{ m: 'S', nome: 'Statistica', libro: '', sottostep: [{ k: 'S98.1', n: '98.1',
        titolo: 'Distribuzioni', posizione: '', microstep: [{ n: '98.1.1', schede: [{ id: 'lz-sk-1', titolo: 'Distribuzioni campionarie', pagine: '1–3' }] }] }] }] } }, true),
      Stato.salva({ id: 'lz-stat', type: 'libro', updatedAt: 0, nome: 'Statistics sample', materia: 'Statistics', fonte: 'auto', mappa: null,
        pdf: [{ nome: 'stat.pdf', id: 'locale-lzstat', versione: 'v1', pagine: 3 }] }), TestoPdf.inCache('bib:locale-lzstat', 'eol', s)])""", STAT)
    pg.wait_for_function("() => !!trovaScheda('lz-sk-1')", timeout=10000)
    # padronanza già registrata: «Sampling distribution» da studiare sulla scheda (una verifica andata male)
    pg.evaluate("""() => caricaMotoreStudio().then(() => Stato.salva(Concetti.aggiorna(undefined, { id: 'mem-con-lzprova', chiave: 'lz-sk-1|' + Concetti.slug('Sampling distribution'),
      sk: 'lz-sk-1', etichetta: 'Sampling distribution', ripiego: false }, [{ ok: false }, { ok: false }, { ok: false }], ymd(new Date())), true))""")
    pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')")
    pg.evaluate("() => MemoriaIA.nota('spiegazioni', 'lezione', 'prova-linea', 'Usa esempi numerici quando puoi')")

    # 1. concetto 2: risposta sbagliata → riparazione subito, complex, testo in arrivo
    pg.evaluate("() => { Lezione.apri('lz-stat', [1, 2, 3], { titolo: 'Distribuzioni', voce: 'lz-sk-1' }); }")
    pg.wait_for_selector('.lz-dom .lz-q', timeout=10000)
    pg.locator('.lz-nav .btn', has_text='Avanti').click()
    pg.wait_for_function("() => /Concetto 2 di 2/.test(document.querySelector('.lz-pos').textContent) && !!document.querySelector('.lz-dom .lz-q')", timeout=10000)
    pg.evaluate("window.__tieni = true")
    q0 = pg.locator('.lz-dom .lz-q').nth(0)
    q0.locator('.qz-opz-b', has_text='La varianza cresce con n').click()
    pg.wait_for_function("() => !!window.__via", timeout=8000)
    r = pg.evaluate(RIPC)
    ok(len(r) == 1 and r[0]['tier'] == 'complex', 'sbagliata: una riparazione subito, livello complex (%s)' % [x['tier'] for x in r])
    p = r[0]['p']
    ok('La varianza cresce con n' in p and 'La media dei campioni tende a una normale' in p and 'Cosa dice il teorema' in p, 'riparazione: domanda, scelta sbagliata e giusta nel prompt')
    ok(STAT[1][:40] in p and STAT[0][:40] not in p, 'riparazione: solo le pagine del concetto')
    ok('Usa esempi numerici' in p, 'riparazione: linee guida di MemoriaIA spiegazioni nel prompt')
    ok(all(c['tier'] == ('quick' if 'Riscrivi SOLO le opzioni' in c['p'] else 'default') for c in pg.evaluate("window.__chiamate.filter(c => !c.p.includes('ha sbagliato'))")), 'complex solo per riparare: il resto default, le opzioni troppo lunghe quick (L4-a)')
    pg.wait_for_function("() => /Pensa a tirare/.test((document.querySelector('.lz-ripara') || {}).textContent || '')", timeout=5000)
    t = pg.locator('.lz-ripara').inner_text()
    ok('===' not in t and '{' not in t and 'Thinking' not in t, 'testo in arrivo senza separatore né JSON (%r)' % t[:80])
    pg.evaluate("window.__via()")
    pg.wait_for_selector('.lz-dom .lz-q.lz-variante', timeout=5000)
    ok(pg.locator('.lz-ripara button.linguetta', has_text='p. 2').count() == 1, 'rispiegazione con la linguetta «p. 2»')
    qs = pg.locator('.lz-dom .lz-q')
    ok('lz-variante' in (qs.nth(1).get_attribute('class') or '') and 'istogramma' in qs.nth(1).inner_text() and qs.nth(1).locator('.qz-opz-b').count() == 4, 'variante subito dopo la domanda sbagliata, con 4 opzioni')
    ok('Variante' in qs.nth(1).inner_text(), 'variante detta a parole')

    # 2. prerequisiti deboli: il concetto 1 è da studiare → tasto che porta lì
    pre = pg.locator('.lz-ripara .lz-prereq')
    ok(pre.count() == 1 and 'Sampling distribution' in pre.inner_text(), 'prerequisito debole proposto (%s)' % (pre.inner_text() if pre.count() else '—'))

    # 3. variante giusta: spunta, nessuna nuova riparazione; variante sbagliata non ripara
    qs.nth(1).locator('.qz-opz-b', has_text='Una campana').click()
    ok(qs.nth(1).locator('.qz-opz-b.ok .qz-spunta').count() == 1, 'variante giusta: spunta')
    ok('Concetto verificato' in pg.locator('.lz-consiglio').inner_text(), 'con la variante giusta Wind consiglia di proseguire')
    ok(len(pg.evaluate(RIPC)) == 1, 'nessuna riparazione in più')
    ok(pg.evaluate("document.documentElement.scrollWidth <= 360"), '360 px senza scorrimento laterale')
    os.makedirs(os.path.join(RAD, 'test', 'artifacts'), exist_ok=True)
    pg.wait_for_function(fermo('.lz-dom', sotto=True), timeout=3000)
    pg.locator('.lz-ripara').scroll_into_view_if_needed(); pg.screenshot(path=os.path.join(RAD, 'test', 'artifacts', 'lezione_l3.png'))

    # 4. riparazione fallita → «Prova di nuovo»
    pg.evaluate("window.__tieni = false; window.__failRip = 1")
    pg.locator('.lz-dom .lz-q:not(.lz-variante)').nth(1).locator('.qz-opz-b', has_text='cresce').click()
    pg.wait_for_selector('.lz-ripara button:has-text("Prova di nuovo")', timeout=8000)
    ok('non è riuscito' in pg.locator('.lz-ripara').last.inner_text(), 'riparazione fallita detta a parole')
    pg.locator('.lz-ripara button', has_text='Prova di nuovo').click()
    pg.wait_for_function("() => document.querySelectorAll('.lz-dom .lz-q.lz-variante').length === 2", timeout=8000)
    ok(len(pg.evaluate(RIPC)) == 3, 'Prova di nuovo: la riparazione riparte')

    # 5. il tasto del prerequisito porta alla sua schermata
    pg.locator('.lz-prereq button', has_text='Sampling distribution').first.click()
    ok(attesa(lambda: pg.wait_for_function("() => /Concetto 1 di 2/.test(document.querySelector('.lz-pos').textContent)", timeout=5000)), 'prerequisito: il tasto porta al concetto 1')

    # 6. riaperta: rispiegazioni e varianti al loro posto, nessuna chiamata; «Fine» conta anche le varianti
    n0 = pg.evaluate("window.__chiamate.length")
    pg.locator('.lz-nav .btn', has_text='Avanti').click()
    pg.wait_for_selector('.lz-dom .lz-q.lz-variante', timeout=5000)
    ok(pg.evaluate("window.__chiamate.length") == n0 and pg.locator('.lz-ripara').count() == 2, 'tornati al concetto 2: rispiegazioni salvate, nessuna chiamata')
    pg.evaluate("() => { window.__cat = []; const o = Cattura.salva; Cattura.salva = (...a) => { window.__cat.push(JSON.parse(JSON.stringify(a.slice(0, 2)))); return o(...a); }; }")
    pg.locator('.lz-nav .btn', has_text='Fine').click()
    pg.wait_for_function("() => window.__cat.length === 1", timeout=5000)
    rr = pg.evaluate("window.__cat[0][1]")
    ok(rr['totale'] == 3 and rr['giuste'] == 1, 'Fine: varianti contate negli esiti (%s/%s)' % (rr['giuste'], rr['totale']))

    # 7. MemoriaIA: livello per materia e concetti sbagliati nel prompt della lezione dopo
    pg.evaluate("() => { Lezione.apri('lz-stat', [1, 2, 3], { voce: 'lz-sk-1' }); }")
    pg.wait_for_selector('.lz-livelli button', timeout=10000)
    pg.locator('.lz-livelli button', has_text='Semplice').click()
    pg.wait_for_selector('.lz-testo p', timeout=8000)
    # 19/12 (instabile, dalle 19:00): «button:has-text("Chiudi")» prendeva anche «Chiudi la giornata» di Oggi sotto il visore
    # (07-chiusura.ts, solo di sera) e il clic restava coperto. Si chiude il visore aperto, con la sua X.
    pg.locator('dialog.visore[open] .visore-testa').last.get_by_role('button', name='Chiudi', exact=True).click()
    pg.evaluate("() => { Lezione.apri('lz-stat', [2, 3], { titolo: 'Solo il teorema', concetti: ['central limit theorem'] }); }")
    pg.wait_for_function("() => document.querySelectorAll('.lz-livelli button[aria-pressed=\"true\"]').length === 1 && !!document.querySelector('.lz-testo p')", timeout=10000)
    ok(pg.locator('.lz-livelli button[aria-pressed="true"]').inner_text().strip() == 'Semplice', 'lezione nuova della stessa materia: parte dal livello scelto l\'ultima volta')
    sp = pg.evaluate(SPIEGA)[-1]['p']
    ok('in modo semplice' in sp, 'spiegazione al livello ricordato')
    ok('Punti ancora fragili: Central limit theorem' in sp and 'sbagliato' not in sp, 'concetto sbagliato di recente tra i punti fragili del concetto simile, senza dirlo (22/12 notte)')
    ok('Usa esempi numerici' in sp, 'linee guida di MemoriaIA anche nella spiegazione')
    ok(not perr, 'nessun errore di pagina (%s)' % perr[:2])
    b.close()
srv.shutdown()
print('LEZIONE L3: %d controlli falliti' % len(err) if err else 'TUTTO OK lezione ripara')
raise SystemExit(1 if err else 0)
