"""N122 (01/01/2027, domanda di B): un lavoro della coda rovinato sul disco (campo mancante, numero al posto del testo) non deve togliere gli altri. Prima, con 4 campi su 79, spariva tutta la coda.
- R1 la schermata: un campo alla volta, anche annidato, in 6 modi, su un lavoro fermo e su uno finito: gli altri argomenti si leggono uguali e nessun errore in pagina; R2 la stessa cosa col layout vecchio;
- R3 il motore: il primo della fila è rovinato, gli altri finiscono nel loro ordine; R4 guardare la coda non riscrive il disco: il record rovinato resta com'era;
  (qui è spento il passaggio nel quiz delle domande rimaste fuori, che scrive sul disco di suo: lo prova quiz_completa.py)
- R5 di chi sono le domande non si legge più (`specifica`): «Riprova» riprende lo stesso lavoro con le domande che aveva.
- R6 un lavoro che non si legge non riparte di nascosto, e riprovare col libro illeggibile non costa chiamate all'AI.
- R7 (B, 01/01) aprendo la coda da ogni porta riparte solo chi è «In attesa»: in pausa, fermato, fallito, con lo stato illeggibile o tolto no; quello tolto riparte solo se lo si sceglie di nuovo in «Prepara la giornata».
- R8 (D e B, 01/01) se non si legge `specifica` il lavoro non compare (N139): le domande pronte restano sul disco, niente chiamate di nascosto, gli altri finiscono e il conto a schermo è quello delle righe; rimesso in coda l'argomento
  riparte lo stesso lavoro, senza doppioni e senza rifare le domande pronte. Se non si legge `quantita` si vede, con quante ne erano state chieste; un `ultimoErrore` che non è testo non si scrive a schermo.
Servizi simulati: IA.chiedi → mockCervello (0 token), lettura dei PDF; rete esterna bloccata."""
import re, sys
from playwright.sync_api import sync_playwright
from comune import attesa, attendi_async
from quiz_completa import ok, err
from coda_piani import tutti, finita
from coda_motore import nuova, parte, menu, stato, CODA, FERMO, STATI, txt

MODI = {'nullo': 'null', 'numero': '7', 'testo': "'zz'", 'lista': '[null, 7]', 'oggetto': '{ x: 1 }', 'assente': 'undefined'}
PREPARA = """async () => { const E = window.__E = [], cp = x => JSON.parse(JSON.stringify(x)), T = Date.now(); addEventListener('error', e => E.push('pagina: ' + e.message)); addEventListener('unhandledrejection', e => E.push('promessa: ' + (e.reason?.message || e.reason)));
  window.__chiedi = IA.chiedi; window.__tutti = ArchivioQuiz.quizTutti; ArchivioQuiz.quizTutti = () => []; CodaQuizQualita.innestaUnita = async l => l; CodaQuizQualita.ferme = async () => {}; const L = await CodaQuiz.lista(CodaQuiz.accountAttuale());
  window.__L = L.map((l, i) => { const x = { ...cp(l), ...[{}, { stato: 'in_pausa' }, { stato: 'in_coda', prossimoTentativoIl: T + 36e5, ultimoErrore: 'Limite' }, { stato: 'in_pausa', ultimoErrore: '3 lotti di fila' }][i] }; if (i) x.risultati = x.risultati.slice(0, 3); const d = cp(x.risultati[0]); d.id += 'r'; d.domanda += ' altra';
    x.revisioni = [{ id: d.id, domanda: d, stato: 'da_rivedere', tentativi: 1, motivi: ['m'], pagine: [1] }]; x.revisioniStoriche = cp(x.revisioni); return x; });
  window.__disco = async xs => { const d = await new Promise(k => { const q = indexedDB.open(CodaQuiz.NOME_DB); q.onsuccess = () => k(q.result); }), t = d.transaction(['lavori', 'lease'], xs ? 'readwrite' : 'readonly'), s = t.objectStore('lavori'); if (xs) { t.objectStore('lease').clear(); s.clear(); xs.forEach(x => s.put(x)); }
    const q = s.getAll(); await new Promise(k => { t.oncomplete = k; }); d.close(); return q.result; };
  window.__rompi = (o, via, v) => { const r = cp(o); let p = r; for (const k of via.slice(0, -1)) p = p[k]; if (v === undefined) delete p[via.at(-1)]; else p[via.at(-1)] = v; return r; };
  window.__testo = o => JSON.stringify(o, (k, v) => v && typeof v === 'object' && !Array.isArray(v) ? Object.fromEntries(Object.entries(v).sort(([a], [b]) => a < b ? -1 : 1)) : v);
  window.__via = () => document.querySelectorAll('.foglio-sfondo, .aiuto, dialog').forEach(e => e.remove());
  const vie = [], giro = (o, via) => { for (const k of Object.keys(o)) { if (!via.length && /^(id|account)$/.test(k) || Array.isArray(o) && +k) continue; const v = [...via, Array.isArray(o) ? +k : k]; vie.push(v); if (o[k] && typeof o[k] === 'object' && v.length < 3) giro(o[k], v); } }; giro(__L[1], []); return vie; }"""
