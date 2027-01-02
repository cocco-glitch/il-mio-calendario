"""N122 (01/01/2027): la schermata della coda attaccata al motore vero (07-rami12coda.ts, aggancia). Le soglie sono di D, scritte prima del codice.
- M1 otto argomenti di due piani: «Il prossimo» è quello che parte davvero, «Adesso» chi genera davvero; M2 «Fai prima» e «Riprendi»: primo a partire, gli altri nello stesso ordine, 40 su 40;
- M3 «Pausa» e «Riprendi» con la risposta in volo: nessuna chiamata doppia, nessuna domanda persa; M4 «Togli» e «Annulla»: tutto com'era, 40 su 40, in pausa, fermato, in attesa, in volo, con domande da altrove;
- M5 «Ferma tutto» e «Riprendi tutto»; M6 il libro che manca: una frase sola, «Riprova» toccato due volte vale una, e non c'è più se le domande arrivano da un altro dispositivo;
- M7 «Aggiungi argomenti»: chi è in coda è segnato e bloccato, nessun doppione; M8 foglio chiuso alla prima chiamata: finiscono tutti, e dalla pillola si rivede la coda; M9 al limite dell'AI e senza rete nessuno risulta generare; M10 da Cerca, «Apri la coda dei quiz» porta alla coda nuova o al foglio di prima, secondo il layout;
- M11 (N151) il gesto che arriva fra «domande salvate» e «fine del passo»: «Annulla», «Riprendi», scelto di nuovo, foglio chiuso. L'argomento restava su «Adesso» per sempre, senza nessuno che lavorasse.
Servizi simulati: IA.chiedi → mockCervello (0 token), lettura dei PDF; rete esterna bloccata."""
import re, sys
from playwright.sync_api import sync_playwright
from comune import attesa, attendi_async
from quiz_completa import pagina, foto, ok, err, FUORI
from coda_piani import MATERIE, PIANI, APRI, LAVORI, QUIZ2, tutti, finita

# testimoni: chi prende davvero il motore (prossimo), e ogni scritta a schermo col suo momento
NUOVO = """async lento => { localStorage.setItem('imc-rami', '1'); await caricaChunk('rami.js', () => typeof Rami !== 'undefined'); __lento = lento; window.__k = l => l.specifica.pianoId + '|' + l.specifica.microstep;
  window.__partiti = []; window.__falsi = []; window.__detti = 0; let detto = ''; const v = CodaQuiz.prossimo;
  CodaQuiz.prossimo = async (...a) => { const prima = detto, l = await v(...a); if (l) { const stesso = __partiti[__partiti.length - 1] === __k(l); __partiti.push(__k(l)); if (prima && !stesso) {   /* un altro gruppo di chi genera già non è una partenza */ __detti++; if (prima !== __k(l)) __falsi.push([prima, __k(l)]); } } return l; };
  const guarda = () => { const r = [...document.querySelectorAll('.cd [data-riga]')].filter(x => /^il prossimo|, il prossimo/i.test(x.querySelector('small').textContent)); if (r.length > 1) __falsi.push(['due prossimi', r.length]); detto = r[0]?.dataset.riga || ''; };
  new MutationObserver(guarda).observe(document.body, { subtree: true, childList: true, characterData: true }); }"""
# «Adesso» contro lo stato dei lavori, ogni 40 ms: quanto dura al massimo una scritta non vera (fra un gruppo e l'altro la schermata tiene ferma l'ultima per 0,7 secondi)
ADESSO = """() => { let da = 0; window.__bugia = 0; window.__sguardi = 0; window.__t = setInterval(async () => { const c = document.querySelector('.cd'); if (!c) return; const s = [...c.querySelectorAll('section')].find(x => x.querySelector('h3')?.textContent === 'Adesso');
  const v = s ? [...s.querySelectorAll('[data-riga]')].filter(x => / di \\d+, /.test(x.textContent)).map(x => x.dataset.riga) : [], L = await CodaQuiz.lista(CodaQuiz.accountAttuale()), g = L.filter(l => l.stato === 'in_esecuzione' || CodaQuiz.inVolo.has(l.id)).map(__k); if (v.length) __sguardi++;
  if (v.some(x => !g.includes(x))) { da = da || performance.now(); __bugia = Math.max(__bugia, performance.now() - da); } else da = 0; }, 40); }"""
