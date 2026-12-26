"""24/12/2026: il PDF di un libro manca, arriva, cambia, sparisce, torna; la figura è la stessa ovunque (4.3, coppia 21×26 dell'elenco di D).
In ogni stato si chiede la stessa Figura 2.1 a tutti i suoi usi: miniatura della lezione, visore grande aperto a mano, foto del quiz, immagine per Claude nella lezione, immagine per Wind nel lettore.
- S1 PDF assente (sul dispositivo) o su Drive senza rete: nessuna immagine in nessun uso, la didascalia resta, nessun errore e nessuna attesa senza fine;
- S2 PDF arrivato, S3 sostituito (stesso nome), S5 tornato quello di prima: tutti gli usi mostrano la figura e la didascalia di quel PDF, mai di un altro;
- S4 PDF tolto dal libro: nessun uso mostra più la figura;
- S6 lo stesso file con una versione nuova (su Drive il file aggiornato tiene il suo id): tutti gli usi mostrano quella nuova.
Italiano (anatomia, PDF sul dispositivo) e inglese (economia, PDF su Drive). Le immagini si riconoscono da quanto sono scure: i due PDF hanno barre diverse.
Simulati: window.claude senza Drive, PDF di test/lezione_figure.py. Uso: python3 test/figure_pdf_cambia.py"""
import os, re
QUI = os.path.dirname(os.path.abspath(__file__)); _s = open(os.path.join(QUI, 'figure_memoria.py'), encoding='utf8').read()
exec(compile(_s[_s.index('import json, os'):_s.index('IT = [[')], os.path.join(QUI, 'figure_memoria.py'), 'exec'))
_d = re.search(r"^def pdf\(.*?(?=^SAMPLE = )", open(os.path.join(QUI, 'lezione_figure.py'), encoding='utf-8').read(), re.S | re.M).group(0).replace("('Figura', 'Table')", "('Figur', 'Table')")
ns2 = {}; exec(_d.replace('72 200 300 200 re f', ' '.join('%d 480 32 %d re f' % (72 + 34 * k, 190) for k in range(7))), ns2)
CASI = [('anatomia, sul dispositivo', 'Anatomia', 'locale-', [['Il plesso brachiale'], ['I tronchi formano i fasci attorno all arteria.', 'Figura 2.1 %s'], ['Il braccio']], 'I tronchi e i fasci', 'Il plesso visto da dietro', 'Figura 2.1'),
        ('economia, su Drive', 'Economics', 'drv-', [['Demand'], ['When price rises buyers purchase less of the good.', 'Figure 2.1 %s'], ['Supply']], 'The demand curve slopes down', 'Another curve for the market', 'Figure 2.1')]
def pagine(p, t): return [[r.replace('%s', t) for r in q] for q in p]
STATO = """async ([lib, nome, id, ver, pag, pa]) => { if (pa) await PdfCache.conserva(id, new Uint8Array(pa), ver); const l = Stato.prendi(lib);
  await Stato.salva({ ...(l || { id: lib, type: 'libro', nome, materia: nome, fonte: 'auto', mappa: null }), updatedAt: Date.now(), pdf: id ? [{ nome: nome + '.pdf', id, versione: ver, pagine: 3 }] : [] });
  if (id) await TestoPdf.inCache('bib:' + id, 'eol', pag.map(r => r.join('\\n'))); }"""
