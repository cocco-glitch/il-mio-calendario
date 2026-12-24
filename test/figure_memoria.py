"""23/12/2026 (revisione del sistema figure, voci 6.4 e 6.5): i ritagli in memoria valgono solo per il PDF da cui vengono.
- A PDF sostituito ad app aperta (Biblioteca, stesso nome di file): riaperta la lezione, miniatura e didascalia sono del PDF nuovo;
- B lezione aperta senza il PDF, poi il PDF arriva: riaperta la lezione, la figura compare senza riavviare l'app;
- C lo stesso con la lezione rimasta aperta: basta che la schermata si ridisegni (cambio di concetto e ritorno);
- D foto del quiz: la pagina chiesta prima che il PDF arrivi non resta «assente» dopo;
- F foto del quiz già mostrata, poi PDF sostituito: la stessa domanda mostra la pagina nuova;
- E la memoria serve ancora: con lo stesso PDF la pagina non si ridisegna.
Anatomia in italiano, economia in inglese. Simulati: window.claude (testo della lezione), PDF da test/lezione_figure.py. Chromium 360×780, artefatto."""
import json, os, re, subprocess, sys
RAD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, os.path.join(RAD, 'test'))
from playwright.sync_api import sync_playwright
from comune import servi, MASCOTTE_SPENTA
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
ns = {}; exec(re.search(r"^def pdf\(.*?(?=^SAMPLE = )", open(os.path.join(RAD, 'test', 'lezione_figure.py'), encoding='utf-8').read(), re.S | re.M).group(0).replace("('Figura', 'Table')", "('Figur', 'Table')")
  .replace('72 200 300 200 re f', ' '.join('%d 480 20 %d re f' % (80 + 30 * k, 60 + 20 * k) for k in range(7))), ns)   # sette barre sotto la didascalia: così lo trova `trova`, non la striscia di riserva
IT = [['Il plesso brachiale'], ['I tronchi formano i fasci attorno all arteria.', 'Figura 2.1 I tronchi e i fasci'], ['Il braccio']]
NUOVO = [IT[0], ['I tronchi formano i fasci attorno all arteria.', 'Figura 2.1 Il plesso visto da dietro'], IT[2]]
EN = [['Demand'], ['When price rises buyers purchase less of the good.', 'Figure 2.1 The demand curve slopes down'], ['Supply']]
SAMPLE = """window.claude = { use: async c => c !== 'sample' ? null : async (t, o) => ({ text: t.map(x => x.content).join('').includes('domande di verifica')
  ? JSON.stringify({ domande: [], perche: { q: 'Perché?', attesa: 'Perché sì [p. 2].' } }) : 'I tronchi formano i fasci: li mostra la Figura 2.1 [p. 2].', modelTierApplied: o.modelTier, modelApplied: null }) };"""
PREPARA = """async ([id, nome, pag, pa]) => { await caricaFontiStudio(); await Promise.all([caricaChunk('lezione.js', () => typeof Lezione !== 'undefined'), caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined'), caricaFigure()]);
  if (pa) await PdfCache.conserva('locale-' + id, new Uint8Array(pa), 'v1');
  await Promise.all([Stato.salva({ id, type: 'libro', updatedAt: 0, nome, materia: nome, fonte: 'auto', mappa: null, pdf: [{ nome: nome + '.pdf', id: 'locale-' + id, versione: 'v1', pagine: 3 }] }),
    TestoPdf.inCache('bib:locale-' + id, 'eol', pag.map(r => r.join('\\n')))]); }"""
