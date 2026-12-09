"""U-031: «Ricalcola da oggi» rinumera le voci del piano AI (…~U3~L1 → …~U3~L1.r1) e i quiz già creati sparivano dal
foglio Quiz della voce («Pronti»). Ora il quiz resta legato all'unità (uid, anche ricavato dalla voceId «COD~pid~uid~L…»
dei quiz salvati prima): si vede dalle voci della stessa unità dopo il ricalcolo, non da quelle di un'altra unità o di un
altro piano. Rosso prima: dopo il ricalcolo «Pronti» non c'era."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

APRI = """async ([pid, k, uid]) => { document.querySelectorAll('.foglio-sfondo').forEach(x => x.remove());
  await caricaStrumentiQuiz(); await caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined');
  QuizPiano.apri({ id: pid, tipo: 'piano', vincoliAI: { materiaCodice: 'CHI' } }, { k, t: 'Stechiometria', uid, min: 30 }); }"""
PRONTI = "() => { const f = document.querySelector('.qp'); return f ? [...f.querySelectorAll('.voce-titolo')].map(x => x.textContent) : null; }"

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 360, 'height': 800}); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_function("() => typeof vai === 'function'")
    pg.evaluate("""() => Stato.salva({ id: 'qc-u031', type: 'qcreato', updatedAt: 0, titolo: 'Quiz stechiometria', argomento: 'Stechiometria', materia: 'Chimica',
      cosa: 'misto', creato: '', fonti: [], scartate: 0, modelli: [], pianoId: 'pk-ai1', voceId: 'CHI~ai1~U3~L1',
      domande: [{ id: 'd1', q: 'Quante moli?', t: 'mcq', o: ['1', '2'], a: 0 }] }, true)""")
    for nome, arg, atteso in [('voce originale', ['pk-ai1', 'CHI~ai1~U3~L1', 'U3'], True),
                              ('dopo il ricalcolo (L1.r1)', ['pk-ai1', 'CHI~ai1~U3~L1.r1', 'U3'], True),
                              ('altro livello della stessa unità (L2-1.r1)', ['pk-ai1', 'CHI~ai1~U3~L2-1.r1', 'U3'], True),
                              ('altra unità (U4)', ['pk-ai1', 'CHI~ai1~U4~L1.r1', 'U4'], False),
                              ('altro piano con la stessa uid', ['pk-ai2', 'CHI~ai2~U3~L1', 'U3'], False)]:
        pg.evaluate(APRI, arg); pg.wait_for_selector('.qp .voce-titolo')
        t = pg.evaluate(PRONTI)
        ok(any('Quiz stechiometria' in x for x in t) == atteso, '%s: quiz %s (%s)' % (nome, 'presente' if atteso else 'assente', t[:3]))
    pg.screenshot(path='test/artifacts/u031-quiz-ricalcola-360.png')
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()

print('U-031: %d controlli falliti' % len(err) if err else 'TUTTO OK U-031')
raise SystemExit(1 if err else 0)
