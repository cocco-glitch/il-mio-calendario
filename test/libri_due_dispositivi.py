"""25/12/2026 (due difetti alti trovati da D): due PDF DIVERSI con lo stesso nome, aggiunti su due dispositivi prima della sincronizzazione, diventavano un libro solo e il piano del primo apriva
le pagine del secondo; e un piano di una materia apriva il libro omonimo di un'altra. Materie diverse, IT e EN. Simulati: Drive e l'accesso; «Aggiungi» e la sincronizzazione sono quelli veri.
- T1 file diversi: due libri sui due dispositivi; piano, lezione, pagine confermate e copia su Drive restano ciascuno sul suo; tre sincronizzazioni dopo non riscrivono niente;
- T2 lo stesso file sui due dispositivi: un libro solo; T3 nuova edizione da un dispositivo: si chiede, e resta lo stesso libro; «libro diverso» con lo stesso file sui due: un solo «(2)»;
- T4 un dispositivo con i libri già salvati (id di prima) e uno appena installato che aggiunge gli stessi PDF prima della prima sincronizzazione: restano quelli di prima, con cartella e letture
  del nuovo; se una lezione è già legata al libro nuovo restano due; un altro file con quel nome resta un libro a parte; niente rinasce;
- T5 due omonimi e un terzo file: libro a parte «(2)», senza domande; T6 il Centro con due omonimi non scrive su nessuno dei due;
- T7 il PDF di un piano ritrovato per nome: quello della sua materia, se è uno; di un'altra solo se è l'unico della Biblioteca e il libro del piano non risulta eliminato.
- T8 il libro scritto in un piano (vincoliAI.libro o record libropiano) non impedisce la riunione, e il piano segue il libro che resta;
- T9 come T4, ma sul dispositivo nuovo titolo, materia o indice a mano sono cambiati prima della prima sincronizzazione: restano due libri, la modifica non si perde, e un piano fatto su quel libro apre il suo.
Uso: python3 test/libri_due_dispositivi.py"""
import base64, json, os, tempfile
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
QUI = os.path.dirname(os.path.abspath(__file__)); srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist')); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
src = open(os.path.join(QUI, 'sync.py'), encoding='utf8').read(); FINTO = src[src.index('FINTO = r"""') + 12:]; FINTO = FINTO[:FINTO.index('"""')]
src = open(os.path.join(QUI, 'v063_centro.py'), encoding='utf8').read(); ns = {}; exec(src[src.index('def pdf_libro'):src.index('PDF = os.path')], ns)
D = tempfile.mkdtemp()
def pdf(testo):
    f = os.path.join(D, 'x.pdf'); ns['pdf_libro'](f, {3: [testo]})
    with open(f, 'rb') as x: return base64.b64encode(x.read()).decode()
