"""U-074 (R8, passo S): ingressi duplicati per generare quiz.
1. Foglio Quiz di un argomento senza libri con l'indice: con un libro «Automatica» porta alle pagine da scegliere, non al modulo
   completo; senza libri apre il modulo completo (testo, appunto o Drive, legato al piano) e lo dice nel sottotitolo
   (11/12: prima portava ad «Aggiungi PDF», doppione della voce subito sotto, e il quiz da appunto legato al piano non era più raggiungibile).
2. «I miei quiz» › «＋ Crea un quiz» apre lo stesso «Crea» di sempre, non il vecchio modulo.
3. Modulo leggero senza AI: il prompt è per qualsiasi chatbot; con gli appunti negati il prompt va in un riquadro suo e il testo
   incollato dallo studente resta com'era (prima veniva sovrascritto).
4. Modulo leggero: senza materia non si salva un quiz «Studio»: chiede la materia.
Servizi simulati: appunti di sistema negati (navigator.clipboard.writeText rifiuta), nessuna chiave AI, rete esterna chiusa. 360 px."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, scegli_materia

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

VECCHIO = "() => !!document.querySelector('input[placeholder^=\"Argomento preciso\"]')"
JSON_Q = '[{"q":"Quale organello produce ATP nella cellula eucariote?","o":["Mitocondrio","Ribosoma","Lisosoma","Nucleo","Vacuolo"],"e":"Il mitocondrio."}]'

def chiudi_tutto(pg):
    pg.evaluate("() => document.querySelectorAll('dialog[open]').forEach(d => { try { d.close(); } catch (_) {} d.remove(); })")

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx)
    pg = ctx.new_page(); pg.set_default_timeout(10000); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(BASE + 'index.html'); pg.wait_for_selector('.tabbar')

    # 1a. Automatica con un libro senza indice: pagine da scegliere, non il modulo completo
    pg.evaluate("() => Stato.salva({ id: 'lib-u074', type: 'libro', updatedAt: 1, nome: 'Biologia generale', materia: 'Biologia', pdf: [{ id: 'pdf-u074', nome: 'bio.pdf', pagine: 300 }] })")
    pg.evaluate("() => CreaQuiz.perArgomento('Fotosintesi clorofilliana', 'Biologia')")
    auto = pg.locator('.foglio .voce-lista', has_text='Automatica').first; auto.wait_for()
    ok('Scegli le pagine' in auto.inner_text(), '1a: con un libro senza indice «Automatica» dice che si scelgono le pagine (%s)' % auto.inner_text().replace('\n', ' · '))
    auto.click()
    pg.locator('.foglio input[aria-label="Dalla pagina"]').wait_for()
    ok(not pg.evaluate(VECCHIO), '1a: porta alle pagine del libro, non al modulo completo')
    chiudi_tutto(pg)
    pg.evaluate("() => Stato.elimina('lib-u074')")

    # 1b. Automatica senza libri: il modulo completo, detto nel sottotitolo; «Aggiungi PDF» resta una voce sua
    pg.evaluate("() => CreaQuiz.perArgomento('Fotosintesi clorofilliana', 'Biologia')")
    auto = pg.locator('.foglio .voce-lista', has_text='Automatica').first; auto.wait_for()
    ok('testo, un appunto' in auto.inner_text() and pg.locator('.foglio .voce-lista', has_text='Aggiungi PDF').count() == 1,
       '1b: senza libri «Automatica» dice testo, appunto o Drive; «Aggiungi PDF» è una voce sola (%s)' % auto.inner_text().replace('\n', ' · '))
    auto.click()
    pg.wait_for_function(VECCHIO)
    ok(pg.locator('input[placeholder^="Argomento preciso"]').input_value() == 'Fotosintesi clorofilliana', '1b: il modulo completo parte con l\'argomento scelto')
    chiudi_tutto(pg)

    # 2. «I miei quiz» › «＋ Crea un quiz»
    pg.evaluate("() => CreaQuiz.elenco()")
    pg.locator('dialog.visore button', has_text='Crea un quiz').click()
    pg.wait_for_function("() => /Da dove parto/.test(document.body.textContent) || " + VECCHIO[6:])
    ok(not pg.evaluate(VECCHIO) and 'Da dove parto' in pg.inner_text('body'), '2: «＋ Crea un quiz» apre «Crea» (fonti), non il vecchio modulo')
    chiudi_tutto(pg)

    # 3. prompt per un chatbot qualsiasi, appunti negati: il testo dello studente resta
    pg.evaluate("() => { navigator.clipboard.writeText = () => Promise.reject(new Error('negato')); CreaQuiz.leggero({ titolo: 'Fotosintesi', testo: 'MIO TESTO INCOLLATO' }); }")
    pg.locator('dialog.visore .cql-altre').click()   # 11/12 redesign: l'AI sta in «Altre fonti» › «Genera con l'AI…»
    pg.locator('.tendina-menu [role=menuitem]', has_text='AI').click()
    pg.locator('.foglio button', has_text='Genera domande').click()
    copia = pg.locator('dialog.visore button', has_text='Copia il prompt'); copia.wait_for()
    ok('Gemini' not in copia.inner_text() and 'chatbot' in pg.inner_text('dialog.visore .qz-neuro'), '3: il prompt è per qualsiasi chatbot (%s)' % copia.inner_text())
    copia.click()
    pg.wait_for_selector('dialog.visore textarea[aria-label="Prompt da copiare"]')
    tx = pg.evaluate("() => [...document.querySelectorAll('dialog.visore textarea')].map(t => t.value)")
    ok(tx[0] == 'MIO TESTO INCOLLATO', '3: con gli appunti negati il testo incollato resta com\'era (%r)' % tx[0][:40])
    ok(any('Fotosintesi' in t and t != tx[0] for t in tx[1:]), '3: il prompt sta in un riquadro suo')

    # 4. niente materia «Studio» d'ufficio
    pg.evaluate("t => { const a = document.querySelector('dialog.visore textarea'); a.value = t; }", JSON_Q)
    pg.locator('dialog.visore .cql-leggi').click()
    pg.wait_for_function("() => /Pronte da salvare: 1/.test(document.querySelector('dialog.visore').textContent)")
    pg.locator('dialog.visore .cql-salva').click()
    pg.wait_for_function("() => /Scegli la materia/.test(document.getElementById('avvisi')?.textContent || '')")
    ok(pg.evaluate("() => !Stato.tutti('qcreato').some(r => r.materia === 'Studio')") and pg.evaluate("() => Stato.tutti('qcreato').length") == 0,
       '4: senza materia non salva (niente quiz «Studio»), chiede la materia')
    scegli_materia(pg, 'dialog.visore .cql-campo', 'Biologia')   # U-035 M: selettore unico (prima un campo di testo)
    pg.locator('dialog.visore .cql-salva').click()
    pg.wait_for_function("() => Stato.tutti('qcreato').length === 1")
    ok(pg.evaluate("() => Stato.tutti('qcreato')[0].materia") == 'Biologia', '4: con la materia scritta il quiz si salva con quella')
    ok(not pagina_err, 'nessun errore JS: %s' % pagina_err[:3])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
sys.exit(1 if err else 0)
