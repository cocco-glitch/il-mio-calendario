"""Il voto del quiz è quello giusto (24/12/2026, «dall'errore al sistema»). Tutti difetti riprodotti prima di correggerli.
- A con un pannello aperto (Calcolo, Domande, Note) i tasti non arrivano alla domanda dietro: prima «3» sulla calcolatrice sceglieva la risposta C.
- B completamento: la stessa quantità scritta in modi diversi è giusta (1 500, −5, 1/2, 2·10⁵, 0,005 kg per 5 g); un'unità diversa da quella chiesta è sbagliata;
  se la domanda non dice l'unità non si dà il voto e si avvisa; «1.000» è mille in italiano e uno in inglese; pedici e apici non contano, ma 10³ non è 103;
  le maiuscole contano solo quando cambiano la cosa (CO/Co, Aa/aa, M/m).
- C domanda corretta con «Modifica» dopo la risposta: voto, statistiche e ripasso si ricalcolano; anche dopo un riavvio, e se la chiave cambia a quiz chiuso.
- D simulazione: «Annulla» la toglie dallo storico; gli errori rifatti non ci entrano, nemmeno dopo un riavvio.
- E «Chiudi la sessione» per stanchezza chiede prima, e il voto è sulle risposte date: le domande mai viste non sono errori.
- F risposta cambiata in Esame, tempo scaduto ad app chiusa, tocchi doppi. G il riposo di «Pausa» non è tempo di risposta. H quiz eliminato a metà e ripristinato.
Domande scritte qui (più materie), banca vera solo per la simulazione; nessuna AI."""
import copy, json, os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
srv, BASE = servi(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); URL = ruolo_url(BASE + 'index.html', 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
APRI = """async ([modo, dom, extra]) => { const s = { id: 'qr-prova', k: 1, n: 1, titolo: 'Prova', tipo: 'P', problemi: false, pagine: '', quizFile: '' }, p = { tipo: 'step', id: 'qr', step: 0, titolo: '', aggiornato: '', risorse: { libri: {}, quiz: {} }, materie: [] };
  await QuizApp.apri(p, 'B', 'Prova', s, () => dom, { occh: 'x', titolo: 'Prova', modo, statiche: true, ...(extra || {}) }); }"""
def mc(i, sk='qr-prova'): return {'id': 'z%d' % i, 'sk': sk, 't': 'mcq', 'lv': 'Applicativo', 'q': 'Domanda %d?' % i, 'o': ['giusta%d' % i, 'b%d' % i, 'c%d' % i, 'd%d' % i], 'ew': ['no', 'no', 'no'], 'e': 'perché'}
def fi(i, a, q): return {'id': 'f%d' % i, 'sk': 'qr-prova', 't': 'fill', 'lv': 'Completamento', 'q': q, 'a': a, 'show': a[0], 'e': 'perché'}
ULT = "() => Stato.tutti('quizsessione').sort((a, b) => b.updatedAt - a.updatedAt)[0]"
SESS = "() => { const r = (" + ULT + ")(); return { p: r.stato.P.map(x => [x.d.id, x.picked, x.risposta, x.ok]), cur: r.stato.cur, finito: r.stato.finito, cert: r.stato.P[r.stato.cur]?.cert }; }"
STQ = "() => Stato.tutti('statq').filter(x => !x.deleted).map(x => [x.n, x.ok, x.esito, x.neuro?.ultimoCaso])"
SIM = "() => Stato.tutti('simulazione').filter(x => !x.deleted).map(x => x.pct)"
def giro(pg): pg.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
with sync_playwright() as p:
    b = p.chromium.launch()
    def nuova():   # una app aperta alla volta
        for v in b.contexts: v.close()
        c = b.new_context(bypass_csp=True, viewport={'width': 1180, 'height': 820}, locale='it-IT', service_workers='block'); pg = c.new_page(); pg.on('pageerror', lambda e: ok(False, 'errore di pagina ' + str(e)[:160])); pg.goto(URL); pg.wait_for_selector('.tabbar'); return pg
    def apri(pg, modo, dom, extra=None): pg.evaluate(APRI, [modo, dom, extra]); pg.wait_for_selector('.qz-strumenti'); giro(pg)
    def risultato(pg): pg.click('[data-az=avanti]'); pg.wait_for_selector('.qz-punti')
    def riapri(pg, n):   # app riavviata, poi «Riprendi»; atteso il salvataggio
        pg.wait_for_function("() => [...document.querySelectorAll('.qz-strumenti [role=status]')].some(x => x.textContent === 'Salvato')"); pg.reload(); pg.wait_for_selector('.tabbar')
        pg.evaluate("async () => { await caricaChunk('quiz-sessione.js', () => typeof SessioneQuiz !== 'undefined'); await SessioneQuiz.riprendi((" + ULT + ")().id); }"); pg.wait_for_selector(n)

    # A
    for modo, nome, tasti in (('esame', 'Calcolo', ['3', '1', 'c', 'ArrowRight']), ('neuro', 'Calcolo', ['3', 'c', 'ArrowRight']), ('esame', 'Note rapide', ['b', 'ArrowRight'])):
        pg = nuova(); apri(pg, modo, [mc(1), mc(2)], {'strumenti': {'note': True, 'calcolo': True}}); pg.click('button[aria-label="%s"]' % nome); pg.wait_for_selector('.qz-pannello[open]')
        if nome == 'Calcolo': pg.wait_for_selector('.calc'); pg.click('.calc-tasto[aria-label="Azzera"]')
        else: pg.focus('.qz-pannello-testa button')
        for t in tasti: pg.keyboard.press(t)
        giro(pg); s = pg.evaluate(SESS); ok(all(x[1] is None and x[2] is None for x in s['p']) and s['cur'] == 0 and not s['cert'], 'A %s, pannello «%s»: i tasti %s non toccano la domanda (%s)' % (modo, nome, tasti, s))
        if nome == 'Calcolo': ok('3' in pg.inner_text('.calc'), 'A %s: la calcolatrice li riceve' % modo)
        pg.keyboard.press('Escape'); pg.wait_for_selector('.qz-pannello', state='detached'); pg.keyboard.press('3'); pg.keyboard.press('b'); giro(pg); s = pg.evaluate(SESS); ok(s['p'][0][1 if modo == 'neuro' else 2] == 1, 'A %s: chiuso il pannello i tasti rispondono di nuovo' % modo)

    # B: [domanda, chiavi, risposta, esito]; None = nessun voto, avviso
    casi = [('La massa in grammi è ……', ['5'], '5 g', True), ('La massa in grammi è ……', ['5'], '5 kg', False), ('La massa in grammi è ……', ['5'], '0,005 kg', True), ('La massa in grammi è ……', ['5'], '5 mg', False), ('La massa è …… g', ['5'], '5 g', True), ('La massa è …… mg', ['5'], '5 µg', False), ('La massa è …… g', ['5'], '5 s', False),
            ('Quanti kg sono 5000 g? ……', ['5'], '5 g', False), ('Quanti kg sono 5000 g? ……', ['5'], '5 kg', True), ('Il valore trovato è ……', ['5'], '5 g', None), ('Il valore trovato è ……', ['7'], '5 g', None), ('La concentrazione è …… M', ['5'], '5 M', True), ('La concentrazione è …… M', ['5'], '5 m', False), ('The speed is …… m/s', ['20'], '72 km/h', True),
            ('Accelerazione media in m/s²: ……', ['−2'], '-2 m/s2', True), ('Lavoro: …… N m', ['5'], '5 J', True), ('Temperatura: …… °C', ['25'], '25 °C', True), ('Temperatura: …… °C', ['25'], '25°C', True), ('Temperatura: …… °C', ['25'], '298,15 K', True), ('Il rendimento è …… %', ['12'], '12 %', True),
            ('The body has …… bones', ['206'], '206 bones', True), ('Il ciclo consuma …… ATP', ['2'], '2 atp', True), ('Il numero di passaggi è ……', ['1000'], '1.000', True), ('Il numero di passaggi è ……', ['1000', '1.000'], '1', False), ('Il numero di passaggi è ……', ['1.000'], '1000', True), ('Il numero di passaggi è ……', ['1.000'], '1', False), ('The value of the ratio is ……', ['1.000'], '1', True), ('The value of the ratio is ……', ['1.000'], '1000', False),
            ('Valore: ……', ['1.000'], '1', False), ('Valore: ……', ['1.000'], '1000', False), ('Valore: ……', ['1.000'], '1.000', True), ('Il numero di passaggi è ……', ['1'], '1.000', False), ('Il numero di passaggi è ……', ['1500'], '1 500', True), ('The number of cells is ……', ['1500'], '1,500', True), ('Il punto è a …… °C', ['100.512', '100,512'], '100512', False), ('Il punto è a …… °C', ['100.512', '100,512'], '100,512', True),
            ('Il punto è a …… °C.', ['100.512', '100,512'], '100.512 °C', True), ('La quantità di moto è …… kg · m/s.', ['12'], '12 kg m/s', True), ('La quantità di moto è …… kg · m/s.', ['12'], '12 kg', False),
            ('Lavoro: …… J', ['-30'], '−30', True), ('Si moltiplica per ……', ['1/2'], '0,5', True), ('Si moltiplica per ……', ['0,5'], '1/2', True), ('Riduci la frazione: ……', ['1/2'], '2/4', False), ('Forza in dyne: ……', ['2e5'], '2·10⁵', True), ('Forza: ……', ['200000'], '2x10^5', True), ('Forza: ……', ['103'], '10³', False), ('Fattore: ……', ['1000'], '10³', True),
            ('Formula dell’acqua: ……', ['H2O'], 'H₂O', True), ('Formula dell’acqua: ……', ['H₂O'], 'h2o', True), ('Lo ione è ……', ['Ca²⁺'], 'Ca2+', True), ('Lo ione è ……', ['Na+'], 'Na-', False), ('Lo ione è ……', ['H⁺'], 'H', False), ('Il gas è ……', ['CO'], 'Co', False), ('Il gas è ……', ['CO'], 'co', True), ('Il genotipo è ……', ['Aa'], 'aa', False), ('Il genotipo è ……', ['Aa'], 'Aa', True), ('La molecola è ……', ['ATP'], 'Atp', True),
            ('Velocità: ……', ['3,5 m/s'], '3.5m/s', True), ('Velocità: ……', ['3,5 m/s'], '3.5 km/s', False), ('Velocità: ……', ['10 m/s'], '36 km/h', True), ('Velocità in m/s: ……', ['3,5 m/s'], '3,5', True), ('Velocità: ……', ['3,5 m/s'], '3,5', False), ('Divisione: ……', ['mitosi'], 'Mitosì', True), ('Divisione: ……', ['mitosi'], 'meiosi', False), ('Le ere: ……', ['5'], '5-6', False),
            ('Il pH vale ……', ['7'], '7,0', True), ('Il pH vale ……', ['7'], '70', False), ('Frazione: ……', ['0,5'], '.5', True), ('Rapporto: ……', ['5'], '5/0', False), ('Costante: ……', ['0.512'], '0,512', True), ('Costante: ……', ['0.512'], '512', False),
            # nomi che cominciano con una cifra (trovati da D): le maiuscole non contano, tranne tra due unità diverse
            ('Il recettore è ……', ['5-HT2A'], '5-ht2a', True), ('I ribosomi batterici sono ……', ['70S'], '70s', True), ('La subunità minore è ……', ['30S'], '30s', True), ('Il metabolita è ……', ['2,3-BPG'], '2,3-bpg', True), ('La forma attiva è ……', ['1,25-diidrossicolecalciferolo'], '1,25-Diidrossicolecalciferolo', True), ('Il pigmento è ……', ['11-cis-retinale'], '11-Cis-retinale', True),
            ('Il cariotipo è ……', ['47,XXY'], '47,xxy', True), ('Il cariotipo è ……', ['47,XXY'], '47,xyy', False), ('Il corredo è ……', ['2n'], '2N', True), ('The untranslated end is the ……', ["3' UTR"], "3' utr", True), ('Il recettore è ……', ['5-HT2A'], '5-ht2c', False), ('Dose: ……', ['5 mg'], '5 Mg', False), ('Dose: ……', ['5mg'], '5Mg', False), ('Potenza: ……', ['5 MW'], '5 mW', False), ('Concentrazione: ……', ['5 M'], '5 m', False), ('Dose: ……', ['5 mg'], '5 MG', True),
            # l'unità scritta come nella domanda, o i gradi detti a parole
            ('La temperatura è …… °C', ['37'], '37 gradi', True), ('La temperatura è …… °C', ['37'], '37 C', True), ('The temperature is …… °C', ['37'], '37 degrees', True), ('La temperatura è …… °F', ['98'], '98 C', False), ('La dose è …… mg al giorno', ['100'], '100 mg', True), ('La dose è …… mg al giorno', ['100'], '100 g', False), ('Il sodio è …… mEq/l', ['140'], '140 mEq/l', True), ('La frequenza è …… atti/min', ['16'], '16 atti/min', True), ('La dose è …… UI/kg', ['80'], '80 UI/kg', True),
            ('La frequenza è …… battiti al minuto (bpm)', ['70'], '70 bpm', True), ('Il globulo misura …… micron', ['7'], '7 micron', True), ('Il momento è …… N m', ['5'], '5 N', False), ('Il simbolo è ……', ['Cu'], 'CU', True), ('Il simbolo è ……', ['In'], 'IN', True), ('Il simbolo è ……', ['Co'], 'CO', False), ('La pressione è ……', ['120/80'], '1,5', False), ('La pressione è ……', ['120/80'], '120 / 80', True), ('In 2 litri ci sono …… ml', ['2000'], '2.000 ml', True), ('Il risultato è ……', ['-5'], '- 5', True), ('Il processo si chiama ……', ['mitosi'], 'mitosi .', True)]
    def scrivi(pg, k): pg.fill('#qz-ans', casi[k][2]); pg.click('.qz-fill button[type=submit]'); giro(pg)
    pg = nuova(); male = []
    for k, (q, a, v, atteso) in enumerate(casi):
        apri(pg, 'esame', [fi(k, a, q)]); scrivi(pg, k); avv = 'solo il numero' in (pg.text_content('#avvisi') or ''); pg.click('.qz-nav [data-az=avanti]')
        if atteso is None:
            giro(pg)
            if pg.evaluate(SESS)['finito']: male.append((a[0], v, 'consegnata con l’unità di troppo'))
        elif avv: male.append((a[0], v, 'avviso, ma si poteva giudicare'))
        else:
            pg.wait_for_selector('.qz-punti'); r = pg.evaluate(SESS)['p'][0]
            if r[3] is not atteso: male.append((a[0], v, r[3]))
        if atteso is None and not avv: male.append((a[0], v, 'nessun avviso'))
        pg.evaluate("() => { document.querySelectorAll('.visore .visore-testa .btn-testo').forEach(x => x.click()); document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove()); }"); pg.wait_for_selector('.visore', state='detached')
    ok(not male, 'B %d risposte coi numeri giudicate bene; sbagliate: %s' % (len(casi), male))
    pg = nuova(); apri(pg, 'neuro', [fi(0, ['5'], 'Il valore trovato è ……'), mc(1)])
    q0 = pg.evaluate("() => (" + ULT + ")().stato.P.findIndex(x => x.d.id === 'f0')"); [pg.click('[data-az=avanti]') for _ in range(q0)]; pg.click('[data-cert="3"]'); pg.fill('#qz-ans', '5 kg'); pg.click('.qz-fill button[type=submit]'); giro(pg); ok(pg.evaluate(STQ) == [] and pg.input_value('#qz-ans') == '5 kg', 'B in allenamento: con l’unità non chiesta nessun voto, la risposta resta lì (%s)' % pg.evaluate(STQ))
    if pg.is_enabled('#qz-ans'): pg.fill('#qz-ans', '5'); pg.click('.qz-fill button[type=submit]'); giro(pg)
    ok(pg.input_value('#qz-ans') == '5' and [x[:2] for x in pg.evaluate(STQ)] == [[1, 1]], 'B tolta l’unità: giusta')

    # C
    def scambia(pg, scelta): pg.click('[data-az=modifica]'); pg.wait_for_selector('.ed-opz input'); pg.evaluate("s => { const i = [...document.querySelectorAll('.ed-opz input')], k = i.findIndex(x => x.value === s), g = i[0].value; i[0].value = s; i[k].value = g; }", scelta); pg.locator('.foglio-testa .btn-testo.forte').click(); pg.wait_for_selector('.foglio-sfondo', state='detached'); giro(pg)
    TESTO = "() => { const b = document.querySelector('.qz-opz-b.ok'), t = [...document.querySelectorAll('.qz-opz-b')].find(x => /la tua risposta/.test(x.textContent)); return [b.querySelector('span:nth-child(2)').firstChild.textContent, t ? 'sbagliata' : 'giusta']; }"
    for riavvio in (False, True):
        pg = nuova(); apri(pg, 'neuro', [mc(1), mc(2)]); pg.click('[data-cert="3"]'); sc = pg.evaluate("() => { const x = [...document.querySelectorAll('.qz-opz-b')].find(x => !/giusta/.test(x.textContent)); const t = x.children[1].textContent; x.click(); return t; }"); giro(pg); ok([x[:2] for x in pg.evaluate(STQ)] == [[1, 0]], 'C prima: sbagliata')
        if riavvio: riapri(pg, '.qz-verdetto')
        scambia(pg, sc); s = pg.evaluate(SESS); st = pg.evaluate(STQ); n = 'dopo un riavvio' if riavvio else 'subito'
        ok([x[3] for x in s['p'] if x[1] is not None] == [True] and 'Corretto' in pg.inner_text('.qz-verdetto') and pg.evaluate(TESTO) == [sc, 'giusta'], 'C chiave corretta %s: la risposta diventa giusta (%s, %s)' % (n, s['p'], pg.evaluate(TESTO)))
        ok(len(st) == 1 and st[0][:3] == [1, 1, True] and st[0][3] != 'illusione_competenza', 'C %s: una risposta sola nelle statistiche, giusta, e niente «illusione» nei ripassi (%s)' % (n, st))
    pg = nuova(); apri(pg, 'neuro', [mc(1), mc(2)]); pg.click('[data-cert="3"]'); sc = pg.evaluate("() => { const x = [...document.querySelectorAll('.qz-opz-b')].find(x => !/giusta/.test(x.textContent)); const t = x.children[1].textContent; x.click(); return t; }"); pg.click('[data-az=modifica]'); pg.wait_for_selector('.ed-opz input')
    pg.evaluate("s => { const i = [...document.querySelectorAll('.ed-opz input')], k = i.findIndex(x => x.value === s); i[k].value = 'giusta1'; i[0].value = 'riscritta'; }", sc); pg.locator('.foglio-testa .btn-testo.forte').click(); pg.wait_for_selector('.foglio-sfondo', state='detached'); giro(pg); ok([x[:3] for x in pg.evaluate(STQ)] == [[1, 0, False]], 'C riscritto il testo che era stato scelto: il voto resta com’era')
    pg = nuova(); D = [mc(1), mc(2)]; D[0]['o'][0:2] = ['chiave sbagliata', 'quella vera']; pg.evaluate("d => Stato.salva({ id: 'qc-voto', type: 'qcreato', updatedAt: 0, titolo: 'Q', materia: 'Storia', argomento: 'x', cosa: 'mcq', fonti: [], creato: '2026-12-20', modelli: [], scartate: 0, domande: d }, true)", [{**x, 'sk': 'qc-voto'} for x in D])
    DA = "async () => { const q = Stato.prendi('qc-voto'); await QuizApp.apri({ tipo: 'step', id: 'qr', step: 0, titolo: '', aggiornato: '', risorse: { libri: {}, quiz: {} }, materie: [] }, 'B', 'Prova', { id: 'qc-voto', k: 1, n: 1, titolo: 'Q', tipo: 'P', problemi: false, pagine: '', quizFile: '' }, () => q.domande, { occh: 'x', titolo: 'Q', modo: 'esame', statiche: true }); }"
    pg.evaluate(DA); pg.wait_for_selector('.qz-strumenti'); giro(pg); k = pg.evaluate("() => (" + ULT + ")().stato.P.findIndex(x => x.d.id === 'z1')"); [pg.click('[data-az=avanti]') for _ in range(k)]; pg.locator('.qz-opz-b', has_text='quella vera').click(); giro(pg); pg.evaluate("() => document.querySelector('.visore-testa .btn-testo').click()"); pg.wait_for_selector('.visore', state='detached')
    pg.evaluate("() => { const q = Stato.prendi('qc-voto'); Stato.salva({ ...q, domande: q.domande.map(d => d.id === 'z1' ? { ...d, o: ['quella vera', 'chiave sbagliata', ...d.o.slice(2)] } : d) }, true); }")
    pg.evaluate(DA); pg.wait_for_selector('.qz-strumenti'); giro(pg); s = pg.evaluate("() => { const x = (" + ULT + ")().stato.P.find(x => x.d.id === 'z1'); return [x.d.o[0], x.d.o[x.ord[x.risposta]]]; }"); ok(s == ['quella vera', 'quella vera'], 'C corretta a quiz chiuso: la ripresa usa la chiave nuova e la scelta resta la stessa (%s)' % s)

    # C2 (trovato da D): dopo questa risposta la domanda è stata rifatta, su un altro dispositivo o in un altro quiz. Correggere la chiave cambia il voto di questa; i ripassi fatti dopo restano e la data si rigioca
    REC = "() => { const q = Stato.prendi('sq-z1'); return { n: q.n, ok: q.ok, log: (q.confidenceLog || []).length, esito: q.esito, neuro: JSON.stringify(q.neuro) }; }"
    # sei risposte vere sul telefono, nella mezz'ora dopo, sopra questa; poi l'unione
    ALTRO = "() => { const q = JSON.parse(JSON.stringify(Stato.prendi('sq-z1'))); for (let i = 1; i <= 6; i++) Rigioco.segna(q, 'telefono', { ts: new Date(Date.now() + i * 300000).toISOString(), corretto: true, livelloCertezza: 3, tempoRispostaMs: 9000 }, ''); q.updatedAt += 1000; Stato.unisci([q]); }"
    # il ripasso atteso, calcolato a parte: tutto il registro da zero, con i voti che ci sono scritti
    DAZERO = "() => JSON.stringify(Stato.prendi('sq-z1').confidenceLog.reduce((n, t) => { const g = ymd(new Date(t.ts)), p = Neuro.pianifica(n, t.livelloCertezza, t.corretto, g, Ripassi.ritenzione(g)); delete p.contrastivo; delete p.rimando; return p; }, undefined))"
    def pari(pg, r): return json.loads(r['neuro']) == json.loads(pg.evaluate(DAZERO))
    def sbaglia(pg): vaia(pg, 'z1'); pg.click('[data-cert="3"]'); t = pg.evaluate("() => { const x = [...document.querySelectorAll('.qz-opz-b')].find(x => !/giusta/.test(x.textContent)); const t = x.children[1].textContent; x.click(); return t; }"); giro(pg); return t
    def vaia(pg, i):
        for _ in range(pg.evaluate("i => (" + ULT + ")().stato.P.findIndex(x => x.d.id === i)", i)): pg.click('[data-az=avanti]')
    for riavvio in (False, True):
        pg = nuova(); apri(pg, 'neuro', [mc(1), mc(2)]); sc = sbaglia(pg)
        if riavvio: riapri(pg, '.qz-verdetto')
        pg.evaluate(ALTRO); p0 = pg.evaluate(REC); scambia(pg, sc); p1 = pg.evaluate(REC); n = 'dopo un riavvio' if riavvio else 'subito'
        ok(p0['n'] == 7 and p0['log'] == 7 and {**p1, 'neuro': 0} == {**p0, 'ok': 7, 'neuro': 0} and pari(pg, p1) and json.loads(p1['neuro'])['reps'] == 7 and p1['neuro'] != p0['neuro'], 'C2 rifatta sul telefono, chiave corretta %s: una giusta in più, i 7 tentativi restano, il ripasso è quello della chiave giusta (%s → %s)' % (n, p0, p1)); ok('Corretto' in pg.inner_text('.qz-verdetto'), 'C2 %s: a schermo la risposta è giusta' % n)
        scambia(pg, 'giusta1'); p2 = pg.evaluate(REC); ok(p2 == p0, 'C2 %s: rimessa la chiave di prima, tutto come prima (%s)' % (n, p2))
    pg = nuova(); apri(pg, 'neuro', [mc(1), mc(2)]); sc = sbaglia(pg); primo = pg.evaluate("() => (" + ULT + ")().id"); pg.evaluate("() => document.querySelector('.visore-testa .btn-testo').click()"); pg.wait_for_selector('.visore', state='detached')
    apri(pg, 'neuro', [mc(1), mc(3)]); vaia(pg, 'z1'); pg.click('[data-cert="3"]'); pg.locator('.qz-opz-b', has_text='giusta1').click(); giro(pg); p0 = pg.evaluate(REC); pg.evaluate("() => document.querySelector('.visore-testa .btn-testo').click()"); pg.wait_for_selector('.visore', state='detached')
    pg.evaluate("id => SessioneQuiz.riprendi(id)", primo); pg.wait_for_selector('.qz-verdetto'); giro(pg); scambia(pg, sc); p1 = pg.evaluate(REC); ok(p0['log'] == 2 and {**p1, 'neuro': 0} == {**p0, 'ok': p0['ok'] + 1, 'neuro': 0} and pari(pg, p1), 'C2 rifatta in un altro quiz: nessun tentativo in più, ripasso della chiave giusta (%s → %s)' % (p0, p1))

    # C3 (domanda di B): la risposta sul telefono è PRECEDENTE e arriva dopo, con l'unione. Il ripasso nasce da questa: chiave corretta, va rifatto (una carta sbagliata non resta lontana mesi)
    PRIMA = "() => Stato.salva({ id: 'sq-z1', type: 'statq', updatedAt: 0, sk: 'x', n: 5, ok: 5, ultima: '2026-12-01', esito: true, c: { casa: { n: 5, ok: 5, xn: 0, xok: 0 } }, neuro: { iv: 40, ease: 2.5, due: '2026-12-24', reps: 5, ultimoCaso: 'padronanza', d: 4, s: 40, ultimo: '2026-11-14' }, confidenceLog: [{ ts: '2026-11-14T10:00:00.000Z', corretto: true, livelloCertezza: 3, tempoRispostaMs: 9000 }] }, true)"
    TEL = "() => { const q = Stato.prendi('sq-z1'); Stato.unisci([{ ...q, updatedAt: q.updatedAt - 3600000, c: { casa: q.c.casa, telefono: { n: 1, ok: 1, xn: 0, xok: 0 } }, neuro: { ...q.neuro, due: '2027-02-02' }, confidenceLog: [] }]); }"
    def giustaz(pg): vaia(pg, 'z1'); pg.click('[data-cert="3"]'); pg.locator('.qz-opz-b', has_text='giusta1').click(); giro(pg)
    esiti = {}
    for tel in (False, True):
        pg = nuova(); pg.evaluate(PRIMA); apri(pg, 'neuro', [mc(1), mc(2)]); giustaz(pg)
        if tel: pg.evaluate(TEL); ok(pg.evaluate(REC)['n'] == 7, 'C3 la risposta del telefono è arrivata')
        a = json.loads(pg.evaluate(REC)['neuro'])['due']; altra = pg.evaluate("() => (" + ULT + ")().stato.P.find(x => x.d.id === 'z1').d.o[1]"); scambia(pg, altra); r = pg.evaluate(REC); esiti[tel] = json.loads(r['neuro']); print('  C3', tel, a, '→', esiti[tel]['due'])
        ok(not r['esito'] and esiti[tel]['reps'] == 0 and r['log'] == 2, 'C3 telefono=%s: ora sbagliata, il ripasso riparte (%s)' % (tel, r))
    ok(esiti[True] == esiti[False], 'C3 stesso ripasso con e senza la risposta del telefono (%s)' % esiti)
    # dopo, la stessa domanda senza dire la certezza: cambia l'ultimo esito, non il ripasso, che nasce ancora dalla prima
    pg = nuova(); pg.evaluate(PRIMA); apri(pg, 'neuro', [mc(1), mc(2)]); giustaz(pg); pg.evaluate("() => { const q = Stato.prendi('sq-z1'); Rigioco.segna(q, 'telefono', { ts: '2026-12-31T10:00:00.000Z', corretto: true, tempoRispostaMs: 9000 }, ''); Stato.salva(q, true); }")
    altra = pg.evaluate("() => (" + ULT + ")().stato.P.find(x => x.d.id === 'z1').d.o[1]"); scambia(pg, altra); r = pg.evaluate(REC); ok(r['esito'] and json.loads(r['neuro']) == esiti[False] and r['log'] == 2 and (r['n'], r['ok']) == (7, 6), 'C3 rifatta dopo senza certezza: l’ultimo esito resta, il ripasso si rifà (%s)' % r)

    # D
    def sim():
        pg = nuova(); pg.wait_for_function("() => !!trovaScheda('C-3.1.1-1')"); pg.evaluate("""async () => { const B = await Banca.carica(3); for (const m of ['C', 'B', 'F']) { const id = Object.keys(B.schede).find(k => k[0] === m && trovaScheda(k) && B.domande.filter(d => d.sk === k).length >= 6); if (id) Studio.segna(id, { fatta: true, data: '2026-11-20', punteggio: 70 }); } await caricaMotoreStudio(); }""")
        pg.evaluate("() => { void ComponiQuiz.avvia({ tipo: 'cumulativo', materie: [], n: 3, esame: true, minuti: 5, piano: 'gen-prova', voce: 'SIM-1', titolo: 'Simulazione 1' }); }"); pg.wait_for_selector('.qz-domanda'); pg.wait_for_selector('.misto-tempo'); giro(pg); return pg
    def rispondi(pg, g):
        t = pg.evaluate("g => { const r = (" + ULT + ")().stato, x = r.P[r.cur]; if (x.d.t === 'mcq') { document.querySelectorAll('.qz-opz-b')[g ? x.ord.indexOf(0) : x.ord.findIndex(y => y > 0)].click(); return ''; } return g ? x.d.a[0] : 'zzz'; }", g)
        if t: pg.fill('#qz-ans', t); pg.click('.qz-fill button[type=submit]')
        giro(pg)
    def finisci(pg, es):
        for i, g in enumerate(es): rispondi(pg, g); pg.click('[data-az=avanti]') if i < len(es) - 1 else risultato(pg)
        pg.wait_for_selector('.misto-riga'); giro(pg)
    pg = sim(); finisci(pg, [True, False, False]); ok(pg.evaluate(SIM) == [33], 'D simulazione nello storico'); a = pg.locator('#avvisi .avviso', has_text='Quiz salvato'); a.wait_for(); a.click(); giro(pg); ok(pg.evaluate(SIM) == [], 'D «Annulla»: la simulazione sparisce dallo storico (%s)' % pg.evaluate(SIM))
    pg = sim(); finisci(pg, [True, False, False]); pg.click('[data-az=errori]'); pg.wait_for_selector('.qz-domanda'); rispondi(pg, True); riapri(pg, '.qz-domanda'); pg.click('[data-az=avanti]'); rispondi(pg, True); risultato(pg); pg.wait_for_selector('.misto-riga'); giro(pg); ok(pg.evaluate(SIM) == [33], 'D errori rifatti dopo un riavvio: nello storico resta solo la simulazione vera (%s)' % pg.evaluate(SIM))

    # E
    pg = nuova(); apri(pg, 'neuro', [mc(i) for i in range(1, 12)]); pg.evaluate("() => { const n = Date.now; window.__p = 0; Date.now = () => n() + __p; }")
    for k in range(10):
        pg.evaluate("k => { __p += k < 5 ? 20000 : 500; }", k); pg.click('[data-cert="2"]'); rispondi(pg, True)
        stanco = pg.locator('[data-az=chiudisess]').count() == 1
        if stanco: break
        pg.click('[data-az=avanti]')
    ok(stanco, 'E l’avviso di stanchezza compare')
    pg.click('[data-az=chiudisess]'); giro(pg); ok(pg.locator('dialog.dialogo-sfondo[open]').count() == 1 and not pg.evaluate(SESS)['finito'], 'E dopo %d risposte «Chiudi la sessione» chiede prima' % (k + 1))
    pg.get_by_role('button', name='Torna al quiz').click(); giro(pg); ok(pg.locator('.qz-domanda').count() == 1 and not pg.evaluate(SESS)['finito'], 'E «Torna al quiz»: si continua')
    pg.click('[data-az=chiudisess]'); giro(pg); ok('errate' not in pg.inner_text('dialog.dialogo-sfondo[open]'), 'E non dice che contano come errate'); pg.get_by_role('button', name='Vedi il risultato').click(); pg.wait_for_selector('.qz-punti')
    ok(pg.inner_text('.qz-punti').replace(' ', '') == '%d/%d' % (k + 1, k + 1), 'E il voto è sulle %d risposte date (%s)' % (k + 1, pg.inner_text('.qz-punti')))
    pg.click('[data-az=tutto]'); pg.wait_for_selector('.qz-domanda'); ok(pg.locator('.qz-metro span').count() == 11, 'E «Rifai tutto» le ripropone tutte')
    # E2: su una scheda della banca, già studiata e con un ripasso in programma
    STATO = "() => { const t = trovaScheda('C-3.1.1-1'), p = Studio.prog(t.s.id) || {}, m = Stato.prendi('mem-sub-' + t.k) || {}; return { punteggio: p.punteggio, data: p.data, due: m.due, n: m.n, nota: p.nota || '', concetti: Stato.tutti('memoria').filter(x => String(x.er || '').startsWith('con:') && !x.deleted).length }; }"
    def scheda(chiudi):
        pg = nuova(); pg.wait_for_function("() => !!trovaScheda('C-3.1.1-1')"); pg.evaluate("async () => { await caricaMotoreStudio(); const t = trovaScheda('C-3.1.1-1'); for (const x of Studio.schedeDi(t.pk.materie.flatMap(m => m.sottostep).find(s => s.k === t.k))) Studio.segna(x.id, { fatta: true, data: '2026-11-20', punteggio: 70 }); }"); prima = pg.evaluate(STATO)
        pg.evaluate("() => { const n = Date.now; window.__p = 0; Date.now = () => n() + __p; const t = trovaScheda('C-3.1.1-1'); void QuizApp.apri(t.pk, t.m, t.micro, t.s, undefined, { modo: 'neuro' }); }"); pg.wait_for_selector('.qz-domanda'); giro(pg); tot = pg.evaluate("() => (" + ULT + ")().stato.P.length")
        for k in range(tot):
            pg.evaluate("k => { __p += k < 5 ? 20000 : 500; }", k); pg.evaluate("() => document.querySelector('[data-cert=\"2\"]')?.click()"); rispondi(pg, True)
            stanco = pg.locator('[data-az=chiudisess]').count() == 1
            if chiudi and stanco: break
            pg.click('[data-az=avanti]') if k < tot - 1 else risultato(pg)
        if chiudi: pg.click('[data-az=chiudisess]'); pg.get_by_role('button', name='Vedi il risultato').click()
        pg.wait_for_selector('.qz-punti'); giro(pg); pg.wait_for_function("() => Stato.tutti('quizesito').some(x => String(x.id).startsWith('qfine-'))"); return prima, pg.evaluate(STATO), k + 1, tot, pg.locator('.qz-solido').count()
    p0, p1, fatte, tot, solido = scheda(True); ok(fatte < tot and [p1[x] for x in ('punteggio', 'data', 'due', 'n')] == [p0[x] for x in ('punteggio', 'data', 'due', 'n')] and p0['due'], 'E2 chiusa dopo %d risposte giuste su %d: punteggio, data e ripasso della scheda restano (%s → %s)' % (fatte, tot, p0, p1))
    ok('%d/%d' % (fatte, fatte) in p1['nota'] and p1['concetti'] > 0, 'E2 le risposte date contano per i loro concetti, e resta una nota (%s)' % p1['nota']); ok(solido == 0, 'E2 non dice «Tutto solido»')
    p0, p1, fatte, tot, solido = scheda(False); ok(fatte == tot and p1['punteggio'] == 100 and p1['due'] > p0['due'], 'E2 controprova, quiz finito: il punteggio diventa 100 e il ripasso si sposta (%s → %s)' % (p0, p1))

    # F Esame: la risposta cambiata, il giro fra le domande, un riavvio
    def tocca(pg, k): pg.locator('.qz-opz-b').nth(k).click()
    pg = nuova(); apri(pg, 'esame', [mc(1), mc(2), fi(3, ['10'], 'Quanto fa? ……')]); vaia(pg, 'z1'); tocca(pg, 0); tocca(pg, 2); giro(pg)
    X = "i => (" + ULT + ")().stato.P.find(x => x.d.id === i)"; scelta = pg.evaluate(X, 'z1'); ok(scelta['risposta'] == 2, 'F vale l’ultima opzione toccata (%s)' % scelta['risposta'])
    riapri(pg, '.qz-domanda'); ok(pg.evaluate(X, 'z1')['risposta'] == 2 and pg.evaluate(STQ) == [], 'F dopo il riavvio la risposta resta e niente è ancora contato')
    # F tempo scaduto ad app chiusa, con una risposta aperta ancora da votare: il voto resta da dare, anche dopo un altro riavvio, e conta una volta
    AP = {'id': 'ra', 'sk': 'qr-prova', 't': 'risposta_aperta_rubrica', 'lv': 'Problema', 'q': 'Spiega la mitosi.', 'rubricaPunti': ['quattro fasi', 'due cellule'], 'show': 'quattro fasi, due cellule', 'e': 'x'}
    pg = nuova(); apri(pg, 'esame', [mc(1), AP], {'limite': pg.evaluate('Date.now()') + 120000}); vaia(pg, 'z1'); rispondi(pg, True); vaia2 = pg.evaluate("() => { const s = (" + ULT + ")().stato; return s.P.findIndex(x => x.d.id === 'ra') - s.cur; }"); pg.click('[data-az=%s]' % ('avanti' if vaia2 > 0 else 'prec')); pg.fill('#qz-ans', 'quattro fasi e due cellule'); giro(pg)
    pg.wait_for_function("() => (" + ULT + ")().stato.P.some(x => /quattro/.test(JSON.stringify(x.risposta || x.bozza || '')))")
    pg.context.add_init_script("{ const n = Date.now; Date.now = () => n() + 600000; }")
    for giri in (1, 2): riapri(pg, '[data-voto]'); ok(len(pg.evaluate(STQ)) == 1, 'F tempo scaduto, riapertura %d: contata solo la domanda già giudicabile' % giri)
    pg.click('[data-voto="1"]'); pg.wait_for_selector('.qz-punti'); ok(pg.inner_text('.qz-punti').replace(' ', '') == '2/2' and [x[:2] for x in pg.evaluate(STQ)] == [[1, 1], [1, 1]], 'F voto dato: 2 su 2, ognuna contata una volta (%s)' % pg.evaluate(STQ))
    # F tocchi doppi: una risposta, un risultato
    pg = nuova(); apri(pg, 'neuro', [mc(1)]); pg.click('[data-cert="2"]'); pg.evaluate("() => { const b = document.querySelectorAll('.qz-opz-b'); b[0].click(); b[1].click(); b[0].click(); }"); pg.evaluate("() => { const a = document.querySelector('[data-az=avanti]'); a.click(); a.click(); a.click(); }"); pg.wait_for_selector('.qz-punti'); giro(pg)
    ok([x[0] for x in pg.evaluate(STQ)] == [1] and pg.evaluate("() => Stato.tutti('quizesito').length") <= 1, 'F tocchi doppi: contata una volta (%s)' % pg.evaluate(STQ))

    # G «Pausa 3 minuti»: il riposo non è tempo di risposta
    MS = "() => (" + ULT + ")().stato.P.map(x => x.ms || 0)"
    for riposo, lettura in ((180000, 7000), (60000, 7000), (400000, 0)):
        pg = nuova(); apri(pg, 'neuro', [mc(i) for i in range(1, 12)]); pg.evaluate("() => { const n = Date.now; window.__p = 0; Date.now = () => n() + __p; }")
        for k in range(10):
            pg.evaluate("k => { __p += k < 5 ? 20000 : 500; }", k); pg.click('[data-cert="2"]'); rispondi(pg, True); stanco = pg.locator('[data-az=pausa]').count() == 1; pg.click('[data-az=avanti]')
            if stanco: break
        pg.evaluate("() => { __p += 4000; }"); pg.click('[data-az=pausa]'); ok(stanco and pg.locator('.qz-fatica').count() == 0, 'G «Pausa» chiude l’avviso'); pg.evaluate("r => { __p += r; }", riposo)
        if lettura: pg.locator('.qz-domanda').click(); pg.evaluate("l => { __p += l; }", lettura)
        pg.click('[data-cert="2"]'); rispondi(pg, True); ms = pg.evaluate(MS)[k + 1]; atteso = 4000 + lettura + max(0, riposo - 180000); ok(atteso <= ms < atteso + 3000, 'G riposo di %d s e %d s di lettura: tempo della domanda %d ms, atteso circa %d' % (riposo / 1000, lettura / 1000, ms, atteso))

    # H quiz creato in app, eliminato a metà e poi ripristinato dalla copia del giorno
    pg = nuova(); pg.evaluate("d => Stato.salva({ id: 'qc-e', type: 'qcreato', updatedAt: 0, titolo: 'Quiz da eliminare', materia: 'Storia', argomento: 'x', cosa: 'mcq', fonti: [], creato: '2026-12-20', modelli: [], scartate: 0, domande: d }, true)", [mc(i, 'qc-e') for i in (1, 2, 3)])
    pg.evaluate("async () => { await ArchivioQuiz.migra(); await caricaChunk('strumenti-quiz.js', () => typeof CreaQuiz !== 'undefined'); CreaQuiz.apri(Stato.prendi('qc-e'), () => {}); }"); pg.wait_for_selector('.qz-domanda'); giro(pg); pg.evaluate("() => document.querySelector('[data-cert=\"2\"]')?.click()"); rispondi(pg, True)
    pg.evaluate("() => document.querySelector('.visore-testa .btn-testo').click()"); pg.wait_for_selector('.visore', state='detached'); pg.evaluate("async () => { await Stato.scritto(); await CopieLocali.giornaliera(); }")
    def oggi(): pg.reload(); pg.wait_for_selector('.tabbar'); giro(pg); return 'Riprendi quiz · Quiz da eliminare' in pg.inner_text('main')
    ok(oggi(), 'H quiz a metà: Oggi offre «Riprendi quiz»'); pg.evaluate("async () => { Stato.elimina('qc-e'); await ArchivioQuiz.migra(); await Stato.scritto(); }")
    ok(not oggi() and pg.evaluate("() => Stato.tutti('quizsessione').filter(x => !x.deleted).length") == 1, 'H quiz eliminato: niente «Riprendi», la sessione resta')
    n = pg.evaluate("async () => { const [r] = await CopieLocali.daRipristinare((await CopieLocali.elenco())[0]), n = Stato.unisci(r, 'mancanti'); await ArchivioQuiz.migra(); await Stato.scritto(); return n; }")
    ok(oggi() and pg.evaluate("() => Stato.prendi('qc-e').domande.map(d => d.o[0])") == ['giusta1', 'giusta2', 'giusta3'], 'H ripristinato (%d elementi): le 3 domande e «Riprendi quiz» tornano, anche dopo il riavvio' % n)
    b.close()
srv.shutdown(); print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(1 if err else 0)
