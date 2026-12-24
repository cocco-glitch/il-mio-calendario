"""24/12/2026 (N53, pezzo 1, ok dell'utente): le fonti della Biblioteca si collegano da sole agli argomenti dei piani. PDF veri (inventati), pdf.js vero, Chromium a 360 px, biologia in italiano ed economics in inglese.
- L1 dalla Biblioteca › Aggiungi: la scheda dice di quanti argomenti parla la fonte, «Vedi gli argomenti» li elenca con le pagine e apre il PDF lì; il piano resta identico;
- L2 altra materia, altra lingua, sole immagini, PDF su Drive senza testo, nessun piano, piano senza libro: la frase giusta, mai un legame; «Argomento nuovo» e «Leggi le pagine» non compaiono;
- L3 45 PDF insieme mentre un lavoro pesante tiene il turno: si aspetta, poi un avviso solo e un riepilogo solo, con i conti giusti;
- L4 due dispositivi: stesso legame, stesso id; L5 fonte sostituita, tolta, piano eliminato; L6 mentre Wind legge non si lavora;
- L8 app chiusa mentre legge i PDF appena aggiunti: alla riapertura della Biblioteca si riprende, senza doppioni;
- L9 browser ucciso (SIGKILL) mentre legge un PDF appena aggiunto: alla riapertura quel PDF si salta e lo si dice, gli altri si leggono tutti, la terza volta non riparte niente; «Riprova» lo rilegge. Un'app chiusa o ricaricata non dà la colpa al PDF;
- L10 fonte che cambia materia, o nella cartella di un'altra: esce dal piano e la scheda dice perché; pagine stampate se la fonte ne ha;
- L7 telefono 6 volte più lento e libro di 600 pagine: lo schermo non resta fermo oltre 100 ms.
Simulati: il PDF che fa cadere l'app (L9: la caduta è vera), il testo di L7 (messo in cache), la voce di L6, il turno di L3 e L8. Uso: python3 test/legami.py"""
import os, subprocess, tempfile
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, pdf_testo, ai_libri, attesa, attendi_async
from comune_legami import IT, EN, libro, fonte, altro
QUI = os.path.dirname(os.path.abspath(__file__)); srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist')); err = []; D = tempfile.mkdtemp(); FOTO = os.environ.get('FOTO')
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
def pdf(nome, pagine):
    f = os.path.join(D, nome + '.pdf')
    with open(f, 'wb') as x: x.write(bytes(pdf_testo(pagine)))
    return f
SEME = """async ([cod, mat, tit, dati, uu, extra]) => { for (const f of ['biblioteca.js', 'cartelle.js', 'biblioteca-ui.js']) await caricaChunk(f, () => false).catch(() => 0);
  await Stato.salva({ id: 'mat-' + cod, type: 'materia', updatedAt: 0, codice: cod, nome: mat });
  const a = await BibliotecaUI.daDispositivo([new File([new Uint8Array(dati)], tit + '.pdf', { type: 'application/pdf' })], cod, ''), id = a.ids[0];
  await Stato.salva({ id: 'pk-ai-' + cod, type: 'pacchetto', updatedAt: 0, contenuto: { formato: 'pacchetto-studio', versione: 1, id: 'ai-' + cod, tipo: 'piano', titolo: 'Piano ' + mat, aggiornato: '2026-12-01', giorniTeoria: 1, origine: 'ai_neuro', giorni: [],
    unita: uu.map(([titolo, concettiChiave, pagine], i) => ({ uid: 'u' + i, titolo, concettiChiave, pagine, fileId: id, nomeFile: tit + '.pdf', prereq: [] })),
    vincoliAI: { materiaCodice: cod, archetipo: 'scienze_sperimentali', sorgentiDriveIds: [id], dataTarget: ymd(piuGiorni(oggi(), 40)), livelloPartenza: 'da_zero', livelloObiettivo: 4, finestreSettimanali: [], maxOreGiorno: 3 }, ...extra } }); return id; }"""
CARTA = '[data-legami]'
LEG = "() => Object.fromEntries(Stato.tutti('legame').map(({ updatedAt, acc, ...r }) => [r.id, r]))"
PIANO = "c => { const { updatedAt, ...r } = Stato.prendi('pk-ai-' + c); return JSON.stringify(r); }"
STRETTO = "() => document.documentElement.scrollWidth <= innerWidth && [...document.querySelectorAll('.bib-scheda, .bib-scheda *')].every(e => { const r = e.getBoundingClientRect(); return !r.width || r.left >= -1 && r.right <= innerWidth + 1; })"
def carta(pg, dice, ms=20000):
    attesa(lambda: pg.wait_for_function("t => (document.querySelector('[data-legami]')?.textContent || '').includes(t)", arg=dice, timeout=ms)); return pg.locator(CARTA).inner_text().replace('\n', ' ') if pg.locator(CARTA).count() else ''

