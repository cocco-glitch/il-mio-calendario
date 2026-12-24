"""153 (17/12/2026, segnalazione dell'utente: nella lezione arriva la pagina intera e il tocco apre il PDF, la lezione si interrompe).
Decisioni dell'utente: D1 tutte le figure delle pagine del concetto, ritagliate una per una (N49, 24/12: niente miniature, si aprono dal nome; le non citate da «Altre
figure»); D2 tocco sulla figura = grande SOPRA la lezione, zoom con due dita e +/−, «Chiudi» torna allo stesso punto, dentro «Apri nel libro»;
D3 a Claude al massimo 4 figure ritagliate per concetto, oltre solo la didascalia.
Regola universale (struttura della pagina, nessuna parola di un libro): scatole del disegno dall'operator list di pdf.js (immagini e
tracciati sotto la matrice corrente), via filetti sottili, fondi a tutta pagina e riquadri di solo testo; scatole vicine raggruppate;
ogni riga che comincia con una didascalia (Locale.didascalia, per riga) si lega al gruppo più vicino, sopra, sotto o a lato.
PDF generato a due colonne (reportlab), due materie e due lingue:
- p. 1 IT (biologia): FIGURA 7.34 col disegno a destra e la didascalia A LATO; FIGURA 7.35 con la didascalia SOTTO; barra di testata,
  filetto separatore, riquadro «Approfondimento» di solo testo, filigrana diagonale; corpo nell'altra colonna.
- p. 2 EN (economia): Figure 3.2, grafico di linee con le etichette degli assi fuori dagli assi; didascalia sotto.
Controlli: A rilevamento (numero, riquadro dentro la sua colonna, non la pagina intera; etichette dentro; niente falsi); B lezione:
ritagli nitidi, 7.34 dal nome nel suo paragrafo, 7.35 in «Altre figure»; corsivo al posto di *asterischi*; C tocco: visore
sopra la lezione (la lezione resta, nessun lettore aperto), +/−, due dita, «Chiudi» torna allo stesso punto, «Apri nel libro» apre il
libro lì; una riga a 360 px; D a Claude le figure ritagliate etichettate (≤ 4), non le pagine; E EN uguale; F nessun errore JS.
Servizi simulati: `sample` del visore (window.claude), PDF nella cache locale. Chromium 360 px su dist-artefatto/."""
import os, subprocess
from playwright.sync_api import sync_playwright
from comune import servi, MASCOTTE_SPENTA, attesa

RAD = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

from pdf_due_colonne import W, H, IT_CORPO, EN_CORPO, pdf, TESTI

SAMPLE = """window.__chiamate = []; window.claude = { use: async c => c !== 'sample' ? null : async (turni, o) => {
  const p = turni.map(t => t.content).join('\\n'); const img = (o.images || []).map(b => [b.type, b.size]);
  if (p.includes('domande di verifica')) return { text: JSON.stringify({ domande: [] }), modelTierApplied: o.modelTier };
  window.__chiamate.push({ p, img });
  const t = p.includes('«meiosi»') ? 'La meiosi dimezza il corredo nella *profase I* e nelle fasi dopo [p. 310].\\n\\nIl ciclo vitale alterna fasi diploidi e aploidi, come mostra la Figura 7.34 [p. 310].\\n\\nNel *pachitene* avviene lo scambio tra cromatidi [p. 310].'
    : 'Equilibrium is where supply meets demand, see Figure 3.2 [p. 311].\\n\\nPrices move toward it [p. 311].';
  return { text: t, modelTierApplied: o.modelTier, modelApplied: null }; } };"""
RIGA = "(sel) => { const b = [...document.querySelectorAll(sel)].filter(x => x.offsetParent); return { n: b.length, righe: new Set(b.map(x => Math.round(x.getBoundingClientRect().top))).size, fuori: b.filter(x => x.getBoundingClientRect().right > 360.5 || x.scrollWidth > x.clientWidth + 1).length }; }"

