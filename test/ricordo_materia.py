"""19/12/2026 · Fase 1 punto 7 della critica: «ricordi oggi» per materia in Studio › Progressi (scheda docs/scouting/2026-12-19-progressi-fsrs.md).
Decisioni dell'utente: opzione 2 (tutte le fonti FSRS, previsione all'esame, «a rischio › Ripassa»), ogni elemento pesa 1, tolte
«Sotto-step più deboli» e «media punteggi», «a rischio» = probabilità di ricordo sotto il 70%.
Dati: un corso con una materia in italiano (Citologia: sotto-step + flashcard, esame il 10/12) e una in inglese (Economics: domanda
della banca + domanda di un quiz creato «qc-…», come i piani AI; un sotto-step solo «esposto», che non conta). Oggi = 16/11/2026.
A) 360 px: ogni card materia mostra «ricordo oggi» = media delle R FSRS (calcolata qui a parte con la formula di FSRS-5).
B) Citologia ha un esame: «All'esame (10/12) senza ripassi: <fascia>» su una riga a 360 px (21/12); Economics no. «N a rischio · Ripassa» su una riga.
C) tolte la card «Sotto-step più deboli» e la riga «media punteggi»; il chip dell'argomento dice «ricordo <fascia>» senza emoji.
21/12 (SCOUT 18 n. 3, ok dell'utente): il ricordo si dice a fasce (alto ≥ 85%, medio ≥ 70%, basso = a rischio), mai in %, finché i pesi FSRS
non sono tarati sull'utente. E) nessun «ricordo N%» visibile né in Progressi né in Ripassa.
D) il tocco su «a rischio» apre Studio › Ripassa. Nessun errore JavaScript, nessuna card più larga dello schermo.
Uso: PYTHONPATH=test python3 test/ricordo_materia.py   (stampa «TUTTO OK» se verde)"""
from datetime import date
import re
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, attesa

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

OGGI = date(2026, 11, 16)
def r(s, ultimo, giorno=OGGI):   # FSRS-5: R = (1 + F·t/S)^-0,5, F = 19/81
    return (1 + 19 / 81 * (giorno - date.fromisoformat(ultimo)).days / s) ** -0.5
CIT = [(5, '2026-11-01'), (2, '2026-11-06')]            # sotto-step CIT1, flashcard del mazzo di CIT1
ECO = [(20, '2026-11-10'), (1, '2026-11-05')]           # domanda della banca ECO1-1-1, domanda di un quiz creato qc-eco
ESAME = date(2026, 12, 10)
media = lambda l, g=OGGI: round(100 * sum(r(s, u, g) for s, u in l) / len(l))
fascia = lambda x: 'basso' if x < 70 else 'medio' if x < 85 else 'alto'   # x in punti percentuali, soglie di coloreRicordo
parola = lambda x: 'ricordo ' + fascia(x) + (', a rischio' if x < 70 else '')
PCT = re.compile(r'ricord[^\n]{0,40}?\d+\s?%')   # «ricordo 73%», «ricordi oggi ~73%», «senza ripassi: ~41%»
rischio = lambda l: sum(1 for s, u in l if r(s, u) < 0.7)

