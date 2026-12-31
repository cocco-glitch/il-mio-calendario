"""N91 (31/12/2026, trovato da D): lo stesso appunto cambiato su due dispositivi diventa due appunti («altra versione»). Salvando il principale, le flashcard scritte solo nella copia sparivano dal mazzo.
Per ogni caso: le due righe «domanda :: risposta» nuove, una per dispositivo, con il ripasso di quella della copia. Simulati: Google e Drive (test/drive_finto.py). Il salvataggio passa da Appunti.salva, come l'editor."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo, sync, a_mano
srv, base = servi(); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → ' + str(d)[:500]))
    if not c: err.append(m)
CASI = {'it': ('Fisiologia', 'Il rene filtra il sangue.', ('Dove filtra il rene?', 'nel glomerulo'), ('Che cosa regola l’aldosterone?', 'il sodio')), 'en': ('Economics', 'Markets set prices.', ('What is demand?', 'willingness to buy'), ('What is supply?', 'willingness to sell'))}
SALVA = "async ([id, tit, testo]) => { const a = Stato.prendi(id); Appunti.salva(a ? { ...a, testo } : Appunti.nuovo({ id, titolo: tit, testo })); await Stato.scritto(); }"
CARTE = "() => Stato.tutti('carta').filter(c => !c.deleted).map(c => [c.f, (Stato.prendi('mem-cr-' + c.id) || {}).s || 0]).sort()"
RIPASSO = "async f => { const c = Stato.tutti('carta').find(c => c.f === f); await Stato.salva({ id: 'mem-cr-' + c.id, type: 'memoria', updatedAt: 0, er: 'cr:' + c.id, d: 5, s: 7, due: '2027-01-09', ultimo: '2027-01-02', n: 1, lapsi: 0, log: [] }); }"
APPUNTI = "() => Stato.tutti('appunto').filter(a => !a.deleted).map(a => [a.id, a.alt || '', a.testo])"
with sync_playwright() as p:
    b = p.chromium.launch()
    for lin, (tit, com, qa, qc) in CASI.items():
        for chi in ('il primo', 'il secondo'):
            d = Drive(); a, c = dispositivo(b, base, d), dispositivo(b, base, d); a_mano(a); a_mano(c)
            a.evaluate(SALVA, ['ap-x', tit, com]); sync(a); sync(c)
            for x, q in ((a, qa), (c, qc)): x.evaluate(SALVA, ['ap-x', tit, com + '\n' + ' :: '.join(q)]); x.evaluate(RIPASSO, q[0])
            for x in (a, c, a, c): sync(x)
            att = sorted([[qa[0], 7], [qc[0], 7]]); l = a.evaluate(APPUNTI); r = [x.evaluate(CARTE) for x in (a, c)]
            ok(len(l) == 2 and r == [att, att], '%s: dopo lo scontro due appunti e le due flashcard' % lin, [l, r])
            x = a if chi == 'il primo' else c; t = next(z[2] for z in l if z[0] == 'ap-x'); x.evaluate(SALVA, ['ap-x', tit, t + '\nFine.'])
            for y in (a, c, a, c): sync(y)
            r = [y.evaluate(CARTE) for y in (a, c)]; ok(r == [att, att], '%s: %s dispositivo salva l’appunto principale: le flashcard della copia restano, col ripasso' % (lin, chi), r)
            alt = next((z for z in a.evaluate(APPUNTI) if z[1]), None)
            if alt: a.evaluate(SALVA, [alt[0], '', alt[2]]); [sync(y) for y in (a, c, a, c)]; r = [y.evaluate(CARTE) for y in (a, c)]; ok(r == [att, att], '%s: salvata anche la copia: due carte, nessun doppione' % lin, r)
            e = a.errori + c.errori; ok(not e, 'nessun errore di pagina', e); a.context.close(); c.context.close()
        # gli altri casi: stesso scontro, poi l'azione, poi si salva il principale
        def scontro(ta, tc):
            d = Drive(); a, c = dispositivo(b, base, d), dispositivo(b, base, d); a_mano(a); a_mano(c); a.evaluate(SALVA, ['ap-x', tit, com]); sync(a); sync(c)
            for x, qq in ((a, ta), (c, tc)):
                x.evaluate(SALVA, ['ap-x', tit, com + ''.join('\n' + ' :: '.join(q) for q in qq)])
                for q in qq: x.evaluate(RIPASSO, q[0])
            for x in (a, c, a, c): sync(x)
            l = a.evaluate(APPUNTI); return a, c, next(z for z in l if not z[1]), next(z for z in l if z[1])
        def giro(a, c): [sync(x) for x in (a, c, a, c)]; return [x.evaluate(CR) for x in (a, c)]
        def via(a, c): e = a.errori + c.errori; ok(not e, 'nessun errore di pagina', e); a.context.close(); c.context.close()
        CR = "() => Stato.tutti('carta').filter(c => !c.deleted).map(c => [c.f, c.r, (Stato.prendi('mem-cr-' + c.id) || {}).s || 0]).sort()"
        q0 = (qa[0], qc[1]); tutto = lambda *q: sorted([x[0], x[1], 7] for x in q)
        a, c, m, k = scontro([qa, ('Zeta?', 'uno')], [qa, qc]); a.evaluate(SALVA, [m[0], tit, m[2] + '\nFine.']); r = giro(a, c); att = tutto(qa, qc, ('Zeta?', 'uno')); ok(r == [att, att], 'c3 %s: riga in tutti e due: una carta sola' % lin, r); via(a, c)
        a, c, m, k = scontro([qa], [q0]); a.evaluate(SALVA, [m[0], tit, m[2] + '\nFine.']); giro(a, c); a.evaluate(SALVA, [k[0], '', k[2]]); r = giro(a, c); q = qa if ' :: '.join(qa) in m[2] else q0; att = tutto(q)
        v = [x.evaluate("() => Stato.ver") for x in (a, c)]; giro(a, c); w = [x.evaluate("() => Stato.ver") for x in (a, c)]; t = [sorted(z[2] for z in x.evaluate(APPUNTI)) for x in (a, c)]
        ok(r == [att, att] and v == w and t[0] == t[1] and all(any(' :: '.join(z) in y for y in t[0]) for z in (qa, q0)), 'c4 %s: stessa domanda, risposta diversa: una carta, quella del principale; i due testi restano; poi 0 scritture' % lin, [r, v, w, t[0]]); via(a, c)
        a, c, m, k = scontro([qa], [qc]); a.evaluate(SALVA, [m[0], tit, com]); r = giro(a, c); q = qc if ' :: '.join(qc) in k[2] else qa; att = tutto(q); ok(r == [att, att], 'c5 %s: riga tolta apposta dal principale: sparisce, l’altra resta' % lin, r)
        a.evaluate(SALVA, [k[0], '', com]); r = giro(a, c); ok(r == [[], []], 'c5 %s: tolta anche dalla copia: sparisce e non torna' % lin, r); via(a, c)
        for prima in (False, True):
            a, c, m, k = scontro([qa], [qc]); q = qa if ' :: '.join(qa) in m[2] else qc
            if prima: a.evaluate(SALVA, [m[0], tit, m[2] + '\nFine.']); giro(a, c)
            a.evaluate("async id => { Appunti.elimina(Stato.prendi(id)); await Stato.scritto(); }", k[0]); r = giro(a, c); att = tutto(q); ok(r == [att, att], 'c6 %s: copia eliminata %s: resta solo la carta del principale' % (lin, 'dopo il salvataggio' if prima else 'subito'), r)
            a.locator('.avviso button', has_text='Annulla').last.click(); a.wait_for_function("id => Stato.prendi(id)", arg=k[0]); r = giro(a, c); att = tutto(qa, qc); ok(r == [att, att], 'c6 %s: «Annulla» le riporta' % lin, r); via(a, c)
        a, c, m, k = scontro([qa], [qc]); q = qa if ' :: '.join(qa) in k[2] else qc; a.evaluate("async id => { Appunti.elimina(Stato.prendi(id)); await Stato.scritto(); }", m[0]); r = giro(a, c); att = tutto(q); ok(r == [att, att], 'P %s: principale eliminato, copia viva: resta la carta della copia' % lin, r); via(a, c)
    b.close()
srv.shutdown(); print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
