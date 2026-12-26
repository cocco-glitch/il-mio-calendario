"""25/12/2026 (casi 3 e 7, rilievi di D): «Libro e pagine» di un piano già creato, dai pulsanti, 360 px. Dati inventati, rete chiusa.
Fisiologia (italiano) e Microeconomics (inglese); PDF del dispositivo (id nuovo a ogni versione) e di Drive (stesso id, conta la data).
- L1 PDF sostituito con altre pagine: avviso nel piano e «da controllare» sulle voci; stesse pagine, o sostituito prima del piano: niente;
- L2 correggere, valori impossibili rifiutati, «Salva»: unità e voci puntano al PDF di adesso, l'avviso sparisce, giorni e ore non cambiano; «Annulla» non tocca niente;
- L3 la lezione e il quiz da una voce da controllare apre prima il foglio: «Vai avanti con le pagine di adesso», oppure «Salva» e poi la lezione con le pagine corrette; se la lezione c'è già si apre lei;
- L4 scelta del libro a mano per un piano nato dall'indice e senza un libro certo; L5 «Gestisci» mai oltre 7 voci; testo 1,25 dentro i 360 px;
- L6 il piano cambia su un altro dispositivo mentre il foglio è aperto (rilievo di D): ricalcolato, resta quello nuovo con la riga corretta qui; eliminato, non torna;
  righe non toccate, comprese quelle «da controllare», restano come sono arrivate; un argomento toccato in tutti e due, o tolto, si rilegge prima di salvare; il libro cambiato altrove resta.
Limite: un file di Drive cambiato con le stesse pagine non si segnala. Uso: python3 test/libro_piano.py"""
import io, os
from reportlab.pdfgen import canvas
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m, dato=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → %s' % (dato,)))
    if not c: err.append(m)
# opz: id vecchio e nuovo del PDF, pagine prima e ora, quando è cambiato rispetto alla nascita del piano, fileId delle unità
PIANO = """async ([mat, nome, titoli, o]) => { localStorage.setItem('imc-profilo-bio', JSON.stringify({ cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 45 }));
  await caricaChunk('motore-piano.js', () => typeof MotorePiano !== 'undefined'); await Studio.pronto(); const nato = Date.now() - 864e5, pid = 'ai-' + nato.toString(36);
  Stato.salva({ id: 'mat-' + mat, type: 'materia', updatedAt: 0, codice: mat, nome, colore: '#4a7' }, true);
  const lib = (id, n, pdf, indice = []) => Stato.salva({ id, type: 'libro', updatedAt: 0, nome: n, materia: mat, fonte: 'auto', mappa: null, indice, pdf: [pdf] }, true);
  lib('lb', nome + ' 1', { nome: 'Libro.pdf', id: o.ora, versione: 'b', pagine: o.pagOra, precedenti: [{ id: o.prima, versione: 'a', pagine: o.pagPrima, quando: nato + o.dopo }] }, o.indice ? titoli.map((t, i) => ({ capitolo: t, pagina: 1 + i * 20 })) : []);
  lib('lb2', nome + ' 2', { nome: 'Altro.pdf', id: 'pdfD', versione: 'z', pagine: 200 }, o.indice ? titoli.map((t, i) => ({ capitolo: t, pagina: 1 + i * 20 })) : []);
  const U = titoli.map((titolo, i) => ({ uid: 'U' + (i + 1), titolo, prereq: [], densita: 3, minutiBase: 60, concettiChiave: [], fileId: o.file, nomeFile: 'Libro.pdf', pagine: [1 + i * 20, 20 + i * 20] }));
  const v = { materiaCodice: mat, archetipo: 'scienze_sperimentali', sorgentiDriveIds: o.indice ? [] : [o.prima], dataTarget: ymd(piuGiorni(new Date(), 17)), livelloPartenza: 'da_zero', livelloObiettivo: 3, finestreSettimanali: [0, 1, 2, 3, 4, 5, 6].map(g => ({ giornoSettimana: g, oraInizio: '08:00', oraFine: '22:00' })), limiteSera: '22:00', maxOreGiorno: 4 };
  const x = await Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: false, unita: U, pid, titolo: '🧠 ' + nome })); if (o.voci) { x.piano.avvisiCopertura = ['uno', 'due']; x.piano.programma = { applicato: true, tenute: ['U1'], escluse: [], nonTrovati: [] }; }
  PianiAI.salvaPiano(x.piano); UI.studioPiano = pid; apriPianoDi(pid); return pid; }"""
