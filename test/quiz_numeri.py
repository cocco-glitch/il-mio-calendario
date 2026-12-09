"""Opzioni numeriche dell'AI (09/12/2026, dal collaudo della coda con AI vera su Statistica: «x.replace is not a function»).
I modelli scrivono le opzioni di un esercizio come numeri ([3.84, 5.99, …]) e a volte i passi come numeri.
Prima: `Locale.accorciaCorretta` chiamava .replace su un numero → il lotto intero falliva e la coda lo rimandava; senza quel crollo
`controlla` le scartava comunque come «servono 5 opzioni».
- A: un lotto della coda con 5 opzioni numeriche esce «checkpoint/completato», non «rimandato», e le domande sono pronte con opzioni testuali.
- B: nessun errore JS."""
import os
from playwright.sync_api import sync_playwright
from comune import servi
from mock_cervello import MOCK_CERVELLO

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# avvolge il mock: in scrittura le opzioni diventano numeri (la giusta 1000+k), in revisione risponde con la lettera del numero giusto
NUMERI = r"""
window.mockNumeri = () => { const base = mockCervello({ prov: 'mock' });
  return async (m, o) => { const sys = m[0].content, us = m[1].content;
    if (sys.includes('revisore') && !sys.includes('revisore delle correzioni')) {
      const blocchi = us.split('DOMANDE:')[1].split('FONTI:')[0].trim().split(/\n\n(?=\d+\))/);
      return { prov: 'mock', modello: 'mock', j: { esiti: blocchi.map(bl => ({ i: +bl.match(/^(\d+)\)/)[1], applicazione_verificata: true,
        risposta: (bl.match(/\n\s+([A-E])\) 1\d{3}(?:\.5)?\b/) || [0, 'A'])[1], ambigua: false, errori_contenuto: '', errori_italiano: '' })) } };
    }
    const r = await base(m, o);
    if (r.j && Array.isArray(r.j.domande)) r.j.domande.forEach((d, i) => { if (d.t !== 'fill' && Array.isArray(d.o)) { const k = window._kn = (window._kn || 0) + 1; d.o = [1000.5 + k, 2 + k, 3 + k, 4 + k, 5 + k]; } });   // 09/12: numeri diversi a ogni domanda (stessa frase + stessa risposta = gemella, test/quiz_gemelle.py)
    return r; }; };
0
"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort()); ctx.add_init_script(MOCK_CERVELLO)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar')
    pg.evaluate("caricaStrumentiQuiz()"); pg.wait_for_function("() => typeof CodaQuiz !== 'undefined' && typeof CodaQuizRunner !== 'undefined'")
    pg.evaluate(NUMERI)
    a = pg.evaluate("""async () => { const acc = CodaQuiz.accountAttuale(); await CodaQuiz.svuotaTutto();
      const l = await CodaQuizRunner.creaDaTesto(acc, 'Il test del chi quadrato confronta frequenze osservate e attese: con 2 gradi di libertà e alfa 0,05 il valore critico è 5,99. Le frequenze attese devono essere almeno 5.', { quantita: 2, materia: 'Statistica', maxPerBatch: 2 }, 'numeri');
      const chiama = mockNumeri(), esiti = []; let r, k = 0;
      do { r = await CodaQuizRunner.avanza(acc, 'numeri', { chiama, soloLavori: [l.id] }); esiti.push(r.esito + (r.errore ? ':' + r.errore : '')); } while (r.esito === 'checkpoint' && ++k < 6);
      const x = (await CodaQuiz.lista(acc)).find(y => y.id === l.id);
      return { esiti, stato: x.stato, pronte: (x.risultati || []).length, opzioni: (x.risultati || []).map(d => (d.opzioni || []).map(o => typeof o)), errore: x.ultimoErrore || '' }; }""")
    ok(not any(e.startswith('rimandato') for e in a['esiti']) and not any('replace' in e for e in a['esiti']), 'A: nessun lotto rimandato per un errore di tipo (%s)' % a['esiti'])
    ok(a['stato'] == 'completato' and a['pronte'] == 2, 'A: l’unità si completa 2/2 con le opzioni numeriche (%s, %d, %s)' % (a['stato'], a['pronte'], a['errore'][:80]))
    ok(a['opzioni'] and all(t == ['string'] * 5 for t in a['opzioni']), 'A: nelle pronte le 5 opzioni sono testo (%s)' % a['opzioni'])
    ok(not pagina_err, 'B: nessun errore JS (%s)' % pagina_err[:2])
    b.close()

print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
