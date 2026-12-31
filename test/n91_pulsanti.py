"""N91 (31/12/2026): «altra versione» di un appunto, dai pulsanti veri: si apre l'appunto dall'elenco, si scrive, si chiude, si elimina da ⋯, si tocca «Annulla».
Per ogni caso le flashcard dei due appunti restano, una sola per domanda, coi loro ripassi. Il ripasso si guarda anche a metà: dopo ogni scrittura e in ogni file che parte per Drive.
Simulati: Google e Drive (test/drive_finto.py); spenta la domanda «Salvare su Drive?», che copre i pulsanti. Uso: python3 test/n91_pulsanti.py [casi per lingua, da]"""
import json, sys
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo, sync, a_mano
N, DA = (int(x) for x in (sys.argv[1:] + ['1', '0'][len(sys.argv) - 1:])[:2])
srv, base = servi(); err = []; conto = {}
def ok(c, m, d=''):
    conto.setdefault(m, [0, 0]); conto[m][0] += bool(c); conto[m][1] += 1
    if not c: err.append(m); print(' FAIL ' + m + '  → ' + str(d)[:700], flush=True)
# materie diverse, nelle due lingue: ogni caso prende tre righe di fila
R = {'it': [('Dove filtra il rene?', 'nel glomerulo'), ('Chi scrisse i Promessi sposi?', 'Manzoni'), ('Che cosa misura il joule?', 'l’energia'), ('Quando cade l’Impero romano d’Occidente?', 'nel 476'), ('Che cos’è un ossimoro?', 'due termini opposti accostati'), ('Che cosa dice la prima legge di Mendel?', 'dominanza'), ('Qual è il pH del sangue?', '7,4'), ('Che cos’è l’inflazione?', 'aumento generale dei prezzi'), ('Dove nasce il Po?', 'sul Monviso'), ('Che cos’è un’ipoteca?', 'garanzia su un immobile'), ('Chi dipinse la Primavera?', 'Botticelli'), ('Che cosa fa la pompa sodio-potassio?', 'sposta ioni contro gradiente')],
     'en': [('What is demand?', 'willingness to buy'), ('Who wrote Hamlet?', 'Shakespeare'), ('Where does glycolysis happen?', 'in the cytosol'), ('What does a compiler do?', 'translates source code'), ('When did World War I start?', 'in 1914'), ('What is a tort?', 'a civil wrong'), ('What is the unit of force?', 'the newton'), ('What is a sonnet?', 'a poem of fourteen lines'), ('Which gas do plants absorb?', 'carbon dioxide'), ('What is a median?', 'the middle value'), ('What is a fault line?', 'a crack in the crust'), ('What is working memory?', 'short-term active storage')]}
SALVA = "async ([id, testo]) => { const a = Stato.prendi(id); Appunti.salva(a ? { ...a, testo } : Appunti.nuovo({ id, titolo: 'Quaderno', testo })); await Stato.scritto(); }"
RIP = "async f => { const c = Stato.tutti('carta').find(c => c.f === f); await Stato.salva({ id: 'mem-cr-' + c.id, type: 'memoria', updatedAt: 0, er: 'carta:' + c.id, d: 5, s: 7, due: '2027-01-04', ultimo: '2026-12-30', n: 1, lapsi: 0, log: [['2026-12-30', 3]] }); }"
CR = "() => Stato.tutti('carta').map(c => { const m = Stato.prendi('mem-cr-' + c.id) || {}; return [c.f, c.r, m.s || 0, m.due || '', JSON.stringify([m.d, m.ultimo, m.n, m.lapsi, m.log])]; }).sort()"
AP = "() => Stato.tutti('appunto').map(a => [a.id, a.alt || '', a.testo]).sort()"
# dopo ogni scrittura: ogni domanda sorvegliata ha una carta viva col suo ripasso
SPIA = """qq => { window.__buchi = []; const guarda = () => { for (const q of qq) if (!Stato.tutti('carta', true).some(c => c.f === q && Stato.prendi('mem-cr-' + c.id))) window.__buchi.push(q); };
  for (const k of ['salva', 'elimina']) { const v = Stato[k]; Stato[k] = function () { const r = v.apply(Stato, arguments); guarda(); return r; }; } }"""
