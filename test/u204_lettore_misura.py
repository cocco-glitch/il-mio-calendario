"""R10 U-204, allineamento 4 (scelte dell'utente 11/12): il lettore misura da solo, in sottofondo, le pagine stampate di un
libro senza mappa (mai misurato, o con la mappa sospesa da una versione nuova del PDF), sul PDF già aperto, senza domande e a
0 token, e salva con MappaLibro.conMisura. Lo dice solo il contatore (aria-live): «6 / 14» diventa «6 / 14 · p. 4».
1. Fisica (italiano), mai misurata: dopo la prima pagina il contatore mostra la pagina stampata; misura e firma salvate.
2. Cell Biology (inglese), versione nuova con la stessa numerazione: la misura del lettore riprende da sola l'ancora sospesa.
3. Storia (italiano), PDF senza numeri stampati: niente mappa, niente avvisi né errori, contatore invariato.
4. Guardie: «Scelgo io le pagine» (fonte «nessuna») e un secondo PDF del libro che non è quello della mappa non si misurano.
360 px; servizi simulati: nessuno (PDF generati, nessuna AI né Drive)."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
srv.RequestHandlerClass.log_message = lambda *a: None
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
ns = {}; src = open(os.path.join(QUI, 'bib_indice.py'), encoding='utf-8').read(); exec(src[src.index('def pdf('):src.index('CON = pdf(')], ns); pdf = ns['pdf']

IND_FIS = ['Indice', 'Capitolo 1 Cinematica ..... 1', '1.1 Moto rettilineo ..... 2', 'Capitolo 2 Dinamica ..... 6']
CORPO = ['Cinematica', 'Moto rettilineo', 'velocita media', 'Moto circolare', 'periodo e frequenza', 'Dinamica', 'Leggi di Newton', 'forza e massa', 'Lavoro', 'energia cinetica', 'potenza']
FIS = pdf([['Fisica'], IND_FIS] + [['Capitolo %d  Fisica' % (1 if k < 6 else 2), t, 'testo della pagina', str(k)] for k, t in enumerate(CORPO, 1)])
IND_BIO = ['Contents', 'Chapter 1 Cells ..... 1', '1.1 The plasma membrane ..... 2', 'Chapter 2 Genetics ..... 6']
BCORPO = ['Cells', 'The plasma membrane', 'lipid bilayer', 'The nucleus', 'nuclear envelope', 'Genetics', 'DNA replication', 'helicase', 'Transcription', 'RNA polymerase', 'promoter']
BIO1 = pdf([['Cell Biology'], IND_BIO] + [['Chapter %d  Cell Biology' % (1 if k < 6 else 2), t, 'page text', str(k)] for k, t in enumerate(BCORPO, 1)])
BIO2 = pdf([['Cell Biology'], IND_BIO] + [['Chapter %d  Cell Biology' % (1 if k < 6 else 2), t, 'page text, second printing', str(k)] for k, t in enumerate(BCORPO, 1)])
ECO = pdf([['Economia'], IND_FIS] + [['Capitolo %d  Economia' % (1 if k < 6 else 2), t, 'testo di economia', str(k)] for k, t in enumerate(CORPO, 1)])
STO = pdf([['Storia'], ['Il Medioevo'], ['I comuni', 'testo senza numeri'], ['Le signorie', 'testo senza numeri'], ['Il Rinascimento', 'testo senza numeri']])
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
AGGIUNGI = """async ([id, mat, nome, file, a]) => { document.querySelectorAll('.visore, .foglio-sfondo, dialog').forEach(x => x.remove());
  await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined'); await caricaFontiStudio();
  await caricaChunk('biblioteca-ui.js', () => typeof BibliotecaUI !== 'undefined');
  await BibliotecaUI.daDispositivo([new File([new Uint8Array(a)], file)], mat, '', () => true, { id, nome, materia: mat });
  return JSON.parse(JSON.stringify(Stato.prendi(id))); }"""
# apre il lettore e aspetta (max 8 s) che il contatore mostri la pagina stampata; restituisce [contatore, aria-live, record]
LEGGI = """async ([id, i, pag, attesa]) => { await caricaChunk('lettore.js', () => typeof Lettore !== 'undefined'); const l = Stato.prendi(id);
  await Lettore.apri(l, l.pdf[i], pag); const num = () => (document.querySelector('.pdf-num') || {}).textContent || '';
  for (let k = 0; k < attesa * 10 && !/ · p\\. /.test(num()); k++) await new Promise(r => setTimeout(r, 100));
  const t = num(), live = document.querySelector('.pdf-num').getAttribute('aria-live'); return [t, live]; }"""
CHIUDI = "() => { document.querySelectorAll('.visore').forEach(x => x.remove()); }"
rec = lambda pg, id: pg.evaluate("id => JSON.parse(JSON.stringify(Stato.prendi(id)))", id)
scarto = lambda l: l and l.get('mappa') and l['mappa']['tratti'] and l['mappa']['tratti'][0]['pdfDa'] - int(l['mappa']['tratti'][0]['stampDa'])

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}, locale='it-IT')
    pg = ctx.new_page(); errori = []; pg.on('pageerror', lambda e: errori.append(str(e)))
    esterne = []; pg.on('request', lambda r: esterne.append(r.url) if '/generateContent' in r.url or '/chat/completions' in r.url else None)
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => (!!trovaScheda('C-3.1.1-1'))")
    pg.evaluate("""() => { for (const [c, n] of [['FIS', 'Fisica'], ['BIO', 'Cell biology'], ['STO', 'Storia'], ['ECO', 'Economia']]) Stato.salva({ id: 'mat-' + c, type: 'materia', updatedAt: 0, codice: c, nome: n }); }""")

    # ---------- 1. Fisica, mai misurata ----------
    r0 = pg.evaluate(AGGIUNGI, ['fis', 'FIS', 'Fisica generale', 'fisica.pdf', FIS])
    ok(not (r0.get('mappa') or {}).get('tratti') and not r0.get('misurata'), 'Fisica aggiunta: ancora senza mappa (%s)' % r0.get('mappa'))
    t, live = pg.evaluate(LEGGI, ['fis', 0, 6, 8])
    ok(t == '6 / 13 · p. 4', 'Lettore: dopo la prima pagina il contatore dice anche la pagina stampata (%r)' % t)
    ok(live == 'polite', 'il contatore è letto dagli screen reader (aria-live=%r)' % live)
    ok(not pg.locator('.avviso, .toast').filter(has_text='pagin').count(), 'nessun avviso a comparsa (scelta 3)')
    r1 = rec(pg, 'fis')
    ok(scarto(r1) == 2 and r1.get('misurata') and r1.get('fonte') == 'auto' and r1.get('mappaPer'), 'misura salvata con MappaLibro.conMisura: +2, fonte auto, firma della versione (%s, %s)' % (scarto(r1), r1.get('mappaPer')))
    pg.screenshot(path=os.path.join(QUI, 'artifacts', 'u204-lettore-misura-360.png'))
    pg.evaluate(CHIUDI)
    t, _ = pg.evaluate(LEGGI, ['fis', 0, 9, 1])
    ok(t == '9 / 13 · p. 7', 'riaperto: la pagina stampata c’è subito, senza rimisurare (%r)' % t)
    pg.evaluate(CHIUDI)

    # ---------- 2. Cell Biology: versione nuova, stessa numerazione ----------
    pg.evaluate(AGGIUNGI, ['bio', 'BIO', 'Cell Biology', 'cell.pdf', BIO1])
    pg.evaluate("""async () => { await Biblioteca.estraiIndice(Stato.prendi('bio')); await Stato.salva(MappaLibro.conAncore(Stato.prendi('bio'), { stampata: 9, pdf: 11 })); }""")
    v2 = pg.evaluate(AGGIUNGI, ['bio', 'BIO', 'Cell Biology', 'cell.pdf', BIO2])
    ok(v2.get('mappa') is None and (v2.get('sospesa') or {}).get('ancore') == [{'stampata': 9, 'pdf': 11}], 'v2: mappa sospesa, ancora da riprendere (%s)' % v2.get('sospesa'))
    t, _ = pg.evaluate(LEGGI, ['bio', 0, 11, 8])
    r2 = rec(pg, 'bio')
    ok(t == '11 / 13 · p. 9', 'Lettore sulla v2: rimisura in sottofondo (%r)' % t)
    ok('sospesa' not in r2 and r2.get('ancore') == [{'stampata': 9, 'pdf': 11}] and scarto(r2) == 2, 'stessa numerazione: l’ancora sospesa torna da sola (%s, %s)' % (r2.get('ancore'), r2.get('sospesa')))
    pg.evaluate(CHIUDI)

    # ---------- 3. Storia: PDF senza numeri ----------
    pg.evaluate(AGGIUNGI, ['sto', 'STO', 'Storia moderna', 'storia.pdf', STO])
    t, _ = pg.evaluate(LEGGI, ['sto', 0, 3, 3])
    r3 = rec(pg, 'sto')
    ok(t == '3 / 5', 'PDF senza numeri: contatore invariato, nessuna pagina inventata (%r)' % t)
    ok(not (r3.get('mappa') or {}).get('tratti') and not r3.get('misurata'), 'PDF senza numeri: nessuna mappa salvata (%s)' % r3.get('mappa'))
    pg.evaluate(CHIUDI)

    # ---------- 4. Guardie ----------
    pg.evaluate(AGGIUNGI, ['eco', 'ECO', 'Economia', 'economia.pdf', ECO])
    pg.evaluate("async () => { await Stato.salva({ ...Stato.prendi('eco'), fonte: 'nessuna' }); }")
    t, _ = pg.evaluate(LEGGI, ['eco', 0, 6, 3])
    r4 = rec(pg, 'eco')
    ok(t == '6 / 13' and not r4.get('misurata'), '«Scelgo io le pagine»: il lettore non misura (%r, %s)' % (t, r4.get('misurata')))
    pg.evaluate(CHIUDI)
    pg.evaluate("""async () => { const l = Stato.prendi('fis'); await Stato.salva({ ...l, mappa: null, misurata: null, mappaPer: undefined,
      pdf: [...l.pdf, { ...l.pdf[0], id: l.pdf[0].id + '-eserciziario', nome: 'eserciziario.pdf' }], indicePdf: l.pdf[0].id }); }""")
    altro = pg.evaluate("""async () => { const l = Stato.prendi('fis'), d = { numPages: 13, getPageLabels: async () => null };
      return [await Biblioteca.misuraLettore(l, l.pdf[1], d, () => false), Stato.prendi('fis').misurata]; }""")
    ok(altro == [None, None], 'un altro PDF del libro (non quello della mappa) non si misura (%s)' % (altro,))

    ok(not errori, 'nessun errore JS (%s)' % errori[:2])
    ok(not esterne, '0 token: nessuna chiamata AI (%d)' % len(esterne))
    b.close()
srv.shutdown()
print('\nTUTTO OK' if not err else '\n%d FAIL' % len(err)); raise SystemExit(1 if err else 0)
