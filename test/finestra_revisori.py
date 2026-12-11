"""Variante L, blocco 1 (11/12/2026, docs/architettura/quiz-variante-L.md): B e C nel percorso vero della coda, in Chromium, con il cervello finto.
Prima il revisore cieco e quello delle correzioni leggevano tutto il testo del lotto; ora leggono le frasi citate ± 2 (perRevisori in
src/su-richiesta/07-cervelloquiz.ts). La scrittura di sole multiple non porta più regole e chiavi dei completamenti (C).
⭐ Universalità: una fonte di biologia in italiano e una di economia in inglese, stesse attese (solo frasi e pagine).
- A: domande pronte come prima (la finestra non cambia l'esito).
- B: il cieco e le correzioni leggono la frase citata e le 2 dopo, non la decima frase del lotto; FONTI più corte del testo intero.
- C: imc-quiz-finestra = 'no' (braccio A del collaudo) → i revisori leggono di nuovo tutto il testo del lotto.
- D: il prompt di scrittura di sole multiple non ha la regola né le chiavi dei completamenti; ha ancora le regole delle multiple.
- E: nessun errore JS. Servizi simulati: fornitore AI (test/mock_cervello.py, che cita la prima frase della fonte), nessuna rete."""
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

def testo(prima, tema):
    return prima + ' ' + ' '.join('%s sentence number %d carries enough words to be numbered by the engine.' % (tema, i) for i in range(1, 15))
FONTI = [('Biologia', testo('La membrana plasmatica è formata da un doppio strato di fosfolipidi con proteine integrali.', 'Membrana')),
         ('Economics', testo('The law of demand states that quantity demanded falls when the price of a good rises.', 'Demand'))]
REGISTRA = """() => { window._p = { cieco: '', corr: '', gen: '' }; const base = mockCervello({ prov: 'mock' });
  window._chiama = async (m, o) => { const s = m[0].content, u = m[1].content;
    if (s.includes('revisore delle correzioni')) _p.corr = u.split('\\nFONTI:\\n')[1] || ''; else if (s.includes('revisore')) _p.cieco = u.split('\\n\\nFONTI:\\n')[1] || ''; else _p.gen = m.map(x => x.content).join('\\n');
    return base(m, o); }; }"""
GIRO = """async ([materia, testo, fin]) => { const acc = CodaQuiz.accountAttuale(); await CodaQuiz.svuotaTutto();
  fin ? localStorage.setItem('imc-quiz-finestra', fin) : localStorage.removeItem('imc-quiz-finestra');
  const l = await CodaQuizRunner.creaDaTesto(acc, testo, { quantita: 2, materia, maxPerBatch: 2 }, 'fin-' + materia + fin);
  let r, k = 0; do { r = await CodaQuizRunner.avanza(acc, 'fin', { chiama: _chiama, soloLavori: [l.id] }); } while (r.esito === 'checkpoint' && ++k < 3);
  const x = (await CodaQuiz.lista(acc)).find(y => y.id === l.id);
  return { pronte: (x.risultati || []).length, sospese: (x.revisioni || []).map(s => (s.motivi || []).join(' · ')), cit: (x.risultati || []).map(d => (d.citazioni || []).map(c => c.t || c)), ..._p }; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort()); ctx.add_init_script(MOCK_CERVELLO)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar')
    pg.evaluate("caricaStrumentiQuiz()"); pg.wait_for_function("() => typeof CodaQuiz !== 'undefined' && typeof CodaQuizRunner !== 'undefined'")
    pg.evaluate(REGISTRA)
    for materia, t in FONTI:
        frasi = [s.strip() for s in t.replace('. ', '.\n').split('\n') if len(s.strip()) > 20]
        r = pg.evaluate(GIRO, [materia, t, ''])
        citata = r['cit'][0][0] if r['cit'] and r['cit'][0] else ''
        ok(r['pronte'] == 2 and citata == frasi[0], 'A %s: 2 pronte con la prima frase citata (%d, %s, %s)' % (materia, r['pronte'], citata[:40], r['sospese']))
        for nome in ('cieco', 'corr'):
            f = r[nome]
            ok(all(x in f for x in frasi[:3]) and not any(x in f for x in frasi[3:]) and len(f) < len(t) / 3,
               'B %s · %s: frase citata ± 2 e niente oltre (%d car su %d del lotto; decima frase %s)' % (materia, nome, len(f), len(t), 'presente' if frasi[9] in f else 'assente'))
        a = pg.evaluate(GIRO, [materia, t, 'no'])
        ok(a['pronte'] == 2 and all(frasi[9] in a[n] and frasi[-1] in a[n] for n in ('cieco', 'corr')), "C %s: 'no' → i revisori leggono tutto il lotto (%d e %d car)" % (materia, len(a['cieco']), len(a['corr'])))
        g = r['gen']
        ok('Completamenti (t:"fill"' not in g and 'Per i completamenti' not in g and '"a","show"' not in g and 'CORRETTA È SEMPRE LA PRIMA' in g and '"ew" (solo mcq) = 4 testi' in g,
           'D %s: scrittura di sole multiple senza le regole dei completamenti (%d car)' % (materia, len(g)))
    ok(not pagina_err, 'E: nessun errore JS (%s)' % pagina_err[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