CODA = "async () => CodaQuiz.inOrdine(await CodaQuiz.lista(CodaQuiz.accountAttuale())).map(__k)"
TUTTO = "async () => Object.fromEntries((await CodaQuiz.lista(CodaQuiz.accountAttuale())).map(l => { const { aggiornatoIl, ...x } = l; return [__k(l), JSON.stringify(x, Object.keys(x).sort())]; }))"
# nessuno tiene il turno della coda e nessuna risposta è in volo: la corsa è uscita, da sola non riparte
FERMO = "async () => { const d = await new Promise(k => { const q = indexedDB.open(CodaQuiz.NOME_DB); q.onsuccess = () => k(q.result); }), n = await new Promise(k => { const q = d.transaction('lease').objectStore('lease').count(); q.onsuccess = () => k(q.result); }); d.close(); return !n && !CodaQuiz.inVolo.size; }"
QUANTE = "async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).map(l => l.specifica.quantita)"
STATI = "async () => Object.fromEntries((await CodaQuiz.lista(CodaQuiz.accountAttuale())).map(l => [__k(l), l.stato]))"
ANELLO = "() => document.querySelector('.cd-anello').getAttribute('aria-label').match(/\\d+/g).map(Number)"
txt = lambda g: g.inner_text('.cd')
def menu(g, k, voce=None):
    g.locator('[data-riga="%s"]' % k).click(); g.wait_for_selector('.lungo-menu'); v = [x.split('\n')[0] for x in g.locator('.lungo-menu .lungo-voce').all_inner_texts()]
    if voce: g.locator('.lungo-voce', has_text=voce).click()
    else: g.keyboard.press('Escape')
    g.wait_for_selector('.lungo-menu', state='detached'); return v
def stato(g, k, s, t=8000): return attesa(lambda: attendi_async(g, "async ([k, s]) => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).some(l => __k(l) === k && l.stato === s)", [k, s], t))
def nuova(b, n=4, lento=250, mat=MATERIE[:2], w=360):
    g = pagina(b, w); ids = g.evaluate(PIANI, [mat, n, [0] * len(mat)]); g.evaluate(NUOVO, lento); return g, ids
def parte(g, ids, n): g.evaluate(APRI, tutti(ids, n)); g.wait_for_function("() => window.__chiamate > 0"); attesa(lambda: attendi_async(g, "async n => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).length === n", n * len(ids)))
def sane(g, n):
    L = g.evaluate("async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).map(l => [l.stato, l.risultati.length, l.specifica.quantita, new Set(l.risultati.map(q => q.domanda)).size])"); return len(L) == n and all(s == 'completato' and a == q == u for s, a, q, u in L), L

def m1(b):
    g, ids = nuova(b); B, E = ids; g.evaluate(ADESSO); parte(g, ids, 4); ok('Coda dei quiz' in g.inner_text('.foglio-testa') and g.locator('[data-avanzamento]').count() == 0, 'M1 a layout nuovo si apre la schermata nuova'); foto(g, 'motore-corsa')
    ok(g.evaluate("() => document.querySelectorAll('.cd .cr-r').length") == 8, 'M1 tutti e otto gli argomenti in elenco'); finita(g); g.wait_for_selector('.cd .fatto'); t = txt(g); foto(g, 'motore-fine')
    f, n, bug, sg = g.evaluate("() => [__falsi, __detti, __bugia, __sguardi]"); ok(not f and n >= 6, 'M1 «Il prossimo» è quello che parte davvero (%d volte)' % n, f); ok(bug < 1000 and sg > 50, 'M1 «Adesso» è chi genera davvero (al massimo %d ms di ritardo, %d sguardi)' % (bug, sg))
    ok('48 domande pronte su 8 argomenti' in t and g.evaluate(ANELLO) == [48, 48] and sane(g, 8)[0], 'M1 alla fine il conto torna', [t, sane(g, 8)]); ok(not g.evaluate(FUORI), 'M1 360 px senza scorrimento di lato')
    n0 = g.evaluate('() => __chiamate'); g.evaluate(APRI, tutti(ids, 4)); g.wait_for_selector('.cd .fatto'); ok(g.evaluate('() => __chiamate') == n0 and len(g.evaluate(LAVORI)) == 8, 'M1 riaperta: nessuna richiesta e nessun lavoro in più'); g.context.close()
    # quanto manca: dopo un minuto di misura lo dice, e fra un argomento e l'altro non si azzera (l'orologio salta avanti di 61 secondi)
    g, ids = nuova(b); parte(g, ids, 4); attesa(lambda: attendi_async(g, "async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).filter(l => l.stato === 'completato').length >= 2")); g.evaluate("() => { const n = Date.now; Date.now = () => n() + 61000; }"); ok(attesa(lambda: g.get_by_text(re.compile('^Finisco tra circa \\d+ minut[oi]\\. Tieni aperta l’app\\.$')).wait_for(timeout=6000)), 'M1 dopo un minuto dice quanto manca', txt(g)); foto(g, 'motore-minuti'); finita(g); ok(sane(g, 8)[0], 'M1 e finisce'); g.context.close()
    # tre materie, con due gesti: vince l'ultimo
    g, ids = nuova(b, 2, 300, MATERIE); g.evaluate(APRI.replace("'1'", "'3'"), tutti(ids, 2)); g.wait_for_function('() => __chiamate > 0'); attesa(lambda: attendi_async(g, "async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).length === 6")); menu(g, ids[2] + '|U2', 'Fai prima'); menu(g, ids[1] + '|U2', 'Fai prima'); attesa(lambda: g.wait_for_function("k => document.querySelector(`[data-riga='${k}'] small`)?.textContent.toLowerCase().includes('il prossimo')", arg=ids[1] + '|U2'))
    n = g.evaluate('() => __partiti.length'); g.wait_for_function('() => new Set(__partiti).size >= 3', timeout=30000); o = g.evaluate('() => __partiti'); ok(max(g.evaluate(QUANTE)) > 6, 'M1 argomenti da più di un gruppo', g.evaluate(QUANTE)); ok(o[n] == ids[1] + '|U2' and list(dict.fromkeys(o[n:]))[1] == ids[2] + '|U2', 'M1 con due «Fai prima» vince l’ultimo, subito dopo il gruppo in corso, poi l’altro', [n, o]); finita(g); ok(not g.evaluate('() => __falsi') and sane(g, 6)[0], 'M1 tre materie: nessun ordine falso', g.evaluate('() => __falsi')); g.context.close()

