"""15/12/2026 (voce 114 dell'handoff; scheda docs/scouting/2026-12-15-lezione-con-wind.md, piano approvato dall'utente):
«A lezione con Wind», blocco L0 — schema del record `lezione` e chunk `lezione.js`. Chromium 360 px, nessuna AI vera, nessuna spesa.
- A PWA (dist/): il chunk non è in app.js e si carica con caricaChunk; id stabile per fonte e pagine (ordine e doppioni non
  contano: una sola lezione per le stesse pagine, niente doppioni); record salvato in IndexedDB e riletto dopo il riavvio;
  `pulisci` rende leggibile un record vecchio o rovinato (schemaVersion retrocompatibile) e scarta gli altri tipi;
  modello per compito (decisione D4): spiegazione e domande → `default`, riparazione dopo gli errori → `complex`.
- B artefatto (dist-artefatto/) con `sample` finto del visore: una chiamata per compito con il livello giusto, testo e modello
  restituiti (il modello si mostra: `modelApplied`, altrimenti il livello); in Motore «Manuale» vale la scelta «Genera».
Fonti di materie e lingue diverse (anatomia in italiano, statistica in inglese): lo schema non dipende dal contenuto."""
import gzip, json, os, subprocess
from playwright.sync_api import sync_playwright
from comune import servi, MASCOTTE_SPENTA

RAD = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)   # dist-artefatto/ fatta qui, come ponte_dati: in CI i gruppi non garantiscono l'ordine
srv1, base1 = servi(os.path.join(RAD, 'dist'))
srv2, base2 = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# peso: il chunk esiste, sta sotto il suo tetto e app.js non contiene il modulo
p = os.path.join(RAD, 'dist', 'lezione.js')
ok(os.path.exists(p), 'dist/lezione.js esiste (chunk registrato in chunks.json)')
if os.path.exists(p):
    kb = len(gzip.compress(open(p, 'rb').read(), 9)) / 1024
    ok(kb <= 12, 'lezione.js gzip <= 12 KB (%.1f KB)' % kb)
ok('const Lezione' not in open(os.path.join(RAD, 'dist', 'app.js'), encoding='utf-8').read(), 'Lezione non sta in app.js')

CARICA = "() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined').then(() => typeof Lezione, e => 'errore: ' + e.message)"
FONTE_IT = {'fileId': 'lib-anatomia-it', 'pagine': [42, 41, 43, 42], 'titolo': 'Plesso brachiale', 'materia': 'Anatomia', 'voce': 'v-12'}
FONTE_EN = {'fileId': 'lib-stats-en', 'pagine': [101, 102], 'titolo': 'Sampling distributions', 'materia': 'Statistics'}

