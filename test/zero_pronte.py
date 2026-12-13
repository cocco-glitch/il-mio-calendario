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
        # 13/12 (allineamento di FINALE.md): la coda dei piani con un'unità finita a 0 pronte non dice «Completato: 0 pronte»; con domande da
        # rivedere lo dice e rimanda lì. Avanza è simulato (esito «completato», nessuna domanda pronta)
        pg.evaluate("document.querySelectorAll('.visore, .foglio-sfondo, .foglio, .audio-pillola').forEach(v => v.remove())")
        pg.evaluate("""async t => { const acc = CodaQuiz.accountAttuale(); await CodaQuizRunner.creaDaTesto(acc, t, { quantita: 5, argomento: 'prova' }, 'zero-coda');
          window._fatto = 0; window._dr = 0; window._vero ||= CodaQuizRunner.avanza;
          CodaQuizRunner.avanza = async a => { const l = (await CodaQuiz.lista(a)).find(x => x.sorgente.tipo !== 'qcreato'); window._fatto++;
            return { esito: 'completato', lavoro: { ...l, stato: 'completato', risultati: [], rapportoQualita: { pronte: 0, daCorreggere: 0, daRivedere: window._dr } } }; };
          CodaQuizUI.apri(); }""", testo)
        for rivedere in (0, 2):
            pg.evaluate("dr => { window._dr = dr; window._prima = _fatto; document.querySelector('p.piccolo[role=status]').textContent = ''; }", rivedere)
            pg.get_by_role('button', name='Continua').first.click()
            pg.wait_for_function("() => _fatto > _prima && /\\.$/.test(document.querySelector('p.piccolo[role=status]').textContent)", timeout=8000)
            st = pg.evaluate("document.querySelector('p.piccolo[role=status]').textContent")
            ok('0 pronte' not in st and 'Completato' not in st and 'Nessuna domanda pronta' in st and (('2 da rivedere' in st) if rivedere else ('più pagine' in st)),
               '%s · coda, unità finita senza pronte (%d da rivedere): «%s»' % (nome, rivedere, st))
        pg.evaluate("() => { CodaQuizRunner.avanza = window._vero; }")
        # appunto senza definizioni e AI senza proposte: il messaggio dice cosa fare
        pg.evaluate("document.querySelectorAll('.visore, .foglio-sfondo, .foglio').forEach(v => v.remove())")
        pg.evaluate("""async t => { Spiega.chat = async () => ({ domande: [] }); await aiDomande({ id: 'z', titolo: 'prova', testo: t.split(' ').slice(0, 6).join(' ') }, () => {}); }""", testo)
        pg.wait_for_function("() => /Nessuna domanda (da questo testo|proposta)/.test(document.body.innerText)", timeout=5000)
        av = pg.evaluate("document.body.innerText")
        ok('Nessuna domanda da questo testo' in av and 'Nessuna domanda proposta.' not in av, '%s · appunto: 0 domande, il messaggio dice cosa fare' % nome)
        ctx.close()
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
raise SystemExit(1 if err else 0)
