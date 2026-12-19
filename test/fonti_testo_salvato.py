"""B1 + B2 (15/12/2026): testo dei libri salvato su Drive, usato dove il PDF non arriva, provato nella build vera dell'artefatto
(dist-artefatto/, rifatta qui) in Chromium a 360 px.
- A pagine scelte per lo studio con un PDF che il connettore non restituisce (oltre i 10 MB): «Controlla queste pagine» mostra il testo
    salvato delle pagine chieste; dopo «Conferma» il lettore mostra la pagina come testo (niente tela del PDF), dice a parole che il PDF
    non è arrivato, va alla pagina dopo e lo zoom ingrandisce il carattere; niente scorrimento orizzontale a 360 px.
- B stesso PDF senza testo salvato: l'errore dice dei 10 MB e dell'app del sito; nessuna pagina mostrata.
- C «I miei dati» (Spazio): «Leggibili anche in Claude: 1 su 2 libri (testo salvato su Drive).» con una sola ricerca su Drive.
- nessun errore JS.
Pagine di due materie e due lingue (fisiologia IT, economics EN). Servizi simulati al confine: Drive (cerca, scaricaTesto, api),
PdfCache.prendi (il PDF non arriva). Uso: python3 test/fonti_testo_salvato.py"""
import os, json, subprocess, hashlib
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attesa

