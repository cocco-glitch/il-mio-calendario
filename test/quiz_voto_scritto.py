"""Il voto delle risposte scritte (24/12/2026): la parte B di quiz_voto.py, da sola perché con quella superava i 120 s del pre-push. Difetti riprodotti prima di correggerli.
- completamento: la stessa quantità scritta in modi diversi è giusta (1 500, −5, 1/2, 2·10⁵, 0,005 kg per 5 g); un'unità diversa da quella chiesta è sbagliata;
  se la domanda non dice l'unità non si dà il voto e si avvisa; «1.000» è mille in italiano e uno in inglese; pedici e apici non contano, ma 10³ non è 103;
  le maiuscole contano solo quando cambiano la cosa (CO/Co, Aa/aa, M/m).
Domande scritte qui (più materie); nessuna AI."""
import os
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
def giro(pg): pg.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
with sync_playwright() as p:
    b = p.chromium.launch()
    def nuova():   # una app aperta alla volta
        for v in b.contexts: v.close()
        c = b.new_context(bypass_csp=True, viewport={'width': 1180, 'height': 820}, locale='it-IT', service_workers='block'); pg = c.new_page(); pg.on('pageerror', lambda e: ok(False, 'errore di pagina ' + str(e)[:160])); pg.goto(URL); pg.wait_for_selector('.tabbar'); return pg
    def apri(pg, modo, dom, extra=None): pg.evaluate(APRI, [modo, dom, extra]); pg.wait_for_selector('.qz-strumenti'); giro(pg)
    def risultato(pg): pg.click('[data-az=avanti]'); pg.wait_for_selector('.qz-punti')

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
            # 24/12 sera: l'apostrofo curvo lo scrive da sola la tastiera dell'iPad; virgolette, trattino o spazio, spazi attorno ai segni e articolo non cambiano la risposta
            ('Si applica la ……', ["legge dell'azione di massa"], 'legge dell’azione di massa', True), ('This is ……', ['Hooke’s law'], "Hooke's law", True), ('La sintesi va in direzione ……', ["5'-3'"], '5′-3′', True), ('La sintesi va in direzione ……', ["5'-3'"], "3'-5'", False),
            ('Il processo è ……', ['mitosi'], '«mitosi»', True), ('Il processo è ……', ['mitosi'], '(mitosi)', True), ('Il reattivo è ……', ['(NH4)2SO4'], '(NH₄)₂SO₄', True), ('L’estremità è ……', ["5'"], "3'", False),
            ('Il recettore è ……', ['GABA-A'], 'GABA A', True), ('Il recettore è ……', ['GABA-A'], 'GABA B', False), ('Lo ione è ……', ['Cl-'], 'Cl', False), ('La soglia è ……', ['p < 0,05'], 'p<0.05', True), ('La soglia è ……', ['p < 0,05'], 'p>0.05', False),
            ('Il processo è ……', ['mitosi'], 'la mitosi', True), ('Si chiama ……', ["l'inflazione"], 'inflazione', True), ('It is called ……', ['mitochondrion'], 'the mitochondrion', True), ('La tonalità è ……', ['La minore'], 'minore', False), ('The striated region is the ……', ['A band'], 'I band', False), ('Il processo è ……', ['mitosi'], 'la meiosi', False), ('L’articolo è ……', ['la'], 'il', False),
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
    b.close()
srv.shutdown(); print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(1 if err else 0)
