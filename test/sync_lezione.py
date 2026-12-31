"""L-A (21/12/2026, ruolo A): la lezione si unisce schermata per schermata in Stato.unisci, non «vince l'ultimo» sul record intero.
Prima: Claude scriveva i testi delle schermate 2-3, la PWA intanto salvava solo la posizione (pos) con un updatedAt più nuovo →
alla sync vinceva la PWA e i testi scritti in Claude sparivano (stessa cosa al contrario per risposte e varianti date nella PWA).
Due «dispositivi» (due contesti Chromium a 360 px, nessuna rete, 0 chiamate AI) con due copie della stessa lezione modificate in modo
diverso; si scambiano le copie in entrambi i versi come fa la sync e si controlla che nessuna schermata vada persa e che le due copie
convergano. Due lezioni di due materie e due lingue (anatomia in italiano, statistica in inglese). Controlli anche dei casi che NON
si uniscono: lapide più nuova, account diverso, domande nate in modo indipendente sui due dispositivi (niente doppioni)."""
import json, sys, time
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# copia della lezione costruita sul dispositivo; t = updatedAt forzato (la sync confronta solo quello)
METTI = """([r, t]) => { Stato.salva(JSON.parse(JSON.stringify(r)), true); Stato.rec.get(r.id).updatedAt = t; }"""
PRENDI = "id => JSON.parse(JSON.stringify(Stato.rec.get(id) || null))"
UNISCI = "rs => Stato.unisci(JSON.parse(JSON.stringify(rs)))"

def S(c, p, testo='', liv='media', dom=None, **k):
    return dict(concetto=c, pagine=[p], testo=testo, livello=liv, domande=dom or [], **k)
def D(q, giusta='a', esiti=None, **k):
    return dict(q=q, opts=['a', 'b', 'c', 'd'], giusta=giusta, esiti=esiti or [], **k)
def L(id, sch, pos=0, **k):
    return dict(id=id, type='lezione', v=1, fileId='f-' + id, pagine=sorted({p for s in sch for p in s['pagine']}), titolo=id,
                livello='media', schermate=sch, pos=pos, **k)

T = int(time.time() * 1000) - 3_600_000   # un'ora fa: oltre domani riparaRec riporterebbe updatedAt ad adesso (U-045)
# --- anatomia (IT): Claude ha scritto 3 schermate e le domande della 2; la PWA ha aperto solo la prima e ne ha cambiato la posizione ---
CLAUDE_IT = L('lz-anat', [S('Plesso brachiale', 40, 'Il plesso nasce da C5-T1 [p. 40].'),
                          S('Fasci', 41, 'Tre fasci attorno all\'arteria [p. 41].', dom=[D('Quanti fasci?', esiti=[1])]),
                          S('Nervo mediano', 43, 'Nasce dai fasci laterale e mediale [p. 43].')], pos=2, modello='claude')
PWA_IT = L('lz-anat', [S('Plesso brachiale', 40, 'Il plesso nasce da C5-T1 [p. 40].'),
                       S('Fasci', 41), S('Nervo mediano', 43)], pos=1)
# --- statistica (EN): la PWA ha risposto (e sbagliato) e ha la variante della riparazione; Claude ha poi scritto un livello «breve» ---
BASE_Q = D('What is a sampling distribution?', esiti=[0, 1], ripara='Rispiegazione [p. 1].', rmod='m1', inviati=2)
PWA_EN = L('lz-stat', [S('Sampling distribution', 1, 'A distribution of a statistic [p. 1].', dom=[BASE_Q, D('Variant: what varies across samples?', esiti=[1], variante=True)]),
                       S('Central limit theorem', 2, 'Means tend to normal [p. 2].')], pos=1)
CLAUDE_EN = L('lz-stat', [S('Sampling distribution', 1, 'Breve: statistica tra campioni [p. 1].', liv='breve', dom=[D('What is a sampling distribution?')],
                            altri={'media': {'testo': 'A distribution of a statistic [p. 1].'}}),
                          S('Central limit theorem', 2, 'Means tend to normal [p. 2].'),], pos=0)

