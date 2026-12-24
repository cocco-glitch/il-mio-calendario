"""Voce 2 dei rimandi (23/12/2026, sessione E): «Figura 2.1» nel testo della lezione è un tasto.
- A ogni nome della figura del libro è un tasto; la Tabella 2.1 e la Figura 9.9 (che non ci sono) restano testo; le parole del paragrafo non cambiano.
  Nemmeno la Figura 2.1a: la sua didascalia sta a p. 43, fuori dalle pagine della lezione, e non è un riquadro della 2.1.
- B il tocco sul nome apre il riquadro (lezione_lettere.py); da lì il visore grande: il volo parte dal rettangolo delle parole; «Chiudi» la fa rientrare lì, poi il fuoco torna al tasto.
- C il volo dura al massimo 300 ms e usa solo transform e opacity; con «riduci movimento» nessuna animazione.
- D se le parole non si vedono più, si chiude in dissolvenza, senza volare fuori dallo schermo.
- E senza PDF sul dispositivo il nome apre il libro alla pagina (N49, 24/12: la didascalia che lo faceva non c'è più).
- F la voce: il testo del tasto conta nell'evidenziatore (non è una linguetta) e una seconda passata non crea tasti dentro i tasti.
- G 360 px senza scorrimento orizzontale, area di tocco alta almeno 24 px, contrasto almeno 4,5:1 nei due temi, 0 errori di pagina.
- I (rilievo di D, 23/12) lettere e riquadri: 3a e 3b aprono ognuna la sua e la lettera sta nel nome toccabile; con la sola Figura 3, «3b» apre quella; con le sole 3a e 3b,
  «Figura 3» resta testo; «3 a pagina 12», «3 e 4», «3 a cell» non sono lettere; «A.4» non è la 4; la didascalia resta «Figura 3b».
  «6a» con la sua didascalia altrove nel libro resta testo; «Figura 2.1Titolo» è la 2.1; in «Figure 2.1 e 2.11» si tocca anche la seconda, ma non «4 patients», «4,5 mg», «4%». IT ed EN, più materie.
- J (24/12) le figure che il testo non nomina stanno in una riga sola, «Altre figure», nell'ordine del libro; se le nomina tutte, nessuna riga.
- K (23/12) due «Figura 2.1» da due PDF o capitoli: il nome apre quella della pagina citata nel paragrafo, se la citazione non ne indica una sola, il nome resta testo e le figure vanno nella riga in fondo, ognuna con la sua pagina.
- H (scelta B dell'utente, 23/12) niente fondo giallo: sottolineato e del colore di «Chiudi»; con la voce sopra (evidenziatore a parole o paragrafo giallo) resta a 4,5:1 e sottolineato.
Servizi simulati: window.claude (sample) e PDF di prova da test/lezione_figure.py. Chromium 360×780, build artefatto."""
import os, re, subprocess, sys
RAD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, os.path.join(RAD, 'test'))
from playwright.sync_api import sync_playwright
from comune import servi, MASCOTTE_SPENTA
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
ns = {}; exec(re.search(r"^def pdf\(.*?(?=^SAMPLE = )", open(os.path.join(RAD, 'test', 'lezione_figure.py'), encoding='utf-8').read(), re.S | re.M).group(0), ns)
ns['ANAT'][1].append('Si veda anche la Figura 9.9 del capitolo dopo.'); ns['ANAT'][1].append('Il dettaglio sta nella Figura 2.1a, più avanti.'); ns['ANAT'][2].append('Figura 2.1a Sezione del plesso')   # se no Locale.fedele toglie la frase: numero non nelle pagine
TESTO = "Come mostra la Figura 2.1, i tronchi diventano fasci; la Tabella 2.1 non c'è [p. 42].\n\nNella *Fig. 2.1* i fasci stanno attorno all'arteria, la Figura 9.9 no, la Figura 2.1a nemmeno [p. 42]."
SAMPLE = """window.claude = { use: async c => c !== 'sample' ? null : async (t, o) => ({ text: t.map(x => x.content).join('').includes('domande di verifica')
  ? JSON.stringify({ domande: [], perche: { q: 'Perché?', attesa: 'Perché sì [p. 42].' } }) : """ + repr(TESTO) + """, modelTierApplied: o.modelTier, modelApplied: null }) };
  window.__voli = []; const an = Element.prototype.animate; Element.prototype.animate = function (k, o) { if (this.closest('.fig-zoom')) window.__voli.push({ c: this.className, k: JSON.parse(JSON.stringify(k)), ms: o.duration || o }); return an.call(this, k, o); };"""
