"""25/12/2026 (6g.1.e): «Aggiungi materiali», gli incroci fra una strada e l'altra, dai pulsanti a 360 px. Dati inventati, PDF veri, Drive finto. Le strade singole: aggiunta_drive, pdf_dispositivo, pdf_sostituito, libro_eliminato, libri_due_dispositivi.
- M1 due file diversi col nome quasi uguale («Lez.pdf» e «Lez.PDF», spazi doppi, accenti scritti in due modi): si chiede; nuova versione = un PDF solo e l'altro fra i precedenti, libro diverso = «(2)»;
    maiuscole diverse nel titolo = due libri, senza domande; M2 lo stesso da Drive;
- M3 lo stesso file con un altro nome o già in un'altra materia: «già presente», nessun doppione; M4 «Annulla» alla domanda: quel file non entra e non lascia byte, i successivi sì;
- M5 rete che cade nel selettore di Drive: lo dice, e chiudendo l'app torna libera.
- M6 il file cambia sul dispositivo mentre si aggiunge: motivo in italiano e «Riprova», non «network error»; M7 riaggiunta una parte di un libro eliminato intero: il libro torna con tutte le sue parti, che si aprono.
- M8 «Elimina per sempre»: ciò che cambia nel libro con la domanda aperta resta (indice, copia su Drive di un altro PDF); un PDF ripristinato nel frattempo, o che ora serve a un piano, non si elimina.
  Il libro intero eliminato intanto (qui o da un altro dispositivo) non ricompare. Se qualcosa cita una versione precedente del PDF non si elimina niente, e i byte di quella versione restano.
Limite: un file già aggiunto da Drive e poi dal dispositivo non si riconosce uguale (di Drive non c'è l'impronta): si chiede. Uso: python3 test/materiali_strade.py"""
import io, json, os, re, tempfile
from urllib.parse import parse_qs, urlparse
from playwright.sync_api import sync_playwright
from reportlab.pdfgen import canvas
from comune import servi
from drive_finto import Drive, dispositivo

srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m, dato=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → %s' % (dato,)))
    if not c: err.append(m)
def pdf(t, pagine=1):
    b = io.BytesIO(); c = canvas.Canvas(b, invariant=1)
    for _ in range(pagine): c.drawString(72, 700, t); c.showPage()
    c.save(); return b.getvalue()
f = lambda n, t, pagine=1: {'name': n, 'mimeType': 'application/pdf', 'buffer': pdf(t, pagine)}
class Drv(Drive):
    """Gli elenchi del selettore: i file o le cartelle dentro una cartella."""
    def chiama(s, metodo, url, corpo):
        q = {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}
        if metodo != 'GET' or 'pageSize' not in q: return super().chiama(metodo, url, corpo)
        t = q['q']; par = re.search(r"'([^']+)' in parents", t); si = re.search(r"mimeType = '([^']+)'", t); no = re.search(r"mimeType != '([^']+)'", t)
        return [200, json.dumps({'files': [x for x in s.f.values() if (not par or par[1] in (x.get('parents') or [])) and (not si or x.get('mimeType') == si[1]) and (not no or x.get('mimeType') != no[1])]})]
