"""26/12/2026: Centro quiz aperto in due finestre. Ogni passo riscriveva intera la creazione com'era all'apertura: una scheda appena arrivata
nell'altra finestra tornava «da fare» (l'app faceva rifare 18 domande già pagate), e «Applica le patch» toglieva le domande arrivate intanto.
- D1 due schede incollate in due finestre: tutte e due «arrivate», ovunque, anche andando avanti;
- D2 «Verifica le citazioni» mentre l'altra finestra riscrive la scheda 2 a metà: resta «interrotta», con la verifica;
- D3 «Applica le patch» con la scheda 2 riscritta intanto: restano le domande nuove, la patch della scheda 1 è applicata, quella per la domanda vecchia no;
- D4 piano riapprovato con una scheda arrivata intanto: resta arrivata;
- D5 creazione eliminata altrove: non ricompare, non lascia domande e lo dice.
Dati inventati, nessuna AI. Uso: python3 test/centro_due_finestre.py"""
import json, os
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, attesa
QUI = os.path.dirname(os.path.abspath(__file__)); err = []
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist'))
with open(os.path.join(QUI, 'v063_centro.py'), encoding='utf8') as f: src = f.read()
ns = {'json': json, 'os': os}; exec('import tempfile\n' + src[src.index('CRE = {'):src.index('INNESTI = ')], ns); CRE, dom, MAPPA, PDF = ns['CRE'], ns['dom'], ns['MAPPA'], ns['PDF']
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → ' + str(d)[:300]))
    if not c: err.append(m)
def risposta(*schede, a=19, rotta=0): return 'Ecco:\n```json\n' + json.dumps({'formato': 'quiz-v3', 'step': '3.3', 'quiz': [dom(s, k, s == 1 and k == rotta) for s in schede for k in range(1, a)]}, ensure_ascii=False) + '\n```'
APRI = "() => new Promise(k => conStrumentiQuiz(() => { CentroUI.apri(); k(); }))"
STATO = "() => { const r = Stato.prendi('cre-biologia-3.3'); return [r ? r.schede.map(x => x.stato).join() : 'non c’è', ...Stato.tutti('parteq').filter(p => !p.deleted).map(p => p.scheda + ':' + p.quiz.length).sort()]; }"
DUE = ['arrivata,arrivata', '1:18', '2:18']; TESTI = "() => Stato.tutti('parteq').filter(p => !p.deleted).sort((a, b) => a.scheda - b.scheda).map(p => p.quiz.filter(q => /^Nuova/.test(q.domanda)).length)"
def incolla(pg, t): pg.locator('textarea[aria-label^="Risposta dell"]').fill(t); pg.get_by_role('button', name='Leggi la risposta').click()
def pari(pg, atteso):
    """L'altra finestra riceve dal canale: si aspetta che arrivi, poi si legge."""
    attesa(pg.wait_for_function, "([f, a]) => JSON.stringify(eval(f)()) === a", arg=[STATO, json.dumps(atteso, ensure_ascii=False, separators=(',', ':'))], timeout=6000)
    return pg.evaluate(STATO)
