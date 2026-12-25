# U-052 I2 (11/12): «Studia › fonti» sceglie e aggiunge i libri dalla Biblioteca. Un solo selettore (campoLibro) e un solo
# ingresso dei PDF dal dispositivo (BibliotecaUI.daDispositivo): stesso file da Fonti e da Biblioteca = un libro solo,
# stesso nome con un altro file = domanda di versione, materia riconosciuta per codice e per nome.
import os, base64, tempfile, http.server
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attendi_async
QUI = os.path.dirname(os.path.abspath(__file__))
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'
srv, _ = servi(os.path.join(QUI, '..', 'dist'))
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
src = open(os.path.join(QUI, 'v063_centro.py'), encoding='utf8').read(); ns = {}; ns2 = {}
exec(src[src.index('def pdf_libro'):src.index('PDF = os.path')], ns)
exec(src[src.index('def pdf_libro'):src.index('PDF = os.path')].replace('range(1, 25)', 'range(1, 27)'), ns2)
D = tempfile.mkdtemp()
MAN = os.path.join(D, 'Manuale.pdf'); ns['pdf_libro'](MAN)                       # nella Biblioteca prima di aprire le fonti
ALT = os.path.join(D, 'Atlante.pdf'); ns['pdf_libro'](ALT, {10: ['Capitolo: la mitosi e il fuso.']})  # aggiunto dalle fonti, poi dalla Biblioteca
D2 = tempfile.mkdtemp(); MAN2 = os.path.join(D2, 'Manuale.pdf'); ns2['pdf_libro'](MAN2)   # stesso nome, altro file
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
def aspetta(c):
    try: attendi_async(pg, c); return True
    except Exception as e: err.append('attesa scaduta: ' + c[:90]); return False
b64 = lambda p: base64.b64encode(open(p, 'rb').read()).decode()
DA_BIBLIOTECA = """async ([nome, dati, m]) => {
  await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
  await caricaChunk('biblioteca-ui.js', () => typeof BibliotecaUI !== 'undefined');
  const f = new File([Uint8Array.from(atob(dati), c => c.charCodeAt(0))], nome, { type: 'application/pdf' });
  return await BibliotecaUI.daDispositivo([f], m, '');
}"""
CON = "n => Stato.tutti('libro').filter(l => !l.deleted && l.pdf.some(f => f.nome === n))"

