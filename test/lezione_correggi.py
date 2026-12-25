"""M1 (23/12/2026, voce chiesta dall'utente): «C'è un errore?» nella lezione con Wind. Lo studente dice che cosa non torna, Wind ricontrolla con
le pagine del libro; si cambia solo col suo ok. Due materie e due lingue (anatomia in italiano, statistica in inglese).
- A errore vero: prova del libro, prima e dopo; finché non si salva non cambia niente; salvato: testo, altro livello, domanda, risposta già
     data (era giusta, segnata sbagliata), flashcard (stesso id, stessa memoria) e «Domande sbagliate»; «Annulla» rimette tutto.
- B il libro dà ragione alla lezione: lo dice e non cambia niente. - C le pagine non bastano: idem.
- D prova inventata due volte: nessuna proposta (2 chiamate, mai di più). - E numero che il libro non ha: rifiutato, la seconda risposta vale.
- F libro non disponibile: lo dice, nessuna chiamata. - G PWA: nessun tasto, una riga dice che si corregge in Claude.
- H flashcard riscritta dallo studente: non si tocca, lo dice. - I 360 px, testo 1 e 1,25: niente esce né si taglia. - J dopo una copia vecchia
     salvata più tardi altrove l'errore non torna. - L il tasto non toglie il posto a Wind (largo quanto il testo).
- K un livello scritto dopo sa della correzione. - M giudice cieco che non conferma: niente, senza riprovare; conferma in parte: solo quella.
- N «Annulla» dopo una sincronizzazione tiene la risposta data altrove. - O flashcard ed errore arrivati dopo la correzione si correggono da soli.
- P «Annulla» disfa anche ciò che è arrivato dopo il Salva. - Q flashcard sbagliata già sul disco: corretta aprendo la lezione.
- R con la voce accesa (3.3): aperto «C'è un errore?» la voce tace e non riparte da sola (nemmeno a lettura finita, dove il tasto è «Riascolta»);
     «Riprendi» rilegge il paragrafo dall'inizio; «Riprendi» e «Riascolta» dicono il testo corretto.
I controlli del codice e l'annullo, caso per caso: test/correggi.mjs.
Servizi simulati: window.claude (sample). Chromium su dist-artefatto (G su dist), rete chiusa."""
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

ANAT = ['Il plesso brachiale nasce dalle radici ventrali dei nervi spinali da C5 a T1. Le radici si uniscono in tre tronchi: superiore, medio e inferiore.',
        'Il nervo mediano nasce dai fasci laterale e mediale. Innerva i muscoli flessori dell\'avambraccio e la regione tenar della mano.']
STAT = ['A sampling distribution is the distribution of a statistic over all possible samples of the same size drawn from a population.',
        'The standard error is the standard deviation of the sampling distribution; it shrinks with the square root of the sample size.']
SBAG, GIUS = 'Le radici si uniscono in quattro tronchi [p. 41].', 'Le radici si uniscono in tre tronchi [p. 41].'
Q = {'q': 'Quanti tronchi forma il plesso brachiale?', 'opts': ['Due', 'Tre', 'Quattro', 'Cinque'], 'giusta': 'Quattro', 'spieg': 'Le radici formano quattro tronchi [p. 41].', 'scelta': 'Tre', 'esiti': [0], 'inviati': 1}
R_ERR = {'esito': 'errore', 'prova': 'Le radici si uniscono in tre tronchi: superiore, medio e inferiore', 'pagina': '41', 'perche': 'Il libro elenca tre tronchi.',
         'frasi': [{'prima': SBAG, 'dopo': GIUS}, {'prima': 'I tronchi sono quattro in tutto [p. 41].', 'dopo': 'I tronchi sono tre in tutto [p. 41].'}],
         'domande': [{'n': 1, 'q': Q['q'], 'opts': ['Due', 'Tre', 'Quattro', 'Cinque'], 'giusta': 'Tre', 'spieg': 'Le radici formano tre tronchi [p. 41].'}]}