APRI = "id => { Lezione.apri(id, [2], { titolo: 'Prova', concetti: ['primo concetto', 'secondo concetto'] }); }"
DIDA = "() => [...document.querySelectorAll('.lz-fig')].map(f => [f.querySelector('.lz-dida').textContent, !!f.querySelector('img')])"
with sync_playwright() as pw:
    b = pw.chromium.launch(); ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(SAMPLE); ctx.add_init_script(MASCOTTE_SPENTA); pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    def apri(id):
        pg.evaluate(APRI, id); pg.wait_for_selector('.lz-fig', timeout=15000)
    def chiudi(): pg.evaluate("() => document.querySelector('.lz').closest('dialog').querySelector('[aria-label^=Chiudi], .visore-chiudi, .visore-testa button').click()"); pg.wait_for_selector('.lz', state='detached', timeout=5000)
    def foto():
        """Le figure a schermo appena c'è un'immagine; dopo 5 s, com'è la schermata: lo giudica il controllo."""
        return pg.evaluate("async () => { for (let t = performance.now(); performance.now() - t < 5000 && !document.querySelector('.lz-fig img');) await new Promise(requestAnimationFrame); return (%s)(); }" % DIDA)
    # A
    TROVA = "async id => { const q = await PaginaLibro.pagina(Stato.prendi(id), 2); return (await FigureLibro.trova(await q.doc.getPage(q.n), Locale.didascalia)).length; }"
    pg.evaluate(PREPARA, ['fm-it', 'Anatomia', IT, ns['pdf'](IT)]); apri('fm-it'); x = foto(); n = pg.evaluate(TROVA, 'fm-it'); ok(x == [['Figura 2.1 I tronchi e i fasci p. 2', True]] and n == 1, 'A prima: la figura del PDF di partenza, trovata sulla pagina (%s, %s)' % (x, n)); chiudi()
    pg.evaluate("""async ([pag, pa]) => { await PdfCache.conserva('locale-fm-it-2', new Uint8Array(pa), 'v1'); const l = Stato.prendi('fm-it');
      await Stato.salva(Biblioteca.unisci(l, l.id, l.materia, l.nome, '', { nome: 'Anatomia.pdf', id: 'locale-fm-it-2', versione: 'v1', pagine: 3 }, Date.now())); await TestoPdf.inCache('bib:locale-fm-it-2', 'eol', pag.map(r => r.join('\\n'))); }""", [NUOVO, ns['pdf'](NUOVO)])
    apri('fm-it'); x = foto(); ok(x == [['Figura 2.1 Il plesso visto da dietro p. 2', True]], 'A PDF sostituito: la figura è quella nuova (%s)' % x); chiudi()
    # B e C
    ARRIVA = "async ([id, pa]) => { await PdfCache.conserva('locale-' + id, new Uint8Array(pa), 'v1'); }"
    for k, id in (('B', 'fm-en'), ('C', 'fm-en3')):
        pg.evaluate(PREPARA, [id, 'Economia ' + k, EN, None]); apri(id); x = pg.evaluate(DIDA); ok(len(x) == 1 and not x[0][1], '%s senza PDF: solo la didascalia (%s)' % (k, x)); pg.evaluate(ARRIVA, [id, ns['pdf'](EN)])
        if k == 'B': chiudi(); apri(id)
        else:
            for t in ('Avanti', 'Indietro'):
                pg.evaluate("() => { const f = document.querySelector('.lz-fig'); f.dataset.vecchia = '1'; }"); pg.locator('.lz-nav button', has_text=t).click(); pg.wait_for_selector('.lz-fig:not([data-vecchia])', timeout=15000)
        x = foto(); ok(len(x) == 1 and x[0][1], '%s il PDF arriva dopo: la figura compare (%s)' % (k, x)); chiudi()
    # D
    pg.evaluate(PREPARA, ['fm-qz', 'Economia D', EN, None]); r = pg.evaluate("async pa => { const l = Stato.prendi('fm-qz'), a = await PaginaLibro.immagine(l, 2), s = !!await PaginaLibro.pagina(l, 2); await PdfCache.conserva('locale-fm-qz', new Uint8Array(pa), 'v1'); return [a, s, !!await PaginaLibro.immagine(l, 2), !!await PaginaLibro.pagina(l, 2)]; }", ns['pdf'](EN))
    ok(r == [None, False, True, True], 'D foto del quiz: prima assente, dopo presente (%s)' % r)
    pg.evaluate(PREPARA, ['fm-fq', 'Economia E', EN, None]); r = pg.evaluate("""async pa => { await caricaChunk('quiz-foto.js', () => typeof QuizFoto !== 'undefined');
      const d = { id: 'fm-d1', t: 'mcq', lv: 'Base', q: 'What happens?', o: ['a', 'b'], e: ['x'], cit: [{ f: 'p. 2', t: 'When price rises buyers purchase less of the good.' }], sourceRef: { file: 'Economia E.pdf', pagina: '2' } };
      const prova = async () => { const app = document.createElement('div'), cor = document.createElement('div'); cor.className = 'qz-cor'; app.append(cor); document.body.append(app); QuizFoto.metti(app, d);
        for (let t = performance.now(); performance.now() - t < 4000 && !app.querySelector('.qz-pag');) await new Promise(requestAnimationFrame); const si = !!app.querySelector('.qz-pag'); app.remove(); return si; };
      const a = await prova(); await PdfCache.conserva('locale-fm-fq', new Uint8Array(pa), 'v1'); return [a, await prova()]; }""", ns['pdf'](EN))
    ok(r == [False, True], 'D stessa domanda, prima senza PDF e poi col PDF: la foto compare (%s)' % r)
    # F la foto già mostrata, poi il PDF sostituito: alla stessa domanda la foto è del PDF nuovo; con lo stesso PDF è la stessa, senza rifarla
    pg.evaluate(PREPARA, ['fm-fs', 'Anatomia F', IT, ns['pdf'](IT)]); r = pg.evaluate("""async ([pag, pa]) => { await caricaChunk('quiz-foto.js', () => typeof QuizFoto !== 'undefined');
      const d = { id: 'fm-d2', t: 'mcq', lv: 'Base', q: 'Che cosa formano i tronchi?', o: ['a', 'b'], e: ['x'], cit: [{ f: 'p. 2', t: 'I tronchi formano i fasci attorno all arteria.' }], sourceRef: { libro: 'Anatomia F', pagina: '2' } };
      const prova = async () => { const app = document.createElement('div'), cor = document.createElement('div'); cor.className = 'qz-cor'; app.append(cor); document.body.append(app); QuizFoto.metti(app, d);
        for (let t = performance.now(); performance.now() - t < 4000 && !app.querySelector('.qz-pag img');) await new Promise(requestAnimationFrame); const x = app.querySelector('.qz-pag img')?.src || null; app.remove(); return x; };
      const a = await prova(), b = await prova(); await PdfCache.conserva('locale-fm-fs-2', new Uint8Array(pa), 'v1'); const l = Stato.prendi('fm-fs');
      await Stato.salva(Biblioteca.unisci(l, l.id, l.materia, l.nome, '', { nome: 'Anatomia F.pdf', id: 'locale-fm-fs-2', versione: 'v1', pagine: 3 }, Date.now())); await TestoPdf.inCache('bib:locale-fm-fs-2', 'eol', pag.map(r => r.join('\\n')));
      const c = await prova(); return [!!a, a === b, !!c && c !== a]; }""", [NUOVO, ns['pdf'](NUOVO)])
    ok(r == [True, True, True], 'F PDF sostituito dopo la foto: la stessa domanda mostra la pagina nuova (foto, stessa, nuova: %s)' % r)
    # E
    r = pg.evaluate("async () => { const l = Stato.prendi('fm-qz'); return [PaginaLibro.immagine(l, 2) === PaginaLibro.immagine(l, 2), PaginaLibro.immagine(l, 1, true) === PaginaLibro.immagine(l, 1, true), await PaginaLibro.immagine(l, 1, true), PaginaLibro.immagine(l, 1, true) === PaginaLibro.immagine(l, 1, true)]; }")
    ok(r == [True, True, None, True], 'E stesso PDF: una sola copia in memoria (%s)' % r)
    ok(not perr, '0 errori di pagina %s' % perr[:2]); b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); raise SystemExit(1 if err else 0)