def dispositivo(b):
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pe = []
    pg.on('pageerror', lambda e: pe.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    return ctx, pg, pe

def sync(a, b, ids):
    """Un giro di sync tra due dispositivi: ognuno unisce la copia dell'altro (come dati.json / ponte)."""
    ca = [a.evaluate(PRENDI, i) for i in ids]; cb = [b.evaluate(PRENDI, i) for i in ids]
    return a.evaluate(UNISCI, cb), b.evaluate(UNISCI, ca)

testi = lambda r: [s['testo'] for s in r['schermate']]
with sync_playwright() as p:
    br = p.chromium.launch()
    c1, pwa, pe1 = dispositivo(br)
    c2, cla, pe2 = dispositivo(br)
    pwa.evaluate(METTI, [PWA_IT, T + 5000]); cla.evaluate(METTI, [CLAUDE_IT, T])          # la PWA ha salvato DOPO (solo pos)
    pwa.evaluate(METTI, [PWA_EN, T]); cla.evaluate(METTI, [CLAUDE_EN, T + 9000])          # qui è Claude ad aver salvato dopo
    sync(pwa, cla, ['lz-anat', 'lz-stat'])
    sync(pwa, cla, ['lz-anat', 'lz-stat'])   # secondo giro: le unioni si rispediscono e le copie convergono

    for nome, pg in (('PWA', pwa), ('Claude', cla)):
        a = pg.evaluate(PRENDI, 'lz-anat'); s = pg.evaluate(PRENDI, 'lz-stat')
        ok(all(testi(a)), '%s · anatomia: nessuna schermata scritta in Claude persa dopo il pos più nuovo della PWA %s' % (nome, [t[:12] for t in testi(a)]))
        ok(a['pos'] == 1, '%s · anatomia: la posizione resta quella salvata per ultima (PWA, 1): %s' % (nome, a['pos']))
        ok([d['esiti'] for d in a['schermate'][1]['domande']] == [[1]], '%s · anatomia: le domande scritte in Claude ci sono, con la risposta' % nome)
        s0 = s['schermate'][0]
        ok(s0['livello'] == 'breve' and s0['testo'].startswith('Breve'), '%s · statistica: vince il testo «breve» scritto per ultimo in Claude' % nome)
        ok((s0.get('altri') or {}).get('media', {}).get('testo', '').startswith('A distribution'), '%s · statistica: il livello «media» resta negli altri livelli' % nome)
        q = [d['q'] for d in s0['domande']]
        ok(q == ['What is a sampling distribution?', 'Variant: what varies across samples?'], '%s · statistica: la variante della PWA resta, subito dopo la sua domanda %s' % (nome, q))
        d0 = s0['domande'][0]
        ok(d0['esiti'] == [0, 1] and d0.get('ripara') and d0.get('inviati') == 2, '%s · statistica: risposte, rispiegazione e «inviati» della PWA non persi' % nome)
        ok(s['pos'] == 0, '%s · statistica: posizione di Claude (salvata per ultima): %s' % (nome, s['pos']))
    for i in ('lz-anat', 'lz-stat'):
        x, y = pwa.evaluate(PRENDI, i), cla.evaluate(PRENDI, i)
        ok(json.dumps(x['schermate'], sort_keys=True) == json.dumps(y['schermate'], sort_keys=True) and x['updatedAt'] == y['updatedAt'],
           '%s: le due copie convergono (schermate e updatedAt uguali)' % i)
    ok(sync(pwa, cla, ['lz-anat', 'lz-stat']) == (0, 0), 'terzo giro: nessun cambiamento (unione idempotente, niente scritture inutili)')

    # --- casi che non si uniscono ---
    # domande nate in modo indipendente sui due dispositivi (stessa schermata, testi diversi): niente doppioni, vince chi ha risposto
    pwa.evaluate(METTI, [L('lz-ind', [S('Mitosis', 5, 'Testo [p. 5].', dom=[D('Q1 pwa'), D('Q2 pwa')])]), T + 100])
    cla.evaluate(METTI, [L('lz-ind', [S('Mitosis', 5, 'Testo [p. 5].', dom=[D('Q1 claude', esiti=[1]), D('Q2 claude')])]), T])
    sync(pwa, cla, ['lz-ind']); sync(pwa, cla, ['lz-ind'])
    q = [d['q'] for d in pwa.evaluate(PRENDI, 'lz-ind')['schermate'][0]['domande']]
    ok(q == ['Q1 claude', 'Q2 claude'], 'domande indipendenti: niente doppioni, restano quelle con le risposte %s' % q)
    # N84.a (31/12): due generazioni diverse della stessa pagina: testo, livelli e domande restano della stessa copia. In italiano e in inglese, nei due versi e con tre dispositivi
    def G(chi, n, t, en=False): return [L('lz-gen', [S('Osmosi' if not en else 'Sampling', 6, 'Testo %s [p. 6].' % chi, liv='media' if chi != 'B' else 'breve', dom=[D('%s1?' % chi, esiti=[1] * n), D('%s2?' % chi)], modello='m' + chi, altri={'dettagliata': {'testo': 'Lungo %s [p. 6].' % chi}}, vista=t)]), t]
    def di(r): s = r['schermate'][0]; return {x[0] for x in [s['testo'].split()[1], s['modello'][1], *[a['testo'].split()[1] for a in s['altri'].values()], *[d['q'] for d in s['domande'] if not d.get('tenuta')]]}
    for en in (False, True):
        for na, nb, vince in ((2, 1, 'A'), (0, 1, 'B'), (0, 0, 'B'), (1, 1, 'B')):   # a pari risposte l'ultima salvata (B)
            for x in (pwa, cla): x.evaluate("() => Stato.rec.delete('lz-gen')")
            pwa.evaluate(METTI, G('A', na, T, en)); cla.evaluate(METTI, G('B', nb, T + 100, en)); sync(pwa, cla, ['lz-gen']); sync(pwa, cla, ['lz-gen'])
            ra, rb = [x.evaluate(PRENDI, 'lz-gen') for x in (pwa, cla)]
            ok(ra['schermate'] == rb['schermate'] and di(ra) == {vince} and [d['q'] for d in ra['schermate'][0]['domande'] if d.get('tenuta')] == (['A1?'] if vince == 'B' and na else ['B1?'] if vince == 'A' and nb else []) and len(ra['schermate'][0]['altri']) == 1 and ra['schermate'][0]['vista'] == T + 100, 'due generazioni, risposte %d e %d: tutto della copia %s più la domanda già risposta dell’altra, uguale sui due (%s)' % (na, nb, vince, di(ra)))
    esiti = pwa.evaluate("""l => { const cp = x => JSON.parse(JSON.stringify(x)), out = [], u = (a, b) => { const [v, o] = b.updatedAt > a.updatedAt ? [b, a] : [a, b]; return UnioneLz.unisci(cp(v), cp(o)) || cp(v); };
      for (const [i, j, k] of [[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]]) { const z = u(u(l[i], l[j]), l[k]).schermate; z[0].domande.sort((x, y) => x.q < y.q ? -1 : 1); out.push(JSON.stringify(z)); } return out; }""", [dict(G(c, n, T + i)[0], updatedAt=T + i) for i, (c, n) in enumerate((('A', 1), ('B', 3), ('C', 2)))])
    ok(len(set(esiti)) == 1 and di({'schermate': json.loads(esiti[0])}) == {'B'} and [d['q'] for d in json.loads(esiti[0])[0]['domande']] == ['A1?', 'B1?', 'B2?', 'C1?'], 'tre dispositivi, sei ordini: sempre la copia con più risposte più le domande già risposte delle altre (%d esiti diversi)' % len(set(esiti)))
    # (rilievi di D) una copia ha il testo ma non ancora le domande: vince intera quella che le ha; niente testi: chi ha il testo lo tiene. Livelli in ordine diverso: due copie uguali non si riscrivono a vicenda
    for en in (False, True):
        for senza, vince in (('A', 'B'), ('B', 'A')):
            for x in (pwa, cla): x.evaluate("() => Stato.rec.delete('lz-gen')")
            ga, gb = G('A', 0, T, en), G('B', 0, T + 100, en); (ga if senza == 'A' else gb)[0]['schermate'][0]['domande'] = []; pwa.evaluate(METTI, ga); cla.evaluate(METTI, gb); sync(pwa, cla, ['lz-gen']); sync(pwa, cla, ['lz-gen'])
            ra, rb = [x.evaluate(PRENDI, 'lz-gen') for x in (pwa, cla)]; ok(ra['schermate'] == rb['schermate'] and di(ra) == {vince}, 'due generazioni, %s senza domande: tutto della copia %s (%s)' % (senza, vince, di(ra)))
    n = pwa.evaluate("""() => { const cp = x => JSON.parse(JSON.stringify(x)), s = altri => ({ id: 'lz-o', type: 'lezione', updatedAt: 5, schermate: [{ concetto: 'Osmosi', pagine: [6], testo: 'T', livello: 'media', domande: [], altri }] }), a = { testo: 'B' }, b = { testo: 'D' };
      let x = s({ breve: a, dettagliata: b }), y = s({ dettagliata: b, breve: a }), n = 0; for (let i = 0; i < 6; i++) { const u = UnioneLz.unisci(cp(x), cp(y)), w = UnioneLz.unisci(cp(y), cp(x)); if (u) { x = u; n++; } if (w) { y = w; n++; } } return n; }"""); ok(n <= 2, 'stessi livelli in ordine diverso: si riscrive al massimo una volta per copia (%d)' % n)
    # correzione accettata sulla copia che vince: resta; livello scritto altrove sullo stesso testo: non si perde
    corr = [dict(t=T, da='Testo A', a='Testo A giusto')]; ga = G('A', 2, T); ga[0]['schermate'][0]['corr'] = corr; ga[0]['schermate'][0]['testo'] = 'Testo A giusto [p. 6].'
    for x in (pwa, cla): x.evaluate("() => Stato.rec.delete('lz-gen')")
    pwa.evaluate(METTI, ga); cla.evaluate(METTI, G('B', 1, T + 100)); sync(pwa, cla, ['lz-gen']); sync(pwa, cla, ['lz-gen']); ra, rb = [x.evaluate(PRENDI, 'lz-gen')['schermate'][0] for x in (pwa, cla)]
    ok(ra == rb and ra['testo'].startswith('Testo A giusto') and ra['corr'] == corr, 'correzione accettata: resta su tutti e due')
    pwa.evaluate(METTI, [L('lz-liv', [S('Osmosi', 6, 'Comune [p. 6].', dom=[D('P1')])]), T]); cla.evaluate(METTI, [L('lz-liv', [S('Osmosi', 6, 'Comune [p. 6].', dom=[D('C1', esiti=[1])], altri={'breve': {'testo': 'Breve [p. 6].'}})]), T - 5]); sync(pwa, cla, ['lz-liv']); sync(pwa, cla, ['lz-liv']); r = pwa.evaluate(PRENDI, 'lz-liv')['schermate'][0]
    ok(r['altri'].get('breve') and [d['q'] for d in r['domande']] == ['C1'], 'stesso testo, domande diverse: il livello scritto sull’altro resta')
    # lapide più nuova: l'eliminazione vince e non resuscita la lezione
    pwa.evaluate(METTI, [dict(L('lz-del', [S('Osmosis', 7)]), deleted=True), T + 100])
    cla.evaluate(METTI, [L('lz-del', [S('Osmosis', 7, 'Testo [p. 7].')]), T])
    sync(pwa, cla, ['lz-del'])
    ok(cla.evaluate(PRENDI, 'lz-del').get('deleted') is True, 'lapide più nuova: la lezione resta eliminata anche dove aveva più testo')
    # account diversi: mai unire (vincolo inviolabile R03), resta «vince l'ultimo»
    n = pwa.evaluate("""id => { const r = JSON.parse(JSON.stringify(Stato.rec.get(id))); Stato.rec.get(id).acc = 'mio@example.com';
        const s = r.schermate[1]; s.domande = [...s.domande, { q: 'Altrui?', opts: ['a', 'b'], giusta: 'a', esiti: [] }];
        Stato.unisci([{ ...r, acc: 'altro@example.com', updatedAt: 1 }]);
        return Stato.rec.get(id).schermate[1].domande.filter(d => d.q === 'Altrui?').length; }""", 'lz-anat')
    ok(n == 0, 'record di un altro account: nessuna schermata unita (%d)' % n)
    # struttura diversa (divisione rifatta) e vincitore senza testi: si tengono le schermate scritte
    pwa.evaluate(METTI, [L('lz-div', [S('Unico', 9)]), T + 100])
    cla.evaluate(METTI, [L('lz-div', [S('Parte A', 9, 'A [p. 9].'), S('Parte B', 9, 'B [p. 9].')]), T])
    sync(pwa, cla, ['lz-div'])
    ok(testi(pwa.evaluate(PRENDI, 'lz-div')) == ['A [p. 9].', 'B [p. 9].'], 'divisione diversa e vincitore senza testi: restano le schermate scritte')

    # --- M1 (23/12): correzioni accettate in Claude («C'è un errore?»), con la PWA che salva DOPO la sua copia ancora sbagliata ---
    C1 = dict(t=T, p='41', da='Tre fasci attorno alla vena [p. 41].', a='Tre fasci attorno all\'arteria [p. 41].')
    C2 = dict(t=T + 1, p='41', d=dict(q='Quanti fasci?', giusta='b', opts=['a', 'b', 'c', 'd']), n=dict(q='Quanti fasci?', giusta='a', opts=['a', 'b', 'c', 'd']))
    EN = dict(t=T + 2, p='2', da='Means tend to normal [p. 2].', a='Means tend to normal [p. 2]. Only for large samples [p. 2].')   # la nuova contiene la vecchia
    vecchia = L('lz-cor', [S('Fasci', 41, C1['da'], altri={'breve': {'testo': 'In breve. ' + C1['da']}}, dom=[D('Quanti fasci?', 'b', [0], scelta='a')]), S('CLT', 2, EN['da'])], pos=1)
    nuova = L('lz-cor', [S('Fasci', 41, C1['a'], altri={'breve': {'testo': 'In breve. ' + C1['a']}}, dom=[D('Quanti fasci?', 'a', [1], scelta='a')], corr=[C1, C2]), S('CLT', 2, EN['a'], corr=[EN])])
    pwa.evaluate(METTI, [vecchia, T + 8000]); cla.evaluate(METTI, [nuova, T + 10])
    sync(pwa, cla, ['lz-cor']); sync(pwa, cla, ['lz-cor'])
    for nome, pg in (('PWA', pwa), ('Claude', cla)):
        r = pg.evaluate(PRENDI, 'lz-cor'); s0, s1 = r['schermate']
        ok(s0['testo'] == C1['a'] and s0['altri']['breve']['testo'].endswith(C1['a']) and s0['domande'][0]['giusta'] == 'a' and s0['domande'][0]['esiti'] == [1] and len(s0['domande']) == 1,
           '%s · correzione: resta anche se la copia sbagliata è salvata dopo (%r)' % (nome, s0['testo']))
        ok(s1['testo'] == EN['a'] and r['pos'] == 1, '%s · correzione che allunga la frase: applicata una volta sola; posizione della PWA tenuta' % nome)
    ok(sync(pwa, cla, ['lz-cor']) == (0, 0), 'correzione: dopo la convergenza nessuna scrittura inutile')
    inv = pwa.evaluate("([s, c]) => { const r = UnioneLz.correggi(s, c); return [r, UnioneLz.correggi(r, c)]; }", [vecchia['schermate'][0], [C1, C2, dict(t=T + 3, da=C1['a'], a=C1['da'])]])
    ok(inv[0]['testo'] == C1['da'] and inv[0] == inv[1], 'correzione annullata: torna la frase di prima, anche riapplicando l\'elenco')

    ok(not pe1 and not pe2, 'nessun errore nelle pagine %s' % (pe1 + pe2)[:2])
    c1.close(); c2.close(); br.close()
srv.shutdown()
print('TUTTO OK' if not err else 'Sync lezione: %d errori' % len(err))
sys.exit(1 if err else 0)
