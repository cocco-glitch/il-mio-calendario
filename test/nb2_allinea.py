"""NB-2 allineamento (10/12/2026, ⭐ regola di allineamento, 4 interventi confermati dall'utente).
- G1: nella mappa del libro, toccare un argomento apre il suo menu (le stesse voci di MenuLungo.argomento: Apri nel lettore, Quiz,
      Correggi la pagina); scegliere una voce chiude prima il foglio della mappa.
- G2: la lista della scheda Indice mostra lo stesso segno di padronanza della mappa (un solo calcolo: MappaConcetti.padronanza).
- G3: una sola misura: se la domanda porta un concetto con la sua memoria FSRS ('con:'), lo stato viene da Concetti.stato
      (qui «da consolidare»: verificato in un solo giorno), non dalla % di risposte giuste (5/5); senza concetto resta la %.
- G4: «mappa» vuol dire solo la mappa del libro: la corrispondenza PDF ↔ pagine stampate si chiama «corrispondenza delle pagine».
- G5: nessun errore JS.
Due materie e due lingue come in nb2_mappa (fisiologia IT, economia EN). Servizi simulati: nessuno (tutto locale)."""
import os, re, glob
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
# domanda, citazione, risposte, giuste, concetto: q2 (potenziale, 5/5) porta il concetto «Potenziale d'azione» verificato in un solo giorno
QUIZ = [['nb2-q1', 'fisio.pdf, p. 6', 4, 1, ''], ['nb2-q2', 'fisio.pdf, p. 11', 5, 5, 'Potenziale d\'azione'], ['nb2-q3', 'econ.pdf, p. 9', 3, 1, '']]
PREPARA = """([libri, quiz]) => { const out = [];
  for (const [id, [nome, materia, file, ind]] of Object.entries(libri))
    out.push(Stato.salva({ id, type: 'libro', updatedAt: 0, nome, materia, fonte: 'nessuna', mappa: null, indice: ind.map(([capitolo, pagina]) => ({ capitolo, pagina })),
      pdf: [{ nome: file, id: 'locale-' + id, versione: 'v1', pagine: 40 }] }, true));
  const dom = quiz.map(([qid, f, , , con]) => ({ id: qid, sk: 'qc-nb2', t: 'mcq', lv: 'Sbarramento', q: 'Domanda ' + qid, o: ['a', 'b', 'c', 'd', 'e'], e: '', cit: [{ t: 'frase', f }], ...(con ? { concetto: con } : {}) }));
  out.push(Stato.salva({ id: 'qc-nb2', type: 'qcreato', updatedAt: 0, titolo: 'Quiz NB2', materia: 'Fisiologia', argomento: 'x', cosa: 'x', fonti: [], domande: dom, creato: '2026-12-10', modelli: [], scartate: 0 }, true));
  for (const [qid, , n, k] of quiz) out.push(Stato.salva({ id: 'sq-' + qid, type: 'statq', updatedAt: 0, sk: 'qc-nb2', n, ok: k, ultima: '2026-12-10', esito: k === n }, true));
  return Promise.all(out); }"""