LEGGI = "id => { const p = Stato.prendi('pk-' + id).contenuto; return { u: p.unita.map(u => [u.fileId, ...u.pagine]), v: p.giorni.flatMap(g => g.voci).filter(v => v.uid === 'U2' && v.sorgenteRef).map(v => [v.sorgenteRef.fileId, ...v.sorgenteRef.pagine].join()), ore: JSON.stringify(p.giorni.map(g => [g.data, g.voci.map(v => [v.k, v.ora, v.min])])), libro: (p.vincoliAI.libro || [])[0] }; }"
APRE = "id => { const p = Studio.pkPiani().find(x => x.id === id); return [...new Set(p.unita.map(u => fonteUnita(p, u)?.l.id || 'nessun libro'))]; }"
NUMERI = 'uno due tre quattro cinque sei sette otto nove dieci undici dodici'.split()
def pdf(n):
    b = io.BytesIO(); c = canvas.Canvas(b, invariant=1)
    for i in range(n): c.setFont('Helvetica', 30); c.drawString(72, 700, 'Pagina ' + NUMERI[i]); c.showPage()
    c.save(); return b.getvalue()
IT, EN = ('FIS', 'Fisiologia', ['Potenziale di membrana', 'Sinapsi', 'Ciclo cardiaco']), ('MIC', 'Microeconomics', ['Supply and demand', 'Elasticity', 'Monopoly'])
DISP, DRIVE = {'prima': 'locale-aaa', 'ora': 'locale-bbb', 'file': 'locale-aaa'}, {'prima': 'drv1', 'ora': 'drv1', 'file': 'drv1'}

