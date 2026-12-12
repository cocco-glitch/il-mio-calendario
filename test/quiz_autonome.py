"""Domande autonome, senza riferimenti al testo (09/12/2026, richiesta dell'utente: «niente "il capitolo 1 dice": solo i dati di fatto»).
Casi veri dal collaudo con AI vera (sospese del seme 2): «Come viene definita nel testo la strategia…», «…dati dell'OMS … citati nel testo…».
- A: `FiltroQuiz.controlla` toglie in locale (0 token) «nel testo», «secondo la fonte,», «citati nel testo», «nel capitolo 3» e rimette la maiuscola.
- B: un riferimento che il riparo non sa togliere («Il brano afferma che…») scarta la domanda con il motivo «riferimento al testo».
- C: le parole d'uso non si toccano: «sezione trasversale», «il testo unico», «libro mastro».
- E (09/12 notte, giudici v5: 9 pronte con «come indicato nella fonte», «Dalla fonte si evince», «il testo» nella correzione): nei passaggi e nei
  «perché» i rimandi alla fonte si tolgono in locale (0 token) e la frase resta corretta; due materie (fisica in italiano, biologia).
- F (stessi giudici): «secondo l'introduzione» si toglie; «Quale esempio viene fornito…», «…sono citate come…», «…secondo le convenzioni descritte?»
  → «riferimento al testo» (va riparata dal revisore); restano intatte «Quale terapia è indicata…?», «Quale energia viene fornita dal glucosio?».
- D: nessun errore JS."""
import json, os
from playwright.sync_api import sync_playwright
from comune import servi

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

FONTE = 'Flattening the curve is a public health strategy to slow the spread of the virus. The cross section of the pipe is 2 square meters in total.'
CASI = [
    ('Come viene definita nel testo la strategia per rallentare la diffusione del virus?', 'Come viene definita la strategia per rallentare la diffusione del virus?'),
    ('Secondo la fonte, quale strategia rallenta la diffusione del virus?', 'Quale strategia rallenta la diffusione del virus?'),
    ('Quanti casi di COVID-19, secondo i dati dell\'OMS citati nel testo, erano stati registrati?', 'Quanti casi di COVID-19, secondo i dati dell\'OMS, erano stati registrati?'),
    ('Quale strategia viene descritta nel capitolo 3 per rallentare il virus?', 'Quale strategia viene descritta per rallentare il virus?'),
]
CASI.append(("Secondo l'introduzione, qual è la natura fondamentale della fisica?", 'Qual è la natura fondamentale della fisica?'))
RIMANDI = ['Quale esempio viene fornito per spiegare la riflessione speculare?', 'Quali proteine sono citate come esempio di trasporto attivo?',
           'Come si orientano gli angoli secondo le convenzioni descritte?']
PASSI = [  # (prima, dopo): fisica (italiano) e biologia
    ('Il concetto: Dalla fonte si evince che la curva si appiattisce rallentando i contagi.', 'Il concetto: La curva si appiattisce rallentando i contagi.'),
    ('Passaggio 1: Come indicato nella fonte, il lavoro è nullo se la forza è perpendicolare.', 'Passaggio 1: Il lavoro è nullo se la forza è perpendicolare.'),
    ('In sintesi: il colesterolo riduce la fluidità, come riportato nel testo.', 'In sintesi: il colesterolo riduce la fluidità.'),
    ('Il concetto: Nel testo si legge che le proteine di membrana trasportano ioni.', 'Il concetto: Le proteine di membrana trasportano ioni.'),
    ('Passaggio 2: Il testo afferma che la forza peso vale m·g (p. 12).', 'Passaggio 2: La forza peso vale m·g (p. 12).'),
    ('«Lockdown totale» è sbagliata perché, secondo il testo, non è la strategia descritta.', '«Lockdown totale» è sbagliata perché non è la strategia descritta.'),
    ('«Vaccinazione» non riduce i contagi nel breve periodo secondo la fonte.', '«Vaccinazione» non riduce i contagi nel breve periodo.'),
    # 10/12 (giudice Opus v6e fisica: «Passaggio 2: Chiaramente che…», «Esplicitamente che…»): un avverbio in -mente tra il verbo e «che» va tolto col rimando
    ('Passaggio 2: Il testo afferma chiaramente che in tali circostanze la luce può cambiare direzione.', 'Passaggio 2: In tali circostanze la luce può cambiare direzione.'),
    ('Il concetto: La fonte indica esplicitamente che il colesterolo riduce la fluidità della membrana.', 'Il concetto: Il colesterolo riduce la fluidità della membrana.'),
]
INTATTE = ['Quale terapia è indicata nell\'ulcera da stress?', 'Quale energia viene fornita dal glucosio alla cellula?', 'Quanto misura la sezione trasversale del tubo descritto?', 'Quale norma raccoglie il testo unico sulla sicurezza del lavoro?', 'A cosa serve il libro mastro in contabilità generale?']

