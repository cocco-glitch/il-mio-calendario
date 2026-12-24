"""Parte comune di chiedi_barra.py e chiedi_voci.py: artefatto e PWA serviti, AI, voce e libro finti, la lezione del glicine aperta."""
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
