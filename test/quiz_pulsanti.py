"""I casi rari dei quiz, solo con i pulsanti dell'app, a 360 px (5.12.f, 24/12/2026). quiz_voto.py (F, G, H) prova gli stessi conti chiamando il codice; qui si passa
da «I miei quiz», «Riprendi quiz» in Oggi, il menu ⋯, «Copie automatiche», con tocchi nel punto dove sta il dito.
- A Esame: risposta data, app chiusa, «Riprendi quiz», risposta CAMBIATA dopo il riavvio, app chiusa ancora, consegna: vale l'ultima, contata una volta.
- B simulazione a tempo: il tempo scade ad app chiusa; «Riprendi quiz» dà subito il risultato, una simulazione sola nello storico anche riaprendo ancora.
- C doppio tocco su «Inizia la simulazione», sul quiz in elenco, su un'opzione, su «Avanti» e su «Vedi il risultato».
- D «Pausa 3 minuti», poi app chiusa a metà pausa: il riposo non è tempo di risposta.
- E quiz lasciato a metà, «Elimina…», poi «Ripristina…»: domande, risposta data e «Riprendi quiz» tornano.
Domande scritte qui, banca vera solo per la simulazione; nessuna AI. Uso: python3 test/quiz_pulsanti.py [lettere dei gruppi]"""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url
srv, BASE = servi(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); URL = ruolo_url(BASE + 'index.html', 'owner')
err, GR = [], (sys.argv[1] if len(sys.argv) > 1 else 'ABCDE')
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
ULT = "Stato.tutti('quizsessione').sort((a, b) => b.updatedAt - a.updatedAt)[0]"
VOCE = "i => { const x = " + ULT + ".stato.P.find(x => x.d.id === i), k = x.risposta ?? x.picked; return k == null ? null : x.d.o[x.ord[k]]; }"
CUR = "() => " + ULT + ".stato.cur"
STQ = "() => Stato.tutti('statq').filter(x => !x.deleted).map(x => [x.id, x.n, x.ok]).sort()"
SIM = "() => Stato.tutti('simulazione').filter(x => !x.deleted).map(x => [x.giuste, x.totale])"
OROLOGIO = "{ const n = Date.now, d = +(localStorage.getItem('prova-ore') || 0); window.__p = d; Date.now = () => n() + window.__p; }"
def mc(i, qc): return {'id': 'z%d' % i, 'sk': qc, 't': 'mcq', 'lv': 'Applicativo', 'q': 'Domanda %d?' % i, 'o': ['giusta%d' % i, 'bi%d' % i, 'ci%d' % i, 'di%d' % i], 'ew': ['no', 'no', 'no'], 'e': 'perché'}
with sync_playwright() as p:
    b = p.chromium.launch()
    def nuova(modo, n=3):
        for v in b.contexts: v.close()
        c = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block', reduced_motion='reduce'); chiudi_rete(c, forza=True); c.add_init_script(OROLOGIO); c.add_init_script("localStorage.setItem('imc-quiz-modo', '%s')" % modo)
        pg = c.new_page(); pg.set_default_timeout(8000); pg.on('pageerror', lambda e: ok(False, 'errore di pagina ' + str(e)[:160])); pg.goto(URL); pg.wait_for_selector('.tabbar')
        if n: pg.evaluate("async d => { await Stato.salva({ id: 'qc-p', type: 'qcreato', updatedAt: 0, titolo: 'Quiz di prova', materia: 'Storia', argomento: 'x', cosa: 'mcq', fonti: [], creato: '2026-12-20', modelli: [], scartate: 0, domande: d }, true); await ArchivioQuiz.migra(); await Stato.scritto(); }", [mc(i, 'qc-p') for i in range(1, n + 1)])
        return pg
    def fermo(pg): pg.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
    def nulla(pg, ms): pg.wait_for_function('([a, ms]) => performance.now() - a > ms', arg=[pg.evaluate('() => performance.now()'), ms])   # per dire che qualcosa NON compare serve lasciarle il tempo
    def passa(pg, ms): pg.evaluate("ms => { window.__p += ms; localStorage.setItem('prova-ore', window.__p); }", ms)
    def elenco(pg):
        pg.locator('.tabbar button', has_text='Studio').click(); pg.click('button[aria-label="Altro in Studio"]'); pg.get_by_role('menuitem', name='I miei quiz').click(); pg.wait_for_selector('.qc-riga')
    def apri(pg): elenco(pg); pg.locator('.qc-riga .voce-lista').click(); pg.wait_for_selector('.qz-domanda'); fermo(pg)
    def salvato(pg): pg.wait_for_function("() => [...document.querySelectorAll('.qz-strumenti [role=status]')].some(x => x.textContent === 'Salvato')")
    def riavvia(pg): pg.evaluate("() => Stato.scritto()"); pg.reload(); pg.wait_for_selector('.tabbar'); pg.locator('.tabbar button', has_text='Oggi').click(); fermo(pg)
    def riprendi(pg, attendi='.qz-domanda'): pg.locator('.adesso-quiz', has_text='Riprendi quiz').click(); pg.wait_for_selector(attendi); fermo(pg)
    def opz(pg, t): pg.locator('.qz-opz-b', has_text=t).click(); fermo(pg)
    def vaia(pg, i):   # con «Indietro» e «Avanti», come l'utente
        for _ in range(12):
            d = pg.evaluate("i => { const s = " + ULT + ".stato; return s.P.findIndex(x => x.d.id === i) - s.cur; }", i)
            if not d: return
            pg.click('[data-az=%s]' % ('avanti' if d > 0 else 'prec')); fermo(pg)
    def due(pg, loc, ms=130, dove=0.5):   # due tocchi nello stesso punto dello schermo, col pulsante fermo; il primo deve prenderlo davvero, se no la prova non vale
        loc.hover(); r = loc.bounding_box(); pg.mouse.move(r['x'] + r['width'] * dove, r['y'] + r['height'] / 2); loc.evaluate("e => { window.__primo = 0; e.addEventListener('click', () => __primo++, { once: true, capture: true }); }");
        pg.mouse.down(); pg.mouse.up(); nulla(pg, ms); pg.mouse.down(); pg.mouse.up(); fermo(pg)
        if not pg.evaluate("__primo"): ok(False, 'il primo tocco non ha preso il pulsante: prova non valida')
    def finisci(pg): pg.click('[data-az=avanti]'); pg.wait_for_selector('.qz-punti'); fermo(pg)
    def punti(pg): return pg.inner_text('.qz-punti').replace(' ', '')

    if 'A' in GR:
        pg = nuova('esame'); apri(pg); vaia(pg, 'z1'); opz(pg, 'bi1'); vaia(pg, 'z2'); opz(pg, 'giusta2'); salvato(pg); riavvia(pg); riprendi(pg)
        vaia(pg, 'z1'); ok(pg.evaluate(VOCE, 'z1') == 'bi1' and pg.locator('.qz-opz-b.on', has_text='bi1').count() == 1, 'A dopo il riavvio la risposta data si vede scelta')
        opz(pg, 'giusta1'); ok(pg.evaluate(VOCE, 'z1') == 'giusta1' and pg.evaluate(STQ) == [], 'A cambiata dopo il riavvio, niente ancora contato'); salvato(pg); riavvia(pg); riprendi(pg)
        ok([pg.evaluate(VOCE, x) for x in ('z1', 'z2')] == ['giusta1', 'giusta2'], 'A al secondo riavvio vale la risposta cambiata'); vaia(pg, 'z3'); opz(pg, 'ci3')
        vaia(pg, pg.evaluate("() => " + ULT + ".stato.P.at(-1).d.id")); finisci(pg); s = pg.evaluate(STQ); ok(punti(pg) == '2/3' and [x[1:] for x in s] == [[1, 1], [1, 1], [1, 0]], 'A consegna: %s, ogni domanda contata una volta (%s)' % (punti(pg), s))
        riavvia(pg); ok(pg.locator('.adesso-quiz', has_text='Riprendi quiz').count() == 0 and pg.evaluate(STQ) == s, 'A consegnato: niente più «Riprendi quiz», i conti restano')

    def simula(pg, doppio=False):
        pg.wait_for_function("() => !!trovaScheda('C-3.1.1-1')"); pg.evaluate("async () => { const B = await Banca.carica(3); for (const m of ['C', 'B', 'F']) { const id = Object.keys(B.schede).find(k => k[0] === m && trovaScheda(k) && B.domande.filter(d => d.sk === k).length >= 6); if (id) Studio.segna(id, { fatta: true, data: '2026-11-20', punteggio: 70 }); } await caricaMotoreStudio(); ComponiQuiz.apri({ tipo: 'cumulativo' }); }")
        pg.wait_for_selector('.foglio'); pg.locator('.foglio button', has_text='Esame').click(); fermo(pg); i = pg.locator('.foglio input[aria-label="Numero di domande"]'); i.fill('3'); i.press('Tab'); m = pg.locator('.foglio input[aria-label="Minuti a disposizione"]'); m.fill('5'); m.press('Tab')
        v = pg.locator('.foglio button', has_text='Inizia'); due(pg, v) if doppio else v.click(); pg.wait_for_selector('.qz-domanda'); fermo(pg)
    if 'B' in GR:
        pg = nuova('neuro', 0); simula(pg); tot = pg.evaluate("() => " + ULT + ".stato.P.length"); k = pg.evaluate("() => " + ULT + ".stato.P.findIndex(x => x.d.t === 'mcq')")
        if k >= 0: vaia(pg, pg.evaluate("k => " + ULT + ".stato.P[k].d.id", k)); pg.locator('.qz-opz-b', has_text=pg.evaluate("k => " + ULT + ".stato.P[k].d.o[0].slice(0, 12)", k)).first.click(); fermo(pg)
        salvato(pg); passa(pg, 600000); riavvia(pg); ok(pg.evaluate(SIM) == [], 'B ad app chiusa il tempo è scaduto, prima di riaprire niente nello storico'); riprendi(pg, '.qz-punti')
        pg.wait_for_function(SIM.replace('=> Stato', '=> !!Stato').replace('.map(x => [x.giuste, x.totale])', '.length')); g = 1 if k >= 0 else 0; s = pg.evaluate(STQ)
        ok(punti(pg) == '%d/%d' % (g, tot) and pg.evaluate(SIM) == [[g, tot]], 'B «Riprendi quiz»: subito il risultato %s, una simulazione (%s)' % (punti(pg), pg.evaluate(SIM))); ok(sum(x[1] for x in s) == g, 'B contata solo la risposta data (%s)' % s)
        for _ in range(2): riavvia(pg)
        ok(pg.locator('.adesso-quiz', has_text='Riprendi quiz').count() == 0 and pg.evaluate(SIM) == [[g, tot]] and pg.evaluate(STQ) == s, 'B altri due riavvii: niente da riprendere, sempre una simulazione')

    if 'C' in GR:
        V = "() => [document.querySelectorAll('dialog.visore[open] .qz-domanda').length, Stato.tutti('quizsessione').length]"
        pg = nuova('neuro', 0); simula(pg, True); nulla(pg, 1200); ok(pg.evaluate(V) == [1, 1], 'C «Inizia la simulazione» due volte: un quiz solo %s' % pg.evaluate(V))
        for ms in (60, 130, 300):
            pg = nuova('neuro'); elenco(pg); due(pg, pg.locator('.qc-riga .voce-lista'), ms); pg.wait_for_selector('.qz-domanda'); nulla(pg, 600); s = pg.evaluate("() => " + ULT + ".stato.P.map(x => x.picked)")
            ok(pg.evaluate(V) == [1, 1] and s == [None] * 3, 'C quiz in elenco toccato due volte a %d ms: uno solo, senza risposte %s %s' % (ms, pg.evaluate(V), s))
            pg.click('[data-cert="2"]'); fermo(pg); due(pg, pg.locator('.qz-opz-b').first, ms); s = pg.evaluate(STQ); ok(len(s) == 1 and s[0][1] == 1 and pg.evaluate(CUR) == 0, 'C opzione toccata due volte a %d ms: una risposta, stessa domanda (%s)' % (ms, s))
            due(pg, pg.locator('[data-az=avanti]'), ms); ok(pg.evaluate(CUR) == 1, 'C Allenamento, «Avanti» due volte a %d ms: una domanda avanti (%d)' % (ms, pg.evaluate(CUR)))
            pg = nuova('esame'); apri(pg); pg.locator('.qz-opz-b').first.click(); fermo(pg); due(pg, pg.locator('[data-az=avanti]'), ms); ok(pg.evaluate(CUR) == 1, 'C Esame, «Avanti» due volte a %d ms: una domanda avanti (%d)' % (ms, pg.evaluate(CUR)))
            vaia(pg, pg.evaluate("() => " + ULT + ".stato.P[2].d.id")); due(pg, pg.locator('[data-az=avanti]'), ms); nulla(pg, 300)
            ok(pg.locator('.qz-punti').count() == 0 and pg.locator('dialog.dialogo-sfondo[open]').count() == 1, 'C Esame, «Vedi il risultato» due volte a %d ms con domande vuote: la domanda di conferma resta (%d)' % (ms, pg.locator('dialog.dialogo-sfondo[open]').count()))
        # iPad verticale, domanda corta: il «Vedi il risultato» della conferma nasce sotto il dito, sul lato sinistro di quello del quiz
        for w, hh in ((820, 1180), (834, 1194)):
            pg = nuova('esame'); pg.set_viewport_size({'width': w, 'height': hh}); apri(pg); vaia(pg, pg.evaluate("() => " + ULT + ".stato.P[2].d.id")); due(pg, pg.locator('[data-az=avanti]'), 200, 0.3); nulla(pg, 300)
            ok(pg.locator('.qz-punti').count() == 0 and pg.locator('dialog.dialogo-sfondo[open]').count() == 1, 'C Esame, iPad %dx%d, «Vedi il risultato» due volte con 3 domande vuote: non consegna (%s)' % (w, hh, 'CONSEGNATO ' + punti(pg) if pg.locator('.qz-punti').count() else 'conferma aperta'))
        # la pausa di 400 ms vale solo per i tocchi: la tastiera risponde subito; passata la pausa il tocco conferma; due conferme di fila, ognuna ha la sua
        for tasto, esito in (('Escape', 'null'), ('Enter', '1')):
            pg = nuova('neuro', 0); pg.evaluate("() => { window.__r = []; void chiedi('Prova?', [{ testo: 'Sì', valore: '1' }]).then(v => __r.push(String(v))); }"); pg.keyboard.press(tasto); fermo(pg); ok(pg.evaluate('__r') == [esito], 'C conferma appena aperta: %s risponde subito %s' % (tasto, pg.evaluate('__r')))
        for rosso in (False, True):
            pg = nuova('neuro', 0); pg.evaluate("r => { window.__r = []; const s = t => [{ testo: t, valore: t, pericolo: r }]; void chiedi('Prima?', s('Uno')).then(v => { __r.push(v); return chiedi('Seconda?', s('Due')); }).then(v => __r.push(v)); }", rosso); nulla(pg, 450); due(pg, pg.get_by_role('button', name='Uno'), 130); n = pg.evaluate('__r'); aperta = pg.get_by_role('button', name='Due').count(); pg.get_by_role('button', name='Due').click(); fermo(pg)
            ok(n == ['Uno'] and aperta == 1 and pg.evaluate('__r') == ['Uno', 'Due'], 'C due conferme di fila%s: il doppio tocco risponde solo alla prima, poi la seconda si tocca (%s)' % (' rosse' if rosso else '', pg.evaluate('__r')))

    if 'D' in GR:
        for chiusa, lettura in ((60000, 7000), (400000, 7000)):
            pg = nuova('neuro', 11); apri(pg)
            for k in range(10):
                passa(pg, 20000 if k < 5 else 500); pg.click('[data-cert="2"]'); i = pg.evaluate("() => { const s = " + ULT + ".stato; return s.P[s.cur].d.id.slice(1); }"); opz(pg, 'giusta' + i); stanco = pg.locator('[data-az=pausa]').count() == 1; pg.click('[data-az=avanti]'); fermo(pg)
                if stanco: break
            i = pg.evaluate("() => { const s = " + ULT + ".stato; return s.P[s.cur].d.id; }"); passa(pg, 4000); pg.click('[data-az=pausa]'); fermo(pg); salvato(pg); passa(pg, chiusa); riavvia(pg); riprendi(pg); passa(pg, lettura)
            pg.click('[data-cert="2"]'); opz(pg, 'giusta' + i[1:]); ms = pg.evaluate("i => " + ULT + ".stato.P.find(x => x.d.id === i).ms", i); atteso = 4000 + lettura
            ok(stanco and atteso <= ms < atteso + 5000, 'D pausa, app chiusa %d s, poi %d s di lettura: tempo della domanda %d ms, atteso circa %d' % (chiusa / 1000, lettura / 1000, ms, atteso))

    if 'E' in GR:
        pg = nuova('neuro'); apri(pg); pg.click('[data-cert="2"]'); i = pg.evaluate("() => { const s = " + ULT + ".stato; return s.P[s.cur].d.id; }"); opz(pg, 'giusta' + i[1:]); salvato(pg); pg.click('.visore-testa button:has-text("Chiudi")'); pg.evaluate("async () => { await Stato.scritto(); await CopieLocali.giornaliera(); }")
        pg.wait_for_selector('.qc-riga'); pg.click('.qc-riga button[aria-label^="Azioni"]'); pg.get_by_role('menuitem', name='Elimina…').click(); pg.locator('dialog.dialogo-sfondo[open] button.pericolo').click(); pg.locator('.vuoto', has_text='Nessun quiz creato').wait_for()
        riavvia(pg); ok(pg.locator('.adesso-quiz').count() == 0 and not pg.evaluate("() => !!Stato.prendi('qc-p')"), 'E eliminato dal menu ⋯: niente «Riprendi quiz»')
        pg.locator('.tabbar button', has_text='Altro').click(); pg.locator('main button', has_text='Dati e backup').first.click(); pg.get_by_role('button', name='Copie automatiche').click(); pg.locator('.riga-copia').filter(has_not_text='cestino').get_by_role('button', name='Ripristina…').first.click(); pg.get_by_role('button', name='Solo mancanti o eliminati').click()
        pg.wait_for_function("() => !!Stato.prendi('qc-p')"); pg.evaluate("() => Stato.scritto()"); riavvia(pg); riprendi(pg); d = pg.evaluate("() => ArchivioQuiz.quiz('qc-p').domande.map(d => d.o[0]).sort()")
        ok(d == ['giusta1', 'giusta2', 'giusta3'] and pg.evaluate(VOCE, i) == 'giusta' + i[1:], 'E ripristinato: 3 domande, la risposta data e «Riprendi quiz» (%s)' % d); elenco(pg) if pg.locator('.visore[open]').count() == 0 else None
    b.close()
srv.shutdown(); print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(1 if err else 0)
