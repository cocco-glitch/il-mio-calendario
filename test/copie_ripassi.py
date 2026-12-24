"""24/12 (5.8, V-3): un appunto diviso in due copie. La flashcard che passa da una copia all'altra porta con sé la storia dei ripassi, con l'app vera e due dispositivi che passano da Drive.
A stesso appunto cambiato su due dispositivi: la riga che resta solo nella copia · B riga tagliata dall'originale e incollata nella copia, poi rimessa · C la copia si elimina e la riga torna nell'originale ·
D i due dispositivi la spostano tutti e due, ognuno con un ripasso suo · E carta già ripartita da zero prima di questa correzione: i due pezzi di storia si uniscono, senza ripassi inventati ·
F risposta diversa o carta mai vista: niente storia di un'altra carta · G copia nata dall'importazione da Drive ·
H due carte diverse con la stessa domanda, anche con risposte simili: ognuna tiene la sua · I carta corretta dallo studente mentre la sposta (risposta, domanda) ·
J risposta riscritta da capo su un dispositivo solo: la storia resta alla riga dell'originale ·
L la risposta cambia mentre la riga passa: la storia passa solo se è identica (spazi e maiuscola iniziale a parte), 12 coppie di senso opposto o quasi · K carta corretta mentre passa: la copia non tiene mai la storia dove lo stesso appunto, corretto senza dividerlo, non la terrebbe (11 esempi, anche di senso opposto). Simulati: Google e Drive (test/drive_finto.py). Dati inventati, due materie, IT ed EN."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo, sync, a_mano
srv, base = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
Q = ['Quando si pota il glicine? :: Due volte l’anno', 'What does a price ceiling create? :: A shortage', 'Dove stanno i tilacoidi? :: Nel cloroplasto']; F = [q.split(' :: ')[0] for q in Q]
SCRIVI = "async ([id, t]) => { const a = Stato.prendi(id) || Appunti.nuovo({ id, titolo: 'Lezione' }); Appunti.salva({ ...a, testo: t }); await Stato.scritto(); }"
# un ripasso vero (FSRS) con la data scelta, come lo scrive la sessione
VOTA = """async ([f, voti]) => { const c = Carte.carte().find(x => x.f === f); for (const [g, v] of voti) { const id = 'mem-cr-' + c.id, m = Stato.prendi(id), st = Ripassi.passo(m ? { d: m.d, s: m.s } : null, v, m ? Math.round((new Date(g) - new Date(m.ultimo)) / 864e5) : 0);
  await Stato.salva({ id, type: 'memoria', updatedAt: 0, er: 'carta:' + c.id, d: st.d, s: st.s, due: '2027-01-20', ultimo: g, n: (m ? m.n : 0) + 1, lapsi: 0, log: ((m && m.log) || []).concat([[g, v]]) }, true); } }"""
# dove sta la carta (o = originale, c = copia), con i giorni dei suoi ripassi; una voce per carta viva
STATO = "f => Carte.carte().filter(x => x.f === f).map(x => { const m = Stato.prendi('mem-cr-' + x.id); return [x.mazzo === 'mz-ap-L' ? 'o' : 'c', m ? m.log.map(l => l[0].slice(8) + ':' + l[1]).join(' ') : '', m ? m.n : 0, m ? m.er === 'carta:' + x.id : true]; })"
COPIA = "() => (Stato.tutti('appunto').find(x => x.alt === 'ap-L') || {}).id"
ORFANE = "() => Stato.tutti('memoria').filter(m => m.er.startsWith('carta:') && !Stato.prendi(m.er.slice(6).replace(/:r$/, ''))).length"
G5 = [['2026-12-01', 3], ['2026-12-05', 3], ['2026-12-14', 4]]; L5 = '01:3 05:3 14:4'
# K: carte corrette in risposte corte, dove poche lettere cambiano il senso
D = 'Effetto sulla pressione?'
CASI = [(D+' :: ipotensione', D+' :: ipertensione'), ('Dose iniziale? :: 10 mg', 'Dose iniziale? :: 10 mg/kg'), ('Il blocco è permanente? :: è reversibile', 'Il blocco è permanente? :: non è reversibile'),
 ('Quale ione entra? :: Na+', 'Quale ione entra? :: Na'), ('Quale ione entra? :: Na+', 'Quale ione entra? :: K+'), ('Is demand elastic? :: It is elastic', 'Is demand elastic? :: It is inelastic'), ('Dose? :: 5 mg al giorno', 'Dose? :: 50 mg al giorno'),
 ('Causa di ipotensione? :: Shock', 'Causa di ipertensione? :: Shock'), ('Nervo I: sensitivo o motorio? :: Sensitivo', 'Nervo II: sensitivo o motorio? :: Sensitivo'), ('Capitale? :: Roma', 'Capitale? :: La città di Parigi in Francia'),
 ('Causa di ipotensione? :: Shock', 'Causa di ipertensione? :: Rene malato')]
# L: coppie di D (24/12): domanda uguale, risposta che si somiglia e dice altro
L = [('Dose massima?', '10 mg', '100 mg'), ('Che cosa causa?', 'ipotiroidismo', 'ipertiroidismo'), ('Il virus?', 'è vivo', 'non è vivo'), ('Is the block permanent?', 'reversible', 'irreversible'), ('Quali fibre?', 'efferenti', 'afferenti'), ('Soglia del neurone?', '55 mV', '−55 mV'),
     ('Quale movimento?', 'abduzione', 'adduzione'), ('Che cosa si usa per la filtrazione?', 'insulina', 'inulina'), ('Quale ione?', 'Na+', 'Na'), ('Is demand elastic?', 'It is elastic', 'It is inelastic'), ('Che frutto è?', 'pèsca', 'pésca'), ('Simbolo del monossido?', 'CO', 'Co')]
FAI = """async ([a, b, dove]) => { const t = 'x' + Math.random().toString(36).slice(2, 8), id = 'ap-' + t, [f, r] = a.split(' :: ');
  const s = (i, testo, extra) => Appunti.salva({ ...(Stato.prendi(i) || Appunti.nuovo({ id: i, titolo: 'L', ...extra })), testo });
  s(id, a); const c = Carte.carte().find(x => x.mazzo === 'mz-ap-' + t), m = 'mem-cr-' + c.id; await Stato.salva({ id: m, type: 'memoria', updatedAt: 0, er: 'carta:' + c.id, d: 5, s: 9, due: '2027-01-20', ultimo: '2026-12-03', n: 3, lapsi: 0, log: [['2026-12-01', 3], ['2026-12-02', 3], ['2026-12-03', 3]] }, true);
  if (dove === 'stesso') s(id, b); else { s(id, 'nulla'); s('ap-alt-' + t, b, { alt: id }); }
  const z = Carte.carte().filter(x => x.mazzo === (dove === 'stesso' ? 'mz-ap-' + t : 'mz-ap-alt-' + t)); return z.map(x => (Stato.prendi('mem-cr-' + x.id) || { n: 0 }).n).join(); }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    def coppia():
        d = Drive(); a = dispositivo(b, base, d); c = dispositivo(b, base, d); a_mano(a); a_mano(c); return a, c
    def fine(l, t): e = sum((x.errori for x in l), []); ok(not e, t + ' nessun errore di pagina %s' % e[:2]); [x.context.close() for x in l]
    def giri(a, c, n=2): [(sync(a), sync(c)) for _ in range(n)]
    def diviso():
        """l'originale resta con le prime due righe, la copia ha tutte e tre: la terza (con tre ripassi) è solo lì"""
        a, c = coppia(); a.evaluate(SCRIVI, ['ap-L', '\n'.join(Q)]); [a.evaluate(VOTA, [f, G5]) for f in F]; giri(a, c)
        c.evaluate(SCRIVI, ['ap-L', '\n'.join(Q) + '\nscritto sull’altro']); a.evaluate(SCRIVI, ['ap-L', '\n'.join(Q[:2]) + '\nscritto qui']); giri(a, c); k = a.evaluate(COPIA); assert k and k == c.evaluate(COPIA), k
        if 'scritto qui' not in a.evaluate("() => Stato.prendi('ap-L').testo"): raise SystemExit('preparazione: ha vinto l’altro testo')
        return a, c, k
    a, c, k = diviso(); t = c.evaluate("k => Stato.prendi(k).testo", k); c.evaluate(SCRIVI, [k, t + '\nancora']); s = c.evaluate(STATO, F[2]); ok(s == [['c', L5, 3, True]], 'A la carta che passa alla copia tiene i 3 ripassi %s' % s)
    ok([c.evaluate(STATO, f) for f in F[:2]] == [[['o', L5, 3, True]]] * 2, 'A le due rimaste nell’originale sono una sola, con la loro storia'); giri(a, c)
    ok(a.evaluate(STATO, F[2]) == s == c.evaluate(STATO, F[2]) and a.evaluate(ORFANE) == 0 == c.evaluate(ORFANE), 'A uguale sull’altro dispositivo, nessuna memoria orfana'); v = a.evaluate("() => Stato.ver"); giri(a, c); ok(v == a.evaluate("() => Stato.ver"), 'A le sync dopo non cambiano più nulla')
    # B: taglia e incolla fra le due, nei due ordini di salvataggio
    c.evaluate(SCRIVI, ['ap-L', Q[1]]); c.evaluate(SCRIVI, [k, Q[2] + '\n' + Q[0]]); ok(c.evaluate(STATO, F[0]) == [['c', L5, 3, True]], 'B tolta dall’originale e incollata nella copia %s' % c.evaluate(STATO, F[0]))
    c.evaluate(SCRIVI, ['ap-L', Q[1] + '\n' + Q[0]]); c.evaluate(SCRIVI, [k, Q[2]]); ok(c.evaluate(STATO, F[0]) == [['o', L5, 3, True]], 'B rimessa nell’originale prima di toglierla dalla copia: una carta sola %s' % c.evaluate(STATO, F[0]))
    # C
    c.evaluate("k => Appunti.elimina(Stato.prendi(k))", k); c.evaluate(SCRIVI, ['ap-L', '\n'.join(Q)]); ok(c.evaluate(STATO, F[2]) == [['o', L5, 3, True]], 'C copia eliminata, riga riscritta nell’originale %s' % c.evaluate(STATO, F[2]))
    giri(a, c); ok(all(a.evaluate(STATO, f) == [['o', L5, 3, True]] for f in F), 'C e sull’altro dispositivo'); fine([a, c], 'A-C')
    # D: tutti e due la ripassano e la spostano prima di sentirsi
    a, c, k = diviso()
    for x, g in ((a, '2026-12-20'), (c, '2026-12-21')):
        x.evaluate(SCRIVI, [k, x.evaluate("k => Stato.prendi(k).testo", k)]); x.evaluate(VOTA, [F[2], [[g, 3]]])
    giri(a, c, 3); s = [x.evaluate(STATO, F[2]) for x in (a, c)]; ok(s[0] == s[1] == [['c', L5 + ' 20:3 21:3', 5, True]], 'D spostata su due dispositivi, un ripasso per uno: 3 + 1 + 1 %s' % s); fine([a, c], 'D')
    # D2: l'altro la ripassa sul mazzo di prima, dopo lo spostamento e prima della sync
    a, c, k = diviso(); a.evaluate(SCRIVI, [k, a.evaluate("k => Stato.prendi(k).testo", k)])
    c.evaluate("""async f => { const m = Stato.rec.get('mem-cr-' + [...Stato.rec.values()].find(x => x.type === 'carta' && x.f === f).id); await Stato.salva({ ...m, n: 4, ultimo: '2026-12-22', log: m.log.concat([['2026-12-22', 1]]) }, true); }""", F[2]); giri(a, c)
    a.evaluate(SCRIVI, [k, a.evaluate("k => Stato.prendi(k).testo", k) + '\nora']); giri(a, c); s = [x.evaluate(STATO, F[2]) for x in (a, c)]; ok(s[0] == s[1] == [['c', L5 + ' 22:1', 4, True]], 'D2 ripasso arrivato tardi sul mazzo di prima: si aggiunge al primo salvataggio %s' % s); fine([a, c], 'D2')
    # E: già ripartita da zero con l'app di prima
    a, c, k = diviso(); a.evaluate("""async ([k, f, r]) => { const m = 'mz-ap-' + k.replace(/^ap-/, ''); await Stato.salva({ id: m, type: 'mazzo', updatedAt: 0, nome: 'x', padre: 'mz-appunti' }, true); Carte.riempi(m, [{ f, r }]); }""", [k, *Q[2].split(' :: ')])
    a.evaluate(VOTA, [F[2], [['2026-12-23', 3]]]); era = a.evaluate(STATO, F[2]); a.evaluate(SCRIVI, [k, a.evaluate("k => Stato.prendi(k).testo", k)]); s = a.evaluate(STATO, F[2]); ok(era == [['c', '23:3', 1, True]] and s == [['c', L5 + ' 23:3', 4, True]], 'E ripartita da zero: ritrova i 3 di prima, tiene quello dopo %s → %s' % (era, s))
    a.evaluate(SCRIVI, [k, a.evaluate("k => Stato.prendi(k).testo", k)]); ok(a.evaluate(STATO, F[2]) == s, 'E una volta sola'); fine([a, c], 'E')
    # F
    a, c, k = diviso(); f = F[2]; a.evaluate(SCRIVI, [k, f + ' :: Nella membrana interna del mitocondrio']); ok(a.evaluate(STATO, f) == [['c', '', 0, True]], 'F stessa domanda, risposta tutta diversa: riparte da zero %s' % a.evaluate(STATO, f)); fine([a, c], 'F')
    a, c, k = diviso(); a.evaluate(SCRIVI, [k, 'Perché si vira? :: Per risalire il vento']); ok(a.evaluate(STATO, 'Perché si vira?') == [['c', '', 0, True]], 'F carta mai vista: nessuna storia'); fine([a, c], 'F2')
    # H, I: le carte partono dall'originale con la loro storia (giorni diversi) e passano nella copia. TRE = per domanda e risposta: [dove, giorni]
    TRE = "() => Carte.carte().map(x => { const m = Stato.prendi('mem-cr-' + x.id); return x.f + ' :: ' + x.r + ' | ' + (x.mazzo === 'mz-ap-L' ? 'o' : 'c') + ' ' + (m ? m.log.map(l => l[0].slice(8)).join(' ') : ''); }).sort()"
    VOTA_R = "async ([l, g]) => { const [f, r] = l.split(' :: '), c = Carte.carte().find(x => x.f === f && x.r === r), id = 'mem-cr-' + c.id; await Stato.salva({ id, type: 'memoria', updatedAt: 0, er: 'carta:' + c.id, d: 5, s: 9, due: '2027-01-20', ultimo: '2026-12-' + g, n: 1, lapsi: 0, log: [['2026-12-' + g, 3]] }, true); }"
    def passa(nome, righe, voti, orig, copia, attesi, poi=None):
        """righe nell'originale con i ripassi `voti`; poi l'originale resta con `orig` e la copia con `copia`; attesi sul primo dispositivo e, dopo la sync, sull'altro"""
        a, c = coppia(); a.evaluate(SCRIVI, ['ap-L', '\n'.join(righe)]); [a.evaluate(VOTA_R, [r, g]) for r, g in voti]
        a.evaluate("async t => { Appunti.salva(Appunti.nuovo({ id: 'ap-alt-L', alt: 'ap-L', titolo: 'Lezione (copia)', testo: 'x' })); await Stato.scritto(); }", ''); giri(a, c)
        for ordine in (['ap-L', orig], ['ap-alt-L', copia]), (['ap-alt-L', copia], ['ap-L', orig]): [a.evaluate(SCRIVI, [i, '\n'.join(l)]) for i, l in ordine]
        giri(a, c); s = [x.evaluate(TRE) for x in (a, c)]; ok(s[0] == s[1] == sorted(attesi), nome + ' %s' % s[0]); fine([a, c], nome[:2])
    for S1, S2, V in (('Definisci lo shock :: Perdita acuta di volume circolante', 'Definisci lo shock :: Vasodilatazione da infezione diffusa', 'diverse'), ('Define elasticity :: Response of demand to its own price', 'Define elasticity :: Response of demand to its own prices', 'quasi uguali')):
        passa('H stessa domanda, risposte %s, passano tutte e due' % V, [S1, S2], [(S1, '03'), (S2, '09')], ['nulla'], [S2, S1], [S1 + ' | c 03', S2 + ' | c 09'])
        passa('H stessa domanda, risposte %s, ripassata solo la seconda' % V, [S1, S2], [(S2, '09')], ['nulla'], [S1, S2], [S1 + ' | c ', S2 + ' | c 09'])
    S1, S2 = 'Definisci lo shock :: Perdita acuta di volume circolante', 'Definisci lo shock :: Vasodilatazione da infezione diffusa'
    passa('H stessa domanda, ne passa una sola', [S1, S2], [(S1, '03'), (S2, '09')], [S1], [S2], [S1 + ' | o 03', S2 + ' | c 09'])
    passa('H carta nuova con la domanda di una rimasta là', [S1], [(S1, '03')], [S1], [S2], [S1 + ' | o 03'])
    R, R2, R3 = 'What shifts a demand curve? :: A change in incme', 'What shifts a demand curve? :: A change in income', 'What shifts the demand curve? :: A change in incme'
    passa('I risposta corretta mentre passa: da zero, la storia è di un’altra risposta', [R], [(R, '05')], ['nulla'], [R2], [R2 + ' | c '])
    passa('I domanda corretta mentre passa', [R], [(R, '05')], ['nulla'], [R3], [R3 + ' | c 05'])
    passa('I corretta nella copia, ma quella di prima è ancora nell’originale: la storia resta là', [R], [(R, '05')], [R], [R2], [R + ' | o 05'])
    # J: conflitto vero, su un dispositivo la risposta è riscritta da capo; comunque si salvi dopo, l'originale non perde la storia della sua riga
    for primo, vince in (('copia', 'nuova'), ('originale', 'nuova'), ('copia', 'vecchia'), ('originale', 'vecchia')):   # vince = quale risposta resta nell'originale
        a, c = coppia(); a.evaluate(SCRIVI, ['ap-L', '\n'.join(Q)]); [a.evaluate(VOTA, [f, G5]) for f in F]; giri(a, c)
        due = [(a, '\n'.join(Q) + '\nscritto qui'), (c, '\n'.join(Q[:2]) + '\n' + F[2] + ' :: Dentro gli organelli verdi della foglia')]; [x.evaluate(SCRIVI, ['ap-L', t]) for x, t in (due if vince == 'nuova' else due[::-1])]; giri(a, c); k = a.evaluate(COPIA)
        ok(('organelli' in a.evaluate("() => Stato.prendi('ap-L').testo")) == (vince == 'nuova'), 'J preparazione: nell’originale la risposta %s' % vince)
        for i in ([k, 'ap-L'] if primo == 'copia' else ['ap-L', k]): a.evaluate(SCRIVI, [i, a.evaluate("i => Stato.prendi(i).testo", i)])
        giri(a, c); s = [x.evaluate(STATO, F[2]) for x in (a, c)]; ok(s[0] == s[1] and ['o', L5, 3, True] in s[0], 'J nell’originale la risposta %s, salvata prima la %s: l’originale tiene i 3 ripassi %s' % (vince, primo, s)); fine([a, c], 'J')
    a = dispositivo(b, base, Drive()); a_mano(a); r = [(x, y, a.evaluate(FAI, [x, y, 'stesso']), a.evaluate(FAI, [x, y, 'copia'])) for x, y in CASI]
    ok(all(q in ('0', '3') and z in ('0', q) for *_, q, z in r), 'K la copia mai più dello stesso appunto: %s' % [(q, z) for *_, q, z in r]); 
    for q, r1, r2 in L:
        for x, y in ((r1, r2), (r2, r1)): z = a.evaluate(FAI, [q + ' :: ' + x, q + ' :: ' + y, 'copia']); ok(z == '0', 'L «%s» → «%s» mentre passa nella copia: da zero (%s)' % (x, y, z))
    for x, y in (('Q? :: Nel  citoplasma', 'Q? :: nel citoplasma'), ('Il {{rene}} filtra', 'Il {{rene}}  filtra'), ('What is supply? :: Quantity offered', 'What is supply? :: Quantity offered')): z = a.evaluate(FAI, [x, y, 'copia']); ok(z == '3', 'L risposta identica, spazi e maiuscola iniziale a parte: la storia passa «%s» (%s)' % (y, z))
    fine([a], 'K, L')
    # G: il file su Drive è cambiato e l'appunto pure: la versione dell'app diventa un appunto a parte
    d = Drive(); a = dispositivo(b, base, d); a_mano(a)
    a.evaluate("""async ([q0, q1, q2]) => { await caricaChunk('biblioteca-appunti.js', () => typeof appuntiDaDrive !== 'undefined'); let t = q0 + '\\n' + q1; const D = { scaricaTesto: async () => t }, v = [{ id: 'fx', name: 'Lezione.md', mimeType: 'text/markdown' }];
      window.__imp = async x => { if (x) t = x; await appuntiDaDrive(v, '', [0], D); await Stato.scritto(); }; await window.__imp(); const x = Appunti.tutti()[0]; Appunti.salva({ ...x, testo: x.testo + '\\n' + q2 }); }""", Q)
    [a.evaluate(VOTA, [f, G5]) for f in F]; a.evaluate("t => window.__imp(t)", Q[0] + '\nil docente ha tolto una riga')
    s = a.evaluate("l => l.map(f => Carte.carte().filter(x => x.f === f).map(x => { const m = Stato.prendi('mem-cr-' + x.id); return m ? m.log.length : 0; }))", F); ok(s == [[3], [3], [3]], 'G importazione da Drive: ogni carta una volta sola, con i suoi 3 ripassi %s' % s); fine([a], 'G'); b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