def m2(b):
    """La corsa sta ferma sulla prima chiamata: 40 gesti sulla coda vera, l'ordine letto dal motore."""
    g, ids = nuova(b, 6, 0); g.evaluate("() => { const f = IA.chiedi; IA.chiedi = async (...a) => { __chiamate++; await new Promise(z => { window.__molla = z; }); return f(...a); }; }"); parte(g, ids, 6); K = [i + '|U%d' % n for i in ids for n in range(1, 7)]; prima = ripr = 0; brutti = []
    for i in range(40):
        q = g.evaluate(CODA); k = q[1 + (i * 7) % (len(q) - 1)]; menu(g, k, 'Fai prima'); attendi_async(g, "async k => CodaQuiz.inOrdine(await CodaQuiz.lista(CodaQuiz.accountAttuale())).map(__k)[0] === k", k); d = g.evaluate(CODA)
        if d == [k] + [x for x in q if x != k]: prima += 1
        else: brutti.append([k, q, d])
    ok(prima == 40, 'M2 «Fai prima»: primo, e gli altri nello stesso ordine, %d su 40' % prima, brutti[:1])
    for i in range(40):
        q = g.evaluate(CODA); k = q[1 + (i * 5) % (len(q) - 1)]; menu(g, k, 'Metti in pausa'); stato(g, k, 'in_pausa'); g.locator('[data-riga="%s"]' % k, has_text='In pausa').wait_for(); v = menu(g, k, 'Riprendi'); stato(g, k, 'in_coda'); d = g.evaluate(CODA)
        if d == [k] + [x for x in q if x != k]: ripr += 1
        else: brutti.append([k, q, d])
    ok(ripr == 40, 'M2 «Riprendi»: primo, e gli altri nello stesso ordine, %d su 40' % ripr, brutti[:1]); ok(g.evaluate('() => __chiamate') <= 2, 'M2 80 gesti, nessuna chiamata in più', g.evaluate('() => __chiamate')); g.context.close()

def m3(b):
    g, ids = nuova(b, 2, 500); parte(g, ids, 2); k = ids[0] + '|U1'; menu(g, k, 'Metti in pausa'); stato(g, k, 'in_pausa'); attesa(lambda: g.locator('[data-riga="%s"]' % k, has_text='finisco le domande iniziate').wait_for(timeout=4000)); ok('finisco le domande iniziate' in txt(g), 'M3 in pausa con la risposta in volo: lo dice', txt(g)); foto(g, 'motore-esce')
    menu(g, k, 'Riprendi'); ok(stato(g, k, 'in_esecuzione', 2000), 'M3 «Riprendi» continua la stessa risposta', g.evaluate(STATI)); finita(g); g.wait_for_selector('.cd .fatto'); n = g.evaluate('() => __chiamate'); ok(sane(g, 4)[0], 'M3 nessuna domanda persa né doppia', sane(g, 4)); g.context.close()
    g, ids = nuova(b, 2, 100); parte(g, ids, 2); finita(g); m = g.evaluate('() => __chiamate'); ok(n == m, 'M3 tante chiamate quante senza toccare niente (%d)' % m, [n, m]); g.context.close()
    # in pausa davvero: gli altri vanno avanti, le sue domande si studiano
    g, ids = nuova(b, 2, 300); parte(g, ids, 2); menu(g, k, 'Metti in pausa'); attesa(lambda: attendi_async(g, "async k => { const L = await CodaQuiz.lista(CodaQuiz.accountAttuale()); return L.every(l => l.stato === (__k(l) === k && l.risultati.length < l.specifica.quantita ? 'in_pausa' : 'completato')); }", k, 60000)); s = g.evaluate(STATI); ok(sum(x == 'completato' for x in s.values()) >= 3, 'M3 uno in pausa non ferma gli altri', s); g.context.close()

