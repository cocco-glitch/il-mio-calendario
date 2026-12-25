"""U-052 I1 (11/12, R10): un solo selettore di libri. Prima ogni punto dell'app leggeva i libri da sé con un filtro suo
(6 filtri su 11 punti): un PDF senza id («non salvato», inutilizzabile) compariva nella coda e in Crea; il foglio Quiz del
piano confrontava la materia per uguaglianza esatta (codice «FIS» ≠ nome «Fisica»: mostrava i libri di tutte le materie);
il 📎 degli Appunti mostrava solo i 6 PDF più recenti (un libro vecchio non c'era). Ora una sola sorgente, `libriScelta`,
e un solo selettore, `campoLibro`: parte da una voce vuota, raggruppa per materia, in fondo «＋ Aggiungi un libro…» apre
l'unico ingresso della Biblioteca e il libro aggiunto diventa la scelta. Esempi di più materie, titoli in italiano e inglese."""
import os, re
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attesa

srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

def pdf(testo):
    flusso = 'BT /F1 14 Tf 72 720 Td (%s) Tj ET' % testo
    ogg = ['<< /Type /Catalog /Pages 2 0 R >>', '<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
           '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>',
           '<< /Length %d >>\nstream\n%s\nendstream' % (len(flusso), flusso), '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
    d = bytearray(b'%PDF-1.4\n'); off = []
    for i, o in enumerate(ogg, 1): off.append(len(d)); d.extend(('%d 0 obj\n%s\nendobj\n' % (i, o)).encode('latin-1'))
    x = len(d); d.extend(('xref\n0 %d\n0000000000 65535 f \n' % (len(ogg) + 1)).encode())
    for o in off: d.extend(('%010d 00000 n \n' % o).encode())
    d.extend(('trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(ogg) + 1, x)).encode())
    return bytes(d)

# Stato.salva aggiorna updatedAt: l'ordine d'inserimento è l'ordine «più recenti» (il vecchio per primo, la bozza per ultima)
# materia salvata a volte col codice, a volte col nome (com'è nei dati veri: Centro e FontiStudio scrivevano il nome)
DATI = """async () => {
  [['CHIM', 'Chimica generale'], ['FIS', 'Fisica'], ['BIO', 'Biologia'], ['STO', 'Storia antica']].forEach(([codice, nome]) => Stato.salva({ id: 'mat-' + codice, type: 'materia', updatedAt: 0, codice, nome }));
  const ind = [{ capitolo: '1 Introduzione', pagina: 1 }, { capitolo: '2 Metodi', pagina: 9 }, { capitolo: '3 Risultati', pagina: 20 }];
  const libri = [['lib-bio-old', 'Biology old edition', 'BIO', [{ nome: 'old.pdf', id: 'locale-old', versione: 'v1', pagine: 12 }]],
    ['lib-chim-org', 'Chimica organica', 'CHIM', [{ nome: 'org.pdf', id: 'locale-org', versione: 'v1', pagine: 40 }], ind],
    ['lib-fis-phys', 'Physics volume 1', 'Fisica', [{ nome: 'phys.pdf', id: 'locale-phys', versione: 'v1', pagine: 30 }]],
    ['lib-sto-ind', 'Storia antica (solo indice)', 'STO', [], ind],
    ...[1, 2, 3, 4, 5, 6].map(k => ['lib-bio-' + k, 'Biologia recente ' + k, 'BIO', [{ nome: 'b' + k + '.pdf', id: 'locale-b' + k, versione: 'v1', pagine: 10 }]]),
    ['lib-chim-bozza', 'Bozza senza file', 'CHIM', [{ nome: 'bozza.pdf' }]]];
  for (const [id, nome, materia, pdf, indice] of libri) {
    await Stato.salva({ id, type: 'libro', updatedAt: 0, nome, materia, fonte: 'auto', mappa: null, pdf, ...(indice ? { indice } : {}) }, true);
    await new Promise(r => setTimeout(r, 3));
  }
}"""
OPZIONI = "(s) => { const e = document.querySelector(s); return e ? { v: e.value, o: [...e.options].map(o => o.textContent), g: [...e.querySelectorAll('optgroup')].map(g => g.label) } : null; }"

def pulisci(pg):   # i dati restano nel database: si riparte da una pagina pulita
    pg.reload(); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => (Stato.tutti('libro').length >= 11)")

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT')
    pg = ctx.new_page(); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate(DATI)
    pg.wait_for_function("() => (Stato.tutti('libro').length >= 11)")

    # 1. Sorgente unica: materia del contesto in testa anche se il libro ha il nome e il contesto il codice
    r = pg.evaluate("() => typeof libriScelta === 'function' ? { fis: libriScelta({ materia: 'FIS' }).map(l => l.nome), ind: libriScelta({ serve: 'indice' }).map(l => l.nome), pdf: libriScelta().map(l => l.nome) } : null")
    ok(r is not None, 'una sola sorgente dei libri (libriScelta)')
    if r:
        ok(r['fis'][0] == 'Physics volume 1', 'materia «FIS» (codice) trova per primo il libro salvato con «Fisica» (nome): %s' % r['fis'][:2])
        ok('Bozza senza file' not in r['pdf'] and 'Storia antica (solo indice)' not in r['pdf'], 'senza PDF salvato il libro non si sceglie per i PDF')
        ok(sorted(r['ind']) == ['Chimica organica', 'Storia antica (solo indice)'], 'per l’indice: i libri con indice letto (%s)' % r['ind'])

    # 2. Coda quiz: niente PDF «non salvato», voce vuota in testa, «＋ Aggiungi un libro…» in fondo, gruppi per materia
    pg.evaluate("() => conStrumentiQuiz(() => CodaQuizUI.apri())")
    S = 'select[aria-label="Libro della Biblioteca da cui generare il quiz"]'
    pg.wait_for_selector(S, state='attached')
    o = pg.evaluate(OPZIONI, S)
    ok('Bozza senza file' not in o['o'], 'coda quiz: il libro con il PDF non salvato non compare (%d voci)' % len(o['o']))
    ok(o['v'] == '' and o['o'][-1] == '＋ Aggiungi un libro…', 'coda quiz: parte vuota e finisce con «＋ Aggiungi un libro…» (%s … %s)' % (o['o'][0], o['o'][-1]))
    ok(len(o['g']) >= 3, 'coda quiz: libri raggruppati per materia (%s)' % o['g'])
    # «＋ Aggiungi»: apre l'ingresso della Biblioteca, la scelta torna quella di prima, il libro aggiunto diventa la scelta
    sel = pg.locator(S)
    if '＋ Aggiungi un libro…' in o['o']:
        sel.select_option(label='Chimica organica')
        sel.select_option(label='＋ Aggiungi un libro…')
        pg.get_by_role('button', name=re.compile('Dal dispositivo')).last.wait_for(timeout=5000)
        ok(sel.input_value() == 'lib-chim-org', 'durante l’aggiunta la scelta resta quella di prima')
        pg.locator('.campo-materia select').last.select_option('FIS')
        with pg.expect_file_chooser(timeout=5000) as fc:
            pg.get_by_role('button', name=re.compile('Dal dispositivo')).last.click()
        fc.value.set_files(files=[{'name': 'Thermodynamics.pdf', 'mimeType': 'application/pdf', 'buffer': pdf('Thermodynamics')}])
        ok(attesa(lambda: pg.wait_for_function("(s) => { const e = document.querySelector(s); return e && e.selectedOptions[0] && e.selectedOptions[0].textContent === 'Thermodynamics'; }", arg=S, timeout=8000)),
           'il libro aggiunto dalla Biblioteca diventa la scelta del selettore (ora: %s)' % sel.input_value())
        ok(pg.evaluate("() => Stato.tutti('libro').filter(l => !l.deleted && l.nome === 'Thermodynamics' && l.materia === 'FIS').length") == 1, 'un solo libro nuovo, nella materia scelta')
    else:
        ok(False, 'coda quiz: manca «＋ Aggiungi un libro…»')
    pulisci(pg)

    # 3. Crea › Quiz: le fonti «libro» vengono dalla stessa sorgente (niente PDF non salvato)
    pg.evaluate("() => apriCrea('quiz')")
    pg.wait_for_selector('dialog[open] .voce-lista')
    testi = pg.evaluate("() => [...document.querySelectorAll('dialog[open] .voce-lista .voce-titolo')].map(x => x.textContent)")
    ok('Bozza senza file' not in testi and 'Biologia recente 6' in testi, 'Crea › Quiz: il libro con il PDF non salvato non compare (%s)' % testi[:7])
    pulisci(pg)

    # 4. Wizard del piano: stesso selettore, nessun libro scelto in silenzio, libri con indice compresi
    pg.evaluate("() => PianiAI.apri()")
    W = 'select[aria-label="Libro della Biblioteca del piano"]'
    pg.wait_for_selector(W, state='attached')
    o = pg.evaluate(OPZIONI, W)
    ok(o['v'] == '', 'wizard del piano: nessun libro scelto in partenza')
    ok('Storia antica (solo indice)' in o['o'] and 'Bozza senza file' not in o['o'], 'wizard del piano: c’è il libro con solo l’indice, non quello senza file')
    ok(o['o'][-1] == '＋ Aggiungi un libro…', 'wizard del piano: «＋ Aggiungi un libro…» in fondo')
    ok(pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), '360 px: niente scorrimento orizzontale')
    pulisci(pg)

    # 5. 📎 degli Appunti: anche un libro vecchio (oltre i 6 più recenti) si raggiunge
    pg.evaluate("() => { caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined').then(() => { window.__bibr = Biblioteca.perAppunti(); }); }")
    pg.wait_for_selector('dialog .bottoni button, dialog button', state='visible')
    voci = pg.evaluate("() => [...document.querySelectorAll('dialog button')].map(x => x.textContent.trim())")
    altro = next((v for v in voci if v.startswith('Un altro libro')), None)
    if altro:
        pg.get_by_role('button', name=altro).click()
        pg.wait_for_selector('select[aria-label="Libro"]', state='attached')
        o = pg.evaluate(OPZIONI, 'select[aria-label="Libro"]')
        ok('Biology old edition' in o['o'], '📎: il libro vecchio si sceglie da «Un altro libro…»')
    else:
        ok('Biology old edition' in voci, '📎: il libro vecchio è raggiungibile (voci: %s)' % voci[:8])
    ok(len(voci) <= 7, '📎: al massimo 6 scelte più Annulla nel dialogo (%d)' % len(voci))
    # 6. (25/12, D) due libri con lo stesso titolo si distinguono, sempre allo stesso modo: pagine, se no nome del file, se no il numero in ordine di id
    pulisci(pg)
    O = [['lib-o1', 'Storia moderna', 'STO', 'a.pdf', 120], ['lib-o2', 'Storia moderna', 'STO', 'b.pdf', 80], ['lib-o3', 'Handbook', 'BIO', 'handbook-2025.pdf', 50], ['lib-o4', 'Handbook', 'BIO', 'old notes.pdf', 50],
         ['lib-o7', 'Week 1', 'FIS', 'Week 1.pdf', 9], ['lib-o5', 'Week 1', 'FIS', 'Week 1.pdf', 9], ['lib-o6', 'Week 1', 'FIS', 'other.pdf', 9], ['lib-o8', 'Week 1 (2)', 'FIS', 'x.pdf', 9], ['lib-o9', 'Slides', 'CHIM', '1AbCdEfGhIjKlMnOpQrStUvWxYz012345', 0], ['lib-oa', 'Slides', 'CHIM', 'slides-due.pdf', 7], ['lib-ob', 'Unico', 'CHIM', 'c.pdf', 7]]
    pg.evaluate("async l => { for (const [id, nome, materia, file, pagine] of l) await Stato.salva({ id, type: 'libro', updatedAt: 0, nome, materia, fonte: 'auto', mappa: null, pdf: [{ nome: file, id: file.includes('.') ? 'locale-' + id : file, versione: 'v', ...(pagine ? { pagine } : {}) }] }); }", O)
    ETI = "() => { const s = campoLibro(libriScelta, ''); return Object.fromEntries([...s.options].filter(o => o.value.startsWith('lib-o')).map(o => [o.value, o.textContent])); }"
    e = pg.evaluate(ETI); atteso = {'lib-o1': 'Storia moderna · 120 pagine', 'lib-o2': 'Storia moderna · 80 pagine', 'lib-o3': 'Handbook · handbook-2025.pdf', 'lib-o4': 'Handbook · old notes.pdf', 'lib-o5': 'Week 1', 'lib-o6': 'Week 1 (3)', 'lib-o7': 'Week 1 (4)',
        'lib-o8': 'Week 1 (2)', 'lib-o9': 'Slides', 'lib-oa': 'Slides (2)', 'lib-ob': 'Unico'}
    ok(e == atteso, 'omonimi: pagine, poi nome del file, poi un numero libero (%s)' % {k: v for k, v in e.items() if atteso.get(k) != v})
    pg.evaluate("async () => { for (const id of ['lib-o5', 'lib-o9', 'lib-o2']) await Stato.salva({ ...Stato.prendi(id) }); }"); ok(pg.evaluate(ETI) == atteso, 'omonimi: aprendone uno l’ordine cambia, il nome no')
    ok(pg.evaluate("() => { const n = nomiLibri(['lib-o7', 'lib-ob'].map(id => Stato.prendi(id))), m = nomiLibri(['lib-o7', 'lib-o6'].map(id => Stato.prendi(id))); return [n(Stato.prendi('lib-o7')), m(Stato.prendi('lib-o7')), m(Stato.prendi('lib-o6'))]; }") == ['Week 1', 'Week 1 (4)', 'Week 1 (3)'], 'omonimi: da solo in elenco resta «Week 1»; in un altro elenco il numero è lo stesso')
    pg.evaluate("() => apriCrea('quiz')"); pg.wait_for_selector('dialog[open] .voce-lista'); t = pg.evaluate("() => [...document.querySelectorAll('dialog[open] .voce-lista .voce-titolo')].map(x => x.textContent)")
    ok('Week 1' in t and 'Slides' in t and 'Storia moderna · 80 pagine' in t and pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), 'omonimi: anche in Crea › Quiz, a 360 px (%s)' % t[:7]); pulisci(pg)
    pg.evaluate("() => { caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined').then(() => { window.__bibr = Biblioteca.perAppunti(); }); }"); pg.wait_for_selector('dialog button', state='visible'); t = pg.evaluate("() => [...document.querySelectorAll('dialog button')].map(x => x.textContent.trim())")
    ok({'Storia moderna · 80 pagine', 'Slides', 'Week 1'} <= set(t) and pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), 'omonimi: anche nel 📎 degli Appunti, a 360 px (%s)' % t); pulisci(pg)
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