SAMPLE = """window.__ch = []; window.__gi = []; window.__giu = [true]; window.__vere = ['tre tronchi', 'tre in tutto', 'giusta: Tre', 'diminuisce']; window.__ris = []; window.claude = { use: async c => c !== 'sample' ? null : async (turni, o) => {
  const p = turni.map(t => typeof t.content === 'string' ? t.content : JSON.stringify(t.content)).join('\\n'); let t;
  if (p.includes('segnala che cosa non gli torna')) { window.__ch.push({ p, tier: o.modelTier }); t = JSON.stringify(window.__ris.length > 1 ? window.__ris.shift() : window.__ris[0]); }
  else if (p.includes('Hai UNA frase di un libro')) { window.__gi.push({ p, tier: o.modelTier }); const v = window.__giu, n = (p.match(/Coppia [0-9]+/g) || []).length, l = Array.from({ length: n }, (_, k) => { const m = p.match(new RegExp('Coppia ' + (k + 1) + '\\nA: (.*)\\nB: (.*)')); const si = v[k] ?? v[v.length - 1]; const buona = window.__vere.some(x => m[1].includes(x)) ? 'A' : 'B'; return si ? buona : 'nessuna'; }); t = JSON.stringify({ scelte: l }); }
  else if (p.includes('domande di verifica')) t = JSON.stringify({ domande: [], perche: { q: 'Perché?', attesa: 'Perché sì [p. 41].' } });
  else { if (p.includes('il concetto «tronchi del plesso»')) window.__sp = p; t = 'Spiegazione nuova del concetto scritta adesso [p. 41].'; }
  return { text: t, modelTierApplied: o.modelTier, modelApplied: null }; } };"""
METTI = """([a, s, q, sb]) => { const giorno = ymd(new Date()); return Promise.all([
  Stato.salva({ id: 'pk-cor', type: 'pacchetto', updatedAt: 0, contenuto: { tipo: 'step', id: 'cor-corso', step: 98, titolo: 'Corso', aggiornato: '', proprio: true, risorse: { libri: {}, quiz: {} },
    materie: [{ m: 'A', nome: 'Anatomia', libro: '', sottostep: [{ k: 'A98.1', n: '98.1', titolo: 'Plesso', posizione: '', microstep: [{ n: '98.1.1', schede: [{ id: 'cor-sk', titolo: 'Plesso brachiale', pagine: '41-42' }] }] }] }] } }, true),
  Stato.salva({ id: 'l-anat', type: 'libro', updatedAt: 0, nome: 'Anatomia di prova', materia: 'Anatomia', fonte: 'auto', mappa: { fonte: 'mano', affidabilita: 'esatta', tratti: [{ pdfDa: 1, pdfA: 2, stampDa: 41 }] },
    pdf: [{ nome: 'a.pdf', id: 'locale-a', versione: 'v1', pagine: 2 }] }),
  Stato.salva({ id: 'l-stat', type: 'libro', updatedAt: 0, nome: 'Statistics sample', materia: 'Statistics', fonte: 'auto', mappa: null, pdf: [{ nome: 's.pdf', id: 'locale-s', versione: 'v1', pagine: 2 }] }),
  TestoPdf.inCache('bib:locale-a', 'eol', a), TestoPdf.inCache('bib:locale-s', 'eol', s)]).then(() => caricaMotoreStudio()).then(() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')).then(() => {
    const A = Lezione.idDi('l-anat', [1, 2]), T = Lezione.idDi('l-stat', [1, 2]), r = 'Quattro\\n\\nLe radici formano quattro tronchi [p. 41].';
    Stato.salva({ id: A, type: 'lezione', v: 1, updatedAt: 0, fileId: 'l-anat', pagine: [1, 2], titolo: 'Plesso', voce: 'cor-sk', livello: 'media', pos: 0, schermate: [
      { concetto: 'tronchi del plesso', pagine: [1], livello: 'media', testo: 'Il plesso nasce da C5 a T1 [p. 41].\\n\\n' + sb, altri: { breve: { testo: 'I tronchi sono quattro in tutto [p. 41].' } }, domande: [q] },
      { concetto: 'nervo mediano', pagine: [2], livello: 'media', testo: 'Nasce da due fasci [p. 42].', domande: [{ q: 'Perché?', giusta: 'Perché sì [p. 42].', perche: true, esiti: [] }] }] }, true);
    Stato.salva({ id: T, type: 'lezione', v: 1, updatedAt: 0, fileId: 'l-stat', pagine: [1, 2], titolo: 'Sampling', livello: 'media', pos: 0, schermate: [
      { concetto: 'standard error', pagine: [2], livello: 'media', testo: 'L’errore standard cala con la radice della dimensione del campione [p. 2].\\n\\nSe il campione cresce, l’errore standard aumenta [p. 2].', domande: [{ q: 'Perché?', giusta: 'Perché sì [p. 2].', perche: true, esiti: [] }] }] }, true);
    Stato.salva({ id: 'cr-1', type: 'carta', updatedAt: 0, mazzo: 'mz-err-A98.1', f: q.q, r, tipo: 'base', tag: 'errore', gen: Carte.hash(q.q + '\\n' + r), concetto: 'tronchi del plesso', origine: { domande: [A + '-0-0-0'], scheda: 'cor-sk' } }, true);
    Stato.salva({ id: 'mem-cr-1', type: 'memoria', updatedAt: 0, er: 'carta:cr-1', d: 5, s: 9, due: '2027-01-09', ultimo: giorno, n: 3, lapsi: 0, log: [] }, true);
    Stato.salva({ id: 'dom-1', type: 'domanda', updatedAt: 0, schedaId: 'cor-sk', titolo: 'Plesso', q: q.q, giusta: 'Quattro', spieg: q.spieg, volte: 1, giuste: 0, ultima: giorno, esito: 'sbagliata' }, true); return [A, T]; }); }"""
