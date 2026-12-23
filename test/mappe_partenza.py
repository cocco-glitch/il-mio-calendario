"""Mappe concettuali, blocco 3 (14/12/2026): punti di partenza e padronanza. 0 token, tutto locale.
Scheda: docs/scouting/2026-12-14-mappe-concettuali.md; interventi 1-6 della tabella di allineamento confermati dall'utente il 14/12,
direzione unslop di «Ricostruisci» confermata. Esempi da due materie e due lingue (fisiologia IT, economics EN).
- A «Mappa del libro» (Biblioteca) crea un record 'mappa' dai titoli dell'indice (fonte.libro, fonte.indice, pagina per argomento,
    padri mancanti, voci senza numero sotto il centro) e lo apre nell'editor; toccata di nuovo, riapre la stessa (niente doppioni).
- B padronanza: bordo colorato sul rettangolo con la pagina citata dai quiz (1/4 = da studiare, 5/5 = consolidato), detta anche a parole
    (nome accessibile e legenda); un rettangolo senza pagina prende il più debole dei suoi rami.
- C linguetta «p. N»: è un pulsante che apre il lettore del libro a quella pagina; «Pagina del rettangolo» nel ⋯ la aggiunge.
- D «Ricostruisci a memoria» (tenuto premuto su «Mappa del libro»): da 1 a 8 rettangoli vuoti con «?», il più debole incluso;
    un refuso piccolo è giusto, lo sbagliato va nel ripasso (mazzo della mappa sotto «Mappe»); riga «N su M giuste · 1 nel ripasso»;
    a 360 px Controlla ed Esci su una riga; «Esci» richiude i rami come prima e la mappa salvata non cambia.
- E «Ricostruisci» su una mappa dello studente (inglese, nessun libro) dal tenuto premuto nella lista Appunti.
- F Crea: «Mappa» fra le cose da creare (vuota o dai titoli dell'indice); una mappa è fonte di Quiz (il testo della mappa è l'unica fonte
    nel modulo: niente altro testo) e di Flashcard (una carta per concetto, senza AI); il selettore «Fonte» di Crea quiz ha il gruppo «Mappe».
- H intervento 7 «Mappa dai concetti dei quiz» (tenuto premuto su «Mappa del libro» e Crea › Mappa): il libro al centro, le voci
    dell'indice che hanno concetti, i concetti delle domande sotto (stesso concetto scritto diverso = un rettangolo) con la pagina citata;
    colore per concetto: la memoria FSRS del concetto vince sulla % di risposte; riaprendo entrano solo i concetti nuovi e quello che ha
    scritto lo studente resta; un libro senza concetti nei quiz non crea niente e lo dice. Fisiologia IT ed economics EN.
- G nessun errore JS, niente scorrimento orizzontale a 360 px.
Servizi simulati: nessuno (il lettore è sostituito da una spia per non aprire un PDF)."""
import os, re
from playwright.sync_api import sync_playwright
from comune import servi, attesa, ai_libri

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

def premi(pg, sel):
    """Tasto destro = tenuto premuto; lungo() ignora un secondo menu entro 600 ms dal primo (08-lungo.ts)."""
    pg.wait_for_function("() => !document.querySelector('.lungo-sfondo') && performance.now() - lungoAppena > 620")
    pg.dispatch_event(sel, 'contextmenu'); pg.wait_for_selector('.lungo-voce')
    pg.wait_for_function("() => performance.now() - lungoAppena > 520")

def voci(pg):
    return pg.eval_on_selector_all('.lungo-voce', 'v => v.map(x => x.querySelector(".lungo-t").textContent)')

def aspetta(pg, cond, ms=4000):
    attesa(lambda: pg.wait_for_function(cond, timeout=ms))

