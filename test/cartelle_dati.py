"""P1 «Biblioteca a cartelle» (23/12/2026): lo stesso di test/cartelle.mjs, ma con due dispositivi veri, un Drive finto e la Biblioteca di oggi.
- A il difetto trovato da D: spostato sul telefono dalla Biblioteca, letto sull'altro prima della sync: resta nella cartella nuova su tutti e due;
- B il libro non viene riscritto («Recenti» non cambia), «Annulla» lo rimette; C l'aggiunta con la cartella scritta; D cartella vecchia: menu delle viste come prima;
- E backup: esportati e reimportati su un dispositivo vuoto; F il foglio di «Crea piano» mostra la cartella nuova; 360 px. Dati inventati; simulati Drive e accesso."""
import json, os
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo, sync, a_mano
QUI = os.path.dirname(os.path.abspath(__file__)); srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist')); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
LIBRI = """async () => { const l = (id, nome, materia, x) => Stato.salva({ id, type: 'libro', updatedAt: 0, nome, materia, pdf: [{ id: 'drv-' + id, nome: nome + '.pdf', pagine: 100 }], fonte: 'auto', mappa: null, ...x });
  await l('lib-1', 'Cell biology', 'Biologia'); await l('lib-2', 'Fisica generale', 'Fisica', { cartella: 'Primo anno' }); await l('lib-3', 'Storia romana', 'Storia'); }"""
APRI = "async () => { document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); vai('biblioteca'); }"
RIGHE = "() => Object.fromEntries([...document.querySelectorAll('.bib-riga')].map(r => [r.querySelector('.bib-tit').textContent, r.querySelector('.bib-sotto').textContent.split(' · ')[0]]))"
def bib(q):
    q.evaluate(APRI); q.locator('.bib-riga').first.wait_for(timeout=15000); return q.evaluate(RIGHE)
def sposta(q, nome, dove):
    q.get_by_role('button', name='Seleziona', exact=True).click(); q.get_by_label('Seleziona il libro ' + nome).check(); q.get_by_role('button', name='Sposta 1 libro').click()
    q.locator('.dialogo input').fill(dove); q.get_by_role('button', name='Sposta', exact=True).click(); q.get_by_text('1 libro spostato').wait_for(timeout=8000)