with sync_playwright() as pw:
    b = pw.chromium.launch()
    # ---------------- A: PWA ----------------
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(base1 + 'index.html'); pg.wait_for_selector('.tabbar')
    ok(pg.evaluate("typeof Lezione") == 'undefined', 'prima del primo uso Lezione non è caricata')
    ok(pg.evaluate(CARICA) == 'object', 'caricaChunk(lezione.js) carica Lezione')

    # id: stabile, indipendente da ordine e doppioni delle pagine, diverso per fonte o pagine diverse
    ids = pg.evaluate("""() => [Lezione.idDi('lib-anatomia-it', [42, 41, 43, 42]), Lezione.idDi('lib-anatomia-it', [41, 42, 43]),
        Lezione.idDi('lib-anatomia-it', [41, 42]), Lezione.idDi('lib-stats-en', [41, 42, 43])]""")
    ok(ids[0] == ids[1] and ids[0].startswith('lz-'), 'id stabile «lz-…» con pagine in ordine diverso e doppie (%s)' % ids[:2])
    ok(len(set(ids[1:])) == 3, 'id diverso per altre pagine o altra fonte (%s)' % ids)

    # nuova: record completo con i valori iniziali; la seconda volta restituisce la stessa lezione
    r = pg.evaluate("f => Lezione.nuova(f)", FONTE_IT)
    ok(r['type'] == 'lezione' and r['id'] == ids[0] and r['pagine'] == [41, 42, 43] and r['schermate'] == [] and r['pos'] == 0,
       'nuova: tipo, id, pagine ordinate senza doppioni, nessuna schermata, posizione 0 (%s)' % {k: r.get(k) for k in ('type', 'pagine', 'pos')})
    ok(r['livello'] == 'media' and r['titolo'] == 'Plesso brachiale' and r['voce'] == 'v-12' and r['materia'] == 'Anatomia' and r.get('v') == 1,
       'nuova: livello iniziale «media» (nessuna verifica), titolo, voce del piano, materia, versione dello schema')
    pg.evaluate("""() => { const l = Lezione.prendi(Lezione.idDi('lib-anatomia-it', [41, 42, 43]));
      l.schermate.push({ concetto: 'Radici del plesso', pagine: [41], testo: 'Il plesso nasce da C5–T1 [p. 41].', livello: 'media', domande: [] }); l.pos = 0;
      return Lezione.salva(l); }""")
    r2 = pg.evaluate("f => Lezione.nuova(f)", FONTE_IT)
    ok(r2['id'] == r['id'] and len(r2['schermate']) == 1, 'nuova sulle stesse pagine riprende la lezione esistente (niente doppioni)')
    pg.evaluate("f => Lezione.nuova(f)", FONTE_EN)
    ok(pg.evaluate("Stato.tutti('lezione').length") == 2, 'due fonti → due lezioni (%d)' % pg.evaluate("Stato.tutti('lezione').length"))
    ok(pg.evaluate("Lezione.tutte().map(l => l.fileId)") == ['lib-stats-en', 'lib-anatomia-it'], 'tutte(): la più recente in testa')

    # persistenza: dopo il riavvio la lezione c'è ancora (IndexedDB), con la schermata salvata
    pg.reload(); pg.wait_for_selector('.tabbar'); pg.evaluate(CARICA)
    l = pg.evaluate("id => Lezione.prendi(id)", ids[0])
    ok(l is not None and l['schermate'][0]['concetto'] == 'Radici del plesso' and '[p. 41]' in l['schermate'][0]['testo'],
       'dopo il riavvio la lezione è ancora lì con la sua schermata')

    # pulisci: record vecchi o rovinati restano leggibili; altri tipi no
    sp = pg.evaluate("""() => Lezione.pulisci({ id: 'lz-x', type: 'lezione', updatedAt: 1, fileId: 'f', pagine: ['3', 2, 'x', 2],
        livello: 'enorme', pos: 9, schermate: [{ concetto: 'A', testo: 't' }, null, 'rotto'] })""")
    ok(sp and sp['pagine'] == [2, 3] and sp['livello'] == 'media' and len(sp['schermate']) == 1 and sp['pos'] == 0 and sp['titolo'] == '',
       'pulisci: pagine numeriche ordinate, livello valido, schermate rotte tolte, posizione dentro i limiti (%s)' % sp)
    s0 = sp['schermate'][0] if sp else {}
    ok(s0.get('pagine') == [] and s0.get('domande') == [] and s0.get('livello') == 'media', 'pulisci: campi mancanti della schermata riempiti (%s)' % s0)
    ok(pg.evaluate("Lezione.pulisci({ id: 'sp-1', type: 'spiegazione', updatedAt: 1 })") is None, 'pulisci: un altro tipo di record → null')
    ok(pg.evaluate("Lezione.pulisci({ id: 'lz-y', type: 'lezione', updatedAt: 1 })") is not None, 'pulisci: lezione senza fonte → leggibile, campi vuoti')

    # D4: modello per compito, forzabile
    liv = pg.evaluate("() => ['spiega', 'domande', 'ripara', 'chat'].map(c => Lezione.livelloAI(c))")
    ok(liv == ['default', 'default', 'complex', 'default'], 'D4: spiega/domande/chat default, ripara complex (%s)' % liv)
    ok(not perr, 'PWA: nessun errore di pagina (%s)' % perr[:2])
    ctx.close()

    # ---------------- B: artefatto, `sample` finto del visore ----------------
    SAMPLE = """window.__chiamate = []; window.claude = { use: async c => c !== 'sample' ? null : async (turni, o) => {
      window.__chiamate.push({ turni, tier: o.modelTier }); await new Promise(r => setTimeout(r, 100));
      return { text: o.modelTier === 'complex' ? 'Riparo: le radici sono C5–T1 [p. 41].' : 'Il campionamento… [p. 101]', modelTierApplied: o.modelTier,
        modelApplied: o.modelTier === 'complex' ? 'claude-opus-5-5' : null }; } };"""
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(SAMPLE); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(base2 + 'index.html'); pg.wait_for_selector('.tabbar')
    ok(pg.evaluate(CARICA) == 'object', 'artefatto: Lezione si carica')
    a = pg.evaluate("() => Lezione.chiedi('spiega', [{ role: 'user', content: 'Spiega le pagine 101-102.' }])")
    c = pg.evaluate("window.__chiamate.map(c => c.tier)")
    ok(c == ['default'] and '[p. 101]' in a['testo'] and a['modello'] == 'Claude · Standard', 'artefatto: spiegazione → 1 chiamata `default`, modello mostrato come livello in italiano (21, voce 128) (%s, %s)' % (c, a))
    ok(pg.evaluate("() => Lezione.nomeModello('claude-complex')") == 'Claude · Avanzato', 'lezioni salvate prima del 21: «claude-complex» si legge «Claude · Avanzato»')
    a = pg.evaluate("() => Lezione.chiedi('ripara', [{ role: 'user', content: 'Rispiega il punto sbagliato.' }])")
    c = pg.evaluate("window.__chiamate.map(c => c.tier)")
    ok(c == ['default', 'complex'] and a['modello'] == 'claude-opus-5-5', 'artefatto: riparazione → `complex`, modelApplied mostrato (%s, %s)' % (c, a['modello']))
    # D4 forzabile a mano con l'unico selettore del modello (Motore: Manuale, «Genera»), niente selettore nuovo
    pg.evaluate("Artefatto.salvaScelte({ modo: 'manuale', genera: 'quick' })")
    ok(pg.evaluate("[Lezione.livelloAI('spiega'), Lezione.livelloAI('ripara')]") == ['quick', 'quick'], 'D4: in Manuale vale «Genera» del motore per tutti i compiti')
    pg.evaluate("() => Lezione.chiedi('ripara', [{ role: 'user', content: 'x' }])")
    ok(pg.evaluate("window.__chiamate.map(c => c.tier)")[-1] == 'quick', 'D4: la chiamata usa il livello scelto a mano')
    pg.evaluate("Artefatto.salvaScelte({ modo: 'auto' })")
    ok(pg.evaluate("Lezione.livelloAI('ripara')") == 'complex', 'D4: tornati in Automatica, riparazione di nuovo `complex`')
    ok(not perr, 'artefatto: nessun errore di pagina (%s)' % perr[:2])
    b.close()

print('LEZIONE: %d controlli falliti' % len(err) if err else 'TUTTO OK lezione')
raise SystemExit(1 if err else 0)