# apre la coda con il lavoro `i` rovinato e aspetta che gli altri si leggano come a coda sana (`sane`; senza, si legge com'è la coda sana)
GUARDA = """async ([i, via, v, sel, sane]) => { __E.length = 0; __via(); const xs = __L.map((l, j) => i === j ? __rompi(l, via, v) : l), lui = i < 0 ? '' : xs[i].id; await __disco(xs); CodaQuizUI.apri(sel === '.cd [data-riga]' ? { riapri: true } : { pianoId: __L[0].specifica.pianoId, tutte: true });
  const leggi = () => Object.fromEntries([...document.querySelectorAll(sel)].map(x => [x.dataset.riga || x.firstElementChild?.textContent, x.textContent])), t0 = performance.now(), va = () => { const r = leggi(); return sane ? Object.keys(sane).every(k => r[k] === sane[k]) : Object.keys(r).length > 2; };
  while (!va() && performance.now() - t0 < 2500) await new Promise(z => setTimeout(z, 5)); await new Promise(z => setTimeout(z, 10)); const d = (await __disco()).find(x => x.id === lui);
  return { va: va(), r: leggi(), E: [...new Set(__E)], disco: i < 0 || __testo(d) === __testo(xs[i]), d: i < 0 ? '' : Object.keys(d).filter(k => __testo(d[k]) !== __testo(xs[i][k])) }; }"""
CORRI = """async ([via, v]) => { __E.length = 0; __via(); CodaQuiz.inVolo.clear(); __partiti.length = 0; const T = Date.now(), xs = __L.map((l, j) => { const x = { ...l, stato: 'in_coda', risultati: [], revisioni: [], revisioniStoriche: [], checkpoint: [], rapportoQualita: undefined, ultimoErrore: null, prossimoTentativoIl: null, prioritaIl: j ? null : T, creatoIl: T - 1e5 + j, innestoId: undefined, innestate: undefined }; return j ? x : __rompi(x, via, v); });
  await __disco(xs); CodaQuizUI.apri({ riapri: true }); let L = []; const t0 = performance.now(), va = () => xs.slice(1).every(x => L.find(l => l.id === x.id)?.stato === 'completato'); while (!va() && performance.now() - t0 < 8000) { await new Promise(z => setTimeout(z, 20)); L = await CodaQuiz.lista(CodaQuiz.accountAttuale()); }
  const al = xs.slice(1).map(__k), p = [...new Set(__partiti)].filter(x => al.includes(x)); return { va: va() && p.join() === al.join() && !__E.length, p, E: [...__E] }; }"""