DATI = """() => {
  const sub = (k, n, titolo) => ({ k, n, titolo, posizione: '', microstep: [{ n: n + '.1', schede: [{ id: k + '-1-1', tipo: 'P', titolo: titolo, pag: '1' }] }] });
  salvaPacchetto({ tipo: 'step', id: 'corso-ricordo', step: 1901, titolo: 'Corso bilingue', aggiornato: '2026-11-16', proprio: true, risorse: { libri: {}, quiz: {} },
    materie: [{ m: 'CIT', nome: 'Citologia', libro: '', sottostep: [sub('CIT1', '1', 'La membrana plasmatica e il trasporto attivo')] },
              { m: 'ECO', nome: 'Economics', libro: '', sottostep: [sub('ECO1', '1', 'Price elasticity of demand'), sub('ECO2', '2', 'Market equilibrium and surplus')] }] });
  const mem = (id, er, s, ultimo, extra) => Stato.salva(Object.assign({ id, type: 'memoria', updatedAt: 0, er, d: 5, s, due: '2026-11-20', ultimo, n: 2, lapsi: 0 }, extra || {}), true);
  mem('mem-sub-CIT1', 'sub:CIT1', %d, '%s');
  Stato.salva({ id: 'mz-cit', type: 'mazzo', updatedAt: 0, nome: 'Membrana', sub: 'CIT1' }, true);
  Stato.salva({ id: 'cr-pompa', type: 'carta', updatedAt: 0, mazzo: 'mz-cit', f: 'Pompa sodio-potassio', r: '3 Na+ fuori, 2 K+ dentro', tipo: 'base' }, true);
  mem('mem-cr-cr-pompa', 'carta:cr-pompa', %d, '%s');
  mem('mem-sub-ECO2', 'sub:ECO2', 1, '2026-11-15', { esposto: true });                 // solo esposto: non conta
  const nq = (s, ultimo) => ({ iv: s, ease: 2.5, due: '2026-11-20', reps: 2, d: 5, s, ultimo });
  Stato.salva({ id: 'sq-eco1', type: 'statq', updatedAt: 0, sk: 'ECO1-1-1', n: 2, ok: 2, ultima: '%s', esito: true, neuro: nq(%d, '%s') }, true);
  Stato.salva({ id: 'qc-eco', type: 'qcreato', updatedAt: 0, titolo: 'Elasticity quiz', materia: 'ECO', domande: [] }, true);
  Stato.salva({ id: 'sq-qc-eco', type: 'statq', updatedAt: 0, sk: 'qc-eco', n: 1, ok: 0, ultima: '%s', esito: false, neuro: nq(%d, '%s') }, true);
  Stato.salva({ id: 'esame-cit', type: 'esame', updatedAt: 0, nome: 'Citologia, primo appello', data: '%s', materie: ['CIT'] }, true);
  disegna(); }""" % (CIT[0][0], CIT[0][1], CIT[1][0], CIT[1][1], ECO[0][1], ECO[0][0], ECO[0][1], ECO[1][1], ECO[1][0], ECO[1][1], ESAME.isoformat())

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); errori_js = []
    pg.on('pageerror', lambda e: errori_js.append(str(e)))
    pg.clock.install(time='2026-11-16T10:00:00+01:00')
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.wait_for_function("() => typeof Studio !== 'undefined' && Studio.pkPiano()")
    pg.evaluate(DATI)
    pg.locator('.tabbar').get_by_text('Studio', exact=True).click(); pg.wait_for_function("() => UI.scheda === 'studio'")
    pg.evaluate("vaiStudio('statistiche')"); pg.wait_for_selector('main h2.card-titolo:has-text("Economics")')
    card = lambda nome: pg.locator('main section.card', has=pg.locator('h2.card-titolo', has_text=nome)).first

    # A) «ricordi oggi» = media delle R di tutte le fonti FSRS della materia
    for nome, dati in [('Citologia', CIT), ('Economics', ECO)]:
        c = card(nome)
        num = c.locator('.numero', has_text='ricordo oggi')
        ok(num.count() == 1, 'A: %s: c’è «ricordo oggi» (21/12: non più «ricordi»)' % nome)
        v = num.locator('strong').inner_text() if num.count() else ''
        ok(v == fascia(media(dati)), 'A: %s: ricordo oggi «%s» (atteso «%s»: media %d%% di %d elementi)' % (nome, v, fascia(media(dati)), media(dati), len(dati)))

    # B) previsione all'esame solo dove c'è un esame; «a rischio › Ripassa» su una riga
    t_cit = card('Citologia').inner_text(); t_eco = card('Economics').inner_text()
    previsione = "All’esame (%02d/%02d) senza ripassi: %s" % (ESAME.day, ESAME.month, fascia(media(CIT, ESAME)))
    ok(previsione in t_cit, 'B: Citologia: «%s» (%s)' % (previsione, [x for x in t_cit.split('\n') if 'esame' in x.lower()]))
    ok(media(CIT, ESAME) < media(CIT), 'B: all’esame il ricordo scende (%d%% → %d%%)' % (media(CIT), media(CIT, ESAME)))
    # CI 21/12 (run 50839427314): altezza 0 = nodo misurato mentre la card si ridisegnava; si misura il nodo attaccato e disegnato
    hr = pg.wait_for_function("""() => { const e = [...document.querySelectorAll('.ricordo-materia > span')].find(x => x.isConnected && /senza ripassi/.test(x.textContent) && x.getBoundingClientRect().height > 0);
      if (!e) return null; const r = e.getBoundingClientRect(), l = parseFloat(getComputedStyle(e).lineHeight) || 18; return [r.height, l, r.right]; }""", timeout=8000).json_value()
    ok(hr[0] and hr[0] < 1.5 * hr[1] and hr[2] <= 360, 'B: la previsione all’esame sta su una riga a 360 px (altezza %s, riga %s, destra %s)' % tuple(hr))
    ok('senza ripassi' not in t_eco, 'B: Economics senza esame: nessuna previsione')
    for nome, dati in [('Citologia', CIT), ('Economics', ECO)]:
        btn = card(nome).get_by_role('button', name='%d a rischio · Ripassa' % rischio(dati))
        ok(btn.count() == 1, 'B: %s: pulsante «%d a rischio · Ripassa»' % (nome, rischio(dati)))
        if btn.count():
            h = btn.evaluate("e => { const r = e.getBoundingClientRect(), l = parseFloat(getComputedStyle(e).lineHeight) || 20; return [r.height, l, r.right]; }")
            ok(h[0] < 2 * h[1] + 16 and h[2] <= 360, 'B: %s: il pulsante sta su una riga a 360 px (%s)' % (nome, h))
    larghe = pg.evaluate("() => [...document.querySelectorAll('main section.card')].filter(e => e.scrollWidth > e.clientWidth + 1).length")
    ok(larghe == 0, 'B: nessuna card più larga dello schermo (%d)' % larghe)

    # C) tolte «Sotto-step più deboli» e «media punteggi»; chip senza emoji
    pg.wait_for_function("() => typeof puntiDeboli !== 'undefined'")   # il chunk progressi.js è arrivato: le sue card sono disegnate
    testo = pg.locator('main').inner_text()
    ok('Sotto-step più deboli' not in testo and 'media punteggi' not in testo, 'C: niente «Sotto-step più deboli» né «media punteggi»')
    c = card('Citologia'); c.locator('details.st-argomenti > summary').click(); c.locator('details.st-argomenti[open] .chip-ricordo').first.wait_for()
    chip = c.locator('.chip-ricordo').first.inner_text()
    ok(chip == parola(round(100 * r(*CIT[0]))), 'C: chip dell’argomento «%s» (atteso «%s»), senza 🧠' % (chip, parola(round(100 * r(*CIT[0])))))
    ok(not PCT.search(pg.locator('main').inner_text()), 'E: Progressi senza «ricordo N%%» (%s)' % PCT.findall(pg.locator('main').inner_text())[:3])
    col = c.locator('.chip-ricordo').first.evaluate("e => e.getAttribute('style') || ''")
    ok('var(--sem-' in col and '#' not in col, 'C: colore del chip dai token (%s)' % col)

    # D) il tocco su «a rischio» porta a Ripassa
    rip = card('Economics').get_by_role('button', name='%d a rischio · Ripassa' % rischio(ECO))
    if rip.count(): rip.click()
    attesa(lambda: pg.wait_for_function("t => (document.querySelector('main [role=tab][aria-selected=true]') || {}).textContent === t", arg='Ripassa', timeout=5000))
    vista = pg.evaluate("() => (document.querySelector('main [role=tab][aria-selected=true]') || {}).textContent")
    ok(vista == 'Ripassa', 'D: «a rischio · Ripassa» apre Studio › Ripassa (%s)' % vista)
    # E) la coda dei ripassi (Oggi › Studia ora): sotto-step e flashcard scaduti dicono il ricordo a parole (prima «ricordo 41%»)
    righe = pg.evaluate("() => ['step', 'carte'].flatMap(s => CodaRipasso.per(s, '2026-12-01')).map(x => (x.voce && x.voce.sotto) || '')")
    conr = [x for x in righe if 'ricordo' in x]
    ok(conr and not any(PCT.search(x) for x in conr) and all(re.search(r'ricordo (alto|medio|basso)', x) for x in conr), 'E: coda dei ripassi a fasce, senza %% (%s)' % conr[:3])

    ok(not errori_js, 'nessun errore JavaScript (%s)' % errori_js[:2])
    b.close()

print('ERRORI:', err) if err else print('TUTTO OK ricordo_materia: ricordi oggi per materia IT ed EN, previsione all’esame, a rischio › Ripassa, doppioni tolti')
