"""16/12/2026 (R5 «Foto della pagina nei quiz», scheda docs/scouting/2026-12-16-foto-nei-quiz.md, scelte D1 e D4 dell'utente):
dopo la risposta, sotto la spiegazione, la striscia della pagina del libro intorno alla frase citata, con le righe evidenziate; un tocco
apre la pagina intera nel lettore. Chromium 360 px su dist/, PDF minimi generati qui (anatomia in italiano, statistica in inglese),
Drive e AI non servono (PDF già sul dispositivo, PdfCache.conserva). Casi:
- prima della risposta nessuna foto; dopo, la foto con «p. N», almeno una riga evidenziata, niente scorrimento orizzontale;
- la citazione è una didascalia («Figura 2.1 …») → la figura ritagliata, senza righe evidenziate, con la didascalia sotto;
- citazione che non sta né sulla pagina citata né su quella prima o dopo → nessuna foto (mai una pagina sbagliata);
- domanda senza citazione (solo «p. N») → nessuna foto;
- modo Esame → nessuna foto, anche dopo la risposta;
- tocco sulla foto → il lettore si apre su quella pagina.
Uso: python3 test/quiz_foto.py"""
import os, subprocess
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, MASCOTTE_SPENTA

RAD = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if not os.environ.get('IMC_NO_BUILD'): subprocess.run(['node', 'build.mjs'], cwd=RAD, check=True, capture_output=True)
srv, base = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

