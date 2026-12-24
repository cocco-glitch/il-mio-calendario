"""Punti chiave cercati in una risposta scritta a parole (Rubrica, 24/12/2026, revisione delle risposte scritte): risposta aperta del quiz e «Confronta» del richiamo, stessa funzione.
- A un punto fatto di sigle o numeri («pH 7,4», «DNA e RNA») va trovato per intero: prima risultava coperto anche da «boh» o dal campo vuoto.
- B un numero diverso o una negazione in più o in meno → non trovato, in italiano e in inglese.
- C le risposte giuste scritte con parole proprie restano trovate come prima.
- D nel richiamo di fine lezione «Confronta» dice lo stesso.
- E la regola sta in studio-verifica.js: il quiz con domande aperte la carica prima di partire; se non arriva il quiz parte lo stesso, senza proposta di voto.
È una proposta: il voto resta allo studente. Più materie, due lingue, nessuna AI."""
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
srv, BASE = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
SIGLE = [('pH 7,4', 'il pH del sangue è 7,4', 'il pH del sangue è 7,1'), ('DNA e RNA', 'contiene RNA e anche DNA', 'contiene solo DNA'), ('Na+ > K+', 'fuori c’è Na⁺ > K⁺', 'fuori c’è K+ > Na+'), ('ATP', 'serve ATP.', 'serve GTP'), ('p < 0,05', 'quando p<0.05', 'quando p > 0,05'), ('H₂O', 'si libera H2O', 'si libera CO2'), ('GDP', 'the GDP grows', 'the CPI grows'), ('Test t', 'uso il test t', 'uso il chi quadro')]
CONTRARI = [('La reazione è reversibile', 'La reazione non è reversibile'), ('Il farmaco attraversa la barriera', 'La reazione è rapida e il farmaco non attraversa la barriera'), ('La sentenza non è appellabile', 'La sentenza è appellabile'), ('Nessun beneficio clinico dimostrato', 'Beneficio clinico dimostrato'), ('Il re governava senza parlamento', 'Il re governava con il parlamento'),
            ('The variance increases with sample size', 'The variance does not increase with sample size'), ('The variance increases with sample size', "The variance doesn’t increase with sample size"), ('The contract is binding without a signature', 'The contract is binding with a signature'), ('Prices never adjust immediately', 'Prices adjust immediately'),
            ('La glicemia normale a digiuno è 90 mg/dL', 'La glicemia normale a digiuno è 300 mg/dL'), ('Il potenziale di riposo è -70 mV', 'Il potenziale di riposo è +70 mV'), ('La battaglia si combatté nel 1815', 'La battaglia si combatté nel 1789, a giugno'), ('The boiling point is 100 degrees', 'The boiling point is 212 degrees')]
GIUSTE = [('La reazione è reversibile', 'È una reazione reversibile, come molte altre'), ('La reazione non è spontanea', 'La reazione non è spontanea e richiede energia'), ('richiede energia', 'La reazione non è spontanea e richiede energia'), ('Il farmaco attraversa la barriera', 'Non è idrofilo, quindi il farmaco attraversa la barriera'), ('intervento militare austriaco', 'I moti fallirono per l’intervento militare dell’Austria'),
          ('La glicemia normale a digiuno è 90 mg/dL', 'A digiuno la glicemia normale è di 90 mg/dl, non di più'), ('La febbre dura 3-5 giorni', 'La febbre dura tra 3 e 5 giorni'), ('La popolazione era di 1.500 abitanti', 'La popolazione era di 1500 abitanti'), ('Il DNA ha 2 filamenti complementari', 'Il DNA è fatto da due filamenti complementari'), ('Il recettore non solo lega il ligando', 'Il recettore lega il ligando'),
          ('The variance increases with sample size', 'As sample size increases, the variance increases too'), ('The variance increases with sample size', 'The variance will increase with the sample size'), ('Prices never adjust immediately', 'Prices do not adjust immediately'), ('The court cannot overturn the verdict', 'The verdict cannot be overturned by the court'), ('mancanza di coordinamento tra i rivoltosi', 'Fallirono per la mancanza di coordinamento'), ('Il potenziale di riposo è -70 mV', 'Il potenziale di riposo vale −70 mV')]