with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}); pg = ctx.new_page()
    pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => (!!trovaScheda('C-3.1.1-1'))")
    m, nome = pg.evaluate("() => { const t = trovaScheda('C-3.1.1-1'); return [t.m, t.pk.materie.find(x => x.m === t.m).nome]; }")
    a = pg.evaluate(DA_BIBLIOTECA, ['Manuale.pdf', b64(MAN), m])
    bib = pg.evaluate("n => (" + CON + ")(n).map(l => [l.id, l.materia])", 'Manuale.pdf')
    ok(len(bib) == 1 and bib[0][1] == m, 'Biblioteca: Manuale.pdf in un libro con la materia per codice (%s)' % bib)
    apri = "async () => { await caricaFontiStudio(); const t = trovaScheda('C-3.1.1-1'); FontiStudioUI.apri(t.pk, t.m, t.micro, t.s); }"
    pg.evaluate(apri)
    sel = pg.get_by_label('Libro da studiare', exact=True); sel.wait_for()
    valori = sel.locator('option').evaluate_all('o => o.map(x => x.value)')
    ok(bib and bib[0][0] in valori, 'Fonti: il libro della Biblioteca con la materia per codice è nel selettore (%s ≠ %s)' % (m, nome))
    ok(valori and valori[-1] == '__aggiungi__', 'Fonti: il selettore è quello della Biblioteca, con «＋ Aggiungi un libro…» in fondo')
    ok(sel.bounding_box()['width'] <= 340, 'Fonti: selettore dentro i 360 px (%d px)' % sel.bounding_box()['width'])

    # stesso file dalle fonti, senza libro scelto: nessun secondo libro, le fonti passano al libro che lo contiene
    sel.select_option('')
    pg.get_by_label('Scegli il PDF da studiare').set_input_files(MAN)
    aspetta("() => document.querySelector('[aria-label=\"Libro da studiare\"]')?.value === %r" % (bib[0][0] if bib else ''))
    ok(pg.evaluate("n => (" + CON + ")(n).length", 'Manuale.pdf') == 1, 'stesso PDF da Fonti e da Biblioteca = un libro solo')
    ok('già presente' in pg.locator('.fonti-prepara [role=status]').inner_text(), 'Fonti dice dove il file era già')

    # file nuovo dalle fonti: libro con materia per codice e mappa dalle etichette di pagina; poi dalla Biblioteca = già presente
    sel = pg.get_by_label('Libro da studiare', exact=True); sel.select_option('')
    pg.get_by_label('Scegli il PDF da studiare').set_input_files(ALT)
    aspetta("() => { const l = (" + CON + ")('Atlante.pdf')[0]; return !!l && document.querySelector('[aria-label=\"Libro da studiare\"]')?.value === l.id; }")   # fine dell'aggiunta: le fonti passano al libro
    alt = pg.evaluate("n => (" + CON + ")(n).map(l => ({ id: l.id, materia: l.materia, mappa: !!l.mappa }))", 'Atlante.pdf')
    ok(alt and alt[0]['materia'] == m, 'Fonti: libro nuovo con la stessa materia della Biblioteca (codice %s, era %r)' % (m, alt and alt[0]['materia']))
    ok(alt and alt[0]['mappa'], 'Fonti: mappa delle pagine letta dalle etichette del PDF')
    n0 = pg.evaluate("() => Stato.tutti('libro').filter(l => !l.deleted).length")
    a = pg.evaluate(DA_BIBLIOTECA, ['Atlante.pdf', b64(ALT), m])
    ok(pg.evaluate("() => Stato.tutti('libro').filter(l => !l.deleted).length") == n0 and any('già presente' in x for x in a['note']),
       'stesso PDF da Biblioteca dopo le fonti = già presente, nessun libro in più (%s)' % a['note'])

    # stesso nome, altro file, nel libro scelto: la domanda di versione della Biblioteca (U-202), non una sostituzione muta
    if bib: pg.get_by_label('Libro da studiare', exact=True).select_option(bib[0][0])
    pg.get_by_label('Scegli il PDF da studiare').set_input_files(MAN2)
    try: pg.get_by_role('button', name='È una nuova versione', exact=True).click(timeout=5000)
    except Exception: err.append('nessuna domanda di versione')
    aspetta("() => (" + CON + ")('Manuale.pdf').some(l => (l.pdf.find(f => f.nome === 'Manuale.pdf').precedenti || []).length === 1)")
    v = pg.evaluate("n => (" + CON + ")(n).map(l => [l.pdf.length, (l.pdf[0].precedenti || []).length])", 'Manuale.pdf')
    ok(v == [[1, 1]], 'nuova versione nello stesso libro, la vecchia tenuta in «precedenti» (%s)' % v)
    pg.screenshot(path=os.path.join(QUI, 'artifacts', 'u052-fonti-360.png')) if os.path.isdir(os.path.join(QUI, 'artifacts')) else None
    # 25/12: due libri col titolo del manuale del corso: nessuno è già scelto, li sceglie lo studente; con uno solo sì
    prima = lambda: pg.evaluate("async n => { await caricaFontiStudio(); const t = trovaScheda('C-3.1.1-1'), v = t.pk.risorse.libri[t.m]; t.pk.risorse.libri[t.m] = { ...v, nome: 'Manuale' }; FontiStudioUI.apri(t.pk, t.m, t.micro, t.s); if (v) t.pk.risorse.libri[t.m] = v; else delete t.pk.risorse.libri[t.m]; const x = [...document.querySelectorAll('[aria-label=\"Libro da studiare\"]')].pop().value; [...document.querySelectorAll('dialog.visore[open]')].pop().close(); return x; }", 0)
    altro = lambda id, n: pg.evaluate("([id, n, m]) => Stato.salva({ id, type: 'libro', updatedAt: 0, nome: n, materia: m, fonte: 'auto', mappa: null, pdf: [{ nome: n + '.pdf', id: 'altro-' + id, versione: 'v', pagine: 9 }] }, true)", [id, n, m])
    altro('lib-altro-titolo', 'Atlas'); uno = prima(); altro('lib-omonimo', 'Manuale'); due = prima(); pg.evaluate("async () => { Stato.elimina('lib-omonimo'); Stato.elimina('lib-altro-titolo'); await Stato.scritto(); }")
    ok(bib and uno == bib[0][0] and due == '', 'Fonti: il manuale del corso è già scelto se è uno solo (%s), con due omonimi no (%r)' % (uno, due))
    br.close()
srv.shutdown()
if err: raise SystemExit('\n'.join('FAIL ' + e for e in err))
print('TUTTO OK')
