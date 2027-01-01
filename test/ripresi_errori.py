"""23/12/2026 (voce chiesta dall'utente): «Ripresi dai tuoi errori». Finita la lezione con Wind, un foglio ripropone 2-3 domande sbagliate altrove su qualcosa
che c'entra, anche di altre materie. Biologia in italiano, fisica in italiano, economia in inglese.
- A in Claude: all'ultima schermata UNA chiamata Veloce, solo con gli errori ancora aperti; dopo «Fine» il foglio, con materia, pagina e concetto in comune.
- B la lezione resta identica. - C «La sapevo»: esce dagli errori e la flashcard gemella ha UN ripasso, non due; «Non la sapevo» resta aperta.
  Una flashcard diversa che comincia con le stesse lettere non si tocca. - D un errore di una lezione senza scheda si aggiorna nella sua lezione. - E riaperta oggi: né altre chiamate né le stesse domande; un errore nuovo: si
  giudica solo quello; con più di 12 errori in comune, una chiamata sola anche se la schermata si ridisegna. - F mentre la voce legge non parte niente. - G app installata, senza chiave né rete: stesso foglio dal verdetto arrivato con la
  sync, nessuna chiamata; senza verdetto niente foglio. - H niente esce né si taglia da 360 a 430 px, testo 1 e 1,25. - I risposta illeggibile o AI ferma: la lezione si chiude come sempre.
Servizi simulati: window.claude (sample). Chromium su dist-artefatto (G su dist), rete chiusa. Il codice puro: test/ripresi.mjs."""
import json, os, re, subprocess
from playwright.sync_api import sync_playwright
from comune import servi, MASCOTTE_SPENTA, chiudi_rete, FERMO

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto')); srv2, base2 = servi()
FOTO = os.environ.get('IMC_FOTO', ''); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

SAMPLE = """window.__ch = []; window.__ris = null; window.claude = { use: async c => c !== 'sample' ? null : async (turni, o) => {
  const p = turni.map(t => typeof t.content === 'string' ? t.content : JSON.stringify(t.content)).join('\\n');
  if (!p.includes('domande che ha sbagliato in passato')) return { text: '{}', modelTierApplied: o.modelTier, modelApplied: null };
  const d = JSON.parse(p.split('=== DATI')[1]).domande, C = { ribosomi: 'ribosomi e sintesi proteica', cinetica: 'energia cinetica', division: 'divisione del lavoro nella cellula' };
  window.__ch.push({ tier: o.modelTier, d }); if (window.__ris === 'giu') throw Error('servizio fermo');
  const l = d.flatMap(x => { const k = Object.keys(C).find(k => x.domanda.includes(k)); return k ? [{ n: x.n, concetto: C[k] }] : []; });
  return { text: window.__ris || JSON.stringify({ legami: l }), modelTierApplied: o.modelTier, modelApplied: null }; } };"""