def m4(b):
    g, ids = nuova(b, 6, 0); g.evaluate("() => { const f = IA.chiedi; IA.chiedi = async (...a) => { __chiamate++; await new Promise(z => { window.__molla = z; }); return f(...a); }; }"); parte(g, ids, 6); K = [i + '|U%d' % n for i in ids for n in range(1, 7)][1:]
    # stati misti scritti nella coda: in pausa, fermato, in attesa dopo un errore, portato davanti, con domande già fatte
    g.evaluate("""async K => { const a = CodaQuiz.accountAttuale(), d = await new Promise(k => { const q = indexedDB.open(CodaQuiz.NOME_DB); q.onsuccess = () => k(q.result); }), L = await CodaQuiz.lista(a), X = [{ stato: 'in_pausa' }, { stato: 'in_pausa', fermato: 5 }, { prossimoTentativoIl: Date.now() + 36e5, ultimoErrore: 'Limite', tentativi: 2 }, { prioritaIl: 77 }, {}];
      await new Promise(k => { const t = d.transaction('lavori', 'readwrite'), s = t.objectStore('lavori'); K.forEach((x, i) => { const l = L.find(y => __k(y) === x); s.put({ ...l, ...X[i % 5] }); }); t.oncomplete = k; }); d.close(); const v = [...document.querySelectorAll('.cd')].length; }""", K)
    menu(g, K[3], 'Fai prima'); g.locator('[data-riga="%s"]' % K[0], has_text='In pausa').wait_for(); g.locator('[data-riga="%s"]' % K[3], has_text='Il prossimo').wait_for(); giusti = 0; brutti = []
    for i in range(40):
        k = K[(i * 3) % len(K)]; prima = g.evaluate(TUTTO); an = g.evaluate(ANELLO); q = g.evaluate(CODA); menu(g, k, 'Togli dalla coda'); stato(g, k, 'annullato'); a = g.locator('.avviso', has_text='tolto dalla coda').last; a.wait_for(); g.wait_for_function("k => !document.querySelector(`[data-riga='${k}']`)", arg=k)
        a.get_by_role('button', name='Annulla').click(); g.wait_for_selector('[data-riga="%s"]' % k); attendi_async(g, "async k => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).find(l => __k(l) === k).stato !== 'annullato'", k); dopo = g.evaluate(TUTTO)
        if prima == dopo and g.evaluate(CODA) == q and g.evaluate(ANELLO) == an: giusti += 1
        else: brutti.append([k, prima[k], dopo[k]])
    ok(giusti == 40, 'M4 «Togli» e «Annulla»: posto, stato, attesa, quantità e conti com’erano, %d su 40' % giusti, brutti[:1]); g.context.close()
    # in volo: tolto mentre l'AI risponde, le domande pagate restano; «Annulla» prima e dopo che la risposta è tornata
    for quando in ('prima', 'dopo'):
        g, ids = nuova(b, 2, 700); k = ids[0] + '|U1'; parte(g, ids, 2); p0 = g.evaluate(ANELLO)[0]; menu(g, k, 'Togli dalla coda'); stato(g, k, 'annullato'); a = g.locator('.avviso', has_text='tolto dalla coda').last.get_by_role('button', name='Annulla')
        if quando == 'dopo': attendi_async(g, "async k => { const l = (await CodaQuiz.lista(CodaQuiz.accountAttuale())).find(l => __k(l) === k); return !CodaQuiz.inVolo.has(l.id) && l.risultati.length > 0; }", k, 8000)
        n = g.evaluate("async k => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).find(l => __k(l) === k).risultati.length", k); a.click(); finita(g); an = attesa(lambda: g.wait_for_function("() => /^24 di 24 /.test(document.querySelector('.cd-anello').getAttribute('aria-label'))", timeout=5000)); ok(sane(g, 4)[0] and an, 'M4 «Annulla» %s che la risposta torni (%d già salvate): finisce, niente perso né doppio' % (quando, n), [sane(g, 4), g.evaluate(ANELLO)]); g.context.close()
    # tolto e non rimesso: gli altri finiscono, le sue pronte restano nel quiz e nel conto; rimesso più tardi riparte da quelle
    g, ids = nuova(b, 2, 700); k = ids[0] + '|U1'; parte(g, ids, 2); menu(g, k, 'Togli dalla coda'); attesa(lambda: attendi_async(g, "async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).every(l => /completato|annullato/.test(l.stato)) && !CodaQuiz.inVolo.size", None, 60000)); g.wait_for_selector('.cd .fatto')
    n = g.evaluate("async k => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).find(l => __k(l) === k).risultati.length", k); q = {x['p'] + '|' + x['u']: x['n'] for x in g.evaluate(QUIZ2)}; an = g.evaluate(ANELLO); ok(n > 0 and q.get(k) == n and an == [18 + n, 18 + n], 'M4 tolto mentre genera: le sue %d domande si studiano e restano nel conto' % n, [n, q, an]); foto(g, 'motore-tolto')
    g.context.close(); g, ids = nuova(b, 1, 700); k = ids[0] + '|U1'; TANTE = APRI.replace("'1'", "'3'"); g.evaluate(TANTE, tutti(ids, 1)); g.wait_for_function('() => __chiamate > 0'); menu(g, k, 'Togli dalla coda'); attendi_async(g, "async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).every(l => /completato|annullato/.test(l.stato)) && !CodaQuiz.inVolo.size", None, 60000)
    LAV = "async k => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).filter(l => __k(l) === k).map(l => [l.id, l.risultati.map(q => q.id), l.stato])"; lav = g.evaluate(LAV, k)[0]; g.evaluate(TANTE, tutti(ids, 1)); finita(g); g.wait_for_selector('.cd .fatto')
    d = g.evaluate(LAV, k); ok(len(d) == 1 and d[0][0] == lav[0] and lav[1] and d[0][1][:len(lav[1])] == lav[1] and len(d[0][1]) > len(lav[1]), 'M4 rimesso più tardi: stesso lavoro, riparte dalle %d che ha' % len(lav[1]), [lav, d]); g.context.close()
    # le sue domande arrivano da un altro dispositivo mentre è tolto: «Annulla» non fa nascere un secondo lavoro né un secondo conto
    g, ids = nuova(b, 2, 900); k = ids[1] + '|U2'; parte(g, ids, 2); menu(g, k, 'Togli dalla coda'); stato(g, k, 'annullato')
    g.evaluate("""async p => { await ArchivioQuiz.pronto(); await Stato.salva({ id: 'qc-altrove', type: 'qcreato', updatedAt: 0, titolo: 'Economics 2', materia: 'Economics', creato: new Date().toISOString(), pianoId: p, uid: 'U2', codaId: 'cq-altrove', domande: Array.from({ length: 3 }, (_, i) => ({ id: 'alt-' + i, sk: 'qc-altrove', t: 'fill', lv: 'Completamento', q: 'a' + i, a: ['1'], show: '1', e: 'b' })) }, true); }""", ids[1])
    g.locator('.avviso', has_text='tolto dalla coda').last.get_by_role('button', name='Annulla').click(); stato(g, k, 'in_coda'); finita(g); g.wait_for_selector('.cd .fatto'); n = g.evaluate("async k => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).filter(l => __k(l) === k).length", k); q = g.evaluate("k => ArchivioQuiz.quizTutti().filter(r => !r.deleted && r.pianoId + '|' + r.uid === k).flatMap(r => r.domande.map(d => d.id))", k); ok(n == 1 and len(q) == len(set(q)) == 9 and g.evaluate(ANELLO) == [27, 27], 'M4 domande arrivate da altrove mentre era tolto: un lavoro solo, 3 + 6 domande, tutte nel conto', [n, q, g.evaluate(ANELLO)]); g.context.close()