SOLO = """async ([via, v]) => { const vera = Date.now; let salto = 0, giri = 0; Date.now = () => vera() + salto; __via(); CodaQuiz.inVolo.clear(); await __disco([__rompi({ ...__L[1], stato: 'in_coda', revisioni: [], ultimoErrore: null, prossimoTentativoIl: null }, via, v)]); const a = CodaQuiz.accountAttuale(), n = __chiamate;
  try { for (let i = 0; i < 4; i++) { const r = await CodaQuizRunner.avanza(a); if (r.lavoro) giri++; salto += 72e5; } } finally { Date.now = vera; } return [__chiamate - n, giri]; }"""

FERMI = """async () => { __via(); CodaQuiz.inVolo.clear(); __partiti.length = 0; const S = [{ stato: 'in_pausa' }, { stato: 'in_pausa', fermato: 5 }, { stato: 'in_pausa', ultimoErrore: '3 lotti di fila senza domande valide' }, { stato: 'zz' }, { stato: 'annullato' }, { stato: 'in_coda' }];
  await __disco(__L.map((l, i) => ({ ...l, revisioni: [], revisioniStoriche: [], checkpoint: [], rapportoQualita: undefined, innestoId: undefined, innestate: undefined, ultimoErrore: null, prossimoTentativoIl: null, prioritaIl: null, risultati: l.risultati.slice(0, 3), creatoIl: 1e12 + i, ...S[i] }))); return __L.map(__k); }"""

def porte(b):
    g, ids = nuova(b, 3, 0); parte(g, ids, 3); finita(g); g.evaluate(PREPARA); K = g.evaluate(FERMI); senza = [{**x, 'unita': [u for u in x['unita'] if x['pianoId'] + '|' + u != K[4]]} for x in tutti(ids, 3)]
    for nome, js, x, parti in (('da Cerca', 'CodaQuizUI.apri({ riapri: true })', None, {5}), ('dalla pillola', "CodaQuizUI.apri({ piani: x, intensita: '1', riapri: true })", senza, {5}), ('in sottofondo', 'void CreaQuiz.proseguiPiani()', None, {5}), ('da «Prepara la giornata»', "CodaQuizUI.apri({ piani: x, intensita: '1' })", senza, {5}), ('«Prepara la giornata» con quello tolto scelto di nuovo', "CodaQuizUI.apri({ piani: x, intensita: '1' })", tutti(ids, 3), {4, 5})):
        g.evaluate(FERMI); g.evaluate('x => { %s; }' % js, x); k = [K[i] for i in parti]
        attesa(lambda: attendi_async(g, "async k => { const L = await CodaQuiz.lista(CodaQuiz.accountAttuale()); return k.every(y => L.find(l => __k(l) === y).stato === 'completato'); }", k, 12000)); f = attesa(lambda: attendi_async(g, FERMO))
        r = g.evaluate("async () => Object.fromEntries((await __disco()).map(l => [__k(l), [l.stato, l.risultati.length]]))"); vuole = {y: ['completato', 6] if i in parti else [('in_pausa', 'in_pausa', 'in_pausa', 'zz', 'annullato')[i], 3] for i, y in enumerate(K)}
        ok(f and r == vuole and set(g.evaluate('() => __partiti')) == set(k), 'R7 %s: parte solo chi è in attesa (%d), gli altri %d restano fermi' % (nome, len(k), 6 - len(k)), [r, g.evaluate('() => __partiti')])
    g.context.close()
    # il gesto vero: si toglie un argomento, si chiude il foglio, si tocca la pillola
    g, ids = nuova(b, 2, 0); g.evaluate("() => { const f = IA.chiedi; window.__via2 = false; IA.chiedi = async (...a) => { __chiamate++; while (!__via2) await new Promise(z => setTimeout(z, 20)); return f(...a); }; }"); parte(g, ids, 2); k = ids[1] + '|U2'; menu(g, k, 'Togli dalla coda'); stato(g, k, 'annullato')
    g.locator('.foglio-testa button').first.click(); g.locator('[data-coda-sottofondo]').click(); g.wait_for_selector('.cd [data-riga]'); g.evaluate("() => { __via2 = true; }")
    attesa(lambda: attendi_async(g, "async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).filter(l => l.stato === 'completato').length >= 3", None, 20000)); f = attesa(lambda: attendi_async(g, FERMO)); r = g.evaluate(STATI)
    ok(f and r[k] == 'annullato' and sorted(r.values()) == ['annullato'] + ['completato'] * 3, 'R7 tolto, chiuso il foglio e toccata la pillola: resta tolto, gli altri 3 finiscono', r); g.context.close()