# la voce di Claude simulata è quella di lezione_lettore.py: una sola copia
VOCE = re.search(r'^TTS = """(.*?)"""', open(os.path.join(RAD, 'test', 'lezione_lettore.py'), encoding='utf-8').read(), re.S | re.M).group(1) + """
;(() => { const u = window.claude.use; window.claude.use = c => c === 'tts' ? Promise.resolve(window.__tts) : u(c); localStorage.setItem('imc-ascolta', '1'); })()"""
PRENDI = "id => JSON.parse(JSON.stringify(Stato.rec.get(id) || null))"

def pagina(b, url, tema='light', scala=1, sample=True, voce=False):   # voce 'lenta': una promessa sola per tutti, come l'host: l'app chiede il tts anche 2 s dopo l'avvio (09-main.ts) e una promessa per richiesta lasciava la prima appesa
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', color_scheme=tema)
    chiudi_rete(ctx, forza=True)
    if sample: ctx.add_init_script(SAMPLE)
    if voce: ctx.add_init_script(VOCE if voce != 'lenta' else VOCE.replace('Promise.resolve(window.__tts)', '(window.__una ??= new Promise(r => { window.__arriva = () => r(window.__tts); }))'))
    ctx.add_init_script(MASCOTTE_SPENTA); pg = ctx.new_page(); pg.perr = []; pg.on('pageerror', lambda e: pg.perr.append(str(e)))
    pg.goto(url + 'index.html'); pg.wait_for_selector('.tabbar')
    if scala != 1: pg.evaluate("s => document.documentElement.style.setProperty('--scala', s)", str(scala))
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.ids = pg.evaluate(METTI, [ANAT, STAT, Q, SBAG]); return pg
def apri(pg, libro):
    pg.evaluate("l => { void Lezione.apri(l, [1, 2]); }", libro); pg.locator('.lz-err').wait_for()
def segnala(pg, testo, ris, aperto=False):
    pg.evaluate("r => { window.__ris = r; window.__ch = []; window.__gi = []; }", ris)
    if not aperto: pg.locator('.lz-err').click()
    pg.locator('.cor textarea').fill(testo); pg.locator('.cor > .btn').click(); pg.locator('.cor-esito h3').wait_for()
    return pg.locator('.cor-esito').inner_text()
def foto(pg, n):
    if FOTO: pg.wait_for_function(FERMO); pg.screenshot(path=os.path.join(FOTO, n + '.png'))
FUORI = """() => { const o = []; for (const e of document.querySelectorAll('.cor *, .lz-err')) { const r = e.getBoundingClientRect(); if (r.width && (r.right > innerWidth + 1 || r.left < -1 || !e.matches('.linguetta') && e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display !== 'inline')) o.push(e.className || e.tagName); } return o; }"""

