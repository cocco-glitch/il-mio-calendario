"""U-078 (09/12): un quiz creato in app aperto dal foglio Quiz di una voce del piano, alla chiusura («Chiudi» del quiz)
apriva «✨ Quiz creati in app» invece di tornare al piano. Ora torna al piano; aperto da «Quiz creati in app» ci torna
ancora (comportamento di prima, invariato)."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, attesa

srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

APRI = """async () => { await caricaStrumentiQuiz(); await caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined');
  QuizPiano.apri({ id: 'pk-ai1', tipo: 'piano', vincoliAI: { materiaCodice: 'CHI' } }, { k: 'CHI~ai1~U3~L1', t: 'Stechiometria', uid: 'U3', min: 30 }); }"""
ELENCO = "() => [...document.querySelectorAll('dialog.visore[open] .visore-titolo')].map(x => x.textContent)"

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 360, 'height': 800}); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_function("() => typeof vai === 'function'")
    pg.evaluate("""() => Stato.salva({ id: 'qc-u078', type: 'qcreato', updatedAt: 0, titolo: 'Quiz stechiometria U078', argomento: 'Stechiometria', materia: 'Chimica',
      cosa: 'misto', creato: '2026-12-09', fonti: [], scartate: 0, modelli: [], pianoId: 'pk-ai1', voceId: 'CHI~ai1~U3~L1',
      domande: [{ id: 'd1', q: 'Quante moli?', t: 'mcq', o: ['1', '2'], a: 0 }] }, true)""")
    # 1) dal piano
    pg.evaluate(APRI); pg.locator('.qp .voce-titolo', has_text='Quiz stechiometria U078').click()
    pg.wait_for_function("() => [...document.querySelectorAll('dialog.visore[open] .visore-titolo')].some(x => x.textContent.includes('Quiz stechiometria U078'))")
    pg.locator('dialog.visore[open] .visore-testa button', has_text='Chiudi').last.click()
    pg.wait_for_function("() => !document.querySelector('dialog.visore[open]') || ![...document.querySelectorAll('dialog.visore[open] .visore-titolo')].some(x => x.textContent.includes('U078'))")
    aperti = pg.evaluate(ELENCO)
    ok(not any('Quiz creati in app' in t for t in aperti), 'dal piano: «Chiudi» non apre «Quiz creati in app» (%s)' % aperti)
    ok(not aperti, 'dal piano: nessun visore resta aperto, si torna al piano (%s)' % aperti)
    # 2) da «Quiz creati in app»: ci torna come prima
    pg.evaluate("() => CreaQuiz.elenco()")
    pg.locator('dialog.visore[open] .voce-titolo', has_text='Quiz stechiometria U078').click()
    pg.wait_for_function("() => [...document.querySelectorAll('dialog.visore[open] .visore-titolo')].some(x => x.textContent.includes('Quiz stechiometria U078'))")
    pg.locator('dialog.visore[open] .visore-testa button', has_text='Chiudi').last.click()
    ok(attesa(lambda: pg.wait_for_function("() => [...document.querySelectorAll('dialog.visore[open] .visore-titolo')].some(x => x.textContent.includes('Quiz creati in app'))")), 'da «Quiz creati in app»: «Chiudi» ci torna (invariato)')
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()

print('U-078: %d controlli falliti' % len(err) if err else 'TUTTO OK U-078')
raise SystemExit(1 if err else 0)