LIBRI = "() => Stato.tutti('libro').filter(l => !l.deleted).map(l => [l.nome, l.pdf.length, l.pdf.flatMap(p => p.precedenti || []).length]).sort((a, b) => a[0] < b[0] ? -1 : 1)"
BYTE = "async () => (await (await caches.open('imc-pdf')).keys()).length"
MODULO = """async () => { await caricaBibliotecaUI(); document.querySelectorAll('.foglio-sfondo, #prova').forEach(x => x.remove()); window.__a = null; window.__m = BibliotecaUI.moduloAggiungi('Storia', '', (a, t) => { window.__a = a; __m.stato.textContent = t; });
  foglio({ titolo: 'Aggiungi materiali', corpo: h('div.modulo', { id: 'prova' }, __m.el), senzaBozza: true }); }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    def app(nomi=()):
        d = Drv(); d.f['c'] = {'id': 'c', 'name': 'Lezioni', 'parents': ['root'], 'mimeType': 'application/vnd.google-apps.folder', 'modifiedTime': '2026-12-01T10:00:00Z'}
        for i, n in enumerate(nomi): d.f['p%d' % i] = {'id': 'p%d' % i, 'name': n, 'parents': ['c'], 'mimeType': 'application/pdf', 'modifiedTime': '2026-12-02T10:00:00Z', 'size': '4000'}
        pg = dispositivo(b, BASE, d); pg.set_viewport_size({'width': 360, 'height': 780}); pg.evaluate("async () => { await Drive.sincronizza(false); for (const n of ['Storia', 'Chimica']) await Stato.salva({ id: 'mat-' + n, type: 'materia', updatedAt: 0, codice: n, nome: n }); await Stato.scritto(); }"); return pg
    def fine(pg): pg.wait_for_function('() => window.__a'); return pg.locator('#prova [aria-live=polite]').inner_text().replace('\n', ' ')
    def domanda(pg, bottone):
        """La domanda c'è: la si tocca. Se i file sono entrati senza chiedere, torna False."""
        q = pg.locator('button', has_text='È un libro diverso'); pg.wait_for_function("() => window.__a || [...document.querySelectorAll('button')].some(x => /È un libro diverso/.test(x.textContent))")
        if pg.evaluate('() => !!window.__a'): return False
        q.locator('xpath=..').get_by_role('button', name=bottone, exact=True).click(); return True
    def dispo(pg, files, bottone=None):
        pg.evaluate(MODULO); pg.locator('#prova input[type=file]').set_input_files(files); chiesto = domanda(pg, bottone) if bottone else None; return chiesto, fine(pg)

    # M1
    for n, a, z in (('estensione', 'Lez.pdf', 'Lez.PDF'), ('spazi', 'Week 1.pdf', 'Week  1.pdf'), ('accenti', 'Citt\u00e0.pdf', 'Citta\u0300.pdf')):
        t = a[:-4]; pg = app(); dispo(pg, [f(a, 'uno')]); c, s = dispo(pg, [f(z, 'due')], 'È una nuova versione'); r = pg.evaluate(LIBRI); ok(c and r == [[t, 1, 1]], 'M1 %s: si chiede; nuova versione = un PDF, quello di prima fra i precedenti' % n, [c, r, s])
        c, s = dispo(pg, [f(a, 'tre')], 'È un libro diverso'); r = pg.evaluate(LIBRI); ok(c and r == [[t, 1, 1], [t + ' (2)', 1, 0]], 'M1 %s: «libro diverso» = un libro a parte' % n, [c, r]); pg.context.close()
    pg = app(); dispo(pg, [f('Lez.pdf', 'uno')]); dispo(pg, [f('lez.pdf', 'due')]); r = pg.evaluate(LIBRI); ok(sorted(r) == [['Lez', 1, 0], ['lez', 1, 0]], 'M1 maiuscole diverse nel titolo: due libri, niente si unisce', r); pg.context.close()

    # M2
    pg = app(['Lezione 1.pdf', 'Lezione 1.PDF']); pg.evaluate(MODULO); pg.locator('#prova .btn', has_text='Da Drive').click(); pg.get_by_role('tab', name='Cartelle').click(); pg.locator('.lista-file button.voce-lista', has_text='Lezioni').click(); pg.locator('.foglio button', has_text='tutti (2)').click(); pg.locator('.foglio-piede .btn').last.click()
    c = domanda(pg, 'È un libro diverso'); s = fine(pg); r = pg.evaluate(LIBRI); ok(c and r == [['Lezione 1', 1, 0], ['Lezione 1 (2)', 1, 0]], 'M2 da Drive: si chiede, due libri', [c, r, s]); pg.context.close()

    # M3
    pg = app(); dispo(pg, [f('Reazioni.pdf', 'uguale')]); _, s = dispo(pg, [f('Altro nome.pdf', 'uguale')]); ok('già presente in «Reazioni»' in s and pg.evaluate(LIBRI) == [['Reazioni', 1, 0]], 'M3 stesso file, altro nome: già presente', s)
    pg.evaluate("async () => { const l = Stato.tutti('libro')[0]; await Stato.salva({ ...l, materia: 'Chimica' }); }"); _, s = dispo(pg, [f('Reazioni.pdf', 'uguale')]); ok('già presente in «Reazioni»' in s and len(pg.evaluate(LIBRI)) == 1, 'M3 già in un’altra materia: nessun doppione', s); pg.context.close()

    # M4
    pg = app(); dispo(pg, [f('Lez.pdf', 'uno')]); c, s = dispo(pg, [f('Lez.pdf', 'due'), f('Dopo.pdf', 'tre')], 'Annulla'); r = pg.evaluate(LIBRI); ok(c and r == [['Dopo', 1, 0], ['Lez', 1, 0]] and 'annullato, non aggiunto' in s and pg.evaluate(BYTE) == 2, 'M4 «Annulla»: quel file resta fuori senza byte, il successivo entra', [r, s, pg.evaluate(BYTE)]); pg.context.close()

    # M5
    pg = app(['Lezione 1.pdf']); pg.evaluate(MODULO); pg.locator('#prova .btn', has_text='Da Drive').click(); t = pg.get_by_role('tab', name='Cartelle'); t.wait_for(); pg.evaluate('() => { window.__senzaRete = true; }'); t.click(); pg.get_by_text('Connessione assente o instabile').first.wait_for()
    ok(pg.get_by_role('button', name='Riprova').count() == 1, 'M5 rete caduta nel selettore: lo dice, con «Riprova»'); pg.keyboard.press('Escape'); fine(pg); ok(pg.evaluate('() => !Schermo.occupato()') and pg.evaluate(LIBRI) == [], 'M5 chiuso senza scegliere: l’app è libera'); pg.context.close()
    # M6: un file vero su disco, riscritto mentre l'app lo legge
    pg = app(); via = os.path.join(tempfile.mkdtemp(), 'Dispensa.pdf'); open(via, 'wb').write(pdf('prima') + b'%' * 9000000); pg.evaluate(MODULO)
    pg.evaluate("async () => { await caricaChunk('lettore-file.js', () => typeof AggiungiPdf !== 'undefined'); const v = PdfCache.conserva; PdfCache.conserva = async (...a) => { window.__fermo = 1; await new Promise(r => { window.__via = r; }); return v(...a); }; }")
    pg.locator('#prova input[type=file]').set_input_files(via); pg.wait_for_function('() => window.__fermo'); open(via, 'wb').write(pdf('dopo') + b'%' * 5000000); pg.evaluate('() => __via()'); s = fine(pg)
    pg.locator('#prova .btn', has_text='Riprova questo').wait_for(); s = pg.locator('#prova [aria-live=polite]').inner_text().replace('\n', ' '); ok('Non riesco a leggerlo' in s and 'network' not in s.lower() and pg.evaluate(LIBRI) == [], 'M6 file cambiato a metà: motivo in italiano, niente libro', s); pg.context.close()

    # il file sparisce proprio all'inizio: sopra i 10 MB (letto a pezzi) il browser a volte dice solo «network error», qui sempre
    pg = app(); open(via, 'wb').write(pdf('prima') + b'%' * 12000000); pg.evaluate(MODULO); pg.evaluate("() => { Blob.prototype.stream = () => new ReadableStream({ async start(c) { window.__fermo = 1; await new Promise(r => { window.__via = r; }); c.error(new TypeError('network error')); } }); }")
    pg.locator('#prova input[type=file]').set_input_files(via); pg.wait_for_function('() => window.__fermo'); os.remove(via); pg.evaluate('() => __via()'); fine(pg); pg.locator('#prova .btn', has_text='Riprova questo').wait_for(); s = pg.locator('#prova [aria-live=polite]').inner_text().replace('\n', ' ')
    ok('Non riesco a leggerlo' in s and 'network' not in s.lower(), 'M6 file sparito all’inizio: motivo in italiano', s); pg.context.close()

    # M7
    pg = app(); parti = [f('x.pdf', 'parte %d' % i, 20) for i in range(3)]; pg.evaluate('() => caricaBibliotecaUI()')
    MET = "async bs => { const pdf = []; for (const [i, b] of bs.entries()) { const u = new Uint8Array(b), h = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', u)), x => x.toString(16).padStart(2, '0')).join(''); await PdfCache.conserva('locale-' + h, u, h); pdf.push({ nome: 'Trattato ' + (i * 20 + 1) + '-' + (i * 20 + 20) + '.pdf', id: 'locale-' + h, versione: h, pagine: 20, segmentoDa: i * 20 + 1 }); } await Stato.salva({ id: Biblioteca.idLibro('Storia', 'Trattato'), type: 'libro', updatedAt: 0, nome: 'Trattato', materia: 'Storia', fonte: 'auto', mappa: null, pdf }); Stato.elimina(Biblioteca.idLibro('Storia', 'Trattato')); await Stato.scritto(); }"
    pg.evaluate(MET, [list(x['buffer']) for x in parti]); _, s = dispo(pg, [{**parti[1], 'name': 'Trattato 21-40.pdf'}]); r = pg.evaluate(LIBRI); a = pg.evaluate("async () => { const l = Stato.tutti('libro')[0]; return Promise.all((l?.pdf || []).map(p => PdfCache.blob(p.id, p.versione).then(b => !!b && b.size > 0))); }")
    ok(r == [['Trattato', 3, 0]] and a == [True] * 3 and 'ripristinato com’era' in s, 'M7 una parte sola riaggiunta: il libro torna intero e ogni parte ha i suoi byte', [r, a, s]); pg.context.close()
    # M8
    LIBRO = "() => Stato.salva({ id: 'lib-e', type: 'libro', updatedAt: 0, nome: 'Trattato', materia: 'Storia', fonte: 'auto', mappa: null, pdf: [{ nome: 'Resta.pdf', id: 'pdf-r', versione: 'r', pagine: 9 }], pdfCestino: [{ nome: 'Via.pdf', id: 'pdf-v', versione: 'v', pagine: 9, via: 1 }] })"
    CAMBIA = {'altro': "async () => { const l = Stato.prendi('lib-e'); await Stato.salva({ ...l, indice: [{ capitolo: 'Uno', pagina: 1 }], indiceIl: Date.now(), pdf: l.pdf.map(p => ({ ...p, drive: 'copia-r' })) }); }",
      'ripristinato': "async () => { await Stato.salva(BibliotecaUI.ripristinaPdf(Stato.prendi('lib-e'), 'pdf-v')); }", 'serve': "async () => { await Stato.salva({ id: 'ap-1', type: 'appunto', updatedAt: 0, titolo: 'Cita', testo: 'x', fonte: 'pdf-v' }); }"}
    for n, fai in CAMBIA.items():
        pg = app(); pg.evaluate("async () => { await caricaBibliotecaUI(); }"); pg.evaluate(LIBRO); pg.evaluate("() => { const l = Stato.prendi('lib-e'); window.__m = ''; window.__r = null; BibliotecaUI.eliminaPerSempre(l, l.pdfCestino[0], t => { window.__m = t; }).then(r => { window.__r = r; }); }")
        t = pg.locator('.dialogo button', has_text='Elimina'); t.wait_for(); pg.evaluate(fai); t.click(); pg.wait_for_function('() => window.__r !== null'); r = pg.evaluate("() => { const l = Stato.prendi('lib-e'); return [__r, l.pdf.map(p => [p.id, p.drive || '']), (l.pdfCestino || []).map(p => p.id), (l.indice || []).length, __m]; }")
        att = {'altro': [True, [['pdf-r', 'copia-r']], [], 1], 'ripristinato': [False, [['pdf-r', ''], ['pdf-v', '']], [], 0], 'serve': [False, [['pdf-r', '']], ['pdf-v'], 0]}[n]
        if n == 'ripristinato': r[1] = sorted(r[1])
        ok(r[:4] == att and (n != 'serve' or 'serve ancora' in r[4]), 'M8 «Elimina per sempre», con la domanda aperta: ' + {'altro': 'indice e copia dell’altro PDF restano', 'ripristinato': 'ripristinato, quindi non si elimina', 'serve': 'ora serve, quindi non si elimina'}[n], r); pg.context.close()
    CHIEDI = "() => { const l = Stato.prendi('lib-e'); window.__m = ''; window.__r = null; BibliotecaUI.eliminaPerSempre(l, l.pdfCestino[0], t => { window.__m = t; }).then(r => { window.__r = r; }); }"
    for n, fai in {'da qui': "async () => { Stato.elimina('lib-e'); await Stato.scritto(); }", 'da un altro dispositivo': "() => { Stato.unisci([{ ...Stato.prendi('lib-e'), deleted: true, updatedAt: Date.now() + 5 }], 'unisci', true); }"}.items():
        pg = app(); pg.evaluate("async () => { await caricaBibliotecaUI(); }"); pg.evaluate(LIBRO); pg.evaluate(CHIEDI); t = pg.locator('.dialogo button', has_text='Elimina'); t.wait_for(); pg.evaluate(fai); t.click(); pg.wait_for_function('() => window.__r !== null')
        r = pg.evaluate("async () => { await Stato.scritto(); const d = (await DB.apri()).find(r => r.id === 'lib-e'); return [__r, !!Stato.prendi('lib-e'), !!(d && !d.deleted)]; }"); ok(r == [False, False, False], 'M8 il libro intero eliminato %s con la domanda aperta: non ricompare' % n, r); pg.context.close()
    # la versione precedente citata, da prima della domanda o mentre è aperta; e il caso opposto: citata nessuna, si elimina tutto
    BYTE = "async () => { const u = new TextEncoder().encode('%PDF vecchia'); await PdfCache.conserva('locale-vecchia', u, 'v0'); const l = Stato.prendi('lib-e'); await Stato.salva({ ...l, pdfCestino: l.pdfCestino.map(p => ({ ...p, precedenti: [{ id: 'locale-vecchia', versione: 'v0', pagine: 9, quando: 1 }] })) }); }"
    CITA = "async () => { await Stato.salva({ id: 'ap-2', type: 'appunto', updatedAt: 0, titolo: 'Cita la versione di prima', testo: 'x', fonte: 'locale-vecchia' }); }"
    for n, prima, durante in (('citata da un appunto', CITA, None), ('citata mentre la domanda è aperta', None, CITA), ('che nessuno cita', None, None)):
        pg = app(); pg.evaluate("async () => { await caricaBibliotecaUI(); }"); pg.evaluate(LIBRO); pg.evaluate(BYTE); prima and pg.evaluate(prima); pg.evaluate(CHIEDI); t = pg.locator('.dialogo button', has_text='Elimina'); pg.wait_for_function("() => window.__r !== null || !!document.querySelector('.dialogo')"); chiede = t.count()
        if chiede: durante and pg.evaluate(durante); t.click(); pg.wait_for_function('() => window.__r !== null')
        r = pg.evaluate("async () => [__r, !!(await PdfCache.blob('locale-vecchia', 'v0')), (Stato.prendi('lib-e').pdfCestino || []).length, __m]"); libera = n == 'che nessuno cita'
        ok(r[:3] == ([True, False, 0] if libera else [False, True, 1]) and ('serve ancora' in r[3]) != libera and bool(chiede) == (not prima), 'M8 versione precedente %s: %s' % (n, 'si elimina, byte compresi' if libera else 'non si elimina niente e i suoi byte restano'), r); pg.context.close()
    b.close()
srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
raise SystemExit(1 if err else 0)