USI = """async ([lib, nome, pag, cita]) => { const l = Stato.prendi(lib), pp = [{ n: 2, s: '2', testo: pag[1].join('\\n') }], T = (p, m = 6000) => Promise.race([p, new Promise(ok => setTimeout(() => ok('SCADUTO'), m))]);
  const scura = async u => { if (!u || !/^data:/.test(u)) return u ? '?' : null; const i = new Image(); i.src = u; await i.decode(); const c = document.createElement('canvas'); c.width = 100; c.height = 60; const x = c.getContext('2d'); x.drawImage(i, 0, 0, 100, 60);
    const d = x.getImageData(0, 0, 100, 60).data; let n = 0; for (let k = 0; k < d.length; k += 4) if (d[k] < 200) n++; return Math.round(n / 60); };
  const D = document.createElement('dialog'), testo = document.createElement('div'), p = document.createElement('p'); D.open = true; p.textContent = 'Lo mostra la ' + cita + ' [p. 2].'; testo.append(p); D.append(testo); document.body.append(D);
  const r = {}; r.scaduto = await T(FigureLibro.metti(testo, l, pp)) === 'SCADUTO'; const rim = D.querySelector('.lz-rim'), f = rim?.fig; r.dida = f?.d.textContent || null; r.lezione = await scura(f?.i?.src);
  if (f?.i) { rim.click(); r.mano = await scura(D.querySelector('.fig-zoom img')?.src); r.manoDida = D.querySelector('.fig-zoom-dida')?.textContent; D.querySelector('.fig-zoom-chiudi').click(); } else r.mano = null; D.remove();
  const c = await T(FigureLibro.perClaude(l, pp)); r.claude = c === 'SCADUTO' ? c : await scura(c?.img[0]); r.claudeNota = c?.nota || ''; const w = await T(FigureLibro.perClaude(l, [{ n: 2, s: '2', testo: pp[0].testo }])); r.wind = w === 'SCADUTO' ? w : await scura(w?.img[0]);
  const app = document.createElement('div'), cor = document.createElement('div'); cor.className = 'qz-cor'; app.append(cor); document.body.append(app); const di = { id: 'fc-' + lib, t: 'mcq', lv: 'Base', q: 'Che cosa mostra?', o: ['a', 'b'], e: ['x'], cit: [{ f: 'p. 2', t: pag[1][1] }], sourceRef: { libro: nome, pagina: '2' } };
  QuizFoto.metti(app, di); for (let t = performance.now(); performance.now() - t < 2500 && !app.querySelector('.qz-pag img');) await new Promise(requestAnimationFrame); r.quiz = await scura(app.querySelector('.qz-pag img')?.src); r.quizDida = app.querySelector('figcaption')?.textContent || ''; app.remove(); return r; }"""
with sync_playwright() as pw:
    b = pw.chromium.launch(); ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script("window.claude = { use: async () => null };"); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e))); pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("async () => { await caricaFontiStudio(); await Promise.all([caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined'), caricaChunk('quiz-foto.js', () => typeof QuizFoto !== 'undefined'), caricaFigure()]); }")
    for caso, nome, pre, PP, tA, tB, cita in CASI:
        lib, A, B = 'fc-' + nome, pagine(PP, tA), pagine(PP, tB); stato = lambda i, p, pa=None, ver='v-': pg.evaluate(STATO, [lib, nome, i and pre + i, ver + (i or ''), p, pa]); usi = lambda p: pg.evaluate(USI, [lib, nome, p, cita])
        niente = lambda r: [r[k] for k in ('lezione', 'mano', 'claude', 'wind', 'quiz')] == [None] * 5
        stessa = lambda r, t: len({r[k] for k in ('lezione', 'mano', 'quiz')}) == 1 and all(isinstance(r[k], int) and abs(r[k] - r['lezione']) <= 3 for k in ('claude', 'wind')) and all(t in r[k] for k in ('dida', 'manoDida', 'claudeNota', 'quizDida'))
        corto = lambda r: {k: v for k, v in r.items() if 'Nota' not in k and 'Dida' not in k}
        stato('a', A); r = usi(A); ok(niente(r) and not r['scaduto'] and tA in (r['dida'] or ''), 'S1 %s: senza PDF nessuna immagine, la didascalia resta (%s)' % (caso, corto(r)))
        stato('a', A, ns['pdf'](A)); r = a = usi(A); ok(stessa(r, tA), 'S2 %s: arrivato il PDF, la stessa figura in tutti gli usi (%s)' % (caso, corto(r)))
        stato('b', B, ns2['pdf'](B)); r = usi(B); ok(stessa(r, tB) and abs(r['lezione'] - a['lezione']) > 5, 'S3 %s: PDF sostituito, tutti gli usi mostrano il nuovo (%s)' % (caso, corto(r)))
        stato('', B); r = usi(B); ok(niente(r) and not r['scaduto'], 'S4 %s: PDF tolto, nessuna immagine (%s)' % (caso, corto(r)))
        stato('a', A); r = usi(A); ok(stessa(r, tA) and r['lezione'] == a['lezione'], 'S5 %s: tornato il PDF di prima, torna la sua figura (%s)' % (caso, corto(r)))
        stato('a', B, ns2['pdf'](B), 'v2-'); r = usi(B); ok(stessa(r, tB) and abs(r['lezione'] - a['lezione']) > 5, 'S6 %s: stesso file, versione nuova, tutti gli usi mostrano la nuova (%s)' % (caso, corto(r)))
    ok(not perr, '0 errori di pagina %s' % perr[:2]); b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); raise SystemExit(1 if err else 0)