METTI = """() => { const ieri = ymd(new Date(Date.now() - 3 * 864e5)), sc = (id, titolo, pagine) => ({ id, titolo, pagine });
  const dom = (id, schedaId, titolo, q, giusta, spieg, volte) => Stato.salva({ id, type: 'domanda', updatedAt: 0, schedaId, titolo, q, giusta, spieg, volte, giuste: 0, ultima: ieri, esito: 'sbagliata' }, true);
  const corso = (id, step, m, nome, k, l) => Stato.salva({ id: 'pk-' + id, type: 'pacchetto', updatedAt: 0, contenuto: { tipo: 'step', id, step, titolo: nome, aggiornato: '', proprio: true, risorse: { libri: {}, quiz: {} },
    materie: [{ m, nome, libro: '', sottostep: [{ k, n: k.slice(1), titolo: nome, posizione: '', microstep: [{ n: k.slice(1) + '.1', schede: l }] }] }] } }, true);
  corso('c-bio', 98, 'B', 'Biologia', 'B98.1', [sc('sk-ret', 'Reticolo endoplasmatico', '80-82'), sc('sk-rib', 'I ribosomi', '76-77')]); corso('c-fis', 97, 'F', 'Fisica', 'F97.1', [sc('sk-cin', 'Lavoro ed energia', '40-44')]);
  dom('d-rib', 'sk-rib', 'I ribosomi', 'Di cosa sono fatti i ribosomi <b>liberi</b>?', 'RNA ribosomiale e proteine', 'Due subunità di RNA e proteine [p. 76].', 2);
  dom('d-cin', 'sk-cin', 'Lavoro ed energia', 'Se raddoppia la velocità, l’energia cinetica quanto diventa?', 'Quattro volte tanto', 'Dipende dal quadrato della velocità.', 1);
  dom('d-att', 'sk-cin', 'Attrito', 'Quale energia dissipa l’attrito sulla membrana di un altoparlante?', 'Quella meccanica', '', 1);
  Stato.salva({ id: 'cr-rib', type: 'carta', updatedAt: 0, mazzo: Carte.mazzoErrori('sk-rib'), f: 'Di cosa sono fatti i ribosomi <b>liberi</b>?', r: 'RNA ribosomiale e proteine', tipo: 'base', tag: 'errore', origine: { domande: ['x'], scheda: 'sk-rib' } }, true);
  Stato.salva({ id: 'mem-cr-cr-rib', type: 'memoria', updatedAt: 0, er: 'carta:cr-rib', d: 5, s: 4, due: ymd(new Date()), ultimo: ieri, n: 1, lapsi: 0, log: [[ieri, 1]] }, true);
  for (const [id, nome, materia] of [['l-bio', 'Biologia di prova', 'B'], ['l-eco', 'Economics sample', 'Economics']]) Stato.salva({ id, type: 'libro', updatedAt: 0, nome, materia, fonte: 'auto', mappa: null, pdf: [{ nome: id + '.pdf', id: 'locale-' + id, versione: 'v1', pagine: 2 }] }, true);
  return Promise.all([TestoPdf.inCache('bib:locale-l-bio', 'eol', ['Il reticolo ruvido porta ribosomi che producono proteine.', 'Le vescicole si muovono con energia cinetica lungo la membrana.'])]).then(() => caricaMotoreStudio()).then(() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')).then(() => {
    const A = Lezione.idDi('l-bio', [1, 2]), T = Lezione.idDi('l-eco', [1, 2]), perche = { q: 'Perché?', giusta: 'Perché sì [p. 1].', perche: true, esiti: [] };
    Stato.salva({ id: A, type: 'lezione', v: 1, updatedAt: 0, fileId: 'l-bio', pagine: [1, 2], titolo: 'Reticolo endoplasmatico', materia: 'B', voce: 'sk-ret', livello: 'media', pos: 0, schermate: [
      { concetto: 'Reticolo ruvido', pagine: [1], livello: 'media', testo: 'Il reticolo ruvido porta ribosomi che producono proteine: è una division del lavoro [p. 1].', domande: [perche] },
      { concetto: 'Vescicole', pagine: [2], livello: 'media', testo: 'Le vescicole si muovono con energia cinetica lungo la membrana [p. 2].', domande: [{ ...perche }] }] }, true);
    Stato.salva({ id: T, type: 'lezione', v: 1, updatedAt: 0, fileId: 'l-eco', pagine: [1, 2], titolo: 'Growth', materia: 'Economics', livello: 'media', pos: 0, schermate: [
      { concetto: 'Division of labour', pagine: [1], livello: 'media', testo: 'Division of labour raises output per worker, because workers specialise [p. 1].', domande: [{ q: 'What does division of labour raise?', opts: ['Output per worker', 'Rent', 'Tax', 'Risk'], giusta: 'Output per worker', spieg: 'Workers specialise [p. 12].', scelta: 'Rent', esiti: [0] }] }] }, true);
    return Promise.resolve(Stato.svuotaCoda?.()).then(() => [A, T]); }); }"""
PRENDI = "id => JSON.parse(JSON.stringify(Stato.rec.get(id) || null))"
FOGLIO = 'dialog[open]:has(.ripresi)'
FUORI = """() => [...document.querySelectorAll('.ripresi *')].filter(e => { const r = e.getBoundingClientRect(); return r.width && (r.right > innerWidth + .5 || r.left < -.5 || e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display !== 'inline'); }).map(e => e.tagName + '.' + e.className + ' ' + e.textContent.slice(0, 30))"""