# quattro lavori: gli altri tre da fare, il secondo rovinato con 3 domande pronte (s = il suo stato)
MISTO = """async ([via, v, s]) => { __via(); CodaQuiz.inVolo.clear(); __partiti.length = 0; const p = { revisioni: [], revisioniStoriche: [], checkpoint: [], rapportoQualita: undefined, innestoId: undefined, innestate: undefined, ultimoErrore: null, prossimoTentativoIl: null, prioritaIl: null };
  await __disco(__L.map((l, i) => i === 1 ? __rompi({ ...l, ...p, stato: s, creatoIl: 1e12 }, via, v) : { ...l, ...p, stato: 'in_coda', risultati: [], creatoIl: 1e12 + i })); window.__primo = __testo((await __disco()).find(l => l.id === __L[1].id)); CodaQuizUI.apri({ riapri: true }); return __L.map(__k); }"""
COM = """async () => { const L = await __disco(), x = L.find(l => l.id === __L[1].id), n = [...document.querySelectorAll('.cd [data-riga], .cd div.cr-r')].map(e => (/(\\d+) (?:di (\\d+)|domand[ae] pront)/.exec(e.querySelector('small').textContent) || []).slice(1, 3).map(y => +y || 0)), t = [...document.querySelectorAll('.cd-anello text')].map(e => e.textContent);
  return { n: L.length, intatto: __testo(x) === __primo, fatte: x.risultati.length, diverse: new Set(x.risultati.map(q => q.domanda)).size, prime: __L[1].risultati.every(q => x.risultati.some(y => y.id === q.id)), stato: x.stato, altri: L.filter(l => l !== x).map(l => l.stato + l.risultati.length).join(), righe: n.length, conto: t[0] + ' ' + t[1], somma: n.reduce((a, y) => a + y[0], 0) + ' di ' + n.reduce((a, y) => a + (y[1] || y[0]), 0), partiti: [...new Set(__partiti)] }; }"""

