"""NB-2 (10/12/2026, Ondata 3b «Quaderno di studio»): mappa del libro da completare. 0 token.
La mappa nasce dall'indice del libro (numerazione 1 → 1.2 → 1.2.3; le voci senza numero in cima), ogni argomento è colorato dalla
padronanza (risposte ai quiz che citano le sue pagine), e il modo «completa» nasconde alcuni argomenti, prima i più deboli: lo studente
li scrive, quelli sbagliati entrano nel ripasso come flashcard (mazzo «Mappe dei libri»). Un refuso piccolo conta giusto.
- A (due libri: fisiologia IT, economia EN): albero dalla numerazione; i padri mancanti nascono («Capitolo 1», «1.2»); le voci senza numero in cima.
- B: colori della padronanza: 1/4 giuste = da studiare, 5/5 = consolidato, nessuna risposta = non verificato.
- C: dalla Panoramica del libro («Mappa del libro») si apre a 360 px senza scorrimento orizzontale né argomenti sovrapposti.
- D: «Completa la mappa» nasconde 1–8 argomenti, il più debole incluso; un refuso piccolo è giusto, una risposta sbagliata va nel ripasso,
     le giuste no; il riepilogo dice quante giuste.
- E: voce tutorial in ELENCO (07-aiuti.ts). F: nessun errore JS.
Servizi simulati: nessuno (tutto locale)."""
import os, re
from playwright.sync_api import sync_playwright
from comune import servi

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

LIBRI = {
  'lb-nb2-it': ('Fisiologia NB2', 'Fisiologia', 'fisio.pdf', [
    ('Introduzione', 1), ('1.1 La membrana plasmatica', 2), ('1.2 Pompa sodio-potassio', 5), ('1.3 Canali ionici', 8),
    ('2.1 Potenziale d\'azione', 10), ('2.2.1 Sinapsi chimica', 14), ('2.2.2 Sinapsi elettrica', 17)]),
  'lb-nb2-en': ('Economics NB2', 'Economia', 'econ.pdf', [
    ('1 Introduction to fiscal policy', 1), ('1.1 Government spending', 3), ('1.2 Budget deficits', 8), ('2.1 The multiplier', 14), ('Index', 30)]),
}
PREPARA = """([libri, quiz]) => { const out = [];
  for (const [id, [nome, materia, file, ind]] of Object.entries(libri))
    out.push(Stato.salva({ id, type: 'libro', updatedAt: 0, nome, materia, fonte: 'nessuna', mappa: null, indice: ind.map(([capitolo, pagina]) => ({ capitolo, pagina })),
      pdf: [{ nome: file, id: 'locale-' + id, versione: 'v1', pagine: 40 }] }, true));
  const dom = quiz.map(([qid, f]) => ({ id: qid, sk: 'qc-nb2', t: 'mcq', lv: 'Sbarramento', q: 'Domanda ' + qid, o: ['a', 'b', 'c', 'd', 'e'], e: '', cit: [{ t: 'frase', f }] }));
  out.push(Stato.salva({ id: 'qc-nb2', type: 'qcreato', updatedAt: 0, titolo: 'Quiz NB2', materia: 'Fisiologia', argomento: 'x', cosa: 'x', fonti: [], domande: dom, creato: '2026-12-10', modelli: [], scartate: 0 }, true));
  for (const [qid, , n, k] of quiz) out.push(Stato.salva({ id: 'sq-' + qid, type: 'statq', updatedAt: 0, sk: 'qc-nb2', n, ok: k, ultima: '2026-12-10', esito: k === n }, true));
  return Promise.all(out); }"""