LIBRI = {
  'lb-mp3-it': ('Fisiologia MP3', 'Fisiologia', 'fisio.pdf', [
    ('Introduzione', 1), ('1.1 La membrana plasmatica', 2), ('1.2 Pompa sodio-potassio', 5), ('1.3 Canali ionici', 8),
    ('2.1 Potenziale d\'azione', 10), ('2.2.1 Sinapsi chimica', 14), ('2.2.2 Sinapsi elettrica', 17)]),
  'lb-mp3-en': ('Economics MP3', 'Economia', 'econ.pdf', [
    ('1 Introduction to fiscal policy', 1), ('1.1 Government spending', 3), ('1.2 Budget deficits', 8), ('2.1 The multiplier', 14), ('Index', 30)]),
}
QUIZ = [['mp3-q1', 'fisio.pdf, p. 6', 4, 1], ['mp3-q2', 'fisio.pdf, p. 11', 5, 5], ['mp3-q3', 'econ.pdf, p. 9', 3, 1]]
PREPARA = """([libri, quiz]) => { const out = [];
  for (const [id, [nome, materia, file, ind]] of Object.entries(libri))
    out.push(Stato.salva({ id, type: 'libro', updatedAt: 0, nome, materia, fonte: 'nessuna', mappa: null, indice: ind.map(([capitolo, pagina]) => ({ capitolo, pagina })),
      pdf: [{ nome: file, id: 'locale-' + id, versione: 'v1', pagine: 40 }] }, true));
  const dom = quiz.map(([qid, f]) => ({ id: qid, sk: 'qc-mp3', t: 'mcq', lv: 'Sbarramento', q: 'Domanda ' + qid, o: ['a', 'b', 'c', 'd', 'e'], e: '', cit: [{ t: 'frase', f }] }));
  out.push(Stato.salva({ id: 'qc-mp3', type: 'qcreato', updatedAt: 0, titolo: 'Quiz MP3', materia: 'Fisiologia', argomento: 'x', cosa: 'x', fonti: [], domande: dom, creato: '2026-12-14', modelli: [], scartate: 0 }, true));
  for (const [qid, , n, k] of quiz) out.push(Stato.salva({ id: 'sq-' + qid, type: 'statq', updatedAt: 0, sk: 'qc-mp3', n, ok: k, ultima: '2026-12-14', esito: k === n }, true));
  out.push(Stato.salva({ id: 'mp-en', type: 'mappa', updatedAt: Date.now(), titolo: 'Elasticity of demand', creato: '2026-12-14', legami: [],
    nodi: [{ id: 'n1', t: 'Elasticity of demand', padre: null }, { id: 'n2', t: 'Elastic', padre: 'n1', chiuso: 1 }, { id: 'n3', t: 'Luxury goods', padre: 'n2', rel: 'for example' },
           { id: 'n4', t: 'Inelastic', padre: 'n1' }, { id: 'n5', t: 'Insulin', padre: 'n4', rel: 'for example' }] }, true));
  return Promise.all(out); }"""