def scarto(b):
    g, ids = nuova(b, 2, 0); parte(g, ids, 2); finita(g); g.evaluate(PREPARA); TRE = ','.join(['completato6'] * 3); ALTRI = "async () => { const L = await CodaQuiz.lista(CodaQuiz.accountAttuale()); return __L.every((y, i) => i === 1 || L.find(l => l.id === y.id)?.stato === 'completato'); }"
    for campo in (['specifica'], ['specifica', 'quantita']):
        male = []; n = 0; si = len(campo) > 1
        for m, v in MODI.items():
            if si and m == 'numero': continue
            for s in ('in_pausa', 'in_coda'):
                if si and s == 'in_coda': continue   # si legge: riparte da solo come uno sano
                n += 1; K = g.evaluate("([c, s]) => (%s)([c, %s, s])" % (MISTO, v), [campo, s]); f = attesa(lambda: attendi_async(g, ALTRI, None, 12000)) and attesa(lambda: attendi_async(g, FERMO)) and attesa(lambda: g.wait_for_function("n => document.querySelectorAll('.cd [data-riga], .cd div.cr-r').length === n", arg=4 if si else 3, timeout=3000)); r = g.evaluate(COM)
                if not (f and r['n'] == 4 and r['intatto'] and r['fatte'] == 3 and r['altri'] == TRE and K[1] not in r['partiti'] and r['conto'] == r['somma'] == ('21 di 24' if si else '18 di 18')): male.append([m, s, 'prima', r])
                # si rimette in coda lo stesso argomento
                g.evaluate("() => __via()"); g.evaluate("x => CodaQuizUI.apri({ piani: x, intensita: '1' })", tutti(ids, 2)); riga = g.locator('[data-riga="%s"]' % K[1]); attesa(lambda: g.wait_for_function("() => [...document.querySelectorAll('.cd-anello text')].length && !/Leggo/.test(document.querySelector('.cd').innerText)")); attesa(lambda: attendi_async(g, FERMO))
                # N151: senza `specifica` il lavoro riparte da solo appena letto il libro; senza la sola quantità resta in pausa, e «Riprendi» lo finisce. Prima si guardava lo stato di
                # quel momento: letto un attimo prima della ripartenza diceva «in pausa», e la voce «Riprendi» non c'era già più
                fermo = not si or g.evaluate(COM)['stato'] == 'in_pausa'
                if si and fermo: menu(g, K[1], 'Riprendi')
                attesa(lambda: attendi_async(g, "async () => (await __disco()).find(l => l.id === __L[1].id).stato === 'completato'", None, 12000)); attesa(lambda: attendi_async(g, FERMO)); r = g.evaluate(COM)
                if not (fermo and r['n'] == 4 and r['stato'] == 'completato' and r['fatte'] == r['diverse'] == 6 and r['prime'] and r['altri'] == TRE): male.append([m, s, 'rimesso', fermo, r])
        ok(not male, 'R8 non si legge %s (%d casi): niente perso, niente di nascosto, gli altri finiscono, il conto torna; rimesso in coda finisce lui, senza doppioni' % ('.'.join(campo), n), male[:2])
    for m, v in MODI.items():
        if m == 'testo': continue
        k = g.evaluate("async () => { __via(); await __disco(__L.map((l, i) => i === 1 ? __rompi(l, ['ultimoErrore'], %s) : l)); CodaQuizUI.apri({ riapri: true }); return __k(__L[1]); }" % v); ok(attesa(lambda: g.locator('[data-riga="%s"] small' % k, has_text=re.compile('In pausa, 3 di 6$')).wait_for(timeout=4000)), 'R8 `ultimoErrore` %s: la frase di sempre' % m, txt(g))
    g.context.close()

def giro(g, js, casi):
    """Un giro dentro la pagina per ogni modo: gli argomenti li fa Python, le copie le fa il browser. Torna chi non va."""
    male = []; n = 0
    for via, pre, post in casi:
        for m, v in MODI.items():
            r = g.evaluate("a => (%s)([...a[0], a[1], %s, ...a[2]])" % (js, v), [pre, via, post]); n += 1
            if not r['va'] or r['E'] or not r.get('disco', True): male.append(['.'.join(map(str, via)), m, r['va'], r['E'][:2], r.get('d')])
    return n, male

