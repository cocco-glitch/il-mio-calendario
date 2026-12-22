"""15/12/2026 (voce 118 dell'handoff; scheda docs/scouting/2026-12-15-lezione-con-wind.md, piano approvato, direzione unslop confermata):
«A lezione con Wind», blocco L1 — schermate dalle pagine. Chromium 360 px su dist-artefatto/, `sample` finto del visore con onText,
nessuna AI vera, nessuna spesa. Testo delle pagine dalla cache del lettore (TestoPdf), come per un PDF già letto.
- citazioni [p. N] controllate a 0 token: trovate nelle pagine della lezione, dubbie, paragrafi senza pagina (forme p./pp., romani);
- concetti dell'unità → pagine con IndicePagine (0 token, nessuna chiamata); senza concetti una sola chiamata «Dividi» in JSON;
- spiegazione col testo in arrivo (onText), poi linguette «p. N» con la pagina STAMPATA (mappa delle pagine), precarico della schermata
  dopo, avanti/indietro, 3 livelli (cambio = nuova chiamata, ritorno = nessuna), posizione salvata e ripresa senza chiamate;
- 360 px: niente scorrimento orizzontale, Indietro e Avanti sulla stessa riga.
Due materie e due lingue (anatomia in italiano, statistica in inglese): niente di su misura per una fonte."""
import json, os, subprocess
from playwright.sync_api import sync_playwright
from comune import servi, MASCOTTE_SPENTA

RAD = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)   # dist-artefatto/ fatta qui, come ponte_dati: in CI i gruppi non garantiscono l'ordine
srv, base = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

ANAT = ['Il plesso brachiale nasce dalle radici ventrali dei nervi spinali da C5 a T1. Le radici si uniscono in tronchi superiore, medio e inferiore.',
        'I tronchi si dividono in divisioni anteriori e posteriori, che formano i fasci laterale, posteriore e mediale attorno all\'arteria ascellare.',
        'Il nervo mediano nasce dai fasci laterale e mediale. Innerva i muscoli flessori dell\'avambraccio e la regione tenar della mano.',
        'La lesione del nervo mediano al polso produce la sindrome del tunnel carpale, con parestesie alle prime tre dita.']
STAT = ['A sampling distribution is the distribution of a statistic over all possible samples of the same size drawn from a population.',
        'The central limit theorem states that the sampling distribution of the mean approaches a normal distribution as sample size grows.',
        'The standard error is the standard deviation of the sampling distribution; it shrinks with the square root of the sample size.']

