"""U-082 resto (13/12, scouting docs/scouting/2026-12-13-quiz-per-livello.md, scelte dell'utente): il foglio Quiz di una voce
L1–L4 del piano propone in testa «▶ <quiz> · L<n>»: 20 domande, fino al 70% della fascia del livello (L1 Bloom 1–2, L3 3–4), il resto
da altri livelli, i più vicini prima; quante sono della fascia lo dice il sottotitolo. Ripassi invariati («nuove o sbagliate»).
Un quiz con 20 domande o meno non ha la riga (sarebbe il quiz intero). Il quiz ha l'uid solo dentro voceId (intervento 2)."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, attesa

srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

APRI = """async (v) => { await caricaStrumentiQuiz(); await caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined');
  document.querySelectorAll('dialog.visore').forEach(x => x.remove()); document.querySelectorAll('.foglio').forEach(x => x.remove());
  QuizPiano.apri({ id: 'pk-lv82', tipo: 'piano', vincoliAI: { materiaCodice: 'BIO' } }, { t: 'Membrana', uid: 'U7', min: 30, ...v }); }"""
RIGHE = "() => [...document.querySelectorAll('.qp .voce-lista')].map(x => x.textContent)"
TAGLIATE = "() => [...document.querySelectorAll('.qp .voce-sotto, .qp .voce-titolo')].filter(x => x.scrollHeight > x.clientHeight + 1).map(x => x.textContent)"

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 360, 'height': 800}); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_function("() => typeof vai === 'function'")
    # 30 domande: 18 richiamo, 6 comprensione, 4 applicazione (una con il livello stimato da «problema»), 2 analisi; uid solo in voceId
    pg.evaluate("""() => { const d = (id, b, x) => ({ id, q: 'Domanda ' + id, t: 'mcq', o: ['Sì', 'No'], a: 0, ...(b ? { bloomLevel: b } : {}), ...(x || {}) });
      const dom = [...Array.from({ length: 18 }, (_, i) => d('r' + i, 1)), ...Array.from({ length: 6 }, (_, i) => d('c' + i, 2)),
        d('a0', 3), d('a1', 3), d('a2', 3), d('a3', 0, { lv: 'problema' }), d('n0', 4), d('n1', 4)];
      Stato.salva({ id: 'qc-lv82', type: 'qcreato', updatedAt: 0, titolo: 'Quiz livelli U082', argomento: 'Membrana', materia: 'Biologia',
        cosa: 'misto', creato: '2026-12-13', fonti: [], scartate: 0, modelli: [], pianoId: 'pk-lv82', voceId: 'BIO~lv82~U7~L1', domande: dom }, true);
      Stato.salva({ id: 'qc-lv82p', type: 'qcreato', updatedAt: 0, titolo: 'Quiz piccolo U082', argomento: 'Membrana', materia: 'Biologia',
        cosa: 'misto', creato: '2026-12-13', fonti: [], scartate: 0, modelli: [], pianoId: 'pk-lv82', uid: 'U7', voceId: 'BIO~lv82~U7~L2',
        domande: [d('p1', 3), d('p2', 1), d('p3', 1), d('p4', 2)] }, true); }""")
    # una risposta sbagliata già data: senza la riga del livello comparirebbe «nuove o sbagliate»
    pg.evaluate("() => Stato.salva({ id: 'sq-r0', type: 'statq', updatedAt: 0, sk: 'qc-lv82', n: 1, ok: 0, ultima: '2026-12-13', esito: false })")
    # 1) voce L3: la riga del livello in testa, 6 domande della fascia 3–4 (tutte quelle che ci sono) e 14 di ripiego
    pg.evaluate(APRI, {'k': 'BIO~lv82~U7~L3', 'livelloCognitivo': 3}); pg.wait_for_selector('.qp .voce-lista')
    r = pg.evaluate(RIGHE)
    riga = [x for x in r if 'Quiz livelli U082 · L3' in x]
    ok(len(riga) == 1 and '20 domande: 6 di applicazione o analisi, 14 di altri livelli' in riga[0], 'L3: riga del livello (%s)' % riga)
    ok('1 a livello stimato' in (riga or [''])[0], 'L3: dice quante domande della fascia hanno il livello stimato')
    intero = [i for i, x in enumerate(r) if 'Quiz livelli U082' in x and '· L' not in x]
    ok(bool(riga) and bool(intero) and r.index(riga[0]) < intero[0], 'la riga del livello viene prima del quiz intero, che resta')
    ok(not any('Quiz piccolo U082 · L' in x for x in r) and any('Quiz piccolo U082' in x for x in r), 'quiz da 4 domande: niente riga del livello (sarebbe il quiz intero)')
    ok(not any('nuove o sbagliate' in x for x in r), 'una sola riga in testa per quiz: niente «nuove o sbagliate» accanto a quella del livello')
    ok(not pg.evaluate(TAGLIATE), '360 px: titoli e sottotitoli interi (%s)' % pg.evaluate(TAGLIATE))
    # allineamento 3 (⭐ tasti multifunzione): tieni premuto (qui tasto destro, stesso evento) una riga «▶ quiz» → le stesse righe,
    # Esporta ed Elimina in fondo, in rosso; stesso menu sulle due righe dello stesso quiz; voce tutorial «Tieni premuto…»
    VOCI = "() => [...document.querySelectorAll('.lungo-menu .lungo-voce')].map(x => x.querySelector('.lungo-t').textContent + (x.classList.contains('pericolo') ? '!' : ''))"
    CHIUDI = "() => document.querySelectorAll('.lungo-sfondo').forEach(x => x.remove())"
    pg.locator('.qp .voce-lista', has_text='Quiz livelli U082 · L3').click(button='right'); pg.wait_for_selector('.lungo-menu')
    v1 = pg.evaluate(VOCI); pg.evaluate(CHIUDI); pg.wait_for_function("() => performance.now() - lungoAppena > 650")   # lungo() ignora un secondo menu entro 600 ms e i clic entro 500 ms (08-lungo.ts:11,28)
    ok(v1 == ['Livello L3', 'Tutto il quiz', 'Esporta quiz', 'Elimina…!'], 'tieni premuto la riga del livello: varianti, Esporta, Elimina in rosso in fondo (%s)' % v1)
    pg.locator('.qp .voce-lista.ha-lungo').filter(has_text='Quiz livelli U082').filter(has_not_text='· L').click(button='right'); pg.wait_for_selector('.lungo-menu')
    v2 = pg.evaluate(VOCI); pg.evaluate(CHIUDI); pg.wait_for_function("() => performance.now() - lungoAppena > 650")
    ok(v2 == v1 and len(v1) <= 6, 'stesso menu sulla riga del quiz intero, al massimo 6 voci')
    ok(pg.evaluate("() => document.querySelectorAll('.qp .voce-lista.ha-lungo').length") == 3, 'il selettore del tutorial «lungoquizvoce» trova le 3 righe dei quiz')
    pg.locator('.qp .voce-lista', has_text='Quiz piccolo U082').click(button='right'); pg.wait_for_selector('.lungo-menu')
    ok(pg.evaluate(VOCI) == ['Tutto il quiz', 'Esporta quiz', 'Elimina…!'], 'quiz senza varianti: solo il quiz intero, Esporta ed Elimina (%s)' % pg.evaluate(VOCI))
    pg.wait_for_function("() => performance.now() - lungoAppena > 650"); pg.locator('.lungo-menu .lungo-voce.pericolo').click()
    pg.locator('dialog.dialogo-sfondo[open]').get_by_role('button', name='Elimina').click()
    pg.wait_for_function("() => ![...document.querySelectorAll('.qp .voce-lista')].some(x => x.textContent.includes('Quiz piccolo U082'))", timeout=5000)
    ok(not pg.evaluate("() => !!Stato.prendi('qc-lv82p')") and pg.evaluate(RIGHE) and any('Quiz livelli U082' in x for x in pg.evaluate(RIGHE)), 'Elimina, dopo la conferma: quiz cancellato, il foglio si aggiorna e resta aperto con gli altri')
    pg.evaluate("() => { const o = CreaQuiz.tentativo; window._presi = null; CreaQuiz.tentativo = (q, d, m, t) => { window._presi = d.map(x => x.id); return o(q, d, m, t); }; }")
    pg.locator('.qp .voce-lista', has_text='Quiz livelli U082 · L3').click()
    pg.wait_for_function("() => !!window._presi")
    presi = pg.evaluate("window._presi")
    ok(len(presi) == 20 and sum(1 for x in presi if x[0] in 'an') == 6 and sum(1 for x in presi if x[0] == 'c') == 6, 'avvia 20 domande: 6 della fascia, poi le 6 di comprensione, poi richiamo mai visto (%s)' % presi)
    ok('r0' not in presi, 'il richiamo di ripiego prende prima le mai viste: la sbagliata r0 resta fuori')
    ok(attesa(lambda: pg.wait_for_selector('.qz-occhiello', timeout=10000)), 'il quiz si apre')
    # 2) voce L1: 14 di richiamo o comprensione, 6 di applicazione e analisi in mezzo (quiz misto)
    pg.evaluate(APRI, {'k': 'BIO~lv82~U7~L1', 'livelloCognitivo': 1}); pg.wait_for_selector('.qp .voce-lista')
    r = pg.evaluate(RIGHE)
    ok(any('Quiz livelli U082 · L1' in x and '20 domande: 14 di richiamo o comprensione, 6 di altri livelli' in x for x in r), 'L1: riga del livello (%s)' % [x[:90] for x in r if 'U082 · L' in x])
    # 3) ripasso (livelloCognitivo 1 ma isRipassoFSRS): invariato, «nuove o sbagliate» dopo il primo giro
    pg.evaluate(APRI, {'k': 'BIO~lv82~U7~R1', 'livelloCognitivo': 1, 'isRipassoFSRS': True}); pg.wait_for_selector('.qp .voce-lista')
    r = pg.evaluate(RIGHE)
    ok(not any('U082 · L' in x for x in r) and any('Quiz livelli U082 · nuove o sbagliate' in x for x in r), 'ripasso: nessuna riga del livello, resta «nuove o sbagliate» (%s)' % [x[:50] for x in r if 'U082' in x])
    ok(pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), '360 px: niente scorrimento orizzontale')
    pg.screenshot(path=os.environ.get('IMC_FOTO', '/tmp/u082_livello.png'))
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()

print('U-082 livello: %d controlli falliti' % len(err) if err else 'TUTTO OK U-082 livello')
raise SystemExit(1 if err else 0)