# record di padronanza come lo scrive FineQuizUI.padronanza (07-finequizui.ts): id 'mem-con-' + Carte.hash(sk|slug)
MEMORIA = """async () => { await caricaMotoreStudio(); const g = ymd(new Date()), ch = Concetti.chiave('qc-nb2', "Potenziale d'azione");
  return Stato.salva({ id: 'mem-con-' + Carte.hash(ch), type: 'memoria', updatedAt: 0, er: 'con:' + ch, sk: 'qc-nb2', etichetta: "Potenziale d'azione",
    d: 5, s: 3, due: ymd(piuGiorni(new Date(), 3)), ultimo: g, n: 1, lapsi: 0, log: [[g, 3]], ver: [[g, 5, 5, 0]], prima: null }, true); }"""

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 360, 'height': 800})
    pagina_err = []; pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate(PREPARA, [LIBRI, QUIZ]); pg.evaluate(MEMORIA)
    # app ricaricata: i chunk si caricano dal percorso vero, non dal test
    pg.reload(); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => vai('biblioteca')"); pg.wait_for_selector('.bib-cerca')
    pg.get_by_text('Fisiologia NB2').first.click(); pg.wait_for_selector('[data-bib="mappa"]', timeout=8000)
    pg.click('[data-bib="mappa"]'); pg.wait_for_selector('.mc-albero', timeout=8000)
    st = pg.evaluate("() => Object.fromEntries([...document.querySelectorAll('.mc-nodo[data-i]')].map(e => [e.dataset.i, e.dataset.stato]))")
    ok(st.get('4') == 'da_consolidare' and st.get('2') == 'da_studiare', 'G3: il concetto con memoria FSRS decide (5/5 ma verificato in un giorno = da consolidare); senza concetto resta la %% (%s)' % st)
    # G1: tocco su un argomento → menu dell'argomento
    pg.click('.mc-nodo[data-i="2"]')
    voci = pg.locator('.lungo-menu .lungo-t').all_inner_texts() if pg.locator('.lungo-menu').count() else []
    ok(voci == ['Apri nel lettore', 'Quiz', 'Correggi la pagina'], 'G1: toccare un argomento della mappa apre il suo menu (%s)' % voci)
    if voci:
        pg.locator('.lungo-voce', has_text='Correggi la pagina').click()
        pg.get_by_text('Pagina di «1.2 Pompa sodio-potassio»').first.wait_for(timeout=5000)
        pg.wait_for_selector('.mc-albero', state='detached', timeout=5000)
        chiusa = pg.locator('.mc-albero').count() == 0
        dlg = pg.get_by_text('Pagina di «1.2 Pompa sodio-potassio»').count() > 0
        ok(chiusa and dlg, 'G1: «Correggi la pagina» chiude la mappa e chiede la pagina dell’argomento giusto (chiusa=%s, domanda=%s)' % (chiusa, dlg))
        pg.keyboard.press('Escape')
    # G2: la lista dell'indice mostra la padronanza
    pg.evaluate("() => { document.querySelectorAll('.foglio-sfondo, .lungo-sfondo').forEach(x => x.remove()); }")
    pg.get_by_role('tab', name=re.compile('Indice')).click() if pg.get_by_role('tab', name=re.compile('Indice')).count() else pg.get_by_text('Indice', exact=True).first.click()
    pg.wait_for_function("() => document.querySelector('.bib-indice [data-stato]')", timeout=8000)
    seg = pg.evaluate("() => [...document.querySelectorAll('.bib-indice > li')].map(li => { const s = li.querySelector('[data-stato]'); return s ? s.dataset.stato : null; })")
    ok(len(seg) == 7 and seg[2] == 'da_studiare' and seg[4] == 'da_consolidare' and seg[1] is None, 'G2: la lista dell’indice ha gli stessi segni della mappa, niente segno se non verificato (%s)' % seg)
    testo = pg.locator('.bib-lista', has=pg.locator('.bib-indice')).inner_text()
    ok('Corrispondenza delle pagine' in testo and 'Mappa delle pagine' not in testo, 'G4: nella scheda Indice si legge «Corrispondenza delle pagine»')
    vecchie = [f + ': ' + m.group(0) for f in glob.glob(os.path.join(QUI, '..', 'src', '**', '*.ts'), recursive=True)
               for m in re.finditer(r"['‘][^'\n]*?(?:mappa delle pagine|Conferma la mappa|Prova la mappa|Prima serve una mappa|Mappa non salvata|conferma la mappa)[^'\n]*?['’]", open(f, encoding='utf-8').read(), re.I)]
    ok(not vecchie, 'G4: nessun testo visibile chiama «mappa» la corrispondenza delle pagine (%s)' % [os.path.basename(x)[:120] for x in vecchie[:4]])
    ok(not pagina_err, 'G5: nessun errore JS (%s)' % pagina_err[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