with sync_playwright() as p:
    b = p.chromium.launch(); d = Drive(); t, i = dispositivo(b, BASE, d), dispositivo(b, BASE, d); t.set_viewport_size({'width': 360, 'height': 780})
    for q in (t, i): a_mano(q)
    t.evaluate(LIBRI); sync(t); sync(i); sync(i)
    r = bib(t); ok(r == {'Cell biology': 'Biologia', 'Fisica generale': 'Primo anno', 'Storia romana': 'Storia'}, 'D senza toccare niente: ogni libro nella cartella di prima (%s)' % r)
    ok(not t.evaluate("() => Stato.esporta().some(r => /^(cartella|posto)$/.test(r.type))"), 'D e aprire la Biblioteca non scrive niente')
    ok(t.evaluate("() => document.documentElement.scrollWidth <= innerWidth"), 'a 360 px niente scorre di lato')
    u = t.evaluate("() => Stato.prendi('lib-1').updatedAt"); sposta(t, 'Cell biology', 'Esami')
    ok(t.evaluate(RIGHE)['Cell biology'] == 'Esami' and t.evaluate("() => Stato.prendi('lib-1').updatedAt") == u, 'B spostato dalla Biblioteca: il libro non viene riscritto')
    i.evaluate("async () => { await Stato.salva({ ...Stato.prendi('lib-1'), pagineRecenti: [{ file: 'Cell biology.pdf', pagina: 12, quando: Date.now() }] }); }")
    sync(t); sync(i); sync(t); a, z = t.evaluate(RIGHE) if t.locator('.bib-riga').count() else bib(t), bib(i)
    ok(a['Cell biology'] == z['Cell biology'] == 'Esami' and t.evaluate("() => Stato.prendi('lib-1').pagineRecenti?.[0]?.pagina") == 12, 'A letto sull\'altro prima della sync: resta in «Esami» su tutti e due, e la pagina letta pure (%s, %s)' % (a['Cell biology'], z['Cell biology']))
    sposta(i, 'Storia romana', 'esami'); ok(i.evaluate(RIGHE)['Storia romana'] == 'Esami' and i.evaluate("() => Stato.tutti('cartella').filter(c => /esami/i.test(c.nome)).length") == 1, 'B «esami» è la stessa cartella')
    i.get_by_role('button', name='Annulla').first.click(); i.get_by_text('Rimessi dov’erano').wait_for(); ok(i.evaluate(RIGHE)['Storia romana'] == 'Storia', 'B «Annulla» lo rimette nella sua materia')
    sposta(i, 'Fisica generale', ''); ok(i.evaluate(RIGHE)['Fisica generale'] == 'Fisica', 'B vuoto = la cartella della materia, anche se il libro ne aveva una vecchia')
    sync(i); sync(t); ok(bib(t)['Fisica generale'] == 'Fisica', 'B e arriva sull\'altro')
    t.locator('.bv-viste').click(); v = t.locator('.tendina-menu').inner_text(); ok('Esami · 1' in v and 'Fisica · 1' in v, 'D il menu delle viste ha le cartelle con il conto'); t.get_by_role('menuitem', name='Esami · 1').click()
    t.wait_for_function("() => document.querySelectorAll('.bib-riga').length === 1"); ok(list(t.evaluate(RIGHE)) == ['Cell biology'], 'D e la vista di una cartella mostra i suoi')
    n = t.evaluate("async () => { const out = { ids: [], note: [] }; await BibliotecaUI.inCartella(['lib-3'], 'Nuova'); return Cartelle.nome(Cartelle.di('lib-3')); }"); ok(n == 'Nuova', 'C una cartella nuova scritta aggiungendo un libro')
    f = t.evaluate("() => { BibliotecaUI.apri(); return [...document.querySelectorAll('.lista-file b')].map(x => x.textContent); }"); ok(any('Esami' in x for x in f) and any('Nuova' in x for x in f), 'F il foglio della Biblioteca in «Crea piano» ha le stesse cartelle (%s)' % f)
    tutto = t.evaluate("() => JSON.stringify(Stato.esportaTutto())"); w = dispositivo(b, BASE, Drive()); a_mano(w); w.evaluate("s => { Stato.unisci(JSON.parse(s)); }", tutto)
    ok(bib(w) == {**bib(i), 'Storia romana': 'Nuova'}, 'E da un backup su un dispositivo vuoto: le stesse cartelle (%s)' % w.evaluate(RIGHE))
    # «Annulla» quando un altro dispositivo l'ha già spostato: non si tocca, e si dice
    t.evaluate("() => { BibliotecaPagina.stato.vista = 'tutti'; }"); bib(t); sposta(t, 'Storia romana', 'Mia'); sync(t); sync(i); i.evaluate("async () => { await BibliotecaUI.inCartella(['lib-3'], 'Sua'); }"); sync(i); sync(t); t.get_by_role('button', name='Annulla').first.click()
    t.get_by_text('Non annullato: spostato intanto su un altro dispositivo.').wait_for(); ok(t.evaluate("() => Cartelle.nome(Cartelle.di('lib-3'))") == 'Sua', 'B «Annulla» rifiutato: resta dove l\'ha messo l\'altro, e lo dice')
    # G «Ripristina tutto» da un file fatto prima delle cartelle: i libri tornano dov'erano, anche sull'altro dispositivo
    vecchio = json.dumps({'records': [r for r in json.loads(tutto) if r['type'] not in ('cartella', 'posto')], 'esportatoIl': '2026-12-20T10:00:00Z'})
    def rimetti(q, come):
        q.evaluate("async s => { await caricaChunk('unione.js', () => typeof Riepilogo !== 'undefined'); await caricaChunk('backup.js', () => typeof Backup !== 'undefined'); void Backup.importa([new File([s], 'b.json')]); }", vecchio); q.get_by_role('button', name=come).click(); q.get_by_text('già presenti').first.wait_for()
    prima = bib(w); rimetti(w, 'Solo mancanti o eliminati'); ok(bib(w) == prima, 'G «Solo mancanti» non sposta niente')
    t.evaluate("() => { BibliotecaPagina.stato.vista = 'tutti'; }"); sync(t); rimetti(t, 'Ripristina tutto'); sync(t); sync(i); at = {'Cell biology': 'Biologia', 'Fisica generale': 'Primo anno', 'Storia romana': 'Storia'}
    ok(bib(t) == at and bib(i) == at, 'G «Ripristina tutto» con un backup di prima: come nel file, su tutti e due (%s)' % i.evaluate(RIGHE))
    # H stessa cartella rinominata su due dispositivi con la stessa identica data (capita con gli orologi indietro): lo stesso nome ovunque, chiunque sincronizzi per primo
    for primo, secondo in ((t, i), (i, t)):
        x = primo.evaluate("() => Cartelle.crea('Pari ' + Math.random())"); sync(primo); sync(secondo); T = primo.evaluate("() => Date.now() + 5000")
        for q, n in ((primo, 'Aaa'), (secondo, 'Zzz')): q.evaluate("([x, n, T]) => { Stato.unisci([{ ...Stato.prendi(x), nome: n, updatedAt: T }]); }", [x, n, T])
        sync(primo); sync(secondo); sync(primo); sync(secondo); n = [q.evaluate("x => Cartelle.nome(x)", x) for q in (t, i)]; ok(n[0] == n[1], 'H a pari data: %s' % n)
    ok(not t.errori and not i.errori and not w.errori, 'nessun errore di pagina %s' % (t.errori + i.errori + w.errori)[:2]); b.close()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err))); raise SystemExit(1 if err else 0)
