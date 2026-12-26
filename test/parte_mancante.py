"""Libro in due parti, piano nato dall'indice, una parte nel cestino della Biblioteca o eliminata (26/12/2026, trovato da G). Prima si prendeva l'altra parte, con pagine negative (−10…−8): il lettore
apriva la parte sbagliata a pagina 1 senza dirlo, e il quiz riceveva quelle pagine.
- A parte nel cestino: lettore, lezione, quiz e «Libro e pagine» usano ancora quella, con le pagine giuste; B parte eliminata per sempre: nessun libro, e la lezione non si apre sull'altra;
- C ciò che andava bene non cambia: un solo PDF (anche con una pagina oltre la fine), parti senza numero di pagine, due file senza numerazione, unità senza pagine;
- D «Quiz» della voce con la parte eliminata: «Automatica» cerca nell'indice (prima proponeva «Indice» e poi si fermava), e un capitolo di quella parte non prende le pagine dell'altra.
Due materie, italiano e inglese; 360 px. Uso: python3 test/parte_mancante.py"""
import os, re
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m, dato=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → %s' % (dato,)))
    if not c: err.append(m)
# una fonte per volta: il libro com'è, il piano nato dall'indice con un'unità a pagine `pag`; il ritorno è [PDF, prima, ultima], o null
FONTE = """async ([mat, nome, pdf, cestino, pag]) => { const id = 'libro-' + mat; await Stato.salva({ id, type: 'libro', updatedAt: 0, nome, materia: mat, fonte: 'nessuna', mappa: null, indice: [{ capitolo: '1', pagina: 1 }], pdf, pdfCestino: cestino.map(x => ({ ...x, via: 1 })) }, true);
  const p = window.__p = { id: 'ai-prova-' + mat, titolo: nome, vincoliAI: { materiaCodice: mat, sorgentiDriveIds: [], libro: [id] }, unita: [{ uid: 'U1', titolo: 'Capitolo', fileId: 'indice', nomeFile: 'Indice', pagine: pag }], giorni: [] };
  const x = fonteUnita(p, p.unita[0]); return x ? [x.f.id, x.da, x.a] : null; }"""
P1, P2, P3 = ({'nome': 'Vol %d-%d.pdf' % (a, a + 9), 'id': 'p%d' % k, 'versione': str(k) * 64, 'pagine': 10, 'segmentoDa': a} for k, a in ((1, 1), (2, 11), (3, 21)))
SOLO = {'nome': 'Intero.pdf', 'id': 'pS', 'versione': 's' * 64, 'pagine': 30}
nudo = lambda f, *via: {k: v for k, v in f.items() if k not in via}

