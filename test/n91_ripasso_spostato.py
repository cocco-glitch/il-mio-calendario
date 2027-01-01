"""N91 (31/12/2026, trovato da D): due dispositivi senza rete salvano lo stesso appunto diviso in due; la carta passa al mazzo della copia su tutti e due, e uno la ripassa. La memoria riscritta dopo dall'altro,
senza un voto nuovo, sembrava un «Annulla» e il ripasso spariva. Chi salva che cosa, nei due ordini. I voti passano da Carte.valuta. Simulati: Google e Drive (test/drive_finto.py)."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo, sync, a_mano
srv, base = servi(); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → ' + str(d)[:400]), flush=True)
    if not c: err.append(m)
SALVA = "async ([id, testo]) => { const a = Stato.prendi(id); Appunti.salva(a ? { ...a, testo: testo ?? a.testo } : Appunti.nuovo({ id, titolo: 'T', testo })); await Stato.scritto(); }"
VOTA = "async f => { const c = Stato.tutti('carta').find(c => c.f === f); Carte.valuta({ c, rev: false }, 3); await Stato.scritto(); }"
CR = "() => Stato.tutti('carta').map(c => [c.f, (Stato.prendi('mem-cr-' + c.id) || {}).n || 0]).sort()"
CASI = {'it': ('Dove filtra il rene?', 'nel glomerulo', 'Chi scrisse Zeno?', 'Svevo'), 'en': ('What is demand?', 'willingness to buy', 'Where is glycolysis?', 'cytosol')}
with sync_playwright() as p:
    b = p.chromium.launch()
    d = Drive(); D = [dispositivo(b, base, d) for _ in range(2)]; [a_mano(x) for x in D]; n = 0
    def giri(k): [sync(x) for _ in range(k) for x in D]
    for fa in ('principale', 'copia', 'tutti e due'):
        for fb in ('principale', 'copia', 'tutti e due'):
            for prima in ('chi ripassa', 'l’altro'):
                n += 1; q1, r1, q2, r2 = CASI['it' if n % 2 else 'en']; q1, q2, ap = q1[:-1] + ' (%d)?' % (n * 37), q2[:-1] + ' (%d)?' % (n * 37), 'ap-x%d' % n; a, c = D
                a.evaluate(SALVA, [ap, 'Testo.']); giri(1); a.evaluate(SALVA, [ap, 'Testo.\n' + q1 + ' :: ' + r1]); a.evaluate(VOTA, q1); c.evaluate(SALVA, [ap, 'Testo.\n' + q2 + ' :: ' + r2]); giri(3)
                l = a.evaluate("ap => Stato.tutti('appunto').filter(x => x.id === ap || x.alt === ap).map(x => [x.id, x.testo])", ap); k = next((i for i, t in l if i != ap and q1 in t), None)
                if not k: ok(False, 'la riga ripassata sta nella copia', l); continue
                ids = {'principale': [ap], 'copia': [k], 'tutti e due': [ap, k]}
                def lui(): [a.evaluate(SALVA, [i, None]) for i in ids[fa]]; a.evaluate(VOTA, q1)
                def altro(): [c.evaluate(SALVA, [i, None]) for i in ids[fb]]
                for f in ((lui, altro) if prima == 'chi ripassa' else (altro, lui)): f()
                giri(4); r = [[z for z in x.evaluate(CR) if z[0] in (q1, q2)] for x in D]; att = sorted([[q1, 2], [q2, 0]]); ok(r == [att, att], 'salva e ripassa (%s), l’altro salva (%s), prima %s: due ripassi' % (fa, fb, prima), r)
    # copia di una copia: tutti e due cambiano anche la copia. La carta ripassata passa a quella col nome che viene prima; nei due ordini dei nomi
    a, c = D; ordini = set()
    for i in range(6):
        q1, r1, q2, r2 = CASI['it' if i % 2 else 'en']; q1, q2, ap = q1[:-1] + ' (c%d)?' % (i * 37), q2[:-1] + ' (c%d)?' % (i * 37), 'ap-c%d' % i
        a.evaluate(SALVA, [ap, 'Testo.']); giri(1); a.evaluate(SALVA, [ap, 'Testo.\n' + q1 + ' :: ' + r1]); a.evaluate(VOTA, q1); c.evaluate(SALVA, [ap, 'Testo.\n' + q2 + ' :: ' + r2]); giri(3)
        L = "ap => Stato.tutti('appunto').filter(x => x.alt === ap).map(x => [x.id, x.testo])"; k, t = a.evaluate(L, ap)[0]; q, n = (q1, 1) if q1 in t else (q2, 0)
        for x, s in ((c, 'terzo'), (a, 'quarto')): x.evaluate(SALVA, [k, t + '\nNota ' + s + ' %d.' % i])
        giri(3); kk = [z[0] for z in a.evaluate(L, k)]; ok(len(kk) == 1, 'copia di una copia nata', kk)
        if not kk: continue
        ordini.add(kk[0] < k); att = sorted([[q1, 1], [q2, 0]])
        for ids in ([ap], [kk[0], k], [ap]):
            for z in ids: a.evaluate(SALVA, [z, None])
            giri(3); r = [[z for z in x.evaluate(CR) if z[0] in (q1, q2)] for x in D]; ok(r == [att, att], 'copia di una copia %d, salvo %s: una carta per riga, col suo ripasso' % (i, 'il principale' if ids == [ap] else 'le copie'), r)
    ok(ordini == {True, False}, 'provati i due ordini dei nomi', ordini)
    # una memoria passata a un'altra carta, rimessa da un backup, vince ovunque come le altre
    MEM = "f => Stato.prendi('mem-cr-' + Stato.tutti('carta').find(c => c.f === f).id)"; q1 = next((z[0] for z in a.evaluate(CR) if z[1] == 2 and a.evaluate(MEM, z[0]).get('sp')), None); ok(q1, 'c’è una memoria passata a un’altra carta, con l’ora vera del voto')
    if not q1: b.close(); srv.shutdown(); print('ERRORI: %d' % len(err)); sys.exit(1)
    vecchia = a.evaluate(MEM, q1); a.evaluate(VOTA, q1); giri(2)
    ok(c.evaluate(MEM, q1)['n'] == 3, 'terzo ripasso arrivato'); a.evaluate("async m => { Stato.unisci([m], 'ripristina'); await Stato.scritto(); }", vecchia); giri(3); r = [x.evaluate(MEM, q1)['n'] for x in D]; ok(r == [2, 2], 'il ripristino da un backup vale su tutti e due', r)
    # «Annulla» premuto dopo che la carta ha cambiato mazzo o domanda (D, 31/12): `era` ha l'id di prima, e rimetteva la memoria della carta vecchia
    TIENI = "async f => { const c = Stato.tutti('carta').find(c => c.f === f); window.__voto = Carte.valuta({ c, rev: false }, 3); await Stato.scritto(); }"; ANNULLA = "async () => { window.__voto.annulla(); await Stato.scritto(); }"; i = 0
    for voti in (0, 1, 2):
        for cosa in ('salva il principale', 'salva la copia', 'corregge la domanda'):
            for sync_prima in (False, True):
                i += 1; q1, r1, q2, r2 = CASI['it' if i % 2 else 'en']; q1, q2, ap = q1[:-1] + ' (a%d)?' % (i * 37), q2[:-1] + ' (a%d)?' % (i * 37), 'ap-a%d' % i
                a.evaluate(SALVA, [ap, 'Testo.']); giri(1); a.evaluate(SALVA, [ap, 'Testo.\n' + q1 + ' :: ' + r1]); [a.evaluate(VOTA, q1) for _ in range(voti)]; c.evaluate(SALVA, [ap, 'Testo.\n' + q2 + ' :: ' + r2]); giri(3)
                if sync_prima: giri(1)
                a.evaluate(TIENI, q1); giri(1); k, t = next(z for z in c.evaluate("ap => Stato.tutti('appunto').filter(x => x.id === ap || x.alt === ap).map(x => [x.id, x.testo])", ap) if q1 in z[1]); nuova = q1[:-1] + '!?'
                c.evaluate(SALVA, {'salva il principale': [ap, None], 'salva la copia': [k, None], 'corregge la domanda': [k, t.replace(q1, nuova)]}[cosa]); sync(c); sync(a); a.evaluate(ANNULLA); giri(3)
                q = nuova if cosa == 'corregge la domanda' else q1; r = [[z for z in x.evaluate(CR) if z[0] in (q1, nuova, q2)] for x in D]; att = sorted([[q, voti], [q2, 0]]); ok(r == [att, att], '«Annulla» dopo che l’altro %s%s: restano i %d ripassi di prima' % (cosa, ', con una sync prima' if sync_prima else '', voti), r)
    r = a.evaluate("() => { const m = x => ({ id: 'mem-cr-z', type: 'memoria', er: 'carta:z', updatedAt: 5, ...x }), forme = [{}, { n: 1 }, { sp: [1, 3] }, { n: 1, sp: [1, 3] }, { n: 1, sp: [] }, { n: 1, sp: null }, { sp: [null, 3] }, { updatedAt: undefined }]; let k = 0; for (const x of forme) for (const y of forme) { UnioneMem.unisci(m(x), m(y)); UnioneMem.passa(m(x), 'mem-cr-w', 'carta:w'); k++; } return k; }"); ok(r == 64, 'memorie incomplete o rovinate: l’unione e il passaggio non cadono', r)
    v = [x.evaluate('() => Stato.ver') for x in D]; giri(1); ok(v == [x.evaluate('() => Stato.ver') for x in D], 'poi nessuna scrittura'); ok(not D[0].errori + D[1].errori, 'nessun errore di pagina', D[0].errori + D[1].errori)
    b.close()
srv.shutdown(); print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
