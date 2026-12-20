"""B4 + R3 (scout del 19/12): un quiz su un capitolo dell'indice scritto «Capitolo N» / «Chapter N».
Prima il numero della voce si leggeva solo dalle cifre in testa («1.2 …»): «Capitolo 1 Il neurone» non aveva numero,
le pagine non si trovavano mai e il percorso girava a vuoto: «A che pagina del PDF inizia?» → Salva →
«Serve la pagina del PDF dove inizia …: riprova e scrivila.» → di nuovo la stessa domanda.
Percorso di D a 360×780: Studia ora senza niente da fare → «Quiz su un capitolo del libro» → Dall'indice → Capitolo 1 →
pagina 1 → Salva → deve arrivare al quiz (domande dal testo, senza AI). Libro inglese con la mappa già salvata:
«Chapter 2» va dritto alla conferma, senza domande."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, pdf_testo

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
# PDF senza etichette e senza numeri di pagina stampati: la mappa non si misura, serve una risposta
NEURO = bytes(pdf_testo([
    ['Il neurone e la cellula che trasmette i segnali nervosi nel corpo.', 'Il dendrite e il prolungamento che riceve i segnali da altri neuroni.'],
    ['La sinapsi e la giunzione tra due neuroni che comunicano.', 'Il neurotrasmettitore e la molecola che attraversa la sinapsi.'],
    ['La mielina e la guaina che isola gli assoni e accelera i segnali.', 'Il potenziale d azione e il segnale elettrico del neurone.'],
    ['La corteccia cerebrale elabora le informazioni sensoriali e motorie.', 'Il lobo frontale e la regione che pianifica i movimenti.'],
    ['Il talamo e la stazione che smista le informazioni sensoriali.', 'Il cervelletto e la struttura che coordina i movimenti fini.']]))
PHYS = bytes(pdf_testo([
    ['A force is an interaction that changes the motion of an object.', 'Mass is the measure of the inertia of a body.'],
    ['Friction is the force that opposes the sliding of two surfaces.', 'Weight is the force of gravity acting on a mass.'],
    ['Energy is the capacity of a system to do work.', 'Kinetic energy is the energy that a body has because of its motion.'],
    ['Power is the rate at which work is done.', 'Potential energy is the energy stored by the position of a body.']]))
LIBRO = """async ([id, nome, a, indice, n]) => {
  await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined'); await caricaFontiStudio();
  await PdfCache.conserva('locale-' + id, new Uint8Array(a), 'v1');
  await Stato.salva({ id, type: 'libro', updatedAt: Date.now(), nome, materia: '', fonte: 'auto', mappa: null, indice, indicePdf: 'locale-' + id,
    pdf: [{ nome: id + '.pdf', id: 'locale-' + id, versione: 'v1', pagine: n }] }, true);
}"""
CHIUDI = "() => document.querySelectorAll('.visore, .foglio-sfondo, dialog').forEach(x => x.remove())"
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={'width': 360, 'height': 780}, is_mobile=True, has_touch=True).new_page()
    pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { window.__aiutiAuto = false; }")
    ok(pg.evaluate("() => !IA.unaChiave"), 'nessuna chiave AI (come D)')

    # 0. la regola del numero della voce: struttura del libro in italiano e in inglese, materie diverse; niente parole di una materia
    CASI = [['1.2 La membrana plasmatica', '1.2', 'La membrana plasmatica'], ['Capitolo 3 La domanda di mercato', '3', 'La domanda di mercato'],
            ['Cap. 4 – Il diritto romano', '4', 'Il diritto romano'], ['Chapter IV: Thermodynamics', '4', 'Thermodynamics'],
            ['Ch. 2 Pharmacokinetics', '2', 'Pharmacokinetics'], ['Unità 5 Le frazioni', '5', 'Le frazioni'], ['Lesson 12 The past tense', '12', 'The past tense'],
            ['Section 3.2 Enzymes', '3.2', 'Enzymes'], ['CAPITOLO XII. La Controriforma', '12', 'La Controriforma'],
            ['Lezione di anatomia', '', 'Lezione di anatomia'], ['Capitale sociale', '', 'Capitale sociale'], ['Unit cost analysis', '', 'Unit cost analysis'],
            ['Chimica organica', '', 'Chimica organica'], ['CHAPTER MIX', '', 'CHAPTER MIX'],
            ['Lezione i diritti reali', '', ''], ['Chapter iv: Optics', '4', ''], ['Unit vi', '6', ''], ['Lesson I Greetings', '1', '']]
    r = pg.evaluate("async (c) => { await caricaFontiStudio(); return c.map(([t]) => [t, MappaPagine.codiceVoce(t)]); }", CASI)
    sbagli = [x for x, c in zip(r, CASI) if x != c[:2]]
    ok(not sbagli, 'numero della voce, %d casi IT/EN di 10 materie: %s' % (len(CASI), sbagli or 'tutti giusti'))

    # 1. inglese, mappa già salvata (un'ancora): «Chapter 2» va alla conferma senza domande, con le pagine del capitolo
    pg.evaluate(LIBRO, ['b4en', 'Physics B4', list(PHYS), [{'capitolo': 'Chapter 1 Forces', 'pagina': 1}, {'capitolo': 'Chapter 2 Energy', 'pagina': 3}], 4])
    pg.evaluate("async () => { const l = Stato.prendi('b4en'); await Stato.salva(MappaLibro.conAncore(l, { stampata: 1, pdf: 1 }), true); }")
    pg.evaluate("async () => { await caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined'); QuizPiano.daLibro(Stato.prendi('b4en')); }")
    pg.locator('.qp .voce-lista', has_text='Dall’indice del libro').click()
    pg.locator('.qp-indice .voce-lista', has_text='Energy').click()
    pg.wait_for_function("() => document.body.innerText.includes('Genera il quiz') || document.body.innerText.includes('A che pagina del PDF') || document.body.innerText.includes('Serve la pagina')", timeout=20000)
    t = pg.locator('.qp').inner_text()
    ok(pg.locator('dialog.dialogo-sfondo').count() == 0 and 'Serve la pagina' not in t, 'Chapter 2 con la mappa salvata: nessuna domanda e nessun «riprova» · %s' % t.replace('\n', ' ')[-120:])
    ok('Genera il quiz' in t and 'p. 3' in t, 'Chapter 2: conferma con le pagine dalla mappa salvata (da p. 3) · %s' % t.replace('\n', ' ')[:160])
    pg.evaluate(CHIUDI)

    # 2. percorso di D: piano senza niente da fare oggi + libro italiano «Capitolo N» con un PDF senza numeri di pagina
    pg.evaluate("""() => { const g = d => ymd(piuGiorni(oggi(), d));
      Studio.pkPiani().forEach(p => Studio.nascondiPiano(p.id, true));
      Studio.importa({formato:'pacchetto-studio', tipo:'piano', id:'b4-piano', titolo:'Piano B4', aggiornato:g(0), giorniTeoria:0,
        nota:'Piano parziale. Attività fuori calendario (1): Il neurone · L1.',
        giorni:[2, 3].map(i => ({data:g(i), voci:[{k:'fin-' + i, t:'Settimana finale: quiz cumulativo + ripassi', min:60, speciale:true}]}))}); }""")
    pg.evaluate(LIBRO, ['b4it', 'Neuroscienze B4', list(NEURO), [{'capitolo': 'Capitolo 1 Il neurone', 'pagina': 1}, {'capitolo': '1.1 La sinapsi', 'pagina': 2},
                                                            {'capitolo': 'Capitolo 2 La corteccia', 'pagina': 4}], 5])
    pg.evaluate("() => { document.querySelectorAll('.visore, .foglio-sfondo, .aiuto').forEach(x => x.remove()); apriStudiaOra(); }")
    pg.locator('.studia-sess .bottoni button:has-text("Quiz su un capitolo")').click()
    pg.locator('.qp .voce-lista', has_text='Dall’indice del libro').click()
    pg.locator('.qp-indice .voce-lista', has_text='Capitolo 1').click()
    # prima: domanda → Salva → «Serve la pagina del PDF … riprova e scrivila» → di nuovo la domanda, senza fine
    pg.locator('dialog.dialogo-sfondo input').wait_for(timeout=20000)
    ok('A che pagina del PDF inizia?' in pg.locator('dialog.dialogo-sfondo').inner_text(), 'una domanda: «A che pagina del PDF inizia?»')
    pg.locator('dialog.dialogo-sfondo input').fill('1'); pg.get_by_role('button', name='Salva').click()
    pg.wait_for_function("() => !document.querySelector('dialog.dialogo-sfondo') && (document.body.innerText.includes('Genera il quiz') || document.body.innerText.includes('Serve la pagina'))", timeout=20000)
    t = pg.locator('.qp').inner_text()
    ok('Serve la pagina' not in t and 'riprova' not in t, 'dopo Salva nessun «riprova» che riporta alla domanda')
    ok('Genera il quiz' in t and 'Capitolo 1' in t, 'Capitolo 1: arriva alla conferma · %s' % t.replace('\n', ' ')[:160])
    ok(pg.evaluate("() => document.scrollingElement.scrollWidth <= 360"), '360 px: niente scorrimento orizzontale')
    l = pg.evaluate("Stato.prendi('b4it')")
    ok(l.get('ancore') == [{'stampata': 1, 'pdf': 1}], 'la pagina data resta sul libro (%s): Capitolo 2 non la richiede' % l.get('ancore'))
    pg.get_by_role('button', name='Genera il quiz', exact=True).click()
    pg.locator('.cql-leggi').wait_for(timeout=20000)
    pg.locator('.cql-leggi').click()
    pg.wait_for_function("() => document.querySelectorAll('.cql-domanda').length > 0 || document.body.innerText.includes('non leggibile')", timeout=20000)
    dom = pg.evaluate("() => [...document.querySelectorAll('.cql-domanda label span')].map(e => e.textContent)")
    ok(len(dom) >= 2, 'arriva al quiz: %d domande dal testo, senza AI (%s)' % (len(dom), dom[:2]))
    pg.screenshot(path=os.path.join(os.environ.get('IMC_FOTO', '/tmp'), 'b4_capitolo_indice.png'))
    # 3. Capitolo 2 dello stesso libro, da Crea › Quiz › il libro (l'altra strada di SCOUT 4): la pagina data prima basta
    pg.evaluate(CHIUDI)
    pg.evaluate("() => conCrea(() => Crea.apri('quiz'))")
    pg.locator('.voce-lista', has_text='Neuroscienze B4').first.click()
    pg.locator('.qp .voce-lista', has_text='Dall’indice del libro').click()
    pg.locator('.qp-indice .voce-lista', has_text='Capitolo 2').click()
    pg.wait_for_function("() => document.body.innerText.includes('Genera il quiz') || document.querySelector('dialog.dialogo-sfondo') || document.body.innerText.includes('Serve la pagina')", timeout=20000)
    t = pg.locator('.qp').inner_text()
    ok(pg.locator('dialog.dialogo-sfondo').count() == 0 and 'Genera il quiz' in t and 'p. 4' in t, 'Capitolo 2: nessuna nuova domanda, pagine dalla stessa ancora · %s' % t.replace('\n', ' ')[:160])
    # 4. R3: domanda lasciata vuota (anatomia, «Lezione N») → le pagine a mano con lo stesso libro, non più «riprova»
    pg.evaluate(CHIUDI)
    pg.evaluate(LIBRO, ['b4an', 'Anatomia B4', list(NEURO), [{'capitolo': 'Lezione 1 Il cuore', 'pagina': 1}, {'capitolo': 'Lezione 2 I vasi', 'pagina': 3}], 5])
    pg.evaluate("() => conCrea(() => Crea.apri('quiz'))")
    pg.locator('.voce-lista', has_text='Anatomia B4').first.click()
    pg.locator('.qp .voce-lista', has_text='Dall’indice del libro').click()
    pg.locator('.qp-indice .voce-lista', has_text='Lezione 1').click()
    pg.locator('dialog.dialogo-sfondo input').wait_for(timeout=20000)
    pg.get_by_role('button', name='Salva').click()
    pg.get_by_label('Dalla pagina', exact=True).wait_for(timeout=10000)
    t = pg.locator('.qp').inner_text()
    ok('riprova' not in t and 'Non trovo nel PDF le pagine di «Lezione 1 Il cuore»' in t and pg.evaluate("() => document.querySelector('.qp select').selectedOptions[0].textContent") == 'Anatomia B4',
       'pagina non data: si passa alle pagine a mano con lo stesso libro · %s' % t.replace('\n', ' ')[:200])
    b.close()
srv.shutdown()
if err: print('\n'.join('FAIL ' + e for e in err)); raise SystemExit(1)
print('TUTTO OK')
