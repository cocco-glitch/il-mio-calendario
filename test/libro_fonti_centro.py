"""24/12 (trovato da D): scegliere un libro della Biblioteca come fonte nel Centro di creazione ne riscriveva l'elenco dei PDF con i soli file scelti.
Libro in tre parti, scelta solo la prima: le altre due sparivano dal libro, senza passare dal cestino. Percorsi in Chromium a 360 px, tutti dalle schermate:
- F1 Biblioteca › Aggiungi › Dal dispositivo (tre parti di un trattato, materia di un corso importato), poi Crea › strumenti avanzati › Centro, materia, step, un solo PDF, «Avanti»;
- F2 la stessa fonte scritta a mano (solo il nome del file);
- F3 il foglio «⚙️ Pagine» di quella parte, che salva appena si apre (senza «Avanti»): libro nato nel Centro, col nome della materia al posto del codice, a cui «Studia › fonti»
  ha aggiunto i tre file (qui con la sua stessa chiamata, `BibliotecaUI.daDispositivo` col libro);
- F4 libro eliminato intero da una versione vecchia dell'app (oggi il cestino sposta i PDF, il libro resta): i suoi tre PDF si possono ancora ripristinare;
- F5 il cestino di oggi: tre PDF nel cestino, poi una parte scelta come fonte. I tre restano nel cestino.
- F6 (6g.1.q) stesso libro dalla Biblioteca (codice della materia) e dal Centro (nome): uno solo, in tutti e due i versi, con «⚙️ Pagine» e con «Avanti», materia con e senza scheda, IT e EN;
  F7 chi ha già i due libri li ritrova uguali, e il Centro continua a usare il suo; F8 stesso titolo in un'altra materia: restano due.
Servizi simulati: nessuno (niente Drive né AI). I PDF sono finti, di 24 pagine."""
import os, tempfile
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
QUI = os.path.dirname(os.path.abspath(__file__)); srv, BASE = servi(); err = []
src = open(os.path.join(QUI, 'v063_centro.py'), encoding='utf8').read(); ns = {}; exec(src[src.index('def pdf_libro'):src.index('PDF = os.path')], ns)
D = tempfile.mkdtemp(); PARTI = []
for i, (a, b) in enumerate(((1, 24), (25, 48), (49, 72))):
    f = os.path.join(D, 'Trattato %d-%d.pdf' % (a, b)); ns['pdf_libro'](f, {3: ['Parte numero %d del trattato.' % (i + 1)]}); PARTI.append(f)
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
LIBRI = "() => Stato.tutti('libro').filter(l => !l.deleted).map(l => ({ id: l.id, nome: l.nome, materia: l.materia, preferito: !!l.preferito, indice: (l.indice || []).length, pdf: l.pdf.map(p => [p.nome, p.id || '', p.segmentoDa || 0]), cestino: (l.pdfCestino || []).length }))"
CORSO = """() => { for (const r of Stato.tutti('libro')) Stato.elimina(r.id);
  return Studio.importa({ formato: 'pacchetto-studio', tipo: 'step', versione: 1, id: 'corso-prova', titolo: 'Corso', aggiornato: '', proprio: true, risorse: { libri: {}, quiz: {} },
    materie: [{ m: '%s', nome: '%s', libro: '', sottostep: [{ k: '%s1.1', n: '1.1', titolo: 'Uno', posizione: '', microstep: [{ n: '1.1.1', schede: [{ id: '%s-1.1.1-1', k: 1, n: 1, titolo: 'Uno', tipo: 'P', problemi: false, pagine: '', quizFile: '' }] }] }] }] }); }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    for giro, cod, nome, come in (('F1', 'ECO', 'Economia', 'file'), ('F2', 'STO', 'Storia', 'nome'), ('F3', 'GEO', 'Geologia', 'pagine'), ('F4', 'DIR', 'Diritto', 'cestino'), ('F5', 'LET', 'Letteratura', 'oggi')):
        ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome'); pg = ctx.new_page(); pe = []; pg.on('pageerror', lambda e: pe.append(str(e)))
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => Studio.pkStep().length > 0")
        pg.evaluate(CORSO % (cod, nome, cod, cod)); print('   scheda della materia:', pg.evaluate("c => !!Stato.prendi('mat-' + c)", cod), pg.evaluate("c => nomeMateria(c)", cod))
        # Biblioteca: tre parti di un libro solo, dal dispositivo
        pg.locator('.tabbar button', has_text='Biblioteca').click(); pg.get_by_role('button', name='Aggiungi').first.click(); m = pg.locator('.foglio, dialog').last
        m.locator('select[aria-label="Materia"]').select_option(label=nome); m.locator('input[type=file]').set_input_files(PARTI)
        pg.wait_for_function("() => Stato.tutti('libro').some(l => !l.deleted && l.pdf.length === 3)"); m.get_by_role('button', name='Fatto').click()
        prima = pg.evaluate(LIBRI); ok(len(prima) == 1 and len(prima[0]['pdf']) == 3 and all(x[1] for x in prima[0]['pdf']), giro + ' in Biblioteca: un libro con le sue 3 parti, tutte salvate qui (%s)' % prima)
        if come == 'pagine':
            pg.evaluate("""async n => { const l = Stato.tutti('libro').find(l => !l.deleted), fs = [];
              for (const p of l.pdf) fs.push(new File([await PdfCache.prendi(p.id, undefined, p.versione || p.id.slice(7))], p.nome, { type: 'application/pdf' }));
              await Stato.elimina(l.id); Stato.rec.delete(l.id); await caricaStrumentiQuiz(); await caricaBibliotecaUI();
              const c = Centro.libroDa(n, { nome: 'Trattato', pdf: [fs[0].name] }, null); await Stato.salva(c); await BibliotecaUI.daDispositivo(fs, n, '', undefined, Stato.prendi(c.id)); }""", nome)
            prima = pg.evaluate(LIBRI); ok(len(prima) == 1 and len(prima[0]['pdf']) == 3 and all(x[1] for x in prima[0]['pdf']), giro + ' il libro del Centro ha i tre file (%s)' % prima)
        if come == 'cestino': pg.evaluate("id => Stato.elimina(id)", prima[0]['id'])
        if come == 'oggi': pg.evaluate("id => { const l = Stato.prendi(id); return Stato.salva(BibliotecaUI.cestinaPdf(l, new Set(l.pdf.map(p => p.id)), Date.now())); }", prima[0]['id'])
        # Centro di creazione: stessa materia, uno step, una sola delle tre parti
        pg.evaluate("conStrumentiQuiz(() => CentroUI.apri())"); pg.wait_for_selector('.centro-zona'); z = pg.locator('.centro-zona')
        z.locator('select[aria-label="Materia"]').select_option(label=nome); z.locator('input[aria-label^="Step"], input[placeholder*="3.3"]').first.fill('1.1')
        pg.evaluate("() => document.querySelectorAll('.centro-zona details').forEach(d => d.open = true)")
        if come != 'nome': z.locator('input[aria-label="Scegli i PDF del libro da misurare"]').set_input_files(PARTI[0])
        else: z.locator('.fonti textarea').first.fill('Trattato 1-24.pdf')
        if come == 'pagine':
            z.get_by_role('button', name='Pagine di ', exact=False).first.click(); pg.locator('.foglio', has_text='Da dove prendo le pagine').wait_for()
            dopo = pg.evaluate(LIBRI); ok(dopo == prima, giro + ' aperto «⚙️ Pagine» il libro è uguale (%s)' % dopo); ok(not pe, giro + ' nessun errore di pagina (%s)' % pe[:2]); ctx.close(); continue
        z.get_by_role('button', name='Avanti →').click(); pg.wait_for_function("() => /Passo 2/.test(document.querySelector('.centro-passo')?.textContent || '')")
        dopo = pg.evaluate(LIBRI)
        if come in ('cestino', 'oggi'):
            pg.evaluate("() => document.querySelectorAll('.visore, .foglio-sfondo, dialog').forEach(x => x.remove())"); via = pg.evaluate("() => Stato.tutti('libro').flatMap(l => (l.pdfCestino || []).map(p => p.nome)).sort()")
            ok(via == sorted(x[0] for x in prima[0]['pdf']), giro + ' i tre PDF del libro eliminato sono ancora nel cestino (%s)' % via); ctx.close(); continue
        ok(dopo == prima, giro + ' dopo «Avanti» il libro è uguale (%s)' % dopo); ok(not pe, giro + ' nessun errore di pagina (%s)' % pe[:2]); ctx.close()
    def nuova(cod, nome, scheda):
        ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome'); pg = ctx.new_page(); pg.on('pageerror', lambda e: ok(False, 'errore di pagina: %s' % e))
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => Studio.pkStep().length > 0"); pg.evaluate(CORSO % (cod, nome, cod, cod))
        pg.evaluate("([c, n, s]) => { if (s) Stato.salva({ id: 'mat-' + c, type: 'materia', updatedAt: 0, codice: c, nome: n, colore: '#447744' }); else if (Stato.prendi('mat-' + c)) Stato.elimina('mat-' + c); }", [cod, nome, scheda]); return pg
    def biblioteca(pg, nome):
        pg.locator('.tabbar button', has_text='Biblioteca').click(); pg.get_by_role('button', name='Aggiungi').first.click(); m = pg.locator('.foglio, dialog').last
        m.locator('select[aria-label="Materia"]').select_option(label=nome); m.locator('input[type=file]').set_input_files(PARTI)
        pg.wait_for_function("() => Stato.tutti('libro').some(l => !l.deleted && l.pdf.filter(p => p.id).length === 3)"); m.get_by_role('button', name='Fatto').click()
    def centro(pg, nome, avanti=False):
        pg.evaluate("conStrumentiQuiz(() => CentroUI.apri())"); pg.wait_for_selector('.centro-zona'); z = pg.locator('.centro-zona')
        z.locator('select[aria-label="Materia"]').select_option(label=nome); z.locator('input[aria-label^="Step"], input[placeholder*="3.3"]').first.fill('1.1')
        pg.evaluate("() => document.querySelectorAll('.centro-zona details').forEach(d => d.open = true)"); z.locator('input[aria-label="Scegli i PDF del libro da misurare"]').set_input_files(PARTI[0])
        if avanti: z.get_by_role('button', name='Avanti →').click(); pg.wait_for_function("() => /Passo 2/.test(document.querySelector('.centro-passo')?.textContent || '')")
        else: z.get_by_role('button', name='Pagine di ', exact=False).first.click(); pg.locator('.foglio', has_text='Da dove prendo le pagine').wait_for()
        pg.evaluate("() => document.querySelectorAll('.visore, .foglio-sfondo, dialog').forEach(x => x.remove())")
    for cod, nome in (('ECO', 'Economia'), ('LAW', 'Contract law')):
        for scheda in (True, False):
            for verso in ('Biblioteca, poi ⚙️ Pagine', 'Biblioteca, poi Avanti', '⚙️ Pagine, poi Biblioteca'):
                pg = nuova(cod, nome, scheda)
                if verso.startswith('Bib'): biblioteca(pg, nome); prima = pg.evaluate(LIBRI); centro(pg, nome, 'Avanti' in verso)
                else: centro(pg, nome); biblioteca(pg, nome); prima = None
                l = pg.evaluate(LIBRI); ok(len(l) == 1 and len(l[0]['pdf']) == 3 and all(x[1] for x in l[0]['pdf']) and prima in (None, l), 'F6 %s, %s, %s: un libro solo, coi tre file' % (nome, 'con scheda' if scheda else 'senza scheda', verso) + ('' if len(l) == 1 else ' (%s)' % [(x['id'], len(x['pdf'])) for x in l])); pg.context.close()
        pg = nuova(cod, nome, True); biblioteca(pg, nome); pg.evaluate("n => Stato.salva({ id: FontiStudio.idLibro(n, 'Trattato'), type: 'libro', updatedAt: 0, nome: 'Trattato', materia: n, fonte: 'indice', indice: [{ capitolo: '1 Uno', pagina: 1 }], mappa: null, pdf: [{ nome: 'Trattato 1-24.pdf', segmentoDa: 1 }] })", nome)
        prima = pg.evaluate(LIBRI); suo = pg.evaluate("n => Centro.idLibro(n, 'Trattato', ['Trattato 1-24.pdf'])", nome) if pg.evaluate("async () => { await caricaStrumentiQuiz(); return true; }") else ''; centro(pg, nome); l = pg.evaluate(LIBRI)
        ok(len(prima) == 2 and l == prima and suo == pg.evaluate("n => FontiStudio.idLibro(n, 'Trattato')", nome), 'F7 %s, i due libri ci sono già: restano uguali, e il Centro usa il suo (%s)' % (nome, suo)); pg.context.close()
    pg = nuova('ECO', 'Economia', True); pg.evaluate("() => Stato.salva({ id: 'mat-FIS', type: 'materia', updatedAt: 0, codice: 'FIS', nome: 'Fisica', colore: '#447744' })"); biblioteca(pg, 'Economia'); centro(pg, 'Fisica'); l = pg.evaluate(LIBRI)
    ok(len(l) == 2 and sorted(len(x['pdf']) for x in l) == [1, 3], 'F8 stesso titolo in un’altra materia: restano due libri (%s)' % [x['id'] for x in l]); pg.context.close()
    b.close()
srv.shutdown(); print('\nTUTTO OK' if not err else '\nERRORI: %d' % len(err)); raise SystemExit(1 if err else 0)