with sync_playwright() as pw:
    b = pw.chromium.launch()
    def pagina(cod='BIO', mat='Biologia', arg=IT, lin='it', scala=1, extra=None):
        ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', reduced_motion='reduce', service_workers='block'); pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => Studio.pkStep().length > 0")
        pg.evaluate("async () => { for (const r of Stato.tutti('libro')) { Stato.elimina(r.id); Stato.rec.delete(r.id); } }")
        if scala != 1: pg.evaluate("s => { Stato.salva({ ...imp(), scala: s }); applicaTema(); }", scala)
        pp, uu = libro(arg, lin); pg.evaluate(SEME, [cod, mat, 'Manuale', pdf_testo(pp), uu, extra or {}]); return ctx, pg
    def aggiungi(pg, file, materia):
        pg.locator('.tabbar button', has_text='Biblioteca').click(); pg.get_by_role('button', name='Aggiungi').first.click(); m = pg.locator('.foglio, dialog').last
        m.locator('select[aria-label="Materia"]').select_option(label=materia); m.locator('input[type=file]').set_input_files(file)
        pg.wait_for_function("() => [...document.querySelectorAll('.foglio [aria-live=polite], dialog [aria-live=polite]')].some(x => /aggiunt/.test(x.textContent))", timeout=60000); m.get_by_role('button', name='Fatto').click()
    def apri(pg, nome): pg.evaluate("() => { if (typeof BibliotecaPagina !== 'undefined') BibliotecaPagina.stato.libro = ''; vai('biblioteca'); }"); ai_libri(pg, nome); pg.locator('.bib-riga', has_text=nome).first.locator('.bib-apri').click(); pg.wait_for_selector('.bib-dettaglio')

    # L1, nelle due materie, testo 1 e 1,25
    legami = {}
    for cod, mat, arg, lin, scala, t in (('BIO', 'Biologia', IT, 'it', 1, 'La digestione'), ('ECO', 'Economics', EN, 'en', 1.25, 'Banking')):
        n = mat + ': '; ctx, pg = pagina(cod, mat, arg, lin, scala); prima = pg.evaluate(PIANO, cod)
        aggiungi(pg, pdf('Dispensa ' + cod, fonte(arg, t, lin)), mat); av = attesa(lambda: pg.wait_for_function("() => /1 fonte collegata a 1 argomento\\. Ore e date del piano non cambiano/.test(document.querySelector('#avvisi')?.textContent || '')", timeout=20000))
        ok(av, 'L1 ' + n + 'alla fine un avviso breve, senza aprire niente da solo'); ok(not pg.locator('.foglio').count(), 'L1 ' + n + 'nessun foglio aperto da solo')
        apri(pg, 'Dispensa ' + cod); c = carta(pg, 'Parla di'); ok('Argomenti del piano' in c and 'Parla di 1 argomento di ' + mat + ': «Chiedi a Wind» lo usa per risponderti. Ore e date del piano non cambiano.' in c, 'L1 ' + n + 'la scheda lo dice (%s)' % c)
        ok('Nessun piano usa' not in pg.locator('.bib-dettaglio').inner_text() and pg.locator('[data-bib=piano]').count() == 0, 'L1 ' + n + 'al posto di «Nessun piano usa ancora questo libro» e «Crea piano»')
        pg.locator(CARTA + ' summary').click(); r = pg.locator(CARTA + ' .voce-lista'); ok(r.count() == 1 and t in r.inner_text() and 'p. 2' in r.inner_text(), 'L1 ' + n + 'l’argomento giusto, alla pagina giusta (%s)' % r.first.inner_text().replace('\n', ' · ')); ok(pg.evaluate(STRETTO), 'L1 ' + n + 'tutto nello schermo a 360 px, testo %s' % scala)
        if FOTO: pg.locator(CARTA).scroll_into_view_if_needed(); pg.screenshot(path=os.path.join(FOTO, 'n53-scheda-%s.png' % cod))
        pg.evaluate("() => { window.__c = document.querySelector('[data-legami]'); Stato.notifica(); }"); pg.wait_for_function("() => document.querySelector('[data-legami]') && document.querySelector('[data-legami]') !== window.__c"); ok(pg.locator(CARTA + ' details[open]').count() == 1, 'L1 ' + n + 'un salvataggio non richiude l’elenco')
        r.click(); ok(attesa(lambda: pg.wait_for_function("() => /(^|\\D)2(\\D|$)/.test([...document.querySelectorAll('.lettore input, .visore input')].map(x => x.value).join(' ') + ' ' + (document.querySelector('.lettore, .visore')?.textContent || ''))", timeout=15000)), 'L1 ' + n + 'il tocco apre il PDF'); pg.keyboard.press('Escape')
        ok(pg.evaluate(PIANO, cod) == prima, 'L1 ' + n + 'il piano è identico: giorni, unità, spunte e fonti'); legami[cod] = pg.evaluate(LEG); ctx.close()

    # L2
    ctx, pg = pagina(); aggiungi(pg, [pdf('Storia antica', altro('it', 1)), pdf('Fotosynthesis notes', altro('en', 2)), pdf('Scansione', [[], [], []])], 'Biologia')
    avv = "t => [...document.querySelectorAll('#avvisi .avviso')].some(x => x.textContent.includes(t))"; via = "() => document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove())"
    def dice_avviso(pg, t, che): si = attesa(lambda: pg.wait_for_function(avv, arg=t, timeout=20000)); ok(si, 'L2 avviso, %s: come la scheda (%s)' % (che, pg.locator('#avvisi').inner_text().replace('\n', ' '))); pg.evaluate(via)
    dice_avviso(pg, 'Nessuna fonte nuova collegata al piano.', 'tre motivi diversi')
    pg.evaluate("""async () => { await Stato.salva({ id: 'lib-drv', type: 'libro', updatedAt: 0, nome: 'Solo su Drive', materia: 'BIO', cartella: '', fonte: 'auto', mappa: null, pdf: [{ nome: 'drv.pdf', id: 'drv1', pagine: 9, driveModificato: '2026-12-01T10:00:00Z' }] });
      await Stato.salva({ id: 'mat-FIL', type: 'materia', updatedAt: 0, codice: 'FIL', nome: 'Filosofia' }); await Stato.salva({ id: 'lib-fil', type: 'libro', updatedAt: 0, nome: 'Etica', materia: 'FIL', cartella: '', fonte: 'auto', mappa: null, pdf: [{ nome: 'etica.pdf', id: 'drv2', pagine: 9 }] }); }""")
    for nome, dice, che in (('Storia antica', 'Non ho trovato un argomento del piano di Biologia in questa fonte.', 'altra materia'), ('Fotosynthesis notes', 'Questa fonte è in inglese e il piano di Biologia è in italiano: per ora Wind non le collega.', 'altra lingua'),
                            ('Scansione', 'Questo PDF è fatto di sole immagini: Wind non può ancora leggerlo.', 'sole immagini'), ('Solo su Drive', 'Per cercare gli argomenti mi serve il testo di questo PDF: tocca «Prepara per Claude».', 'Drive senza testo'),
                            ('Etica', 'Non c’è ancora un piano di Filosofia: quando lo crei, cerco gli argomenti anche qui.', 'nessun piano')):
        apri(pg, nome); c = carta(pg, dice); ok(dice in c and pg.locator(CARTA + ' details').count() == 0, 'L2 %s: %s' % (che, c)); ok(pg.locator('[data-bib=piano]').count() == (nome == 'Etica'), 'L2 %s: «Crea piano» solo se la materia non ne ha uno' % che)
        ok(pg.evaluate(STRETTO), 'L2 %s: nello schermo' % che); v = pg.locator('.bib-dettaglio').inner_text(); ok('Argomento nuovo' not in v and 'Leggi le pagine' not in v, 'L2 %s: niente tasti che non fanno nulla' % che)
        if FOTO: pg.locator(CARTA).scroll_into_view_if_needed(); pg.screenshot(path=os.path.join(FOTO, 'n53-%s.png' % che.replace(' ', '-')))
    ok(sorted(r['esito'] for r in pg.evaluate(LEG).values()) == ['en', 'immagini', 'no'], 'L2 ciò che manca qui non si salva: un altro dispositivo può averlo')
    apri(pg, 'Manuale'); ok(pg.locator(CARTA).count() == 0 and 'Piano: Piano Biologia' in pg.locator('.bib-dettaglio').inner_text(), 'L2 il libro del piano tiene la scheda «Studio»'); ctx.close()
    ctx, pg = pagina(extra={'unita': [{'uid': 'u0', 'titolo': 'La digestione', 'concettiChiave': [], 'pagine': [1, 2], 'fileId': 'sparito', 'nomeFile': 'sparito.pdf', 'prereq': []}]})
    pg.evaluate("async () => { const r = Stato.prendi('pk-ai-BIO'); r.contenuto.vincoliAI.sorgentiDriveIds = []; await Stato.salva(r); }"); aggiungi(pg, pdf('Dispensa', fonte(IT, 'La digestione', 'it')), 'Biologia'); apri(pg, 'Dispensa'); c = carta(pg, 'non ha un libro'); ok('Il piano di Biologia non ha un libro da confrontare.' in c, 'L2 piano senza materiali: ' + c); ctx.close()

    # il libro del piano c'è ma qui non se ne può avere il testo: non è «il piano non ha un libro»
    ctx, pg = pagina(); pg.evaluate("async () => { const m = Stato.tutti('libro').find(x => x.nome === 'Manuale'), id = m.pdf[0].id; TestoPdf.daCache = (v => async (k, x) => k.includes(id) ? null : v(k, x))(TestoPdf.daCache); PdfCache.presente = (v => async k => k.startsWith(id) ? false : v(k))(PdfCache.presente); }")
    aggiungi(pg, pdf('Dispensa', fonte(IT, 'La digestione', 'it')), 'Biologia'); dice_avviso(pg, '1 fonte: non ho potuto leggere il libro del piano.', 'libro del piano senza testo'); apri(pg, 'Dispensa'); c = carta(pg, 'Non ho potuto'); ok('Non ho potuto leggere il libro del piano di Biologia.' in c and not pg.evaluate(LEG), 'L2 libro del piano senza testo: %s' % c); ctx.close()

    # L2, avviso per un motivo solo: la stessa cosa della scheda
    for file, t, che in ((pdf('Notes', altro('en', 4)), '1 fonte è in un’altra lingua: per ora Wind non la collega.', 'altra lingua'), (pdf('Storia', altro('it', 5)), 'Per 1 fonte non ho trovato un argomento del piano.', 'altro argomento'), (pdf('Foto', [[], []]), '1 PDF è fatto di sole immagini: Wind non può ancora leggerlo.', 'sole immagini')):
        ctx, pg = pagina(); aggiungi(pg, file, 'Biologia'); dice_avviso(pg, t, che); ctx.close()
    ctx, pg = pagina(extra={'unita': [{'uid': 'u0', 'titolo': 'La digestione', 'concettiChiave': [], 'pagine': [1, 2], 'fileId': 'sparito', 'nomeFile': 'sparito.pdf', 'prereq': []}]}); pg.evaluate("async () => { const r = Stato.prendi('pk-ai-BIO'); r.contenuto.vincoliAI.sorgentiDriveIds = []; await Stato.salva(r); await Stato.salva({ id: 'mat-FIL', type: 'materia', updatedAt: 0, codice: 'FIL', nome: 'Filosofia' }); }")
    aggiungi(pg, pdf('Etica nuova', altro('it', 6)), 'Filosofia'); pg.evaluate("() => Legami.collega([Stato.tutti('libro')[0].id])"); ok('collegat' not in pg.locator('#avvisi').inner_text() and 'argoment' not in pg.locator('#avvisi').inner_text(), 'L2 materia senza piano: nessun avviso sugli argomenti')
    aggiungi(pg, pdf('Dispensa', fonte(IT, 'La digestione', 'it')), 'Biologia'); dice_avviso(pg, '1 fonte: il piano non ha un libro da confrontare.', 'piano senza libro'); ctx.close()

    # L3: 45 PDF, il turno occupato da un altro lavoro
    ctx, pg = pagina(); nomi = list(IT); file = [pdf('Dispensa %02d' % i, fonte(IT, nomi[i % 3], 'it', i)) for i in range(12)] + [pdf('Storia %02d' % i, altro('it', i)) for i in range(25)] + [pdf('Music %02d' % i, altro('en', i)) for i in range(5)] + [pdf('Foto %02d' % i, [[]] * (i + 1)) for i in range(3)]
    pg.evaluate("async () => { await caricaChunk('copia-pdf.js', () => typeof CopiaPdf !== 'undefined'); window.__giu = 0; void CopiaPdf.turno(() => new Promise(r => { window.__molla = r; })); }")
    aggiungi(pg, file, 'Biologia'); ok(attesa(lambda: attendi_async(pg, "async () => (await navigator.locks.query()).pending.some(x => x.name === 'imc-pdf-pesante')")), 'L3 la ricerca chiede il suo turno'); ok(not pg.evaluate(LEG), 'L3 finché un altro lavoro tiene il turno non si apre nemmeno un PDF')
    pg.evaluate("() => { window.__avvisi = []; new MutationObserver(m => m.forEach(x => x.addedNodes.forEach(n => window.__avvisi.push(n.textContent)))).observe(document.querySelector('#avvisi'), { childList: true }); window.__molla(); }")
    fin = attesa(lambda: pg.wait_for_function("() => /fonti collegate/.test(document.querySelector('#avvisi').textContent)", timeout=120000)); a = pg.evaluate('() => window.__avvisi.filter(x => /collegat|argoment/.test(x))'); ok(fin and len(a) == 1 and '12 fonti collegate a 3 argomenti. Ore e date del piano non cambiano.' in a[0], 'L3 un avviso solo per 45 PDF (%s)' % a)
    pg.locator('#avvisi button', has_text='Vedi').click(); f = pg.locator('.foglio').last; t = f.inner_text(); dice = ['45 PDF aggiunti', 'Per 25 fonti non ho trovato un argomento del piano. Restano nelle loro cartelle.', '5 fonti sono in un’altra lingua: per ora Wind non le collega.', '3 PDF sono fatti di sole immagini: Wind non può ancora leggerli.', 'Vedi i 3 PDF']
    ok(all(x in t for x in dice), 'L3 riepilogo con i conti giusti (%s)' % t.replace('\n', ' ')); ok('Argoment' in t and 'nuov' not in t.lower(), 'L3 nessun conteggio di argomenti nuovi'); ok(pg.evaluate(STRETTO), 'L3 riepilogo nello schermo')
    if FOTO: pg.screenshot(path=os.path.join(FOTO, 'n53-riepilogo.png'))
    f.locator('summary').first.click(); ok(f.locator('.voce-lista').count() == 12 and '«Dispensa' in f.inner_text(), 'L3 gli argomenti dicono la fonte e la pagina'); ctx.close()

    # L4: secondo dispositivo, stessi dati e stessi PDF
    ctx, pg = pagina(); aggiungi(pg, pdf('Dispensa BIO', fonte(IT, 'La digestione', 'it')), 'Biologia'); apri(pg, 'Dispensa BIO'); carta(pg, 'Parla di'); l2 = pg.evaluate(LEG); pulisci = lambda x: {k: {**v, 'fonte': ''} for k, v in x.items()}
    ok(l2 and list(pulisci(l2).values()) == list(pulisci(legami['BIO']).values()), 'L4 due dispositivi: stesso legame (%s)' % [r['u'] for r in l2.values()])
    pg.evaluate("k => Stato.salva({ ...Stato.prendi(k), u: { u3: 7 } })", list(l2)[0]); c = carta(pg, 'Non ho trovato'); ok('Non ho trovato' in c, 'L4 un legame rovinato non fa cadere la scheda (%s)' % c); pg.evaluate('async r => { await Stato.salva(r, true); }', l2[list(l2)[0]])
    # L5
    k = list(l2)[0]; q = pg.evaluate("async () => { const l = Stato.tutti('libro').find(x => x.nome === 'Dispensa BIO'); return l.id; }"); nuovo = list(pdf_testo(fonte(IT, 'La fotosintesi', 'it', 3)))
    pg.evaluate("async ([q, d]) => { const h = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', new Uint8Array(d))), x => x.toString(16).padStart(2, '0')).join(''); await PdfCache.conserva('locale-' + h, new Uint8Array(d), h); const l = Stato.prendi(q); await Stato.salva({ ...l, pdf: [{ ...l.pdf[0], id: 'locale-' + h, versione: h }] }); }", [q, nuovo])
    pg.wait_for_function("([k, f]) => Stato.prendi(k).firma !== f", arg=[k, l2[k]['firma']], timeout=20000); c = carta(pg, 'Parla di'); ok(pg.evaluate(LEG)[k]['u'] == {'u0': [2]} and len(pg.evaluate(LEG)) == 1, 'L5 PDF sostituito: il legame è quello del file nuovo, non si sommano (%s)' % pg.evaluate(LEG)[k]['u'])
    r0 = pg.evaluate("k => Stato.prendi(k).updatedAt", k); pg.evaluate("async q => { Stato.notifica(); await Legami.collega([q], true); }", q); ok(pg.evaluate("k => Stato.prendi(k).updatedAt", k) == r0, 'L5 niente è cambiato: niente riscritto')
    pg.evaluate("async () => { const r = Stato.prendi('pk-ai-BIO'); r.contenuto = { ...r.contenuto, unita: r.contenuto.unita.slice(1) }; await Stato.salva(r); }"); c = carta(pg, 'Non ho trovato'); ok('Non ho trovato' in c, 'L5 argomento tolto dal piano: il legame segue')
    pg.evaluate("() => { Stato.elimina('pk-ai-BIO'); }"); c = carta(pg, 'Non c’è ancora un piano'); ok('Non c’è ancora un piano di Biologia' in c and attesa(lambda: pg.wait_for_function("() => !Stato.tutti('legame').length", timeout=10000)), 'L5 piano eliminato: via anche i suoi legami'); ctx.close()

    # L6: Wind sta leggendo una lezione
    ctx, pg = pagina(); pg.evaluate("() => { window.LezioneVoce = undefined; }"); pg.evaluate("async () => { await caricaChunk('lezione-voce.js', () => typeof LezioneVoce !== 'undefined').catch(() => 0); window.__parla = true; Object.defineProperty(LezioneVoce, 'parla', { get: () => { window.__letto = 1; return window.__parla; }, configurable: true }); }")
    aggiungi(pg, pdf('Dispensa', fonte(IT, 'La digestione', 'it')), 'Biologia'); pg.wait_for_function('() => window.__letto'); pg.evaluate("() => new Promise(r => requestIdleCallback(r))"); ok(not pg.evaluate(LEG), 'L6 mentre Wind legge non si lavora'); pg.evaluate("() => { window.__parla = false; }"); ok(attesa(lambda: pg.wait_for_function("() => Stato.tutti('legame').length === 1", timeout=20000)), 'L6 finito di leggere, si riprende'); ctx.close()

    # L8: l'app si chiude mentre legge i PDF appena aggiunti (chiesto da B)
    ctx, pg = pagina(); file = [pdf('Lunga %02d' % i, fonte(IT, list(IT)[i % 3], 'it', i)) for i in range(20)]; pg.evaluate("async () => { await caricaChunk('copia-pdf.js', () => typeof CopiaPdf !== 'undefined'); const v = CopiaPdf.turno; window.__n = 0; CopiaPdf.turno = (...a) => window.__n++ < 5 ? v(...a) : new Promise(() => 0); }")
    aggiungi(pg, file, 'Biologia'); pg.wait_for_function('() => window.__n > 5', timeout=60000); p0 = pg.evaluate("() => Object.fromEntries(Stato.tutti('legame').map(r => [r.id, r.updatedAt]))"); pg.reload(); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => Stato.tutti('legame').length === 5 && Stato.tutti('libro').length === 21")
    pg.evaluate("() => { window.__avvisi = []; new MutationObserver(m => m.forEach(x => x.addedNodes.forEach(n => window.__avvisi.push(n.textContent)))).observe(document.querySelector('#avvisi'), { childList: true }); }"); pg.locator('.tabbar button', has_text='Biblioteca').click()
    fin = attesa(lambda: pg.wait_for_function("() => window.__avvisi.some(x => /fonti collegate/.test(x))", timeout=60000)); pg.evaluate("() => Legami.collega([Stato.tutti('libro')[0].id], true)"); a = pg.evaluate('() => window.__avvisi.filter(x => /collegat|argoment/.test(x))'); ok(fin and len(a) == 1 and '20 fonti collegate a 3 argomenti.' in a[0], 'L8 app chiusa a metà: riaperta la Biblioteca si riprende, un avviso solo (%s)' % a)
    p1 = pg.evaluate("() => Object.fromEntries(Stato.tutti('legame').map(r => [r.id, r.updatedAt]))"); ok(len(p1) == 20 and all(p1[k] == v for k, v in p0.items()) and pg.evaluate("async () => (await LetturaPdf.cambia(() => 0)).attesi.length") == 0, 'L8 i 5 già fatti non si rifanno, nessun doppione (%d legami)' % len(p1)); ctx.close()

    # L9: un PDF fa cadere l'app. Browser vero su disco, ucciso di colpo mentre lo legge
    prof = tempfile.mkdtemp(prefix='imc-l9-'); BOMBA = "async () => { await caricaChunk('copia-pdf.js', () => typeof CopiaPdf !== 'undefined'); const v = CopiaPdf.byte; window.__letti = []; CopiaPdf.byte = f => { window.__letti.push(f.nome); return window.__ferma?.includes(f.nome) ? new Promise(() => 0) : v(f); }; }"
    def vivo(): c = pw.chromium.launch_persistent_context(prof, bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', reduced_motion='reduce', service_workers='block'); g = c.pages[0]; g.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); g.goto(ruolo_url(BASE + 'index.html', 'owner')); g.wait_for_selector('.tabbar'); return c, g
    def spia(g, ferma): g.evaluate(BOMBA); g.evaluate("f => { window.__ferma = f; window.__avvisi = []; new MutationObserver(m => m.forEach(x => x.addedNodes.forEach(n => window.__avvisi.push(n.textContent)))).observe(document.querySelector('#avvisi'), { childList: true }); }", ferma)
    AV = '() => window.__avvisi.filter(x => /collegat|argoment|saltat/.test(x))'
    ctx, pg = vivo(); pg.wait_for_function("() => Studio.pkStep().length > 0"); pp, uu = libro(IT, 'it'); pg.evaluate(SEME, ['BIO', 'Biologia', 'Manuale', pdf_testo(pp), uu, {}]); spia(pg, ['Peso 02.pdf']); file = [pdf('Peso %02d' % i, fonte(IT, list(IT)[i % 3], 'it', i)) for i in range(12)]
    aggiungi(pg, file, 'Biologia'); pg.wait_for_function("() => window.__letti.includes('Peso 02.pdf')", timeout=30000); subprocess.run(['pkill', '-9', '-f', prof]); attesa(lambda: ctx.close())
    ctx, pg = vivo(); spia(pg, []); pg.locator('.tabbar button', has_text='Biblioteca').click(); fin = attesa(lambda: pg.wait_for_function("() => window.__avvisi.some(x => /fonti collegate/.test(x))", timeout=60000)); a = pg.evaluate(AV)
    ok(fin and len(a) == 1 and '11 fonti collegate' in a[0], 'L9 riaperta: gli altri 11 letti tutti (%s)' % a); ok('Peso 02.pdf' not in pg.evaluate('() => window.__letti'), 'L9 il PDF della caduta non si riapre da solo')
    if fin: pg.locator('#avvisi button', has_text='Vedi').click(); f = pg.locator('.foglio').last; ok('1 PDF ha fatto chiudere l’app: l’ho saltato.' in f.inner_text() and (f.locator('summary').last.click(), 'Peso 02' in f.locator('details').last.inner_text())[1], 'L9 il riepilogo lo dice, col nome (%s)' % f.inner_text().replace('\n', ' ')); FOTO and pg.screenshot(path=os.path.join(FOTO, 'n53-saltato-riepilogo.png')); pg.keyboard.press('Escape')
    ctx.close(); ctx, pg = vivo(); spia(pg, []); apri(pg, 'Peso 02'); c = carta(pg, 'l’ho saltato'); ok('Mentre leggevo questo PDF l’app si è chiusa: l’ho saltato, così non si chiude ancora.' in c and pg.evaluate('() => window.__letti') == [] and not pg.evaluate(AV), 'L9 terza apertura: niente riparte da solo, la scheda dice perché (%s)' % c); ok(pg.evaluate(STRETTO), 'L9 la scheda sta nello schermo')
    if FOTO: pg.locator(CARTA).scroll_into_view_if_needed(); pg.screenshot(path=os.path.join(FOTO, 'n53-saltato.png'))
    t = pg.locator(CARTA).get_by_role('button', name='Riprova'); t.count() and t.click(); c = carta(pg, 'Parla di'); ok('Parla di 1 argomento' in c and pg.evaluate('() => window.__letti') == ['Peso 02.pdf'], 'L9 «Riprova» lo rilegge (%s)' % c)
    # cade sul libro del piano: la fonte dice il vero, e da lì si riprova
    pg.evaluate("async () => { const m = Stato.tutti('libro').find(x => x.nome === 'Manuale'); await LetturaPdf.cambia(r => { r.fermi = [m.pdf[0].id]; }); TestoPdf.daCache = (v => async (k, m2) => k.includes(m.pdf[0].id) && !window.__ok ? null : v(k, m2))(TestoPdf.daCache); for (const r of Stato.tutti('legame')) Stato.rec.delete(r.id); }")
    pg.evaluate("() => { BibliotecaPagina.stato.libro = ''; vai('biblioteca'); }"); apri(pg, 'Peso 04'); c = carta(pg, 'ha fatto chiudere'); ok('Il libro del piano di Biologia ha fatto chiudere l’app: l’ho saltato.' in c and 'non ha un libro' not in c, 'L9 saltato il libro del piano: la fonte dice il vero (%s)' % c)
    pg.evaluate("() => { window.__ok = 1; }"); t = pg.locator(CARTA).get_by_role('button', name='Riprova'); t.count() and t.click(); c = carta(pg, 'Parla di'); ok('Parla di 1 argomento' in c and pg.evaluate("async () => (await LetturaPdf.cambia(() => 0)).fermi.length") == 0, 'L9 «Riprova» vale anche per il libro del piano (%s)' % c)
    # ricaricare o chiudere non è cadere
    pg.evaluate("() => { window.__ferma = ['Lento.pdf']; }"); pg.evaluate("() => { BibliotecaPagina.stato.libro = ''; vai('biblioteca'); }"); aggiungi(pg, pdf('Lento', fonte(IT, 'La digestione', 'it', 40)), 'Biologia'); pg.wait_for_function("() => window.__letti.includes('Lento.pdf')", timeout=20000); pg.reload(); pg.wait_for_selector('.tabbar'); spia(pg, [])
    pg.locator('.tabbar button', has_text='Biblioteca').click(); ok(attesa(lambda: pg.wait_for_function("() => window.__avvisi.some(x => /1 fonte collegata/.test(x))", timeout=20000)), 'L9 pagina ricaricata mentre leggeva: il PDF si rilegge, non si salta'); ctx.close()

    # L10: la fonte cambia materia, o sta nella cartella di un'altra
    ctx, pg = pagina(); pg.evaluate("async () => { for (const [codice, nome] of [['FIL', 'Filosofia'], ['BIO2', 'Biologia applicata']]) await Stato.salva({ id: 'mat-' + codice, type: 'materia', updatedAt: 0, codice, nome }); }"); aggiungi(pg, pdf('Dispensa', fonte(IT, 'La digestione', 'it')), 'Biologia'); apri(pg, 'Dispensa'); carta(pg, 'Parla di')
    MIO = "Stato.tutti('libro').find(x => x.nome === 'Dispensa')"; pg.evaluate("async () => { await Stato.salva({ ...%s, mappa: { fonte: 'mano', tratti: [{ pdfDa: 1, pdfA: 9, stampDa: 101 }], affidabilita: 'esatta' } }); }" % MIO); pg.locator(CARTA + ' summary').click(); r = pg.locator(CARTA + ' .voce-lista'); ok(attesa(lambda: pg.wait_for_function("() => document.querySelector('[data-legami] .voce-lista')?.textContent.includes('p. 102')", timeout=10000)), 'L10 la pagina è quella stampata, come nella risposta di Wind (%s)' % r.first.inner_text().replace('\n', ' · '))
    leg = "() => { const l = %s, p = Legami.piani(Stato.tutti('libro').find(x => x.nome === 'Manuale'))[0]; return typeof Legami.legame(p, l); }" % MIO; ok(pg.evaluate(leg) == 'object', 'L10 collegata')
    pg.evaluate("async () => { const id = await Cartelle.crea('Dispense'); await Cartelle.sposta([%s.id], id); }" % MIO); ok(pg.evaluate(leg) == 'object', 'L10 in una cartella qualunque resta collegata')
    pg.evaluate("async () => { const x = Cartelle.tutte().find(c => c.mat === 'FIL'), id = x ? x.id : await Cartelle.crea('Filosofia'); if (!x) await Stato.salva({ ...Stato.prendi(id), mat: 'FIL' }); const s = await Cartelle.crea('Anno 1', id); await Cartelle.sposta([%s.id], s); }" % MIO); c = carta(pg, 'finché')
    ok('La materia è Biologia, ma la fonte sta nella cartella di Filosofia: finché non coincidono, Wind non la collega.' in c and pg.evaluate(leg) == 'undefined', 'L10 nella cartella di un’altra materia, anche in una sottocartella: esce e lo dice (%s)' % c); ok(pg.evaluate("() => %s.materia" % MIO) == 'BIO', 'L10 la materia non cambia da sola'); ok(pg.evaluate(STRETTO), 'L10 nello schermo')
    if FOTO: pg.evaluate(via); pg.locator(CARTA).scroll_into_view_if_needed(); pg.screenshot(path=os.path.join(FOTO, 'n53-altra-cartella.png'))
    pg.evaluate("async () => { await Stato.salva({ ...%s, materia: 'FIL' }); }" % MIO); c = carta(pg, 'Filosofia: quando'); ok(pg.evaluate(leg) == 'undefined' and 'Non c’è ancora un piano di Filosofia' in c, 'L10 cambiata materia: fuori dal piano di prima (%s)' % c)
    pg.evaluate("async () => { await Stato.salva({ ...%s, materia: 'BIO' }); await Cartelle.sposta([%s.id], ''); }" % (MIO, MIO)); c = carta(pg, 'Parla di'); ok('Parla di 1 argomento' in c and pg.evaluate(leg) == 'object', 'L10 rimessa a posto: torna collegata'); ctx.close()

    # L7: 600 pagine già in cache, processore rallentato di 6 volte
    ctx, pg = pagina(); r = pg.evaluate("""async pagine => { await caricaMotoreStudio(); const l = Stato.tutti('libro').find(x => x.nome === 'Manuale'), k = 'bib:' + l.pdf[0].id, t = pagine.map(r => r.join('\\n'));
      await TestoPdf.inCache(k, 'eol', t.concat(Array.from({ length: 588 }, (_, i) => 'Pagina ' + i + ' ' + t[10 + i % 4] + Array.from({ length: 300 }, (_, j) => ' voce' + (i * 37 + j * 11) % 4000).join('')))); return 1; }""", libro(IT, 'it')[0])
    aggiungi(pg, pdf('Dispensa', altro('it', 1)), 'Biologia'); pg.wait_for_function("() => Stato.tutti('legame').length === 1", timeout=30000); cdp = ctx.new_cdp_session(pg); cdp.send('Emulation.setCPUThrottlingRate', {'rate': 6}); pg.evaluate("() => vai('oggi')"); pg.evaluate("() => new Promise(r => requestIdleCallback(r, { timeout: 5000 }))")
    m = pg.evaluate("""async () => { const r = Stato.tutti('legame')[0], l = Stato.prendi(r.fonte); Stato.rec.delete(r.id); const t = await TestoPdf.daCache('bib:' + l.pdf[0].id, 'eol'); let max = 0, ora = performance.now(), via = true; const c = new MessageChannel(); c.port1.onmessage = () => { const n = performance.now(); max = Math.max(max, n - ora); ora = n; if (via) c.port2.postMessage(0); }; c.port2.postMessage(0);
      const t0 = performance.now(); await Legami.collega([l.id]); via = false; return [Math.round(max), Math.round(performance.now() - t0), Stato.tutti('legame').length]; }""")
    cdp.send('Emulation.setCPUThrottlingRate', {'rate': 1}); ok(m[2] == 1 and m[0] <= 100, 'L7 600 pagine, processore 6 volte più lento: schermo fermo al massimo %d ms, lavoro %d ms' % (m[0], m[1])); ctx.close()
    b.close()
srv.shutdown(); print('TUTTO OK' if not err else 'ERRORI %d: %s' % (len(err), err)); raise SystemExit(1 if err else 0)
