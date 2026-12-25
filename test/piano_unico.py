"""I4 (23/12/2026, ok dell'utente): una sola creazione guidata del piano. «＋ Crea piano» apre subito il modulo, senza scelta a tre;
«Parti da» passa da «Libro o indice» a «Schede dei corsi» senza perdere quello che hai scritto. Vincolo: i piani gen-… già creati si
rigenerano identici, con le opzioni scelte prima (anche quelle ora piegate) e con gli argomenti incollati a mano.
Servizi simulati: rete chiusa, orologio fisso; dati: schede e appelli del pacchetto di prova."""
import json
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete, MASCOTTE_SPENTA, FERMO

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# valori diversi da quelli di partenza in ogni opzione: se una si perdesse, il piano cambierebbe
VECCHIO = {'titolo': 'Storia', 'esame': '2027-01-20', 'inizio': '2026-12-01', 'modo': 'teoria', 'argomenti': ['TXT-1', 'C1.1', 'TXT-2', 'B1.2', 'F1.1'],
  'testi': {'TXT-1': 'Rinascimento', 'TXT-2': 'Riforma'}, 'deboliPrima': False, 'giorniSett': [1, 3, 5], 'ore': 7.5, 'minArg': 130, 'riservaOgni': 5,
  'simulazioni': 4, 'finale': 3, 'riposo': False, 'secondoGiro': False}
# il piano atteso, senza passare dal modulo: stesse opzioni, inizio da oggi, giorni passati del vecchio piano
ATTESO = """id => { const v = Studio.pkPiani().find(p => p.id === id), t = ymd(new Date()), g = v.generato;
  const r = GeneraPiano.genera({ ...g, inizio: g.inizio < t ? t : g.inizio, argomenti: g.argomenti.filter(k => /^TXT-/.test(k) || !Studio.stepFatto(k, v)) }).piano;
  SessioneStudioUI.metodiPiano(r); return { gen: r.generato, giorni: v.giorni.filter(x => x.data < t).concat(r.giorni.filter(x => x.data >= t)).map((x, i) => ({ ...x, n: i + 1 })) }; }"""
PIANO = "id => { const p = Studio.pkPiani().find(p => p.id === id); return { gen: p.generato, giorni: p.giorni }; }"
RIGENERA = "id => { vociPiano(Studio.pkPiani().find(p => p.id === id)).find(v => v && /Rigenera/.test(v.testo)).azione(); }"
FUORI = "() => { const c = document.querySelector('dialog[open] .modulo').parentElement; return [c.scrollWidth - c.clientWidth, [...document.querySelectorAll('.pai-parti button, .pai-schede summary')].filter(e => e.scrollWidth > e.clientWidth + 1).map(e => e.textContent)]; }"
CAMPI = "() => [document.querySelector('.pai-riga-data input').value, document.querySelector('[aria-label=\"Ore al giorno\"]').value, [...document.querySelectorAll('.pai-giorni input')].map(x => x.checked).join()]"
uguali = lambda a, b: json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)