def m5(b):
    g, ids = nuova(b, 3, 400); parte(g, ids, 3); q0 = g.evaluate(CODA); g.get_by_role('button', name='Ferma tutto').click(); attesa(lambda: g.get_by_text('Poi la coda si ferma.').wait_for(timeout=3000)); ok('Finisco le domande iniziate' in txt(g), 'M5 «Ferma tutto»: prima finisce le domande iniziate', txt(g))
    ok(attesa(lambda: g.get_by_text('Coda in pausa').wait_for(timeout=15000)) and 'prossimo' not in txt(g).lower() and 'Adesso' not in txt(g), 'M5 ferma: nessuno genera e nessuno è il prossimo', txt(g)); foto(g, 'motore-ferma'); n = g.evaluate('() => __chiamate'); ok(attesa(lambda: attendi_async(g, FERMO)) and g.evaluate(CODA) == [] and g.evaluate('() => __chiamate') == n and set(g.evaluate(STATI).values()) <= {'in_pausa', 'completato'}, 'M5 ferma davvero: il turno è libero, nessun lavoro può partire, nessuna chiamata in più', g.evaluate(STATI))
    x = ids[1] + '|U3'; menu(g, x, 'Riprendi'); attesa(lambda: stato(g, x, 'completato', 20000)); s = g.evaluate(STATI); ok(s[x] == 'completato' and sum(v == 'in_pausa' for v in s.values()) >= 4, 'M5 «Riprendi» su uno solo: gli altri restano fermi', s)
    g.evaluate('() => { __partiti.length = 0; }'); g.get_by_role('button', name='Riprendi tutto').click(); finita(g); o = list(dict.fromkeys(g.evaluate('() => __partiti'))); w = [k for k in q0 if k in o and k != x]; ok([k for k in o if k in w] == w and len(w) >= 4 and sane(g, 6)[0], 'M5 «Riprendi tutto»: nell’ordine di prima', [o, w]); ok(not g.evaluate('() => __falsi'), 'M5 nessun ordine falso', g.evaluate('() => __falsi')); g.context.close()

