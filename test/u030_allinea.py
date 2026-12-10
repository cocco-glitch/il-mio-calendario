"""U-030 allineamento (A1, A4): chi legge le domande passa dalla facciata ArchivioQuiz invece di conoscere gli archivi uno per uno.
- A1 «Quiz da rifare»: una domanda di un pacchetto nascosta dall'utente (modq nascosta) non conta più tra le dovute.
  Prima contava (la lista grezza del pacchetto la conteneva) ma il quiz che si apriva non l'aveva: conta ≠ quiz, come U-077.
- A4 padronanza del libro (mappa NB-2): contano anche le domande dei pacchetti importati che citano le pagine del libro, non solo
  quelle dei quiz creati in app. Servizi simulati: nessuno (tutto locale, ospite)."""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

PREPARA = """() => { const dom = (id, cit) => ({ id, sk: 'IMC-ua-1', t: 'mcq', lv: 'Applicativo', q: 'Domanda ' + id, o: ['a', 'b', 'c', 'd', 'e'], e: '', ...(cit ? { cit: [{ t: 'frase', f: cit }] } : {}) });
  const out = [Stato.salva({ id: 'bq-IMC-ua-1', type: 'bancaimc', updatedAt: 0, sk: 'IMC-ua-1', pk: 'imc-ua', domande: [dom('ua-1'), dom('ua-2'), dom('ua-3', 'manuale.pdf, p. 6')] }, true),
    Stato.salva({ id: 'mq-ua-2', type: 'modq', updatedAt: 0, qid: 'ua-2', sk: 'IMC-ua-1', nascosta: true }, true),
    Stato.salva({ id: 'lb-ua', type: 'libro', updatedAt: 0, nome: 'Manuale UA', materia: 'Biologia', fonte: 'nessuna', mappa: null,
      indice: [{ capitolo: '1.1 Uno', pagina: 1 }, { capitolo: '1.2 Due', pagina: 5 }], pdf: [{ nome: 'manuale.pdf', id: 'locale-ua', versione: 'v1', pagine: 20 }] }, true)];
  for (const [id, n, k] of [['ua-1', 2, 1], ['ua-2', 2, 1], ['ua-3', 4, 1]])
    out.push(Stato.salva({ id: 'sq-' + id, type: 'statq', updatedAt: 0, sk: 'IMC-ua-1', n, ok: k, ultima: '2026-12-01', esito: false, neuro: { due: '2026-01-01' } }, true));
  return Promise.all(out); }"""

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 360, 'height': 800})
    pagina_err = []; pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate(PREPARA)
    # A1
    dov = pg.evaluate("() => QuizRifare.dovute().map(s => s.id).filter(x => x.startsWith('sq-ua-')).sort()")
    ok(dov == ['sq-ua-1', 'sq-ua-3'], 'A1: la domanda nascosta del pacchetto non è tra le dovute (%s)' % dov)
    q = pg.evaluate("async () => (await QuizRifare.domande(10)).domande.map(d => d.id).filter(x => x.startsWith('ua-')).sort()")
    ok(q == ['ua-1', 'ua-3'], 'A1: il quiz da rifare ha le stesse domande della conta (%s)' % q)
    # A4
    pg.evaluate("() => caricaChunk('mappa-concetti.js', () => typeof MappaConcetti !== 'undefined')")
    st = pg.evaluate("() => [...MappaConcetti.padronanza(Stato.prendi('lb-ua')).entries()].map(([i, s]) => [i, typeof s === 'string' ? s : s.stato || JSON.stringify(s)])")
    d = dict(st)
    ok(d.get(1) == 'da_studiare', 'A4: «1.2 Due» (pp. 5–) da studiare per la domanda importata che cita p. 6, 1 giusta su 4 (%s)' % st)
    ok(d.get(0, 'non_verificato') == 'non_verificato', 'A4: «1.1 Uno» resta non verificato (%s)' % st)
    ok(not pagina_err, 'nessun errore JS: %s' % pagina_err[:3])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
sys.exit(1 if err else 0)
