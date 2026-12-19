"""Scout B1 (19/12, SCOUT - 2026-12-19 1): primo quiz senza chiave AI da pagine di un PDF.
Percorso di Marco a 360×780, contesto nuovo: Crea › Quiz › Un argomento › Aggiungi PDF › pagine 1–2 › Genera il quiz › Leggi.
Prima «Leggi» mandava al lettore JSON il testo delle pagine («[p. 1] …», una «[») → «JSON non leggibile nemmeno dopo la riparazione».
Ora: domande dal testo senza AI, senza marcatori nella domanda e con la pagina nella citazione; un JSON vero passa ancora dal lettore."""
import json, os, tempfile
from playwright.sync_api import sync_playwright
from comune import servi, pdf_testo

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.join(QUI, '..', 'dist'))
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
# due pagine con frasi di definizione (biologia, come il PDF dello scout: testo vero, niente OCR)
PDF = os.path.join(tempfile.mkdtemp(), 'Neuroscienze.pdf')
open(PDF, 'wb').write(bytes(pdf_testo([
    ['Il neurone e la cellula che trasmette i segnali nervosi nel corpo.', 'La sinapsi e la giunzione tra due neuroni che comunicano.',
     'Il dendrite e il prolungamento che riceve i segnali da altri neuroni.'],
    ['La mielina e la guaina che isola gli assoni e accelera i segnali.', 'Il neurotrasmettitore e la molecola che attraversa la sinapsi.',
     'La corteccia cerebrale elabora le informazioni sensoriali e motorie.']])))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={'width': 360, 'height': 780}, is_mobile=True, has_touch=True).new_page()
    pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    ok(pg.evaluate("() => !IA.unaChiave"), 'nessuna chiave AI (utente nuovo)')
    pg.evaluate("() => conCrea(() => Crea.apri('quiz'))")
    pg.locator('.voce-lista', has_text='Un argomento').first.click()
    pg.locator('dialog input').fill('Neuroni'); pg.get_by_role('button', name='Avanti', exact=True).click()
    pg.locator('.qp .voce-lista', has_text='Aggiungi PDF').click()
    pg.get_by_role('button', name='Dal dispositivo', exact=True).wait_for()
    pg.locator('.qp input[type=file]').set_input_files(PDF)
    pg.get_by_label('Dalla pagina', exact=True).wait_for(timeout=20000)
    # R1 (scout 19/12 n. 2): il PDF si legge in meno di un secondo, ma «Leggo 1 PDF…» restava per sempre sotto la scelta delle pagine
    st = pg.locator('.qp [role=status]').inner_text()
    ok('Leggo' not in st, 'letto il PDF, la scritta «Leggo 1 PDF…» sparisce (%r)' % st)
    pg.get_by_label('Dalla pagina', exact=True).fill('1'); pg.get_by_label('Alla pagina', exact=True).fill('2')
    pg.get_by_role('button', name='Avanti', exact=True).click()
    pg.get_by_role('button', name='Genera il quiz', exact=True).click()
    # senza chiave «Genera il quiz» apre «Scrivi o importa domande» con il testo delle pagine già incollato
    leggi = pg.locator('.cql-leggi'); leggi.wait_for(timeout=20000)
    testo = pg.get_by_label('Domande in JSON o testo').input_value()
    ok(testo.startswith('[p. 1]') and '[p. 2]' in testo and 'neurone' in testo, 'testo delle pagine 1–2 precompilato con i marcatori: %s' % testo[:60])
    leggi.click()
    pg.wait_for_function("() => (document.querySelectorAll('.cql-domanda').length > 0 || document.body.innerText.includes('JSON non leggibile'))", timeout=20000)
    corpo = pg.evaluate("() => document.body.innerText")
    ok('JSON non leggibile' not in corpo, 'niente più «JSON non leggibile nemmeno dopo la riparazione»')
    dom = pg.evaluate("() => [...document.querySelectorAll('.cql-domanda label span')].map(e => e.textContent)")
    ok(len(dom) >= 3, 'domande dal testo, senza AI: %d (%s)' % (len(dom), dom[:3]))
    ok(all('[p.' not in q and not q.lstrip('Completa: «').startswith(('1]', '2]')) for q in dom), 'nessun marcatore di pagina nelle domande')
    ok('domande dal testo, senza AI' in corpo, 'lo dice: «N domande dal testo, senza AI»')
    ok(pg.evaluate("() => document.scrollingElement.scrollWidth <= 360 && [...document.querySelectorAll('.cql-domanda')].every(e => e.scrollWidth <= e.clientWidth + 1)"), '360 px: niente scorrimento orizzontale')
    pg.screenshot(path=os.path.join(tempfile.gettempdir(), 'scout-b1-360.png'))
    # salvataggio: le citazioni tengono la pagina del libro
    pg.locator('.cql-salva').click()
    pg.wait_for_function("() => Stato.tutti('qcreato').some(q => !q.deleted && q.domande.length)", timeout=15000)
    cit = pg.evaluate("() => Stato.tutti('qcreato').find(q => !q.deleted && q.domande.length).domande.map(d => ((d.cit || [])[0] || {}).f || '')")
    ok(cit and all(f in ('p. 1', 'p. 2') for f in cit), 'citazioni con la pagina del PDF: %s' % cit)
    # un JSON vero (array e oggetto) passa ancora dal lettore JSON
    pg.wait_for_selector('dialog.visore[data-titolo="Neuroni"] #qz-ans', timeout=15000)   # «Salva e apri» apre il quiz: si chiude prima di continuare
    pg.evaluate("() => { document.querySelectorAll('.visore, .foglio-sfondo, dialog').forEach(x => x.remove()); CreaQuiz.leggero({ titolo: 'JSON' }); }")
    for nome, js in (('array', [{'q': 'Che cosa isola gli assoni?', 'o': ['La mielina', 'Il dendrite', 'La sinapsi']}]),
                     ('oggetto', {'domande': [{'q': 'Dove si incontrano due neuroni?', 'o': ['Nella sinapsi', 'Nel nucleo', 'Nella mielina']}]})):
        pg.get_by_label('Domande in JSON o testo').fill('Ecco il quiz:\n```json\n' + json.dumps(js, ensure_ascii=False) + '\n```')
        n0 = pg.locator('.cql-domanda').count(); pg.locator('.cql-leggi').click()
        pg.wait_for_function("(n) => document.querySelectorAll('.cql-domanda').length > n", arg=n0, timeout=10000)
        q = pg.locator('.cql-domanda label span').last.inner_text()
        ok(q == (js[0] if nome == 'array' else js['domande'][0])['q'], 'JSON %s dopo un preambolo e in ```json → letto come JSON (%s)' % (nome, q))
    b.close()
srv.shutdown()
if err: print('\n'.join('FAIL ' + e for e in err)); raise SystemExit(1)
print('TUTTO OK')