def m6(b):
    g, ids = nuova(b, 2, 250, MATERIE); g.evaluate("() => { __rotti.add('pdf-eco'); }"); parte_ = ids[1]; g.evaluate(APRI, tutti(ids, 2)); g.locator('.cd-manca').wait_for(); t = g.inner_text('.cd-manca p'); ok(t == 'Il libro di Economics non si scarica. Il resto va avanti. File non trovato.', 'M6 una frase sola: quale libro, il resto, perché', t); foto(g, 'motore-libro')
    attesa(lambda: attendi_async(g, "async () => { const L = await CodaQuiz.lista(CodaQuiz.accountAttuale()); return L.length === 4 && L.every(l => l.stato === 'completato'); }", None, 40000)); ok(attesa(lambda: g.get_by_text('Fatto, con 2 argomenti da guardare').wait_for()), 'M6 gli altri due piani finiscono, e dice che due sono da guardare')
    g.evaluate("() => { __rotti.clear(); __letti.length = 0; const x = document.querySelector('.cd-manca .btn'); x.click(); x.click(); }"); attesa(lambda: attendi_async(g, "async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).length === 6")); finita(g); ok(len(g.evaluate(LAVORI)) == 6 and g.evaluate('() => __letti') == ['pdf-eco'] and g.locator('.cd-manca').count() == 0 and sane(g, 6)[0], 'M6 «Riprova» toccato due volte: il libro si legge una volta, un lavoro per argomento', g.evaluate('() => __letti')); g.context.close()
    # le domande arrivano da un altro dispositivo: niente più «Riprova»
    g, ids = nuova(b, 1, 250); g.evaluate("() => { __rotti.add('pdf-eco'); }"); g.evaluate(APRI, tutti(ids, 1)); g.locator('.cd-manca').wait_for(); g.evaluate("""async p => { await ArchivioQuiz.pronto(); await Stato.salva({ id: 'qc-altrove', type: 'qcreato', updatedAt: 0, titolo: 'Economics 1', materia: 'Economics', creato: new Date().toISOString(), pianoId: p, uid: 'U1', codaId: 'cq-altrove', domande: Array.from({ length: 6 }, (_, i) => ({ id: 'alt-' + i, sk: 'qc-altrove', t: 'fill', lv: 'Completamento', q: 'a' + i, a: ['1'], show: '1', e: 'b' })) }, true); }""", ids[1])
    finita(g); attesa(lambda: g.wait_for_selector('.cd .fatto', timeout=8000)); ok(g.locator('.cd-manca').count() == 0 and '12 domande pronte su 2 argomenti' in txt(g), 'M6 arrivate da un altro dispositivo: niente da riprovare', txt(g)); g.context.close()

def m7(b):
    g, ids = nuova(b, 4, 400); parte_ = tutti(ids[:1], 3); g.evaluate(APRI, parte_); g.wait_for_function('() => __chiamate > 0'); attesa(lambda: attendi_async(g, "async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).length === 3")); g.get_by_role('button', name='Aggiungi argomenti').click(); g.wait_for_selector('[data-giornata]')
    R = "() => Object.fromEntries([...document.querySelectorAll('[data-giornata] input[data-uid]')].map(x => [x.dataset.p + '|' + x.dataset.uid, [x.checked, x.disabled, x.closest('label').querySelector('[data-quante]').textContent]]))"
    r = g.evaluate(R); B = ids[0]; ok(all(r[B + '|U%d' % i][:2] == [True, True] and r[B + '|U%d' % i][2] in ('già in coda', 'già pronto') for i in (1, 2, 3)) and all(v == [False, False, 'da preparare'] for k, v in r.items() if k not in [B + '|U%d' % i for i in (1, 2, 3)]), 'M7 chi è in coda è segnato e bloccato, gli altri liberi e non scelti', r)
    ok('Aggiungi argomenti' in g.locator('.foglio-testa').last.inner_text() and g.locator('.gg-va .btn').inner_text() == 'Aggiungi' and g.locator('.gg-va .btn').is_disabled(), 'M7 titolo e tasto dicono che si aggiunge')
    capi = g.evaluate("() => [...document.querySelectorAll('[data-giornata] input[data-tutto]')].map(c => [c.checked, c.disabled])"); mat = g.evaluate("() => [...document.querySelectorAll('[data-giornata] input[data-materia]')].map(c => [c.checked, c.disabled])"); ok(not any(c[0] and not c[1] for c in capi + mat) and [True, True] in mat and [False, False] in mat, 'M7 la casella di una materia tutta in coda è piena e bloccata, le altre libere e vuote', [capi, mat]); foto(g, 'motore-aggiungi')
    g.evaluate("([a, b]) => { for (const [p, u] of [[a, 'U4'], [b, 'U1'], [b, 'U2']]) { const x = document.querySelector(`input[data-p='${p}'][data-uid='${u}']`); x.click(); } }", ids); t = g.inner_text('.gg-riep'); ok(t.startswith('3 argomenti'), 'M7 il conto non comprende chi c’è già', t); g.locator('.gg-va .btn').click(); g.wait_for_selector('[data-giornata]', state='detached')
    attesa(lambda: attendi_async(g, "async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).length === 6")); q = g.evaluate(CODA); L = sorted(g.evaluate(LAVORI), key=lambda l: l['t']); ok([(l['p'], l['u']) for l in L][:3] == [(B, 'U1'), (B, 'U2'), (B, 'U3')] and len(L) == 6, 'M7 entrano in fondo, nessun doppione', [(l['p'][-1], l['u']) for l in L]); ok(g.locator('dialog[open]').count() == 1 and g.locator('.cd .cr-r').count() == 6, 'M7 si torna alla stessa coda, con sei argomenti', txt(g)); finita(g); g.wait_for_selector('.cd .fatto')
    ok(sane(g, 6)[0] and not g.evaluate('() => __falsi') and len(g.evaluate(QUIZ2)) == 6, 'M7 finiscono tutti', [sane(g, 6), g.evaluate('() => __falsi')]); g.context.close()