MAPPE_LIBRO = "() => Stato.tutti('mappa').filter(m => !m.deleted && m.fonte && m.fonte.libro === 'lb-mp3-it')"
CHIUDI = "() => { document.querySelectorAll('.lungo-sfondo').forEach(x => x.remove()); const d = document.querySelector('dialog.mp-sfondo'); if (d) d.querySelector('.foglio-testa .btn-testo').click(); }"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block')
    pg = ctx.new_page(); perr = []
    pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate(PREPARA, [LIBRI, QUIZ])
    pg.reload(); pg.wait_for_selector('.tabbar')

    # A: dalla pagina del libro
    pg.evaluate("() => vai('biblioteca')"); pg.wait_for_selector('.bib-cerca')
    ai_libri(pg, 'Fisiologia MP3'); pg.get_by_text('Fisiologia MP3').first.click(); pg.wait_for_selector('[data-bib="mappa"]', timeout=8000)
    pg.click('[data-bib="mappa"]'); pg.wait_for_selector('.mp-tela .mp-nodo', timeout=8000)
    rec = pg.evaluate(MAPPE_LIBRO)
    m = rec[0] if rec else {'nodi': [], 'fonte': {}}
    t = {n['t']: n for n in m['nodi']}
    padre = lambda x: next((n['t'] for n in m['nodi'] if n['id'] == t.get(x, {}).get('padre')), None)
    ok(len(rec) == 1 and m['fonte'] == {'libro': 'lb-mp3-it', 'indice': 1} and m['titolo'] == 'Fisiologia MP3' and padre('Capitolo 1') == 'Fisiologia MP3'
       and padre('Pompa sodio-potassio') == 'Capitolo 1' and t['Pompa sodio-potassio'].get('p') == 5 and padre('Sinapsi chimica') == '2.2' and padre('Introduzione') == 'Fisiologia MP3',
       'A (IT): record mappa dai titoli dell’indice, pagine, padri mancanti, voce senza numero sotto il centro (%s)' % [(n['t'], padre(n['t']), n.get('p')) for n in m['nodi']])
    pg.evaluate(CHIUDI); aspetta(pg, "() => !document.querySelector('dialog.mp-sfondo')")
    pg.click('[data-bib="mappa"]'); pg.wait_for_selector('.mp-tela .mp-nodo', timeout=8000)
    ok(len(pg.evaluate(MAPPE_LIBRO)) == 1, 'A: «Mappa del libro» toccata di nuovo riapre la stessa mappa, non ne crea un’altra')
    en = pg.evaluate("""async () => { await conMappaConcetti(); const m = MappaConcetti.daLibro(Stato.prendi('lb-mp3-en'));
      return m.nodi.map(n => [n.t, (m.nodi.find(x => x.id === n.padre) || {}).t || null, n.p || null]); }""")
    ok(['Introduction to fiscal policy', 'Economics MP3', 1] in en and ['Budget deficits', 'Introduction to fiscal policy', 8] in en and ['Index', 'Economics MP3', 30] in en,
       'A (EN): «1 …» è il padre di 1.1 e 1.2, «Index» sotto il centro, pagine al loro posto (%s)' % en)

    # B: padronanza
    aspetta(pg, "() => document.querySelector('.mp-nodo[data-stato]')")
    st = pg.evaluate("() => Object.fromEntries([...document.querySelectorAll('.mp-tela .mp-nodo')].map(e => [e.querySelector('.mp-t').textContent, [e.dataset.stato || null, e.getAttribute('aria-label')]]))")
    ok(st.get('Pompa sodio-potassio', [None])[0] == 'da_studiare' and st.get('Potenziale d\'azione', [None])[0] == 'consolidato' and st.get('Canali ionici', ['x'])[0] is None
       and st.get('Capitolo 1', [None])[0] == 'da_studiare',
       'B: bordo della padronanza (1/4 da studiare, 5/5 consolidato, nessuna risposta niente colore, il capitolo prende il più debole) (%s)' % {k: v[0] for k, v in st.items()})
    ok('da studiare' in st.get('Pompa sodio-potassio', ['', ''])[1], 'B: lo stato è detto anche a parole nel nome accessibile (%s)' % st.get('Pompa sodio-potassio'))
    leg = pg.evaluate("() => { const l = document.querySelector('.mp-legenda'); return l && !l.hidden ? l.textContent : ''; }")
    ok('Da studiare' in leg and 'Consolidato' in leg, 'B: legenda a parole in basso (%s)' % leg)

    # C: linguetta
    pg.evaluate("""async () => { await caricaFontiStudio(); await caricaChunk('lettore.js', () => typeof Lettore !== 'undefined');
      Lettore.apri = (l, f, n) => { window.__letto = [l.id, f.nome, n]; }; }""")
    lin = pg.locator('.mp-nodo button.linguetta[aria-label="Apri il libro a pagina 5"]')
    ok(lin.count() == 1, 'C: la linguetta «p. 5» è un pulsante con nome accessibile')
    if lin.count(): lin.click()
    aspetta(pg, "() => window.__letto")
    ok(pg.evaluate("() => window.__letto") == ['lb-mp3-it', 'fisio.pdf', 5], 'C: la linguetta apre il lettore del libro a pagina 5 (%s)' % pg.evaluate("() => window.__letto"))
    pg.click('.mp-tela .mp-nodo:has-text("Canali ionici") .mp-t'); pg.keyboard.press('Escape')
    pg.click('.mp-azioni .tendina-btn'); pg.locator('.tendina-menu button', has_text='Pagina del rettangolo').click()
    pg.wait_for_selector('dialog input'); pg.fill('dialog input', '8'); pg.keyboard.press('Enter')
    aspetta(pg, "() => (Stato.tutti('mappa').find(m => m.fonte && m.fonte.indice).nodi.find(n => n.t === 'Canali ionici') || {}).p === 8")
    ok(pg.evaluate("() => (Stato.tutti('mappa').find(m => m.fonte && m.fonte.indice).nodi.find(n => n.t === 'Canali ionici') || {}).p") == 8,
       'C: «Pagina del rettangolo» nel ⋯ salva la pagina del rettangolo scelto')
    pg.evaluate(CHIUDI); aspetta(pg, "() => !document.querySelector('dialog.mp-sfondo')")

    # D: Ricostruisci dal tenuto premuto di «Mappa del libro»
    # un ramo chiuso: durante la prova si apre, ma la mappa salvata non deve cambiare nemmeno se si tocca una linguetta (che salva prima di aprire il libro)
    pg.evaluate("() => { const m = Stato.tutti('mappa').find(m => m.fonte && m.fonte.indice); m.nodi.find(n => n.t === 'Capitolo 2').chiuso = 1; return Stato.salva(m); }")
    prima = pg.evaluate("() => JSON.stringify(Stato.tutti('mappa').find(m => m.fonte && m.fonte.indice).nodi)")
    premi(pg, '[data-bib="mappa"]')
    v = voci(pg)
    ok(v == ['Apri la mappa del libro', 'Ricostruisci a memoria', 'Mappa dai concetti dei quiz', 'Nuova mappa vuota sul libro'], 'D: tenuto premuto su «Mappa del libro» (%s)' % v)
    pg.locator('.lungo-voce', has_text='Ricostruisci a memoria').click()
    pg.wait_for_selector('.mp-buco', timeout=8000)
    buchi = pg.evaluate("() => [...document.querySelectorAll('.mp-buco')].map(e => e.dataset.id)")
    nodi = {n['id']: n['t'] for n in pg.evaluate("() => Stato.tutti('mappa').find(m => m.fonte && m.fonte.indice).nodi")}
    pompa = next(k for k, x in nodi.items() if x == 'Pompa sodio-potassio')
    vuoti = pg.evaluate("() => [...document.querySelectorAll('.mp-buco .mp-t')].every(e => e.textContent === '' && e.dataset.vuoto === '?')")
    ok(pg.locator('.mp-rc .mp-nodo[data-stato]').count() == 0 and pg.locator('.mp-legenda:visible').count() == 0,
       'D: durante la prova i colori della padronanza si spengono: il rosso è solo dell’errore')
    ok(1 <= len(buchi) <= 8 and pompa in buchi and vuoti, 'D: da 1 a 8 rettangoli vuoti con «?», il più debole incluso (%s)' % [nodi[k] for k in buchi])
    ok(not any(re.match(r'^(Capitolo )?\d+(\.\d+)*$', nodi[k]) for k in buchi), 'D: mai un’etichetta di sola numerazione fra i nascosti («Capitolo 1», «2.2»)')
    sbagliato = [k for k in buchi if k != pompa][:1]
    for k in buchi:
        pg.click('.mp-nodo[data-id="%s"] .mp-t' % k)
        pg.keyboard.type('Pompa sodio potasio' if k == pompa else ('Mitocondrio' if k in sbagliato else nodi[k]))
        pg.keyboard.press('Enter')
    bar = pg.evaluate("""() => { const b = [...document.querySelectorAll('.mp-rc-barra .btn')].map(x => x.getBoundingClientRect());
      return { n: b.length, riga: b.length === 2 && Math.abs(b[0].top - b[1].top) < 2, destra: Math.max(...b.map(x => x.right)), titolo: document.querySelector('.mp .foglio-testa h2, .mp .foglio-testa [id]').textContent }; }""")
    ok(bar['n'] == 2 and bar['riga'] and bar['destra'] <= 360 and ('%d di %d' % (len(buchi), len(buchi))) in bar['titolo'],
       'D: a 360 px «Controlla» ed «Esci» su una riga; il titolo conta i rettangoli scritti (%s)' % bar)
    pg.evaluate("() => { window.__letto = null; }"); pg.locator('.mp-nodo button.linguetta').first.click(); aspetta(pg, "() => window.__letto")
    ok(pg.evaluate("() => !!window.__letto") and pg.locator('.mp-buco').count() == len(buchi), 'D: durante la prova la linguetta apre il libro e la prova resta')
    pg.get_by_role('button', name='Controlla').click()
    pg.wait_for_selector('.mp-sbagliato, .mp-giusto')
    stato = pg.locator('.mp-rc-stato').inner_text()
    ok(stato == '%d su %d giuste · %d nel ripasso' % (len(buchi) - len(sbagliato), len(buchi), len(sbagliato)), 'D: riga dell’esito (%s)' % stato)
    gs = pg.evaluate("() => [...document.querySelectorAll('.mp-sbagliato .mp-giusto-t')].map(e => e.textContent)")
    ok(gs == ['Giusto: ' + nodi[k] for k in sbagliato] and pg.locator('.mp-giusto .segno-spunta').count() == len(buchi) - len(sbagliato),
       'D: spunta sui giusti, «Giusto: …» sotto lo sbagliato (%s)' % gs)
    carte = pg.evaluate("() => Carte.carte().filter(c => /^mz-mp-/.test(c.mazzo)).map(c => ({ r: c.r, f: c.f, pa: (Stato.prendi(c.mazzo) || {}).padre, pn: (Stato.prendi('mz-mappe') || {}).nome }))")
    ok(sorted(c['r'] for c in carte) == sorted(nodi[k] for k in sbagliato) and all(c['pa'] == 'mz-mappe' and c['pn'] == 'Mappe' and 'Fisiologia MP3' in c['f'] for c in carte),
       'D: solo lo sbagliato entra nel ripasso, nel mazzo della mappa sotto «Mappe» (%s)' % carte)
    pg.get_by_role('button', name='Fine').click()
    aspetta(pg, "() => !document.querySelector('.mp-rc')")
    dopo = pg.evaluate("() => JSON.stringify(Stato.tutti('mappa').find(m => m.fonte && m.fonte.indice).nodi)")
    chiusi = pg.evaluate("() => document.querySelectorAll('.mp-tela .mp-nodo').length")
    ok(dopo == prima and not pg.locator('.mp-buco').count(), 'D: «Fine» chiude la prova; la mappa salvata non cambia (%d rettangoli visibili)' % chiusi)
    pg.evaluate(CHIUDI); aspetta(pg, "() => !document.querySelector('dialog.mp-sfondo')")

    # E: mappa dello studente, in inglese, dal tenuto premuto nella lista Appunti
    pg.evaluate("() => vai('appunti')"); pg.wait_for_selector('.mp-tessera, [data-mappa-id], .voce-lista')
    sel = '.mp-tessera:has-text("Elasticity of demand")' if pg.locator('.mp-tessera:has-text("Elasticity of demand")').count() else '.voce-lista:has-text("Elasticity of demand")'
    premi(pg, sel)
    v = voci(pg)
    ok(v[:2] == ['Apri', 'Ricostruisci a memoria'] and v[-1] == 'Elimina' and len(v) <= 6, 'E: tenuto premuto su una mappa della lista (%s)' % v)
    pg.locator('.lungo-voce', has_text='Ricostruisci a memoria').click(); pg.wait_for_selector('.mp-buco', timeout=8000)
    b2 = pg.evaluate("() => [...document.querySelectorAll('.mp-buco')].map(e => e.dataset.id)")
    nodi2 = {'n2': 'Elastic', 'n3': 'Luxury goods', 'n4': 'Inelastic', 'n5': 'Insulin'}
    for k in b2:
        pg.click('.mp-nodo[data-id="%s"] .mp-t' % k); pg.keyboard.type(nodi2[k].lower()); pg.keyboard.press('Enter')
    pg.get_by_role('button', name='Controlla').click(); pg.wait_for_selector('.mp-giusto')
    ok(1 <= len(b2) <= 2 and pg.locator('.mp-rc-stato').inner_text() == '%d su %d giuste' % (len(b2), len(b2)),
       'E (EN): Ricostruisci su una mappa senza libro, maiuscole indifferenti, nessuno nel ripasso (%s, %s)' % (b2, pg.locator('.mp-rc-stato').inner_text()))
    aperta = pg.locator('.mp-tela .mp-nodo:has-text("Luxury goods")').count()
    pg.keyboard.press('Escape'); aspetta(pg, "() => !document.querySelector('.mp-rc')")
    pg.evaluate(CHIUDI); aspetta(pg, "() => !document.querySelector('dialog.mp-sfondo')")
    ch = pg.evaluate("() => Stato.prendi('mp-en').nodi.filter(n => n.chiuso).map(n => n.id)")
    ok(aperta == 1 and ch == ['n2'], 'E: durante la prova i rami chiusi si aprono; dopo, la mappa salvata li ha ancora chiusi (%s, %s)' % (aperta, ch))

    # F: Crea
    pg.evaluate("() => apriCrea()"); pg.wait_for_selector('.crea .voce-lista')
    cose = pg.eval_on_selector_all('.crea .voce-titolo', 'v => v.map(x => x.textContent)')
    ok(cose == ['Quiz', 'Flashcard', 'Appunti', 'Mappa'], 'F: «Mappa» fra le cose da creare (%s)' % cose)
    pg.locator('.crea .voce-lista', has_text='Mappa').click(); pg.wait_for_selector('.crea-indietro')
    fm = pg.eval_on_selector_all('.crea .voce-titolo', 'v => v.map(x => x.textContent)')
    ok(fm[0] == 'Mappa vuota' and 'Fisiologia MP3' in fm and 'Economics MP3' in fm, 'F: una mappa vuota o dai titoli dell’indice di un libro (%s)' % fm)
    pg.locator('.crea-indietro').click()
    pg.locator('.crea .voce-lista', has_text='Quiz').first.click(); pg.wait_for_selector('.crea-indietro')
    # 18/12 (Fase 1 · 145.4): il modulo «Crea un quiz» è tolto; dalla mappa il quiz parte diretto (CreaQuiz.daTesto, spia: niente AI)
    # (prima nel gruppo «Mappe» del selettore «Fonte» del modulo, tolto) le mappe in Crea › Quiz dicono se sono revisionate
    sotto = [pg.locator('.crea .voce-lista', has_text=t).filter(has_text='Dal testo della tua mappa').first.inner_text().replace('\n', ' · ') for t in ('Elasticity of demand', 'Fisiologia MP3')]
    ok(all('Dal testo della tua mappa · non revisionata' in x for x in sotto), 'F: in Crea › Quiz le mappe dicono se sono revisionate (%s)' % sotto)
    pg.evaluate("() => { window.__cq = []; CreaQuiz.daTesto = o => { window.__cq.push(o); }; }")
    pg.locator('.crea .voce-lista', has_text='Elasticity of demand').click()
    pg.wait_for_function("() => window.__cq.length === 1", timeout=8000)
    q = pg.evaluate("() => window.__cq[0]")
    tq = q.get('testoIncollato', '')
    ok(tq.split('\n') == ['- Elasticity of demand', '  - Elastic', '    - for example → Luxury goods', '  - Inelastic', '    - for example → Insulin'] and q.get('argomento') == 'Elasticity of demand',
       'F: quiz da una mappa: il testo della mappa è l’unica fonte, l’argomento è il titolo (%r)' % tq)
    pg.evaluate("() => document.querySelectorAll('dialog').forEach(d => d.close())")
    pg.evaluate("() => apriCrea('carte')"); pg.wait_for_selector('.crea-indietro')
    pg.locator('.crea .voce-lista', has_text='Elasticity of demand').click()
    aspetta(pg, "() => Carte.carte().some(c => c.r === 'Insulin')")
    ce = pg.evaluate("() => Carte.carte().filter(c => c.mazzo === 'mz-mp-' + Carte.hash('mp-en')).map(c => [c.f, c.r])")
    ok(sorted(r for _, r in ce) == ['Elastic', 'Inelastic', 'Insulin', 'Luxury goods'] and any('«Inelastic» for example: quale concetto?' in f for f, _ in ce),
       'F: flashcard da una mappa, una per concetto, solo dalla mappa (legame nella domanda) (%s)' % ce)

    # H: intervento 7, mappa dai concetti dei quiz (0 token)
    pg.evaluate(CHIUDI)
    pg.evaluate("""async () => { await caricaMotoreStudio(); const g = ymd(new Date()), dom = [
        ['c1', 'fisio.pdf, p. 6', 'Gradiente elettrochimico', 4, 1], ['c2', 'fisio.pdf, p. 7', 'gradiente  ELETTROCHÌMICO', 1, 0],
        ['c3', 'fisio.pdf, p. 12', 'Periodo refrattario', 5, 5], ['c7', 'fisio.pdf, p. 11', 'Potenziale di riposo', 5, 5], ['c4', 'fisio.pdf, p. 15', 'Neurotrasmettitore', 0, 0], ['c5', 'altro.pdf, p. 3', 'Fuori dal libro', 2, 2]];
      await Stato.salva({ id: 'qc-mp3c', type: 'qcreato', updatedAt: 0, titolo: 'Concetti MP3', materia: 'Fisiologia', argomento: 'x', cosa: 'x', fonti: [], creato: '2026-12-14', modelli: [], scartate: 0,
        domande: dom.map(([id, f, concetto]) => ({ id, sk: 'qc-mp3c', t: 'mcq', lv: 'Sbarramento', q: 'Domanda ' + id, o: ['a', 'b', 'c', 'd', 'e'], e: '', concetto, cit: [{ t: 'frase', f }] })) }, true);
      for (const [id, , , n, k] of dom) if (n) await Stato.salva({ id: 'sq-' + id, type: 'statq', updatedAt: 0, sk: 'qc-mp3c', n, ok: k, ultima: g, esito: k === n }, true);
      const ch = Concetti.chiave('qc-mp3c', 'Periodo refrattario'), id = 'mem-con-' + Carte.hash(ch);   // la memoria dice «da studiare», le risposte 5/5
      await Stato.salva(Concetti.aggiorna(undefined, { id, chiave: ch, sk: 'qc-mp3c', etichetta: 'Periodo refrattario', ripiego: false }, [{ ok: false }, { ok: false }, { ok: true }, { ok: false }], g), true); }""")
    pg.evaluate("() => vai('biblioteca')"); pg.wait_for_selector('.bib-cerca:visible, [data-bib="mappa"]:visible')
    if not pg.is_visible('[data-bib="mappa"]'): ai_libri(pg, 'Fisiologia MP3'); pg.get_by_text('Fisiologia MP3').first.click()
    pg.wait_for_selector('[data-bib="mappa"]', timeout=8000)
    premi(pg, '[data-bib="mappa"]'); vv = voci(pg)
    ok('Mappa dai concetti dei quiz' in vv and len(vv) <= 6 and vv[-1] == 'Nuova mappa vuota sul libro', 'H: «Mappa dai concetti dei quiz» nel tenuto premuto di «Mappa del libro» (%s)' % vv)
    pg.locator('.lungo-voce', has_text='Mappa dai concetti dei quiz').click(); pg.wait_for_selector('.mp-tela .mp-nodo', timeout=8000)
    CON = "(l) => Stato.tutti('mappa').filter(m => !m.deleted && m.fonte && m.fonte.libro === l && m.fonte.concetti)"
    rc = pg.evaluate(CON, 'lb-mp3-it'); m = rc[0] if rc else {'nodi': [], 'fonte': {}}
    t = {n['t']: n for n in m['nodi']}
    padre = lambda x: next((n['t'] for n in m['nodi'] if n['id'] == t.get(x, {}).get('padre')), None)
    ok(len(rc) == 1 and m['fonte'] == {'libro': 'lb-mp3-it', 'concetti': 1} and m['titolo'] == 'Concetti · Fisiologia MP3' and m['nodi'][0]['t'] == 'Concetti · Fisiologia MP3',
       'H: record «mappa» dai concetti, il libro al centro (%s)' % [m.get('titolo'), m.get('fonte')])
    ok(padre('Gradiente elettrochimico') == 'Pompa sodio-potassio' and padre('Periodo refrattario') == 'Potenziale d\'azione' and padre('Neurotrasmettitore') == 'Sinapsi chimica'
       and padre('Pompa sodio-potassio') == 'Concetti · Fisiologia MP3' and t.get('Gradiente elettrochimico', {}).get('p') == 6 and t.get('Pompa sodio-potassio', {}).get('p') == 5,
       'H: i concetti sotto la voce dell’indice della pagina citata, con la pagina (%s)' % [(n['t'], padre(n['t']), n.get('p')) for n in m['nodi']])
    ok(len(m['nodi']) == 8 and 'Fuori dal libro' not in t and not any('elettrochìmico' in x.lower() for x in t),
       'H: un concetto scritto in due modi è un rettangolo solo; le domande di un altro libro restano fuori (%d nodi)' % len(m['nodi']))
    aspetta(pg, "() => document.querySelector('.mp-nodo[data-stato]')")
    sti = pg.evaluate("() => Object.fromEntries([...document.querySelectorAll('.mp-nodo')].map(n => [n.querySelector('.mp-t').textContent, n.dataset.stato || '']))")
    ok(sti.get('Gradiente elettrochimico') == 'da_studiare' and sti.get('Periodo refrattario') == 'da_studiare' and sti.get('Neurotrasmettitore') == '' and sti.get('Potenziale di riposo') == 'consolidato',
       'H: colore per concetto, non della voce: 1/5 = da studiare; la memoria FSRS vince sul 5/5; 5/5 sotto una voce rossa resta consolidato; mai fatto = nessun colore (%s)' % sti)
    # lo studente scrive, poi un quiz nuovo porta un concetto: riaprendo entra solo quello
    pg.evaluate(CHIUDI); pg.wait_for_function("() => !document.querySelector('dialog.mp-sfondo')")
    pg.evaluate("""() => { const m = Stato.tutti('mappa').find(x => !x.deleted && x.fonte && x.fonte.concetti); m.nodi.push({ id: 'n99', t: 'Mia nota', padre: m.nodi[1].id }); return Stato.salva(m); }""")
    pg.evaluate("""() => { const q = Stato.prendi('qc-mp3c'); q.domande.push({ id: 'c6', sk: 'qc-mp3c', t: 'mcq', lv: 'Sbarramento', q: 'Domanda c6', o: ['a', 'b', 'c', 'd', 'e'], e: '',
      concetto: 'Gap junction', cit: [{ t: 'frase', f: 'fisio.pdf, p. 18' }] }); return Stato.salva(q, true); }""")
    pg.evaluate("() => apriMappaConcetti('lb-mp3-it')"); pg.wait_for_selector('.mp-tela .mp-nodo', timeout=8000)
    aspetta(pg, "() => /concetto nuovo/.test(document.getElementById('avvisi').textContent)")
    rc = pg.evaluate(CON, 'lb-mp3-it'); m = rc[0] if rc else {'nodi': []}
    t = {n['t']: n for n in m['nodi']}
    av = pg.evaluate("() => document.getElementById('avvisi').textContent")
    ok(len(rc) == 1 and len(m['nodi']) == 11 and padre('Gap junction') == 'Sinapsi elettrica' and 'Mia nota' in t and '1 concetto nuovo dai quiz' in av,
       'H: riaperta, entra solo il concetto nuovo e quello scritto dallo studente resta (%d nodi, %r)' % (len(m['nodi']), av))
    pg.evaluate(CHIUDI)
    # EN, da Crea: prima senza concetti (niente mappa, lo dice), poi con un concetto
    def da_crea():
        pg.evaluate("() => apriCrea('mappe')"); pg.wait_for_selector('.crea-indietro')
        fm = pg.eval_on_selector_all('.crea .voce-titolo', 'v => v.map(x => x.textContent)')
        pg.locator('.crea .voce-lista', has_text='Dai concetti dei quiz').click(); pg.wait_for_selector('dialog select')
        pg.locator('dialog select').last.select_option('lb-mp3-en')
        return fm
    fm = da_crea()
    aspetta(pg, "() => /Nessun quiz/.test(document.getElementById('avvisi').textContent)")
    ok(fm[:2] == ['Mappa vuota', 'Dai concetti dei quiz'] and not pg.evaluate(CON, 'lb-mp3-en') and 'Nessun quiz su questo libro porta ancora i concetti' in pg.evaluate("() => document.getElementById('avvisi').textContent"),
       'H: Crea › Mappa › «Dai concetti dei quiz»: un libro senza concetti non crea niente e lo dice (%s)' % fm)
    pg.evaluate("""() => Promise.all([Stato.salva({ id: 'qc-en', type: 'qcreato', updatedAt: 0, titolo: 'Fiscal', materia: 'Economia', argomento: 'x', cosa: 'x', fonti: [], creato: '2026-12-14', modelli: [], scartate: 0,
        domande: [{ id: 'e1', sk: 'qc-en', t: 'mcq', lv: 'Sbarramento', q: 'Q e1', o: ['a', 'b', 'c', 'd', 'e'], e: '', concetto: 'Fiscal multiplier', cit: [{ t: 'frase', f: 'econ.pdf, p. 15' }] }] }, true),
      Stato.salva({ id: 'sq-e1', type: 'statq', updatedAt: 0, sk: 'qc-en', n: 4, ok: 3, ultima: ymd(new Date()), esito: false }, true)])""")
    pg.evaluate("() => document.querySelectorAll('dialog').forEach(d => d.close())")
    da_crea(); pg.wait_for_selector('.mp-tela .mp-nodo', timeout=8000)
    rc = pg.evaluate(CON, 'lb-mp3-en'); m = rc[0] if rc else {'nodi': []}
    t = {n['t']: n for n in m['nodi']}
    aspetta(pg, "() => document.querySelector('.mp-nodo[data-stato]')")
    sti = pg.evaluate("() => Object.fromEntries([...document.querySelectorAll('.mp-nodo')].map(n => [n.querySelector('.mp-t').textContent, n.dataset.stato || '']))")
    ok(padre('Fiscal multiplier') == 'The multiplier' and t.get('Fiscal multiplier', {}).get('p') == 15 and sti.get('Fiscal multiplier') == 'in_consolidamento',
       'H: in inglese, da Crea: «Fiscal multiplier» sotto «The multiplier», p. 15, 3/4 = in consolidamento (%s)' % sti)
    pg.evaluate(CHIUDI)

    # G
    sw = pg.evaluate("() => document.documentElement.scrollWidth")
    ok(sw <= 361, 'G: niente scorrimento orizzontale a 360 px (%d)' % sw)
    ok(not perr, 'G: nessun errore JS (%s)' % perr[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
