"""24/12/2026: nelle flashcard «Scrivi la risposta» giudica lo stesso giudice dei completamenti (07-giudizioquiz.ts), non più un confronto a parte.
- A: la forma non conta (apostrofo curvo dell'iPad, H₂O, −5, 1 500, articolo, virgolette).
- B: una risposta diversa non passa. Prima bastava che fosse contenuta nella chiave per il 60%: «tiroidismo» per «ipotiroidismo», «è reversibile» per «non è reversibile».
- A e B valgono anche con più buchi: lo studente separa i pezzi come vuole (virgola, «e», punto e virgola, spazio), nell'ordine dei buchi. Prima passava solo «a · b», col puntino che non si vede.
- C: quando l'app dà sbagliato resta «Era giusta», e il voto lo decide lo studente.
Le coppie che si somigliano, tutte, stanno in quiz_coppie.py: il giudice è lo stesso."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete
srv, BASE = servi(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
# (domanda, risposta della carta, scritta dallo studente, giusta?)
CASI = [('Quale legge?', "Legge dell'azione di massa", 'legge dell’azione di massa', True), ('Which law?', 'Hooke’s law', "hooke's law", True), ('Formula dell’acqua?', 'H₂O', 'H2O', True), ('Quanto vale la carica?', '-5', '−5', True), ('Quante cellule?', '1500', '1 500', True),
        ('Quale processo?', '**mitosi**', 'la mitosi', True), ('Quale processo?', 'mitosi', '«mitosi»', True), ('Qual è la soglia?', 'p < 0,05', 'p<0.05', True), ('Quante molecole?', '2*10^5', '2·10⁵', True), ('La massa, in grammi?', '5', '5 g', True), ('Quanto pesa?', '5 mg', '5,0 mg', True),
        ('Il ciclo consuma {{2 ATP}} per molecola', None, '2 atp', True), ('Il recettore è {{GABA-A}}', None, 'GABA A', True),
        ('Quale malattia?', 'ipotiroidismo', 'tiroidismo', False), ('Che reazione è?', 'non è reversibile', 'è reversibile', False), ('Which reaction?', 'not a reversible reaction', 'a reversible reaction', False), ('Quale sistema?', 'parasimpatico sacrale', 'simpatico sacrale', False),
        ('Quale base?', 'adenina', 'adenosina', False), ('Quale recettore?', 'GABA-A', 'GABA-B', False), ('Qual è la soglia?', 'p < 0,05', 'p > 0,05', False), ('Quale gas?', 'CO', 'Co', False), ('Quanto pesa?', '5 mg', '5 µg', False), ('Quale ordine di grandezza?', '10^3', '10^-3', False),
        ('Il recettore è {{D1}}', None, 'D2', False), ('Quale pressione?', 'ipertensione arteriosa polmonare', 'ipertensione arteriosa', False)]
FASI, CALC, IONI, EN, TRE = 'Le fasi sono {{profase}} e {{metafase}}', 'La media è {{2,5}} e la varianza {{3}}', 'Entrano {{Na e K}}, esce {{Cl-}}', 'The {{sum}} of the values over {{n - 1}}', 'Prima {{A}}, poi {{E. coli}}, infine {{5}} mg al giorno'
CASI += [(f, None, v, si) for f, giuste, sbagliate in (
    (FASI, ('profase, metafase', 'profase e metafase', 'profase; metafase', 'profase metafase', 'profase · metafase', 'Profase, e la metafase', 'profase,metafase'), ('metafase, profase', 'profase', 'profase, metafase, anafase', 'profase, anafase', 'profase non metafase', 'profasemetafase')),
    (CALC, ('2,5 e 3', '2,5, 3', '2.5; 3', '2,5 3'), ('3 e 2,5', '2, 5, 3', '2,5', '25, 3')), (IONI, ('Na e K, Cl-', 'Na e K e Cl-', 'na e k; cl-'), ('Na, K, Cl', 'Cl-, Na e K', 'Na e Cl-')),
    (EN, ('sum and n - 1', 'the sum, n - 1', 'sum; n - 1'), ('sum and n', 'n - 1 and sum')), (TRE, ('A, E. coli, 5', 'a e E. coli e 5', 'A; E. coli; 5 mg'), ('A, coli, 5', 'E. coli, A, 5', 'A, E. coli, 5 g', 'A, 5, E. coli'))) for l, si in ((giuste, True), (sbagliate, False)) for v in l]
METTI = """casi => { Stato.salva({ id: 'mz-s', type: 'mazzo', updatedAt: 0, nome: 'Prova' }, true); casi.forEach(([f, r], k) => Stato.salva({ id: 'cs-' + k, type: 'carta', updatedAt: 0, mazzo: 'mz-s', tipo: r === null ? 'cloze' : 'base', f, r: r || '' }, true)); document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); }"""
APRI = "id => { document.querySelectorAll('.visore').forEach(x => x.remove()); const i = imp(); i.modoCarte = 'scrivi'; Stato.salva(i, true); avviaCarte(undefined, 'Prova', { coda: Carte.voci().filter(v => !v.rev && v.c.id === id) }); }"
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT'); chiudi_rete(c, forza=True); g = c.new_page(); g.set_default_timeout(8000); g.on('pageerror', lambda e: ok(False, 'errore di pagina ' + str(e)[:160]))
    g.goto(ruolo_url(BASE + 'index.html', 'owner')); g.wait_for_selector('.tabbar'); g.evaluate(METTI, [list(x[:2]) for x in CASI])
    def scrivi(k, t): g.evaluate(APRI, 'cs-%d' % k); g.locator('.carte-campo').fill(t); g.locator('.carte-scrivi button').click(); g.locator('.carte-area > .bottoni').wait_for(); return g.locator('.carte-campo.giusta').count() == 1
    r = [scrivi(k, x[2]) for k, x in enumerate(CASI)]
    male = [(x[1] or x[0], x[2]) for x, y in zip(CASI, r) if x[3] and not y]; ok(not male, 'A: la stessa risposta scritta in un’altra forma è giusta (%d; bocciate %s)' % (sum(x[3] for x in CASI), male))
    male = [(x[1] or x[0], x[2]) for x, y in zip(CASI, r) if not x[3] and y]; ok(not male, 'B: una risposta diversa non passa (%d; accettate %s)' % (sum(not x[3] for x in CASI), male))
    k = next(i for i, x in enumerate(CASI) if not x[3]); si = scrivi(k, 'non lo so'); era = g.locator('.carte-area > .bottoni button', has_text='Era giusta'); ok(not si and era.count() == 1, 'C: data sbagliata, resta «Era giusta»')
    era.click(); g.wait_for_function("k => Stato.tutti('memoria').some(m => m.er === 'carta:cs-' + k)", arg=k); v = g.evaluate("k => Stato.tutti('memoria').find(m => m.er === 'carta:cs-' + k).log.map(x => x[1])", k); ok(v == [3], 'C: col tocco vale «Bene» (voti %s)' % v)
    # D: il giudice arriva dopo la carta (rete lenta) o non arriva: il tasto lo aspetta, l'esito compare col tocco e mai dopo
    SUBITO = "() => { const t = document.querySelector('.carte-scrivi button'); if (t.disabled) return 'spento'; t.click(); return document.querySelector('.carte-campo').className; }"
    for nome, arriva in (('lento', True), ('mai arrivato', False)):
        c = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT'); chiudi_rete(c, forza=True); g = c.new_page(); g.set_default_timeout(8000); fermi = []
        g.route('**/quiz-problemi.js*', lambda r: fermi.append(r))
        with g.expect_request('**/quiz-problemi.js*'): g.goto(ruolo_url(BASE + 'index.html', 'owner')); g.wait_for_selector('.tabbar'); g.evaluate(METTI, [list(x[:2]) for x in CASI]); g.evaluate(APRI, 'cs-8'); g.locator('.carte-campo').fill('2·10⁵' if arriva else '2*10^5')
        g.wait_for_function("() => typeof GiudizioQuiz !== 'undefined'"); x = g.evaluate(SUBITO); g.keyboard.press('Enter'); ok(x == 'spento' and g.locator('.carte-campo:disabled').count() == 0, 'D giudice %s: il tasto aspetta, neanche Invio dà un voto (%s)' % (nome, x))
        if arriva: fermi[0].continue_()
        g.wait_for_function("() => !document.querySelector('.carte-scrivi button').disabled"); x = g.evaluate(SUBITO); ok('giusta' in x.split(), 'D giudice %s: poi l’esito arriva col tocco (%s)' % (nome, x)); g.context.close()
    b.close()
srv.shutdown(); print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(1 if err else 0)