with sync_playwright() as p:
    b = p.chromium.launch()
    # 12/12: F (perché dei distrattori su richiesta) è accesa per difetto; questo test controlla il braccio A, che resta con imc-quiz-perche = 'sempre'
    _ctx = b.new_context(service_workers='block'); _ctx.add_init_script("localStorage.setItem('imc-quiz-perche', 'sempre')")
    pg = _ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate("async () => { await caricaStrumentiQuiz(); await caricaChunk('quiz-cervello.js', () => typeof FiltroQuiz !== 'undefined'); }")   # 09/12: il filtro sta in quiz-cervello.js
    r = pg.evaluate("""([casi, intatte, fonte]) => { const d = q => ({ t: 'mcq', q, o: ['Flattening the curve', 'Lockdown totale', 'Vaccinazione', 'Isolamento', 'Tracciamento'],
        e: ['Cosa chiede: la strategia', 'Il concetto: curva', 'Passaggio 1: leggi', 'In sintesi: appiattire'], ew: ['a', 'b', 'c', 'd'],
        cit: [{ t: 'Flattening the curve is a public health strategy to slow the spread of the virus.' }] });
      const giro = q => { const x = d(q), pr = FiltroQuiz.controlla(x, fonte, []); return { q: x.q, pr }; };
      const passi = PASSI.map(([t]) => { const x = d('Quale strategia rallenta la diffusione del virus?'); x.e = [x.e[0], t, 'Passaggio 3: confronta', 'In sintesi: appiattire']; x.ew = [t, 'b', 'c', 'd']; FiltroQuiz.controlla(x, fonte, []); return [x.e[1], x.ew[0]]; });
      return { casi: casi.map(([q]) => giro(q)), brano: giro('Il brano afferma che quale strategia rallenta la diffusione del virus?'), intatte: intatte.map(giro), rimandi: RIMANDI.map(giro), passi }; }""".replace('PASSI', json.dumps(PASSI)).replace('RIMANDI', json.dumps(RIMANDI)), [CASI, INTATTE, FONTE])
    for (prima, attesa), x in zip(CASI, r['casi']):
        ok(x['q'] == attesa and not any('riferimento' in m for m in x['pr']), 'A: «%s» → «%s» (%s)' % (prima[:50], x['q'], x['pr']))
    ok(any('riferimento al testo' in m for m in r['brano']['pr']), 'B: «Il brano afferma…» resta scartata con «riferimento al testo» (%s)' % r['brano']['pr'])
    for q, x in zip(INTATTE, r['intatte']):
        ok(x['q'] == q and not any('riferimento' in m for m in x['pr']), 'C: «%s» intatta (%s, %s)' % (q[:40], x['q'], x['pr']))
    for q, x in zip(RIMANDI, r['rimandi']):
        ok(any('riferimento al testo' in m for m in x['pr']), 'F: «%s» → riferimento al testo (%s)' % (q[:50], x['pr']))
    for (prima, dopo), (e1, ew0) in zip(PASSI, r['passi']):
        ok(e1 == dopo and ew0 == dopo, 'E: «%s» → «%s» (passi: «%s», perché: «%s»)' % (prima[:45], dopo[:45], e1, ew0))
    ok(not [m for m in err if m.startswith('pageerror')], 'D: nessun errore JS')
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
raise SystemExit(1 if err else 0)
