"""N103 (1/1/2027, da una storia di D): una carta mai ripassata cambia mazzo (si salva o si elimina una versione dell'appunto) e un altro dispositivo, senza saperlo, la ripassa per la prima volta. Il ripasso
arrivava sulla carta di prima, che senza ripassi non diceva dove era andata: quella viva restava a 0 fino al prossimo salvataggio. Con tre dispositivi e le due versioni eliminate insieme non tornava più.
I voti passano da Carte.valuta. Simulati: Google e Drive (test/drive_finto.py)."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo, sync, a_mano
srv, base = servi(); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → ' + str(d)[:500]), flush=True)
    if not c: err.append(m)
SALVA = "async ([id, testo]) => { const a = Stato.prendi(id); Appunti.salva(a ? { ...a, testo: testo ?? a.testo } : Appunti.nuovo({ id, titolo: 'T', testo })); await Stato.scritto(); }"
ELIMINA = "async id => { Appunti.elimina(Stato.prendi(id)); await Stato.scritto(); }"
VOTA = "async f => { const c = Stato.tutti('carta').find(c => c.f === f); Carte.valuta({ c, rev: false }, 3); await Stato.scritto(); }"
CR = "() => Stato.tutti('carta').map(c => [c.f, (Stato.prendi('mem-cr-' + c.id) || {}).n || 0]).sort()"
VERSIONI = "ap => Stato.tutti('appunto').filter(x => x.id === ap || x.alt === ap).map(x => [x.id, x.testo])"
CASI = {'it': ('Chi scrisse Zeno?', 'Svevo', 'Dove filtra il rene?', 'nel glomerulo', 'Che cos’è il PIL?', 'la ricchezza prodotta in un anno'), 'en': ('What is demand?', 'willingness to buy', 'Where is glycolysis?', 'cytosol', 'Who wrote Emma?', 'Austen')}
with sync_playwright() as p:
    b = p.chromium.launch(); d = Drive(); D = [dispositivo(b, base, d) for _ in range(3)]; [a_mano(x) for x in D]; a, c, e = D; n = 0
    def giri(k, chi=D): [sync(x) for _ in range(k) for x in chi]
    def dividi():   # q0 è in tutte e due le versioni, q1 solo in una, q2 solo nell'altra
        global n; n += 1; z = CASI['it' if n % 2 else 'en']; q = [x[:-1] + ' (%d)?' % (n * 37) for x in z[::2]]; ap = 'ap-p%d' % n; riga = lambda i: q[i] + ' :: ' + z[2 * i + 1]
        a.evaluate(SALVA, [ap, 'Testo.\n' + riga(0)]); giri(1); a.evaluate(SALVA, [ap, 'Testo.\n' + riga(0) + '\n' + riga(1)]); c.evaluate(SALVA, [ap, 'Testo.\n' + riga(0) + '\n' + riga(2)]); giri(3)
        l = dict(a.evaluate(VERSIONI, ap)); return ap, q, l, next((k for k in l if k != ap), None)
    def vede(x, q): return [z for z in x.evaluate(CR) if z[0] in q]
    for cosa in ('salva il principale', 'elimina il principale', 'salva la copia'):
        for quale in ('solo nella copia', 'in tutte e due'):
            for prima in ('chi ripassa', 'l’altro'):
                ap, q, l, k = dividi(); q = q + []; f = next(x for x in q[1:] if x in l[k]) if quale == 'solo nella copia' else q[0]; via = [x for x in q if x not in (l[k] if cosa.startswith('elimina') else l[k] + l[ap])]
                def muove(): a.evaluate(ELIMINA, ap) if cosa.startswith('elimina') else a.evaluate(SALVA, [ap if 'principale' in cosa else k, None])
                def vota(): c.evaluate(VOTA, f)
                for g in ((vota, muove) if prima == 'chi ripassa' else (muove, vota)): g()
                giri(3); r = [vede(x, q) for x in D]; att = sorted([x, int(x == f)] for x in q if x not in via)
                ok(r == [att] * 3, 'uno %s, l’altro ripassa per la prima volta una carta %s (prima %s): il ripasso è sulla carta viva, senza salvare niente' % (cosa, quale, prima), r)
    # «Annulla» dopo l'eliminazione: la carta torna nell'appunto di prima, e il ripasso fatto altrove la segue
    for i in range(2):
        ap, q, l, k = dividi(); f = q[0]; a.evaluate(ELIMINA, ap); a.get_by_role('button', name='Annulla', exact=True).last.click(); a.wait_for_function('id => !!Stato.prendi(id)', arg=ap); c.evaluate(VOTA, f); giri(3)
        r = [vede(x, q) for x in D]; att = sorted([x, int(x == f)] for x in q); ok(r == [att] * 3, 'eliminato, annullato, ripassato altrove (%d): tre carte, una per riga, col ripasso' % i, r)
    # la storia di D: due versioni eliminate su due dispositivi, il terzo ripassa la carta che stava solo in quelle. Il ripasso non si perde
    for i in range(2):
        ap, q, l, k = dividi(); f = next(x for x in q[1:] if x in l[k]); a.evaluate(ELIMINA, k); e.evaluate(ELIMINA, ap); c.evaluate(VOTA, f); giri(4); r = [[z for z in vede(x, [f])] for x in D]
        ok(r == [[[f, 1]]] * 3, 'le due versioni eliminate insieme (%d): la carta appena ripassata resta, col suo ripasso' % i, r)
    # quella carta non ha più un testo: sta nel suo mazzo e si toglie col pulsante, ovunque
    m = a.evaluate("f => { const c = Stato.tutti('carta').find(c => c.f === f); const ok = Carte.mazzi().some(z => z.id === c.mazzo); editorCarta(c.mazzo, c); return ok; }", f); a.locator('.foglio-piede .pericolo').click(); a.wait_for_function("f => !Stato.tutti('carta').some(c => c.f === f)", arg=f); giri(3)
    ok(m and not any(vede(x, [f]) for x in D), 'la carta rimasta senza testo è in un mazzo dell’elenco e si elimina: sparisce da tutti e tre', [m] + [vede(x, [f]) for x in D])
    # seme 7202, storia 1 del banco di D, accorciata: il primo ripasso restava sulla carta di prima, quella viva diceva 0 e si ripassava di nuovo. Poi l'altro salva la copia: due voti uguali, contati uno, e perso davvero
    for i in range(2):
        ap, q, l, k = dividi(); f = next(x for x in q[1:] if x in l[k]); a.evaluate(ELIMINA, ap); c.evaluate(VOTA, f); giri(3); c.evaluate(VOTA, f); a.evaluate(SALVA, [k, None]); giri(4); r = [vede(x, [f]) for x in D]
        ok(r == [[[f, 2]]] * 3, 'ripassata, sincronizzata, ripassata ancora mentre l’altro salva la copia (%d): due ripassi, anche alla fine' % i, r)
    # due dispositivi la ripassano per la prima volta senza sapere dello spostamento: voti diversi = 2 ripassi, lo stesso voto lo stesso giorno = 1 (regola di 07-unionememoria.ts)
    for voti, att in (((3, 4), 2), ((3, 3), 1)):
        ap, q, l, k = dividi(); f = next(x for x in q[1:] if x in l[k]); a.evaluate(ELIMINA, ap); [x.evaluate(VOTA.replace(', 3)', ', %d)' % v), f) for x, v in zip((c, e), voti)]; giri(4); r = [vede(x, [f]) for x in D]
        ok(r == [[[f, att]]] * 3, 'ripassata su due dispositivi con voti %s: %d' % (voti, att), r)
    v = [x.evaluate('() => Stato.ver') for x in D]; giri(1); ok(v == [x.evaluate('() => Stato.ver') for x in D], 'poi nessuna scrittura'); ok(not sum([x.errori for x in D], []), 'nessun errore di pagina', [x.errori for x in D])
    b.close()
srv.shutdown(); print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