QUI = os.path.dirname(os.path.abspath(__file__))
RAD = os.path.join(QUI, '..')
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto'))
URL = ruolo_url(base + 'index.html', 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

PAGINE = ['Il potenziale di riposo della membrana è di circa -70 mV.', 'Market equilibrium occurs where demand meets supply.',
          'La pompa sodio-potassio scambia 3 Na+ con 2 K+.']
MOD = '2026-12-01T10:00:00.000Z'
NOME = 'testo-pdfG-' + hashlib.sha256(MOD.encode()).hexdigest()[:8] + '.json'
TESTO = json.dumps({'formato': 'imc-testo-1', 'id': 'pdfG', 'modificato': MOD, 'parte': 0, 'parti': 1, 'da': 0, 'pagine': PAGINE})
FINTI = """async ([nome, testo]) => {
  await caricaFontiStudio(); await caricaFontiDrive();
  window.__f = { files: [{ id: 't1', name: nome, testo }], api: 0, aperture: 0 };
  Drive.cerca = async t => __f.files.filter(f => f.name.startsWith(t));
  Drive.scaricaTesto = async id => __f.files.find(f => f.id === id).testo;
  Drive.api = async (p, o) => { __f.api++; const t = /name contains '([^']*)'/.exec(o.query.q)[1]; return { files: __f.files.filter(f => f.name.includes(t)) }; };
  PdfCache.prendi = async () => { __f.aperture++; throw new Error('Drive non ha restituito il contenuto del file'); };
  const pdf = id => ({ nome: 'Manuale.pdf', id, versione: 'a'.repeat(64), pagine: 3, driveModificato: '""" + MOD + """' });
  for (const [id, p] of [['Guyton', 'pdfG'], ['Mankiw', 'pdfM']])
    Stato.salva({ id: FontiStudio.idLibro('Chimica', id), type: 'libro', updatedAt: 0, nome: id, materia: 'Chimica', fonte: 'auto', mappa: null, pdf: [pdf(p)] }, true);
}"""
APRI = "id => { const t = trovaScheda('C-3.1.1-1'); FontiStudioUI.apri(t.pk, t.m, t.micro, t.s, { libro: FontiStudio.idLibro('Chimica', id) }); }"

with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page(bypass_csp=True, viewport={'width': 360, 'height': 780}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => IN_ARTEFATTO && !!trovaScheda('C-3.1.1-1')")
    pg.evaluate(FINTI, [NOME, TESTO])

    # ---------- A. PDF oltre i 10 MB, testo salvato su Drive ----------
    pg.evaluate(APRI, 'Guyton')
    pg.get_by_label('Intervalli di pagine del PDF', exact=True).fill('2-3')
    pg.get_by_role('button', name='Controlla queste pagine', exact=True).click()
    pg.get_by_role('button', name='Conferma queste pagine', exact=True).wait_for()
    ant = pg.evaluate("() => [...document.querySelectorAll('[aria-label=\"Testo estratto da controllare\"] details')].map(d => d.textContent)")   # chiusi: textContent
    ok(len(ant) == 2 and PAGINE[1] in ant[0] and PAGINE[2] in ant[1], 'A «Controlla» mostra il testo salvato delle pagine 2 e 3: %s' % [x[:40] for x in ant])
    pg.get_by_role('button', name='Conferma queste pagine', exact=True).click()
    pg.wait_for_function("() => document.querySelector('[aria-label=\"Pagina PDF corrente\"]')?.textContent.startsWith('2 · ')")
    doc = pg.locator('.fonti-documento')
    ok(doc.locator('canvas').count() == 0 and PAGINE[1] in doc.inner_text(), 'A pagina 2 mostrata come testo, senza tela del PDF')
    ok('Il PDF non è arrivato' in doc.inner_text(), 'A detto a parole che il PDF non è arrivato')
    pg.get_by_role('button', name='Aumenta zoom PDF', exact=True).click()
    ok(attesa(lambda: pg.wait_for_function("() => document.querySelector('.fonti-documento .fonti-estratto')?.style.fontSize === '1.25em'")), 'A lo zoom ingrandisce il carattere (1.25em)')
    pg.get_by_role('button', name='Pagina successiva', exact=True).click()
    pg.wait_for_function("() => document.querySelector('[aria-label=\"Pagina PDF corrente\"]')?.textContent.startsWith('3 · ')")
    ok(PAGINE[2] in doc.inner_text(), 'A pagina successiva: testo della pagina 3')
    ok(pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth"), 'A niente scorrimento orizzontale a 360 px')
    if os.environ.get('FOTO'): doc.scroll_into_view_if_needed(); pg.screenshot(path=os.environ['FOTO'])
    # allineamento 1: «Verifica quello che hai studiato» legge le stesse pagine dal testo salvato (prima si fermava sul PDF)
    pg.get_by_role('button', name='Verifica quello che hai studiato', exact=True).click()
    pg.get_by_label('Minuti per la verifica', exact=True).wait_for(timeout=15000)
    ver = pg.locator('.studio-verifica').inner_text()
    ok('Drive non ha restituito' not in ver and '10 MB' not in ver, 'A1 la verifica si apre con il testo salvato (nessun errore del PDF)')
    ok(pg.evaluate("() => __f.aperture") >= 1, 'A1 il PDF è stato chiesto e non è arrivato (percorso del ripiego)')
    pg.get_by_role('button', name='Chiudi', exact=True).click()
    # allineamento 3: «Indice e ricerca nel manuale» cerca nel testo salvato quando il PDF non è sul dispositivo (due lingue)
    pg.evaluate(APRI, 'Guyton')
    pg.wait_for_function("() => document.querySelector('[aria-label=\"Pagina PDF corrente\"]')?.textContent.startsWith('3 · ')")
    for parola, pagina in (('equilibrium', 2), ('potassio', 3)):
        if not pg.get_by_label('Cerca nel manuale', exact=True).is_visible(): pg.get_by_text('Indice e ricerca nel manuale', exact=True).click()
        pg.get_by_label('Cerca nel manuale', exact=True).fill(parola)
        pg.get_by_role('button', name='Cerca nei PDF locali', exact=True).click()
        pg.wait_for_function("() => document.querySelector('.fonti-indice [role=status]')?.textContent.startsWith('Ricerca terminata:')")
        st = pg.locator('.fonti-indice [role=status]').inner_text()
        ris = pg.locator('.fonti-indice button').filter(has_text='Manuale.pdf · PDF').all_inner_texts()
        ok('3 pagine · 1 risultati' in st and 'testo salvato su Drive' in st and ris == ['Manuale.pdf · PDF %d' % pagina],
           'A3 ricerca «%s» nel testo salvato: %s · %s' % (parola, st[:120], ris))
    pg.get_by_role('button', name='Chiudi', exact=True).click()

    # ---------- B. PDF oltre i 10 MB senza testo salvato ----------
    pg.evaluate(APRI, 'Mankiw')
    pg.get_by_label('Intervalli di pagine del PDF', exact=True).fill('1-2')
    pg.get_by_role('button', name='Controlla queste pagine', exact=True).click()
    pg.wait_for_function("() => /10 MB/.test(document.querySelector('.fonti-prepara')?.textContent || '')")
    testo = pg.locator('.fonti-prepara').inner_text()
    ok('dal sito' in testo and 'Manuale.pdf' in testo, 'B errore spiegato: 10 MB, app del sito, nome del file')
    ok(pg.get_by_role('button', name='Conferma queste pagine', exact=True).is_hidden(), 'B nessuna conferma senza testo')
    pg.get_by_role('button', name='Chiudi', exact=True).click()

    # ---------- E. allineamento 4: lettore della Biblioteca con il PDF che non arriva → modalità testo ----------
    pg.evaluate("async () => { __f.aperture = 0; await caricaChunk('lettore.js', () => typeof Lettore !== 'undefined'); const l = Stato.prendi(FontiStudio.idLibro('Chimica', 'Guyton')); void Lettore.apri(l, l.pdf[0], 1); }")
    pg.wait_for_function("() => /^1 \\/ 3/.test(document.querySelector('.pdf-num')?.textContent || '')", timeout=15000)
    area = pg.locator('.lettore-area')
    ok(area.locator('canvas').count() == 0 and PAGINE[0] in area.inner_text() and 'Il PDF non è arrivato' in area.inner_text(), 'E lettore: pagina 1 come testo, detto a parole, senza tela')
    pg.locator('.visore button[aria-label="Pagina successiva"]').click()
    pg.wait_for_function("() => /^2 \\/ 3/.test(document.querySelector('.pdf-num').textContent)")
    ok(PAGINE[1] in area.inner_text(), 'E lettore: pagina successiva dal testo salvato')
    pg.get_by_role('button', name='Azioni del lettore').click()
    voci = pg.get_by_role('menuitem').all_inner_texts()
    ok('Cerca nel PDF' in voci and not any('OCR' in v for v in voci), 'E tendina: ricerca sì, OCR no (serve il PDF): %s' % voci)
    pg.get_by_role('menuitem', name='Cerca nel PDF').click()
    pg.get_by_label('Cerca nel PDF', exact=True).fill('potassio'); pg.keyboard.press('Enter')
    pg.locator('.lettore-voci button').first.wait_for(timeout=10000)
    ok(pg.locator('.lettore-voci button').first.inner_text().startswith('Pagina 3'), 'E ricerca nel testo salvato: pagina 3')
    ok(pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth"), 'E niente scorrimento orizzontale a 360 px')
    pg.locator('dialog.visore[open] .visore-testa').get_by_role('button', name='Chiudi', exact=True).click()

    # ---------- C. «I miei dati»: libri leggibili anche in Claude ----------
    pg.evaluate("async () => { __f.api = 0; await caricaChunk('spazio.js', () => typeof Spazio !== 'undefined'); const b = document.createElement('div'); b.id = 'prova-spazio'; document.body.append(b); await Spazio.disegna(b); }")
    pg.wait_for_function("() => /Leggibili anche in Claude/.test(document.getElementById('prova-spazio').textContent)")
    riga = pg.locator('#prova-spazio').get_by_text('Leggibili anche in Claude', exact=False).inner_text()
    ok(riga == 'Leggibili anche in Claude: 1 su 2 libri (testo salvato su Drive).', 'C riga in «I miei dati»: %s' % riga)
    ok(pg.evaluate("() => __f.api") == 1, 'C una sola ricerca su Drive')
    ok(not errs, 'nessun errore JS (%s)' % errs[:2])
    br.close()
srv.shutdown()
print('FALLITI: ' + str(len(err)) if err else 'TUTTO OK')
raise SystemExit(1 if err else 0)