# 23/12 (B): questo passo è caduto due volte senza dire perché (testo 1,25, 360 px). Se ricade, il messaggio dice quante schede c'erano, chi ha chiamato l'AI e che finestre erano aperte
SPIA = r"""() => { window.__ai = []; for (const k of ['chiedi', 'testo']) { const f = IA[k]; IA[k] = (...a) => { window.__ai.push(k + ' ' + JSON.stringify(a).slice(0, 160) + ' @ ' + Error().stack.split('\n').slice(2, 7).join(' < ')); return f(...a); }; } }"""
STATO = "() => ({ voci: document.querySelectorAll('.ripresi .dom-voce').length, ai: window.__ai, finestre: [...document.querySelectorAll('dialog')].map(d => [d.className, d.open, d.textContent.slice(0, 60)]) })"

def pagina(b, url, sample=True, largo=360, scala=1, tema='light', voce=''):
    ctx = b.new_context(viewport={'width': largo, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', color_scheme=tema)
    chiudi_rete(ctx, forza=True)
    if sample: ctx.add_init_script(SAMPLE)
    if voce: ctx.add_init_script(voce)
    ctx.add_init_script(MASCOTTE_SPENTA); pg = ctx.new_page(); pg.perr = []; pg.on('pageerror', lambda e: pg.perr.append(str(e)))
    pg.goto(url + 'index.html'); pg.wait_for_selector('.tabbar')
    if scala != 1: pg.evaluate("s => document.documentElement.style.setProperty('--scala', s)", str(scala))
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.ids = pg.evaluate(METTI); return pg
def apri(pg):
    pg.evaluate("() => { void Lezione.apri('l-bio', [1, 2], { inizio: true }); }"); pg.locator('.lz-testo', has_text='Il reticolo ruvido').wait_for()
def ultima(pg, verdetto=True):
    pg.locator('.lz-nav .btn', has_text='Avanti').click(); pg.locator('.lz-nav .btn', has_text='Fine').wait_for(); pg.wait_for_function("() => typeof Ripresi !== 'undefined'")
    if verdetto: pg.wait_for_function("id => Stato.prendi('rip-' + id)", arg=pg.ids[0])
def fine(pg):
    pg.locator('.lz-nav .btn', has_text='Fine').click(); pg.locator('.lz').wait_for(state='detached')
CH = "() => window.__ch.map(c => [c.tier, c.d.map(x => x.domanda)])"
# 23/12: tolto solo `vista` (quando una parte è stata letta): aprire la lezione lo segna, per «Ricalcola»; tutto il resto deve restare identico
SCH = "id => JSON.stringify(Stato.rec.get(id).schermate, (k, v) => k === 'vista' ? undefined : v)"

with sync_playwright() as pw:
    b = pw.chromium.launch(); pg = pagina(b, base); A, T = pg.ids; prima = pg.evaluate(SCH, A)
    # A + B
    apri(pg); ok(pg.evaluate(CH) == [], 'A prima dell\'ultima schermata nessuna chiamata'); ultima(pg); c = pg.evaluate(CH)
    ok(len(c) == 1 and c[0][0] == 'quick' and len(c[0][1]) == 4, 'A una chiamata Veloce con i 4 errori aperti (%s)' % c)
    ok(pg.locator(FOGLIO).count() == 0, 'A durante la lezione nessun riquadro'); fine(pg); pg.locator(FOGLIO).wait_for(); t = pg.locator(FOGLIO).inner_text()
    ok(pg.locator('.ripresi .dom-voce').count() == 3 and 'attrito' not in t, 'A tre domande che c\'entrano, non quella sull\'attrito')
    ok('In comune: ribosomi e sintesi proteica' in t and 'Biologia · I ribosomi · p. 76' in t, 'A dice il concetto in comune, la materia e la pagina')
    ok('Fisica · Lavoro ed energia · scheda a pp. 40-44' in t and 'In comune: energia cinetica' in t, 'A un\'altra materia; senza pagina nella spiegazione dice quelle della scheda')
    ok('<b>liberi</b>' in t and 'RNA ribosomiale' not in t, 'A il testo della domanda resta testo, la risposta è nascosta')
    ok(pg.evaluate(SCH, A) == prima, 'B la lezione è identica a prima')
    if FOTO: pg.wait_for_function(FERMO); pg.screenshot(path=os.path.join(FOTO, 'ripresi.png'))
    # C + D
    def rispondi(testo, tasto):
        v = pg.locator('.ripresi .dom-voce', has_text=testo); v.locator('.btn-testo', has_text='mostra la risposta').click()
        if FOTO and testo == 'ribosomi': pg.wait_for_function(FERMO); pg.screenshot(path=os.path.join(FOTO, 'ripresi-risposta.png'))
        v.locator('.btn', has_text=tasto).first.click(); return v
    v = rispondi('ribosomi', '✓ La sapevo'); ok(v.locator('.btn').count() == 0 and 'Segnata: la sapevi' in v.inner_text(), 'C dopo la risposta i pulsanti spariscono: non si conta due volte')
    d, m = pg.evaluate(PRENDI, 'd-rib'), pg.evaluate(PRENDI, 'mem-cr-cr-rib')
    ok(d['esito'] == 'giusta' and d['giuste'] == 1 and m['n'] == 2 and len(m['log']) == 2 and m['log'][1][1] == 3, 'C «La sapevo»: esce dagli errori e la flashcard gemella ha un ripasso in più, uno solo (%s)' % m['log'])
    pg.evaluate("() => Domande.segna('d-rib', true)"); ok(len(pg.evaluate(PRENDI, 'mem-cr-cr-rib')['log']) == 2, 'C segnata di nuovo oggi: la flashcard non conta un secondo ripasso')
    pg.evaluate("() => { const s = Stato.prendi('d-rib'); Stato.salva({ ...s, id: 'd-corta', q: 'Di cosa', esito: 'sbagliata' }, true); const m = Stato.prendi('mem-cr-cr-rib'); m.ultimo = m.log[0][0]; Stato.salva(m, true); Domande.segna('d-corta', true); }")
    ok(len(pg.evaluate(PRENDI, 'mem-cr-cr-rib')['log']) == 2, 'C una domanda più corta che comincia uguale non vota la flashcard di un\'altra')
    rispondi('energia cinetica', '✗ Non la sapevo'); d = pg.evaluate(PRENDI, 'd-cin'); ok(d['esito'] == 'sbagliata' and d['volte'] == 2, 'C «Non la sapevo»: resta tra gli errori')
    ok(pg.evaluate("() => Stato.tutti('carta').length") == 1, 'C nessuna flashcard nuova')
    # J (D): sbagliato tasto. «Annulla» rimette errore e flashcard; anche in Cerca una risposta sola
    ANN = lambda dove: dove.locator('.dom-risposta .btn-testo', has_text='Annulla').last.click()
    pg.evaluate("""() => { Stato.salva({ ...Stato.prendi('d-rib'), esito: 'sbagliata' }, true); const m = Stato.prendi('mem-cr-cr-rib'); Stato.salva({ ...m, ultimo: m.log[0][0] }, true);
      window.__f = foglio({ titolo: 'Domanda sbagliata', corpo: vocErrore(Stato.prendi('d-rib')) }); }""")
    J = "() => ['d-rib', 'mem-cr-cr-rib'].map(k => { const { updatedAt, ...r } = Stato.prendi(k); return r; })"; p0 = pg.evaluate(J); fo = pg.locator('dialog[open]', has_text='Domanda sbagliata'); fo.locator('.btn-testo', has_text='mostra la risposta').click()
    fo.locator('.btn', has_text='✓ La sapevo').click(); p1 = pg.evaluate(J); ok(fo.locator('.dom-risposta .btn').count() == 0 and p1[0]['esito'] == 'giusta' and p1[1]['log'][-1][1] == 3 and len(p1[1]['log']) == len(p0[1]['log']) + 1, 'J in Cerca: dopo la risposta i tasti spariscono')
    ANN(fo); ok(pg.evaluate(J) == p0 and fo.locator('.dom-risposta .btn', has_text='Non la sapevo').is_visible(), 'J «Annulla»: errore e flashcard come prima, i tasti tornano')
    fo.locator('.btn', has_text='✗ Non la sapevo').click(); p2 = pg.evaluate(J); ok(p2[0]['esito'] == 'sbagliata' and p2[1]['log'][-1][1] == 1 and p2[1]['due'] == p2[1]['ultimo'], 'J poi «Non la sapevo»: la flashcard torna oggi, non fra giorni')
    # l'altro dispositivo ha risposto nel frattempo: «Annulla» non cancella il suo sbaglio
    pg.evaluate("() => { const r = Stato.prendi('d-rib'); Stato.salva({ ...r, volte: r.volte + 1 }, true); }"); p3 = pg.evaluate(J); ANN(fo)
    ok(pg.evaluate(J) == p3 and 'non annullo' in pg.locator('#avvisi').inner_text() and fo.locator('.dom-risposta button', has_text='Annulla').count() == 0, 'J cambiata nel frattempo altrove: non si annulla, e lo dice')
    pg.evaluate("() => window.__f.chiudi()")
    # due risposte di fila: ognuna ha il suo «Annulla»
    v1 = rispondi('division of labour', '✓ La sapevo'); ESITI = lambda: pg.evaluate(PRENDI, T)['schermate'][0]['domande'][0]
    ok(pg.locator('.ripresi .dom-risposta .btn-testo', has_text='Annulla').count() == 3, 'J ogni risposta tiene il suo «Annulla» nella scheda, senza scadenza')
    due = ESITI(); ANN(v1); una = ESITI(); m = pg.evaluate("([a, b]) => [UnioneLz.domanda(a, b), UnioneLz.domanda(b, a)].map(d => d.esiti.join())", [una, due])
    ok(m == ['0', '0'], 'J annullata qui, l\'altra copia ha ancora la risposta: l\'unione tiene l\'annullo, nei due versi (%s)' % m)
    m = pg.evaluate("([a, b]) => [UnioneLz.domanda(a, b), UnioneLz.domanda(b, a)].map(d => d.esiti.join())", [una, {**due, 'esiti': [0, 1, 0]}]); ok(m == ['0,1,0'] * 2, 'J una risposta data dopo sull\'altra copia non si perde (%s)' % m)
    ok(pg.evaluate(PRENDI, T)['schermate'][0]['domande'][0]['esiti'] == [0], 'J «Annulla» anche per la domanda che sta in una lezione')
    pg.locator('.ripresi .dom-voce', has_text='division of labour').locator('.btn', has_text='✓ La sapevo').click(); ok(pg.evaluate(PRENDI, T)['schermate'][0]['domande'][0]['esiti'] == [0, 1] and pg.evaluate("() => Stato.tutti('domanda').length") == 4, 'D l\'errore della lezione senza scheda si aggiorna lì, senza un doppione')
    # K2 (31/12, frase approvata dall'utente): a foglio aperto la domanda sparisce di là (riscritta, o lezione o errore eliminati): lo dice, niente «Annulla», niente salvato
    FRASE = 'Non registrata: questa domanda è cambiata su un altro dispositivo.'
    for nome, testo, f in (('domanda riscritta', 'division of labour', "([a, t]) => { const l = JSON.parse(JSON.stringify(Stato.prendi(t))); l.schermate[0].domande = [{ q: 'Another?', opts: ['a', 'b'], giusta: 'a', esiti: [] }]; Stato.rec.set(t, l); }"),
            ('riscritta e spostata', 'division of labour', "([a, t]) => { const l = JSON.parse(JSON.stringify(Stato.prendi(t))); const d = l.schermate[0].domande.shift(); l.schermate.splice(1, 0, { concetto: 'Dopo', pagine: [99], livello: 'media', testo: 'z', domande: [{ ...d, q: 'Riscritta?' }] }); Stato.rec.set(t, l); }"),
            ('lezione eliminata', 'division of labour', "([a, t]) => { Stato.unisci([{ ...JSON.parse(JSON.stringify(Stato.prendi(t))), deleted: true, updatedAt: Date.now() + 5000 }]); }"), ('errore eliminato', 'ribosomi', "() => { Stato.unisci([{ ...JSON.parse(JSON.stringify(Stato.prendi('d-rib'))), deleted: true, updatedAt: Date.now() + 5000 }]); }")):
        for tasto in ('✓ La sapevo', '✗ Non la sapevo'):
            pk = pagina(b, base); apri(pk); ultima(pk); fine(pk); pk.locator(FOGLIO).wait_for(); pk.evaluate(f, pk.ids); n = pk.evaluate("() => JSON.stringify([...Stato.rec.values()])")
            v = pk.locator('.ripresi .dom-voce', has_text=testo); v.locator('.btn-testo', has_text='mostra la risposta').click(); v.locator('.btn', has_text=tasto).first.click(); t = v.locator('[role=status]').inner_text().strip()
            ok(t == FRASE and v.locator('.dom-risposta button', has_text='Annulla').count() == 0 and pk.evaluate("() => JSON.stringify([...Stato.rec.values()])") == n and pk.evaluate("() => document.documentElement.scrollWidth <= innerWidth") and not pk.perr, 'K2 %s, «%s»: %s' % (nome, tasto, t)); pk.context.close()
    # «spostata in un altra parte» (misurato il 1/1): l'altro dispositivo toglie la domanda dalla sua parte e la mette in una parte nuova.
    #   L'unione non perde domande, quindi dopo la fusione la domanda sta in tutte e due le parti, e la risposta va a quella della parte
    #   dov'era all'apertura del foglio: nessuna risposta finisce su una copia che lo studente non ha davanti.
    # K (31/12): a foglio aperto la lezione della domanda cambia di là: una variante prima di lei, una parte aggiunta davanti, lo stesso testo altrove. La risposta va alla SUA domanda; «Annulla» la toglie da lì
    for nome, cambia, attesi in (('variante prima', "s => { s[0].domande.unshift({ q: 'Variant?', opts: ['a', 'b'], giusta: 'a', esiti: [] }); }", [[0, 1, 'x']]),
            ('parte aggiunta davanti', "s => { s.unshift({ concetto: 'Intro', pagine: [9], livello: 'media', testo: 'y', domande: [] }); }", [[1, 0, 'x']]),
            ('stesso testo nella parte aggiunta davanti', "s => { s.unshift({ ...JSON.parse(JSON.stringify(s[0])), concetto: 'Intro', pagine: [9] }); }", [[1, 0, 'x']]),
            ('stesso testo due volte nella stessa parte', "s => { s[0].domande.push({ ...s[0].domande[0], esiti: [0] }); }", [[0, 0, 'x']]),
            # 31/12 (chiesti da B unendo N79): lo stesso testo in DUE parti diverse, e la domanda spostata di parte senza cambiare testo.
            #   Dal 31/12 la domanda si ritrova in un modo solo, dal testo, col numero come spareggio: questi due casi fissano le due vie.
            ('stesso testo in due parti diverse', "s => { s.splice(1, 0, { ...JSON.parse(JSON.stringify(s[0])), concetto: 'Gemella', pagine: [98] }); }", [[0, 0, 'x']]),
            ('spostata in un altra parte', "s => { const d = s[0].domande.shift(); s.splice(1, 0, { concetto: 'Dopo', pagine: [99], livello: 'media', testo: 'z', domande: [d] }); }", [[0, 0, 'x']])):
        pk = pagina(b, base); A, T = pk.ids; apri(pk); ultima(pk); fine(pk); pk.locator(FOGLIO).wait_for()
        pk.evaluate("([id, f]) => { const l = JSON.parse(JSON.stringify(Stato.prendi(id))); eval(f)(l.schermate); l.updatedAt += 5000; Stato.unisci([l]); }", [T, cambia]); Q_ = "id => Stato.prendi(id).schermate.flatMap((s, i) => s.domande.map((d, j) => [i, j, (d.esiti || []).join()])).filter(x => x[2] === '0,1').map(x => [x[0], x[1], 'x'])"
        v = pk.locator('.ripresi .dom-voce', has_text='division of labour'); v.locator('.btn-testo', has_text='mostra la risposta').click(); v.locator('.btn', has_text='✓ La sapevo').click(); r = pk.evaluate(Q_, T); ANN(v); r2 = pk.evaluate(Q_, T)
        ok(r == attesi and r2 == [], 'K %s: la risposta va alla sua domanda, «Annulla» la toglie (%s, %s)' % (nome, r, r2)); ok(not pk.perr, 'K nessun errore di pagina %s' % pk.perr); pk.context.close()
    pg.locator(FOGLIO + ' .foglio-testa .btn-testo', has_text='Chiudi').click(); pg.locator(FOGLIO).wait_for(state='detached')
    # E
    apri(pg); ultima(pg); pg.evaluate("() => { const r = Stato.prendi('d-att'); Stato.salva({ ...r, id: 'd-nuo', q: 'Quale proteina muove le vescicole sulla membrana?' }, true); }"); fine(pg)
    pg.wait_for_function("() => !document.querySelector('dialog[open]')"); ok(len(pg.evaluate(CH)) == 1 and pg.locator(FOGLIO).count() == 0, 'E riaperta oggi: nessuna chiamata in più, le stesse domande non tornano')
    apri(pg); ultima(pg); pg.wait_for_function("() => window.__ch.length === 2"); ok(pg.evaluate(CH)[1][1] == ['Quale proteina muove le vescicole sulla membrana?'], 'E un errore nuovo: si giudica solo quello')
    pg.wait_for_function("id => 'd-nuo' in Stato.prendi('rip-' + id).v", arg=A); ok(set(pg.evaluate(PRENDI, 'rip-' + A)['v']) >= {'d-cin', 'd-att', 'd-nuo'}, 'E i verdetti di prima restano'); ok(not pg.perr, 'A–E nessun errore di pagina %s' % pg.perr); pg.context.close()

    # E2: 30 errori in comune, la schermata si ridisegna
    pg = pagina(b, base); pg.evaluate("() => { const r = Stato.prendi('d-att'); for (let i = 0; i < 30; i++) Stato.salva({ ...r, id: 'm' + i, q: 'Proteine della membrana, caso ' + i + '?' }, true); }")
    apri(pg); ultima(pg)
    for x in ('Indietro', 'Avanti', 'Indietro', 'Avanti'): pg.locator('.lz-nav .btn', has_text=x).click()
    pg.locator('.lz-nav .btn', has_text='Fine').wait_for(); pg.wait_for_function("t => performance.now() > t + 1500", arg=pg.evaluate('performance.now()')); c = pg.evaluate(CH)
    ok(len(c) == 1 and len(c[0][1]) == 12, 'E 34 errori aperti: una chiamata sola con 12 domande, anche tornando sulla schermata (%s)' % [len(x[1]) for x in c]); pg.context.close()

    # F con la voce della lezione (3.3 B8; la voce simulata è quella di lezione_lettore.py): legge, niente; in pausa o finita, parte
    VOCE = re.search(r'^TTS = """(.*?)"""', open(os.path.join(RAD, 'test', 'lezione_lettore.py'), encoding='utf-8').read(), re.S | re.M).group(1) + ";(() => { const u = window.claude.use; window.claude.use = c => c === 'tts' ? Promise.resolve(window.__tts) : u(c); localStorage.setItem('imc-ascolta', '1'); })()"
    for caso in ('finita', 'pausa'):
        pg = pagina(b, base, voce=VOCE); apri(pg); pg.wait_for_function("() => __s.sb > 0"); pg.evaluate("() => __accendi()"); ultima(pg, False); pg.wait_for_function("() => __tts.active() && LezioneVoce.parla && __s.letture.at(-1).r[0].text.startsWith('Concetto 2')")
        pg.wait_for_function("t => performance.now() > t + 2500", arg=pg.evaluate('performance.now()')); ok(pg.evaluate(CH) == [], 'F voce vera del test, legge l’ultima parte: nessuna chiamata (%s)' % caso)
        pg.locator('.lz-voce [data-az=pausa]').click() if caso == 'pausa' else pg.evaluate("() => { while (__passo()); }"); pg.wait_for_function("() => window.__ch.length > 0", timeout=8000); n = pg.evaluate("() => __s.letture.length"); pg.wait_for_function("id => Stato.prendi('rip-' + id)", arg=pg.ids[0])
        ok(len(pg.evaluate(CH)) == 1 and pg.evaluate("() => __s.letture.length") == n and not pg.perr, 'F %s: parte la chiamata, una, e la voce non riparte da sola %s' % (caso, pg.perr[:2])); pg.context.close()
    # F: la voce legge
    pg = pagina(b, base); apri(pg); pg.evaluate("() => { window.__parla = true; Object.defineProperty(LezioneVoce, 'parla', { get: () => window.__parla, configurable: true }); }")
    ultima(pg, False); pg.wait_for_function("t => performance.now() > t + 2500", arg=pg.evaluate('performance.now()')); ok(pg.evaluate(CH) == [], 'F mentre la voce legge nessuna chiamata')
    pg.evaluate("() => { window.__parla = false; }"); pg.wait_for_function("() => window.__ch.length > 0", timeout=8000); ok(len(pg.evaluate(CH)) == 1, 'F finita la lettura parte la chiamata, una'); pg.context.close()

    # I: risposte guaste
    for ris, m in (('non è un JSON', 'risposta illeggibile'), ('giu', 'servizio fermo'), ('{"legami":[{"n":99,"concetto":"ribosomi"}]}', 'numero inventato')):
        pg = pagina(b, base); pg.evaluate("r => { window.__ris = r; }", ris); apri(pg); ultima(pg, False); pg.wait_for_function("() => window.__ch.length > 0"); fine(pg)
        ok(pg.locator(FOGLIO).count() == 0 and not pg.perr, 'I ' + m + ': la lezione si chiude, nessun riquadro'); pg.context.close()

    # G + H: app installata
    for largo in (360, 390, 402, 412, 430):
        for scala in (1, 1.25):
            pg = pagina(b, base2, False, largo, scala, 'dark' if scala > 1 else 'light'); A = pg.ids[0]; pg.evaluate(SPIA)
            if largo == 360 and scala == 1:
                apri(pg); ultima(pg, False); fine(pg); ok(pg.locator(FOGLIO).count() == 0 and pg.evaluate('window.__ai') == [], 'G senza verdetto: niente riquadro, nessuna chiamata')
            pg.evaluate("id => { const z = Stato.prendi(id); Stato.unisci([{ id: 'rip-' + id, type: 'ripresi', updatedAt: Date.now(), imp: impronta(z.titolo + '|' + z.schermate.map(s => s.concetto).join('|')), v: { 'd-rib': 'ribosomi e sintesi proteica', 'd-cin': 'energia cinetica', 'd-att': '' } }]); }", A)
            apri(pg); ultima(pg, False); fine(pg); pg.locator(FOGLIO).wait_for()
            for k in range(2): pg.locator('.ripresi .dom-voce').nth(k).locator('.btn-testo', has_text='mostra la risposta').click()
            pg.wait_for_function(FERMO); f = pg.evaluate(FUORI); s = pg.evaluate(STATO); ok(not f and s['voci'] == 2 and s['ai'] == [], 'G–H %d px, testo %s: due domande dal verdetto della sync, niente esce, nessuna chiamata %s' % (largo, scala, '' if not f and s['voci'] == 2 and s['ai'] == [] else (f[:3], s, pg.perr)))
            if FOTO and scala > 1 and largo == 360: pg.screenshot(path=os.path.join(FOTO, 'ripresi-grande.png'))
            pg.context.close()
    b.close()
srv.shutdown(); srv2.shutdown()
print('ERRORI:\n' + '\n'.join(err) if err else 'TUTTO OK'); raise SystemExit(1 if err else 0)
