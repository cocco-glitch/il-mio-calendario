"""R-8.2 (SCOUT 8, 20/12): nel lettore di un libro senza corrispondenza delle pagine (numero stampato ↔ pagina del file) le voci
dell'indice erano disabilitate ma colorate come link, senza un perché. Ora sono grigie e non toccabili (colore, peso, cursore),
una riga dice perché, collegata alle voci con aria-describedby, e dice come crearla: si calcola da sola dal PDF aperto (U-204), e le
voci si attivano senza riaprire il pannello; se il PDF non ha numeri leggibili, si crea in Obiettivo → Fonti → ⚙️ Pagine.
R-11.1 (SCOUT 11, 20/12): le voci hanno già il loro numero («1 Il neurone»), la lista non ne aggiunge un secondo («1. 1 Il neurone»).
Regola sulla struttura del libro, uguale per ogni lingua e materia: un caso IT (storia) e uno EN (law). 360×780, build artefatto, 0 token."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, pdf_testo, ai_libri

QUI = os.path.dirname(os.path.abspath(__file__))
RAD = os.path.abspath(os.path.join(QUI, '..'))
DIST = os.environ.get('IMC_TEST_DIST_ARTEFATTO', os.path.join(RAD, 'dist-artefatto'))
if not os.environ.get('IMC_TEST_DIST_ARTEFATTO'):
    assert os.system('cd "%s" && node build-artefatto.mjs >/dev/null' % RAD) == 0, 'build artefatto fallita'
srv, _ = servi(os.path.abspath(DIST))
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
SENZA = bytes(pdf_testo([['Testo di prova senza numero.'] for _ in range(8)]))
CON = bytes(pdf_testo([['Text of the test page.', str(i + 10)] for i in range(8)]))   # numeri stampati 10–17: la misura li trova
LIBRO = """async ([id, nome, a, indice]) => {
  document.querySelectorAll('.visore, .foglio-sfondo, .aiuto, dialog').forEach(x => x.remove());
  await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined'); await caricaFontiStudio();
  await PdfCache.conserva('locale-' + id, new Uint8Array(a), 'v1');
  const l = { id, type: 'libro', updatedAt: Date.now(), nome, materia: '', fonte: 'auto', mappa: null, indice, indicePdf: 'locale-' + id,
    pdf: [{ versione: 'v1', nome: id + '.pdf', id: 'locale-' + id, pagine: 8 }] };
  await Stato.salva(l, true); if (typeof BibliotecaPagina !== 'undefined') BibliotecaPagina.stato.libro = ''; vai('biblioteca'); }"""
VOCI = """() => [...document.querySelectorAll('.lettore-voci li button')].map(b => { const s = getComputedStyle(b);
  return { off: b.disabled, col: s.color, peso: s.fontWeight, cur: s.cursor, desc: b.getAttribute('aria-describedby') }; })"""
# R-11.1: un solo numero, quello del titolo; voci allineate al bordo del pannello come .bib-indice
NUMERO = """() => { const o = document.querySelector('.lettore-voci'), s = getComputedStyle(o), li = o.querySelector('li');
  return { lista: s.listStyleType, sx: s.paddingLeft, marcatore: getComputedStyle(li, '::marker').content, testo: li.innerText.trim() }; }"""
COLORI = """() => { const t = document.createElement('span'); document.body.append(t); const c = v => { t.style.color = 'var(' + v + ')'; return getComputedStyle(t).color; };
  const r = { muto: c('--muto'), link: c('--accento-testo') }; t.remove(); return r; }"""
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

def apri_lettore(pg, id, tit, pdf, indice):
    pg.evaluate(LIBRO, [id, tit, list(pdf), indice])
    ai_libri(pg, tit); pg.locator('.bib-apri', has_text=tit).first.click(); pg.wait_for_selector('.bib-dettaglio')
    pg.locator('.bib-dettaglio .segmenti button', has_text='Indice').click(); pg.wait_for_selector('.bib-indice li')
    pg.locator('.bib-arg').first.click()
    pg.wait_for_selector(".pdf-num", timeout=30000); pg.wait_for_function("() => / \\/ 8/.test(document.querySelector('.pdf-num').textContent)", timeout=30000)
    pg.locator('button[aria-label="Azioni del lettore"]').click()
    pg.locator('.tendina-menu button', has_text='Indice').click()
    pg.wait_for_selector('.lettore-voci li')

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={'width': 360, 'height': 780}, is_mobile=True, has_touch=True).new_page()
    pg.on('pageerror', lambda e: err.append(str(e)))
    pg.add_init_script("window.claude = { use: async () => null };")
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.evaluate("() => { window.__aiutiAuto = false; }")
    col = pg.evaluate(COLORI)
    # 1. IT, PDF senza numeri di pagina: la misura non trova nulla → voci grigie, perché e dove crearla
    apri_lettore(pg, 'r82it', 'Storia R82', SENZA, [{'capitolo': 'Capitolo 1 Roma', 'pagina': 1}, {'capitolo': 'Capitolo 2 Bisanzio', 'pagina': 5}])
    pg.wait_for_function("() => /Fonti/.test((document.querySelector('#lt-perche') || {}).textContent || '')", timeout=30000)
    v = pg.evaluate(VOCI)
    ok(v and all(x['off'] for x in v), 'IT: voci non toccabili senza corrispondenza (%d)' % len(v))
    ok(all(x['col'] == col['muto'] and x['col'] != col['link'] for x in v), 'IT: grigie, non del colore dei link (%s, link %s)' % (v[0]['col'] if v else None, col['link']))
    ok(all(x['peso'] == '400' and x['cur'] == 'default' for x in v), 'IT: peso normale e cursore non da link (%s)' % [(x['peso'], x['cur']) for x in v])
    ok(all(x['desc'] == 'lt-perche' for x in v), 'IT: ogni voce ferma rimanda alla riga del perché (aria-describedby)')
    t = pg.locator('#lt-perche').inner_text()
    ok('corrispondenza delle pagine' in t and 'Fonti' in t and 'Pagine' in t, 'IT: la riga dice perché e dove crearla («%s»)' % t)
    ok(pg.locator('#lt-perche').is_visible(), 'IT: la riga è visibile a 360 px')
    m = pg.evaluate(NUMERO)
    ok(m['lista'] == 'none' and m['sx'] == '0px' and m['marcatore'] in ('none', 'normal', ''), 'IT: un solo numero nella voce «%s», senza il numero della lista (%s)' % (m['testo'], m))
    ok(pg.evaluate("() => document.scrollingElement.scrollWidth <= 360"), '360 px: niente scorrimento orizzontale')
    pg.screenshot(path=os.path.join(QUI, 'artifacts', 'r82_lettore.png'))
    pg.keyboard.press('Escape')
    pg.evaluate("() => document.querySelectorAll('.visore, .foglio-sfondo, dialog').forEach(x => x.remove())")
    # 2. EN, PDF con i numeri stampati: la misura in sottofondo crea la corrispondenza → le voci si attivano da sole
    apri_lettore(pg, 'r82en', 'Law R82', CON, [{'capitolo': 'Unit 1 Contracts', 'pagina': 10}, {'capitolo': 'Unit 2 Torts', 'pagina': 14}])
    pg.wait_for_function("() => { const b = [...document.querySelectorAll('.lettore-voci li button')]; return b.length && b.every(x => !x.disabled); }", timeout=30000)
    v = pg.evaluate(VOCI)
    ok(all(not x['off'] and x['col'] == col['link'] for x in v), 'EN: con la corrispondenza calcolata le voci sono link attivi')
    ok(pg.locator('#lt-perche').count() == 0, 'EN: nessuna riga di perché quando le voci si aprono')
    m = pg.evaluate(NUMERO)
    ok(m['lista'] == 'none' and m['sx'] == '0px' and m['marcatore'] in ('none', 'normal', ''), 'EN: un solo numero nella voce «%s», senza il numero della lista (%s)' % (m['testo'], m))
    pg.locator('.lettore-voci li button', has_text='Torts').click()
    pg.wait_for_function("() => /^5 \\/ 8/.test((document.querySelector('.pdf-num') || {}).textContent || '')", timeout=15000)
    n = pg.locator('.pdf-num').inner_text()
    ok(n.startswith('5 / 8'), 'EN: «Unit 2 Torts» (p. 14) apre la pagina 5 del file (%s)' % n)
    b.close()
srv.shutdown()
if err: print('\n'.join('FAIL ' + e for e in err)); raise SystemExit(1)
print('TUTTO OK')