with sync_playwright() as pw:
    b = pw.chromium.launch(); pg = pagina(b, base); A, T = pg.ids; prima = pg.evaluate(PRENDI, A)
    apri(pg, 'l-anat')
    # A
    t = segnala(pg, 'Il libro dice tre tronchi, non quattro', [R_ERR]); foto(pg, 'cor-errore')
    c = pg.evaluate('window.__ch')
    ok(len(c) == 1 and c[0]['tier'] == 'complex' and ANAT[0][:60] in c[0]['p'] and ANAT[1][:40] not in c[0]['p'], 'A una chiamata, livello migliore, con la pagina del concetto davanti')
    g = pg.evaluate('window.__gi'); ok(len(g) == 1 and 'segnala' not in g[0]['p'] and 'non quattro' not in g[0]['p'] and ANAT[1][:30] not in g[0]['p'] and g[0]['p'].count('Coppia ') == 3, 'A2 un solo giudice, cieco: la frase del libro e 3 coppie, non la segnalazione né le pagine')
    ok('Le radici si uniscono in tre tronchi: superiore, medio e inferiore.' in t and pg.locator('.cor-prova .linguetta', has_text='p. 41').count() == 1, 'A la prova del libro con la sua pagina')
    ok(pg.locator('.cor-coppia').count() == 3 and 'già registrati' in t, 'A prima e dopo: 2 frasi e 1 domanda; dice che i risultati già registrati restano')
    ok(pg.evaluate(PRENDI, A)['schermate'] == prima['schermate'], 'A prima dell\'ok non cambia niente')
    pg.locator('.cor .btn', has_text='Salva la correzione').click(); pg.locator('.cor').wait_for(state='detached')
    s = pg.evaluate(PRENDI, A)['schermate'][0]; d = s['domande'][0]
    ok(GIUS in s['testo'] and 'quattro' not in s['testo'] and 'tre in tutto' in s['altri']['breve']['testo'], 'A corretti il testo che si legge e l\'altro livello')
    ok(d['giusta'] == 'Tre' and d['esiti'] == [1] and 'tre tronchi' in d['spieg'], 'A domanda corretta; la risposta «Tre», segnata sbagliata, ora è giusta')
    ok('tre tronchi' in pg.locator('.lz > .lz-testo').inner_text() and pg.locator('.lz-dom .qz-verdetto.ok').count() == 1, 'A la schermata aperta mostra già la correzione')
    k = pg.evaluate(PRENDI, 'cr-1'); m = pg.evaluate(PRENDI, 'mem-cr-1')
    ok(k['r'].startswith('Tre\n') and 'quattro' not in k['r'].lower() and k['f'] == Q['q'] and pg.evaluate("c => c.gen === Carte.hash(c.f + '\\n' + c.r)", k), 'A flashcard corretta (%r)' % k['r'])
    ok(m['due'] == '2027-01-09' and m['n'] == 3, 'A la memoria della flashcard non cambia')
    x = pg.evaluate(PRENDI, 'dom-1'); ok(x['giusta'] == 'Tre' and x['esito'] == 'giusta' and not pg.evaluate("Domande.aperte().some(d => d.id === 'dom-1')"), 'A2 corretta anche in «Domande sbagliate»: aveva risposto «Tre», esce dagli errori aperti')
    ok('anche in 1 flashcard' in pg.locator('#avvisi').inner_text(), 'A avviso con il numero di flashcard')
    # J: una copia vecchia salvata dopo, altrove
    pg.evaluate("r => { r.updatedAt = Date.now() + 5000; r.pos = 1; Stato.unisci([r]); }", prima); s = pg.evaluate(PRENDI, A)
    ok(s['pos'] == 1 and GIUS in s['schermate'][0]['testo'] and s['schermate'][0]['domande'][0]['giusta'] == 'Tre' and len(s['schermate'][0]['domande']) == 1, 'J copia vecchia salvata dopo: l\'errore non torna')
    pg.locator('#avvisi button', has_text='Annulla').click()
    s = pg.evaluate(PRENDI, A)['schermate'][0]; ok(s['altri']['breve']['testo'] == prima['schermate'][0]['altri']['breve']['testo'] and pg.evaluate(PRENDI, 'dom-1')['esito'] == 'sbagliata', 'A «Annulla» rimette anche l’altro livello e l’errore aperto')
    ok(SBAG in s['testo'] and s['domande'][0]['giusta'] == 'Quattro' and s['domande'][0]['esiti'] == [0] and pg.evaluate(PRENDI, 'cr-1')['r'].startswith('Quattro'), 'A «Annulla» rimette lezione, domanda e flashcard')
    # H + K
    pg.evaluate("() => { const c = Stato.prendi('cr-1'); Stato.salva({ ...c, r: 'Sono 4, lo ricordo con una filastrocca' }, true); }")
    segnala(pg, 'tre, non quattro', [R_ERR]); pg.locator('.cor .btn', has_text='Salva la correzione').click(); pg.locator('.cor').wait_for(state='detached')
    ok('filastrocca' in pg.evaluate(PRENDI, 'cr-1')['r'] and '1 flashcard modificate da te' in pg.locator('#avvisi').inner_text(), 'H la flashcard riscritta dallo studente non si tocca, e lo dice')
    pg.locator('.lz-livelli button', has_text='Dettagliato').click(); pg.wait_for_function("() => !!window.__sp")
    sp = pg.evaluate('window.__sp')
    ok('non «' + SBAG in sp and 'ma «' + GIUS in sp and 'non «' + GIUS not in sp, 'K il livello scritto dopo riceve la correzione')
    pg.context.close()

    # B–E: statistica in inglese
    pg = pagina(b, base); T = pg.ids[1]; prima = pg.evaluate(PRENDI, T); apri(pg, 'l-stat')
    vero = 'it shrinks with the square root of the sample size'
    t = segnala(pg, 'Secondo me non cala con la radice', [{'esito': 'giusto', 'prova': vero, 'pagina': 'p. 2', 'perche': 'Il libro lo dice così.'}]); foto(pg, 'cor-giusto')
    ok('conferma la lezione' in t and vero in t and not pg.locator('.cor-esito .bottoni').count(), 'B il libro dà ragione alla lezione: lo dice, nessun tasto per cambiare')
    t = segnala(pg, 'Chi l\'ha inventato?', [{'esito': 'manca', 'perche': 'Non si parla di autori.'}], aperto=True)
    ok('non basta' in t and len(pg.evaluate('window.__ch')) == 1, 'C pagine che non bastano: lo dice')
    err2 = 'Se il campione cresce, l’errore standard aumenta [p. 2].'
    falsa = {'esito': 'errore', 'prova': 'the standard error always grows when the sample is larger', 'pagina': '2', 'perche': 'x', 'frasi': [{'prima': err2, 'dopo': 'Inventata [p. 2].'}]}
    t = segnala(pg, 'Aumenta o cala?', [falsa], aperto=True); c = pg.evaluate('window.__ch')
    ok('Nessuna correzione sicura' in t and len(c) == 2 and 'non andava' in c[1]['p'], 'D prova inventata: seconda richiesta col motivo, poi nessuna proposta')
    buona = {'esito': 'errore', 'prova': vero, 'pagina': '2', 'perche': 'Cala.', 'frasi': [{'prima': 'Se il campione cresce, l\'errore standard aumenta', 'dopo': 'Se il campione cresce, l’errore standard diminuisce.'}]}
    num = json.loads(json.dumps(buona)); num['frasi'][0]['dopo'] = 'Se il campione cresce, l’errore standard cala del 37% [p. 2].'
    t = segnala(pg, 'Aumenta o cala?', [num, buona], aperto=True); c = pg.evaluate('window.__ch')
    ok('37' in c[-1]['p'] and len(c) == 2 and 'diminuisce' in t and '37%' not in t, 'E numero che il libro non ha: rifiutato, vale la seconda risposta')
    ok(pg.evaluate(PRENDI, T)['schermate'] == prima['schermate'], 'B–E senza l\'ok la lezione è identica')
    pg.locator('.cor .btn', has_text='Lascia').click(); pg.locator('.cor').wait_for(state='detached')
    segnala(pg, 'Aumenta o cala?', [buona]); pg.locator('.cor .btn', has_text='Salva la correzione').click(); pg.locator('.cor').wait_for(state='detached')
    ok('l’errore standard diminuisce [p. 2].' in pg.evaluate(PRENDI, T)['schermate'][0]['testo'], 'E salvata: la frase tiene la sua pagina')
    # M: il giudice non conferma → niente, e non si riprova; una sola coppia confermata → le altre cadono
    pg.context.close(); pg = pagina(b, base); A, T = pg.ids; prima = pg.evaluate(PRENDI, A); apri(pg, 'l-anat')
    pg.evaluate("() => { window.__giu = [false]; }"); t = segnala(pg, 'Sono sicuro che sono tre!', [R_ERR]); foto(pg, 'cor-dubbio')
    ok('Nessuna correzione sicura' in t and 'non lo conferma' in t and 'tre tronchi: superiore' in t and pg.locator('.cor-esito .btn').count() == 0 and pg.evaluate('[window.__ch.length, window.__gi.length]') == [1, 1], 'M il giudice non conferma: nessun tasto per salvare, la frase del libro si legge, nessun secondo tentativo')
    pg.evaluate("() => { window.__giu = [true, false, false]; }"); t = segnala(pg, 'tre, non quattro', [R_ERR], aperto=True)
    ok(pg.locator('.cor-coppia').count() == 1 and 'Altre 2 modifiche sono state scartate' in t, 'M confermata una su tre: si propone quella, e dice che le altre sono scartate'); ok(pg.evaluate(PRENDI, A)['schermate'] == prima['schermate'], 'M senza l’ok non cambia niente')
    # N: «Annulla» dopo che dal telefono è arrivata una risposta nuova; O: flashcard ed errore arrivati dopo la correzione
    pg.evaluate("() => { window.__giu = [true]; }"); segnala(pg, 'tre, non quattro', [R_ERR], aperto=True); pg.locator('.cor .btn', has_text='Salva la correzione').click(); pg.locator('.cor').wait_for(state='detached')
    pg.evaluate("id => { const r = JSON.parse(JSON.stringify(Stato.rec.get(id))); r.updatedAt = Date.now() + 5000; r.schermate[0].domande[0].esiti = [1, 0]; r.schermate[0].domande[0].scelta = 'Due'; Stato.unisci([r]); }", A)
    pg.locator('#avvisi button', has_text='Annulla').click(); d = pg.evaluate(PRENDI, A)['schermate'][0]['domande'][0]
    ok(d['giusta'] == 'Quattro' and len(d['esiti']) == 2 and d['scelta'] == 'Due', 'N «Annulla» dopo la sincronizzazione: la risposta data sul telefono resta (%s, %s)' % (d['esiti'], d['scelta']))
    segnala(pg, 'tre, non quattro', [R_ERR]); pg.locator('.cor .btn', has_text='Salva la correzione').click(); pg.locator('.cor').wait_for(state='detached')
    pg.evaluate('''([id, q]) => { const r = 'Quattro\\n\\nLe radici formano quattro tronchi [p. 41].'; Stato.unisci([{ id: 'cr-2', type: 'carta', updatedAt: Date.now(), mazzo: 'mz-err-A98.1', f: q.q, r, tipo: 'base', tag: 'errore', gen: Carte.hash(q.q + '\\n' + r), origine: { domande: [id + '-0-0-0'], scheda: 'cor-sk' } },
      { id: 'dom-2', type: 'domanda', updatedAt: Date.now(), schedaId: 'cor-sk', titolo: 'Plesso', q: q.q, giusta: 'Quattro', spieg: q.spieg, volte: 1, giuste: 0, ultima: '2026-12-23', esito: 'sbagliata' }]); }'''.replace('\\\\', '\\'), [A, Q])
    pg.wait_for_function("() => Stato.prendi('cr-2').r.startsWith('Tre')", timeout=8000); k = pg.evaluate(PRENDI, 'cr-2')
    ok('quattro' not in k['r'].lower() and pg.evaluate(PRENDI, 'dom-2')['giusta'] == 'Tre', 'O flashcard ed errore arrivati dopo la correzione: corretti da soli (%r)' % k['r'])
    # P (verifica di D): «Annulla» disfa anche ciò che è arrivato dopo il Salva; le risposte date altrove nelle ALTRE schermate restano
    pg.evaluate("id => { const r = JSON.parse(JSON.stringify(Stato.rec.get(id))); r.updatedAt = Date.now() + 9000; r.schermate[1].domande[0].esiti = [1, 1, 1]; Stato.unisci([r]); }", A)
    pg.evaluate("() => { const c = Stato.prendi('cr-1'); Stato.salva({ ...c, f: c.f + ' (nota mia)' }); }")
    pg.locator('#avvisi button', has_text='Annulla').click(); pg.locator('#avvisi', has_text='hai cambiato dopo').wait_for(timeout=4000)
    ok(pg.evaluate(PRENDI, 'cr-2')['r'].startswith('Quattro') and pg.evaluate(PRENDI, 'dom-2')['giusta'] == 'Quattro' and pg.evaluate(PRENDI, 'dom-2')['esito'] == 'sbagliata', 'P «Annulla» rimette anche flashcard ed errore corretti all’arrivo (%r)' % pg.evaluate(PRENDI, 'cr-2')['r'][:20])
    ok(pg.evaluate(PRENDI, 'cr-1')['f'].endswith('(nota mia)') and 'Una flashcard che hai cambiato dopo resta corretta' in pg.locator('#avvisi').inner_text(), 'P la flashcard annotata dallo studente resta, e lo dice')
    ok(len(pg.evaluate(PRENDI, A)['schermate'][1]['domande'][0]['esiti']) == 3, 'P le risposte date su un altro dispositivo in un’altra schermata non si perdono')
    # Q: flashcard ancora sbagliata già sul disco (arrivata con l’app chiusa): si corregge quando si apre la lezione
    segnala(pg, 'tre, non quattro', [R_ERR]); pg.locator('.cor .btn', has_text='Salva la correzione').click(); pg.locator('.cor').wait_for(state='detached')
    pg.evaluate("() => { const c = Stato.prendi('cr-2'), r = 'Quattro\\n\\nLe radici formano quattro tronchi [p. 41].'; Stato.salva({ ...c, r, gen: Carte.hash(c.f + '\\n' + r) }); }".replace('\\\\', '\\')); prima_q = pg.evaluate(PRENDI, 'cr-2')['r']
    pg.evaluate("() => { document.querySelectorAll('.visore').forEach(x => x.remove()); void Lezione.apri('l-anat', [1, 2]); }"); pg.wait_for_function("() => Stato.prendi('cr-2').r.startsWith('Tre')", timeout=8000)
    ok(prima_q.startswith('Quattro'), 'Q flashcard sbagliata già sul disco: corretta aprendo la lezione')
    # F: senza le pagine del libro
    n = pg.evaluate("() => { window.__ch = []; Correggi.apri(Lezione.prendi(%s), {}, [], () => {}); return [window.__ch.length, document.querySelector('#avvisi').textContent, !!document.querySelector('.cor')]; }" % json.dumps(T))
    ok(n[0] == 0 and 'non è disponibile' in n[1] and not n[2], 'F libro non disponibile: lo dice, nessuna chiamata')
    ok(not pg.perr, 'nessun errore nella pagina %s' % pg.perr[:2]); pg.context.close()

    # I: 360 px, due grandezze, chiaro e scuro
    for tema, sc in (('light', 1), ('dark', 1), ('light', 1.25), ('dark', 1.25)):
        pg = pagina(b, base, tema, sc); apri(pg, 'l-anat'); pg.locator('.lz-err').scroll_into_view_if_needed(); foto(pg, 'cor-tasto-%s-%s' % (tema, sc)); bb = pg.locator('.lz-err').bounding_box(); h0 = bb['height']; ok(bb['width'] < 180, 'L tasto largo quanto il testo (%d px)' % bb['width']); a = pg.evaluate(FUORI)
        segnala(pg, 'Il libro dice tre tronchi, non quattro', [R_ERR]); foto(pg, 'cor-%s-%s' % (tema, sc)); a += pg.evaluate(FUORI)
        pg.locator('.cor .btn', has_text='Lascia').scroll_into_view_if_needed(); foto(pg, 'cor-fondo-%s-%s' % (tema, sc)); a += pg.evaluate(FUORI)
        ok(not a and h0 >= 44, 'I 360 px, %s, testo %s: niente esce né si taglia, tasto alto %d px %s' % (tema, sc, h0, a[:3])); pg.context.close()

    # R: la voce e la correzione
    ULT = "() => { const l = __s.letture.at(-1); return [__s.letture.length, l.r[0].id, l.r[0].text, __tts.active()]; }"
    def dopo(pg, js, m):
        try: pg.wait_for_function(js, timeout=5000); si = True
        except Exception as e: si = False; print('      ', str(e)[:60], pg.evaluate(ULT))
        ok(si, m)
    def salva_cor(pg): pg.locator('.cor .btn', has_text='Salva la correzione').click(); pg.locator('.cor').wait_for(state='detached')
    for caso in ('legge', 'pausa', 'finita'):
        pg = pagina(b, base, voce=True); apri(pg, 'l-anat'); pg.wait_for_function("() => __s.sb > 0 && document.querySelector('.lz-voce')"); pg.evaluate("() => __accendi()"); pg.wait_for_function("() => __tts.active()")
        pg.evaluate("() => { __passo(); __passo(); }"); pg.wait_for_function("() => document.querySelector('.lz p.ora')?.textContent.includes('quattro tronchi')")
        if caso == 'legge':
            pg.locator('.lz-err').click(); dopo(pg, "() => !LezioneVoce.parla && (!__tts.active() || __s.ev.at(-1) === 'pause')", 'R foglio aperto: la voce tace')
            pg.keyboard.press('Escape'); pg.locator('.cor').wait_for(state='detached'); pg.locator('.lz-voce [data-az=pausa]').click(); dopo(pg, "() => __tts.active() && __s.letture.at(-1).r[0].id === 'p1'", 'R chiuso senza cambiare niente: «Riprendi» rilegge il paragrafo dall’inizio')
        if caso == 'pausa': pg.locator('.lz-voce [data-az=pausa]').click()
        if caso == 'finita': pg.evaluate("() => __passo()"); pg.wait_for_function("() => document.querySelector('.lz-voce [data-az=pausa]').textContent === 'Riascolta'")
        n = pg.evaluate(ULT)[0]; segnala(pg, 'tre, non quattro', [R_ERR]); salva_cor(pg); pg.wait_for_function("() => document.querySelector('.lz-testo').textContent.includes('tre tronchi')")
        pg.wait_for_function(FERMO); ok(pg.evaluate(ULT)[0] == n and not pg.evaluate("() => LezioneVoce.parla"), 'R %s: corretta la lezione, la voce non riparte da sola' % caso); pg.locator('.lz-voce [data-az=pausa]').click()
        dopo(pg, "() => { const l = __s.letture.at(-1); return __tts.active() && l.r.some(x => x.id === 'p1' && x.text.includes('tre tronchi')) && !l.r.some(x => x.text.includes('quattro')) && l.r[0].id === '%s'; }" % ('t' if caso == 'finita' else 'p1'), 'R %s: poi dice il testo corretto' % caso)
        ok(not pg.perr, 'R %s: nessun errore %s' % (caso, pg.perr[:2])); pg.context.close()

    pg = pagina(b, base, voce='lenta'); apri(pg, 'l-anat'); pg.wait_for_function("() => document.querySelector('.lz-voce-n')?.textContent === 'Preparo la voce…'"); pg.locator('.lz-err').click(); pg.locator('.cor textarea').wait_for()
    pg.evaluate("() => { __accendi(); __arriva(); }"); pg.wait_for_function("() => __s.sb > 0"); pg.wait_for_function(FERMO)
    ok(pg.evaluate("() => __s.letture.length") == 0 and not pg.evaluate("() => LezioneVoce.parla"), 'R foglio aperto mentre la voce si prepara: arrivata, aspetta')
    pg.keyboard.press('Escape'); pg.locator('.cor').wait_for(state='detached'); pg.locator('.lz-voce [data-az=pausa]').click(); dopo(pg, "() => __tts.active() && __s.letture.at(-1).r[0].id === 't'", 'R e «Riprendi» comincia dal titolo'); ok(not pg.perr, 'R voce lenta: nessun errore %s' % pg.perr[:2]); pg.context.close()

    # 25/12 (rosso in CI 51694393644): Wind al leggio arrivato dopo la scritta la copriva con «Paragrafo 0 di 0» per 15 s
    pg = pagina(b, base, voce='lenta'); ferme = []; pg.route('**/leggio.js*', lambda r: ferme.append(r)); apri(pg, 'l-anat'); SCR = "() => document.querySelector('.lz-voce-n')?.textContent"
    pg.wait_for_function("() => document.querySelector('.lz-voce-n')?.textContent === 'Preparo la voce…'"); ferme[0].continue_(); pg.wait_for_function("() => typeof Leggio !== 'undefined'"); pg.wait_for_function(FERMO)
    t = pg.evaluate(SCR); ok(t == 'Preparo la voce…', 'R Wind arriva dopo: la barra dice ancora che la voce si prepara (%s)' % t)
    pg.evaluate("() => { __accendi(); __arriva(); }"); dopo(pg, "() => __tts.active() && /^Paragrafo 1 di 2$/.test(document.querySelector('.lz-voce-n').textContent)", 'R la voce arriva: «Paragrafo 1 di 2»'); ok(not pg.perr, 'R Wind tardi: nessun errore %s' % pg.perr[:2]); pg.context.close()

    # G: PWA: nessun tasto, una riga che dice dove si corregge
    pg = pagina(b, base2, sample=False); pg.evaluate("l => { void Lezione.apri(l, [1, 2]); }", 'l-anat'); pg.locator('.lz-fonti-riga').wait_for()
    ok(not pg.locator('.lz-err').count() and 'Si corregge in Claude' in pg.locator('.lz-fonti-riga').inner_text(), 'G nella PWA nessun tasto: una riga dice che si corregge in Claude'); foto(pg, 'cor-pwa'); pg.context.close()
    b.close()
srv.shutdown(); srv2.shutdown()
print('TUTTO OK lezione_correggi' if not err else 'FALLITI: ' + ' | '.join(err)); raise SystemExit(1 if err else 0)