SAMPLE = """window.__chiamate = []; window.claude = { use: async c => c !== 'sample' ? null : async (turni, o) => {
  const p = turni.map(t => t.content).join('\\n');
  if (p.includes('domande di verifica')) {   // L2: le domande hanno il loro test (lezione_domande.py); qui si contano solo le spiegazioni
    (window.__dom = window.__dom || []).push(p); return { text: JSON.stringify({ domande: [], perche: { q: 'Perché?', attesa: 'Perché sì [p. 1].' } }), modelTierApplied: o.modelTier, modelApplied: null }; }
  window.__chiamate.push({ p, tier: o.modelTier, stream: typeof o.onText === 'function' });
  let t;
  if (p.includes('Dividi queste pagine')) t = JSON.stringify({ concetti: [{ titolo: 'Sampling distribution', pagine: ['1'] }, { titolo: 'Central limit theorem and standard error', pagine: ['2', '3'] }] });
  else if (p.includes('il concetto «Sampling distribution»')) t = 'Una distribuzione campionaria descrive come varia una statistica tra tutti i campioni possibili [p. 1].\\n\\nSi parla di campioni della stessa dimensione [p. 99].\\n\\nÈ la base per stimare l\\'errore.';
  else if (p.includes('il concetto «Central limit theorem')) t = 'La media dei campioni tende a una normale quando il campione cresce [p. 2].\\n\\nL\\'errore standard cala con la radice di n [p. 3].';
  else { const liv = p.includes('in modo approfondito') ? 'DETTAGLIATO ' : '';
    t = p.includes('il concetto «nervo mediano»') ? liv + 'Il nervo mediano nasce dai fasci laterale e mediale [p. 43].\\n\\nAl polso la sua lesione dà il tunnel carpale [p. 44].'
      : liv + 'Il plesso nasce dalle radici da C5 a T1 [p. 41].\\n\\nLe radici formano tre tronchi, poi divisioni e fasci [pp. 41-42].'; }
  if (o.onText) { o.onText({ text: 'Thinking...', delta: '' }); await new Promise(r => setTimeout(r, 120)); o.onText({ text: t.slice(0, 30), delta: t.slice(0, 30) }); await new Promise(r => setTimeout(r, 400)); }
  return { text: t, modelTierApplied: o.modelTier, modelApplied: null }; } };"""

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(SAMPLE); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate("""([a, s]) => Promise.all([
      Stato.salva({ id: 'lz-anat', type: 'libro', updatedAt: 0, nome: 'Anatomia di prova', materia: 'Anatomia', fonte: 'auto',
        mappa: { fonte: 'mano', affidabilita: 'esatta', tratti: [{ pdfDa: 1, pdfA: 4, stampDa: 41 }] }, pdf: [{ nome: 'anat.pdf', id: 'locale-lzanat', versione: 'v1', pagine: 4 }] }),
      Stato.salva({ id: 'lz-stat', type: 'libro', updatedAt: 0, nome: 'Statistics sample', materia: 'Statistics', fonte: 'auto', mappa: null,
        pdf: [{ nome: 'stat.pdf', id: 'locale-lzstat', versione: 'v1', pagine: 3 }] }),
      TestoPdf.inCache('bib:locale-lzanat', 'eol', a), TestoPdf.inCache('bib:locale-lzstat', 'eol', s)])""", [ANAT, STAT])
    pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')")

    # 1. citazioni a 0 token
    c = pg.evaluate("""() => [Lezione.citazioni('Primo [p. 41].\\n\\nSecondo [pp. 41-42].\\n\\nTerzo [p. 7].\\n\\nQuarto senza.', ['41', '42', '43']),
        Lezione.citazioni('Intro [p. xii]. Altro [p. XII]', ['xii']), Lezione.citazioni('', ['1'])]""")
    ok(c[0] == {'totali': 3, 'trovate': 2, 'dubbie': ['7'], 'senza': 1, 'pa': 0}, 'citazioni: 2 trovate su 3, «7» dubbia, 1 paragrafo senza pagina (%s)' % c[0])
    ok(c[1]['trovate'] == 2 and not c[1]['dubbie'], 'citazioni: numeri romani, maiuscole o minuscole (%s)' % c[1])
    ok(c[2] == {'totali': 0, 'trovate': 0, 'dubbie': [], 'senza': 0, 'pa': 0}, 'citazioni: testo vuoto')

    # 2. concetti → pagine a 0 token, in due lingue
    d = pg.evaluate("""([a, s]) => caricaMotoreStudio().then(() => [
        Lezione.dividi(a.map((t, i) => ({ n: i + 1, testo: t })), ['radici e tronchi del plesso brachiale', 'nervo mediano e tunnel carpale']),
        Lezione.dividi(s.map((t, i) => ({ n: i + 1, testo: t })), ['standard error', 'central limit theorem'])])""", [ANAT, STAT])
    ok(d[0][0]['pagine'][0] == 1 and 3 in d[0][1]['pagine'] and 1 not in d[0][1]['pagine'], 'dividi (italiano): radici → p. 1, nervo mediano → p. 3 (%s)' % d[0])
    en = {x['concetto']: x['pagine'] for x in d[1]}
    ok(3 in en.get('standard error', []) and 2 in en.get('central limit theorem', []), 'dividi (inglese): standard error → p. 3, teorema → p. 2 (%s)' % d[1])
    ok(d[1][0]['concetto'] == 'central limit theorem', 'dividi: schermate nell\'ordine delle pagine del libro')

    # 3. lezione con i concetti dell'unità: nessuna chiamata per dividere, testo in arrivo, linguette stampate
    pg.evaluate("() => { Lezione.apri('lz-anat', [1, 2, 3, 4], { titolo: 'Plesso brachiale', concetti: ['radici del plesso brachiale', 'nervo mediano'] }); }")
    pg.wait_for_selector('.lz-testo')
    pg.wait_for_function("() => (document.querySelector('.lz-testo') || {}).textContent?.length > 5 && window.__chiamate.length >= 1", timeout=5000)
    parziale = pg.evaluate("document.querySelector('.lz-testo').textContent")
    ok(not pg.evaluate("window.__chiamate.some(c => c.p.includes('Dividi queste pagine'))"), 'concetti dell\'unità: nessuna chiamata per dividere (0 token)')
    ok(parziale.startswith('Il plesso nasce') and 'tronchi' not in parziale, 'testo in arrivo mostrato mentre Claude scrive (%r)' % parziale[:40])
    ok(pg.evaluate("window.__chiamate[0].stream && window.__chiamate[0].tier === 'default'"), 'spiegazione: onText passato a sample, livello default')
    pg.wait_for_selector('.lz-testo button.linguetta')
    ling = pg.evaluate("[...document.querySelectorAll('.lz-testo .linguetta')].map(x => [x.textContent, x.getAttribute('aria-label')])")
    ok(ling[0] == ['p. 41', 'Apri la pagina 41 del libro'] and ['pp. 41-42', 'Apri la pagina 41 del libro'] in ling, 'linguette con la pagina stampata (41 = PDF 1) (%s)' % ling)
    ok('Citazioni trovate: 2 su 2' in pg.locator('.lz-fonti').inner_text(), 'riga delle citazioni: %r' % pg.locator('.lz-fonti').inner_text())
    ok('Concetto 1 di 2' in pg.locator('.lz-pos').inner_text() and 'radici del plesso brachiale' in pg.locator('.lz-pos').inner_text(), 'posizione: «Concetto 1 di 2» col nome')
    p0 = pg.evaluate("window.__chiamate[0].p")
    ok('[p. 41]' in p0 and 'C5 a T1' in p0 and 'regione tenar' not in p0, 'prompt: solo le pagine del concetto, etichettate con la pagina stampata')
    ok('Usa SOLO le pagine' in p0 and 'italiano' in p0, 'prompt: solo dalle pagine, in italiano anche se il libro è in un\'altra lingua')
    # precarico: la schermata dopo si prepara senza toccare Avanti
    pg.wait_for_function("() => window.__chiamate.length >= 2", timeout=5000)
    ok('«nervo mediano»' in pg.evaluate("window.__chiamate[1].p"), 'precarico: la seconda schermata si prepara mentre si legge la prima')
    pg.wait_for_function("() => Lezione.prendi(Lezione.idDi('lz-anat', [1,2,3,4])).schermate[1].testo.length > 0", timeout=5000)
    n = pg.evaluate("window.__chiamate.length")
    pg.locator('.lz-nav button', has_text='Avanti').click()
    ok('Concetto 2 di 2' in pg.locator('.lz-pos').inner_text() and 'nervo mediano nasce' in pg.locator('.lz-testo').inner_text(), 'Avanti: seconda schermata già pronta')
    ok(pg.evaluate("window.__chiamate.length") == n, 'Avanti: nessuna chiamata in più')
    nav = pg.evaluate("[...document.querySelectorAll('.lz-nav button')].map(b => b.getBoundingClientRect().top)")
    ok(len(nav) == 2 and abs(nav[0] - nav[1]) < 2, 'Indietro e Avanti sulla stessa riga a 360 px (%s)' % nav)
    ok(pg.evaluate("[...document.querySelectorAll('.visore-corpo')].every(x => x.scrollWidth <= x.clientWidth + 1)"), 'niente scorrimento orizzontale a 360 px')
    os.makedirs(os.path.join(RAD, 'test', 'artifacts'), exist_ok=True)
    pg.screenshot(path=os.path.join(RAD, 'test', 'artifacts', 'lezione_l1.png'))
    # livelli: un cambio chiama, il ritorno no
    pg.locator('.lz-livelli button', has_text='Dettagliato').click()
    pg.wait_for_function("() => document.querySelector('.lz-testo').textContent.startsWith('DETTAGLIATO') && document.querySelector('.lz-testo .linguetta')", timeout=5000)
    ok('in modo approfondito' in pg.evaluate("window.__chiamate[window.__chiamate.length - 1].p"), 'livello Dettagliato: nuova chiamata con le istruzioni del livello')
    pd = pg.evaluate("window.__chiamate[window.__chiamate.length - 1].p")
    ok('il meccanismo' in pd and 'casi limite' in pd and 'se le pagine dicono poco' in pd,
       '24 (voce 128, banco R2: Dettagliato lungo come Medio, «troppo» sul materiale scarno): chiede perché, casi limite e collegamenti, e di non allungare se le pagine dicono poco')
    n = pg.evaluate("window.__chiamate.length")
    pg.locator('.lz-livelli button', has_text='Medio').click()
    ok(not pg.locator('.lz-testo').inner_text().startswith('DETTAGLIATO') and pg.evaluate("window.__chiamate.length") == n, 'ritorno a Medio: testo già salvato, nessuna chiamata')
    ok(pg.evaluate("document.querySelector('.lz-livelli button.attivo').textContent") == 'Medio' and pg.evaluate("document.querySelector('.lz-livelli button.attivo').getAttribute('aria-pressed')") == 'true', 'livello attivo segnato (anche per lo screen reader)')
    pg.locator('.visore-testa button', has_text='Chiudi').click()
    # ripresa: stessa lezione, posizione salvata, nessuna chiamata
    n = pg.evaluate("window.__chiamate.length")
    pg.evaluate("() => { Lezione.apri('lz-anat', [4, 3, 2, 1], { titolo: 'Plesso brachiale' }); }")
    pg.wait_for_selector('.lz-testo .linguetta')
    ok('Concetto 2 di 2' in pg.locator('.lz-pos').inner_text() and pg.evaluate("window.__chiamate.length") == n, 'riaperta: riprende dal concetto 2, nessuna chiamata')
    pg.locator('.visore-testa button', has_text='Chiudi').click()

    # 4. libro inglese senza concetti: una chiamata «Dividi» in JSON, citazione inventata segnalata
    pg.evaluate("() => { window.__chiamate.length = 0; Lezione.apri('lz-stat', [1, 2, 3], { titolo: 'Sampling' }); }")
    pg.wait_for_selector('.lz-testo .linguetta')
    ch = pg.evaluate("window.__chiamate.map(c => c.p.includes('Dividi queste pagine'))")
    ok(ch[0] and ch.count(True) == 1, 'senza concetti: una sola chiamata per dividere (%s)' % ch)
    ok('Concetto 1 di 2' in pg.locator('.lz-pos').inner_text() and 'Sampling distribution' in pg.locator('.lz-pos').inner_text(), 'concetti scelti da Claude')
    ok('Prova di nuovo' not in pg.locator('.visore-corpo').inner_text(), 'nessun errore mostrato')
    pg.wait_for_function("() => document.querySelector('.lz-fonti') && document.querySelector('.lz-fonti').textContent.includes('non trovata')", timeout=5000)
    f = pg.locator('.lz-fonti').inner_text()
    ok('Citazioni trovate: 1 su 2' in f and '1 non trovata (p.\u00a099)' in f and '1 paragrafo senza pagina' in f, 'citazione inventata e paragrafo senza pagina detti a parole: %r' % f)
    pg.screenshot(path=os.path.join(RAD, 'test', 'artifacts', 'lezione_l1_dubbia.png'))
    ok(pg.evaluate("document.querySelector('.lz-testo .linguetta.dubbia').textContent") == 'p. 99?', 'la citazione dubbia resta visibile come «p. 99?», non toccabile')
    # 22/12 notte (giudici: la stessa pagina spiegata due volte): di chi è il resto di una pagina condivisa
    z = pg.evaluate("() => { const lz = { schermate: [{ concetto: 'Domanda', pagine: [7] }, { concetto: 'Offerta', pagine: [7, 8] }, { concetto: 'Equilibrio', pagine: [8] }, { concetto: 'Monopolio', pagine: [12] }] }, P = n => ({ n, s: String(n), testo: '' }); return [Lezione.condivise(lz, 1, [P(7), P(8)]), Lezione.condivise(lz, 3, [P(12)])]; }")
    ok(z == [' La p. 7 serve anche a «Domanda» (già spiegato): lascia a loro la loro parte. La p. 8 serve anche a «Equilibrio» (viene dopo): lascia a loro la loro parte.', ''], 'pagine condivise: gli altri concetti, prima e dopo; niente se la pagina è di uno solo (%s)' % z)
    ok(not perr, 'nessun errore di pagina (%s)' % perr[:2])
    b.close()

print('LEZIONE L1: %d controlli falliti' % len(err) if err else 'TUTTO OK lezione schermate')
raise SystemExit(1 if err else 0)
