"""FINALE.md (notte 10→11/12, collaudo a corpus con seme 332; 12/12): se il motore scarta tutte le domande (qui: le citazioni sono il riquadro
degli obiettivi della sezione, che non afferma fatti) la pillola di Crea quiz diceva «0/5 pronte — Apri» e «Apri» non apriva niente.
Ora dice che non c'è nessuna domanda valida e offre Riprova e Chiudi, senza «Apri». Testi di due materie e due lingue.
Servizi simulati: cervello finto (mock_cervello, cita la prima frase delle fonti); rete esterna chiusa.
Uso: PYTHONPATH=test python3 test/zero_pronte.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi
from mock_cervello import MOCK_CERVELLO

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

TESTI = {
  'farmacologia EN': ('36.7 Phosphodiesterase 5 Inhibitors LEARNING OUTCOMES By the end of this section, you should be able to: identify the characteristics '
                      'of phosphodiesterase 5 inhibitor drugs used to treat erectile dysfunction and explain their indications and adverse reactions. '
                      'Sildenafil inhibits phosphodiesterase type 5 and increases blood flow to the penis.'),
  'chimica IT': ('6.4 La solubilità Al termine di questo paragrafo sarai in grado di descrivere i fattori che influenzano la solubilità di un soluto in un solvente '
                 'e di spiegare il ruolo della temperatura e della pressione. La solubilità di un gas in un liquido aumenta con la pressione del gas.'),
}
PILLOLA = "() => { const p = document.querySelector('.audio-pillola'); return p ? { testo: p.innerText, pulsanti: [...p.querySelectorAll('button')].map(b => b.getAttribute('aria-label') || b.textContent.trim()), giro: !!p.querySelector('.audio-giro'), larga: p.getBoundingClientRect().right <= innerWidth + 1 } : null; }"

with sync_playwright() as p:
    b = p.chromium.launch()
    for nome, testo in TESTI.items():
        ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT')
        ctx.add_init_script(MOCK_CERVELLO)
        ctx.route('https://**/*', lambda r: r.abort())
        pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
        pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
        pg.evaluate("""async () => { await caricaStrumentiQuiz(); await CodaQuiz.svuotaTutto(); IA.impostaChiave('groq', 'gsk_' + 'x'.repeat(48));
          const m = mockCervello({}); IA.chiedi = (msg, fase, o) => m(msg, { ...(o || {}), fase }); }""")
        pg.evaluate("t => CreaQuiz.avvia({ argomento: 'prova', materia: 'Prova', cosa: 'mcq', extra: '', nMcq: 5, nFill: 0, fonti: [], testoIncollato: t })", testo)
        pg.wait_for_function("() => { const p = document.querySelector('.audio-pillola'); return p && !p.querySelector('.audio-giro'); }", timeout=90000)
        s = pg.evaluate(PILLOLA)
        n = pg.evaluate("() => (Stato.tutti('qcreato').pop() || { domande: [] }).domande.length")
        ok(n == 0, '%s · premessa: nessuna domanda valida (%d)' % (nome, n))
        ok('Nessuna domanda valida' in s['testo'], '%s · la pillola dice che non ci sono domande valide (%s)' % (nome, s['testo'].replace('\n', ' | ')))
        ok(not any('Apri' in x for x in s['pulsanti']) and not pg.locator('.audio-fine').count(), '%s · niente «Apri» su un quiz vuoto (%s)' % (nome, s['pulsanti']))
        ok('Riprova' in s['pulsanti'] and 'Chiudi' in s['pulsanti'], '%s · azioni: Riprova e Chiudi (%s)' % (nome, s['pulsanti']))
        ok(s['larga'], '%s · la pillola sta nello schermo a 360 px' % nome)
        ctx.close()
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
raise SystemExit(1 if err else 0)
