"""02/01/2027 (rosso della CI su 15e567e33): un record a cui manca un campo è sano, non rovinato. La porta dei dati (FORMA_REC, 03-modello.ts) gli aggiungeva il campo vuoto:
la copia non era più uguale a quella di Drive, UnioneLibro ne faceva una versione nuova (+1 ms) e, con un orologio avanti di oltre un giorno, l'eliminazione cadeva alla pari: il libro tornava.
Qui ogni campo curato per N136 manca, oppure è del tipo sbagliato, e la sincronizzazione è vera (Drive finto, due dispositivi, orologi giusti e sfasati):
- senza toccare niente Drive tiene il record com'era, con la sua data;
- una modifica e un'eliminazione arrivano all'altro dispositivo, e il campo che non si legge resta com'era arrivato.
Uso: python3 test/campi_assenti.py"""
import datetime
from playwright.sync_api import sync_playwright, TimeoutError
from comune import servi
from drive_finto import Drive, dispositivo, sync, a_mano
srv, base = servi(); err = []; T = [0]; ORA = datetime.datetime(2026, 12, 24, 10, tzinfo=datetime.timezone.utc)
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
def ora(pg, ore): T[0] += 60; pg.ore = ore; pg.clock.set_fixed_time(ORA + datetime.timedelta(hours=ore, seconds=T[0]))
def giro(*l):
    for x in l: ora(x, x.ore); sync(x)
# tipo → (campo che si corregge, record intero)
INTERI = {'libro': ('preferito', dict(nome='Zoologia', materia='Z', pdf=[dict(id='f1', nome='a.pdf', pagine=9)], pdfCestino=[], indice=[dict(capitolo='I')])), 'carta': ('r', dict(mazzo='mz', f='Domanda?', r='Prima', tipo='base')),
          'esame': ('nota', dict(nome='Zoologia', data='2027-01-20')), 'qcreato': ('titolo', dict(titolo='Quiz', materia='Z', domande=[dict(id='q1', q='a', o=['1', '2'])])),
          'lezione': ('titolo', dict(titolo='Lezione', fileId='f1', pagine=[1, 2], schermate=[dict(t='uno')], pos=0)), 'statq': ('n', dict(sk='s1', n=1, ok=1, ultima='2026-12-20', confidenceLog=[dict(c=1)]))}
PROVE = {'libro': ('nome', 'materia', 'pdf', 'pdfCestino', 'indice'), 'carta': ('mazzo',), 'esame': ('nome',), 'qcreato': ('domande',), 'lezione': ('schermate', 'pagine', 'pos'), 'statq': ('confidenceLog',)}
GUASTO = {'nome': [7], 'materia': {'x': 1}, 'mazzo': 7}   # gli altri, liste e numeri: un testo
CASI = {'x-%s-%s-%s' % (t, c, m): (t, c, m) for t, l in PROVE.items() for c in l for m in ('manca', 'guasto')}; CASI['x-libro-tutti-manca'] = ('libro', ('nome', 'materia', 'pdf'), 'manca')
def record(id_, quando):
    t, c, m = CASI[id_.removesuffix('~via')]; r = {**INTERI[t][1], 'id': id_, 'type': t, 'updatedAt': quando}
    for k in (c if isinstance(c, tuple) else (c,)):
        if m == 'manca': del r[k]
        else: r[k] = GUASTO.get(k, 'guasto')
    return r
NUOVO = {'libro': True, 'statq': 5}
ORDINATI = {i + v for i, (t, c, _) in CASI.items() for v in ('', '~via') if t == 'lezione' or 'pdf' in c}   # l'unione di libri e lezioni rimette in ordine da sé l'elenco dei PDF, le pagine e la posizione (UnioneLibro, UnioneLz): lì conta solo che niente si perda e niente torni
def com_era(r, id_):   # il campo della prova è ancora com'era arrivato
    t, c, m = CASI[id_]; return all((k not in r) if m == 'manca' else r.get(k) == GUASTO.get(k, 'guasto') for k in (c if isinstance(c, tuple) else (c,)))