def pdf(pagine):
    """PDF minimo: righe in Helvetica 12; una pagina con «Figura»/«Figure» ha anche un rettangolo grigio sopra la didascalia."""
    n = len(pagine); kids = ' '.join('%d 0 R' % (3 + 2 * i) for i in range(n))
    ogg = ['<< /Type /Catalog /Pages 2 0 R >>', '<< /Type /Pages /Kids [%s] /Count %d >>' % (kids, n)]
    for i, righe in enumerate(pagine):
        flusso = ' '.join('BT /F1 12 Tf 72 %d Td (%s) Tj ET' % (y, r) for r, y in righe)
        if any(r.startswith('Fig') for r, _ in righe): flusso += ' 0.5 g 72 330 360 200 re f'
        ogg += ['<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 %d 0 R >> >> /Contents %d 0 R >>' % (3 + 2 * n, 4 + 2 * i),
                '<< /Length %d >>\nstream\n%s\nendstream' % (len(flusso), flusso)]
    ogg.append('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>')
    d = bytearray(b'%PDF-1.4\n'); off = []
    for i, o in enumerate(ogg, 1): off.append(len(d)); d.extend(('%d 0 obj\n%s\nendobj\n' % (i, o)).encode('latin-1'))
    x = len(d); d.extend(('xref\n0 %d\n0000000000 65535 f \n' % (len(ogg) + 1)).encode())
    for o in off: d.extend(('%010d 00000 n \n' % o).encode())
    d.extend(('trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(ogg) + 1, x)).encode())
    return list(d)

def pag(*righe, da=720): return [(r, da - 16 * k) for k, r in enumerate(righe)]
CORPO = 'Questa riga di corpo del capitolo serve solo a riempire la pagina con altro testo.'
ANAT = [pag('Il plesso brachiale nasce dalle radici ventrali da C5 a T1 del midollo spinale.', 'Le radici formano tre tronchi: superiore, medio e inferiore.', *[CORPO] * 6),
        pag('I tronchi si dividono in divisioni anteriori e posteriori attorno alla arteria ascellare.', CORPO) + [('Figura 2.1 Il plesso brachiale con i suoi tre fasci', 310)] + pag(CORPO, CORPO, da=280),
        pag(*[CORPO] * 10) + pag('Il nervo mediano nasce dai fasci laterale e mediale del plesso brachiale.', 'Innerva gran parte dei muscoli flessori della avambraccio.', da=520)]
STAT = [pag('The standard error is the standard deviation of the sampling distribution of a statistic.', *['This body line of the chapter only fills the page with other text.'] * 5),
        pag(*['This body line of the chapter only fills the page with other text.'] * 8, 'The central limit theorem gives an approximately normal sampling distribution for the mean.', 'It holds for large samples whatever the shape of the population.')]

def dom(id_, q, cit, rif, file):
    d = {'id': id_, 'sk': 'C-3.1.1-1', 't': 'mcq', 'lv': 'Sbarramento', 'q': q, 'o': ['Giusta', 'B', 'C', 'D', 'E'], 'e': 'Perche si.',
         'sourceRef': {'libro': 'x', 'file': file, 'pagina': rif}}
    if cit: d['cit'] = [{'t': cit, 'f': 'p. ' + rif}]
    return d

APRI = """async ([d, modo]) => { window.apriScheda = () => {};   // il ritorno alla scheda del quiz chiuso non serve qui
  localStorage.setItem('imc-quiz-modo', modo); document.querySelectorAll('.foglio-sfondo, .aiuto').forEach(x => x.remove());
  Banca.scheda = async () => ({ domande: [d], immagini: {}, fonte: 'banca', focus: '' });
  const t = trovaScheda('C-3.1.1-1'); await QuizApp.apri(t.pk, t.m, t.micro, t.s); }"""
def rispondi(pg):
    if pg.locator('[data-cert="2"]').count(): pg.click('[data-cert="2"]')
    pg.evaluate("() => [...document.querySelectorAll('.qz-opz-b')].find(b => b.textContent.includes('Giusta')).click()")
    if pg.locator('button', has_text='Salva risposta').count(): pg.locator('button', has_text='Salva risposta').first.click()

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e))); pg.on('console', lambda m: print('CONSOLE', m.text[:200]) if os.environ.get('IMC_DEBUG') else None)
    pg.goto(ruolo_url(base + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.wait_for_function("() => typeof trovaScheda === 'function' && !!trovaScheda('C-3.1.1-1')", timeout=15000)
    pg.evaluate("""async ([a, s]) => { await PdfCache.conserva('locale-qfa', new Uint8Array(a), 'v1'); await PdfCache.conserva('locale-qfs', new Uint8Array(s), 'v1');
      Stato.salva({ id: 'qf-anat', type: 'libro', updatedAt: 0, nome: 'Anatomia', materia: 'Anatomia', fonte: 'auto', mappa: null,
        pdf: [{ nome: 'anat.pdf', id: 'locale-qfa', versione: 'v1', pagine: 3 }] });
      Stato.salva({ id: 'qf-stat', type: 'libro', updatedAt: 0, nome: 'Statistics', materia: 'Statistics', fonte: 'auto', mappa: null,
        pdf: [{ nome: 'stat.pdf', id: 'locale-qfs', versione: 'v1', pagine: 2 }] }); }""", [pdf(ANAT), pdf(STAT)])

    def caso(d, modo='neuro'):
        # ogni caso da una pagina nuova: chiudere i visori torna indietro nella cronologia e chiuderebbe anche il quiz appena aperto
        pg.reload(); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => typeof trovaScheda === 'function' && !!trovaScheda('C-3.1.1-1')", timeout=15000)
        pg.evaluate(APRI, [d, modo])
        pg.wait_for_selector('.qz-opz-b', timeout=8000)
        prima = pg.locator('.qz-pag').count()
        rispondi(pg)
        try: pg.wait_for_selector('.qz-pag img', timeout=6000); c = True
        except Exception: c = False
        return prima, c

    # 1. italiano, frase in fondo alla pagina 3
    prima, c = caso(dom('qf1', 'Da dove nasce il nervo mediano?', 'Il nervo mediano nasce dai fasci laterale e mediale del plesso brachiale.', '3', 'anat.pdf'))
    ok(prima == 0, 'IT: prima della risposta nessuna foto')
    ok(c, 'IT: dopo la risposta la foto della pagina citata')
    if c:
        cap = pg.inner_text('.qz-pag figcaption')
        ok('p. 3' in cap and 'tocca per la pagina' in cap, 'IT: didascalia con la pagina e il tocco (%s)' % cap)
        ok(pg.locator('.qz-pag-ev').count() >= 1, 'IT: la riga citata è evidenziata (%d)' % pg.locator('.qz-pag-ev').count())
        cen = pg.evaluate("() => { const e = document.querySelector('.qz-pag-ev'); return parseFloat(e.style.top) + parseFloat(e.style.height) / 2; }")
        ok(30 <= cen <= 70, 'IT: la riga evidenziata sta al centro della striscia (%.0f%% dall\'alto)' % cen)
        alt = pg.evaluate("() => { const i = document.querySelector('.qz-pag img'); return [i.naturalWidth, i.naturalHeight] }")
        ok(alt[0] > 0 and alt[1] < alt[0] * 0.6, 'IT: è una striscia della pagina, non la pagina intera (%s)' % alt)
        ok(pg.evaluate("() => { const q = document.querySelector('.qz'); return q.scrollWidth <= q.clientWidth + 1 && document.documentElement.scrollWidth <= 361 }"), 'IT: 360 px senza scorrimento orizzontale')
        ok(pg.evaluate("() => { const f = document.querySelector('.qz-cor > .qz-pag:last-child'), n = document.querySelector('.qz-cor + .qz-nav'); return !!f && !!n && f.getBoundingClientRect().height > 0 && f.getBoundingClientRect().bottom <= n.getBoundingClientRect().top; }"), 'IT: la foto sta sopra i tasti di navigazione')
        pg.evaluate("() => document.querySelector('.qz-pag').scrollIntoView({ block: 'center' })")
        pg.screenshot(path=os.path.join(RAD, 'test', 'artifacts', 'quiz-foto-360.png'))
        pg.click('.qz-pag-b')
        # allineamento 3 (16/12): nel quiz con gli strumenti il tocco apre il pannello «Libro» su quella pagina (come «Apri pagina citata»)
        try: pg.wait_for_function("() => { const l = document.querySelector('.qz-libro'); return l && /Pagina citata · Anatomia · 3/.test(l.textContent) && l.querySelector('canvas') }", timeout=10000); ap = True
        except Exception: ap = False
        ok(ap, 'IT: il tocco apre il pannello «Libro» alla pagina 3 (%s)' % pg.evaluate("() => (document.querySelector('.qz-libro') || {}).textContent?.slice(0, 160)"))
        ok(pg.evaluate("() => typeof Lettore === 'undefined' || !Lettore.ora()"), 'IT: niente lettore a tutto schermo sopra il quiz')
        ok(pg.evaluate("() => [...document.querySelectorAll('dialog.visore')].some(v => v.open && (v.dataset.titolo || '').includes('scheda'))"), 'IT: il quiz resta aperto')
        pg.screenshot(path=os.path.join(RAD, 'test', 'artifacts', 'quiz-foto-libro-360.png'))
        # allineamento 1 (16/12): registro d'uso R6a, solo aperture e id della domanda (niente testo)
        pg.wait_for_function("() => typeof Uso !== 'undefined'", timeout=5000); pg.evaluate("() => Uso.salva()")
        righe = pg.evaluate("() => Stato.tutti('uso').filter(r => !r.deleted).flatMap(r => r.l).filter(x => x[0] === 'foto' || x[0] === 'foto-apri')")
        ok(any(x[0] == 'foto' and x[4] == 1 for x in righe), 'registro d\'uso: foto mostrata una volta (%s)' % righe)
        ok(any(x[0] == 'foto-apri' and x[4] == 1 for x in righe), 'registro d\'uso: foto toccata una volta')
        ok(all(x[1] == 'qf1' for x in righe), 'registro d\'uso: la chiave è l\'id della domanda, nessun testo')

    # 2. inglese, pagina 2
    _, c = caso(dom('qf2', 'What does the central limit theorem give?', 'The central limit theorem gives an approximately normal sampling distribution for the mean.', '2', 'stat.pdf'))
    ok(c and 'p. 2' in pg.inner_text('.qz-pag figcaption'), 'EN: foto della pagina 2 dopo la risposta')

    # 3. la citazione è la didascalia di una figura → la figura
    _, c = caso(dom('qf3', 'Che cosa mostra la figura del plesso?', 'Figura 2.1 Il plesso brachiale con i suoi tre fasci', '2', 'anat.pdf'))
    ok(c and 'Figura 2.1' in pg.inner_text('.qz-pag figcaption') and pg.locator('.qz-pag-ev').count() == 0, 'didascalia → figura ritagliata con la didascalia sotto')

    # 4. pagina sbagliata: la frase sta a pagina 1, la domanda dice 3 (si provano 3, 4, 2) → niente
    _, c = caso(dom('qf4', 'Da quali radici nasce il plesso?', 'Il plesso brachiale nasce dalle radici ventrali da C5 a T1 del midollo spinale.', '3', 'anat.pdf'))
    ok(not c, 'citazione non ritrovata sulla pagina indicata né accanto → nessuna foto')

    # 5. senza citazione
    _, c = caso(dom('qf5', 'Che cosa innerva il nervo mediano?', None, '3', 'anat.pdf'))
    ok(not c, 'domanda senza citazione → nessuna foto')

    # 6. Esame
    _, c = caso(dom('qf6', 'Da dove nasce il nervo mediano (esame)?', 'Il nervo mediano nasce dai fasci laterale e mediale del plesso brachiale.', '3', 'anat.pdf'), 'esame')
    ok(not c, 'Esame: nessuna foto dopo la risposta')

    # 7. regola del numero di pagina
    ok(pg.evaluate("() => typeof QuizFoto === 'undefined'"), 'Esame: quiz-foto.js nemmeno caricato')
    r = pg.evaluate("async () => { await caricaChunk('quiz-foto.js', () => typeof QuizFoto !== 'undefined'); return ['cx-07f05cc0, p. 2', 'pp. 12–14', '119', 'Pagina 12', 'Manuale, p. 42'].map(QuizFoto.numero); }")
    ok(r == [2, 12, 119, 12, 42], 'numero di pagina dai riferimenti del motore (%s)' % r)
    # 8. allineamento 2 (16/12): una sola conversione «pagina del libro → PDF e pagina nel file» (pdfDiPagina, app.js), usata anche da PaginaLibro
    r = pg.evaluate("""async () => { await caricaChunk('pagina-libro.js', () => typeof PaginaLibro !== 'undefined');
      const diviso = { id: 'x', nome: 'Fisiologia', pdf: [{ nome: 'b.pdf', id: 'b', segmentoDa: 301 }, { nome: 'a.pdf', id: 'a', segmentoDa: 1 }, { nome: 'c.pdf', id: 'c', segmentoDa: 601 }] };
      const intero = { id: 'y', nome: 'Statistics', indicePdf: 'q', pdf: [{ nome: 'senza.pdf' }, { nome: 'p.pdf', id: 'p' }, { nome: 'q.pdf', id: 'q' }] };
      const f = (l, n) => { const x = typeof pdfDiPagina === 'function' ? pdfDiPagina(l, n) : PaginaLibro.segmento(l, n); return x ? x.f.nome + ':' + (n - x.base) : '-'; };
      const g = (l, n) => { const x = PaginaLibro.segmento(l, n); return x ? x.f.nome + ':' + (n - x.base) : '-'; };
      return [f(diviso, 305), f(diviso, 300), f(diviso, 700), f(intero, 12), g(diviso, 305), g(intero, 12)]; }""")
    ok(r == ['b.pdf:5', 'a.pdf:300', 'c.pdf:100', 'q.pdf:12', 'b.pdf:5', 'q.pdf:12'], 'pagina del libro → PDF giusto e pagina nel file, parti in ordine sparso e PDF dell\'indice (%s)' % r)
    ok(pg.evaluate("() => typeof pdfDiPagina === 'function'"), 'conversione unica in app.js (pdfDiPagina)')
    # 9. allineamento 4 (16/12): il lettore (e Wind, che chiede l'immagine al lettore) usa la stessa memoria delle immagini di PaginaLibro,
    #    con il documento che ha già aperto: la pagina già disegnata per la foto non si ridisegna
    _, c = caso(dom('qf1', 'Da dove nasce il nervo mediano?', 'Il nervo mediano nasce dai fasci laterale e mediale del plesso brachiale.', '3', 'anat.pdf'))
    r = pg.evaluate("""async () => { const lib = Stato.prendi('qf-anat'); let n = 0; const vero = immagineLettore;
      immagineLettore = (...a) => { n++; return vero(...a); };
      const prima = await PaginaLibro.immagine(lib, 3); await caricaChunk('lettore.js', () => typeof Lettore !== 'undefined');
      await Lettore.apri(lib, lib.pdf[0], 3); for (let i = 0; i < 50 && !(Lettore.ora() && Lettore.ora().pagina() === 3); i++) await new Promise(r => setTimeout(r, 100));
      const dopo = await Lettore.ora().immagine(false), altra = await Lettore.ora().immagine(true);
      immagineLettore = vero; return [c => c, prima === dopo, n, typeof altra].slice(1); }""")
    ok(c and r[0] is True and r[1] == 1, 'lettore: stessa immagine della foto senza ridisegnare la pagina (uguale=%s, disegni=%s; 1 = solo la variante «solo figure»)' % (r[0], r[1]))
    # 25/12 (D): due libri con lo stesso titolo e lo stesso nome di file: la foto è del PDF citato (la versione è l'impronta dei suoi byte); una versione che non c'è più non mostra la pagina dell'altro
    pg.evaluate("""async s => { await PdfCache.conserva('locale-qfo', new Uint8Array(s), 'v2'); Stato.salva({ id: 'qf-zanat', type: 'libro', updatedAt: 0, nome: 'Anatomia', materia: 'Statistics', fonte: 'auto', mappa: null,
      pdf: [{ nome: 'anat.pdf', id: 'locale-qfo', versione: 'v2', pagine: 2 }] }); await Stato.scritto(); }""", pdf(STAT))
    for cit, rif, v, atteso in (('The standard error is the standard deviation of the sampling distribution of a statistic.', '1', 'v2', True), ('Il nervo mediano nasce dai fasci laterale e mediale del plesso brachiale.', '3', 'v1', True), ('Il nervo mediano nasce dai fasci laterale e mediale del plesso brachiale.', '3', 'v0', False)):
        d = dom('qfo' + v, 'Domanda ' + v + '?', cit, rif, 'anat.pdf'); d['sourceRef'].update(libro='Anatomia', versione=v); _, c = caso(d)
        ok(c is atteso, 'due libri omonimi, versione %s: %s (%s)' % (v, 'la foto del suo PDF' if atteso else 'nessuna foto', c))
    ok(not perr, 'nessun errore di pagina (%s)' % perr[:2])
    b.close()
srv.shutdown()
print('TUTTO OK quiz foto' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