with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome', reduced_motion='reduce'); chiudi_rete(c, forza=True)
    pg = c.new_page(); pg.on('pageerror', lambda e: err.append('pageerror ' + str(e))); pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    for mat, nome in (('FIS', 'Fisiologia'), ('MIC', 'Microeconomics')):
        f = lambda pdf, cestino, pag: pg.evaluate(FONTE, [mat, nome, pdf, cestino, pag])
        r = f([P2], [P1], [3, 5]); ok(r == ['p1', 3, 5], 'A %s, parte 1 nel cestino: pagine 3–5 della parte 1' % nome, r)
        r = pg.evaluate("() => { const x = trattoUnita(__p, __p.unita[0]); return [x.id, x.da, x.a]; }"); ok(r == ['p1', 3, 5], 'A %s: il quiz riceve le stesse' % nome, r)
        r = f([P1, P3], [P2], [13, 14]); ok(r == ['p2', 3, 4], 'A %s, parte di mezzo nel cestino' % nome, r); r = f([P2], [P1], [13, 14]); ok(r == ['p2', 3, 4], 'A %s: le pagine della parte rimasta restano sue' % nome, r)
        for pdf, pag, che in (([P2], [3, 5], 'prima'), ([P1, P3], [13, 14], 'di mezzo'), ([P1], [13, 14], 'ultima')):
            r = f(pdf, [], pag); ok(r is None, 'B %s, parte %s eliminata: nessun libro, non un’altra parte' % (nome, che), r)
        f([P2], [], [3, 5]); pg.evaluate("async () => { await caricaChunk('lezione.js', () => typeof Lezione !== 'undefined'); void Lezione.dalPiano(__p, { k: 'k1', uid: 'U1', t: 'Capitolo', sorgenteRef: __p.unita[0] }); }")
        detto = pg.get_by_text(re.compile('Da completare in Claude')); detto.first.wait_for(); ok(not pg.locator('dialog[open]').count(), 'B %s: la lezione non si apre su un’altra parte, lo dice un avviso' % nome); detto.first.evaluate('x => x.closest("[role]").replaceChildren()')
        for che, pdf, cestino, pag, atteso in (('un solo PDF', [SOLO], [], [3, 5], ['pS', 3, 5]), ('un solo PDF, pagina oltre la fine', [SOLO], [], [40, 42], ['pS', 40, 42]), ('un solo PDF e una parte vecchia nel cestino', [SOLO], [P1], [3, 5], ['pS', 3, 5]),
                ('parti senza numero di pagine', [nudo(P1, 'pagine')], [], [500, 501], ['p1', 500, 501]), ('due file senza numerazione', [nudo(P1, 'segmentoDa'), nudo(P2, 'segmentoDa')], [], [13, 14], ['p2', 3, 4]), ('due file senza numerazione, oltre la fine', [nudo(P1, 'segmentoDa'), nudo(P2, 'segmentoDa')], [], [90, 91], ['p1', 90, 91])):
            r = f(pdf, cestino, pag); ok(r == atteso, 'C %s, %s' % (nome, che), r)
        r = pg.evaluate("() => { const x = fonteUnita(__p, { fileId: 'indice', pagine: [] }); return x ? x.l.nome : null; }"); ok(r == nome, 'C %s, unità senza pagine: il libro si trova ancora' % nome, r)
        # ---------- D ----------
        VOCE = "{ k: 'k1', uid: 'U1', t: 'Capitolo', livelloCognitivo: 1 }"; f([P2], [], [3, 5])
        pg.evaluate("async () => { await caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined'); const l = Stato.prendi(__p.vincoliAI.libro[0]); l.indice = [{ capitolo: '1 Capitolo', pagina: 3 }, { capitolo: '2 Seguito', pagina: 11 }]; l.mappa = { fonte: 'mano', affidabilita: 'esatta', tratti: [{ pdfDa: 1, pdfA: 20, stampDa: '1' }] }; await Stato.salva(l, true); await caricaFontiStudio(); }")
        pg.evaluate("() => void QuizPiano.apri(__p, " + VOCE + ")"); riga = pg.locator('dialog[open] .gruppo button', has_text='Automatica'); riga.wait_for(); t = riga.inner_text()
        ok('Indice' not in t and 'nell’indice dei tuoi libri' in t, 'D %s, parte eliminata: «Automatica» cerca nell’indice, non propone un PDF che non c’è' % nome, t)
        riga.click(); pg.locator('dialog[open]', has_text='1 Capitolo').wait_for(); r = pg.locator('dialog[open]').last.inner_text(); ok('1 Capitolo' in r and 'Vol 11-20' not in r, 'D %s: il tocco apre l’elenco degli argomenti, non le pagine dell’altra parte' % nome, r); pg.evaluate("() => document.querySelectorAll('dialog[open]').forEach(d => d.close())")
        r = pg.evaluate("() => { const l = Stato.prendi(__p.vincoliAI.libro[0]); return [0, 1].map(i => QuizPiano.interni.daVoceIndice(l, i)?.tratti.map(x => [x.id, x.da, x.a]) || null); }"); ok(r == [None, [['p2', 1, 10]]], 'D %s: il capitolo della parte che manca non prende le pagine dell’altra; quello della parte rimasta resta' % nome, r)
        # ogni parte tolta, ogni capitolo: mai una pagina che quel PDF non ha. L'atteso si ricava dalle parti rimaste, non dal codice
        CAP = [(1, 6), (7, 12), (13, 16), (17, 22), (23, 26), (27, 30)]
        def capitoli(pdf): f(pdf, [], [3, 5]); return pg.evaluate("async v => { const l = Stato.prendi(__p.vincoliAI.libro[0]); l.indice = v.map(([a], i) => ({ capitolo: (i + 1) + ' Capitolo ' + (i + 1), pagina: a })).concat({ capitolo: '7 Fine', pagina: 31 }); l.mappa = { fonte: 'mano', affidabilita: 'esatta', tratti: [{ pdfDa: 1, pdfA: 30, stampDa: '1' }] }; await Stato.salva(l, true); return v.map((_, i) => [(QuizPiano.interni.daVoceIndice(l, i)?.tratti || []).map(x => [x.id, x.da, x.a]), FontiStudio.daIndice(l, i).intervalli.map(x => [x.file, x.da, x.a])]); }", CAP)
        vere = lambda pdf, da, a: [[q, max(da, q['segmentoDa']) - q['segmentoDa'] + 1, min(a, q['segmentoDa'] + 9) - q['segmentoDa'] + 1] for q in pdf if max(da, q['segmentoDa']) <= min(a, q['segmentoDa'] + 9)]
        for che, pdf in (('nessuna parte tolta', [P1, P2, P3]), ('tolta la prima', [P2, P3]), ('tolta quella di mezzo', [P1, P3]), ('tolta l’ultima', [P1, P2]), ('resta solo la prima', [P1])):
            r = capitoli(pdf); at = [vere(pdf, *x) for x in CAP]; no = [(i + 1, x[1]) for i, (x, t) in enumerate(zip(r, at)) if x[1] != [[q['nome'], d, z] for q, d, z in t]]; ok(not no, 'D %s, %s: le fonti di studio hanno solo pagine che ci sono' % (nome, che), no)
            # un capitolo che comincia in una parte tolta e finisce in una rimasta tiene le pagine rimaste
            no = [(i + 1, x[0]) for i, (x, t) in enumerate(zip(r, at)) if x[0] != [[q['id'], d, z] for q, d, z in t]]; ok(not no, 'D %s, %s: il quiz ha solo pagine che ci sono' % (nome, che), no)
        r = capitoli([P1, nudo(P2, 'pagine')]); ok(r[2] == [[['p2', 3, 6]], [['Vol 11-20.pdf', 3, 6]]] and r[4] == [[['p2', 13, 16]], [['Vol 11-20.pdf', 13, 16]]], 'D %s, parte senza numero di pagine: come prima, non si taglia' % nome, r)
        capitoli([P1, P3]); r = pg.evaluate("() => { const l = Stato.prendi(__p.vincoliAI.libro[0]); return [FontiStudio.daIndice(l, 2).motivi.join(' '), QuizPiano.tratti(l, 13, 16)]; }"); ok('nessun segmento PDF per l’intervallo' in r[0] and r[1] == [], 'D %s, capitolo tutto nella parte tolta: nessuna pagina, e il motivo è detto' % nome, r)
        pg.evaluate("() => void QuizPiano.daVoce(Stato.prendi(__p.vincoliAI.libro[0]), 2)"); d = pg.locator('dialog[open]'); d.get_by_text('Non trovo nel PDF le pagine di «3 Capitolo 3»').wait_for(timeout=15000); r = d.last.inner_text(); ok('Genera il quiz' not in r and d.locator('button.voce-lista').count() > 0, 'D %s, «Quiz» su quel capitolo: lo dice e propone gli altri modi, non parte vuoto' % nome, r); pg.evaluate("() => document.querySelectorAll('dialog[open]').forEach(d => d.close())")
        f([P2], [P1], [3, 5]); r = pg.evaluate("() => QuizPiano.automatica(__p, " + VOCE + ", __p.vincoliAI.materiaCodice).tratti.map(x => [x.id, x.da, x.a])"); ok(r == [['p1', 3, 5]], 'D %s, parte nel cestino: «Automatica» la usa' % nome, r)
    c.close(); b.close()
srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
raise SystemExit(bool(err))