FERMO = "() => !document.getAnimations().some(a => a.playState === 'running' && a.effect.getTiming().iterations !== Infinity)"
with sync_playwright() as pw:
    b = pw.chromium.launch()
    def nuova(**k):
        ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', **k)
        ctx.add_init_script(SAMPLE); ctx.add_init_script(MASCOTTE_SPENTA); pg = ctx.new_page(); pg.perr = []; pg.on('pageerror', lambda e: pg.perr.append(str(e)))
        pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
        return pg
    def lezione(pg, con_pdf=True):
        pg.evaluate("""async ([a, pa, si]) => { await caricaFontiStudio(); if (si) await PdfCache.conserva('locale-ft', new Uint8Array(pa), 'v1');
          await Promise.all([Stato.salva({ id: 'ft', type: 'libro', updatedAt: 0, nome: 'Anatomia', materia: 'Anatomia', fonte: 'auto',
            mappa: { fonte: 'mano', affidabilita: 'esatta', tratti: [{ pdfDa: 1, pdfA: 3, stampDa: 41 }] }, pdf: [{ nome: 'a.pdf', id: 'locale-ft', versione: 'v1', pagine: 3 }] }), TestoPdf.inCache('bib:locale-ft', 'eol', a)]);
          await caricaChunk('lezione.js', () => typeof Lezione !== 'undefined'); Lezione.apri('ft', [2], { titolo: 'Plesso', concetti: ['fasci e figura'] }); }""", [['\n'.join(r) for r in ns['ANAT']], ns['pdf'](ns['ANAT']), con_pdf])
        pg.wait_for_selector('.lz-testo .linguetta', timeout=10000); pg.wait_for_selector('.lz-rim', timeout=10000)
    pg = nuova(); lezione(pg)
    t = pg.evaluate("() => ({ b: [...document.querySelectorAll('.lz-rim')].map(x => x.textContent), p: [...document.querySelectorAll('.lz-testo > p')].map(p => p.textContent.replace(/\\s+/g, ' ')), a: document.querySelector('.lz-rim').getAttribute('aria-label') })")
    ok(t['b'] == ['Figura 2.1', 'Fig. 2.1'], f'A i nomi della figura del libro sono tasti, gli altri no {t["b"]}')
    ok('Come mostra la Figura 2.1, i tronchi' in t['p'][0] and 'Nella Fig. 2.1 i fasci' in t['p'][1], f'A le parole del paragrafo non cambiano {t["p"]}')
    ok(t['a'] == 'Figura 2.1, apri la figura', f'A il nome per lo screen reader comincia con le parole scritte («{t["a"]}»)')
    if os.environ.get('IMC_FOTO'): pg.screenshot(path=os.path.join(os.environ['IMC_FOTO'], 'figura_testo.png'))
    R = "() => { const r = document.querySelector('.lz-rim').getBoundingClientRect(); return [r.left, r.top, r.width]; }"
    pg.wait_for_function(FERMO)   # a entrata finita: misurate prima, le parole si spostavano di 97 px fra la misura e il tocco
    pg.locator('.lz-rim').first.click(); pg.wait_for_function(FERMO); r = pg.evaluate(R); pg.locator('.lz-apre').click(); pg.wait_for_function("() => window.__voli.some(v => v.c === 'fig-zoom-tela')"); pg.wait_for_function(FERMO)
    if os.environ.get('IMC_FOTO'): pg.screenshot(path=os.path.join(os.environ['IMC_FOTO'], 'figura_aperta.png'))
    tela = pg.evaluate("() => { const r = document.querySelector('.fig-zoom-tela').getBoundingClientRect(); return [r.left, r.top, r.width]; }")
    su = pg.evaluate("() => window.__voli.splice(0)"); volo = [v for v in su if v['c'] == 'fig-zoom-tela'][0]
    def arriva(tr): dx, dy, s = map(float, re.match(r'translate\((.*?)px, ?(.*?)px\) scale\((.*?)\)', tr).groups()); return abs(tela[0] + dx - r[0]) < 1 and abs(tela[1] + dy - r[1]) < 1 and abs(tela[2] * s - r[2]) < 1
    ok(arriva(volo['k'][0]['transform']) and volo['k'][1]['transform'] == 'none', f'B il volo parte dal rettangolo delle parole ({volo["k"][0]})')
    pg.get_by_role('button', name='Chiudi la figura').click(); pg.wait_for_selector('.fig-zoom', state='detached', timeout=2000)
    giu = pg.evaluate("() => window.__voli.splice(0)"); rit = [v for v in giu if v['c'] == 'fig-zoom-tela']
    ok(len(rit) == 1 and rit[0]['k'][0]['transform'] == 'none' and arriva(rit[0]['k'][1]['transform']), f'B «Chiudi» la fa rientrare nello stesso rettangolo ({rit})')
    ok(pg.evaluate("() => document.activeElement.className") == 'lz-rim', 'B il fuoco torna sul tasto nel testo')
    ok(all(v['ms'] <= 300 and all(set(k) <= {'transform', 'opacity'} for k in v['k']) for v in su + giu), f'C al massimo 300 ms, solo transform e opacity ({[v["ms"] for v in su + giu]})')
    pg.evaluate("() => { window.__voli.length = 0; }"); pg.locator('.lz-rim').first.click(); pg.locator('.lz-apre').click(); pg.wait_for_function("() => window.__voli.some(v => v.c === 'fig-zoom-tela')"); pg.wait_for_function(FERMO)
    pg.evaluate("() => { window.__voli.length = 0; document.querySelector('.lz-rim').getBoundingClientRect = () => new DOMRect(16, -400, 70, 20); }"); pg.keyboard.press('Escape'); pg.wait_for_selector('.fig-zoom', state='detached', timeout=2000)
    ok(not pg.evaluate("() => window.__voli.some(v => v.c === 'fig-zoom-tela')") and pg.locator('.lz').count() == 1, 'D parole fuori dallo schermo: dissolvenza, e la lezione resta aperta')
    f = pg.evaluate("""() => { const r = document.createElement('div'), p = document.createElement('p'); r.className = 'lz-ripara'; p.textContent = 'Riguarda la Figura 2.1.'; r.append(p); document.querySelector('.lz').append(r); const n = document.querySelectorAll('.lz-rim').length;
      FigureLibro.lega(); FigureLibro.lega(); const z = [n, document.querySelectorAll('.lz-rim').length, document.querySelectorAll('.lz-rim .lz-rim').length, !!document.querySelector('.lz-rim').closest('.linguetta'), p.textContent]; r.remove(); return z; }""")
    ok(f == [2, 3, 0, False, 'Riguarda la Figura 2.1.'], f'F rispiegazione passata due volte: un tasto solo, e non è una linguetta ({f})')
    cr = []
    for tema in ('light', 'dark'):   # col cambio vero (applicaTema calcola --accento-testo): scrivere solo data-tema lascia l'accento del tema di prima
        pg.emulate_media(color_scheme=tema); pg.wait_for_function("t => document.documentElement.dataset.tema === t", arg='scuro' if tema == 'dark' else 'chiaro')
        g = pg.evaluate("""async () => { const x = document.querySelector('.lz-rim'), r = x.getBoundingClientRect(), a = getComputedStyle(x, '::after'), c = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
      const px = l => { c.clearRect(0, 0, 1, 1); l.forEach(k => { c.fillStyle = k; c.fillRect(0, 0, 1, 1); }); return [...c.getImageData(0, 0, 1, 1).data].slice(0, 3); };
      const lum = v => { const [r, g, b] = v.map(k => (k /= 255) <= .04045 ? k / 12.92 : ((k + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b; };
      const cr = []; { await new Promise(r => setTimeout(r, 500));   // i colori dei tasti cambiano in transizione
        const s = getComputedStyle(x), f = getComputedStyle(document.querySelector('.visore-dentro')).backgroundColor, p = lum(px([f, s.backgroundColor])), q = lum(px([f, s.backgroundColor, s.color])); cr.push([(Math.max(p, q) + .05) / (Math.min(p, q) + .05), f]); 
        // H: colore di «Chiudi»; poi il giallo della voce sopra: a parole (::highlight mette fondo e colore) e sul paragrafo intero
        const radice = getComputedStyle(document.documentElement), evid = radice.getPropertyValue('--evid'), su = radice.getPropertyValue('--su-evid'), lz = document.querySelector('.lz'), P = x.closest('p'), rap = (...l) => { const a = lum(px(l.slice(0, -1))), b = lum(px(l)); return (Math.max(a, b) + .05) / (Math.min(a, b) + .05); };
        const riga = { chiudi: getComputedStyle(document.querySelector('.lz-err')).color === s.color, fondo: s.backgroundColor, linea: s.textDecorationLine, parole: rap(f, evid, su) };
        P.classList.add('ora'); await new Promise(r => setTimeout(r, 400)); const o = getComputedStyle(x); riga.paragrafo = rap(f, getComputedStyle(P).backgroundColor, o.color); riga.lineaOra = o.textDecorationLine; P.classList.remove('ora'); await new Promise(r => setTimeout(r, 400)); (window.__H ||= []).push(riga); }
      return { h: r.height - parseFloat(a.top) - parseFloat(a.bottom), la: r.width - parseFloat(a.left) - parseFloat(a.right), w: document.documentElement.scrollWidth, v: [...document.querySelectorAll('.visore-corpo')].every(x => x.scrollWidth <= x.clientWidth + 1), cr }; }"""); cr += g['cr']
    ok(g['w'] <= 360 and g['v'] and g['h'] >= 24, f'G 360 px, area di tocco {g["la"]:.0f}×{g["h"]:.0f} px')
    if os.environ.get('IMC_FOTO'): pg.screenshot(path=os.path.join(os.environ['IMC_FOTO'], 'figura_scuro.png'))
    H = pg.evaluate("() => window.__H"); ok(len(H) == 2 and all(x['chiudi'] and x['fondo'] == 'rgba(0, 0, 0, 0)' and x['linea'] == x['lineaOra'] == 'underline' and x['parole'] >= 4.5 and x['paragrafo'] >= 4.5 for x in H), f'H colore di «Chiudi», senza fondo, sottolineato anche sotto il giallo della voce ({H})')
    ok(all(c[0] >= 4.5 for c in cr), f'G contrasto nei due temi {cr}'); perr = pg.perr[:]
    # I: nodi staccati e ritaglio finto (PaginaLibro.immagine): si prova la regola che lega nome e figura, didascalia per didascalia
    LETTERE = """async casi => { const vI = PaginaLibro.immagine, vP = PaginaLibro.pagina, vU = PaginaLibro.una, vZ = document.body.append; const out = [];
      const px = 'data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw==';
      PaginaLibro.immagine = async () => px; PaginaLibro.una = async (k, l, n, f) => f(await PaginaLibro.pagina(l, n)); PaginaLibro.pagina = async () => ({ n: 1, doc: { getPage: async () => ({ getViewport: () => ({ width: 100, height: 100, convertToViewportPoint: (x, y) => [x, y] }), getOperatorList: async () => ({ fnArray: [], argsArray: [] }), getTextContent: async () => ({ items: [] }) }) } });
      try { for (const [k, [dd, ps, altre]] of casi.entries()) {
        const testo = document.createElement('div'), dentro = document.createElement('div'); dentro.append(testo); document.querySelector('.lz').append(dentro);
        ps.forEach(x => { const p = document.createElement('p'); p.textContent = x; testo.append(p); });
        const pag = l => l.map((d, j) => ({ n: j + 1, s: String(j + 1), testo: d })); await FigureLibro.metti(testo, { id: 'lett' + k, pdf: [] }, pag(dd), pag(dd.concat(altre))); await new Promise(r => setTimeout(r));
        const apre = [];
        for (const b of testo.querySelectorAll(':scope > p .lz-rim')) { b.click(); await new Promise(r => setTimeout(r)); const z = document.querySelector('.fig-zoom'); apre.push([b.textContent, z.getAttribute('aria-label')]); z.remove(); }
        const D = r => r.fig.d.textContent.replace(/ p\\. \\d+$/, ''), tutti = [...testo.querySelectorAll('.lz-rim')], una = [...new Set(tutti.map(D))];
        out.push({ apre, altre: [...testo.querySelectorAll('.lz-altre .lz-rim')].map(D), riga: [...testo.querySelectorAll('.lz-altre')].map(x => x.textContent), num: tutti.map(r => r.fig.d.querySelector('b').textContent.replace(/^[^ ]+ /, '')), dide: una, parole: [...testo.querySelectorAll(':scope > p')].map(p => p.textContent).join('|') === ps.join('|') }); dentro.remove(); }
      } finally { PaginaLibro.immagine = vI; PaginaLibro.pagina = vP; PaginaLibro.una = vU; } return out; }"""
    A, B, TRE = 'Figura 3a Cellula animale', 'Figura 3b Cellula vegetale', 'Figura 3 Il miocardio'
    LET = [('3a e 3b: ognuna la sua', [A, B], ['La Figura 3b e la Figura 3a a confronto.', 'Nella fig. 3B e nella Figura 3(a).'], [['Figura 3b', B], ['Figura 3a', A], ['fig. 3B', B], ['Figura 3(a)', A]]),
           ('fra parentesi, anche con lo spazio', [A, B], ['Figura 3 (a) e figure 3 (B).'], [['Figura 3 (a)', A], ['figure 3 (B)', B]]),
           ('una parentesi che non è una lettera', [TRE], ['La Figura 3 (vedi sotto), Figure 3 (see p. 9).'], [['Figura 3', TRE], ['Figure 3', TRE]]),
           ('EN 2.1a e 2.1b', ['Figure 2.1a Supply curve', 'Figure 2.1b Demand curve'], ['Figure 2.1b shows demand (Fig. 2.1a, supply).'], [['Figure 2.1b', 'Figure 2.1b Demand curve'], ['Fig. 2.1a', 'Figure 2.1a Supply curve']]),
           ('solo la 3: «3b» è un suo riquadro', [TRE], ['La Figura 3b mostra gli atri.', 'Vedi Figura 3(c).'], [['Figura 3b', TRE], ['Figura 3(c)', TRE]]),
           ('solo 3a e 3b: «Figura 3» e «3c» restano testo', [A, B], ['La Figura 3 ha due parti, la Figura 3c non c è.'], []),
           ('una parola non è una lettera', [TRE], ['La Figura 3 a pagina 12.', 'Le Figura 3 e 4.', 'In Figure 3 a cell divides.'], [['Figura 3', TRE], ['Figura 3', TRE], ['Figure 3', TRE]]),
           ('«3bis», «3ab» e «31» non sono la 3', [TRE, A], ['Figura 3bis, Figura 3ab e Figura 31.'], []),
           ('lettera davanti: A.4 non è la 4', ['Figure A.4 Titration curve'], ['Figura 4 no, Figure A.4 yes.'], [['Figure A.4', 'Figure A.4 Titration curve']]),
           ('tabelle: 3b non è la Figura 3b', ['Tabella 3b Dinastie', B], ['La Tabella 3b e la Figura 3b.'], [['Tabella 3b', 'Tabella 3b Dinastie'], ['Figura 3b', B]]),
           ('il trattino del libro resta', ['FIGURE 1-2 The normal curve'], ['Figure 1.2 and Fig. 1-2.'], [['Figure 1.2', 'FIGURE 1-2 The normal curve'], ['Fig. 1-2', 'FIGURE 1-2 The normal curve']]),
           ("la 6a sta in un'altra pagina del libro", ['Figura 6 Il nefrone'], ['La Figura 6, la Figura 6a e la Figura 6b.'], [['Figura 6', 'Figura 6 Il nefrone'], ['Figura 6b', 'Figura 6 Il nefrone']], ['Testo.\nFigura 6a Il glomerulo\nAltro.']),
           ('EN la 6A altrove; un rimando a inizio riga non è una didascalia', ['Figure 6 Market equilibrium'], ['See Figure 6a and Figure 6b.'], [['Figure 6b', 'Figure 6 Market equilibrium']], ['Text.\nFigure 6A Surplus\nFigure 6b shows the loss.']),
           ('titolo attaccato al numero', ['Figura 2.1Titolo del disegno', 'Figure 4.2The heart', 'Figura 5.3L’aorta'], ['La Figura 2.1 qui.', 'In Figure 4.2 and Figura 5.3.'], [['Figura 2.1', 'Figura 2.1Titolo del disegno'], ['Figure 4.2', 'Figure 4.2The heart'], ['Figura 5.3', 'Figura 5.3L’aorta']]),
           ('due figure insieme', ['Figura 2.1 I fasci', 'Figura 2.11 I nervi'], ['Le Figure 2.1 e 2.11 a confronto.', 'Figg. 2.11 e 2.1.'], [['Figure 2.1', 'Figura 2.1 I fasci'], ['2.11', 'Figura 2.11 I nervi'], ['Figg. 2.11', 'Figura 2.11 I nervi'], ['2.1', 'Figura 2.1 I fasci']]),
           ('EN elenchi', ['Figure 3 Demand', 'Figure 4a Supply', 'Table 5 Prices', 'Table 6 Wages'], ['Figures 3, 4a, and 9; Tables 5 & 6.', 'Figs. 4(a) or 3.'], [['Figures 3', 'Figure 3 Demand'], ['4a', 'Figure 4a Supply'], ['Tables 5', 'Table 5 Prices'], ['6', 'Table 6 Wages'], ['Figs. 4(a)', 'Figure 4a Supply'], ['3', 'Figure 3 Demand']]),
           ('EN «FigureS1» senza spazio è la S1', ['FigureS1. Extra data', 'Figure 2 Main data'], ['Figure 1 no, Figure S1 yes, Figures 2.'], [['Figure S1', 'FigureS1. Extra data'], ['Figures 2', 'Figure 2 Main data']]),
           ('un numero dopo la figura non è una figura', [TRE, 'Figura 4 Le valvole', 'Table 5 Prices', 'Table 6 Wages'], ['Figure 3 and 4 patients, Figura 3 e 4 casi.', 'Le Figure 3 e 4,5 mg; Table 5 and 6 rows; Figure 3, 4 casi; Figure 3 e 4%.'], [['Figure 3', TRE], ['Figura 3', TRE], ['Figure 3', TRE], ['Table 5', 'Table 5 Prices'], ['Figure 3', TRE], ['Figure 3', TRE]]),
           ('plurali e abbreviazioni', ['Figure 4.2 The heart', 'Table 5 Prices'], ['Figures 4.2, Figs. 4.2 and Tables 5; un figlio 5 no.'], [['Figures 4.2', 'Figure 4.2 The heart'], ['Figs. 4.2', 'Figure 4.2 The heart'], ['Tables 5', 'Table 5 Prices']])]
    xs = pg.evaluate(LETTERE, [[c[1], c[2], c[4] if len(c) > 4 else []] for c in LET])
    for (nome, dd, ps, att, *_), x in zip(LET, xs):
        ok(x['apre'] == att and x['parole'] and sorted(x['dide']) == sorted(dd) and all(any(n in d for d in dd) for n in x['num']), f'I {nome} ({x})')
    fuori = [(c[0], x['altre'], [d for d in c[1] if d not in [a[1] for a in c[3]]], x['riga']) for c, x in zip(LET, xs)]
    ok(sum(len(att) > 1 for _, _, att, _ in fuori) >= 2 and all(a == att and len(r) == bool(att) and (not att or r[0].startswith('Altre figure: ') and r[0].count(' · ') == len(att) - 1) for _, a, att, r in fuori), f'J le figure non nominate in una riga sola, nell ordine del libro ({[x for x in fuori if x[1] != x[2]] or [x[3] for x in fuori if x[3]]})')
    DOPPIE = """async casi => { const vI = PaginaLibro.immagine, vP = PaginaLibro.pagina, vU = PaginaLibro.una, out = []; const px = 'data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw==';
      PaginaLibro.immagine = async () => px; PaginaLibro.una = async (k, l, n, f) => f(await PaginaLibro.pagina(l, n)); PaginaLibro.pagina = async () => ({ n: 1, doc: { getPage: async () => ({ getViewport: () => ({ width: 100, height: 100, convertToViewportPoint: (x, y) => [x, y] }), getOperatorList: async () => ({ fnArray: [], argsArray: [] }), getTextContent: async () => ({ items: [] }) }) } });
      try { for (const [k, [dd, ps]] of casi.entries()) { const testo = document.createElement('div'); document.querySelector('.lz').append(testo);
        ps.forEach(([t, l]) => { const p = document.createElement('p'); p.textContent = t + ' '; if (l) { const s = document.createElement('span'); s.className = 'linguetta'; s.textContent = l; p.append(s); } testo.append(p); });
        const pag = dd.map(([s, d], j) => ({ n: j + 1, s, testo: d })); await FigureLibro.metti(testo, { id: 'dop' + k, pdf: [] }, pag); await new Promise(r => setTimeout(r)); const o = [];
        for (const p of testo.querySelectorAll(':scope > p')) { const b = p.querySelector('.lz-rim'); let ap = null; if (b) { b.click(); await new Promise(r => setTimeout(r)); const z = document.querySelector('.fig-zoom'); ap = z.getAttribute('aria-label'); z.remove(); }
          o.push([ap, b ? b.fig.d.textContent.replace(/ p\\. [^ ]+$/, '') : null]); }
        out.push([o, testo.querySelector('.lz-altre')?.textContent || '']); testo.remove(); } } finally { PaginaLibro.immagine = vI; PaginaLibro.pagina = vP; PaginaLibro.una = vU; } return out; }"""
    U, V = 'Figura 2.1 Il fegato', 'Figura 2.1 Il rene'; E1, E2 = 'Figure 1 Supply', 'Figure 1 Demand'
    DOP = [('IT, ogni paragrafo cita la sua pagina', [['12', U], ['80', V]], [['La Figura 2.1 mostra i lobi.', 'p. 12'], ['La Figura 2.1 mostra i calici.', 'p. 80']], [[[U, U], [V, V]], '']),
           ('IT, paragrafi nell ordine opposto', [['12', U], ['80', V]], [['La Figura 2.1 mostra i calici.', 'p. 80'], ['La Figura 2.1 mostra i lobi.', 'p. 12']], [[[V, V], [U, U]], '']),
           ('EN, un paragrafo solo, cita la seconda', [['3', E1], ['9', E2]], [['Figure 1 slopes down.', 'pp. 8–9']], [[[E2, E2]], 'Altre figure: Figure 1 (p. 3)']),
           ('EN, nessuna pagina citata: non si sceglie', [['3', E1], ['9', E2]], [['Figure 1 slopes up.', '']], [[[None, None]], 'Altre figure: Figure 1 (p. 3) · Figure 1 (p. 9)']),
           ('IT, citate tutte e due: non si sceglie', [['12', U], ['80', V]], [['La Figura 2.1 mostra il rene.', 'p. 12, p. 80']], [[[None, None]], 'Altre figure: Figura 2.1 (p. 12) · Figura 2.1 (p. 80)']),
           ('una figura sola: la pagina citata non conta', [['3', E1]], [['Figure 1 slopes up.', 'p. 7']], [[[E1, E1]], ''])]
    for (nome, dd, ps, att), x in zip(DOP, pg.evaluate(DOPPIE, [[c[1], c[2]] for c in DOP])): ok(x == att, f'K {nome} ({x})')
    pg = nuova(reduced_motion='reduce'); lezione(pg); pg.locator('.lz-rim').first.click(); pg.locator('.lz-apre').click(); pg.wait_for_selector('.fig-zoom img'); pg.keyboard.press('Escape'); pg.wait_for_selector('.fig-zoom', state='detached', timeout=2000)
    ok(pg.evaluate("() => window.__voli.length") == 0, 'C con «riduci movimento» nessuna animazione, si apre e si chiude'); perr += pg.perr
    pg = nuova(); lezione(pg, False); pg.wait_for_load_state('networkidle')
    e = pg.evaluate("() => [...document.querySelectorAll('.lz-testo > p .lz-rim')].map(x => x.ariaLabel)"); pg.locator('.lz-rim').first.click(); pg.wait_for_function("() => document.querySelectorAll('dialog[open]').length > 1 || !!document.querySelector('.avviso')", timeout=8000)
    ok(e == ['Figura 2.1, apri il libro a pagina 42', 'Fig. 2.1, apri il libro a pagina 42'] and not pg.locator('.lz-apre, .fig-zoom').count(), f'E senza PDF il nome apre il libro alla pagina ({e})'); perr += pg.perr
    ok(not perr, f'G 0 errori di pagina {perr[:2]}')
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else f'{len(err)} FALLITI')
sys.exit(1 if err else 0)
