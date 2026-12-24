"""«Era giusta» nei quiz (24/12/2026, sì dell'utente): sotto un completamento segnato sbagliato, in Allenamento, la risposta scritta si segna giusta con un tocco.
- A parole: voto, statistiche e ripasso come se fosse stata giusta dall'inizio, e la prossima volta quella risposta vale; la domanda di partenza non si tocca. B «Annulla» rimette tutto.
- C numeri (chiave numerica, problema con calcolo): cambia solo il voto di quella volta. M vale per ogni valore, nella chiave o nella risposta: cifre ovunque, numeri a parole (italiano e inglese), numeri romani (trovato da D); e per due parole uguali a parte un prefisso di quantità, di verso o di contrario (bivalente e tetravalente); per due parole diverse di una serie chiusa (tempo, mesi, giorni, «both» e «neither»). Limite: «lunedì» e «il giorno dopo la domenica» vale solo quella volta. D doppio tocco.
- N «Annulla» non cancella la variante aggiunta intanto da un altro dispositivo (trovato da D). E riavvio a metà: il voto resta, «Annulla» funziona ancora.
- F dove il tasto non c'è: prima di rispondere, multiple, Esame, risposta che la domanda dice sbagliata. G due dispositivi: una correzione sola. H con «Modifica» in mezzo.
- L simboli: «mg» per «Mg» è giusto, con il suggerimento della maiuscola.
- I quiz creati in app: ciò che si corregge durante il quiz vale anche quando lo si rifà (prima si perdeva); se la domanda è stata riscritta dopo, vince la più nuova.
Domande scritte qui (più materie, italiano e inglese); nessuna AI."""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
srv, BASE = servi(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); URL = ruolo_url(BASE + 'index.html', 'owner')
FOTO = sys.argv[1] if len(sys.argv) > 1 else ''
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
def fi(i, a, q, **k): return {'id': 'eg-f%d' % i, 'sk': 'qc-eg', 't': 'fill', 'lv': 'Completamento', 'q': q, 'a': a, 'show': a[0], 'e': 'Perché è così.', **k}
MITOSI = fi(1, ['mitosi'], 'La divisione che dà due cellule uguali è la ……', ew=['«Meiosi» è la divisione dei gameti.'])
MC = {'id': 'eg-m', 'sk': 'qc-eg', 't': 'mcq', 'lv': 'Applicativo', 'q': 'Quale?', 'o': ['giusta', 'b', 'c', 'd'], 'ew': ['no', 'no', 'no'], 'e': 'perché'}
NUM = {'id': 'eg-n', 'sk': 'qc-eg', 't': 'fill', 'lv': 'Problema', 'q': 'Un corpo percorre 100 m in 5 s. Trova la velocità in m/s.', 'a': [], 'show': '20 m/s', 'e': '', 'ew': [],
       'num': {'dati': [{'n': 's', 'v': 100, 'u': 'm'}, {'n': 't', 'v': 5, 'u': 's'}], 'passi': [{'t': 'Dividi lo spazio per il tempo.', 'n': 'v', 'f': 's/t', 'u': 'm/s'}]}}
