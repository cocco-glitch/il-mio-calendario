"""Domande autonome, senza riferimenti al testo (09/12/2026, richiesta dell'utente: «niente "il capitolo 1 dice": solo i dati di fatto»).
Casi veri dal collaudo con AI vera (sospese del seme 2): «Come viene definita nel testo la strategia…», «…dati dell'OMS … citati nel testo…».
- A: `FiltroQuiz.controlla` toglie in locale (0 token) «nel testo», «secondo la fonte,», «citati nel testo», «nel capitolo 3» e rimette la maiuscola.
- B: un riferimento che il riparo non sa togliere («Il brano afferma che…») scarta la domanda con il motivo «riferimento al testo».
- C: le parole d'uso non si toccano: «sezione trasversale», «il testo unico», «libro mastro».
- D: nessun errore JS."""
import os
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
INTATTE = ['Quanto misura la sezione trasversale del tubo descritto?', 'Quale norma raccoglie il testo unico sulla sicurezza del lavoro?', 'A cosa serve il libro mastro in contabilità generale?']

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_context(service_workers='block').new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate("async () => { await caricaStrumentiQuiz(); await caricaChunk('quiz-cervello.js', () => typeof FiltroQuiz !== 'undefined'); }")   # 09/12: il filtro sta in quiz-cervello.js
    r = pg.evaluate("""([casi, intatte, fonte]) => { const d = q => ({ t: 'mcq', q, o: ['Flattening the curve', 'Lockdown totale', 'Vaccinazione', 'Isolamento', 'Tracciamento'],
        e: ['Cosa chiede: la strategia', 'Il concetto: curva', 'Passaggio 1: leggi', 'In sintesi: appiattire'], ew: ['a', 'b', 'c', 'd'],
        cit: [{ t: 'Flattening the curve is a public health strategy to slow the spread of the virus.' }] });
      const giro = q => { const x = d(q), pr = FiltroQuiz.controlla(x, fonte, []); return { q: x.q, pr }; };
      return { casi: casi.map(([q]) => giro(q)), brano: giro('Il brano afferma che quale strategia rallenta la diffusione del virus?'), intatte: intatte.map(giro) }; }""", [CASI, INTATTE, FONTE])
    for (prima, attesa), x in zip(CASI, r['casi']):
        ok(x['q'] == attesa and not any('riferimento' in m for m in x['pr']), 'A: «%s» → «%s» (%s)' % (prima[:50], x['q'], x['pr']))
    ok(any('riferimento al testo' in m for m in r['brano']['pr']), 'B: «Il brano afferma…» resta scartata con «riferimento al testo» (%s)' % r['brano']['pr'])
    for q, x in zip(INTATTE, r['intatte']):
        ok(x['q'] == q and not any('riferimento' in m for m in x['pr']), 'C: «%s» intatta (%s, %s)' % (q[:40], x['q'], x['pr']))
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
raise SystemExit(1 if err else 0)