def m8(b):
    g, ids = nuova(b, 4, 250); g.evaluate(APRI, tutti(ids, 4)); g.wait_for_function('() => __chiamate > 0'); g.locator('.foglio-testa button').first.click(); g.wait_for_function("() => !document.querySelector('[data-coda-aperta]')"); attesa(lambda: attendi_async(g, "async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).filter(l => l.stato === 'completato').length >= 2", None, 40000))
    pil = g.locator('.audio-pillola', has_text='Coda in corso'); ok(attesa(lambda: pil.wait_for(timeout=5000)), 'M8 foglio chiuso alla prima chiamata: la coda va avanti e la pillola lo dice'); pil.click(); g.wait_for_selector('.cd [data-riga]'); ok(attesa(lambda: g.wait_for_function("() => document.querySelectorAll('.cd .cr-r').length === 8", timeout=6000)), 'M8 dalla pillola si rivede tutta la coda', txt(g)); g.locator('.foglio-testa button').first.click(); finita(g)
    attesa(lambda: g.wait_for_function("() => ArchivioQuiz.quizTutti().filter(r => /^ai-n121/.test(r.pianoId) && r.domande.length).length === 8")); ok(sane(g, 8)[0], 'M8 finiscono tutti e otto', sane(g, 8)); g.context.close()
    # app riaperta: non si sa quali argomenti, si vede tutta la coda
    g, ids = nuova(b, 2, 0); g.evaluate("() => { const f = IA.chiedi; IA.chiedi = async (...a) => { __chiamate++; await new Promise(z => { window.__molla = z; }); return f(...a); }; }"); parte(g, ids, 2); g.evaluate("() => { document.querySelectorAll('.foglio-sfondo').forEach(x => x.remove()); CodaQuizUI.apri({ riapri: true }); }"); g.wait_for_selector('.cd [data-riga]'); ok(g.locator('.cd .cr-r').count() == 4 and 'Genera nella coda' not in g.inner_text('dialog[open]'), 'M8 riaperta senza sapere quali: tutta la coda', txt(g)); g.context.close()

def m9(b):
    g, ids = nuova(b, 2, 100); g.evaluate("() => { const f = IA.chiedi; window.__limite = true; IA.chiedi = async (...a) => { if (__limite) { __chiamate++; throw Object.assign(new Error('Limite del provider raggiunto (429)'), { riprovaIl: Date.now() + 36e5 }); } return f(...a); }; }"); parte(g, ids, 2)
    ok(attesa(lambda: g.get_by_text(re.compile('^Riprendo da solo alle \\d\\d:\\d\\d$')).wait_for(timeout=20000)) and 'Adesso' not in txt(g) and 'prossimo' not in txt(g).lower(), 'M9 al limite dell’AI: dice quando riprende, nessuno genera, nessuno è il prossimo', txt(g)); foto(g, 'motore-limite'); n = g.evaluate('() => __chiamate')
    menu(g, ids[1] + '|U2', 'Fai prima'); attendi_async(g, "async k => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).find(l => __k(l) === k).prioritaIl > 0", ids[1] + '|U2'); ok(g.evaluate('() => __chiamate') == n and 'prossimo' not in txt(g).lower(), 'M9 riordinare al limite non fa partire chiamate', txt(g)); g.context.close()
    g, ids = nuova(b, 2, 100); g.evaluate("() => IA.impostaChiave('groq', '')"); g.evaluate(APRI, tutti(ids, 2)); attesa(lambda: attendi_async(g, "async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).some(l => l.ultimoErrore)")); attesa(lambda: g.get_by_text('Serve una chiave AI: la guida è qui sopra.').wait_for(timeout=8000)); t = txt(g)
    ok('Serve una chiave AI: la guida è qui sopra.' in t and 'si ricarica' not in t and 'prossimo' not in t.lower() and g.locator('[data-guida-chiavi]').is_visible(), 'M9 senza nessuna chiave: dice quello, non che l’AI si ricarica', t); foto(g, 'motore-senza-chiave'); g.context.close()
    g, ids = nuova(b, 2, 100); g.evaluate("() => { const f = IA.chiedi; IA.chiedi = async (...a) => { __chiamate++; throw new Error('Failed to fetch'); }; Object.defineProperty(navigator, 'onLine', { get: () => false, configurable: true }); }"); parte(g, ids, 2)
    ok(attesa(lambda: g.get_by_text(re.compile('^Manca la connessione\\. Riprovo da solo alle')).wait_for(timeout=20000)) and 'prossimo' not in txt(g).lower() and 'Adesso' not in txt(g), 'M9 senza rete: dice perché è fermo e quando riprova', txt(g)); g.context.close()

