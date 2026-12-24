"""Punti chiave cercati in una risposta scritta a parole (Locale.rubrica, 24/12/2026, revisione delle risposte scritte): risposta aperta del quiz e «Confronta» del richiamo, stessa funzione.
- A un punto fatto di sigle o numeri («pH 7,4», «DNA e RNA») va trovato per intero: prima risultava coperto anche da «boh» o dal campo vuoto.
- B un numero diverso o una negazione in più o in meno → non trovato, in italiano e in inglese.
- C le risposte giuste scritte con parole proprie restano trovate come prima.
- D nel richiamo di fine lezione «Confronta» dice lo stesso.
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
TROVA = "l => l.filter(([p, t]) => Locale.rubrica(t, [p]).coperti.length === 1)"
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
    b.close()
srv.shutdown(); print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(1 if err else 0)
