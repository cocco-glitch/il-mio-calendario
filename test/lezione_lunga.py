"""
L4-a (20/12/2026, scheda docs/schede/2026-12-20-lezione-L3-L4.md): «la giusta è la più lunga» nelle verifiche della lezione con Wind.
Chromium 360 px su dist-artefatto/, `sample` finto del visore. Nessun servizio vero: Claude, Drive e il libro sono simulati.
Due materie in due lingue (⭐ universalità: regola di forma, nessun lessico):
- biologia (IT): giusta marcatamente più lunga per una parentesi → riparata a 0 token (Locale.accorciaCorretta), nessuna chiamata in più;
- fisica (EN): giusta marcatamente più lunga che la riparazione locale non accorcia abbastanza → UNA chiamata `quick` sulle sole opzioni;
  - se la chiamata fallisce, la domanda si fa lo stesso ma «Non conta per la padronanza» (detto sotto le opzioni) e non va in Cattura.salva;
  - se riesce, le opzioni nuove sostituiscono le vecchie e la domanda conta;
- il prompt delle domande contiene la stessa frase del motore (Locale.REGOLA_LUNGA).
L3b (stesso giro): la spiegazione con «Ti serve sapere: …» di 3 frasi diventa un solo paragrafo in apertura con «(non dal libro)» e 2 frasi
(Locale.nonDalLibro, 0 token); il prompt contiene Locale.PREREQ e, dalla seconda schermata, i concetti già spiegati.
"""
import json, os, subprocess
from playwright.sync_api import sync_playwright
from comune import servi, MASCOTTE_SPENTA, provate

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
subprocess.run(['git', 'checkout', '-q', 'studio/pacchetti'], cwd=RAD, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

PAG = ['I mitocondri producono la maggior parte dell\'ATP della cellula tramite la respirazione cellulare aerobica, che avviene sulle creste della membrana interna.',
       'Newton\'s second law states that the net force on a body equals its mass times its acceleration; a larger net force gives a larger acceleration.']
LUNGA_IT = 'Producono ATP (tramite la respirazione cellulare aerobica sulle creste)'
LUNGA_EN = 'The net force on a body equals its mass times its acceleration, so more force gives more acceleration'
BIO = {'domande': [{'q': 'Qual è la funzione dei mitocondri?', 'opts': ['Sintetizzano proteine', LUNGA_IT, 'Conservano il DNA', 'Degradano rifiuti'], 'giusta': LUNGA_IT, 'spieg': 'Lo dice il libro [p. 1].'},
    {'q': 'A che serve questa molecola?', 'opts': ['Porta energia', 'Fa da parete', 'Copia i geni', 'Lega il ferro'], 'giusta': 'Porta energia', 'spieg': 'Lo dice il libro [p. 1].'}],   # due buone: con una sola l'app ne chiede altre (N79)
       'perche': {'q': 'Perché servono le creste?', 'attesa': 'Perché lì avviene la respirazione aerobica [p. 1].'}}
FIS = {'domande': [{'q': 'What does Newton\'s second law state?', 'opts': ['Force is constant', LUNGA_EN, 'Mass is energy', 'Bodies float'], 'giusta': LUNGA_EN, 'spieg': 'Stated on [p. 2].'}],
       'perche': {'q': 'Perché una forza maggiore dà più accelerazione?', 'attesa': 'Perché a parità di massa F = m a [p. 2].'}}

SAMPLE = """window.__chiamate = []; window.__failOpz = 0; window.claude = { use: async c => c !== 'sample' ? null : async (turni, o) => {
  const p = turni.map(t => t.content).join('\\n'); window.__chiamate.push({ p, tier: o.modelTier });
  let t;
  if (p.includes('Dividi queste pagine')) t = JSON.stringify({ concetti: [{ titolo: 'Mitocondri', pagine: ['1'] }, { titolo: 'Second law', pagine: ['2'] }] });
  else if (p.includes('Riscrivi SOLO le opzioni')) {
    if (window.__failOpz > 0) { window.__failOpz--; throw Object.assign(new Error('rete assente'), { code: 'network' }); }
    t = JSON.stringify({ domande: JSON.parse(p.slice(p.indexOf('[{"q":'), p.lastIndexOf(']') + 1)).map(d => ({ opts: ['F = m a', 'F = m / a', 'F = a / m', 'F = m + a'], giusta: 'F = m a' })) });
  }
  else if (p.includes('domande di verifica')) t = JSON.stringify(p.includes('«Mitocondri»') ? %s : %s);
  else t = p.includes('«Mitocondri»') ? 'I mitocondri producono ATP [p. 1].\\n\\nTi serve sapere: l\\'ATP è la molecola che porta energia. Serve a quasi tutto. Si ricarica di continuo.' : 'La forza netta è massa per accelerazione [p. 2].';
  return { text: t, modelTierApplied: o.modelTier, modelApplied: null }; } };""" % (json.dumps(provate(BIO, 'I mitocondri producono ATP')), json.dumps(provate(FIS, 'La forza netta è massa per accelerazione')))
OPZ = "window.__chiamate.filter(c => c.p.includes('Riscrivi SOLO le opzioni'))"

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(SAMPLE); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate("""() => Stato.salva({ id: 'pk-lzl-corso', type: 'pacchetto', updatedAt: 0, contenuto: { tipo: 'step', id: 'lzl-corso', step: 97, titolo: 'Corso misto',
      aggiornato: '', proprio: true, risorse: { libri: {}, quiz: {} }, materie: [{ m: 'B', nome: 'Biologia', libro: '', sottostep: [{ k: 'B97.1', n: '97.1',
      titolo: 'Cellula', posizione: '', microstep: [{ n: '97.1.1', schede: [{ id: 'lzl-sk-1', titolo: 'Mitocondri e forze', pagine: '1–2' }] }] }] }] } }, true)""")
    pg.wait_for_function("() => !!trovaScheda('lzl-sk-1')", timeout=10000)
    pg.evaluate("""(s) => Promise.all([Stato.salva({ id: 'lzl-lib', type: 'libro', updatedAt: 0, nome: 'Misto', materia: 'Biologia', fonte: 'auto', mappa: null,
        pdf: [{ nome: 'misto.pdf', id: 'locale-lzl', versione: 'v1', pagine: 2 }] }), TestoPdf.inCache('bib:locale-lzl', 'eol', s)])""", PAG)
    pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')")
    pg.evaluate("() => { window.__cat = []; const o = Cattura.salva; Cattura.salva = (...a) => { window.__cat.push(JSON.parse(JSON.stringify(a.slice(0, 2)))); return o(...a); }; }")

    # 1. biologia (IT): riparata a 0 token, nessuna chiamata in più; la frase del motore nel prompt delle domande
    pg.evaluate("() => { Lezione.apri('lzl-lib', [1, 2], { titolo: 'Misto', voce: 'lzl-sk-1' }); }")
    pg.wait_for_selector('.lz-dom .lz-q', timeout=10000)
    dom = pg.evaluate("window.__chiamate.filter(c => c.p.includes('domande di verifica'))")
    regola = pg.evaluate("Locale.REGOLA_LUNGA || ''") or '§assente§'
    ok(len(dom) == 1 and regola in dom[0]['p'], 'prompt delle domande con la frase del motore (Locale.REGOLA_LUNGA)')
    ok(pg.evaluate(OPZ + ".length") == 0, 'biologia IT: nessuna chiamata per le opzioni (riparata in locale)')
    sp = pg.evaluate("window.__chiamate.filter(c => c.p.includes('Spiega il concetto «Mitocondri»'))")
    ok(len(sp) == 1 and pg.evaluate("Locale.PREREQ || '§'") in sp[0]['p'] and 'Già spiegati' not in sp[0]['p'], 'L3b: frase dei prerequisiti nel prompt della spiegazione, niente «già spiegati» nella prima')
    par = pg.locator('.lz-testo p').all_inner_texts()
    ok(par and par[0].startswith('Ti serve sapere (non dal libro): l’ATP') or par and par[0].startswith("Ti serve sapere (non dal libro): l'ATP"), 'L3b: prerequisito in apertura con l\'etichetta (%s)' % (par[:1],))
    ok(par and 'Si ricarica' not in par[0] and 'Serve a quasi tutto' in par[0], 'L3b: al più 2 frasi')
    q0 = pg.locator('.lz-dom .lz-q').nth(0)
    ok(q0.locator('.qz-opz-b', has_text='Producono ATP').count() == 1 and '(' not in q0.locator('.qz-opz-b', has_text='Producono ATP').inner_text(), 'biologia IT: la giusta senza la parentesi (%s)' % q0.locator('.qz-opz-b', has_text='Producono ATP').inner_text())
    ok('Non conta' not in q0.inner_text(), 'biologia IT: la domanda conta')
    q0.locator('.qz-opz-b', has_text='Producono ATP').click()

    # 2. fisica (EN): la riparazione locale non basta → una chiamata quick; fallisce → la domanda non conta e lo dice
    pg.evaluate("window.__failOpz = 1")
    pg.locator('.lz-nav .btn', has_text='Avanti').click()
    pg.wait_for_function("() => [...document.querySelectorAll('.lz-dom .lz-qt')].some(x => /Newton/.test(x.textContent))", timeout=10000)
    sp2 = pg.evaluate("window.__chiamate.filter(c => c.p.includes('Spiega il concetto «Second law»'))")
    ok(len(sp2) == 1 and 'Già spiegati nelle schermate prima: Mitocondri' in sp2[0]['p'], 'L3b: la seconda schermata sa cosa è già spiegato')
    o = pg.evaluate(OPZ)
    ok(len(o) == 1 and o[0]['tier'] == 'quick' and 'Newton' in o[0]['p'] and regola in o[0]['p'], 'fisica EN: una sola chiamata quick con la domanda da riparare e la regola (%s)' % [x['tier'] for x in o])
    q1 = pg.locator('.lz-dom .lz-q').nth(0)
    ok('Non conta per la padronanza' in q1.inner_text() and 'lunghezza' in q1.inner_text(), 'fisica EN: «Non conta per la padronanza», con il motivo')
    q1.locator('.qz-opz-b', has_text='net force').click()
    ok(q1.locator('.qz-verdetto').inner_text().startswith('Giusta'), 'fisica EN: si può rispondere lo stesso')
    cons = pg.locator('.lz-consiglio').inner_text()
    ok('verificato' not in cons and 'non conta' in cons, 'R-9.1: l’unica domanda non conta → niente «Concetto verificato», frase neutra («%s»)' % cons)
    ok(pg.evaluate("document.documentElement.scrollWidth <= 360"), '360 px senza scorrimento laterale')
    os.makedirs(os.path.join(RAD, 'test', 'artifacts'), exist_ok=True)
    q1.scroll_into_view_if_needed(); pg.screenshot(path=os.path.join(RAD, 'test', 'artifacts', 'lezione_lunga.png'))

    # 3. «Fine»: in Cattura.salva solo la domanda che conta
    pg.locator('.lz-nav .btn', has_text='Fine').click()
    pg.wait_for_function("() => window.__cat.length === 1", timeout=5000)
    sk, r = pg.evaluate("window.__cat[0]")
    ok(sk == 'lzl-sk-1' and r['totale'] == 1 and r['giuste'] == 1 and all('Newton' not in e['q'] for e in r['dettagli']), 'Fine: la domanda che non conta resta fuori da Cattura.salva (%s/%s)' % (r.get('giuste'), r.get('totale')))
    idl = pg.evaluate("Lezione.tutte()[0].id")
    ok(pg.evaluate("(id) => Lezione.prendi(id).schermate[1].domande[0].nonConta === true", idl), 'segno «non conta» salvato nel record della lezione')

    # 4. riparazione riuscita: le opzioni nuove sostituiscono le vecchie e la domanda conta
    pg.evaluate("() => { Lezione.apri('lzl-lib', [2], { titolo: 'Solo p. 2', concetti: ['Second law'] }); }")
    pg.wait_for_function("() => [...document.querySelectorAll('.lz-dom .lz-qt')].some(x => /Newton/.test(x.textContent))", timeout=10000)
    q2 = pg.locator('.lz-dom .lz-q').nth(0)
    ok(q2.locator('.qz-opz-b', has_text='F = m a').count() == 1 and 'net force' not in q2.inner_text() and 'Non conta' not in q2.inner_text(), 'riparazione riuscita: opzioni nuove, la domanda conta')
    ok(pg.evaluate(OPZ + ".length") == 2, 'riparazione riuscita: una chiamata per la schermata (%s in tutto)' % pg.evaluate(OPZ + ".length"))
    ok(not perr, 'nessun errore di pagina (%s)' % perr[:2])
    b.close()
srv.shutdown()
print('LEZIONE L4-a: %d controlli falliti' % len(err) if err else 'TUTTO OK lezione lunga')
raise SystemExit(1 if err else 0)