def m10(b):
    """Cerca, tocco prolungato su una domanda «In coda»: «Apri la coda dei quiz» porta alla coda nuova col layout nuovo, al foglio di prima col vecchio."""
    for rami in ('1', '0'):
        g, ids = nuova(b, 2, 0); g.evaluate("() => { const f = IA.chiedi; let n = 0; IA.chiedi = async (m, fase, o) => { if (__ferme) await new Promise(() => {}); return f(m, fase, o); }; window.__ferme = false; const s = CodaQuiz.salvaCervello; CodaQuiz.salvaCervello = async (...a) => { const r = await s(...a); __ferme = true; return r; }; }"); g.evaluate(APRI.replace("'1'", "'3'"), tutti(ids, 2))
        ok(attesa(lambda: attendi_async(g, "async () => { const l = (await CodaQuiz.lista(CodaQuiz.accountAttuale())).find(l => l.risultati.length && !l.innestoId); window.__q = l && l.risultati[0].domanda; return !!l; }")), 'M10 un argomento a metà, con domande non ancora nel quiz')
        g.evaluate("r => { localStorage.setItem('imc-rami', r); document.querySelectorAll('.foglio-sfondo').forEach(x => x.remove()); vai('cerca'); }", rami); g.locator('input.rapido').fill(g.evaluate('() => __q')); r = g.locator('[data-cerca-domande] .voce-lista', has_text='In coda').first; r.wait_for(); r.click(button='right'); g.wait_for_function('() => performance.now() - lungoAppena > 500'); g.locator('.lungo-voce', has_text='Apri la coda dei quiz').click(); g.wait_for_selector('.foglio-testa')
        if rami == '1': ok(attesa(lambda: g.wait_for_function("() => document.querySelectorAll('.cd [data-riga]').length === 4", timeout=8000)) and 'Coda dei quiz' in g.inner_text('.foglio-testa'), 'M10 layout nuovo: dalla ricerca si apre la coda nuova, con tutti gli argomenti', g.inner_text('.foglio-testa'))
        else: ok('Genera quiz in app' in g.inner_text('.foglio-testa') and not g.locator('.cd').count(), 'M10 layout vecchio: il foglio di prima', g.inner_text('.foglio-testa'))
        g.context.close()

# il quiz dell'argomento si salva piano: le domande sono già nel lavoro, il passo del motore non è ancora finito
CODA_DEL_PASSO = """k => { window.__dentro = 0; const v = CodaQuizQualita.innestaUnita; CodaQuizQualita.innestaUnita = async (l, ...a) => { if (!__dentro && __k(l) === k && (l.checkpoint || []).length && /^(annullato|in_pausa)$/.test(l.stato)) { __dentro = 1; await new Promise(z => { window.__apri = z; }); } return v(l, ...a); }; }"""
def m11(b):
    TANTE = APRI.replace("'1'", "'3'"); base = 0   # più di un gruppo per argomento: dopo il primo ne mancano ancora
    for gesto in ('niente', '«Annulla»', '«Riprendi»', 'scelto di nuovo', '«Annulla» e foglio chiuso'):
        g, ids = nuova(b, 1, 150); k = ids[0] + '|U1'; g.evaluate(CODA_DEL_PASSO, k); g.evaluate(TANTE, tutti(ids, 1)); g.wait_for_function('() => __chiamate > 0')
        if gesto != 'niente':
            menu(g, k, 'Metti in pausa' if 'Riprendi' in gesto else 'Togli dalla coda'); g.wait_for_function('() => __dentro'); meta = g.evaluate("async k => { const l = (await CodaQuiz.lista(CodaQuiz.accountAttuale())).find(l => __k(l) === k); return 0 < l.risultati.length && l.risultati.length < l.specifica.quantita; }", k); ok(meta, 'M11 %s: le domande del gruppo sono salvate e ne mancano altre' % gesto)
            if 'Annulla' in gesto: g.locator('.avviso', has_text='tolto dalla coda').last.get_by_role('button', name='Annulla').click()
            elif 'Riprendi' in gesto: menu(g, k, 'Riprendi')
            else: g.evaluate(TANTE, tutti(ids, 1))
            attendi_async(g, "async k => !/annullato|in_pausa/.test((await CodaQuiz.lista(CodaQuiz.accountAttuale())).find(l => __k(l) === k).stato)", k)
            if 'chiuso' in gesto: g.locator('.foglio-testa button').first.click(); g.wait_for_function("() => !document.querySelector('[data-coda-aperta]')")
            g.evaluate('() => __apri()')
        fine = attesa(lambda: attendi_async(g, "async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).every(l => l.stato === 'completato')", None, 12000)); attesa(lambda: attendi_async(g, FERMO)); n = g.evaluate('() => __chiamate'); base = base or n; q = g.evaluate(QUIZ2)
        ok(fine and sane(g, 2)[0] and n == base and len(q) == 2 and all(x['n'] == len(set(x['ids'])) == 8 for x in q), 'M11 %s fra domande salvate e fine del passo: finisce, 8 domande diverse nel quiz, %d chiamate come senza toccare niente' % (gesto, base), [g.evaluate(STATI), n, sane(g, 2), [x['n'] for x in q]])
        if 'chiuso' not in gesto: ok(attesa(lambda: g.wait_for_selector('.cd .fatto', timeout=5000)) and g.evaluate(ANELLO) == [16, 16], 'M11 %s: e la schermata lo dice' % gesto, txt(g))
        g.context.close()

if __name__ == '__main__':
  solo = sys.argv[1:] or ['m1', 'm2', 'm3', 'm4', 'm5', 'm6', 'm7', 'm8', 'm9', 'm10', 'm11']
  with sync_playwright() as p:
    b = p.chromium.launch()
    for n in solo:
        try: globals()[n](b)
        except Exception as e: ok(False, n + ' interrotta', str(e)[:600])
    b.close()
  print('TUTTO OK · N122 coda_motore' if not err else 'FALLITI %d: %s' % (len(err), err)); raise SystemExit(1 if err else 0)
