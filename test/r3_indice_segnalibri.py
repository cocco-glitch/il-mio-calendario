"""R3 + «Dall'indice» + pagina impossibile (SCOUT 4–7 del 20/12, PWA e artefatto).
Un PDF senza numeri di pagina leggibili ma con i segnalibri: l'indice si prende dai segnalibri, e le sue pagine SONO pagine
del PDF (07-indicesegnalibri.ts). Prima l'app chiedeva lo stesso «A che pagina del PDF inizia?»: nel wizard del piano subito
dopo «Salta» (R3), al primo capitolo di «Dall'indice»; e una risposta sbagliata («1» per un capitolo a p. 7) spostava tutto
il libro (quiz su pp. 1–8, ~2 volte le chiamate AI nell'artefatto). «Dall'indice del libro» con un libro appena aggiunto
rimandava alla Biblioteca invece di estrarre l'indice come fa Crea piano.
Casi in due lingue e due materie (italiano/neuroscienze, inglese/fisica); il libro con l'indice stampato (nessun segnalibro)
tiene la sua domanda, ma una pagina che lascia fuori dal PDF i capitoli precedenti chiede conferma."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, pdf_testo, scegli_materia

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
# 8 pagine, nessun numero stampato, nessuna etichetta; capitoli a p. 1, 3, 5, 7
IT = [['Capitolo 1 Il neurone', 'Il neurone e la cellula che trasmette i segnali nervosi.'], ['Il dendrite riceve i segnali da altri neuroni.'],
      ['Capitolo 2 La sinapsi', 'La sinapsi e la giunzione tra due neuroni.'], ['Il neurotrasmettitore attraversa la sinapsi.'],
      ['Capitolo 3 La memoria', 'La memoria conserva le informazioni nel tempo.'], ['L ippocampo consolida i ricordi recenti.'],
      ['Capitolo 4 Le emozioni', 'L amigdala elabora la paura e il pericolo.'], ['La corteccia prefrontale regola le emozioni.']]
EN = [['Chapter I: Forces', 'A force is an interaction that changes the motion of an object.'], ['Friction opposes the sliding of two surfaces.'],
      ['Chapter II: Energy', 'Energy is the capacity of a system to do work.'], ['Kinetic energy depends on the motion of a body.'],
      ['Chapter III: Waves', 'A wave carries energy without carrying matter.'], ['The frequency is the number of cycles per second.'],
      ['Chapter IV: Thermodynamics', 'Heat flows from a hot body to a cold body.'], ['Entropy measures the disorder of a system.']]
segni = lambda P: [(r[0], 1 + 2 * i, []) for i, r in enumerate(P[::2])]
NEURO, PHYS = bytes(pdf_testo(IT, segni(IT))), bytes(pdf_testo(EN, segni(EN)))
STAMPATO = bytes(pdf_testo(IT))   # stesso testo, niente segnalibri: l'indice lo scrive lo studente (pagine stampate)
LIBRO = """async ([id, nome, mat, a, indice]) => {
  await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined'); await caricaFontiStudio();
  const f = 'locale-' + id + '-0123456789abcdefghij';   // id lungo come quelli veri (il wizard prende gli id da 25 caratteri)
  await PdfCache.conserva(f, new Uint8Array(a), 'v1');
  const r = { id, type: 'libro', updatedAt: Date.now(), nome, materia: mat, fonte: 'auto', mappa: null, pdf: [{ nome: id + '.pdf', id: f, versione: 'v1', pagine: 8 }] };
  if (indice) Object.assign(r, { indice, indicePdf: f });
  await Stato.salva(r, true);
}"""
CHIUDI = "() => document.querySelectorAll('.visore, .foglio-sfondo, dialog').forEach(x => x.remove())"
DALL = 'Dall’indice del libro'
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
def testo(pg, sel='.qp'): return pg.locator(sel).inner_text().replace('\n', ' ')
def quiz_libro(pg, id):
    pg.evaluate(CHIUDI)
    pg.evaluate("async (id) => { await caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined'); QuizPiano.daLibro(Stato.prendi(id)); }", id)
    pg.locator('.qp .voce-lista', has_text=DALL).click()
def alla_conferma(pg):
    pg.wait_for_function("() => document.querySelector('dialog.dialogo-sfondo') || document.body.innerText.includes('Genera il quiz')", timeout=20000)

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={'width': 360, 'height': 780}, is_mobile=True, has_touch=True).new_page()
    pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { window.__aiutiAuto = false; localStorage.setItem('imc-profilo-bio', JSON.stringify({ cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 45 })); }")
    pg.evaluate("() => { Stato.salva({ id: 'mat-NEU', type: 'materia', updatedAt: 0, codice: 'NEU', nome: 'Neuroscienze', colore: '#4a7' }, true); }")

    # 1. «Dall'indice del libro» con un libro appena aggiunto (niente indice): lo estrae sul posto dai segnalibri, come Crea piano
    for id, nome, cap, pagine in (('r3it', 'Neuroscienze R3', 'Capitolo 4', 'pp. 7–8'), ('r3en', 'Physics R3', 'Chapter II: Energy', 'pp. 3–4')):
        pg.evaluate(LIBRO, [id, nome, '', list(NEURO if id == 'r3it' else PHYS), None])
        quiz_libro(pg, id)
        pg.wait_for_function("() => document.querySelector('.qp-indice .voce-lista') || /Nessun libro con l/.test(document.body.innerText)", timeout=30000)
        ok(pg.locator('.qp-indice .voce-lista').count() == 4, '%s appena aggiunto: «Dall’indice» estrae l’indice sul posto (4 voci) · %s' % (nome, testo(pg)[:120]))
        # 2. le pagine dei segnalibri sono pagine del PDF: nessuna domanda, pagine giuste anche per l'ultimo capitolo
        pg.locator('.qp-indice .voce-lista', has_text=cap).click(); alla_conferma(pg)
        ok(pg.locator('dialog.dialogo-sfondo').count() == 0, '%s: nessuna «A che pagina del PDF inizia?» (indice dai segnalibri)' % cap)
        pg.wait_for_function("() => document.body.innerText.includes('Genera il quiz')", timeout=20000)
        ok(pagine in testo(pg), '%s: conferma con %s · %s' % (cap, pagine, testo(pg)[:160]))

    # 3. R3: wizard del piano su un libro appena aggiunto, dopo «Salta»: nessuna domanda di pagina
    pg.evaluate(CHIUDI)
    pg.evaluate(LIBRO, ['r3w', 'neuroscienze', 'NEU', list(NEURO), None])
    pg.evaluate("() => { UI.studioPiano = null; PianiAI.apri(); }")
    pg.wait_for_selector('.pai-base .prof-riga')
    scegli_materia(pg, '.pai-base', 'Neuroscienze')
    sel = pg.locator('.pai-base select[aria-label="Libro della Biblioteca del piano"]')
    sel.select_option('r3w')
    pg.locator('.pai-base input[type=date]').fill(pg.evaluate('() => ymd(piuGiorni(new Date(), 6))'))   # esame tra 6 giorni, non a data fissa: dal 28/12/2026 le ore non bastavano più
    pg.locator('.foglio-testa button.forte', has_text='Crea').last.click()
    pg.wait_for_function("() => document.querySelector('dialog.dialogo-sfondo') || (!document.querySelector('.pai-base') && UI.studioPiano) || /Piano non creato|mi serve/.test(document.body.innerText)", timeout=40000)
    domande = pg.locator('dialog.dialogo-sfondo').count()
    pg.locator('dialog.dialogo-sfondo input').fill('1') if domande else None   # sul vecchio codice: risponde come D, per misurare l'ancora
    pg.get_by_role('button', name='Salva').click() if domande else None
    pg.wait_for_function("() => (!document.querySelector('.pai-base') && UI.studioPiano) || /Piano non creato|mi serve/.test(document.body.innerText)", timeout=40000)
    l = pg.evaluate("Stato.prendi('r3w')")
    ok(domande == 0, 'R3 wizard: domande di pagina dopo «Salta» = %d (atteso 0)' % domande)
    ok(len(l.get('indice') or []) == 4 and not l.get('ancore'), 'R3 wizard: indice dai segnalibri salvato, nessuna ancora a mano (%s)' % l.get('ancore'))

    # 4. indice stampato senza numeri nel PDF: la domanda resta; «1» per il Capitolo 4 (p. 7) lascerebbe fuori i capitoli 1–3 → conferma
    pg.evaluate(LIBRO, ['r3st', 'Neuro stampato', '', list(STAMPATO), [{'capitolo': 'Capitolo %d %s' % (i + 1, t), 'pagina': 1 + 2 * i} for i, t in enumerate(['Il neurone', 'La sinapsi', 'La memoria', 'Le emozioni'])]])
    quiz_libro(pg, 'r3st')
    pg.locator('.qp-indice .voce-lista', has_text='Capitolo 4').click()
    pg.locator('dialog.dialogo-sfondo input').wait_for(timeout=20000)
    ok('A che pagina del PDF inizia?' in testo(pg, 'dialog.dialogo-sfondo'), 'indice stampato: la domanda resta')
    pg.locator('dialog.dialogo-sfondo input').fill('1'); pg.get_by_role('button', name='Salva').click()
    # la conferma (un dialogo senza campo) o, sul codice di prima, la conferma del quiz
    pg.wait_for_function("() => (document.querySelector('dialog.dialogo-sfondo') && !document.querySelector('dialog.dialogo-sfondo input')) || document.body.innerText.includes('Genera il quiz')", timeout=20000)
    d = pg.locator('dialog.dialogo-sfondo')
    ok(d.count() == 1 and 'fuori dal PDF' in testo(pg, 'dialog.dialogo-sfondo'), 'p. 1 per un capitolo a p. 7: chiede conferma · %s' % (testo(pg, 'dialog.dialogo-sfondo')[:200] if d.count() else testo(pg)[:160]))
    pg.get_by_role('button', name='Correggo').click()
    pg.locator('dialog.dialogo-sfondo input').wait_for(timeout=10000)
    pg.locator('dialog.dialogo-sfondo input').fill('7'); pg.get_by_role('button', name='Salva').click()
    pg.wait_for_function("() => document.body.innerText.includes('Genera il quiz')", timeout=20000)
    ok('pp. 7–8' in testo(pg), 'dopo «Correggo» e 7: conferma con pp. 7–8 · %s' % testo(pg)[:160])
    ok(pg.evaluate("Stato.prendi('r3st').ancore") == [{'stampata': 7, 'pdf': 7}], 'sul libro resta solo la pagina corretta (%s)' % pg.evaluate("Stato.prendi('r3st').ancore"))
    ok(pg.evaluate("() => document.scrollingElement.scrollWidth <= 360"), '360 px: niente scorrimento orizzontale')
    b.close()
srv.shutdown()
if err: print('\n'.join('FAIL ' + e for e in err)); raise SystemExit(1)
print('TUTTO OK')