CARICA = "async () => { await caricaBibliotecaUI(); await caricaFontiStudio(); await caricaChunk('mappa-libro.js', () => typeof MappaLibro !== 'undefined'); await caricaChunk('strumenti-quiz.js', () => typeof Centro !== 'undefined'); }"
# «Aggiungi» dal dispositivo: torna l'id del PDF, il libro in cui è finito e le note
AGG = "async ([nome, b, mat, cart]) => { const f = new File([Uint8Array.from(atob(b), c => c.charCodeAt(0))], nome, { type: 'application/pdf' }), a = await BibliotecaUI.daDispositivo([f], mat, cart || ''); const l = Stato.tutti('libro').find(l => l.pdf.some(p => p.id === a.ids[0])); return { pdf: a.ids[0], libro: l && l.id, nome: l && l.nome, note: a.note }; }"
LIBRI = "() => Stato.tutti('libro').map(l => ({ id: l.id, nome: l.nome, pdf: l.pdf.map(p => p.id), prec: l.pdf.flatMap(p => (p.precedenti || []).map(v => v.id)) })).sort((a, b) => a.id < b.id ? -1 : 1)"
with sync_playwright() as p:
    b = p.chromium.launch()
    def banco():
        """Due (o più) dispositivi e un Drive finto."""
        drive = {'files': {}, 'next': 1, 'log': []}
        def acceso(nome):
            c = b.new_context(bypass_csp=True, service_workers='block', viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome')
            for u in ('**/accounts.google.com/**', '**/apis.google.com/**'): c.route(u, lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto'))
            x = c.new_page(); x.on('pageerror', lambda e: err.append(nome + ' pageerror: ' + str(e))); x.add_init_script('window.__drive = ' + json.dumps(drive) + ';' + FINTO); x.goto(BASE + 'index.html'); x.wait_for_selector('.tabbar'); x.evaluate(CARICA); return x
        def sync(x):
            x.evaluate("d => { Object.assign(window.__drive, d); window.__drive.log = []; }", drive); x.evaluate("() => Drive.sincronizza(true)"); x.wait_for_function("() => Drive.stato.sync === 'ok'")
            d = x.evaluate("() => window.__drive"); drive.update(files=d['files'], next=d['next']); return sum('/upload/' in l and 'resumable' not in l for l in d['log'])   # le scritture dei dati; «resumable» = la copia dei PDF, che il Drive finto non riceve e l'app ritenta
        return acceso, sync, drive
    def scegli(x, arg, bottone):
        """«Aggiungi» che si aspetta la domanda: tocca il pulsante e torna l'esito."""
        x.evaluate("a => { window.__a = (" + AGG + ")(a); }", arg); x.get_by_role('button', name=bottone, exact=True).click(timeout=8000); return x.evaluate("() => window.__a")

    # T1
    acceso, sync, drive = banco(); A = acceso('A'); C = acceso('B'); suo = {}
    LEGA = """async ([k, r, mat]) => { const l = Stato.prendi(r.libro); await Stato.salva({ ...FontiStudio.conferma(l, 'P' + k, [{ file: l.pdf[0].nome, da: 2, a: 4 }], Date.now()), pdf: [{ ...l.pdf[0], drive: 'copia-' + k }] });
      await caricaChunk('lezione.js', () => typeof Lezione !== 'undefined'); await Stato.salva({ id: 'lz-' + k, type: 'lezione', v: 1, updatedAt: 0, fileId: r.libro, pagine: [2, 3], titolo: k, schermate: [], pos: 0 }); await Stato.scritto(); }"""
    for mat, nome in (('Biologia', 'Lezione 1.pdf'), ('Modern History', 'Week 1 - Reading.pdf')):
        for x, chi in ((A, 'a'), (C, 'b')):
            k = chi + mat[0]; r = suo[k] = x.evaluate(AGG, [nome, pdf('Testo ' + k), mat]); x.evaluate(LEGA, [k, r, mat])
    for x in (A, C, A, C): sync(x)
    for x, chi in ((A, 'A'), (C, 'B')):
        l = x.evaluate(LIBRI); ok(len(l) == 4 and all(len(q['pdf']) == 1 and not q['prec'] for q in l), 'T1 %s: quattro file diversi, quattro libri, nessuna «versione precedente» (%s)' % (chi, [(q['nome'], len(q['prec'])) for q in l]))
        r = x.evaluate("""s => Object.entries(s).filter(([k, r]) => { const d = pdfDelLibro(r.pdf), z = Stato.prendi(Stato.prendi('lz-' + k).fileId), l = d && d.l; return !(d && d.f.id === r.pdf && z && z.id === l.id && z.pdf[0].id === r.pdf && l.risoluzioniStudio && l.risoluzioniStudio['P' + k] && l.pdf[0].drive === 'copia-' + k); }).map(x => x[0])""", suo)
        ok(r == [], 'T1 %s: piano, lezione, pagine confermate e copia su Drive restano ciascuno sul suo PDF (sbagliati: %s)' % (chi, r))
    prima = A.evaluate(LIBRI); fermi = [sync(x) for x in (A, C, A)]; ok(fermi == [0, 0, 0] and prima == A.evaluate(LIBRI) == C.evaluate(LIBRI), 'T1 tre sincronizzazioni dopo: niente si riscrive (%s)' % fermi)

    # T2, T3
    stesso = pdf('Uguale'); a, c = A.evaluate(AGG, ['Dispensa.pdf', stesso, 'Storia']), C.evaluate(AGG, ['Dispensa.pdf', stesso, 'Storia'])
    for x in (A, C, A, C): sync(x)
    n = [len([l for l in x.evaluate(LIBRI) if a['pdf'] in l['pdf']]) for x in (A, C)]; ok(a['libro'] == c['libro'] and n == [1, 1], 'T2 lo stesso file sui due dispositivi: un libro solo (%s)' % n)
    v = scegli(C, ['Dispensa.pdf', pdf('Edizione due'), 'Storia'], 'È una nuova versione')
    for x in (C, A): sync(x)
    r = [[l for l in x.evaluate(LIBRI) if l['nome'].startswith('Dispensa')] for x in (A, C)]; ok(r[0] == r[1] == [{'id': a['libro'], 'nome': 'Dispensa', 'pdf': [v['pdf']], 'prec': [a['pdf']]}], 'T3 nuova edizione da un dispositivo: stesso libro, quella di prima fra le precedenti (%s)' % r[0])
    due = pdf('Un altro libro'); d = [scegli(x, ['Dispensa.pdf', due, 'Storia'], 'È un libro diverso') for x in (A, C)]
    for x in (A, C, A): sync(x)
    r = [[l['nome'] for l in x.evaluate(LIBRI) if l['nome'].startswith('Dispensa')] for x in (A, C)]; ok(d[0]['libro'] == d[1]['libro'] and sorted(r[0]) == sorted(r[1]) == ['Dispensa', 'Dispensa (2)'], 'T3 «libro diverso», lo stesso sui due: un solo «(2)» (%s)' % r)
    A.context.close(); C.context.close()

    # T4: i libri di prima hanno l'id dal solo nome
    acceso, sync, drive = banco(); A = acceso('A'); testi = {n: pdf(n) for n in ('Anatomia.pdf', 'Cell Biology.pdf', 'Diritto privato.pdf', 'Slides.pdf')}; altro = pdf('altre slides')
    VECCHI = "async v => { for (const [n, b] of v) { const u = Uint8Array.from(atob(b), c => c.charCodeAt(0)), h = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', u)), x => x.toString(16).padStart(2, '0')).join(''), t = n.replace('.pdf', ''); await Stato.salva({ id: FontiStudio.idLibro('Medicina', t), type: 'libro', updatedAt: 0, nome: t === 'Anatomia' ? 'Il mio atlante' : t, materia: 'Medicina', fonte: 'auto', mappa: null, indice: [{ capitolo: 'Uno', pagina: 3 }], pdf: [{ nome: n, id: 'locale-' + h, versione: h, pagine: 24 }] }); } await Stato.scritto(); }"
    A.evaluate(VECCHI, list(testi.items())); sync(A); prima = A.evaluate(LIBRI)
    C = acceso('B'); cart = C.evaluate("async () => { const c = await Cartelle.crea('Primo semestre'); return c; }"); n = {}
    for k, t in testi.items(): n[k] = C.evaluate(AGG, [k, altro if k == 'Slides.pdf' else t, 'Medicina', cart if k == 'Cell Biology.pdf' else ''])
    C.evaluate("async id => { const l = Stato.prendi(id); await Stato.salva(FontiStudio.conferma(l, 'P1', [{ file: l.pdf[0].nome, da: 2, a: 4 }], Date.now())); }", n['Cell Biology.pdf']['libro'])
    C.evaluate("async id => { await Stato.salva({ id: 'lz-x', type: 'lezione', v: 1, updatedAt: 0, fileId: id, pagine: [2, 3], titolo: 'x', schermate: [], pos: 0 }); await Stato.scritto(); }", n['Diritto privato.pdf']['libro'])
    sync(C); su = json.dumps(drive); sync(A); sync(C); r = [x.evaluate(LIBRI) for x in (A, C)]; ids = [l['id'] for l in r[1]]
    ok(r[0] == r[1] and all(any(l == q for q in r[1]) for l in prima) and len(ids) == 6, 'T4 i quattro libri di prima restano; in più solo quello con una lezione e l’altro file (%s)' % [l['nome'] for l in r[1]])
    ok(not any(n[k]['libro'] in su for k in ('Anatomia.pdf', 'Cell Biology.pdf')) and not C.evaluate("ids => ids.some(id => Stato.rec.has(id) || Stato.rec.has('posto-' + id))", [n[k]['libro'] for k in ('Anatomia.pdf', 'Cell Biology.pdf')]), 'T4 i doppioni non sono mai arrivati su Drive, né restano nel Cestino')
    r = C.evaluate("([id, c]) => { const l = Stato.prendi(id); return [!!(l.risoluzioniStudio || {}).P1, l.indice.length, Cartelle.di(id) === c]; }", ['lib-medicina-cell-biology', cart]); ok(r == [True, 1, True], 'T4 pagine confermate e cartella scelte sul dispositivo nuovo passano al libro di prima, che tiene il suo indice (%s)' % r)
    ok(C.evaluate("() => Stato.prendi(Stato.prendi('lz-x').fileId)?.pdf[0].id") == n['Diritto privato.pdf']['pdf'], 'T4 la lezione già legata al libro nuovo lo trova ancora')
    C.reload(); C.wait_for_selector('.tabbar'); C.evaluate(CARICA); r = [C.evaluate(LIBRI) == A.evaluate(LIBRI), sync(C), sync(A), sync(C)]; ok(r[0] and r[2:] == [0, 0], 'T4 riaperta l’app: niente rinasce, niente si riscrive (%s)' % r)
    # la lettura dell'indice di un libro grande finisce dopo più sincronizzazioni e riscrive il libro già riunito (Biblioteca.salvaIndice: «prendi || l»), con Drive che nel frattempo non è cambiato
    C.evaluate("async id => { const l = Stato.prendi('lib-medicina-anatomia'); await Stato.salva({ ...l, id, nome: 'Anatomia', indice: [{ capitolo: '1 Tardi', pagina: 7 }], indicePdf: l.pdf[0].id, indiceIl: Date.now() }); await Stato.scritto(); }", n['Anatomia.pdf']['libro'])
    for x in (C, A, C): sync(x)
    r = [[(l['nome'], x.evaluate("id => Stato.prendi(id).indice.map(v => v.pagina)", l['id'])) for l in x.evaluate(LIBRI) if n['Anatomia.pdf']['pdf'] in l['pdf']] for x in (A, C)]; ok(r[0] == r[1] == [('Il mio atlante', [7])], 'T4 indice letto tardi: ancora un libro solo, col suo titolo e l’indice nuovo (%s)' % r[0]); A.context.close(); C.context.close()

    # T8 (unione con «il libro scritto nel piano»): il libro del dispositivo nuovo si riunisce a quello di Drive anche se un piano lo ha scritto dentro, e il piano segue quello che resta
    acceso, sync, drive = banco(); A = acceso('A'); testi = {n: pdf(n) for n in ('Istologia.pdf', 'World History.pdf')}; A.evaluate(VECCHI, list(testi.items())); sync(A); prima = A.evaluate(LIBRI); C = acceso('B')
    PIANO = """async ([id, pid, dentro]) => { const l = Stato.prendi(id); await Stato.salva({ ...l, indice: [{ capitolo: '1 Uno', pagina: 1 }], indiceIl: Date.now() }); const ref = { fileId: 'indice', nomeFile: 'Indice incollato', pagine: [1, 3] }, u = { uid: 'U1', titolo: 'Uno', prereq: [], densita: 3, minutiBase: 30, concettiChiave: [], ...ref };
      const v = { materiaCodice: l.materia, archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: ymd(piuGiorni(new Date(), 20)), livelloPartenza: 'da_zero', livelloObiettivo: 2, finestreSettimanali: [{ giornoSettimana: 1, oraInizio: '09:00', oraFine: '12:00' }], maxOreGiorno: 2, ...(dentro ? { libro: idsLibro(id) } : {}) };
      PianiAI.salvaPiano({ formato: 'pacchetto-studio', tipo: 'piano', id: pid, titolo: pid, aggiornato: '', origine: 'ai_neuro', proprio: true, giorniTeoria: 1, statoFattibilita: 'ottimale', capienza: 3, unita: [u], vincoliAI: v, giorni: [{ data: ymd(piuGiorni(new Date(), 1)), n: 1, voci: [{ k: 'M~' + pid + '~U1~L1', t: 'Uno', uid: 'U1', livelloCognitivo: 1, ora: '09:00', min: 30, sorgenteRef: ref }] }] });
      if (!dentro) await Stato.salva({ id: 'lp-' + pid, type: 'libropiano', updatedAt: 0, piano: pid, libro: idsLibro(id) }); await Stato.scritto(); }"""
    APRE = "async () => { await Studio.pronto(); return Studio.pkPiani().filter(p => /^ai-t8/.test(p.id)).map(p => [p.id, fonteUnita(p, p.unita[0])?.l.id || 'nessun libro']).sort(); }"; suoi = []
    for i, (k, t) in enumerate(testi.items()): r = C.evaluate(AGG, [k, t, 'Medicina']); suoi.append(r['libro']); C.evaluate(PIANO, [r['libro'], 'ai-t8%d' % i, i == 0])
    ok([x[1] for x in C.evaluate(APRE)] == suoi, 'T8 prima della sincronizzazione ogni piano apre il libro del dispositivo nuovo')
    for x in (C, A, C, A): sync(x)
    r = [x.evaluate(LIBRI) for x in (A, C)]; ok(r[0] == r[1] and [l['id'] for l in r[0]] == [l['id'] for l in prima], 'T8 restano i due libri di Drive, nessun doppione (%s)' % [l['id'] for l in r[1]])
    att = [['ai-t80', 'lib-medicina-istologia'], ['ai-t81', 'lib-medicina-world-history']]; r = [x.evaluate(APRE) for x in (A, C)]; ok(r == [att, att], 'T8 su tutti e due i dispositivi i piani aprono il libro rimasto (%s)' % r)
    fermi = [sync(x) for x in (A, C, A)]; ok(fermi == [0, 0, 0], 'T8 poi niente si riscrive (%s)' % fermi); A.context.close(); C.context.close()

    # T9: sul dispositivo nuovo il libro è stato ritoccato prima della prima sincronizzazione
    acceso, sync, drive = banco(); A = acceso('A'); C = acceso('B'); testi = {n: pdf('T9 %d' % i) for i, n in enumerate(('Fisiologia.pdf', 'Cell Biology.pdf', 'Statistica.pdf', 'Pharmacology x² ﬁnal.pdf', 'Anatomia.pdf'))}
    A.evaluate(VECCHI, list(testi.items())); A.evaluate("async () => { await Stato.salva({ ...Stato.tutti('libro').find(l => l.nome.startsWith('Pharma')), nome: 'Farmaci' }); await Stato.scritto(); }"); sync(A); n = {k: C.evaluate(AGG, [k, t, 'Medicina']) for k, t in testi.items()}
    C.evaluate("""async v => { for (const [id, x] of v) await Stato.salva({ ...Stato.prendi(id), ...x }); await Stato.scritto(); }""", [[n[k]['libro'], x] for k, x in (('Fisiologia.pdf', {'nome': 'Fisiologia renale'}), ('Cell Biology.pdf', {'materia': 'Genetics'}),
        ('Statistica.pdf', {'indice': [{'capitolo': 'Scritto a mano', 'pagina': 8}]}), ('Anatomia.pdf', {'nome': 'Il mio atlante'}))])
    suoi = [n[k]['libro'] for k in ('Fisiologia.pdf', 'Pharmacology x² ﬁnal.pdf')]
    for i, id in enumerate(suoi): C.evaluate(PIANO, [id, 'ai-t8%d' % i, i == 0])   # incrocio con T8: un piano sul libro col titolo cambiato, uno sul libro non toccato
    for x in (C, A, C, A): sync(x)
    r = [sorted([l['nome'], x.evaluate("id => Stato.prendi(id).materia", l['id']), x.evaluate("id => (Stato.prendi(id).indice || []).map(v => v.capitolo).join()", l['id'])] for l in x.evaluate(LIBRI)) for x in (A, C)]
    ok(r[0] == r[1] == sorted([[k, 'Medicina', 'Uno'] for k in ('Fisiologia', 'Cell Biology', 'Statistica', 'Il mio atlante')] + [['Farmaci', 'Medicina', '1 Uno'], ['Fisiologia renale', 'Medicina', '1 Uno'], ['Cell Biology', 'Genetics', ''], ['Statistica', 'Medicina', 'Scritto a mano']]),
       'T9 titolo, materia o indice a mano cambiati: due libri, niente si perde; non toccato (anche se su Drive ha un altro titolo), o con lo stesso titolo di Drive: uno solo (%s)' % r[1])
    r = [x.evaluate(APRE) for x in (A, C)]; ok(r[0] == r[1] == [['ai-t80', suoi[0]], ['ai-t81', 'lib-medicina-pharmacology-x2-final']], 'T9 il piano sul libro col titolo cambiato apre il suo, quello sul libro riunito apre quello rimasto (%s)' % r[1]); A.context.close(); C.context.close()

    # T5, T6, T7: un dispositivo solo
    ctx = b.new_context(bypass_csp=True, service_workers='block', viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome'); pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); pg.evaluate(CARICA)
    pg.evaluate("async () => { for (const r of Stato.tutti('libro')) { Stato.elimina(r.id); Stato.rec.delete(r.id); } }")
    MET = "async ([id, nome, mat, pid, pagine, x]) => { await Stato.salva({ id, type: 'libro', updatedAt: 0, nome: nome.replace('.pdf', ''), materia: mat, fonte: 'auto', mappa: null, pdf: [{ nome, id: pid, versione: 'v' + pid, pagine }], ...x }); }"
    for i in '12': pg.evaluate(MET, ['lib-fisica-lab-1~0000000' + i, 'Lab 1.pdf', 'Fisica', 'locale-' + i, 10 + int(i), {}])
    r = pg.evaluate(AGG, ['Lab 1.pdf', pdf('terzo'), 'Fisica']); ok(r['nome'] == 'Lab 1 (2)' and len(pg.evaluate(LIBRI)) == 3 and not any(l['prec'] for l in pg.evaluate(LIBRI)), 'T5 due omonimi e un terzo file: libro a parte «Lab 1 (2)», senza domande (%s)' % r['nome'])
    prima = pg.evaluate("() => JSON.stringify(Stato.tutti('libro').filter(l => /~0000000/.test(l.id)))")
    CENTRO = "async ([mat, l]) => { const prec = Stato.prendi(Centro.idLibro(mat, l.nome, l.pdf)), n = Centro.libroDa(mat, l, prec); if (!prec || JSON.stringify(prec) !== JSON.stringify(n)) await Stato.salva(n, true); return n.id; }"
    l = {'nome': 'Lab 1', 'pdf': ['Lab 1.pdf'], 'mappa': {'fonte': 'auto-etichette', 'affidabilita': 'esatta', 'tratti': [{'pdfDa': 5, 'pdfA': 9, 'stampDa': 1}]}}; r = [pg.evaluate(CENTRO, ['Fisica', l]) for _ in 'ab']
    ok(r[0] == r[1] and '~0000000' not in r[0] and pg.evaluate("() => JSON.stringify(Stato.tutti('libro').filter(l => /~0000000/.test(l.id)))") == prima, 'T6 Centro con due omonimi: la misura non finisce su nessuno dei due, e si ritrova (%s)' % r[0])
    CERCA = "([id, nome, mat]) => { const x = pdfDelLibro(id, nome, mat); return x ? x.f.id : null; }"
    for mat, altra, f in (('Diritto', 'Biologia', 'slides.pdf'), ('History', 'Physics', 'Handout.pdf')):
        k = f[0]; pg.evaluate(MET, ['lib-1' + k, f, altra, 'altra-' + k, 9, {}]); r = [pg.evaluate(CERCA, ['perso', f, m]) for m in (altra, mat, '')]
        for q, via in (('intero', "async ([id, f, m]) => { await Stato.salva({ id: 'lib-o', type: 'libro', updatedAt: 0, nome: f, materia: m, fonte: 'auto', mappa: null, pdf: [{ nome: f, id, pagine: 40 }] }); Stato.elimina('lib-o'); }"),
                       ('per sempre', "async ([id, f, m]) => { await Stato.salva({ id: 'lib-p', type: 'libro', updatedAt: 0, nome: 'Altro ' + f, materia: m, fonte: 'auto', mappa: null, pdf: [], pdfVia: { [id]: Date.now() } }); }")):
            pg.evaluate(via, [q + k, f, mat]); r += [pg.evaluate(CERCA, [q + k, f, mat]), pg.evaluate(CERCA, [q + k, f, altra])]
        ok(r == ['altra-' + k] * 3 + [None, 'altra-' + k] * 2, 'T7 «%s»: unico in Biblioteca si apre anche da un’altra materia, ma non se il libro del piano è stato eliminato (%s)' % (f, r))
        pg.evaluate(MET, ['lib-2' + k, f, mat, 'sua-' + k, 9, {}]); r = [pg.evaluate(CERCA, ['perso', f, m]) for m in (mat, altra, 'Chimica')]
        pg.evaluate(MET, ['lib-3' + k, f, mat, 'terza-' + k, 9, {}]); r.append(pg.evaluate(CERCA, ['perso', f, mat])); ok(r == ['sua-' + k, 'altra-' + k, None, None], 'T7 «%s»: due in materie diverse, vale quello della materia del piano; due nella stessa, nessuno (%s)' % (f, r))
    r = pg.evaluate("() => { const p = { id: 'ai-x', vincoliAI: { materiaCodice: 'Diritto', sorgentiDriveIds: [] }, unita: [], giorni: [] }, u = m => fonteUnita({ ...p, vincoliAI: { ...p.vincoliAI, materiaCodice: m } }, { fileId: 'interos', nomeFile: 'slides.pdf', pagine: [2, 3] })?.f.id || null; return [u('Biologia'), u('Diritto'), u('Chimica')]; }"); ok(r == ['altra-s', None, None], 'T7 lo stesso dall’unità di un piano (%s)' % r)
    b.close()
print('\n' + ('TUTTO OK' if not err else '%d FALLITI\n%s' % (len(err), '\n'.join(' - ' + e for e in err))))
raise SystemExit(1 if err else 0)