TROVA = "async l => { await caricaChunk('studio-verifica.js', () => typeof Rubrica !== 'undefined'); return l.filter(([p, t]) => Rubrica.valuta(t, [p]).coperti.length === 1); }"
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block').new_page(); pg.set_default_timeout(8000); pg.on('pageerror', lambda e: ok(False, 'errore di pagina %s' % e))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); trova = lambda l: [tuple(x) for x in pg.evaluate(TROVA, [list(x) for x in l])]
    r = trova([(p, t) for p, _, n in SIGLE for t in ('', 'boh', n)]); ok(not r, 'A sigle e numeri che non ci sono: trovati per sbaglio %d su %d %s' % (len(r), len(SIGLE) * 3, r))
    c = [(p, s) for p, s, _ in SIGLE]; si = trova(c); no = [x for x in c if x not in si]; ok(not no, 'A sigle e numeri che ci sono: non trovati %d su %d %s' % (len(no), len(c), no))
    r = trova(CONTRARI); ok(not r, 'B il contrario o un altro numero: trovati per sbaglio %d su %d %s' % (len(r), len(CONTRARI), r))
    si = trova(GIUSTE); no = [x for x in GIUSTE if x not in si]; ok(not no, 'C con parole proprie: non trovate %d su %d %s' % (len(no), len(GIUSTE), no))
    pg.evaluate("async () => { await caricaChunk('richiamo.js', () => typeof RichiamoFinale !== 'undefined'); RichiamoFinale.lezione({ unita: [{ uid: 'u1', titolo: 'Cellula', concettiChiave: ['DNA', 'Test t', 'Reazione reversibile', 'Potenziale di membrana'] }] }, { uid: 'u1', t: 'Cellula', k: 'k1' }); }")
    for testo, atteso in (('', '○○○○'), ('la reazione non è reversibile', '○○○○'), ('Il DNA. La reazione è reversibile. I potenziali di membrana.', '✓○✓✓')):
        pg.fill('[aria-label="Testo del richiamo"]', testo); pg.click('.foglio button:has-text("Confronta")'); v = pg.evaluate("() => [...document.querySelectorAll('.rich-esito li:not(.piccolo)')].map(x => x.textContent[0]).join('')"); ok(v == atteso, 'D «Confronta» con «%s»: %s (atteso %s)' % (testo, v, atteso))
    D = [{'id': 'rb-1', 'sk': 'qc-rb', 't': 'risposta_aperta_rubrica', 'lv': 'Applicativo', 'q': 'Descrivi il pH del sangue.', 'rubricaPunti': ['pH 7,4', 'tampone bicarbonato'], 'show': 'Il pH è 7,4, tenuto dal tampone bicarbonato.', 'e': 'x'}]
    for rete in (True, False):
        c = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block'); pg = c.new_page(); pg.set_default_timeout(8000); pg.on('pageerror', lambda e: ok(False, 'errore di pagina %s' % e))
        rete or pg.route('**/studio-verifica.js*', lambda r: r.abort()); pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
        pg.evaluate("d => { Stato.salva({ id: 'qc-rb', type: 'qcreato', updatedAt: 0, titolo: 'Prova', materia: 'x', argomento: 'x', cosa: 'mix', fonti: [], creato: '2026-12-20', modelli: [], scartate: 0, domande: d }, true); CreaQuiz.tentativo(CreaQuiz.tutti().find(r => r.id === 'qc-rb'), undefined, 'neuro', () => {}); }", D)
        if rete:
            pg.click('[data-cert="2"]'); pg.fill('#qz-ans', 'boh'); pg.click('.qz-fill button[type=submit]'); pg.wait_for_selector('.qz-voto'); x = pg.inner_text('.qz-voto'); ok('Coperti 0/2' in x and 'proposta: sbagliata' in x, 'E dal quiz: «boh» non copre niente (%s)' % x.split(chr(10))[0])
        else:   # B, 24/12: senza la rubrica il quiz parte lo stesso e non propone «sbagliata»: mostra la risposta modello e decide chi studia
            pg.wait_for_selector('[data-cert="2"]'); pg.click('[data-cert="2"]'); pg.fill('#qz-ans', 'pH 7,4 e tampone bicarbonato'); pg.click('.qz-fill button[type=submit]'); pg.wait_for_selector('.qz-voto'); x = pg.inner_text('.qz-voto')
            ok('sbagliata' not in x.split('Confronta')[0] and '0/' not in x and 'tampone bicarbonato' in x and pg.locator('[data-voto].on').count() == 0, 'E pezzo mai arrivato: il quiz parte, nessuna proposta, si vede la risposta modello (%s)' % ' | '.join(x.split(chr(10)))[:160])
            pg.click('[data-voto="1"]'); pg.wait_for_selector('#qz-why'); y = pg.evaluate("() => Stato.tutti('statq').map(x => [x.n, x.ok])"); ok(y == [[1, 1]], 'E pezzo mai arrivato: vale il voto dato (%s)' % y)
        c.close()
    b.close()
srv.shutdown(); print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(1 if err else 0)