with sync_playwright() as p:
    b = p.chromium.launch()
    def apri(m, o, scala=1):
        c = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome', reduced_motion='reduce'); chiudi_rete(c, forza=True); pg = c.new_page(); pg.on('pageerror', lambda e: err.append('pageerror ' + str(e)))
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); pg.evaluate("async s => { await Stato.salva({ ...imp(), scala: s }); applicaTema(); }", scala)
        pid = pg.evaluate(PIANO, [*m, {'pagPrima': 300, 'pagOra': 312, 'dopo': 36e5, **o}]); pg.locator('.piano-testa').wait_for(); return pg, pid
    avviso = lambda pg: pg.locator('.pai-carico', has_text='Il PDF è cambiato: controlla le pagine.')
    sotto = lambda pg: pg.locator('.voce-sotto', has_text='da controllare')
    campo = lambda pg, t: pg.get_by_label(t, exact=True)
    salva = lambda pg: pg.locator('.foglio-testa button', has_text='Salva').click()

    # L1 + L2
    for m, o, n in ((IT, DISP, 'dispositivo'), (EN, DRIVE, 'Drive')):
        pg, pid = apri(m, o); prima = pg.evaluate(LEGGI, pid); ok(avviso(pg).count() == 1 and sotto(pg).count() >= 3, 'L1 %s, %s: avviso e voci da controllare' % (m[1], n), sotto(pg).count())
        avviso(pg).locator('button').click(); pg.locator('.lp-riga').first.wait_for(); ok(pg.locator('.lp-riga').count() == 3 and '300 pagine prima, 312 ora' in pg.locator('.foglio').inner_text(), 'L2 il foglio dice pagine prima e ora, un argomento per riga')
        campo(pg, 'A pagina, ' + m[2][1]).fill('999'); salva(pg); ok(pg.locator('.lp-male').inner_text() == 'Pagine da correggere: «%s» (il PDF ha 312 pagine).' % m[2][1] and pg.evaluate(LEGGI, pid) == prima, 'L2 pagina oltre la fine: rifiutata, niente salvato')
        campo(pg, 'Da pagina, ' + m[2][1]).fill('33'); campo(pg, 'A pagina, ' + m[2][1]).fill('52'); salva(pg); pg.locator('.lp-riga').first.wait_for(state='detached'); r = pg.evaluate(LEGGI, pid)
        ok(r['u'] == [[o['ora'], 1, 20], [o['ora'], 33, 52], [o['ora'], 41, 60]] and set(r['v']) == {o['ora'] + ',33,52'}, 'L2 unità e voci con il PDF di adesso e le pagine corrette', r['u'])
        ok(r['ore'] == prima['ore'] and avviso(pg).count() == 0 and sotto(pg).count() == 0, 'L2 giorni e ore uguali, avviso sparito'); pg.context.close()
    for n, o in (('stesse pagine', {**DISP, 'pagOra': 300}), ('Drive, cambiato prima del piano', {**DRIVE, 'dopo': -36e5})):
        pg, pid = apri(IT, o); ok(avviso(pg).count() == 0 and sotto(pg).count() == 0, 'L1 %s: nessun avviso' % n); pg.context.close()

    # L3
    LEZ = "() => { window.__l = []; caricaChunk('lezione.js', () => typeof Lezione !== 'undefined').then(() => { Lezione.dalPiano = async (p, v) => { __l.push(v.sorgenteRef.pagine.join('-')); }; window.__pronta = 1; }); }"
    AVVIA = "id => { const p = Studio.pkPiani().find(x => x.id === id); conLezione('dalPiano', p, p.giorni.flatMap(g => g.voci).find(v => v.uid === 'U2' && v.livelloCognitivo === 1 && !v.isRipassoFSRS)); }"
    pg, pid = apri(IT, DISP); pg.evaluate(LEZ); pg.wait_for_function('() => window.__pronta'); prima = pg.evaluate(LEGGI, pid)
    pg.evaluate(AVVIA, pid); pg.get_by_role('button', name='Vai avanti con le pagine di adesso').click(); pg.wait_for_function('() => __l.length === 1'); ok(pg.evaluate('() => __l') == ['21-40'] and pg.evaluate(LEGGI, pid) == prima, 'L3 «Vai avanti»: la lezione parte, il piano non cambia')
    pg.evaluate(AVVIA, pid); campo(pg, 'Da pagina, Sinapsi').fill('30'); salva(pg); pg.wait_for_function('() => __l.length === 2'); ok(pg.evaluate('() => __l[1]') == '30-40', 'L3 «Salva»: la lezione usa le pagine corrette', pg.evaluate('() => __l')); pg.context.close()
    pg, pid = apri(IT, DISP); pg.evaluate(LEZ); pg.wait_for_function('() => window.__pronta'); pg.evaluate("id => { const v = Studio.pkPiani().find(x => x.id === id).giorni.flatMap(g => g.voci).find(v => v.uid === 'U2' && v.livelloCognitivo === 1 && !v.isRipassoFSRS); Stato.salva({ id: 'lz', type: 'lezione', updatedAt: 0, piano: v.k, fileId: 'lb', pagine: [21], schermate: [] }, true); }", pid)
    pg.evaluate(AVVIA, pid); pg.wait_for_function('() => __l.length === 1'); ok(pg.locator('.lp-riga').count() == 0, 'L3 lezione già fatta: si apre lei, senza il foglio'); pg.context.close()

    # L3 quiz della voce, e «Vedi» con un PDF vero di 12 pagine (la pagina disegnata e il suo numero)
    pg, pid = apri(EN, DISP); QZ = "id => { const p = Studio.pkPiani().find(x => x.id === id); CreaQuiz.dalPiano(p, p.giorni.flatMap(g => g.voci).find(v => v.uid === 'U2' && !v.isRipassoFSRS)); }"
    pg.evaluate("async () => { await caricaFontiStudio(); await caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined'); window.__q = []; QuizPiano.apri = (p, v) => { __q.push(v.sorgenteRef.pagine.join('-')); }; }")
    pg.evaluate(QZ, pid); campo(pg, 'Da pagina, Elasticity').fill('30'); salva(pg); pg.wait_for_function('() => __q.length === 1'); pg.evaluate(QZ, pid); pg.wait_for_function('() => __q.length === 2'); ok(pg.evaluate('() => __q') == ['30-40', '30-40'], 'L3 il quiz passa dal foglio una volta sola, poi usa le pagine corrette', pg.evaluate('() => __q')); pg.context.close()
    pg, pid = apri(IT, DISP); pg.evaluate("async () => { await caricaFontiStudio(); await caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined'); window.__q = []; QuizPiano.apri = (p, v) => { __q.push(v.sorgenteRef.pagine.join('-')); }; }")
    pg.evaluate("id => { const v = Studio.pkPiani().find(x => x.id === id).giorni.flatMap(g => g.voci).find(v => v.uid === 'U2' && !v.isRipassoFSRS); return Stato.salva({ id: 'qz1', type: 'qcreato', updatedAt: 0, titolo: 'Pronto', materia: 'FIS', pianoId: id, voceId: v.k, creato: '2026-12-25', domande: [{ id: 'd1', q: 'x?', o: ['a', 'b'], c: 0 }] }); }", pid)
    pg.evaluate(QZ, pid); pg.wait_for_function('() => __q.length === 1'); ok(pg.locator('.lp-riga').count() == 0, 'L3 quiz già pronto: si apre subito, senza il foglio'); pg.context.close()
    pg, pid = apri(IT, {**DISP, 'pagOra': 12, 'pagPrima': 10}); pg.evaluate("async b => { b = new Uint8Array(b); const l = Stato.prendi('lb'), h = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', b)), x => x.toString(16).padStart(2, '0')).join(''); await PdfCache.conserva('locale-' + h, b, h); await Stato.salva({ ...l, pdf: [{ ...l.pdf[0], id: 'locale-' + h, versione: h }] }); }", list(pdf(12)))
    avviso(pg).locator('button').click(); campo(pg, 'Da pagina, Sinapsi').fill('7'); pg.get_by_label('Vedi Sinapsi').click()
    try: pg.wait_for_function("() => { const t = document.querySelector('.pdf-tela'); if (!t || !t.width || !/^7 \\/ 12/.test(document.querySelector('.pdf-num').textContent)) return false; const d = t.getContext('2d').getImageData(0, 0, t.width, t.height / 3 | 0).data; let n = 0; for (let i = 0; i < d.length; i += 4) if (d[i + 3] > 200 && d[i] < 80) n++; return n > 50; }", timeout=15000); visto = True
    except Exception: visto = False
    if os.environ.get('FOTO'): pg.screenshot(path=os.path.join(os.environ['FOTO'], 'vedi.png'))
    ok(visto, 'L2 «Vedi» con un PDF vero: apre la pagina 7, disegnata'); pg.keyboard.press('Escape'); pg.locator('.pdf-tela').wait_for(state='detached'); ok(campo(pg, 'Da pagina, Sinapsi').is_visible() and campo(pg, 'Da pagina, Sinapsi').input_value() == '7', 'L2 chiuso il lettore, il foglio è lì con ciò che era scritto'); pg.context.close()

    # L4
    for m in (IT, EN):
        pg, pid = apri(m, {**DISP, 'file': 'indice', 'indice': True, 'dopo': -36e5}); ok(pg.evaluate(APRE, pid) == ['nessun libro'], 'L4 %s: due libri uguali, nessuno certo' % m[1], pg.evaluate(APRE, pid)); prima = pg.evaluate(LEGGI, pid)
        pg.get_by_label('Altre azioni del piano').click(); pg.get_by_role('menuitem', name='Libro e pagine…').click(); salva(pg); ok(pg.locator('.lp-male').inner_text() == 'Scegli il libro.', 'L4 senza libro non si salva')
        pg.get_by_label('Libro del piano').select_option('lb2'); pg.locator('.lp-riga').first.wait_for(); salva(pg); pg.locator('.lp-riga').first.wait_for(state='detached'); r = pg.evaluate(LEGGI, pid)
        ok(pg.evaluate(APRE, pid) == ['lb2'] and r['libro'] == 'lb2' and r['ore'] == prima['ore'], 'L4 scelto a mano: tutto il piano apre quello', [pg.evaluate(APRE, pid), r['u']]); pg.context.close()

    # L5
    pg, pid = apri(IT, {**DISP, 'voci': True}, 1.25); pg.get_by_label('Altre azioni del piano').click(); v = [x.strip() for x in pg.get_by_role('menuitem').all_inner_texts()]; ok(len(v) == 7 and 'Libro e pagine…' in v, 'L5 «Gestisci» con tutto acceso: 7 voci', v)
    pg.get_by_role('menuitem', name='Programma d’esame').click(); ok('2 avvisi di copertura' in pg.locator('dialog[open], .foglio').last.inner_text(), 'L5 gli avvisi di copertura stanno nel programma'); pg.context.close()
    pg, pid = apri(EN, DISP, 1.25); avviso(pg).locator('button').click(); pg.locator('.lp-riga').first.wait_for(); f = pg.evaluate("() => [...document.querySelectorAll('.foglio *')].filter(e => e.offsetParent && e.getBoundingClientRect().right > innerWidth + 1).map(e => e.className)"); ok(not f, 'L5 testo 1,25: niente esce dai 360 px', f)
    campo(pg, 'Da pagina, Elasticity').fill('25'); pg.evaluate("async () => { await caricaChunk('lettore.js', () => typeof Lettore !== 'undefined'); Lettore.apri = async (l, f, n) => { window.__v = [l && l.id, f.id, n]; }; }"); pg.get_by_label('Vedi Elasticity').click(); pg.wait_for_function('() => window.__v')
    ok(pg.evaluate('() => __v') == ['lb', 'locale-bbb', 25] and campo(pg, 'Da pagina, Elasticity').input_value() == '25', 'L2 «Vedi» apre il PDF di adesso alla pagina scritta, e il foglio resta', pg.evaluate('() => __v')); prima = pg.evaluate(LEGGI, pid); pg.locator('.foglio-testa button', has_text='Annulla').click(); ok(pg.evaluate(LEGGI, pid) == prima, 'L2 «Annulla»: il piano resta com’era'); pg.context.close()

    # L6: `altrove` fa arrivare una versione più nuova del piano (o la lapide), con lo stesso punto d'ingresso della sincronizzazione
    ALTROVE = """([id, f]) => { const r = JSON.parse(JSON.stringify(Stato.rec.get('pk-' + id))); r.updatedAt = Date.now() + 5; if (f === 'via') { delete r.contenuto; r.deleted = true; } else { new Function('p', 'U', f)(r.contenuto, k => r.contenuto.unita.find(u => u.uid === k)); r.contenuto.aggiornato = new Date(r.updatedAt).toISOString(); } Stato.unisci([r], 'unisci', true); }"""
    PIANO_ORA = "id => { const p = Stato.prendi('pk-' + id)?.contenuto; return p ? { rev: p.rev || 0, nota: p.giorni[0].voci[0]?.t, u: Object.fromEntries(p.unita.map(u => [u.uid, [u.fileId, ...u.pagine]])) } : null; }"
    RICALCOLA = "p.rev = (p.rev || 0) + 3; p.giorni[0].voci[0].t = 'Ricalcolato altrove'; "; CAMBIA = "Object.assign(U('%s'), { fileId: '%s', pagine: [%d, %d] });"
    male = lambda pg: pg.locator('.lp-male').inner_text(); chiuso = lambda pg: pg.locator('.lp-riga').first.wait_for(state='detached', timeout=5000)
    risposta = lambda pg: pg.wait_for_function("() => { const m = document.querySelector('.lp-male'); return !m || m.textContent; }")   # il foglio ha detto qualcosa, o si è chiuso
    def foglio(m, o=DISP):
        pg, pid = apri(m, o); avviso(pg).locator('button').click(); pg.locator('.lp-riga').first.wait_for(); return pg, pid
    for m in (IT, EN):
        t1, t2, t3 = m[2]
        pg, pid = foglio(m); campo(pg, 'Da pagina, ' + t2).fill('30'); pg.evaluate(ALTROVE, [pid, RICALCOLA + CAMBIA % ('U3', 'locale-bbb', 70, 90)]); salva(pg); chiuso(pg); r = pg.evaluate(PIANO_ORA, pid)
        ok(r['rev'] == 3 and r['nota'] == 'Ricalcolato altrove', 'L6 %s: ricalcolato altrove, resta il piano nuovo' % m[1], r)
        ok(r['u'] == {'U1': ['locale-bbb', 1, 20], 'U2': ['locale-bbb', 30, 40], 'U3': ['locale-bbb', 70, 90]}, 'L6 la riga corretta qui entra, quella cambiata altrove resta', r['u']); pg.context.close()
        pg, pid = foglio(m); campo(pg, 'Da pagina, ' + t2).fill('30'); pg.evaluate(ALTROVE, [pid, 'via']); salva(pg); risposta(pg)
        ok(pg.evaluate(PIANO_ORA, pid) is None, 'L6 %s: eliminato altrove, non torna' % m[1], pg.evaluate(PIANO_ORA, pid)); ok(pg.locator('.lp-male').count() == 1 and male(pg) == 'Questo piano non c’è più: è stato eliminato da un altro dispositivo.', 'L6 e il foglio lo dice'); pg.context.close()
        pg, pid = foglio(m); campo(pg, 'Da pagina, ' + t1).fill('5'); campo(pg, 'Da pagina, ' + t2).fill('30'); pg.evaluate(ALTROVE, [pid, CAMBIA % ('U2', 'locale-bbb', 25, 45)]); salva(pg); risposta(pg)
        ok(pg.locator('.lp-male').count() == 1 and male(pg) == 'Cambiato su un altro dispositivo: «%s». Ricontrolla, poi salva.' % t2 and pg.evaluate(PIANO_ORA, pid)['u']['U2'] == ['locale-bbb', 25, 45], 'L6 stesso argomento nei due dispositivi: niente salvato, il foglio lo dice', pg.evaluate(PIANO_ORA, pid))
        ok(pg.locator('.lp-riga').count() == 3 and [campo(pg, 'Da pagina, ' + t).input_value() for t in (t1, t2)] == ['5', '25'], 'L6 si vedono le pagine di adesso; le altre scritte qui restano')
        if os.environ.get('FOTO'): pg.screenshot(path=os.path.join(os.environ['FOTO'], 'cambiato-%s.png' % m[0]))
        campo(pg, 'Da pagina, ' + t2).fill('28'); salva(pg); chiuso(pg); r = pg.evaluate(PIANO_ORA, pid)['u']; ok(r['U1'] == ['locale-bbb', 5, 20] and r['U2'] == ['locale-bbb', 28, 45], 'L6 dopo il controllo si salva', r)
        pg.context.close()
        pg, pid = foglio(m); campo(pg, 'Da pagina, ' + t3).fill('50'); pg.evaluate(ALTROVE, [pid, "p.unita = p.unita.filter(u => u.uid !== 'U3'); p.giorni.forEach(g => { g.voci = g.voci.filter(v => v.uid !== 'U3'); });"]); salva(pg); risposta(pg)
        ok(pg.locator('.lp-male').count() == 1 and t3 in male(pg) and 'U3' not in pg.evaluate(PIANO_ORA, pid)['u'], 'L6 argomento toccato e tolto altrove: detto, non torna', pg.evaluate(PIANO_ORA, pid)); pg.context.close()
    # il libro: cambiato altrove e non toccato qui resta; scelto qui mentre il piano cambiava altrove si ricontrolla
    SCEGLI = "p.vincoliAI.libro = ['lb2', 'pdfD']; p.unita.forEach(u => { u.fileId = 'pdfD'; u.nomeFile = 'Altro.pdf'; });"
    pg, pid = foglio(IT); pg.evaluate(ALTROVE, [pid, SCEGLI]); salva(pg); chiuso(pg); ok(pg.evaluate(APRE, pid) == ['lb2'], 'L6 libro cambiato altrove, qui non toccato: resta quello', pg.evaluate(APRE, pid)); pg.context.close()
    pg, pid = foglio(EN); pg.get_by_label('Libro del piano').select_option('lb2'); pg.evaluate(ALTROVE, [pid, CAMBIA % ('U1', 'locale-bbb', 3, 9)]); salva(pg); risposta(pg)
    ok(pg.locator('.lp-male').count() == 1 and EN[2][0] in male(pg) and pg.evaluate(APRE, pid) == ['lb'], 'L6 libro scelto qui, un argomento cambiato altrove: prima si ricontrolla', pg.evaluate(APRE, pid))
    salva(pg); chiuso(pg); ok(pg.evaluate(APRE, pid) == ['lb2'], 'L6 poi il libro scelto vale per tutti', pg.evaluate(APRE, pid))
    pg.context.close(); b.close()
srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
raise SystemExit(1 if err else 0)
