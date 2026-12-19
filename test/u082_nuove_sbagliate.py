"""U-082 (09/12): lo stesso quiz dell'unità tornava identico a ogni livello (L1–L4) e ai ripassi. Ora il foglio Quiz della voce,
dopo il primo giro, propone in testa «nuove o sbagliate»: prima le domande mai viste, poi quelle sbagliate l'ultima volta
(stesso criterio di ComponiQuiz). Il quiz intero resta. Senza domande viste la riga non compare (sarebbe un doppione)."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, attesa

srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

APRI = """async (k) => { await caricaStrumentiQuiz(); await caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined');
  document.querySelectorAll('dialog.visore').forEach(v => v.remove()); document.querySelectorAll('.foglio').forEach(v => v.remove());
  QuizPiano.apri({ id: 'pk-ai82', tipo: 'piano', vincoliAI: { materiaCodice: 'BIO' } }, { k, t: 'Membrana', uid: 'U2', min: 30 }); }"""
RIGHE = "() => [...document.querySelectorAll('.qp .voce-lista')].map(x => x.textContent)"

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 360, 'height': 800}); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_function("() => typeof vai === 'function'")
    pg.evaluate("""() => Stato.salva({ id: 'qc-u082', type: 'qcreato', updatedAt: 0, titolo: 'Quiz membrana U082', argomento: 'Membrana', materia: 'Biologia',
      cosa: 'misto', creato: '2026-12-09', fonti: [], scartate: 0, modelli: [], pianoId: 'pk-ai82', voceId: 'BIO~ai82~U2~L1', uid: 'U2',
      domande: ['Doppio strato?', 'Trasporto attivo?', 'Osmosi?', 'Canali ionici?'].map((q, i) => ({ id: 'm' + (i + 1), q, t: 'mcq', o: ['Sì', 'No'], a: 0 })) }, true)""")
    # 1) primo giro (L1): nessuna domanda vista → solo il quiz intero
    pg.evaluate(APRI, 'BIO~ai82~U2~L1'); pg.wait_for_selector('.qp .voce-lista')
    r = pg.evaluate(RIGHE)
    ok(any('Quiz membrana U082' in x for x in r) and not any('nuove o sbagliate' in x for x in r), 'L1 senza domande viste: solo il quiz intero (%s)' % [x[:40] for x in r if 'U082' in x])
    # 2) dopo il primo giro: m1 giusta, m2 sbagliata, m3 e m4 mai viste
    pg.evaluate("""() => { Stato.salva({ id: 'sq-m1', type: 'statq', updatedAt: 0, sk: 'qc-u082', n: 1, ok: 1, ultima: '2026-12-09', esito: true });
      Stato.salva({ id: 'sq-m2', type: 'statq', updatedAt: 0, sk: 'qc-u082', n: 1, ok: 0, ultima: '2026-12-09', esito: false }); }""")
    pg.evaluate(APRI, 'BIO~ai82~U2~L3'); pg.wait_for_selector('.qp .voce-lista')
    r = pg.evaluate(RIGHE)
    riga = [x for x in r if 'nuove o sbagliate' in x]
    ok(len(riga) == 1 and '3 di 4' in riga[0], 'L3 dopo il primo giro: «nuove o sbagliate · 3 di 4» (%s)' % riga)
    ok(r.index(riga[0]) < [i for i, x in enumerate(r) if 'Quiz membrana U082' in x and 'nuove' not in x][0] if riga else False, 'la riga «nuove o sbagliate» viene prima del quiz intero')
    pg.evaluate("() => { const o = CreaQuiz.tentativo; window._presi = null; CreaQuiz.tentativo = (q, d, m, t) => { window._presi = d.map(x => x.id); return o(q, d, m, t); }; }")
    pg.locator('.qp .voce-lista', has_text='nuove o sbagliate').click()
    pg.wait_for_function("() => !!window._presi")
    ok(pg.evaluate("window._presi") == ['m3', 'm4', 'm2'], 'avvia prima le mai viste, poi la sbagliata: %s' % pg.evaluate("window._presi"))
    ok(attesa(lambda: pg.wait_for_selector('.qz-occhiello', timeout=10000)), 'il quiz si apre')
    # 3) tutte viste e giuste → la riga sparisce, resta il quiz intero
    pg.evaluate("""() => ['m2', 'm3', 'm4'].forEach(id => Stato.salva({ id: 'sq-' + id, type: 'statq', updatedAt: 0, sk: 'qc-u082', n: 1, ok: 1, ultima: '2026-12-09', esito: true }))""")
    pg.evaluate(APRI, 'BIO~ai82~U2~R1'); pg.wait_for_selector('.qp .voce-lista')
    r = pg.evaluate(RIGHE)
    ok(not any('nuove o sbagliate' in x for x in r) and any('Quiz membrana U082' in x for x in r), 'tutte giuste: niente riga vuota, resta il quiz intero')
    ok(pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), '360 px: niente scorrimento orizzontale')
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()

print('U-082: %d controlli falliti' % len(err) if err else 'TUTTO OK U-082')
raise SystemExit(1 if err else 0)