# domanda, citazione, risposte date, giuste: pompa (pp. 5-7) 1/4 → da studiare; potenziale (pp. 10-13) 5/5 → consolidato; deficits (EN, pp. 8-13) 1/3
QUIZ = [['nb2-q1', 'fisio.pdf, p. 6', 4, 1], ['nb2-q2', 'fisio.pdf, p. 11', 5, 5], ['nb2-q3', 'econ.pdf, p. 9', 3, 1]]

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 360, 'height': 800})
    pagina_err = []; pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate(PREPARA, [LIBRI, QUIZ])
    pg.evaluate("() => caricaChunk('mappa-concetti.js', () => typeof MappaConcetti !== 'undefined')")
    a = pg.evaluate("""() => { const s = n => ({ num: n.num, t: n.titolo, f: n.figli.map(s) });
      return Object.fromEntries(['lb-nb2-it', 'lb-nb2-en'].map(id => [id, MappaConcetti.albero(Stato.prendi(id).indice).map(s)])); }""")
    it, en = a['lb-nb2-it'], a['lb-nb2-en']
    ok([n['num'] for n in it] == ['', '1', '2'] and it[0]['t'] == 'Introduzione' and it[1]['t'] == 'Capitolo 1' and [x['num'] for x in it[1]['f']] == ['1.1', '1.2', '1.3']
       and [x['num'] for x in it[2]['f']] == ['2.1', '2.2'] and it[2]['f'][1]['t'] == '' and [x['t'] for x in it[2]['f'][1]['f']] == ['Sinapsi chimica', 'Sinapsi elettrica'],
       'A (IT): albero dalla numerazione, padri mancanti creati, voce senza numero in cima (%s)' % [(n['num'], n['t'], len(n['f'])) for n in it])
    ok([n['num'] for n in en] == ['1', '2', ''] and en[0]['t'] == 'Introduction to fiscal policy' and [x['num'] for x in en[0]['f']] == ['1.1', '1.2'] and en[2]['t'] == 'Index',
       'A (EN): la voce «1 …» è il padre di 1.1 e 1.2, «Index» resta in cima (%s)' % [(n['num'], n['t'], len(n['f'])) for n in en])
    # C: dalla pagina del libro
    pg.evaluate("() => vai('biblioteca')"); pg.wait_for_selector('.bib-cerca')
    pg.get_by_text('Fisiologia NB2').first.click()
    pg.wait_for_selector('[data-bib="mappa"]', timeout=8000)
    pg.click('[data-bib="mappa"]'); pg.wait_for_selector('.mc-albero', timeout=8000)
    st = pg.evaluate("""() => Object.fromEntries([...document.querySelectorAll('.mc-nodo[data-i]')].map(e => [e.dataset.i, e.dataset.stato]))""")
    ok(st.get('2') == 'da_studiare' and st.get('4') == 'consolidato' and st.get('1') == 'non_verificato', 'B (IT): colori della padronanza 1/4, 5/5, nessuna (%s)' % st)
    geo = pg.evaluate("""() => { const f = document.querySelector('.mc-albero'), r = [...document.querySelectorAll('.mc-nodo')].map(e => e.getBoundingClientRect()).filter(x => x.width);
      let sov = 0; for (let i = 0; i < r.length; i++) for (let j = i + 1; j < r.length; j++) if (r[i].left < r[j].right && r[j].left < r[i].right && r[i].top < r[j].bottom && r[j].top < r[i].bottom) sov++;
      const scorre = [...document.querySelectorAll('.mc-albero, .mc-albero *')].some(e => e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).overflowX !== 'visible') || document.documentElement.scrollWidth > 361;
      return { n: r.length, sov, scorre, destra: Math.max(...r.map(x => x.right)) }; }""")
    ok(geo['n'] >= 9 and geo['sov'] == 0 and not geo['scorre'] and geo['destra'] <= 360, 'C: a 360 px tutti gli argomenti visibili, nessuno sovrapposto, niente scorrimento orizzontale (%s)' % geo)
    # D: completa
    pg.get_by_role('button', name='Completa la mappa').click(); pg.wait_for_selector('.mc-buco input')
    buchi = pg.evaluate("() => [...document.querySelectorAll('.mc-buco')].map(e => +e.dataset.i)")
    ok(1 <= len(buchi) <= 8 and 2 in buchi, 'D: da 1 a 8 argomenti nascosti, il più debole («Pompa sodio-potassio») incluso (%s)' % buchi)
    titoli = {i: re.sub(r'^\d+(\.\d+)*\s+', '', LIBRI['lb-nb2-it'][3][i][0]) for i in range(len(LIBRI['lb-nb2-it'][3]))}
    sbagliato = [i for i in buchi if i != 2][:1]
    for i in buchi:
        v = 'Pompa sodio potasio' if i == 2 else ('Mitocondrio' if i in sbagliato else titoli[i])
        pg.fill('.mc-buco[data-i="%d"] input' % i, v)
    pg.get_by_role('button', name='Controlla').click(); pg.wait_for_selector('.mc-esito')
    esito = pg.locator('.mc-esito').inner_text()
    carte = pg.evaluate("() => Carte.carte().filter(c => /^mz-mp-/.test(c.mazzo)).map(c => ({ r: c.r, f: c.f, m: Stato.prendi(c.mazzo) && Stato.prendi(c.mazzo).padre }))")
    attese = [titoli[i] for i in sbagliato]
    ok(sorted(c['r'] for c in carte) == sorted(attese) and all(c['m'] == 'mz-mappe' for c in carte) and all('Fisiologia NB2' in c['f'] for c in carte),
       'D: solo la risposta sbagliata entra nel ripasso, il refuso piccolo è giusto (%s)' % carte)
    ok(('%d su %d' % (len(buchi) - len(sbagliato), len(buchi))) in esito, 'D: il riepilogo dice quante giuste (%s)' % esito.replace('\n', ' ')[:160])
    src = open(os.path.join(QUI, '..', 'src', 'su-richiesta', '07-aiuti.ts'), encoding='utf-8').read()
    ok(re.search(r"id: 'mappalibro'", src) is not None, 'E: voce tutorial «mappalibro» in ELENCO')
    ok(not pagina_err, 'F: nessun errore JS (%s)' % pagina_err[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