SQ = "id => { const q = Stato.prendi('sq-' + id); if (!q || q.deleted) return null; return JSON.stringify({ n: q.n, ok: q.ok, esito: q.esito, neuro: q.neuro || null, log: (q.confidenceLog || []).map(t => [t.corretto, t.livelloCertezza]) }); }"
MQ = "id => { const r = Stato.prendi('mq-' + id); return r && !r.deleted ? r.campi.a : null; }"
ERA, ANN = '[data-az=eragiusta]', '[data-az=eraannulla]'
def giro(pg): pg.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
with sync_playwright() as p:
    b = p.chromium.launch()
    def nuova(dom, w=1180, h=820, dsf=1):   # una app aperta alla volta
        for v in b.contexts: v.close()
        c = b.new_context(bypass_csp=True, viewport={'width': w, 'height': h}, device_scale_factor=dsf, locale='it-IT', service_workers='block'); pg = c.new_page(); pg.on('pageerror', lambda e: ok(False, 'errore di pagina ' + str(e)[:160])); pg.goto(URL); pg.wait_for_selector('.tabbar')
        pg.evaluate("d => Stato.salva({ id: 'qc-eg', type: 'qcreato', updatedAt: 0, titolo: 'Prova', materia: 'Biologia', argomento: 'x', cosa: 'mix', fonti: [], creato: '2026-12-20', modelli: [], scartate: 0, domande: d }, true)", dom); return pg
    def apri(pg, modo='neuro'): pg.evaluate("m => CreaQuiz.tentativo(CreaQuiz.tutti().find(r => r.id === 'qc-eg'), undefined, m, () => {})", modo); pg.wait_for_selector('.qz-strumenti'); giro(pg)
    def rispondi(pg, t, cert=3):
        if cert: pg.click('[data-cert="%d"]' % cert)
        pg.fill('#qz-ans', t); pg.click('.qz-fill button[type=submit]'); pg.wait_for_selector('.qz-verdetto'); giro(pg)
    def chiudi(pg):
        pg.click('.qz-nav [data-az=avanti]'); pg.wait_for_selector('.qz-punti'); n = pg.inner_text('.qz-punti'); pg.evaluate("() => { document.querySelectorAll('.visore .visore-testa .btn-testo').forEach(x => x.click()); document.querySelectorAll('.foglio-sfondo, #avvisi .avviso').forEach(x => x.remove()); }"); pg.wait_for_selector('.visore', state='detached'); return n.replace(' ', '').replace('\n', '')
    def salvato(pg): pg.wait_for_function("() => [...document.querySelectorAll('.qz-strumenti [role=status]')].some(x => x.textContent === 'Salvato')")
    def tocca(pg, sel):
        n = pg.locator(sel).count(); ok(n == 1, 'c’è il tasto ' + sel)
        if n == 1: pg.click(sel); pg.wait_for_selector(ANN if sel == ERA else ERA); giro(pg)
        return n == 1
    def vai(pg):   # le domande sono mescolate: fino al completamento
        for _ in range(pg.evaluate("() => Stato.tutti('quizsessione').sort((a, b) => b.updatedAt - a.updatedAt)[0].stato.P.findIndex(x => x.d.id === 'eg-f1')")): pg.click('[data-az=avanti]'); giro(pg)
        ok(pg.is_visible('#qz-ans'), 'si vede il completamento')
    def verdetto(pg): return pg.inner_text('.qz-verdetto')

    for k, (dom, t, i) in enumerate([(MITOSI, 'Divisione equazionale', 'eg-f1'), (fi(2, ['mitochondrion'], 'The organelle that makes most ATP is the ……'), 'powerhouse of the cell', 'eg-f2'), (fi(3, ['inflazione'], 'L’aumento generale dei prezzi si chiama ……'), 'rincaro generale', 'eg-f3')]):
        pg = nuova([dom]); apri(pg); rispondi(pg, dom['a'][0]); giusta = pg.evaluate(SQ, i)   # com'è se la risposta è giusta dall'inizio
        pg = nuova([dom]); apri(pg); rispondi(pg, t); prima = pg.evaluate(SQ, i); ok('Non corretto' in verdetto(pg), 'A%d prima: sbagliata' % k)
        if not tocca(pg, ERA): continue
        ok('Corretto' in verdetto(pg) and pg.evaluate(SQ, i) == giusta, 'A%d un tocco: voto e ripasso come se fosse giusta dall’inizio (%s | %s)' % (k, pg.evaluate(SQ, i), giusta))
        ok('«%s»' % t in pg.inner_text('.qz-era') and pg.evaluate(MQ, i) == [dom['a'][0], t], 'A%d la variante è fra le accettate, e si legge' % k)
        ok(pg.evaluate("i => CreaQuiz.tutti().find(r => r.id === 'qc-eg').domande.find(d => d.id === i).a", i) == dom['a'], 'A%d la domanda di partenza non cambia' % k)
        ok(pg.evaluate("s => document.activeElement?.matches(s)", ANN), 'A%d il fuoco resta lì, su «Annulla»' % k)
        ok(chiudi(pg) == '1/1', 'A%d il risultato conta la risposta come giusta' % k); apri(pg); rispondi(pg, t.upper()); ok('Corretto' in verdetto(pg) and pg.locator(ERA).count() == 0, 'A%d rifatto: quella risposta vale' % k)
        pg = nuova([dom]); apri(pg); rispondi(pg, t); tocca(pg, ERA); tocca(pg, ANN)
        ok('Non corretto' in verdetto(pg) and pg.evaluate(SQ, i) == prima and pg.evaluate(MQ, i) is None, 'B%d «Annulla» rimette voto, ripasso e risposte accettate (%s)' % (k, pg.evaluate(SQ, i)))
        ok(pg.evaluate("s => document.activeElement?.matches(s)", ERA) and chiudi(pg) == '0/1', 'B%d fuoco di nuovo su «Era giusta», risultato 0/1' % k); apri(pg); rispondi(pg, t); ok('Non corretto' in verdetto(pg), 'B%d rifatto dopo l’annullo: sbagliata' % k)

    for k, (dom, t) in enumerate([(fi(4, ['120'], 'La pressione massima normale è …… mmHg'), '130'), (NUM, '25 m/s'), (fi(5, ['206'], 'The adult human body has …… bones'), '208')]):
        i = dom['id']; pg = nuova([dom]); apri(pg); rispondi(pg, t)
        if not tocca(pg, ERA): continue
        ok('Corretto' in verdetto(pg) and '"ok":1' in pg.evaluate(SQ, i) and 'solo per questa volta' in pg.inner_text('.qz-era'), 'C%d numero: cambia il voto di questa volta' % k)
        ok(pg.evaluate("i => !Stato.prendi('mq-' + i)", i), 'C%d nessuna risposta accettata in più' % k); ok(chiudi(pg) == '1/1', 'C%d risultato 1/1' % k); apri(pg); rispondi(pg, t); ok('Non corretto' in verdetto(pg), 'C%d rifatto: il numero diverso resta sbagliato' % k)
        pg = nuova([dom]); apri(pg); rispondi(pg, t); prima = pg.evaluate(SQ, i); tocca(pg, ERA); tocca(pg, ANN); ok(pg.evaluate(SQ, i) == prima and 'Non corretto' in verdetto(pg), 'C%d «Annulla» rimette tutto' % k)

    pg = nuova([MITOSI]); apri(pg); rispondi(pg, 'divisione equazionale'); pg.evaluate("s => { const x = document.querySelector(s); x?.click(); x?.click(); }", ERA); pg.wait_for_selector(ANN); giro(pg)
    ok('"n":1,"ok":1' in pg.evaluate(SQ, 'eg-f1') and pg.evaluate(MQ, 'eg-f1') == ['mitosi', 'divisione equazionale'], 'D doppio tocco: un effetto solo (%s)' % pg.evaluate(SQ, 'eg-f1'))

    pg = nuova([MITOSI, MC]); apri(pg)
    vai(pg)
    ok(pg.locator(ERA).count() == 0, 'F prima di rispondere il tasto non c’è'); rispondi(pg, 'divisione equazionale'); prima = pg.evaluate(SQ, 'eg-f1'); tocca(pg, ERA); dopo = pg.evaluate(SQ, 'eg-f1'); salvato(pg); pg.reload(); pg.wait_for_selector('.tabbar'); apri(pg)
    ok('Corretto' in verdetto(pg) and pg.evaluate(SQ, 'eg-f1') == dopo, 'E riavvio a metà: il voto corretto resta')
    if tocca(pg, ANN): ok(pg.evaluate(SQ, 'eg-f1') == prima and pg.evaluate(MQ, 'eg-f1') is None and 'Non corretto' in verdetto(pg), 'E «Annulla» funziona anche dopo il riavvio')

    pg = nuova([MITOSI]); apri(pg); rispondi(pg, 'la meiosi'); ok('Non corretto' in verdetto(pg) and pg.locator(ERA).count() == 0, 'F la domanda dice che «meiosi» è sbagliata: niente tasto')
    pg = nuova([MC]); apri(pg); pg.click('[data-cert="1"]'); pg.locator('.qz-opz-b', has_text='giusta').evaluate("x => [...x.parentNode.children].find(y => y !== x).click()"); giro(pg); ok('Non corretto' in verdetto(pg) and pg.locator(ERA).count() == 0, 'F multipla sbagliata: niente tasto')
    pg = nuova([MITOSI, MC]); apri(pg, 'esame'); vai(pg); pg.fill('#qz-ans', 'divisione equazionale'); pg.click('.qz-fill button[type=submit]'); giro(pg); ok(pg.locator(ERA).count() == 0, 'F in Esame: niente tasto')

    pg = nuova([MITOSI]); apri(pg); rispondi(pg, 'divisione equazionale'); vecchio = pg.evaluate("() => JSON.parse(JSON.stringify(Stato.prendi('sq-eg-f1')))"); tocca(pg, ERA)
    r = pg.evaluate("""v => { const cp = x => JSON.parse(JSON.stringify(x)), a = cp(Stato.prendi('sq-eg-f1')), altro = cp(v); const c = Rigioco.segna(altro, 'telefono', { ts: new Date(Date.now() + 60000).toISOString(), corretto: false, livelloCertezza: 2, tempoRispostaMs: 5000 }, ''); altro.updatedAt = a.updatedAt + 5;
      const x = StatQC.unisci(a, cp(altro)), y = StatQC.unisci(cp(altro), cp(a)), z = StatQC.unisci(cp(x), cp(altro)); return [x.n, x.ok, StatQC.uguali(x, y), StatQC.uguali(x, z), x.confidenceLog.map(t => t.corretto)]; }""", vecchio)
    ok(r == [2, 1, True, True, [True, False]], 'G altro dispositivo con la copia di prima e una risposta sua: una correzione sola, niente perso (%s)' % r)

    def modifica(pg, f): pg.click('[data-az=modifica]'); pg.wait_for_selector('.foglio-sfondo'); f(); pg.locator('.foglio-testa .btn-testo.forte').click(); pg.wait_for_selector('.foglio-sfondo', state='detached'); giro(pg)
    pg = nuova([MITOSI]); apri(pg); rispondi(pg, 'divisione equazionale'); tocca(pg, ERA); modifica(pg, lambda: pg.locator('.foglio textarea').first.fill('La divisione delle cellule del corpo è la ……')); tocca(pg, ANN)
    ok(pg.evaluate(MQ, 'eg-f1') == ['mitosi'] and 'cellule del corpo' in pg.inner_text('.qz-domanda') and 'Non corretto' in verdetto(pg), 'H «Modifica» fra il tocco e «Annulla»: il testo nuovo resta, la variante no (%s)' % pg.evaluate(MQ, 'eg-f1'))

    chiudi(pg); apri(pg); ok('cellule del corpo' in pg.inner_text('.qz-domanda'), 'I quiz creato in app rifatto: la modifica fatta durante il quiz c’è ancora')
    rispondi(pg, 'mitosi'); chiudi(pg); pg.evaluate("() => Stato.tutti('quizsessione').forEach(r => Stato.elimina(r.id))")
    pg.evaluate("() => { const r = JSON.parse(JSON.stringify(Stato.prendi('qc-eg'))); r.domande[0].q = 'Riscritta dopo: si chiama ……'; Stato.salva(r, true); }"); apri(pg); ok('Riscritta dopo' in pg.inner_text('.qz-domanda'), 'I domanda riscritta dopo: vince la più nuova'); rispondi(pg, 'divisione equazionale'); tocca(pg, ERA)
    chiudi(pg); apri(pg); ok('Riscritta dopo' in pg.inner_text('.qz-domanda'), 'I resta la più nuova'); rispondi(pg, 'divisione equazionale'); ok('Corretto' in verdetto(pg), 'I e «Era giusta» sulla domanda riscritta vale la volta dopo')

    # L (24/12): un simbolo di 1–2 lettere scritto senza la maiuscola è giusto, ma si dice come si scrive
    for a, q, t, atteso in (('Mg', 'Il magnesio ha simbolo ……', 'mg', 'Si scrive «Mg», con la maiuscola.'), ('K', 'The chemical symbol of potassium is ……', 'k', 'Si scrive «K», con la maiuscola.'), ('Mg', 'Il magnesio ha simbolo ……', 'Mg', ''),
                            ('ATP', 'La moneta energetica della cellula è l’……', 'atp', ''), ('Po', '…… è il fiume più lungo d’Italia.', 'po', ''), ('Sì', 'Il plasma contiene acqua? ……', 'sì', ''), ('No', 'I virus hanno un metabolismo proprio, sì o no? ……', 'no', ''), ('No', 'Alla domanda si risponde ……', 'no', ''), ('Io', 'Freud chiama …… la parte che media', 'io', ''), ('pH', 'L’acidità si misura con il ……', 'ph', '')):
        pg = nuova([fi(6, [a], q)]); apri(pg); rispondi(pg, t); v = pg.inner_text('#qz-why')
        ok('Corretto' in verdetto(pg) and (atteso in v if atteso else 'Si scrive' not in v), 'L «%s» per «%s»: giusta, %s' % (t, a, atteso or 'nessun suggerimento'))

    # M: una sola app, tutte le domande in fila. Il voto cambia sempre; la risposta si ricorda solo se non c'è un valore
    VALORI = ['pH 7,4|pH 6,4', 'circa 120|circa 180', '≥ 65|≥ 45', '~37 °C|~39 °C', 'p < 0,05|p < 0,5', 'il 1861|il 1870', 'tra 60 e 100|tra 40 e 60', '$3 trillion|$5 trillion', 'due|tre', 'two|three', 'due|3', 'XII|X', 'ottanta per cento|novanta per cento', '√2|√3', 'CO2|CO3', 'HbA1c|HbA2',
              'x²|x³', 'sangue|sangue al 5%', 'ventuno|ventidue', 'milleottocentosessantuno|millenovecento', 'ventitré|trentatré', 'twenty-one|thirty-one', 'nineteen|ninety', 'primo|secondo', 'the first|the third', 'dodicesimo|ventesimo', 'la metà|un terzo', 'doppio legame|triplo legame', 'half|a quarter', 'duemila|tremila', 'un mese|sei mesi', 'one million|one billion',
              'V|X', 'secolo V|secolo x', 'C|D', 'Luigi XIV|Luigi XVI', 'xii|xi', 'uno|zero', 'fase I|fase v', '½|¼', 'Ⅻ|Ⅹ', 'diciassettesimo secolo|diciottesimo secolo', 'ventiquattresimo|undicesimo', 'uno|nessuno', 'fivefold|tenfold',
              'bivalente|tetravalente', 'diossido di carbonio|monossido di carbonio', 'iperkaliemia|ipokaliemia', 'hypertension|hypotension', 'spazio intracellulare|spazio extracellulare', 'endocitosi|esocitosi', 'presynaptic|postsynaptic', 'imposte bimestrali|imposta trimestrale', 'reversibile|irreversibile', 'aerobico|anaerobico', 'nervo afferente|nervo efferente', 'abduzione|adduzione', 'anabolismo|catabolismo', 'corpo|anticorpo', 'omozigote|eterozigote', 'macroeconomia|microeconomia', 'anti-inflammatory|pro-inflammatory', 'I ribosomi|I poliribosomi', 'poliuria|oliguria', 'monarchy|diarchy', 'inspirazione|espirazione', 'sovrapproduzione|sottoproduzione', 'implicit|explicit',
        'quadruplo|quintuplo', 'quadruple|quintuple', 'un paio|una decina', 'una decina|un paio', 'decade|secolo', 'decennio|secolo', 'decade|century',
        'both|neither', 'entrambi|nessuno', 'lunedì|martedì', 'Monday|Friday', 'gennaio|febbraio', 'March|May', 'giorni|mesi',
        'weeks|days', 'e|π', 'π|e', 'pi greco|e', 'decuplo|sestuplo', 'centuplo|decuplo', 'una ventina|una trentina',
        'a pair|a couple of dozen', 'millennio|secolo', 'semestre|trimestre', 'year|month', 'ore|minuti', 'ogni anno|ogni mese', 'dal lunedì al venerdì|dal lunedì al sabato',
        'fine agosto|fine luglio', 'December|November', 'sabato|domenica', 'all|none', 'tutti|nessuno', 'Neither parent|Both parents', '2π|2e',
        '√π|√e', 'quindicina|decina', 'millennium|century']
    PAROLE = ['mancanza di ossigeno|carenza di ossigeno', 'vitamina C|acido ascorbico', 'I ribosomi|I granuli di Palade', 'L’inflazione|L’aumento dei prezzi', 'ventricolo|camera del cuore', 'una proteina|un polipeptide', 'the heart|a cardiac muscle', 'i geni|i tratti di DNA', 'D’Annunzio|D’Annunzio Gabriele', 'diabete|malattia del glucosio', 'often|frequently', 'dovere|obbligo', 'tremore|tremito', 'novità|innovazione', 'nonna|madre del padre', 'il mitocondrio|il condrioma', 'biossido|diossido', 'univalente|monovalente', 'polisaccaride|carboidrato complesso', 'ipertensione|pressione alta', 'exocytosis|release of vesicles', 'prevenzione|profilassi', 'antidoto|contravveleno', 'direzione|verso', 'dispnea|fame d’aria', 'proteina|protide',
        'March|a spring month', 'e|base dei logaritmi naturali', 'coppia|partner', 'entrambi|ambedue', 'decennio|decade', 'mese|periodo mestruale', 'secolo|epoca lunga',
        'maggiore|più grande', 'Augusto|Ottaviano', 'the mayor|the head of the city', 'marzapane|dolce di mandorle', 'giornale|quotidiano', 'annuale|che torna ciascuna volta', 'alla fine|al termine',
        'allele|variante del gene', 'orario|programma', 'secolare|laico', 'paese|nazione', 'epitelio|tessuto di rivestimento', 'energia|capacità di compiere lavoro', 'tuttavia|però',
        'eterno|senza fine', 'apparato|insieme di organi', 'sabbatico|di riposo']
    T = [(x.split('|'), si) for l, si in ((VALORI, False), (PAROLE, True)) for x in l]; pg = nuova([fi(100 + k, [a], 'Prova numero-%d: si scrive ……' % k) for k, ((a, _), _) in enumerate(T)]); apri(pg); male, voti = [], 0
    for _ in T:
        k = int(pg.inner_text('.qz-domanda').split('numero-')[1].split(':')[0]); (a, t), si = T[k]; rispondi(pg, t); pg.locator(ERA).click(); pg.wait_for_selector(ANN); giro(pg); voti += 'Corretto' in verdetto(pg)
        if pg.evaluate(MQ, 'eg-f%d' % (100 + k)) != ([a, t] if si else None): male.append((a, t))
        if _ is not T[-1]: pg.click('.qz-nav [data-az=avanti]'); giro(pg)
    ok(voti == len(T), 'M «Era giusta» cambia il voto in tutte (%d su %d)' % (voti, len(T)))
    x = [m for m in male if '|'.join(m) in VALORI]; ok(not x, 'M valori imparati per sbaglio: %d su %d %s' % (len(x), len(VALORI), x)); x = [m for m in male if '|'.join(m) in PAROLE]; ok(not x, 'M parole non ricordate: %d su %d %s' % (len(x), len(PAROLE), x))

    ALTRO = "a => { const r = JSON.parse(JSON.stringify(Stato.prendi('mq-eg-f1'))); r.campi.a = r.campi.a.concat(a); Stato.salva(r, true); }"
    pg = nuova([MITOSI]); apri(pg); rispondi(pg, 'divisione equazionale'); tocca(pg, ERA); pg.evaluate(ALTRO, 'cariocinesi'); tocca(pg, ANN)
    ok(pg.evaluate(MQ, 'eg-f1') == ['mitosi', 'cariocinesi'], 'N variante aggiunta intanto da un altro dispositivo: «Annulla» toglie solo la sua (%s)' % pg.evaluate(MQ, 'eg-f1')); chiudi(pg); apri(pg); rispondi(pg, 'cariocinesi'); ok('Corretto' in verdetto(pg), 'N e la volta dopo vale')
    pg = nuova([MITOSI]); apri(pg); rispondi(pg, 'divisione equazionale'); tocca(pg, ERA); pg.evaluate("() => Stato.elimina('mq-eg-f1')"); tocca(pg, ANN); ok(pg.evaluate(MQ, 'eg-f1') is None and 'Non corretto' in verdetto(pg), 'N record già tolto da un altro dispositivo: «Annulla» non lo ricrea')

    # O: l'elenco dei numeri non arriva. Il voto cambia lo stesso, la risposta non si ricorda, neanche se il pezzo arriva dopo; chi va avanti non perde quello che scrive
    fermi = []; pg = nuova([MITOSI]); pg.route('**/studio-verifica.js*', lambda r: fermi.append(r)); apri(pg); rispondi(pg, 'divisione equazionale'); tocca(pg, ERA); ok('Corretto' in verdetto(pg) and 'solo per questa volta' in pg.inner_text('.qz-era') and pg.evaluate(MQ, 'eg-f1') is None, 'O pezzo mai arrivato: solo il voto')
    [r.continue_() for r in fermi]; pg.wait_for_function("() => typeof EditorDomanda !== 'undefined'"); giro(pg); ok(pg.evaluate(MQ, 'eg-f1') is None, 'O arrivato dopo: non cambia niente')
    fermi = []; pg = nuova([MITOSI, fi(2, ['mitochondrion'], 'The organelle that makes most ATP is the ……')]); pg.route('**/studio-verifica.js*', lambda r: fermi.append(r)); apri(pg); i = pg.evaluate("() => Stato.tutti('quizsessione').sort((a, b) => b.updatedAt - a.updatedAt)[0].stato.P[0].d.id"); rispondi(pg, 'altro nome'); pg.click(ERA); pg.click('.qz-nav [data-az=avanti]'); giro(pg); pg.fill('#qz-ans', 'sto scriv')
    [r.continue_() for r in fermi]; pg.wait_for_function("i => JSON.parse(JSON.stringify(Stato.prendi('sq-' + i))).ok === 1", arg=i); giro(pg); ok(pg.input_value('#qz-ans') == 'sto scriv' and pg.evaluate(MQ, i)[-1] == 'altro nome', 'O già sulla domanda dopo: voto corretto e testo che si sta scrivendo intatto')

    for nome, dom, t in (('parole', MITOSI, 'divisione equazionale delle cellule somatiche'), ('numeri', NUM, '25 m/s')):
        pg = nuova([dom], 360, 780, 2 if FOTO else 1); apri(pg); rispondi(pg, t)
        for stato, sel in (('prima', ERA), ('dopo', ANN)):
            n = pg.locator(sel).count(); ok(n == 1, '360 px, %s: c’è %s' % (nome, sel))
            if n != 1: break
            pg.locator(sel).scroll_into_view_if_needed(); giro(pg); m = pg.evaluate("s => { const e = document.querySelector(s), r = e.getBoundingClientRect(); return [r.left >= 0, r.right <= innerWidth, r.height, document.documentElement.scrollWidth <= innerWidth, getComputedStyle(e).backgroundColor !== getComputedStyle(e.closest('.qz-box')).backgroundColor]; }", sel); ok(m[0] and m[1] and m[2] >= 44 and m[3] and m[4], '360 px, %s, %s: tasto dentro lo schermo e alto quanto un dito, distinto dal riquadro (%s)' % (nome, stato, m))
            if FOTO: pg.screenshot(path='%s/era-%s-%s.png' % (FOTO, nome, stato))
            if stato == 'prima':
                pg.click(sel); pg.wait_for_selector(ANN); giro(pg); v = pg.evaluate("s => ['.qz-verdetto', s].map(q => { const e = document.querySelector(q), r = e.getBoundingClientRect(); return e.contains(document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2)); })", ANN)
                ok(v == [True, True], '360 px, %s: dopo il tocco verdetto e «Annulla» restano sullo schermo (%s)' % (nome, v))
    b.close()
srv.shutdown(); print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(1 if err else 0)