with sync_playwright() as p:
    b = p.chromium.launch()
    for nome, avanti in (('orologi giusti', 0), ('25 ore avanti', 25), ('3 giorni avanti', 72)):
        d = Drive(); a, c = dispositivo(b, base, d), dispositivo(b, base, d)
        for x in (a, c): a_mano(x); ora(x, 0)
        giro(a, c); ora(a, avanti); q = int((ORA + datetime.timedelta(hours=avanti)).timestamp() * 1000)
        mandati = {i: record(i, q) for k in CASI for i in (k, k + '~via')}
        # il campo guasto arriva dal disco, com'è; quello che manca anche da Stato.salva, come lo scrive l'app: solo così la copia di qui e quella di Drive hanno i campi in un altro ordine
        a.evaluate("async l => { for (const r of l) await DB.salva([r]); }", [r for i, r in mandati.items() if 'guasto' in i]); a.reload(); a.wait_for_selector('.tabbar'); a_mano(a); ora(a, avanti)
        a.evaluate("async l => { for (const r of l) await Stato.salva(r); await Stato.scritto(); }", [{**r, 'updatedAt': 0} for i, r in mandati.items() if 'manca' in i]); giro(a); prima = d.record(); ora(a, 0); giro(c, a)   # «c» corregge ed elimina da un giro indietro: una versione fantasma scritta da «a» qui gli arriva dopo
        senza = lambda r: {k: v for k, v in r.items() if k not in ('acc', 'updatedAt')}; su = d.record(); diversi = [i for i, r in mandati.items() if i not in ORDINATI and (su.get(i) != prima.get(i) or senza(su.get(i, {})) != senza(r))]
        ok(not diversi, '%s: letti e risincronizzati, %d record su Drive sono ancora com\'erano, con la loro data; cambiati %s' % (nome, len(mandati), diversi))
        c.evaluate("async ([C, N]) => { for (const id in C) { const r = Stato.prendi(id), [t, k] = C[id]; r[k] = N[t] ?? 'Corretto'; await Stato.salva(r); Stato.elimina(id + '~via'); } await Stato.scritto(); }", [{i: [t, INTERI[t][0]] for i, (t, _, _) in CASI.items()}, NUOVO])
        giro(c, a, c, a); su = d.record(); VEDE = "ids => ids.map(id => [Stato.prendi(id) || null, !Stato.prendi(id + '~via')])"
        for chi, l in (('Drive', [[su.get(i), su.get(i + '~via', {'deleted': True}).get('deleted')] for i in CASI]), ('chi ha scritto', a.evaluate(VEDE, list(CASI))), ('chi ha corretto', c.evaluate(VEDE, list(CASI)))):
            f = [i for i, (r, via) in zip(CASI, l) if not r or r.get(INTERI[CASI[i][0]][0]) != NUOVO.get(CASI[i][0], 'Corretto')]; v = [i for i, (r, via) in zip(CASI, l) if not via]
            ok(not f and not v, '%s, %s: %d modifiche e %d eliminazioni arrivate; mancano %s e %s' % (nome, chi, len(CASI), len(CASI), f, v))
        g = [i for i in CASI if i not in ORDINATI and not com_era(su[i], i)]; ok(not g, '%s: dopo la modifica il campo mancante manca ancora e quello guasto è com\'era arrivato; no %s' % (nome, g))
        ok(not a.errori + c.errori, '%s: nessun errore di pagina %s' % (nome, (a.errori + c.errori)[:2])); a.context.close(); c.context.close()
    # il nome che manca non si aggiunge al record: lo regge chi lo legge (esamiNoti, l'ordine e i riquadri della Biblioteca, la scelta del libro), e il ripiego si vede ma non si salva
    d = Drive(); x = dispositivo(b, base, d); a_mano(x); ora(x, 0)
    x.evaluate("""async () => { localStorage.setItem('imc-rami', '1'); const g = ymd(new Date()); for (const r of [{ id: 'es-x', type: 'esame', data: g }, { id: 'lib-1', type: 'libro', pdf: [{ id: 'f1', nome: 'a.pdf', pagine: 9 }] }, { id: 'lib-2', type: 'libro', nome: 'Zoologia', pdf: [{ id: 'f2', nome: 'b.pdf', pagine: 9 }] }]) await Stato.salva({ ...r, updatedAt: 0 }); await Stato.scritto(); }""")
    x.reload(); x.wait_for_selector('.tabbar'); a_mano(x); ora(x, 0); giro(x); prima = {i: d.record().get(i) for i in ('es-x', 'lib-1')}; visto = {}
    def guarda(k, c):   # aspetta che la schermata sia disegnata; se non arriva, il caso qui sotto è rosso
        try: x.wait_for_function("c => document.querySelector('main')?.innerText.includes(c)", arg=c, timeout=8000)
        except TimeoutError: err.append('%s: «%s» non arriva' % (k, c))
        visto[k] = x.inner_text('main')
    for s, c in (('oggi', 'Inizia in 3 passi'), ('cal', 'Come sei messo'), ('biblioteca', 'Senza cartella')): x.evaluate("s => { vai(s); }", s); guarda(s, c)
    x.get_by_text('Senza cartella').first.click(); guarda('biblioteca', 'In ordine di nome')   # è qui che i libri si mettono in ordine di nome
    x.evaluate("() => { vaiStudio('esami'); }"); guarda('esami', 'Aggiungi esame')
    visto['scelta'] = x.evaluate("() => { const l = libriScelta({ serve: 'pdf' }); return l.map(nomiLibri(l)).sort().join(); }"); visto['cerca'] = x.evaluate("() => JSON.stringify(Biblioteca.elenco(Biblioteca.libri(), 'a.pdf'))")
    ok('undefined' not in ' '.join(visto.values()) and 'Zoologia' in visto['biblioteca'] and 'Senza nome' in visto['biblioteca'] and visto['scelta'] == 'Senza nome,Zoologia' and '"titolo":"Senza nome"' in visto['cerca'] and x.evaluate("() => esamiNoti().find(e => e.id === 'es-x').nome") == 'Esame' and not x.errori,
       'un esame e un libro senza nome: %s si aprono, si chiamano «Esame» e «Senza nome», nessuno dice «undefined» (%s) %s' % (', '.join(visto), visto['scelta'], x.errori[:2]))
    giro(x); dopo = {i: d.record().get(i) for i in prima}; qui = x.evaluate("() => ['es-x', 'lib-1'].map(i => { const r = Stato.prendi(i); return [r.nome ?? null, r.updatedAt]; })")
    ok(all(prima.values()) and dopo == prima and not any('nome' in r for r in dopo.values()) and qui == [[None, prima[i]['updatedAt']] for i in prima], '«Esame» e «Senza nome» non si salvano: qui e su Drive il nome manca ancora e la data è la stessa'); x.context.close()
    b.close()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