def riga(q): return ' :: '.join(q)
with sync_playwright() as p:
    b = p.chromium.launch()
    def senza_drive(x): x.set_default_timeout(8000); x.evaluate("() => { Appunti.daSalvareSuDrive = () => false; }")
    def scontro(ta, tc):
        d = Drive(); a, c = dispositivo(b, base, d), dispositivo(b, base, d); a_mano(a); a_mano(c); [senza_drive(x) for x in (a, c)]; a.evaluate(SALVA, ['ap-x', 'base']); sync(a); sync(c)
        for x, t in ((a, ta), (c, tc)):
            x.evaluate(SALVA, ['ap-x', 'base' + ''.join('\n' + riga(q) for q in t)]); [x.evaluate(RIP, q[0]) for q in t]
        for x in (a, c, a, c): sync(x)
        l = a.evaluate(AP); return d, a, c, next(z for z in l if not z[1]), next(z for z in l if z[1])
    def giro(a, c): [sync(x) for x in (a, c, a, c)]; return [x.evaluate(CR) for x in (a, c)]
    def apri(x, copia):
        x.evaluate("() => { document.querySelectorAll('.avviso').forEach(e => e.remove()); vai('appunti'); }"); t = x.locator('.nota-tessera, .voce-lista').filter(has_text='Quaderno')
        (t.filter(has_text='altra versione') if copia else t.filter(has_not_text='altra versione')).first.click(); x.wait_for_selector('.appunto-testo')
    def chiudi(x): x.locator('.visore-testa button', has_text='Chiudi').click(); x.wait_for_selector('.appunto-testo', state='detached'); x.evaluate("async () => { await Stato.scritto(); }")
    def scrivi(x, copia, testo): apri(x, copia); x.fill('.appunto-testo', testo); chiudi(x)
    def butta(x, copia):
        apri(x, copia); x.locator('button[aria-label="Azioni dell\\\'appunto"]').click(); x.get_by_text('Elimina appunto').click(); x.wait_for_selector('.appunto-testo', state='detached'); x.evaluate("async () => { await Stato.scritto(); }")
    def annulla(x, id): x.locator('.avviso button', has_text='Annulla').last.click(); x.wait_for_function("id => Stato.prendi(id)", arg=id)
    def fine(a, c): e = a.errori + c.errori; ok(not e, 'nessun errore di pagina', e); a.context.close(); c.context.close()
    att = lambda *q: sorted([x[0], x[1], 7, '2027-01-04', '[5,"2026-12-30",1,0,[["2026-12-30",3]]]'] for x in q)
    for lin, righe in R.items():
        for n in range(DA, DA + N):
            A, C, T = (righe[(n + i) % len(righe)] for i in range(3)); sua = lambda z, *q: next(x for x in q if riga(x) in z[2])
            # c1 + c2 + c3: si apre il principale (la copia mai aperta), si aggiunge una riga, si chiude
            d, a, c, m, k = scontro([A, T], [C, T]); x = (a, c)[n % 2]; buchi = []; via = [q[0] for q in (A, C, T)]
            def spia(me, u, corpo):
                if u.startswith('/upload/') and '"records"' in corpo:
                    try: rec = json.loads(json.loads(corpo)['testo'])['records']
                    except Exception: return None
                    v = {r['id'] for r in rec if not r.get('deleted')}; buchi.extend(q for q in via if not any(r['type'] == 'carta' and r.get('f') == q and not r.get('deleted') and 'mem-cr-' + r['id'] in v for r in rec))
            a.evaluate(SPIA, via); c.evaluate(SPIA, via); d.prima = spia
            scrivi(x, False, m[2] + '\nFine.'); qui = x.evaluate(CR); r = giro(a, c); ok(qui == att(A, C, T) and r == [att(A, C, T)] * 2, 'c1 c3 principale salvato dall’editor: tutte le flashcard, una per domanda, storico identico', [qui, r])
            ok(not buchi and not a.evaluate("() => window.__buchi") and not c.evaluate("() => window.__buchi"), 'c2 mai una flashcard mancante o nuova, né qui né su Drive', [buchi, a.evaluate("() => window.__buchi"), c.evaluate("() => window.__buchi")]); d.prima = None
            # c5: riga tolta dal principale: la sua sparisce, quella in comune resta (è nella copia)
            q, z = sua(m, A, C), sua(k, A, C); scrivi(x, False, 'base'); r = giro(a, c); ok(r == [att(z, T)] * 2, 'c5 riga tolta dal principale: sparisce, quella che c’è anche nella copia resta', r)
            scrivi(x, True, 'base'); r = giro(a, c); ok(r == [[], []], 'c5 tolta anche dalla copia: sparisce e non torna', r); fine(a, c)
            # c6: copia eliminata subito o dopo un salvataggio; «Annulla»
            d, a, c, m, k = scontro([A, T], [C, T]); q = sua(m, A, C)
            if n % 2: scrivi(a, False, m[2] + '\nFine.'); giro(a, c)
            butta(a, True); r = giro(a, c); ok(r == [att(q, T)] * 2, 'c6 copia eliminata: via le sue, restano quelle del principale', r); annulla(a, k[0]); r = giro(a, c); ok(r == [att(A, C, T)] * 2, 'c6 «Annulla»: tornano, nessuna doppia', r); fine(a, c)
            # P: principale eliminato: restano quelle della copia, anche la riga in comune
            d, a, c, m, k = scontro([A, T], [C, T]); q = sua(k, A, C)
            if n % 2: scrivi(a, False, m[2] + '\nFine.'); giro(a, c)
            butta(a, False); r = giro(a, c); ok(r == [att(q, T)] * 2, 'P principale eliminato: restano quelle della copia, anche la riga in comune', r); annulla(a, m[0]); r = giro(a, c); ok(r == [att(A, C, T)] * 2, 'P «Annulla»: tornano, nessuna doppia', r)
            # c7: la riga della copia portata nel principale; un altro scontro toglie la copia, ormai superata
            q = sua(k, A, C); t = m[2] + '\nFine.\n' + riga(q); scrivi(a, False, t); c.evaluate(SALVA, ['ap-x', t + '\naltro']); r = giro(a, c); s = a.evaluate("id => !!(Stato.rec.get(id) || {}).superata", k[0]); ok(s and r == [att(A, C, T)] * 2, 'c7 copia superata tolta dall’app: tutte le flashcard, nessuna doppia', [s, r]); fine(a, c)
    b.close()
srv.shutdown()
for m, (s, t) in conto.items(): print('  ok  ' if s == t else ' FAIL ', '%d/%d' % (s, t), m)
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
