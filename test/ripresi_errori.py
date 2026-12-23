"""23/12/2026 (voce chiesta dall'utente): «Ripresi dai tuoi errori». Finita la lezione con Wind, un foglio ripropone 2-3 domande sbagliate altrove su qualcosa
che c'entra, anche di altre materie. Biologia in italiano, fisica in italiano, economia in inglese.
- A in Claude: all'ultima schermata UNA chiamata Veloce, solo con gli errori ancora aperti; dopo «Fine» il foglio, con materia, pagina e concetto in comune.
- B la lezione resta identica. - C «La sapevo»: esce dagli errori e la flashcard gemella ha UN ripasso, non due; «Non la sapevo» resta aperta.
  Una flashcard diversa che comincia con le stesse lettere non si tocca. - D un errore di una lezione senza scheda si aggiorna nella sua lezione. - E riaperta oggi: né altre chiamate né le stesse domande; un errore nuovo: si
  giudica solo quello; con più di 12 errori in comune, una chiamata sola anche se la schermata si ridisegna. - F mentre la voce legge non parte niente. - G app installata, senza chiave né rete: stesso foglio dal verdetto arrivato con la
  sync, nessuna chiamata; senza verdetto niente foglio. - H niente esce né si taglia da 360 a 430 px, testo 1 e 1,25. - I risposta illeggibile o AI ferma: la lezione si chiude come sempre.
Servizi simulati: window.claude (sample). Chromium su dist-artefatto (G su dist), rete chiusa. Il codice puro: test/ripresi.mjs."""
import json, os, subprocess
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
      { concetto: 'Division of labour', pagine: [1], livello: 'media', testo: 'x', domande: [{ q: 'What does division of labour raise?', opts: ['Output per worker', 'Rent', 'Tax', 'Risk'], giusta: 'Output per worker', spieg: 'Workers specialise [p. 12].', scelta: 'Rent', esiti: [0] }] }] }, true);
    return Promise.resolve(Stato.svuotaCoda?.()).then(() => [A, T]); }); }"""
PRENDI = "id => JSON.parse(JSON.stringify(Stato.rec.get(id) || null))"
FOGLIO = 'dialog[open]:has(.ripresi)'
FUORI = """() => [...document.querySelectorAll('.ripresi *')].filter(e => { const r = e.getBoundingClientRect(); return r.width && (r.right > innerWidth + .5 || r.left < -.5 || e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display !== 'inline'); }).map(e => e.tagName + '.' + e.className + ' ' + e.textContent.slice(0, 30))"""

# 23/12 (B): questo passo è caduto due volte senza dire perché (testo 1,25, 360 px). Se ricade, il messaggio dice quante schede c'erano, chi ha chiamato l'AI e che finestre erano aperte
SPIA = r"""() => { window.__ai = []; for (const k of ['chiedi', 'testo']) { const f = IA[k]; IA[k] = (...a) => { window.__ai.push(k + ' ' + JSON.stringify(a).slice(0, 160) + ' @ ' + Error().stack.split('\n').slice(2, 7).join(' < ')); return f(...a); }; } }"""
STATO = "() => ({ voci: document.querySelectorAll('.ripresi .dom-voce').length, ai: window.__ai, finestre: [...document.querySelectorAll('dialog')].map(d => [d.className, d.open, d.textContent.slice(0, 60)]) })"

def pagina(b, url, sample=True, largo=360, scala=1, tema='light'):
    ctx = b.new_context(viewport={'width': largo, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', color_scheme=tema)
    chiudi_rete(ctx, forza=True)
    if sample: ctx.add_init_script(SAMPLE)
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
SCH = "id => JSON.stringify(Stato.rec.get(id).schermate)"

with sync_playwright() as pw:
    b = pw.chromium.launch()
    # G + H: app installata
    for giro in range(24):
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