with sync_playwright() as p:
    b = p.chromium.launch()
    def pagina(ruolo='owner', scala='1'):
        c = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome'); chiudi_rete(c, forza=True)
        c.add_init_script(MASCOTTE_SPENTA); pg = c.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
        pg.clock.set_fixed_time('2026-12-14T09:00:00+01:00'); pg.goto(ruolo_url(BASE + 'index.html', ruolo)); pg.wait_for_selector('.tabbar')
        if ruolo == 'owner': pg.wait_for_function("() => Studio.pkStep().length >= 3 && Stato.tutti('esame').length")
        pg.evaluate("s => document.documentElement.style.setProperty('--scala', s)", scala); return pg
    def parti(pg, t): pg.click('.pai-parti button:has-text("%s")' % t); pg.wait_for_function("t => document.querySelector('.pai-parti .attivo').textContent.includes(t)", arg=t)

    pg = pagina()
    # ---------- un solo ingresso ----------
    pg.evaluate("() => { UI.studioVista = 'piano'; vai('studio'); scegliPiano(); setTimeout(scegliPiano, 60); setTimeout(scegliPiano, 120); }"); pg.wait_for_selector('.pai-parti'); pg.wait_for_function(FERMO)
    ok(pg.locator('dialog[open] .modulo').count() == 1, 'tre tocchi di seguito su «＋ Crea piano»: un modulo solo')
    ok(pg.locator('.dialogo').count() == 0 and pg.locator('.foglio-testa', has_text='Crea piano').count() == 1, '«＋ Crea piano» apre subito il modulo, senza scelta a tre')
    ok(pg.locator('.pai-materia').is_visible() and not pg.locator('.pai-schede').is_visible(), 'si parte da «Libro o indice», come prima')
    # ---------- passare da un modo all'altro non perde niente ----------
    pg.fill('[aria-label="Indice del libro"] >> visible=true', '1 Cellula ..... 1\n2 Tessuti ..... 20'); libro = pg.evaluate(CAMPI)
    parti(pg, 'Schede'); schede = pg.evaluate(CAMPI)
    ok(not pg.locator('.pai-materia').is_visible() and pg.locator('.pai-schede').is_visible() and schede[0] == '2027-01-11' and schede[1] == '6', 'dalle schede: la data è quella del prossimo appello, 6 ore (%s)' % schede)
    parti(pg, 'Libro'); ok(pg.evaluate(CAMPI) == libro and 'Tessuti' in pg.input_value('[aria-label="Indice del libro"] >> visible=true'), 'tornando al libro: indice, data, ore e giorni sono quelli di prima')
    pg.fill('[aria-label="Ore al giorno"]', '4'); parti(pg, 'Schede'); parti(pg, 'Libro'); ok(pg.evaluate(CAMPI)[1] == '4', 'le ore cambiate a mano restano')
    parti(pg, 'Schede'); pg.click('.pai-giorni label:has-text("Dom")'); pg.fill('[aria-label="Ore al giorno"]', '2'); pg.wait_for_function("() => /^1 argomento al giorno/.test(document.querySelector('.gen-resa').textContent)")
    pg.click('.pai-schede summary:has-text("Argomenti")'); pg.click('.pai-quali button:has-text("Nessuno")'); pg.wait_for_function("() => /Argomenti · 0 di/.test(document.querySelector('.pai-schede').textContent)")
    pg.click('.foglio-testa .forte'); ok(pg.evaluate("() => !!document.querySelector('dialog[open] .pai-schede') && !Studio.pkPiani().some(p => /^gen-/.test(p.id))"), 'senza argomenti non si crea niente e il modulo resta aperto')
    pg.click('.pai-quali button:has-text("Tutti")'); pg.click('.foglio-testa .forte'); pg.wait_for_function("() => Studio.pkPiani().some(p => /^gen-/.test(p.id))")
    g = pg.evaluate("() => Studio.pkPiani().find(p => /^gen-/.test(p.id)).generato")
    ok(g['ore'] == 2 and 0 not in g['giorniSett'] and len(g['giorniSett']) == 6 and g['esame'] == '2027-01-11' and g['titolo'].endswith('appello semestre filtro'), 'il piano nasce con data, ore e giorni del modulo (%s h, giorni %s, «%s»)' % (g['ore'], g['giorniSett'], g['titolo']))
    # ---------- piani già creati: rigenerati identici ----------
    pg = pagina()
    pg.evaluate("async o => { await caricaChunk('piano-schede.js', () => typeof GeneraPiano !== 'undefined'); const r = GeneraPiano.genera(o); r.piano.id = 'gen-vecchio'; GeneraPiano.salva(r.piano); return caricaMotoreStudio().then(caricaControlliSessione); }", VECCHIO)
    atteso = pg.evaluate(ATTESO, 'gen-vecchio'); pg.evaluate(RIGENERA, 'gen-vecchio'); pg.wait_for_selector('.pai-schede'); pg.wait_for_function(FERMO)
    t = pg.inner_text('dialog[open]')
    ok('Rigenera il piano' in t and 'Sostituisci' in t and not pg.locator('.pai-parti').is_visible(), 'rigenera: stesso modulo, già compilato, senza «Parti da»')
    ok(pg.evaluate(CAMPI) == ['2027-01-20', '7,5', 'true,false,true,false,true,false,false'] and 'Argomenti · 5 di' in t and '4 simulazioni' in t, 'rigenera: valori scelti prima in vista (%s)' % pg.evaluate(CAMPI))
    pg.click('.foglio-testa .forte'); pg.wait_for_selector('dialog[open] .pai-schede', state='detached'); dopo = pg.evaluate(PIANO, 'gen-vecchio')
    ok(uguali(dopo, atteso), 'rigenera senza toccare niente: piano identico, giorno per giorno, opzioni comprese (%d giorni)' % len(dopo['giorni']))
    ok(any(v['t'] == 'Riforma' for d in dopo['giorni'] for v in d['voci']) and dopo['giorni'][0]['data'] < '2026-12-14', 'restano gli argomenti incollati e i giorni passati')
    # ---------- cambiare una sola cosa non tocca le altre ----------
    pg.wait_for_selector('.dialogo'); ok('Nascondere' in pg.inner_text('.dialogo'), 'se copre gli stessi giorni di un altro piano propone di nasconderlo, come prima'); pg.keyboard.press('Escape'); pg.wait_for_selector('.dialogo', state='detached')
    pg.evaluate(RIGENERA, 'gen-vecchio'); pg.wait_for_selector('.pai-schede'); pg.click('.pai-schede summary:has-text("Simulazioni")'); pg.select_option('.pai-schede label:has-text("Simulazioni a tempo") select', '1')
    pg.click('.foglio-testa .forte'); pg.wait_for_selector('dialog[open] .pai-schede', state='detached'); g2 = pg.evaluate(PIANO, 'gen-vecchio')['gen']
    ok(uguali({**g2, 'simulazioni': 4}, dopo['gen']) and g2['simulazioni'] == 1, 'cambiate solo le simulazioni: le altre opzioni restano')
    # ---------- anteprima e misure a 360 px, testo normale e «Molto grande» ----------
    for scala in ('1', '1.25'):
        pg = pagina(scala=scala); pg.evaluate("() => scegliPiano()"); pg.wait_for_selector('.pai-parti'); parti(pg, 'Schede')
        for s in pg.locator('.pai-schede > details > summary').all(): s.click()
        pg.wait_for_function("() => document.querySelectorAll('.gen-anteprima .gen-giorno-riga').length > 5"); pg.wait_for_function(FERMO)
        for largo in (430, 412, 402, 390, 360):
            pg.set_viewport_size({'width': largo, 'height': 780}); pg.wait_for_function(FERMO); f = pg.evaluate(FUORI); ok(f == [0, []], '%d px, testo ×%s: niente fuori né tagliato (%s)' % (largo, scala, f))
        ok('Richiamo attivo' in pg.inner_text('.gen-anteprima'), 'testo ×%s: anteprima giorno per giorno con i metodi' % scala)
    # ---------- la prima volta il suggerimento dice che cosa fa «Parti da» ----------
    pg = pagina(); pg.evaluate("() => { window.__aiutiAuto = true; scegliPiano(); }"); pg.wait_for_selector('.aiuto'); ok('schede dei corsi' in pg.inner_text('.aiuto'), 'tutorial di «Parti da» alla prima apertura')
    # ---------- senza schede: nessuna scelta inutile ----------
    pg = pagina(ruolo='utente'); n = pg.evaluate("() => tutteLeSchede().length"); pg.evaluate("() => scegliPiano()"); pg.wait_for_selector('.pai-base')
    ok(n == 0 and pg.locator('.pai-parti').count() == 0 and pg.evaluate("typeof PianoSchede") == 'undefined', 'senza schede nei corsi: niente «Parti da» e la parte delle schede non si scarica')
    b.close()
srv.shutdown()
print('\n' + ('TUTTO OK' if not err else 'FALLITI %d: %s' % (len(err), err)))
raise SystemExit(1 if err else 0)
