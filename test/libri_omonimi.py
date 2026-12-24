"""24/12/2026 (6g.1.i, 6g.1.l, rilievi di D): libri con nomi che cambiano solo per punteggiatura, accenti o alfabeto, e memoria piena. Dati inventati, servizi spenti.
- O1 il Centro cercava il libro con l'id corto: scelto «Lez 1-2» come fonte riscriveva nome e PDF di «Lez 1.2», che perdeva il collegamento al file. Ora ognuno resta com'è, in italiano, inglese e greco;
- O2 la ricerca per nome trova quello giusto; un libro rinominato si ritrova dal suo PDF; scritto con altre maiuscole è lo stesso libro;
- O3 il PDF di un piano fuori dalla Biblioteca non copre il libro che c'è già con quel nome: ne diventa la versione nuova;
- O4 memoria piena durante «Aggiungi»: dice quanti sono salvati davvero, e che gli altri si perdono chiudendo l'app;
- O5 un libro già rovinato dal difetto (PDF col solo nome) non peggiora: riscelto il suo file si ricollega, e l'altro torna come libro a parte.
Uso: python3 test/libri_omonimi.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
LIBRO = "([mat, nome, id, file]) => Stato.salva({ id: Biblioteca.idLibro(mat, nome), type: 'libro', updatedAt: 0, nome, materia: mat, fonte: 'auto', mappa: null, indice: [{ capitolo: 'Uno', pagina: 3 }], pdf: [{ nome: (file || nome) + '.pdf', id, pagine: 9 }] })"
# le stesse due righe di «Avanti» nel Centro (07-centroui.ts) e di recordDi (07-strumentiquiz.ts)
CENTRO = "async ([mat, l]) => { const prec = Stato.prendi(Centro.idLibro(mat, l.nome, l.pdf)), n = Centro.libroDa(mat, l, prec); if (!prec || JSON.stringify(prec) !== JSON.stringify(n)) await Stato.salva(n, true); return n.id; }"
TUTTI = "() => Stato.tutti('libro').map(l => [l.nome, l.pdf.map(p => [p.nome, p.id || null]), (l.indice || []).length]).sort((a, b) => a[0] < b[0] ? -1 : 1)"
with sync_playwright() as pw:
    br = pw.chromium.launch()
    def pagina():
        ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(ctx, forza=True); pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror ' + str(e))); pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
        pg.evaluate("async () => { await caricaBibliotecaUI(); await caricaFontiStudio(); await caricaChunk('strumenti-quiz.js', () => typeof Centro !== 'undefined'); }"); return ctx, pg
    for mat, uno, due in (('Fisica', 'Lez 1.2', 'Lez 1-2'), ('Modern History', 'Q&A week 1', 'Q A (week 1)'), ('Storia', 'Società 1', 'Societa 1'), ('Greco', 'Εισαγωγή', 'Βιολογία')):
        ctx, pg = pagina(); pg.evaluate(LIBRO, [mat, uno, 'drive-A']); a = pg.evaluate(CENTRO, [mat, {'nome': due, 'pdf': [due + '.pdf']}]); b = pg.evaluate(CENTRO, [mat, {'nome': due, 'pdf': [due + '.pdf']}]); r = pg.evaluate(TUTTI)
        ok(r == sorted([[uno, [[uno + '.pdf', 'drive-A']], 1], [due, [[due + '.pdf', None]], 0]]) and a == b, 'O1 %s: «%s» resta col suo PDF, «%s» è un libro a parte e si ritrova (%s)' % (mat, uno, due, r)); ctx.close()
    ctx, pg = pagina(); pg.evaluate(LIBRO, ['Fisica', 'Lez 1.2', 'A']); pg.evaluate("async () => { const l = Stato.tutti('libro')[0]; await Stato.salva({ ...l, nome: 'Il mio titolo' }); }")
    q = "([n, p]) => { const l = Stato.prendi(Centro.idLibro('Fisica', n, p)); return l ? l.nome : null; }"; r = [pg.evaluate(q, x) for x in (['Lez 1.2', ['Lez 1.2.pdf']], ['Lez 1-2', ['Lez 1-2.pdf']], ['Il mio titolo', []])]
    pg.evaluate(LIBRO, ['Fisica', 'Campbell Biologia', 'B']); r.append(pg.evaluate(q, ['campbell biologia', []])); ok(r == ['Il mio titolo', None, None, 'Campbell Biologia'], 'O2 rinominato si ritrova dal PDF, il quasi omonimo no, le maiuscole non contano (%s)' % r); ctx.close()

    # O3: il PDF di un piano che in Biblioteca non c'è, con lo stesso nome di un libro che c'è
    ctx, pg = pagina(); pg.evaluate(LIBRO, ['Fisica', 'Dispensa', 'vecchio']); pg.evaluate("async () => { await caricaFontiStudio(); const t = 'Dispensa', nome = 'Dispensa.pdf', lid = FontiStudio.idPer('Fisica', t, nome); await Stato.salva(Biblioteca.unisci(Stato.prendi(lid), lid, 'Fisica', t, '', { nome, id: 'nuovo', pagine: 9 })); }"); r = pg.evaluate("() => Stato.tutti('libro').map(l => [l.pdf.map(p => p.id), (l.pdf[0].precedenti || []).map(v => v.id), l.indice.length])"); ok(r == [[['nuovo'], ['vecchio'], 1]], 'O3 stesso nome: versione nuova, la vecchia fra le precedenti, l’indice resta (%s)' % r); ctx.close()

    # O5: com'è rimasto dopo il difetto: id e indice di «Lez 1.2», nome e PDF di «Lez 1-2», senza il collegamento
    ctx, pg = pagina(); pg.evaluate("async () => { await Stato.salva({ id: 'lib-fisica-lez-1-2', type: 'libro', updatedAt: 0, nome: 'Lez 1-2', materia: 'Fisica', fonte: 'auto', mappa: null, indice: [{ capitolo: 'Uno', pagina: 3 }], pdf: [{ nome: 'Lez 1-2.pdf' }] }); window.serveGoogle = () => false; }")
    prima = pg.evaluate(TUTTI); pg.evaluate(CENTRO, ['Fisica', {'nome': 'Lez 1-2', 'pdf': ['Lez 1-2.pdf']}]); ok(pg.evaluate(TUTTI) == prima, 'O5 scelto di nuovo nel Centro: resta com’è')
    pg.evaluate("async () => { window.scegliFileDrive = async () => [{ id: 'B', name: 'Lez 1-2.pdf' }, { id: 'A', name: 'Lez 1.2.pdf' }]; await BibliotecaUI.daDrive('Fisica', ''); }"); r = pg.evaluate(TUTTI); ok(r == [['Lez 1-2', [['Lez 1-2.pdf', 'B']], 1], ['Lez 1.2', [['Lez 1.2.pdf', 'A']], 0]], 'O5 riscelti i due file: uno si ricollega, l’altro torna libro a parte (%s)' % r); ctx.close()

    # O4
    ctx, pg = pagina(); pg.evaluate("""() => { window.serveGoogle = () => false; window.scegliFileDrive = async () => Array.from({ length: 10 }, (_, i) => ({ id: 'f' + i, name: 'Lab ' + (i + 1) + '.pdf' })); const v = DB.salva; let k = 0; window.__pieno = true;
      DB.salva = (l, ...a) => __pieno && l.some(r => r.type === 'libro') && ++k > 4 ? Promise.reject(new DOMException('x', 'QuotaExceededError')) : v.call(DB, l, ...a); const m = BibliotecaUI.moduloAggiungi('BIO', '', (a, t) => { window.__t = t; m.stato.textContent = t; }); foglio({ titolo: 'x', corpo: h('div', { id: 'prova' }, m.el), senzaBozza: true }); }""")
    pg.locator('#prova select').select_option(index=1); pg.locator('#prova .btn', has_text='Da Drive').click(); pg.wait_for_function('() => window.__t'); t = pg.evaluate('() => __t'); ok(t == '4 PDF salvati su 10: la memoria del dispositivo è piena. Gli altri 6 si perdono se chiudi l’app: libera spazio.', 'O4 memoria piena: dice quanti sono salvati (%s)' % t)
    pg.evaluate('async () => { __pieno = false; await Stato.ritenta(); }'); pg.locator('#avvisi .avviso', has_text='Modifiche salvate.').wait_for(timeout=5000); ok(pg.evaluate('() => Stato.nonSalvati') == 0, 'O4 liberato lo spazio si salvano tutti'); ctx.close()
    br.close()
srv.shutdown()
print('\n%s' % ('%d ERRORI' % len(err) if err else 'TUTTO OK')); [print(' -', e) for e in err]
raise SystemExit(1 if err else 0)
