"""NB-2 (10/12/2026, Ondata 3b «Quaderno di studio»): mappa del libro da completare. 0 token.
La mappa nasce dall'indice del libro (numerazione 1 → 1.2 → 1.2.3; le voci senza numero in cima), ogni argomento è colorato dalla
padronanza (risposte ai quiz che citano le sue pagine), e il modo «completa» nasconde alcuni argomenti, prima i più deboli: lo studente
li scrive, quelli sbagliati entrano nel ripasso come flashcard (mazzo «Mappe dei libri»). Un refuso piccolo conta giusto.
- A (due libri: fisiologia IT, economia EN): albero dalla numerazione; i padri mancanti nascono («Capitolo 1», «1.2»); le voci senza numero in cima.
- B: colori della padronanza: 1/4 giuste = da studiare, 5/5 = consolidato, nessuna risposta = non verificato.
- C: dalla Panoramica del libro («Mappa del libro») si apre a 360 px senza scorrimento orizzontale né argomenti sovrapposti.
- D: «Completa la mappa» nasconde 1–8 argomenti, il più debole incluso; un refuso piccolo è giusto, una risposta sbagliata va nel ripasso,
     le giuste no; il riepilogo dice quante giuste.
Blocco 3 delle mappe concettuali (14/12, interventi confermati dall'utente): la vista ad albero di NB-2 non c'è più. «Mappa del libro»
crea un record 'mappa' e lo apre nell'editor delle mappe; «Completa» si chiama «Ricostruisci a memoria» (nel ⋯ dell'editor).
B, C e D provano le stesse cose sulla mappa nuova (rettangoli con data-stato, .mp-buco); il resto del blocco 3 è in mappe_partenza.py.
- E: voce tutorial in ELENCO (07-aiuti.ts). F: nessun errore JS.
Servizi simulati: nessuno (tutto locale)."""
import os, re
from playwright.sync_api import sync_playwright
from comune import servi, ai_libri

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
    # C: dalla pagina del libro: la mappa nasce nell'editor
    pg.evaluate("() => vai('biblioteca')"); pg.wait_for_selector('.bib-cerca')
    ai_libri(pg, 'Fisiologia NB2'); pg.get_by_text('Fisiologia NB2').first.click()
    pg.wait_for_selector('[data-bib="mappa"]', timeout=8000)
    pg.click('[data-bib="mappa"]'); pg.wait_for_selector('.mp-tela .mp-nodo', timeout=8000)
    pg.wait_for_function("() => document.querySelector('.mp-nodo[data-stato]')", timeout=8000)
    st = pg.evaluate("() => Object.fromEntries([...document.querySelectorAll('.mp-tela .mp-nodo')].map(e => [e.querySelector('.mp-t').textContent, e.dataset.stato || 'non_verificato']))")
    ok(st.get('Pompa sodio-potassio') == 'da_studiare' and st.get("Potenziale d'azione") == 'consolidato' and st.get('La membrana plasmatica') == 'non_verificato',
       'B (IT): colori della padronanza 1/4, 5/5, nessuna (%s)' % st)
    geo = pg.evaluate("""() => { const r = [...document.querySelectorAll('.mp-tela .mp-nodo')].map(e => e.getBoundingClientRect()).filter(x => x.width);
      let sov = 0; for (let i = 0; i < r.length; i++) for (let j = i + 1; j < r.length; j++) if (r[i].left < r[j].right && r[j].left < r[i].right && r[i].top < r[j].bottom && r[j].top < r[i].bottom) sov++;
      return { n: r.length, sov, scorre: document.documentElement.scrollWidth > 361 }; }""")
    ok(geo['n'] >= 9 and geo['sov'] == 0 and not geo['scorre'], 'C: a 360 px tutti gli argomenti, nessuno sovrapposto, niente scorrimento orizzontale della pagina (%s)' % geo)
    # D: Ricostruisci (era «Completa») dal ⋯ dell'editor
    pg.click('.mp-azioni .tendina-btn'); pg.locator('.tendina-menu button', has_text='Ricostruisci a memoria').click()
    pg.wait_for_selector('.mp-buco', timeout=8000)
    nodi = pg.evaluate("() => Object.fromEntries(Stato.tutti('mappa').find(m => m.fonte && m.fonte.libro === 'lb-nb2-it').nodi.map(n => [n.id, n.t]))")
    buchi = pg.evaluate("() => [...document.querySelectorAll('.mp-buco')].map(e => e.dataset.id)")
    pompa = next(k for k, x in nodi.items() if x == 'Pompa sodio-potassio')
    ok(1 <= len(buchi) <= 8 and pompa in buchi, 'D: da 1 a 8 argomenti nascosti, il più debole («Pompa sodio-potassio») incluso (%s)' % [nodi[k] for k in buchi])
    sbagliato = [k for k in buchi if k != pompa][:1]
    for k in buchi:
        pg.click('.mp-nodo[data-id="%s"] .mp-t' % k)
        pg.keyboard.type('Pompa sodio potasio' if k == pompa else ('Mitocondrio' if k in sbagliato else nodi[k])); pg.keyboard.press('Enter')
    pg.get_by_role('button', name='Controlla').click(); pg.wait_for_selector('.mp-giusto, .mp-sbagliato')
    esito = pg.locator('.mp-rc-stato').inner_text()
    carte = pg.evaluate("() => Carte.carte().filter(c => /^mz-mp-/.test(c.mazzo)).map(c => ({ r: c.r, f: c.f, m: Stato.prendi(c.mazzo) && Stato.prendi(c.mazzo).padre }))")
    attese = [nodi[k] for k in sbagliato]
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