if __name__ == '__main__':
    parti = sys.argv[1:] or ['r1', 'r3', 'r7', 'r8']
    with sync_playwright() as p:
        b = p.chromium.launch(); g, ids = nuova(b, 2, 0); parte(g, ids, 2); finita(g); vie = g.evaluate(PREPARA)
        if 'r1' in parti:
            g.evaluate("() => { IA.chiedi = async () => { throw new Error('Failed to fetch'); }; }")
            for nome, sel, cambia, chi in (('R1 schermata nuova', '.cd [data-riga]', '() => {}', (1, 3)), ('R2 foglio vecchio', '.cq-hud li', "() => localStorage.setItem('imc-rami', '0')", (1,))):
                g.evaluate(cambia); g.evaluate(GUARDA, [-1, [], None, sel, None]); g.wait_for_function("s => document.querySelectorAll(s).length > 2", arg=sel); sane = g.evaluate(GUARDA, [-1, [], None, sel, None])['r']; n = 0; male = []
                for i in chi:
                    lui = g.evaluate("([i, s]) => s === '.cd [data-riga]' ? __k(__L[i]) : __L[i].specifica.argomento", [i, sel]); altri = {k: v for k, v in sane.items() if k != lui}
                    x, y = giro(g, GUARDA, [(v, [i], [sel, altri]) for v in vie if len(v) < (4 if i == 3 else 3)]); n += x; male += y
                ok(not male and len(altri) >= 2, '%s: %d lavori rovinati, uno alla volta: gli altri si leggono uguali, nessun errore, sul disco resta com’era' % (nome, n), male[:6])
            g.evaluate("() => localStorage.setItem('imc-rami', '1')"); g.evaluate("() => { IA.chiedi = __chiedi; }")
        if 'r3' in parti:
            n, male = giro(g, CORRI, [(v, [], []) for v in vie if len(v) == 1 or v[0] == 'specifica' and len(v) == 2]); ok(not male, 'R3 il motore: %d volte il primo della fila è rovinato, e gli altri finiscono nel loro ordine' % n, male[:6])
            # R5: si rovina `specifica` di un lavoro fermo a 3 domande; il piano lo dà per non entrato, «Riprova» lo ritrova
            k = g.evaluate("async () => { __via(); CodaQuiz.inVolo.clear(); const x = __L.map(l => ({ ...l, stato: 'completato' })); x[1] = { ...__L[1], revisioni: [], specifica: 7 }; await __disco(x); return __k(__L[1]); }"); g.evaluate("x => CodaQuizUI.apri({ piani: x, intensita: '1', riapri: true })", tutti(ids, 2))
            r = attesa(lambda: attendi_async(g, "async k => { const l = (await CodaQuiz.lista(CodaQuiz.accountAttuale())).find(l => __k(l) === k); return l && l.id === __L[1].id && l.risultati.length >= 3; }", k, 15000)); ok(r, 'R5 non si legge di chi sono le domande: torna lo stesso lavoro, con le 3 che aveva', [attesa.errore[:200], g.evaluate("async () => (await __disco()).map(l => [l.id, l.specifica?.microstep || l.specifica, l.stato, l.risultati?.length])")])
            # R6: chi non si legge non parte di nascosto, e chi ha il libro illeggibile riprova senza spendere: l'orologio salta avanti di 2 ore, 4 volte
            for nome, via, v in (('di chi è', ['specifica'], '7'), ('il suo stato', ['stato'], "'zz'"), ('il testo del libro', ['input', 'pagine', 0, 'testo'], '7')):
                n, giri = g.evaluate("([via]) => (%s)([via, %s])" % (SOLO, v), [via]); ok(n == 0 and giri >= (4 if via[0] == 'input' else 0) and (via[0] == 'input' or not giri), 'R6 non si legge %s: nessuna chiamata all’AI (%d riprese)' % (nome, giri), [n, giri])
            k = g.evaluate("async () => { __via(); CodaQuiz.inVolo.clear(); await __disco([__rompi({ ...__L[1], revisioni: [] }, ['stato'], 'zz')]); CodaQuizUI.apri({ riapri: true }); return __k(__L[1]); }"); g.locator('[data-riga="%s"]' % k, has_text='In pausa, 3 di 6').wait_for(); menu(g, k, 'Riprendi')
            ok(attesa(lambda: finita(g)) and g.evaluate("async () => (await __disco())[0].risultati.length") == 6, 'R6 lo stato non si legge: vale «In pausa», e «Riprendi» lo finisce', g.evaluate("async () => (await __disco()).map(l => [l.stato, l.risultati.length, l.ultimoErrore])"))
        if 'r7' in parti: porte(b)
        if 'r8' in parti: scarto(b)
        b.close()
    print('ERRORI: %d' % len(err) if err else 'TUTTO OK · N122 coda_rovinata'); sys.exit(1 if err else 0)