with sync_playwright() as p:
    b = p.chromium.launch()
    def due(cre=CRE):
        c = b.new_context(bypass_csp=True, viewport={'width': 390, 'height': 844}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(c); l = []
        for i in range(2):
            pg = c.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.goto(BASE + 'index.html'); pg.wait_for_selector('.tabbar'); l.append(pg)
        l[0].evaluate("""async ([cre, mappa]) => { await new Promise(k => conStrumentiQuiz(k)); await Stato.salva(cre);
          await Stato.salva({ id: Centro.idLibro('Biologia', 'Manuale'), type: 'libro', updatedAt: 0, nome: 'Manuale', materia: 'Biologia', pdf: [{ nome: 'Manuale.pdf' }], fonte: 'auto', mappa }); }""", [cre, MAPPA])
        l[1].wait_for_function("() => Stato.prendi('cre-biologia-3.3')")
        for pg in l: pg.evaluate(APRI); pg.wait_for_selector('.centro-zona')
        return l
    # D1
    a, z = due(); incolla(a, risposta(1)); pari(z, ['arrivata,da-fare', '1:18']); incolla(z, risposta(2)); r = [z.evaluate(STATO), pari(a, DUE)]; ok(r == [DUE, DUE], 'D1 una scheda per finestra: tutte e due «arrivate»', r)
    a.get_by_role('button', name='Avanti: Controllo').click(); a.wait_for_function("() => Stato.prendi('cre-biologia-3.3').esiti.controllato"); r = [a.evaluate(STATO), pari(z, DUE)]; ok(r == [DUE, DUE], 'D1 e andando avanti nella prima finestra restano', r)
    a.context.close()
    def riscrive(z, t):
        """L'altra finestra apre il Centro ora, sceglie «Riscrivi la scheda 2» e incolla."""
        z.keyboard.press('Escape'); z.wait_for_selector('.centro-zona', state='detached'); z.evaluate(APRI); z.wait_for_selector('.centro-zona')
        while 'Passo 3 ' not in z.locator('.centro-passo').inner_text(): z.get_by_role('button', name='Torna al passo precedente').click()
        z.get_by_role('button', name='Riscrivi la scheda S02').click(); incolla(z, t)
    # D2: la lettura del PDF si ferma a metà finché l'altra finestra non ha riscritto la scheda
    a, z = due(); incolla(a, risposta(1, 2)); a.get_by_role('button', name='Avanti: Controllo').click(); a.get_by_label('Scegli dal dispositivo il PDF di Manuale').set_input_files(PDF)
    a.evaluate("() => { const f = TestoPdf.pagina; let una = 0; TestoPdf.pagina = async (...x) => { if (!una++) await new Promise(k => { window.__via = k; }); return f(...x); }; }")
    a.get_by_role('button', name='Verifica le citazioni sul PDF di Manuale').click(); a.wait_for_function('() => !!window.__via', timeout=15000)
    META = ['arrivata,interrotta', '1:18', '2:9']; pari(z, DUE); riscrive(z, risposta(2, a=10)); pari(a, META); a.evaluate('() => __via()'); a.wait_for_function("() => (Stato.prendi('cre-biologia-3.3') || {}).citazioni", timeout=15000)
    r = [a.evaluate(STATO), pari(z, META)]; ok(r == [META, META], 'D2 scheda riscritta a metà mentre si leggono le pagine del PDF: resta «interrotta»', r); a.context.close()
    # D3
    a, z = due(); incolla(a, risposta(1, 2, rotta=5)); a.get_by_role('button', name='Avanti: Controllo').click(); a.get_by_role('button', name='Correggi').first.click(); a.wait_for_selector('textarea[aria-label^="Patch JSON"]')
    ID = "([s, t]) => Stato.tutti('parteq').find(p => p.scheda === s).quiz.find(q => q.domanda.includes(t)).id"; rotta, vecchia = a.evaluate(ID, [1, ' 1.5 ']), a.evaluate(ID, [2, ' 2.5 '])
    pari(z, DUE); riscrive(z, risposta(2).replace('Domanda 2.', 'Nuova domanda 2.')); a.wait_for_function('n => JSON.stringify((%s)()) === n' % TESTI, arg='[0,18]')
    a.locator('textarea[aria-label^="Patch JSON"]').fill(json.dumps([{'id': rotta, 'opzioni': ['Falsa a 5', 'Giusta 5', 'Falsa b 5', 'Falsa c 5'], 'esatta': 1}, {'id': vecchia, 'opzioni': ['X a', 'X b', 'X c', 'X d'], 'esatta': 2}])); a.get_by_role('button', name='Applica le patch').click(); a.wait_for_selector('.centro-nota:has-text("Patch applicate a ")')
    r = [a.evaluate(TESTI), a.evaluate(STATO), a.evaluate("([r, v]) => Stato.tutti('parteq').flatMap(p => p.quiz).filter(q => q.id === r || q.id === v).map(q => q.opzioni.length + (q.opzioni.includes('X a') ? 'X' : '')).join()", [rotta, vecchia])]
    ok(r == [[0, 18], DUE, '4,4'], 'D3 patch dopo una scheda riscritta altrove: restano le domande nuove, e la patch va solo dove deve', r); a.context.close()
    # D4
    a, z = due(); a.get_by_role('button', name='Torna al passo precedente').click(); a.wait_for_function("() => /Passo 2 /.test(document.querySelector('.centro-passo').textContent)"); g = a.get_by_role('button', name='Approva il piano')
    a.locator('.centro-zona textarea').last.fill('```json\n' + json.dumps({'formato': 'mpq-1', **CRE['piano']}, ensure_ascii=False) + '\n```'); a.get_by_role('button', name='Leggi il piano').click(); g.wait_for(timeout=5000)
    incolla(z, risposta(1)); pari(a, ['arrivata,da-fare', '1:18']); g.click(); r = [a.evaluate(STATO), pari(z, ['arrivata,da-fare', '1:18'])]; ok(r == [['arrivata,da-fare', '1:18']] * 2, 'D4 piano riapprovato: la scheda arrivata intanto resta arrivata', r); a.context.close()
    # D5
    a, z = due(); z.evaluate("() => Stato.elimina('cre-biologia-3.3')"); a.wait_for_function("() => !Stato.prendi('cre-biologia-3.3')"); incolla(a, risposta(1)); r = [a.evaluate(STATO), pari(z, ['non c’è'])]
    ok(r == [['non c’è']] * 2, 'D5 creazione eliminata altrove: non ricompare e non lascia domande', r); ok('non c’è più' in a.evaluate("() => document.body.innerText") and 'Passo 1 ' in a.locator('.centro-passo').inner_text(), 'D5 e lo dice', a.locator('.centro-passo').inner_text()); b.close()
srv.shutdown(); print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK'); raise SystemExit(1 if err else 0)
