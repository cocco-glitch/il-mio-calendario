"""Guasti che nessun altro test dei quiz vedeva (5.12, 25/12/2026): trovati rompendo apposta una riga alla volta e guardando quale test diventa rosso. A 360 px, con i pulsanti dell'app, da «I miei quiz».
Domande scritte qui, niente AI né rete. Uso: python3 test/quiz_blindato.py [lettere dei gruppi]"""
import json, os, re, sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url
srv, BASE = servi(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); URL = ruolo_url(BASE + 'index.html', 'owner'); err, GR = [], (sys.argv[1] if len(sys.argv) > 1 else 'SACVMTREIPONKLXDUFHZWGQ')
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → ' + str(d)[:300]))
    if not c: err.append(m)
ULT = "Stato.tutti('quizsessione').sort((a, b) => b.updatedAt - a.updatedAt)[0]"
STQ = "() => Stato.tutti('statq').filter(x => !x.deleted).map(x => [x.id, x.n, x.ok, x.neuro ? x.neuro.ultimoCaso || 'ripasso' : null, !!x.auto]).sort()"
def dom(i, t, **k): return {'id': i, 'sk': 'qc-p', 't': t, 'lv': 'Applicativo', 'q': 'Domanda %s?' % i, 'show': '', 'e': 'perché', **k}
def mc(i): return dom(i, 'mcq', o=['giusta', 'bi', 'ci', 'di'], ew=['no', 'no', 'no'])
with sync_playwright() as p:
    b = p.chromium.launch()
    def apri(g, attendi='.qz-domanda'): g.locator('.tabbar button', has_text='Studio').click(); g.click('button[aria-label="Altro in Studio"]'); g.get_by_role('menuitem', name='I miei quiz').click(); g.locator('.qc-riga .voce-lista').click(); g.wait_for_selector(attendi)
    def quiz(modo, domande):
        for v in b.contexts: v.close()
        c = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block', reduced_motion='reduce'); chiudi_rete(c, forza=True); c.add_init_script("localStorage.setItem('imc-quiz-modo', '%s'); { const n = Date.now; window.__p = 0; Date.now = () => n() + __p; }" % modo)
        g = c.new_page(); g.set_default_timeout(8000); g.on('pageerror', lambda e: ok(False, 'errore di pagina', e)); g.goto(URL); g.wait_for_selector('.tabbar')
        g.evaluate("async d => { await Stato.salva({ id: 'qc-p', type: 'qcreato', updatedAt: 0, titolo: 'Quiz di prova', materia: 'Storia', argomento: 'x', cosa: 'mcq', fonti: [], creato: '2026-12-20', modelli: [], scartate: 0, domande: d }, true); await ArchivioQuiz.migra(); await Stato.scritto(); }", domande)
        apri(g); return g
    def certo(g, k=3): g.click('[data-cert="%d"]' % k)
    def verdetto(g): g.wait_for_selector('.qz-verdetto'); return g.evaluate("() => " + ULT + ".stato.P[" + ULT + ".stato.cur].ok")

    def riavvia(g, attendi='.qz-domanda'):   # app chiusa e riaperta, poi «Riprendi quiz»
        g.evaluate("() => Stato.scritto()"); g.reload(); g.wait_for_selector('.tabbar'); g.locator('.tabbar button', has_text='Oggi').click(); g.locator('.adesso-quiz', has_text='Riprendi quiz').click(); g.wait_for_selector(attendi)
    def va(g, i):   # alla domanda `i`, con «Indietro» e «Avanti»
        for _ in range(9):
            d = g.evaluate("i => { const s = " + ULT + ".stato; return s.P.findIndex(x => x.d.id === i) - s.cur; }", i)
            if not d: return
            t = g.inner_text('.qz-domanda'); g.click('[data-az=%s]' % ('avanti' if d > 0 else 'prec')); g.wait_for_function("t => document.querySelector('.qz-domanda')?.innerText !== t", arg=t)
    def avviso(g, t): return g.wait_for_function("t => [...document.querySelectorAll('#avvisi .avviso')].some(x => x.textContent.includes(t))", arg=t)
    def consegna(g):   # dall'ultima domanda, anche con domande vuote
        va(g, g.evaluate("() => " + ULT + ".stato.P.at(-1).d.id")); g.click('[data-az=avanti]')

    if 'S' in GR:   # sequenza: tutti gli elementi giusti, ma nell'ordine sbagliato
        FASI = ['Profase', 'Metafase', 'Anafase', 'Telofase']
        for ordine, giusto in ((FASI, True), ([FASI[1], FASI[0], *FASI[2:]], False), ([*FASI[:2], FASI[3], FASI[2]], False)):
            g = quiz('neuro', [dom('s1', 'sequenza', sequenzaOk=FASI)]); certo(g)
            for x in ordine: g.locator('[data-seq]', has_text=x).click()
            r = verdetto(g); s = g.evaluate(STQ); ok(r is giusto and s[0][1:3] == [1, int(giusto)] and g.locator('.qz-seq li.ko').count() == (0 if giusto else 2), 'S ordine %s: %s, nel voto e nelle statistiche' % (' '.join(x[:3] for x in ordine), 'giusta' if giusto else 'sbagliata'), [r, s])
    if 'A' in GR:   # risposta aperta: la proposta e il voto dato
        PUNTI = ['La Rivoluzione francese comincia nel 1789', 'Il Terzo Stato rappresenta la maggioranza della popolazione', 'La monarchia era indebitata']
        def aperta(testo):
            g = quiz('neuro', [dom('a1', 'risposta_aperta_rubrica', rubricaPunti=PUNTI, show='. '.join(PUNTI))]); certo(g); g.fill('#qz-ans', testo); g.click('.qz-fill button[type=submit]'); g.wait_for_selector('[data-voto]'); return g
        for n, prop in ((0, 'sbagliata'), (1, 'sbagliata'), (2, 'giusta'), (3, 'giusta')):
            g = aperta('. '.join(PUNTI[:n]) or 'Non ricordo'); t = g.inner_text('.qz-voto'); ok('Coperti %d/3' % n in t and 'proposta: ' + prop in t, 'A %d punti su 3: proposta «%s»' % (n, prop), t[:90])
        for n, voto, auto in ((1, 1, True), (3, 0, True), (3, 1, False), (0, 0, False)):   # «auto»: chi studia ha deciso diverso dalla proposta
            g = aperta('. '.join(PUNTI[:n]) or 'Non ricordo'); g.click('[data-voto="%d"]' % voto); r = verdetto(g); s = g.evaluate(STQ)
            ok(r is bool(voto) and s[0][1:3] == [1, voto] and s[0][4] is auto, 'A proposta «%s», voto «%s»: vale il voto%s' % ('giusta' if n > 1 else 'sbagliata', 'giusta' if voto else 'sbagliata', ', segnato come diverso' if auto else ''), [r, s])
            t = g.inner_text('.qz-perche', timeout=8000); ok('Punti chiave: %d su 3' % n in t and all((x in t) == (k >= n) for k, x in enumerate(PUNTI)) and ('Voto deciso da te' in t) is auto, 'A %d su 3: dice quali punti mancano%s' % (n, ' e che il voto l’hai deciso tu' if auto else ''), t)
    if 'C' in GR:   # la certezza vale solo in Allenamento
        cambia = lambda g: g.evaluate("() => document.querySelector('[data-az=modo]').click()")
        g = quiz('neuro', [mc('c1')]); certo(g); cambia(g); g.wait_for_function("() => !document.querySelector('.qz-cert')")
        g.locator('.qz-opz-b', has_text='bi').click(); g.click('[data-az=avanti]'); g.wait_for_selector('.qz-punti'); s = g.evaluate(STQ); ok(s == [['sq-c1', 1, 0, None, False]] and g.locator('.qz-neuro.ko').count() == 0, 'C detta in Allenamento, poi Esame: non conta (nessuna «illusione di competenza»)', s)
        g = quiz('esame', [mc('c1')]); cambia(g); g.wait_for_selector('.qz-cert'); g.locator('.qz-opz-b', has_text='bi').click(); avviso(g, 'Prima dimmi quanto sei sicuro'); r = g.evaluate(STQ); certo(g); g.locator('.qz-opz-b', has_text='bi').click(); verdetto(g); s = g.evaluate(STQ)
        ok(r == [] and s == [['sq-c1', 1, 0, 'illusione_competenza', False]], 'C da Esame ad Allenamento prima di rispondere: la certezza si chiede e conta', [r, s])
        g = quiz('neuro', [mc('c1'), mc('c2')]); certo(g); g.locator('.qz-opz-b', has_text='bi').click(); verdetto(g); g.click('[data-az=avanti]'); cambia(g); avviso(g, 'La modalità'); r = g.evaluate("() => { const x = " + ULT + ".stato.P[0]; return [x.cert, x.caso]; }"); s = g.evaluate(STQ)
        ok(r == [3, 'illusione_competenza'] and s[0][3] == 'illusione_competenza', 'C già risposta con certezza: cambiare modalità dopo non la tocca', [r, s])
    fill = lambda i: dom(i, 'fill', q='La capitale d’Italia è ……', a=['Roma'], show='Roma', ew=[])
    if 'V' in GR:   # «Verifica» a vuoto: si chiede di scrivere, non è un errore
        for vuoto in ('', '   '):
            g = quiz('neuro', [fill('f1')]); certo(g); g.fill('#qz-ans', vuoto); g.click('.qz-fill button[type=submit]'); avviso(g, 'Scrivi una risposta.'); r = [g.locator('.qz-verdetto').count(), g.evaluate(STQ)]
            g.fill('#qz-ans', 'roma'); g.click('.qz-fill button[type=submit]'); ok(r == [0, []] and verdetto(g) is True and g.evaluate(STQ)[0][1:3] == [1, 1], 'V risposta %s: non conta, poi si risponde' % ('vuota' if not vuoto else 'di soli spazi'), r)
        g.click('[data-az=modifica]'); g.wait_for_selector('.foglio input[placeholder^="Risposte"]'); g.fill('.foglio input[placeholder^="Risposte"]', ' | '); g.locator('.foglio-testa .btn-testo.forte').click(); avviso(g, 'Scrivi almeno una risposta accettata.'); r = g.evaluate("() => Stato.tutti('modq').length"); ok(r == 0, 'V completamento senza risposte accettate: non si salva', r)
    if 'M' in GR:   # la modalità si cambia solo a quiz non cominciato
        g = quiz('neuro', [mc('m1'), mc('m2')]); certo(g); g.locator('.qz-opz-b', has_text='giusta').click(); verdetto(g); g.click('[data-az=avanti]'); g.evaluate("() => document.querySelector('[data-az=modo]').click()"); avviso(g, 'La modalità')
        r = g.evaluate("() => [" + ULT + ".stato.mq, !!document.querySelector('.qz-cert')]"); ok(r == ['neuro', True], 'M dopo la prima risposta la modalità non cambia', r)
    if 'T' in GR:   # Esame: testo scritto e poi cancellato = domanda senza risposta
        g = quiz('esame', [fill('t1'), mc('t2')]); va(g, 't1'); g.fill('#qz-ans', 'Roma'); g.fill('#qz-ans', ''); va(g, 't2'); g.locator('.qz-opz-b', has_text='giusta').click(); consegna(g); g.get_by_role('button', name='Vedi il risultato').last.click(); g.wait_for_selector('.qz-punti')
        s = [x[:3] for x in g.evaluate(STQ)]; ok(g.inner_text('.qz-punti').replace(' ', '') == '1/2' and s == [['sq-t2', 1, 1]] and '1 omesse' in g.inner_text('.qz-esito-esame'), 'T testo cancellato: omessa, non la risposta di prima', [s, g.inner_text('.qz-esito-esame')[:200]])
    if 'R' in GR:   # app chiusa subito dopo la risposta: la risposta c'è e non si può ridare (sarebbe contata due volte)
        g = quiz('neuro', [mc('r1'), mc('r2')]); i = g.evaluate("() => " + ULT + ".stato.P[0].d.id"); certo(g); r = g.evaluate("() => { [...document.querySelectorAll('.qz-opz-b')].find(x => x.textContent.includes('bi')).click(); const s = Stato.tutti('quizsessione')[0].stato; return [s.P[0].ok, Stato.tutti('statq').length]; }"); ok(r == [False, 1], 'R nello stesso istante del tocco risposta e statistica sono insieme nei dati', r); g.wait_for_selector('.qz-verdetto')
        # subito, senza chiudere la pagina con garbo: se il sistema uccide l'app nessun salvataggio d'uscita parte
        r = g.evaluate("async i => { await Stato.scritto(); const d = await DB.apri(), s = d.filter(x => x.type === 'quizsessione')[0]; return [s.stato.P[0].ok, d.find(x => x.id === 'sq-' + i)?.n]; }", i); ok(r == [False, 1], 'R appena data è già sul disco, insieme alla statistica', r)
        for k in 'abcd': g.keyboard.press(k)
        ok([x[:3] for x in g.evaluate(STQ)] == [['sq-' + i, 1, 0]], 'R i tasti A–D dopo la risposta non rispondono di nuovo', g.evaluate(STQ)); riavvia(g)
        r = [g.locator('.qz-opz-b:not([disabled])').count(), g.evaluate("() => " + ULT + ".stato.P[0].ok"), [x[:3] for x in g.evaluate(STQ)]]; ok(r == [0, False, [['sq-' + i, 1, 0]]], 'R risposta data, app chiusa subito: alla ripresa c’è, non si ridà, contata una volta', r)
    if 'E' in GR:   # Esame consegnato con una risposta aperta da votare: le altre sono già corrette
        P1 = 'La monarchia era indebitata'; g = quiz('esame', [mc('e1'), fill('e2'), dom('e3', 'risposta_aperta_rubrica', rubricaPunti=[P1], show=P1)])
        va(g, 'e1'); g.locator('.qz-opz-b', has_text='bi').click(); va(g, 'e2'); g.fill('#qz-ans', 'Milano'); va(g, 'e3'); g.fill('#qz-ans', P1); consegna(g); g.wait_for_selector('[data-voto]')
        for q in ('subito', 'app chiusa e ripresa'):
            if q != 'subito': riavvia(g)
            va(g, 'e2'); e = g.locator('[data-az=eragiusta]').count(); va(g, 'e1'); r = [g.locator('.qz-opz-b:not([disabled])').count(), e]; ok(r == [0, 0], 'E consegnato, %s: le risposte non si cambiano più e «Era giusta» non c’è' % q, r); va(g, 'e3')
        g.click('[data-voto="1"]'); g.wait_for_selector('.qz-punti'); s = [x[:3] for x in g.evaluate(STQ)]; ok(g.inner_text('.qz-punti').replace(' ', '') == '1/3' and s == [['sq-e1', 1, 0], ['sq-e2', 1, 0], ['sq-e3', 1, 1]], 'E votata l’aperta: 1/3, ogni domanda contata una volta', s)
    if 'I' in GR:   # quiz ripreso, finito, «Rifai solo gli errori»: ci sono proprio le domande sbagliate
        g = quiz('neuro', [mc('i1'), mc('i2'), mc('i3')]); va(g, 'i2'); certo(g); g.locator('.qz-opz-b', has_text='bi').click(); verdetto(g); riavvia(g)
        for q in ('i1', 'i3'): va(g, q); certo(g); g.locator('.qz-opz-b', has_text='giusta').click(); verdetto(g)
        consegna(g); g.wait_for_selector('.qz-punti'); g.click('[data-az=errori]'); g.wait_for_selector('.qz-domanda'); r = g.evaluate("() => " + ULT + ".stato.P.map(x => x.d.id)"); ok(r == ['i2'], 'I dopo una ripresa «Rifai solo gli errori» ripropone la sbagliata', r)
    if 'P' in GR:   # quale quiz si riprende: mai uno finito, di un altro modo o di un altro account
        g = quiz('neuro', [mc('p1')]); certo(g); g.locator('.qz-opz-b', has_text='bi').click(); verdetto(g); consegna(g); g.wait_for_selector('.qz-punti'); g.evaluate('() => Stato.scritto()'); g.reload(); g.wait_for_selector('.tabbar'); apri(g, '.qz-domanda, .qz-punti'); r = [g.locator('.qz-punti').count(), g.locator('.qz-opz-b:not([disabled])').count()]; ok(r == [0, 4], 'P quiz finito e riaperto: si ricomincia, non si vede il risultato di prima', r)
        g = quiz('neuro', [mc('p1')]); certo(g); g.locator('.qz-opz-b', has_text='bi').click(); verdetto(g); g.evaluate('() => Stato.scritto()')
        r = g.evaluate("() => { const r = " + ULT + ", ids = ['p1'], t = m => SessioneQuiz.aperta(r.scheda.id, r.micro, m, ids)?.id === r.id; return [t(undefined), t('esame')]; }"); ok(r == [True, False], 'P iniziato in un modo, aperto in Esame: non lo riprende', r)
        r = g.evaluate("async () => { const r = JSON.parse(JSON.stringify(" + ULT + ")), id = r.id; await Stato.salva({ ...r, acc: 'altro@example.com' }); const a = [!!SessioneQuiz.leggi(id), !!SessioneQuiz.aperta(r.scheda.id, r.micro, undefined, ['p1'])]; await Stato.salva({ ...r, acc: '' }); return [...a, !!SessioneQuiz.leggi(id)]; }"); ok(r == [False, False, True], 'P quiz lasciato a metà da un altro account: non si riprende', r)
    if 'O' in GR:   # il tempo di una domanda è la somma delle volte che la si guarda, senza quello passato sulle altre
        g = quiz('neuro', [mc('o1'), mc('o2')]); passa = lambda s: g.evaluate('s => { __p += s * 1000; }', s); va(g, 'o1'); passa(40); va(g, 'o2'); passa(300); va(g, 'o1'); passa(20); certo(g); g.locator('.qz-opz-b', has_text='bi').click(); verdetto(g)
        r = g.evaluate("() => " + ULT + ".stato.P.find(x => x.d.id === 'o1').ms / 1000"); ok(60 <= r < 90, 'O 40 s, poi 5 minuti su un’altra domanda, poi 20 s: contano 60 s', r)
    if 'N' in GR:   # «Annulla» sul risultato: tornano com'erano le risposte, l'esito e la scheda
        TUTTO = "() => [Stato.tutti('statq').filter(x => !x.deleted && x.n - (x.xn || 0) > 0).map(x => [x.id, x.n, x.ok]), Stato.tutti('quizesito').filter(x => !x.deleted).length, Studio.prog('qc-p')?.punteggio ?? null]"
        g = quiz('neuro', [mc('n1'), mc('n2')]); prima = g.evaluate(TUTTO)
        for t in ('bi', 'giusta'): certo(g); g.locator('.qz-opz-b', has_text=t).click(); verdetto(g); g.click('[data-az=avanti]')
        g.wait_for_selector('.qz-punti'); fatto = g.evaluate(TUTTO); g.locator('#avvisi .avviso button.avviso-azione', has_text='Annulla').last.click(); avviso(g, 'Annullato'); dopo = g.evaluate(TUTTO)
        ok(len(fatto[0]) == 2 and fatto[1] and fatto[2] == 50 and dopo == prima, 'N risultato annullato: niente risposte contate, esito e punteggio tolti', [prima, fatto, dopo])
    SPIA = "() => { window.__p2 = []; PianiAI.dopoQuiz = (sk, c) => { __p2.push(c); return () => __p2.push('tolto ' + c); }; }"
    CARTE = "() => Stato.tutti('carta').filter(x => !x.deleted && /Trappola/.test(x.f)).length"
    def sbaglia(g, t='bi'): certo(g); g.locator('.qz-opz-b', has_text=t).click(); verdetto(g)
    if 'K' in GR:   # stesso errore due volte: carta «trappola»; certo e sbagliato: il piano lo sa. Se il voto poi cambia o il risultato si annulla, spariscono tutti e due
        for come in ('annulla il risultato', 'corregge la chiave'):
            g = quiz('neuro', [mc('k1')]); sbaglia(g); una = g.evaluate(CARTE); consegna(g); g.wait_for_selector('.qz-punti'); g.click('[data-az=tutto]'); g.wait_for_selector('.qz-domanda'); g.evaluate(SPIA); sbaglia(g); due = [g.evaluate(CARTE), g.evaluate('() => __p2.slice()')]
            ok(una == 0 and due == [1, ['illusione_competenza']], 'K secondo errore uguale: una carta «trappola» e il piano avvisato', [una, due])
            if come[0] == 'a': consegna(g); g.wait_for_selector('.qz-punti'); g.locator('#avvisi .avviso button.avviso-azione', has_text='Annulla').last.click(); avviso(g, 'Annullato')
            else:
                g.click('[data-az=modifica]'); g.wait_for_selector('.ed-opz input'); g.evaluate("() => { const i = [...document.querySelectorAll('.ed-opz input')], k = i.findIndex(x => x.value === 'bi'); i[k].value = i[0].value; i[0].value = 'bi'; }"); g.locator('.foglio-testa .btn-testo.forte').click(); g.wait_for_function("() => " + ULT + ".stato.P[0].ok === true")
                s = g.evaluate(STQ); ok(s[0][3] != 'illusione_competenza' and s[0][2] == 1, 'K voto corretto: anche il ripasso della domanda si rifà, non resta «sicuro ma sbagliato»', s)
            r = [g.evaluate(CARTE), g.evaluate('() => __p2')]; ok(r == [0, ['illusione_competenza', 'tolto illusione_competenza']], 'K chi studia %s: via la carta e il ritocco al piano' % come, r)
    if 'L' in GR:   # «Rifai solo gli errori» fatti giusti: il punteggio della scheda resta quello del quiz intero
        g = quiz('neuro', [mc('l1'), mc('l2')]); sbaglia(g); g.click('[data-az=avanti]'); sbaglia(g, 'giusta'); consegna(g); g.wait_for_selector('.qz-punti'); g.click('[data-az=errori]'); g.wait_for_selector('.qz-domanda'); sbaglia(g, 'giusta'); consegna(g); g.wait_for_selector('.qz-punti')
        r = [g.inner_text('.qz-punti').replace(' ', ''), g.evaluate("() => Studio.prog('qc-p').punteggio")]; ok(r == ['1/1', 50], 'L errori rifatti giusti: 1/1, ma la scheda resta al 50%', r)
    if 'X' in GR:   # Esame con penalità: giusta +1, errata −0,5, omessa 0
        g = quiz('neuro', [mc('x0')]); g.reload(); g.wait_for_selector('.tabbar')
        g.evaluate("d => { const t = trovaScheda('C-3.1.1-1'); void QuizApp.apri(t.pk, t.m, 'prova', { ...t.s, id: 'x-esame' }, () => d, { occh: 'Esame', titolo: 'Penalità', statiche: true, modo: 'esame', verifica: true, misto: { occh: 'Esame', titolo: 'Penalità', esame: true, penalita: 0.5 } }); }", [mc('x1'), mc('x2'), mc('x3'), mc('x4')]); g.wait_for_selector('.qz-domanda')
        for q, t in (('x1', 'giusta'), ('x2', 'giusta'), ('x3', 'bi')): va(g, q); g.locator('.qz-opz-b', has_text=t).click()
        consegna(g); g.get_by_role('button', name='Vedi il risultato').last.click(); g.wait_for_selector('.qz-esito-esame'); t = g.inner_text('.qz-esito-esame'); ok('Punteggio: 1,5 di 4' in t and '2 giuste · 1 errate · 1 omesse' in t, 'X penalità 0,5: 2 giuste, 1 errata, 1 omessa = 1,5 su 4', t[:200])
    if 'D' in GR:   # lo stesso tentativo registrato due volte (pagina ridisegnata, ripresa): vale la prima
        g = quiz('neuro', [mc('d1')]); r = g.evaluate("() => { const e = (t, pct) => { Cattura.salva('qc-p', { imc: 'quiz-risultato', tentativo: t, pct, giuste: pct / 50, totale: 2, livelli: [], errori: false, sbagliate: [] }); return Studio.prog('qc-p').punteggio; }; return [e('t1', 50), e('t1', 100), e('t2', 100)]; }"); ok(r == [50, 50, 100], 'D stesso tentativo due volte: vale la prima, un tentativo nuovo conta', r)
        g = quiz('neuro', [mc('d1'), mc('d2')])   # risultato già registrato e riaperto: niente si conta di nuovo. 26/12: l'esito della seconda domanda si scrive circa 12 ms dopo il risultato a schermo: si aspetta, se no il «prima» ne aveva uno solo
        for t in ('bi', 'giusta'): certo(g); g.locator('.qz-opz-b', has_text=t).click(); verdetto(g); g.click('[data-az=avanti]')
        g.wait_for_selector('.qz-punti'); g.wait_for_function("() => Stato.tutti('quizesito').length === 2"); C = "() => [Stato.tutti('quizesito').length, Studio.prog('qc-p'), Domande.tutte().map(x => [x.id, x.volte]), Stato.tutti('statq').map(x => [x.id, x.n]).sort()]"; a = g.evaluate(C); i = g.evaluate('() => ' + ULT + '.id'); g.evaluate('() => Stato.scritto()'); g.reload(); g.wait_for_selector('.tabbar')
        g.evaluate("i => { window.__reg = 0; const v = Cattura.salva; Cattura.salva = (...a) => { __reg++; return v(...a); }; return caricaChunk('quiz-sessione.js', () => typeof SessioneQuiz !== 'undefined').then(() => SessioneQuiz.riprendi(i)); }", i); g.wait_for_selector('.qz-punti'); r = [g.evaluate(C) == a, g.evaluate('() => __reg')]; ok(r == [True, 0], 'D risultato riaperto: già registrato, non si registra di nuovo', r)
    if 'U' in GR:   # «Annulla» rimette ciò che c'era PRIMA, non lo zero: punteggio, errori aperti e memoria di una scheda già fatta
        g = quiz('neuro', [mc('u1')]); r = g.evaluate('''async () => { const sk = 'C-3.1.1-1', t = trovaScheda(sk), stato = () => [Studio.prog(sk)?.punteggio ?? null, Domande.tutte().filter(x => x.schedaId === sk).map(x => [x.q, x.volte, x.esito]).sort(), (m => m ? [m.n, m.d, m.s, m.due, m.ultimo].join() : null)(Stato.prendi('mem-sub-' + t.k))];
          const fai = (n, pct, sb) => Cattura.salva(sk, { imc: 'quiz-risultato', tentativo: n, pct, giuste: pct / 10, totale: 10, livelli: [], errori: false, sbagliate: sb.map(q => [q, 'giusta', '']) });
          const zero = stato(); fai('a', 60, ['Uno?']); const ieri = ymd(new Date(Date.now() - 5 * 864e5)); Stato.salva({ id: 'mem-sub-' + t.k, type: 'memoria', updatedAt: 0, er: 'sub:' + t.k, d: 5, s: 4, due: ymd(new Date()), ultimo: ieri, n: 3, lapsi: 0, log: [[ieri, 3]] }, true);
          const prima = stato(), via = fai('b', 90, ['Uno?', 'Due?']), dopo = stato(); via(); const poi = stato();   // la memoria la cambia il quiz stesso (Studio.segna → Memoria.registra)
          const via2 = fai('b2', 90, []); Stato.salva({ ...Stato.prendi('mem-sub-' + t.k), n: 9 }, true); via2(); return [zero, prima, dopo, poi, stato()]; }''')
        ok(r[1][0] == 60 and r[2][0] == 90 and len(r[2][1]) == 2 and r[1][2] != r[2][2] and r[3] == r[1], 'U scheda al 60%, quiz al 90% annullato: tornano 60%, errori aperti e memoria di prima', r); ok(r[4][0] == 60 and r[4][2].startswith('9,'), 'U memoria cambiata altrove prima di «Annulla»: resta com\'è, il voto torna', r[4])
        r = g.evaluate('''() => { const sk = 'C-3.1.1-2', via = Cattura.salva(sk, { imc: 'quiz-risultato', tentativo: 'c', pct: 40, giuste: 4, totale: 10, livelli: [], errori: false, sbagliate: [['Tre?', 'sì', '']] }); via(); return [Studio.prog(sk)?.punteggio ?? null, Domande.tutte().filter(x => x.schedaId === sk).length]; }'''); ok(r == [None, 0], 'U primo quiz della scheda annullato: né punteggio né errori aperti', r)
        r = g.evaluate('''() => { const sk = 'C-3.1.1-2', e = (n, pct, errori) => Cattura.salva(sk, { imc: 'quiz-risultato', tentativo: n, pct, giuste: 1, totale: 1, livelli: [], errori, sbagliate: [] }); e('d', 40, false); e('e', 100, true); return Studio.prog(sk).punteggio; }'''); ok(r == 40, 'U errori rifatti al 100%: la scheda resta al 40%', r)
    if 'F' in GR:   # quiz da rifare: solo le scadute, prima quelle «sicuro ma sbagliato», e solo quelle scelte
        g = quiz('neuro', [mc('f%d' % i) for i in range(1, 6)]); r = g.evaluate('''async () => { const g = n => ymd(piuGiorni(new Date(), n)), s = (i, due, tag) => Stato.salva({ id: 'sq-f' + i, type: 'statq', updatedAt: 0, sk: 'qc-p', n: 1, ok: 0, neuro: { due: g(due), tag } }, true);
          s(1, -5, []); s(2, -1, ['illusione_competenza']); s(3, 0, []); s(4, 1, []); s(5, 9, ['illusione_competenza']); const id = l => l.map(x => x.id.replace('sq-', '')); return [id(QuizRifare.dovute()), QuizRifare.conta(), id((await QuizRifare.domande()).domande), id((await QuizRifare.domande(10, new Set(['sq-f3']))).domande), id((await QuizRifare.domande(2)).domande)]; }''')
        ok(r == [['f2', 'f1', 'f3'], 3, ['f2', 'f1', 'f3'], ['f3'], ['f2', 'f1']], 'F da rifare: solo le scadute, «sicuro ma sbagliato» prima, poi le più vecchie; se ne scelgo una, solo quella', r)
    if 'H' in GR:   # «Nascondi domanda» in un quiz creato in app: non torna, e il quiz a metà resta dov'era
        VOCI = "() => " + ULT + ".stato.P.map(x => [x.d.id, x.ok ?? x.risposta ?? null]).sort()"
        def nascondi(g, risposta=True):
            g.click('[data-az=modifica]')
            if not risposta: g.click('[data-az=fontisi]')   # prima di rispondere avvisa e annulla la domanda
            g.wait_for_selector('.ed-opz input'); g.get_by_role('button', name='Nascondi domanda').click(); g.get_by_role('button', name='Nascondi', exact=True).click(); avviso(g, 'Domanda nascosta')
        def riapri(g, attendi='.qz-domanda'): g.evaluate("() => Stato.scritto()"); g.reload(); g.wait_for_selector('.tabbar'); apri(g, attendi)
        def risp(g, *q):
            for i in q: va(g, i); certo(g); g.locator('.qz-opz-b', has_text='bi').click(); verdetto(g)
        altrove = lambda g, i, n: g.evaluate("async ([i, n]) => { await Stato.salva({ ...(Stato.prendi('mq-' + i) || { id: 'mq-' + i, type: 'modq', updatedAt: 0, qid: i, sk: 'qc-p' }), nascosta: n }, true); await Stato.scritto(); }", [i, n])   # come arriva dalla sincronizzazione
        tre = lambda: quiz('neuro', [mc('h1'), mc('h2'), mc('h3')])
        for come in ('dopo averla risposta', 'senza averla risposta'):
            g = tre(); risp(g, 'h1', *(['h2'] if come[0] == 'd' else [])); va(g, 'h2'); nascondi(g, come[0] == 'd'); riapri(g); r = g.evaluate(VOCI); g.reload(); g.wait_for_selector('.tabbar'); g.locator('.tabbar button', has_text='Oggi').click(); g.locator('.adesso-quiz', has_text='Riprendi quiz').click(); g.wait_for_selector('.qz-domanda')
            ok(r == g.evaluate(VOCI) == [['h1', False], ['h3', None]], 'H nascosta %s: riaperto dall’elenco e da Oggi resta fuori, le altre risposte ci sono' % come, [r, g.evaluate(VOCI)])
        g.evaluate("() => Stato.salva({ id: 'sq-h2', type: 'statq', updatedAt: 0, sk: 'qc-p', n: 1, ok: 0, neuro: { due: '2026-01-01', tag: [] } }, true)"); r = g.evaluate("() => QuizRifare.dovute().map(x => x.id)"); ok('sq-h2' not in r, 'H la nascosta non è fra i quiz da rifare', r)
        risp(g, 'h3'); consegna(g); g.wait_for_selector('.qz-punti'); g.click('[data-az=ripristina]'); avviso(g, 'Ripristinate'); g.click('[data-az=tutto]'); g.wait_for_selector('.qz-domanda'); r = [x[0] for x in g.evaluate(VOCI)]; ok(r == ['h1', 'h2', 'h3'], 'H «Ripristina» dal risultato e «Rifai tutto»: tornano tutte e tre', r)
        g = tre(); risp(g, 'h1'); g.click('[data-az=modifica]'); g.wait_for_selector('.ed-opz input'); g.locator('.foglio textarea').first.fill('Testo mio?'); g.locator('.foglio-testa .btn-testo.forte').click(); avviso(g, 'Modifica salvata'); nascondi(g); g.evaluate("() => caricaChunk('studio-verifica.js', () => typeof EditorDomanda !== 'undefined').then(() => EditorDomanda.ripristina('qc-p', () => {}))"); riapri(g)
        r = g.evaluate("() => " + ULT + ".stato.P.filter(x => x.d.id === 'h1').map(x => [x.d.q, x.ok])"); ok(r == [['Testo mio?', False]], 'H modificata, nascosta e ripristinata: resta la modifica', r)
        r = g.evaluate('''async () => { const t = trovaScheda('C-3.1.1-1'), l = async () => (await Banca.scheda(t.pk, t.m, t.micro, t.s)).domande.map(d => d.id), a = await l(); await Stato.salva({ id: 'mq-' + a[1], type: 'modq', updatedAt: 0, qid: a[1], sk: t.s.id, nascosta: true }, true); return [a, await l()]; }'''); ok(len(r[0]) > 2 and r[1] == [r[0][0], *r[0][2:]], 'H scheda della banca: la domanda nascosta non torna', [len(r[0]), len(r[1])])
        for via in ('elenco', 'Oggi'):   # nascosta su un altro dispositivo col quiz a metà qui, poi ripristinata: torna con la risposta che aveva
            g = tre(); risp(g, 'h1', 'h2'); altrove(g, 'h2', True); (riapri if via == 'elenco' else riavvia)(g); a = g.evaluate(VOCI); altrove(g, 'h2', False); (riapri if via == 'elenco' else riavvia)(g); r = [a, g.evaluate(VOCI), [x[:3] for x in g.evaluate(STQ)]]
            ok(r == [[['h1', False], ['h3', None]], [['h1', False], ['h2', False], ['h3', None]], [['sq-h1', 1, 0], ['sq-h2', 1, 0]]], 'H da %s: nascosta altrove esce, ripristinata torna con la sua risposta, niente contato due volte' % via, r)
        g = tre(); risp(g, 'h1')   # tutte nascoste, una alla volta
        for i in ('h1', 'h2', 'h3'): va(g, i); nascondi(g, i == 'h1')
        g.wait_for_function("() => !document.querySelector('.qz-domanda')"); a = g.evaluate("() => Studio.prog('qc-p')?.punteggio ?? null"); riapri(g, '.visore .vuoto button'); t = g.inner_text('.visore .vuoto'); g.click('.visore .vuoto button'); g.wait_for_selector('.qz-domanda'); r = g.evaluate(VOCI)
        ok(a is None and '(3)' in t and r == [['h1', False], ['h2', None], ['h3', None]], 'H tutte nascoste: nessun voto registrato, «Ripristina» le riporta con la risposta data', [a, t, r])
        g = tre(); risp(g, 'h1', 'h2'); altrove(g, 'h2', True)   # quiz a metà lasciato dalla versione di prima: la nascosta era già stata tolta dalla sessione, senza metterla da parte
        g.evaluate("async () => { const r = JSON.parse(JSON.stringify(" + ULT + ")); r.stato.P = r.stato.P.filter(x => x.d.id !== 'h2'); r.dati.domande = r.dati.domande.filter(d => d.id !== 'h2'); r.stato.P.forEach(x => { x.indice = r.dati.domande.findIndex(d => d.id === x.d.id); }); r.stato.cur = 0; delete r.stato.tolte; await Stato.salva(r, true); }")
        riapri(g); a = g.evaluate(VOCI); g.evaluate("() => { Stato.elimina('mq-h2'); }"); riapri(g); r = [a, g.evaluate(VOCI)]; ok(r == [[['h1', False], ['h3', None]], [['h1', False], ['h2', None], ['h3', None]]], 'H quiz a metà della versione di prima: riprende, e la ripristinata si aggiunge', r)
        g = quiz('esame', [mc('h1'), mc('h2'), mc('h3')])   # Esame: la risposta data ma non consegnata
        for i in ('h1', 'h2'): va(g, i); g.locator('.qz-opz-b', has_text='bi').click()
        altrove(g, 'h2', True); riapri(g); a = len(g.evaluate(VOCI)); altrove(g, 'h2', False); riapri(g); r = [a, [x for x in g.evaluate(VOCI) if x[1] is not None]]; ok(r[0] == 2 and [x[0] for x in r[1]] == ['h1', 'h2'], 'H Esame: anche le risposte non consegnate tornano', r)
    if 'Z' in GR:   # archivio dei quiz creati: tolta, riscritta, id doppio, modifica fatta nel quiz
        g = quiz('neuro', [mc('w1'), mc('w2'), mc('w3')]); r = g.evaluate('''async () => { const q = () => JSON.parse(JSON.stringify(ArchivioQuiz.quiz('qc-p'))), nel = async () => { await Stato.scritto(); const d = await DB.apri(); return d.filter(x => x.type === 'qdom' && x.quiz === 'qc-p' && !x.deleted).map(x => [x.d.id, x.d.q]).sort(); }, out = [];
          let x = q(); x.domande = x.domande.filter(d => d.id !== 'w2'); await ArchivioQuiz.salvaQuiz(x); out.push(await nel());
          x = q(); x.domande[0].q = 'Riscritta?'; await ArchivioQuiz.salvaQuiz(x); out.push(await nel());
          x = q(); x.domande.push({ ...x.domande[1], q: 'Stesso id?' }); await ArchivioQuiz.salvaQuiz(x); out.push(await nel()); return out; }''')
        ok(r[0] == [['w1', 'Domanda w1?'], ['w3', 'Domanda w3?']], 'Z domanda tolta: via anche dal disco', r[0]); ok(r[1][:1] == [['w1', 'Riscritta?']], 'Z domanda riscritta: sul disco c’è la nuova', r[1]); ok(len(r[2]) == 3 and ['w3', 'Stesso id?'] in r[2], 'Z due domande con lo stesso id: restano tutte e due', r[2])
        g.reload(); g.wait_for_selector('.tabbar'); r = g.evaluate("() => ArchivioQuiz.quiz('qc-p').domande.map(d => d.q)"); ok(r == ['Riscritta?', 'Domanda w3?', 'Stesso id?'], 'Z dopo un riavvio le domande sono quelle', r)
        g = quiz('neuro', [mc('w1')]); certo(g); g.locator('.qz-opz-b', has_text='bi').click(); verdetto(g); g.click('[data-az=modifica]'); g.wait_for_selector('.ed-opz input'); t = g.locator('.foglio textarea').first; t.fill('Testo corretto da me?'); g.locator('.foglio-testa .btn-testo.forte').click(); avviso(g, 'Modifica salvata')
        LEGGI = "() => { const d = ArchivioQuiz.quiz('qc-p').domande[0]; return Banca.conMod({ ...d }).q; }"; g.evaluate("() => Stato.scritto()"); g.reload(); g.wait_for_selector('.tabbar'); uno = g.evaluate(LEGGI)
        g.evaluate("async () => { const x = JSON.parse(JSON.stringify(ArchivioQuiz.quiz('qc-p'))); x.domande[0].q = 'Rigenerata dopo?'; await ArchivioQuiz.salvaQuiz(x); }"); r = [uno, g.evaluate(LEGGI)]; ok(r == ['Testo corretto da me?', 'Rigenerata dopo?'], 'Z la modifica fatta nel quiz vale dopo un riavvio; se poi la domanda è riscritta vince la più nuova', r)
    if 'W' in GR:   # ciò che si legge a schermo dice il vero. L'ordine delle opzioni a schermo è mescolato: la giusta non sta in A
        NO = {'bi': 'motivo di bi', 'ci': 'motivo di ci', 'di': 'motivo di di'}; W = {**mc('w1'), 'ew': list(NO.values()), 'sourceRef': {'titolo': 'Manuale', 'pagina': 42}, 'cit': [{'t': 'Brano uno', 'f': 'Fonte uno', 'l': 'javascript:alert(1)'}, {'t': 'Brano due', 'f': 'Fonte due', 'l': 'https://example.org/due'}]}
        a_posto = lambda g, t: g.evaluate("t => 'ABCD'[[...document.querySelectorAll('.qz-opz-b')].findIndex(x => x.children[1].firstChild.textContent === t)]", t)
        for _ in range(8):   # finché la giusta non è in A, se no la lettera del verdetto non proverebbe niente
            g = quiz('neuro', [W, mc('w2'), mc('w5')]); va(g, 'w1')
            if a_posto(g, 'giusta') != 'A': break
        prima = g.locator('[data-az=prec]').is_disabled() == (g.evaluate('() => ' + ULT + '.stato.cur') == 0); certo(g); g.locator('.qz-opz-b', has_text='bi').click(); verdetto(g); let = a_posto(g, 'giusta')
        r = [g.inner_text('.qz-verdetto'), g.locator('.qz-opz-b.ok').inner_text(), g.locator('.qz-opz-b.ko').inner_text(), g.locator('.qz-opz-b:not([disabled])').count()]
        ok(let != 'A' and 'la risposta giusta è %s.' % let in r[0] and 'giusta' in r[1] and 'Risposta corretta' in r[1] and 'bi' in r[2] and 'la tua risposta' in r[2] and r[3] == 0, 'W errore: lettera della giusta, la giusta e la tua segnate, opzioni ferme', [let, r])
        per = g.locator('.qz-perche', has_text='Perché la tua').inner_text(); g.locator('.qz-altre summary').click(); alt = g.locator('.qz-altre p').all_inner_texts(); ok('motivo di bi' in per and sorted(alt) == sorted('%s) «%s» — %s' % (a_posto(g, k), k, NO[k]) for k in ('ci', 'di')), 'W il perché è quello dell’opzione scelta; le altre con la loro lettera, senza la tua', [per, alt])
        r = g.locator('.qz-contrasto p').all_inner_texts()[:2]; ok(r[0].split()[-1] == 'bi' and r[1].split()[-1] == 'giusta', 'W «sicuro ma sbagliato»: la tua e la corretta non scambiate', r)
        r = [g.inner_text('.qz-punteggio'), g.get_attribute('.qz-metro', 'aria-label')]; g.wait_for_selector('.qz-spiega'); l = g.locator('.qz-spiega a').evaluate_all('l => l.map(x => x.getAttribute("href"))'); ok(r[1] == '0 corrette, 1 sbagliate, 2 da fare' and l == ['https://example.org/due'] and g.locator('.qz-qtesta .linguetta').inner_text() == 'p. 42', 'W conti detti a parole, pagina del libro, solo collegamenti sicuri', [r, l])
        va(g, 'w2'); certo(g); g.locator('.qz-opz-b', has_text='giusta').click(); verdetto(g); i = g.evaluate("() => " + ULT + ".stato.cur"); r = [g.inner_text('.qz-verdetto'), g.inner_text('.qz-punteggio').split()[-1], g.inner_text('[data-az=avanti]'), g.locator('[data-az=prec]').is_disabled(), g.evaluate("() => document.querySelector('.qz-stat').textContent")]
        ok(prima and r[0] == 'Corretto.' and r[1] == '1' and r[2].startswith('Vedi il risultato' if i == 2 else 'Avanti') and r[3] == (i == 0) and str(i + 1) in r[4].split('di')[0], 'W risposta giusta: verdetto, punteggio, numero della domanda e pulsanti', r)
        g = quiz('neuro', [mc('w3')])   # suggerimento: toglie due sbagliate, mai la giusta
        for _ in range(2): g.click('[data-az=aiuto]')
        r = g.evaluate("() => [...document.querySelectorAll('.qz-opz-b')].filter(x => x.disabled && x.classList.contains('escluso')).map(x => x.children[1].textContent)"); ok(len(r) == 2 and 'giusta' not in r and g.locator('[data-az=aiuto]').is_disabled() and g.inner_text('[data-az=avanti]').startswith('Vedi il risultato'), 'W due suggerimenti: due sbagliate barrate e spente, mai la giusta', r)
        g = quiz('neuro', [{**fill('w4'), 'ew': ['Confusa con un’altra città']}]); certo(g); g.fill('#qz-ans', '<img src=x onerror="window.__xss=1">Milano'); g.click('.qz-fill button[type=submit]'); verdetto(g); r = [g.inner_text('.qz-verdetto'), g.locator('.qz-cor img').count(), g.evaluate('() => window.__xss'), g.inner_text('.qz-perche')]; ok('«Roma»' in r[0] and r[1:3] == [0, None] and 'onerror' in r[3], 'W completamento sbagliato: dice la risposta attesa; ciò che si scrive resta testo', r)
        g = quiz('esame', [W, mc('w2')]); va(g, 'w1'); g.locator('.qz-opz-b', has_text='bi').click(); g.wait_for_selector('.qz-opz-b.on')
        r = [g.locator('.qz-opz-b.on').inner_text(), g.locator('.qz-app').locator('.qz-metro .ok, .qz-metro .ko, .qz-verdetto, .linguetta, [data-az=fonti], [data-az=modifica], [data-az=aiuto], .qz-punteggio').count(), g.get_attribute('.qz-metro', 'aria-label')]; ok('bi' in r[0] and 'Scelta salvata' in r[0] and r[1] == 0 and r[2].startswith('Domanda '), 'W Esame: si vede la scelta, niente che dica se è giusta', r)
    if 'G' in GR:   # «Aggiungi una domanda» in un quiz creato in app: entra nel quiz
        IDS = "() => ArchivioQuiz.quiz('qc-p').domande.map(d => d.q)"
        def aggiungi(g, t):
            g.click('[data-az=nuova]'); g.wait_for_selector('.ed-opz input'); g.locator('.foglio textarea').first.fill(t)
            for k, x in enumerate(['giusta', 'bi', 'ci', 'di', 'ei']): g.locator('.ed-opz input').nth(k).fill(x)
            g.locator('.foglio-testa .btn-testo.forte').click(); g.wait_for_selector('.foglio', state='detached')
        def finito(g): certo(g); g.locator('.qz-opz-b', has_text='giusta').click(); verdetto(g); consegna(g); g.wait_for_selector('.qz-punti')
        def torna(g): g.evaluate("() => Stato.scritto()"); g.reload(); g.wait_for_selector('.tabbar'); apri(g)
        g = quiz('neuro', [mc('g1')]); finito(g); aggiungi(g, 'Aggiunta uno?'); g.click('[data-az=tutto]'); g.wait_for_selector('.qz-domanda'); a = g.evaluate("() => " + ULT + ".stato.P.length"); torna(g)
        r = [a, g.evaluate("() => " + ULT + ".stato.P.map(x => x.d.q).sort()"), g.evaluate(IDS), g.evaluate("() => ArchivioQuiz.locali().filter(x => x.d.q === 'Aggiunta uno?').map(x => [x.origine, x.titolo])"), g.evaluate("() => Stato.tutti('modq').length")]
        ok(r == [2, ['Aggiunta uno?', 'Domanda g1?'], ['Domanda g1?', 'Aggiunta uno?'], [['miei', 'Quiz di prova']], 0], 'G domanda aggiunta: nel «Rifai tutto», nel quiz riaperto e in Cerca una volta sola', r)
        # due dispositivi aggiungono insieme, poi si sincronizzano nei due versi
        FUORI, DENTRO = "() => JSON.parse(JSON.stringify(Stato.esporta()))", "async d => { Stato.unisci(d); await ArchivioQuiz.migra(); await Stato.scritto(); }"
        g = quiz('neuro', [mc('g1')]); base = g.evaluate(FUORI); finito(g); aggiungi(g, 'Da A?'); da_a = g.evaluate(FUORI); g = quiz('neuro', [mc('g1')]); g.evaluate(DENTRO, base); finito(g); aggiungi(g, 'Da B?'); da_b = g.evaluate(FUORI)
        g.evaluate(DENTRO, da_a); r = [sorted(g.evaluate(IDS))]; g = quiz('neuro', [mc('g1')]); g.evaluate(DENTRO, da_a); g.evaluate(DENTRO, da_b); r.append(sorted(g.evaluate(IDS))); ok(r == [['Da A?', 'Da B?', 'Domanda g1?']] * 2, 'G due dispositivi aggiungono insieme: restano tutte e tre, nei due versi', r)
        # quiz a metà qui, domanda aggiunta altrove: si continua, con la nuova in fondo
        g = quiz('neuro', [mc('g1'), mc('g2')]); va(g, 'g1'); certo(g); g.locator('.qz-opz-b', has_text='bi').click(); verdetto(g)
        g.evaluate("async () => { const q = ArchivioQuiz.quiz('qc-p'); await ArchivioQuiz.salvaQuiz({ ...q, domande: [...q.domande, { ...q.domande[0], id: 'q-u-altrove', q: 'Da un altro?' }] }); }"); torna(g); r = g.evaluate("() => " + ULT + ".stato.P.map(x => [x.d.id, x.ok])"); ok(sorted(map(str, r)) == sorted(map(str, [['g1', False], ['g2', None], ['q-u-altrove', None]])) and r[-1][0] == 'q-u-altrove', 'G quiz a metà e domanda aggiunta altrove: si continua, la nuova è in fondo', r)
        # R4 (26/12) «Riprendi quiz» in Oggi: come da «I miei quiz», con le domande di adesso; una parte del quiz resta una parte
        def daoggi(g): g.evaluate("() => Stato.scritto()"); g.reload(); g.wait_for_selector('.tabbar'); g.evaluate("() => vai('oggi')"); g.locator('.adesso-quiz').click(); g.wait_for_selector('.qz-domanda'); g.wait_for_function("() => " + ULT + ".stato.P.length > 0")
        CAMBIA = "async () => { const q = ArchivioQuiz.quiz('qc-p'); await ArchivioQuiz.salvaQuiz({ ...q, domande: [...q.domande.map(d => d.id === 'g2' ? { ...d, q: 'Corretta?' } : d), { ...q.domande[0], id: 'q-u-altrove', q: 'Da un altro?' }] }); }"
        SU = "() => " + ULT + ".stato.P.map(x => [x.d.id, x.d.q, x.ok]).sort()"
        g = quiz('neuro', [mc('g1'), mc('g2')]); va(g, 'g1'); certo(g); g.locator('.qz-opz-b', has_text='bi').click(); verdetto(g); g.evaluate(CAMBIA); daoggi(g); g.evaluate("() => Stato.scritto()"); r = [g.evaluate(SU), g.evaluate("() => Stato.tutti('quizsessione').length")]
        ok(r == [[['g1', 'Domanda g1?', False], ['g2', 'Corretta?', None], ['q-u-altrove', 'Da un altro?', None]], 1], 'R4 ripreso da Oggi: la risposta resta, ci sono la domanda aggiunta e quella corretta, nessun quiz doppio', r)
        g = quiz('neuro', [mc('g1'), mc('g2'), mc('g3')]); g.evaluate("() => { document.querySelector('.visore .visore-testa button').click(); for (const x of Stato.tutti('quizsessione')) Stato.elimina(x.id); CreaQuiz.tentativo(ArchivioQuiz.quiz('qc-p'), ArchivioQuiz.quiz('qc-p').domande.slice(0, 1), 'neuro'); }"); g.wait_for_function("() => (" + ULT + "?.stato.P.length) === 1"); g.evaluate(CAMBIA); daoggi(g); r = [x[0] for x in g.evaluate(SU)]; ok(r == ['g1'], 'R4 ripresa una parte del quiz: resta quella parte', r)
        # R1 (26/12) «Salva come appunto» da due domande, con una domanda nascosta in mezzo: due appunti
        def appunto(g, i, t): va(g, i); g.locator('[aria-label="Note rapide"]').first.click(); g.locator('dialog.qz-pannello textarea').fill(t); g.get_by_role('button', name='Salva come appunto').click(); g.get_by_role('button', name='Chiudi pannello').click(); g.locator('dialog.qz-pannello').wait_for(state='detached'); g.evaluate("() => Stato.scritto()")
        g = quiz('neuro', [mc('g1'), mc('g2'), mc('g3')]); P = g.evaluate("() => " + ULT + ".stato.P.map(x => x.d.id)"); appunto(g, P[1], 'nota uno'); g.evaluate("q => Stato.salva({ id: 'mq-' + q, type: 'modq', updatedAt: 0, qid: q, sk: 'qc-p', nascosta: true, nuova: false }, true)", P[0]); torna(g); appunto(g, P[2], 'nota due')
        r = g.evaluate("() => Stato.tutti('appunto').filter(a => !a.deleted).map(a => a.testo).sort()"); ok(r == ['nota due', 'nota uno'], 'R1 due appunti da due domande, una nascosta in mezzo: il primo resta', r)
        # R1b (26/12, trovato da A) due domande con lo stesso id (da un file importato): due appunti; la stessa domanda premuta due volte: uno solo
        VIVI = "() => Stato.tutti('appunto').filter(a => !a.deleted).map(a => a.testo).sort()"
        g = quiz('neuro', [mc('g1'), {**mc('g1'), 'q': 'Altra domanda, stesso id?'}]); n0 = g.evaluate(VIVI); r = g.evaluate("() => " + ULT + ".stato.P.map(x => x.d.id)"); ok(r == ['g1', 'g1'], 'R1b il quiz ha due domande con lo stesso id', r)
        for i, t in ((0, 'gemella uno'), (1, 'gemella due')): i and g.get_by_role('button', name=re.compile('^Avanti|^Salta')).first.click(); g.locator('[aria-label="Note rapide"]').first.click(); g.locator('dialog.qz-pannello textarea').fill(t); g.evaluate("() => { const b = [...document.querySelectorAll('dialog.qz-pannello button')].find(x => x.textContent === 'Salva come appunto'); b.click(); b.click(); }"); g.get_by_role('button', name='Chiudi pannello').click(); g.locator('dialog.qz-pannello').wait_for(state='detached')
        g.evaluate("() => Stato.scritto()"); r = g.evaluate(VIVI); ok(sorted(set(r) - set(n0)) == ['gemella due', 'gemella uno'] and len(r) == len(n0) + 2, 'R1b due domande con lo stesso id: due appunti; due tocchi sulla stessa: uno solo', [n0, r])
    if 'Q' in GR:   # domande aggiunte prima del 25/12 a un quiz creato in app, rimaste fuori: il quiz le legge, i dati non si toccano
        AGG = "(q, altro) => ({ id: 'mq-q-u-x', type: 'modq', updatedAt: 0, qid: 'q-u-x', sk: 'qc-p', nuova: true, nascosta: false, campi: { t: 'mcq', lv: 'Applicativo', q, o: ['giusta', 'bi', 'ci', 'di', 'ei'], ew: ['', '', '', ''], e: 'perché' }, ...altro })"
        metti = lambda g, q='Rimasta fuori?', altro={}: g.evaluate("async ([q, a]) => { await Stato.salva((" + AGG + ")(q, a), true); await Stato.scritto(); }", [q, altro])
        QUI = "() => " + ULT + ".stato.P.map(x => [x.d.q, x.ok])"; CERCA = "() => ArchivioQuiz.locali().filter(x => x.d.id === 'q-u-x').map(x => [x.origine, x.titolo])"
        DATI = "() => JSON.stringify([Stato.prendi('mq-q-u-x'), Stato.prendi('qc-p').domande.map(d => d.id), Stato.tutti('qdom').map(d => d.id).sort()])"
        def torna(g): g.evaluate("() => Stato.scritto()"); g.reload(); g.wait_for_selector('.tabbar'); apri(g)
        due = lambda: quiz('neuro', [mc('q1'), mc('q2')])
        g = due(); va(g, 'q1'); certo(g); g.locator('.qz-opz-b', has_text='bi').click(); verdetto(g); metti(g); a = g.evaluate(DATI); torna(g); r = [sorted(map(str, g.evaluate(QUI))), g.evaluate(QUI)[-1][0], g.evaluate(CERCA), g.evaluate(DATI) == a]
        ok(r == [sorted(map(str, [['Domanda q1?', False], ['Domanda q2?', None], ['Rimasta fuori?', None]])), 'Rimasta fuori?', [['aggiunta', 'Quiz di prova']], True], 'Q quiz a metà: continua e in fondo c’è la domanda rimasta fuori; in Cerca una volta, col titolo del quiz; dati intatti', r)
        va(g, 'q-u-x'); certo(g); g.locator('.qz-opz-b', has_text='bi').click(); verdetto(g); r = g.evaluate("async () => [QuizRifare.dovute().map(x => x.id).includes('sq-q-u-x'), (await QuizRifare.domande()).domande.filter(d => d.id === 'q-u-x').length]"); ok(r == [True, 1], 'Q sbagliata con certezza: torna fra i quiz da rifare', r)
        g.click('[data-az=modifica]'); g.wait_for_selector('.ed-opz input'); g.locator('.foglio textarea').first.fill('Ritoccata?'); g.locator('.foglio-testa .btn-testo.forte').click(); g.wait_for_selector('.foglio', state='detached'); torna(g); r = [x[0] for x in g.evaluate(QUI)]; ok(sorted(r) == ['Domanda q1?', 'Domanda q2?', 'Ritoccata?'], 'Q modificata nel quiz: vale la modifica, una volta sola', r)
        metti(g, 'Ritoccata?', {'nascosta': True}); torna(g); r = [[x[0] for x in g.evaluate(QUI)], g.evaluate(CERCA) + g.evaluate("() => Banca.applica([], 'qc-p')"), g.evaluate("() => QuizRifare.dovute().map(x => x.id)")]; ok(sorted(r[0]) == ['Domanda q1?', 'Domanda q2?'] and r[1] == [] and 'sq-q-u-x' not in r[2], 'Q nascosta: fuori dal quiz, da Cerca e dai quiz da rifare', r)
        g = due(); metti(g); g.evaluate("() => { document.querySelector('.visore .visore-testa button').click(); CreaQuiz.tentativo(ArchivioQuiz.quiz('qc-p'), ArchivioQuiz.quiz('qc-p').domande.slice(0, 1), 'esame'); }"); g.wait_for_function("() => " + ULT + ".info.modo === 'esame'"); r = g.evaluate(QUI); ok([x[0] for x in r] == ['Domanda q1?'], 'Q solo una parte del quiz: la domanda rimasta fuori non ci entra', r)
        g = quiz('neuro', [mc('q1'), mc('q-u-x')]); metti(g); g.evaluate("() => { for (const x of Stato.tutti('quizsessione')) Stato.elimina(x.id); }"); torna(g); r = [sorted(x[0] for x in g.evaluate(QUI)), len(g.evaluate("() => ArchivioQuiz.locali().filter(x => x.d.id === 'q-u-x')"))]; ok(len(r[0]) == 2 and r[1] == 1, 'Q già dentro il quiz: nessun doppione, né nel quiz né in Cerca', r)
        g = due(); metti(g); g.evaluate("async () => { await Stato.elimina('qc-p'); await Stato.scritto(); }"); r = [g.evaluate(CERCA), g.evaluate("() => QuizRifare.dovute().map(x => x.id)")]; g.evaluate("async () => { const r = JSON.parse(JSON.stringify(Stato.rec.get('qc-p'))); delete r.deleted; await Stato.salva(r); await ArchivioQuiz.migra(); }"); torna(g); r.append(sorted(x[0] for x in g.evaluate(QUI)))
        ok(r == [[['aggiunta', 'Quiz di prova']], [], ['Domanda q1?', 'Domanda q2?', 'Rimasta fuori?']], 'Q quiz eliminato: in Cerca resta col titolo; ripristinato il quiz, la domanda c’è', r)
    b.close()
srv.shutdown(); print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK'); sys.exit(1 if err else 0)