with sync_playwright() as pw:
    br = pw.chromium.launch()
    ctx = br.new_context(viewport={'width': 360, 'height': 780}, has_touch=True, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(SAMPLE); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate("""async ([t, pa]) => { await caricaFontiStudio(); await PdfCache.conserva('locale-fr', new Uint8Array(pa), 'v1');
      await Promise.all([Stato.salva({ id: 'fr-lib', type: 'libro', updatedAt: 0, nome: 'Biologia e mercati', materia: 'Biologia', fonte: 'auto',
        mappa: { fonte: 'mano', affidabilita: 'esatta', tratti: [{ pdfDa: 1, pdfA: 2, stampDa: 310 }] }, pdf: [{ nome: 'due-colonne.pdf', id: 'locale-fr', versione: 'v1', pagine: 2 }] }),
        TestoPdf.inCache('bib:locale-fr', 'eol', t)]); }""", [TESTI, pdf()])
    pg.evaluate("() => Promise.all([caricaChunk('lezione.js', () => typeof Lezione !== 'undefined'), caricaChunk('lettore.js', () => typeof Lettore !== 'undefined')])")

    # ---------- A. rilevamento sulla pagina ----------
    r = pg.evaluate("""async () => { try { await caricaChunk('figure-libro.js', () => typeof FigureLibro !== 'undefined'); } catch (e) { return 'chunk: ' + e.message; }
      await caricaChunk('pagina-libro.js', () => typeof PaginaLibro !== 'undefined'); const lib = Stato.prendi('fr-lib'), out = [];
      for (const n of [1, 2]) { const q = await PaginaLibro.pagina(lib, n); out.push(await FigureLibro.trova(await q.doc.getPage(q.n), Locale.didascalia)); }
      return out; }""")
    if isinstance(r, str):
        ok(False, 'A FigureLibro nel chunk figure-libro.js (%s)' % r); r = [[], []]
    p1, p2 = r
    num = lambda fs: sorted(f['num'] for f in fs)
    ok(num(p1) == ['7.34', '7.35'], 'A p. 1 IT: due figure, 7.34 (didascalia a lato) e 7.35 (sotto), nient\'altro (%s)' % [(f['num'], [round(x, 2) for x in f['box']]) for f in p1])
    f34 = next((f for f in p1 if f['num'] == '7.34'), None); f35 = next((f for f in p1 if f['num'] == '7.35'), None)
    if f34 and f35:
        l, t, rr, b = f34['box']   # disegno 430–545 × (842−760)–(842−560) pt
        ok(0.68 <= l <= 0.73 and rr >= 0.89 and rr <= 0.95 and t <= 0.105 and b >= 0.33 and b <= 0.37,
           'A 7.34: ritaglio sul disegno con le etichette, senza la didascalia a lato (%s)' % [round(x, 3) for x in f34['box']])
        ok(f34['dida'].startswith('FIGURA 7.34 Il ciclo vitale di un organismo diploide'), 'A 7.34: didascalia su più righe (%r)' % f34['dida'])
        l, t, rr, b = f35['box']
        ok(l >= 0.5 and l <= 0.55 and t <= (842 - 492 - 6) / 842 and b <= (842 - 330) / 842 + .005 and b >= (842 - 360) / 842,
           'A 7.35: ritaglio nella colonna destra, etichetta in alto compresa, didascalia sotto esclusa (%s)' % [round(x, 3) for x in f35['box']])
        ok((rr - l) * (b - t) < 0.3, 'A le figure non sono la pagina intera')
    ok(num(p2) == ['3.2'], 'A p. 2 EN: una figura, 3.2 (%s)' % num(p2))
    if p2:
        l, t, rr, b = p2[0]['box']
        ok(l <= 58 / 595 + .005 and rr <= 0.52 and t <= (842 - 690 - 6) / 842 and b >= (842 - 470) / 842,
           'A 3.2: grafico con le etichette degli assi fuori dagli assi («Price» a sinistra), solo nella colonna sinistra (%s)' % [round(x, 3) for x in p2[0]['box']])

    # ---------- B. lezione ----------
    pg.evaluate("() => { Lezione.apri('fr-lib', [1], { titolo: 'Meiosi I', concetti: ['meiosi'] }); }")
    pg.wait_for_function("() => window.__chiamate.length >= 1", timeout=10000)
    attesa(lambda: pg.wait_for_function("() => document.querySelectorAll('.lz-rim').length >= 2", timeout=15000))
    st = pg.evaluate("""() => { const ps = [...document.querySelectorAll('.lz-testo > *')], num = r => r.fig.d.querySelector('b').textContent.replace(/^[^ ]+ /, '');
      return { ordine: ps.map(x => [x.matches(".lz-altre") ? "lz-altre" : x.tagName, ...[...x.querySelectorAll('.lz-rim')].map(num)].join(' ')), altre: document.querySelector('.lz-altre')?.textContent, dentro: document.querySelectorAll('.lz img').length,
        img: [...new Set([...document.querySelectorAll('.lz-rim')].map(r => r.fig))].map(f => [f.i.naturalWidth, f.i.naturalHeight]), em: [...document.querySelectorAll('.lz-testo em')].map(e => e.textContent),
        aster: /\\*/.test(document.querySelector('.lz-testo').textContent) }; }""")
    ok(st['ordine'] == ['P', 'P 7.34', 'P', 'lz-altre 7.35'] and st['dentro'] == 0, 'B solo lettere: la 7.34 dal nome nel suo paragrafo, nessuna immagine nella pagina (%s)' % st['ordine'])
    ok(st['altre'] == 'Altre figure: FIGURA 7.35', 'B la 7.35, non citata, nella riga in fondo (%s)' % st['altre'])
    # forma della miniatura = forma del riquadro trovato in A (non quella della pagina), larga almeno 500 px
    forme = sorted(round((f['box'][2] - f['box'][0]) * 595 / ((f['box'][3] - f['box'][1]) * 842), 2) for f in p1)
    ok(len(st['img']) == 2 and all(w >= 500 for w, h in st['img']) and all(abs(a - round(w / max(h, 1), 2)) <= .02 for a, (w, h) in zip(forme, sorted(st['img'], key=lambda x: x[0] / x[1]))),
       'B ritagli nitidi, nella forma della figura (%s, attese %s)' % (st['img'], forme))
    ok(st['em'] == ['profase I', 'pachitene'] and not st['aster'], 'B corsivo al posto degli *asterischi* (%s, asterischi: %s)' % (st['em'], st['aster']))

    # ---------- C. tocco: visore sopra la lezione ----------
    pg.evaluate("() => { document.querySelector('.visore-corpo').scrollTop = 120; }")
    if pg.locator('.lz-testo > p .lz-rim').count(): pg.locator('.lz-testo > p .lz-rim').first.click()
    y0 = pg.evaluate("() => document.querySelector('.visore-corpo').scrollTop"); pg.locator('.lz-apre').click()
    attesa(lambda: pg.wait_for_selector('.fig-zoom img', timeout=5000))
    z = pg.evaluate("""() => ({ zoom: !!document.querySelector('.fig-zoom[role=dialog]'), lz: !!document.querySelector('.lz'), lettore: !!document.querySelector('.pdf-num'),
      dida: document.querySelector('.fig-zoom')?.textContent || '', w: document.querySelector('.fig-zoom img')?.naturalWidth || 0 })""")
    ok(z['zoom'] and z['lz'] and not z['lettore'], 'C il tocco apre la figura sopra la lezione, che resta; nessun lettore del PDF (%s)' % z)
    ok('FIGURA 7.34' in z['dida'] and 'p. 310' in z['dida'] and z['w'] >= 1000, 'C nel visore didascalia, linguetta p. 310 e figura nitida (%s px)' % z['w'])
    sc = lambda: pg.evaluate("() => { const m = getComputedStyle(document.querySelector('.fig-zoom img')).transform; return m === 'none' ? 1 : new DOMMatrix(m).a; }")
    if z['zoom']:
        riga = pg.evaluate(RIGA, '.fig-zoom-barra > *')
        ok(riga['n'] >= 2 and riga['righe'] == 1 and not riga['fuori'], 'C linguetta e «Apri nel libro» su una riga a 360 px; «Chiudi» in alto a sinistra (L1) (%s)' % riga)
        # 21/12 (R, punto 4 di B): «Chiudi», «p. 310» e «Apri nel libro» con una forma sola (altezza, raggio, bordo)
        fo = pg.evaluate("""() => ['.fig-zoom-chiudi', '.fig-zoom-barra .linguetta', '.fig-zoom-barra .fig-zoom-b'].map(q => { const e = document.querySelector(q), c = getComputedStyle(e);
          return [Math.round(e.getBoundingClientRect().height), c.borderTopLeftRadius, c.borderTopWidth, c.fontSize]; })""")
        ok(len({tuple(x) for x in fo}) == 1, 'C i tre tasti del visore hanno la stessa forma: altezza, raggio, bordo, testo (%s)' % fo)
        pg.wait_for_function("() => !document.getAnimations().some(a => a.playState === 'running' && a.effect.getTiming().iterations !== Infinity)")
        pg.screenshot(path=os.path.join(RAD, 'test', 'artifacts', 'figure-zoom-intera-360.png'))
        s0 = sc(); pg.get_by_role('button', name='Ingrandisci').click(); s1 = sc()
        pg.get_by_role('button', name='Rimpicciolisci').click(); s2 = sc()
        ok(s1 > s0 * 1.3 and abs(s2 - s0) < .05, 'C +/− ingrandiscono e rimpiccioliscono (%.2f → %.2f → %.2f)' % (s0, s1, s2))
        pg.evaluate("""() => { const el = document.querySelector('.fig-zoom-area'), r = el.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2;
          const ev = (t, id, x) => el.dispatchEvent(new PointerEvent(t, { pointerId: id, clientX: x, clientY: cy, bubbles: true, pointerType: 'touch', isPrimary: id === 1 }));
          ev('pointerdown', 1, cx - 20); ev('pointerdown', 2, cx + 20); ev('pointermove', 1, cx - 60); ev('pointermove', 2, cx + 60); ev('pointerup', 1, cx - 60); ev('pointerup', 2, cx + 60); }""")
        ok(sc() > 2.2, 'C due dita: la distanza triplicata ingrandisce (%.2f)' % sc())
        pg.wait_for_function("() => !document.getAnimations().some(a => a.playState === 'running' && a.effect.getTiming().iterations !== Infinity)")
        pg.screenshot(path=os.path.join(RAD, 'test', 'artifacts', 'figure-zoom-360.png'))
        pg.get_by_role('button', name='Chiudi la figura').click()
        attesa(lambda: pg.wait_for_selector('.fig-zoom', state='detached', timeout=3000))
        ok(not pg.locator('.fig-zoom').count() and pg.evaluate("() => document.querySelector('.visore-corpo').scrollTop") == y0,
           '«Chiudi» torna alla lezione nello stesso punto (scroll %s → %s)' % (y0, pg.evaluate("() => document.querySelector('.visore-corpo').scrollTop")))
        pg.locator('.lz-altre .lz-rim').first.click(); pg.wait_for_selector('.lz-apre, .fig-zoom'); d = pg.locator('.lz-apre .lz-dida, .fig-zoom-dida').first.text_content(); ok('FIGURA 7.35' in d, 'C dalla riga in fondo si apre la 7.35 (%s)' % d[:40])
        if pg.locator('.lz-apre').count(): pg.locator('.lz-apre').click()
        pg.wait_for_selector('.fig-zoom img', timeout=5000)
        pg.keyboard.press('Escape')
        attesa(lambda: pg.wait_for_selector('.fig-zoom', state='detached', timeout=3000))
        ok(not pg.locator('.fig-zoom').count() and pg.locator('.lz').count() == 1, 'C Esc chiude la figura e lascia la lezione')
        pg.locator('.lz-testo > p .lz-rim').first.click(); pg.locator('.lz-apre').click(); pg.wait_for_selector('.fig-zoom img', timeout=5000)
        pg.get_by_role('button', name='Apri nel libro').click()
        try: pg.wait_for_function("() => document.querySelector('.pdf-num') && document.querySelector('.pdf-num').textContent.startsWith('1 / 2')", timeout=8000); lib_ok = True
        except Exception: lib_ok = False
        ok(lib_ok, 'C «Apri nel libro» apre il libro alla pagina della figura')
        pg.evaluate("() => document.querySelectorAll('.visore').forEach((v, i, a) => { if (i === a.length - 1 && document.querySelector('.pdf-num')) v.via ? v.via() : v.remove(); })")

    # ---------- D. a Claude le figure ritagliate ----------
    c1 = pg.evaluate("window.__chiamate.find(c => c.p.includes('«meiosi»'))")
    ok(c1 and len(c1['img']) == 2 and all(t == 'image/jpeg' for t, s in c1['img']), 'D a Claude le 2 figure ritagliate in JPEG, non la pagina (%s)' % (c1 and c1['img']))
    ok(c1 and 'FIGURA 7.34' in c1['p'] and 'FIGURA 7.35' in c1['p'] and '«Figura 7.34»' in c1['p'], 'D il prompt elenca le figure allegate e chiede di citarle col numero')

    # ---------- E. EN ----------
    pg.evaluate("() => { document.querySelectorAll('.visore').forEach(v => v.remove()); Lezione.apri('fr-lib', [2], { titolo: 'Markets', concetti: ['equilibrium'] }); }")
    attesa(lambda: pg.wait_for_function("() => document.querySelectorAll('.lz-testo .lz-rim').length >= 1", timeout=15000))
    en = pg.evaluate("() => [...document.querySelectorAll('.lz-testo > *')].map(x => ['P', ...[...x.querySelectorAll('.lz-rim')].map(r => r.fig.d.querySelector('b').textContent.replace(/^[^ ]+ /, ''))].join(' '))")
    ok(en == ['P 3.2', 'P'], 'E EN: Figure 3.2 dal nome nel suo paragrafo, nessuna riga «Altre figure» (%s)' % en)
    ok(pg.evaluate("[...document.querySelectorAll('.visore-corpo')].every(x => x.scrollWidth <= x.clientWidth + 1)"), 'E 360 px: niente scorrimento orizzontale')
    pg.locator('.lz-testo .lz-rim').first.click()
    pg.screenshot(path=os.path.join(RAD, 'test', 'artifacts', 'figure-lezione-360.png'))
    ok(not perr, 'F nessun errore JS (%s)' % perr[:2])
    br.close()
srv.shutdown()
print('FALLITI: ' + str(len(err)) if err else 'TUTTO OK'); import sys; sys.exit(1 if err else 0)
