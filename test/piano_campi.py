"""24/12/2026, revisione del sistema «piano» (1.4): i casi limite che nessun test provava. 360 px, servizi spenti, dati inventati, IT e EN.
- N2–N6 un controllo solo dei campi (ContiRicalcolo.campi) in «Crea piano» e in «Ricalcola»: ore vuote, 0, −2, 25; orari al contrario, oltre
  mezzanotte, troppo corti, dopo le 21:30 senza il permesso; nessun giorno. Si dice campo e rimedio, niente si calcola, niente si salva, il campo
  resta com'è scritto. Corretto il campo, il conto riparte.
- N13 «Ricalcola» con l'esame già passato: chiede la data nuova e «Conferma» non svuota il piano; con la data nuova il conto riparte.
- Le ore con la virgola, col punto o con «h» valgono uguale con il browser in italiano e in inglese, in «Crea piano», schede e «Ricalcola».
- N9 un piano ripreso dalla pausa che si accavalla con gli altri: si dice, con «Ricalcola…» a un tocco; senza conflitti nessun avviso.
- N8 esame oltre 2 anni: si chiede; «Annulla» non crea e in «Ricalcola» rimette la data. (N7, esame entro 2 giorni: studio_minuzie.py.)
Uso: python3 test/piano_campi.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete, ricalcolo_pronto, scegli_materia
from comune_ricalcola import CREA

QUI = os.path.dirname(os.path.abspath(__file__))
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
AVV = "() => [...document.querySelectorAll('#avvisi .avviso')].map(x => x.textContent).join(' ')"
N = "() => Studio.pkPiani().filter(p => PianiAI.eAI(p)).length"
UNO = [('BIO', 'Biologia', 16, 19, 'ai-r1')]

with sync_playwright() as pw:
    br = pw.chromium.launch()
    def pagina(lingua='it-IT', b=None):
        ctx = (b or br).new_context(viewport={'width': 360, 'height': 780}, locale=lingua, timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(ctx, forza=True); pg = ctx.new_page()
        pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.clock.install(time='2026-12-23T07:00:00+01:00'); pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
        pg.evaluate("() => localStorage.setItem('imc-profilo-bio', JSON.stringify({ cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 45 }))"); return ctx, pg
    def piani(pg, l, opz=None):
        for cod, nome, n, g, pid in l: pg.evaluate("c => Stato.salva({ id: 'mat-' + c[0], type: 'materia', updatedAt: 0, codice: c[0], nome: c[1] }, true)", [cod, nome]); pg.evaluate(CREA, [cod, nome, n, g, {'gradino': 1, **(opz or {})}, pid])
    def cambia(pg, fai): fai(); pg.wait_for_selector('.ric-attesa'); ricalcolo_pronto(pg)
    ORE, FASCIA = 'Ore al giorno: scrivi un numero fra 0,5 e 14.', 'nello stesso giorno. Se studi fino a tardi scrivi 23:59 e accendi «Studia fino alle 23:59».'
    CASI = [('ore vuote', {'ore': ''}, ORE), ('0 ore', {'ore': '0'}, ORE), ('−2 ore', {'ore': '-2'}, ORE), ('25 ore', {'ore': '25'}, ORE), ('20–8', {'f': ('20:00', '08:00')}, FASCIA), ('22–2', {'f': ('22:00', '02:00')}, FASCIA),
            ('10 minuti', {'f': ('15:00', '15:10')}, 'almeno mezz’ora'), ('22–23 senza permesso', {'f': ('22:00', '23:00')}, 'il piano si ferma alle 21:30'), ('nessun giorno', {'giorni': 0}, 'Scegli almeno un giorno di studio.')]

    # «Crea piano»
    ctx, pg = pagina(); pg.evaluate("() => PianiAI.apri()"); pg.wait_for_selector('.pai-base .prof-riga'); scegli_materia(pg, '.pai-base', 'Fisiologia'); pg.locator('.pai-base textarea').first.fill('\n'.join('%d Chapter %d ..... %d' % (i, i, i * 12) for i in range(1, 7)))
    data = pg.locator('.pai-base input[type=date]'); data.fill('2027-01-12'); pg.evaluate("() => document.querySelectorAll('dialog[open] details').forEach(d => { d.open = true; })")
    ore = pg.locator('.pai-base input[aria-label="Ore al giorno"]'); t = pg.locator('details.pai-avanzate input[type=time]'); crea = pg.locator('.foglio-testa button.forte', has_text='Crea')
    def giorni(si): [x.set_checked(si) for x in pg.locator('.pai-giorni input').all()]
    for nome, c, atteso in CASI:
        ore.fill(c.get('ore', '3')); da, a = c.get('f', ('08:00', '20:00')); t.nth(0).fill(da); t.nth(1).fill(a); giorni(c.get('giorni', 1) != 0); pg.evaluate("() => document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove())"); crea.last.click(); pg.wait_for_selector('#avvisi .avviso, .pai-gradino'); r = pg.evaluate(AVV)
        ok(atteso in r and pg.locator('.pai-gradino').count() == 0 and pg.evaluate(N) == 0 and ore.input_value() == c.get('ore', '3'), 'Crea, %s: si ferma e dice che cosa correggere (%s)' % (nome, r))
    t.nth(0).fill('20:00'); t.nth(1).fill('23:59'); n = pg.locator('dialog[open] .pai-sera').inner_text(); ok('si ferma alle 21:30' in n and 'Studia fino alle 23:59' in n, 'Crea, 20–23:59 senza permesso: sotto «Alle» dice subito che si ferma alle 21:30, con l’interruttore (%s)' % n.replace('\n', ' '))
    giorni(True); ore.fill('3'); t.nth(0).fill('08:00'); t.nth(1).fill('20:00'); data.fill('2036-12-10'); crea.last.click(); pg.get_by_text('Mancano più di due anni').wait_for(); pg.locator('dialog[open]').last.get_by_role('button', name='Annulla').click(); pg.wait_for_function("() => !/più di due anni/.test(document.body.innerText)")
    ok(pg.evaluate(N) == 0 and pg.locator('.pai-base').count() == 1, 'N8 Crea con l’esame nel 2036: chiede, e «Annulla» non crea'); data.fill('2027-01-12'); crea.last.click(); pg.wait_for_function("() => !document.querySelector('.pai-base') || document.querySelector('.pai-gradino')"); ok(pg.evaluate(N) == 1 or pg.locator('.pai-gradino').count() == 7, 'Crea: corretti i campi, il conto parte'); ctx.close()

    # «Ricalcola»
    ctx, pg = pagina(); piani(pg, UNO); prima = pg.evaluate("() => JSON.stringify(P())"); pg.evaluate("() => { document.querySelectorAll('.aiuto').forEach(x => x.remove()); AdattaPiano.modifica(P()); }"); ricalcolo_pronto(pg); pg.locator('.ric .pai-indice summary').click()
    ore, da, a = pg.get_by_label('Ore al giorno'), pg.get_by_label('Dalle', exact=True), pg.get_by_label('Alle', exact=True); caselle = pg.locator('.ric .pai-indice input[type=checkbox][value]')
    for nome, c, atteso in CASI:
        if 'ore' in c: ore.fill(c['ore'])
        if 'f' in c: da.fill(c['f'][0]); a.fill(c['f'][1])
        if 'giorni' in c: [x.uncheck() for x in caselle.all() if x.is_visible() and x.is_checked()]
        r = pg.locator('.ric-esito').inner_text(); pg.locator('.foglio-testa button.forte').click(); v = pg.evaluate(AVV)
        ok(atteso in r and atteso in v and pg.locator('.ric-num').count() == 0 and pg.evaluate("() => JSON.stringify(P())") == prima and ('ore' not in c or ore.input_value() == c['ore']), 'Ricalcola, %s: lo dice, niente conto e «Conferma» non salva (%s)' % (nome, r))
        def rimetti():
            ore.fill('6')
            if 'f' in c: a.fill('20:00'); da.fill('08:00')
            if 'giorni' in c: [x.check() for x in caselle.all() if x.is_visible()]
        cambia(pg, rimetti); ok(pg.locator('.ric-num').count() == 1, 'Ricalcola, %s corretto: il conto riparte' % nome)
    d = pg.locator('.ric-piano input'); era = d.input_value(); d.fill('2036-12-10'); pg.get_by_text('Mancano più di due anni').wait_for(); pg.locator('dialog[open]').last.get_by_role('button', name='Annulla').click(); pg.wait_for_function("() => !/più di due anni/.test(document.body.innerText)"); ok(d.input_value() == era, 'N8 Ricalcola, esame nel 2036: chiede, e «Annulla» rimette la data'); ctx.close()
    ctx, pg = pagina(); piani(pg, UNO); prima = pg.evaluate("() => JSON.stringify(P())"); pg.clock.set_fixed_time('2027-01-11T07:00:00+01:00'); pg.clock.resume(); pg.evaluate("() => { document.querySelectorAll('.aiuto').forEach(x => x.remove()); AdattaPiano.modifica(P()); }"); ricalcolo_pronto(pg); r = pg.locator('.ric-esito').inner_text(); pg.locator('.foglio-testa button.forte').click(); pg.locator('#avvisi .avviso', has_text='è oggi').wait_for()
    ok('L’esame di Biologia è oggi' in r and 'passato' not in r and 'Servono' not in r and pg.evaluate("() => JSON.stringify(P())") == prima, 'N13 il giorno dell’esame dice «è oggi», senza numeri, e non salva'); ctx.close()
    ctx, pg = pagina(); piani(pg, UNO); pg.clock.set_fixed_time('2027-01-13T09:00:00+01:00'); prima = pg.evaluate("() => JSON.stringify(P())"); pg.clock.resume(); pg.evaluate("() => { document.querySelectorAll('.aiuto').forEach(x => x.remove()); AdattaPiano.modifica(P()); }"); ricalcolo_pronto(pg); r = pg.locator('.ric-esito').inner_text(); pg.locator('.foglio-testa button.forte').click(); pg.locator('#avvisi .avviso', has_text='è passato').wait_for()
    ok('L’esame di Biologia è passato' in r and 'ultimi giorni' not in r and 'Servono' not in r and pg.locator('.ric-num').count() == 0 and pg.evaluate("() => JSON.stringify(P())") == prima, 'N13 esame passato: lo dice e «Conferma» non salva')
    cambia(pg, lambda: pg.locator('.ric-piano input').fill('2027-02-10')); ok('è passato' not in pg.locator('.ric-esito').inner_text() and 'Ci sta tutto' in pg.locator('.ric-esito').inner_text(), 'N13 con la data nuova il conto riparte'); ctx.close()
    # 26/12 (R3): manca la data (piano già sul dispositivo: il controllo dei dati ne rifiuta di nuovi) → non si dice «è oggi»; il campo è vuoto e con la data il conto parte
    ctx, pg = pagina(); piani(pg, UNO); pg.evaluate("""() => Stato.scritto().then(() => new Promise((f, e) => { const rq = indexedDB.open('il-mio-calendario'); rq.onerror = e; rq.onsuccess = () => { const t = rq.result.transaction('records', 'readwrite'), o = t.objectStore('records'), g = o.get('pk-ai-r1');
        g.onsuccess = () => { const p = g.result; p.contenuto.vincoliAI.dataTarget = ''; o.put(p); }; t.oncomplete = f; t.onerror = e; }; }))"""); pg.reload(); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { window.P = () => Studio.pkPiani()[0]; document.querySelectorAll('.aiuto').forEach(x => x.remove()); return caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined').then(() => { AdattaPiano.modifica(P()); }); }"); prima = pg.evaluate("() => JSON.stringify(P())"); ricalcolo_pronto(pg); r = pg.locator('.ric-esito').inner_text(); c = pg.locator('.ric-piano input').input_value(); pg.locator('.foglio-testa button.forte').click(); pg.locator('#avvisi .avviso', has_text='non ha una data').wait_for(timeout=5000)
    ok('L’esame di Biologia non ha una data: mettila per ricalcolare.' in r and 'è oggi' not in r and c == '' and pg.evaluate("() => JSON.stringify(P())") == prima, 'R3 senza data: lo dice, campo vuoto, «Conferma» non salva (%s)' % [r[:90], c])
    cambia(pg, lambda: pg.locator('.ric-piano input').fill('2027-02-10')); r = pg.locator('.ric-esito').inner_text(); ok('non ha una data' not in r and 'Ci sta tutto' in r, 'R3 messa la data, il conto parte (%s)' % r[:90]); ctx.close()
    # niente piani vuoti (D): se nessuna lezione entra non si crea e non si conferma; la data a oggi in «Ricalcola» si rifiuta dicendolo
    ctx, pg = pagina(); piani(pg, UNO); prima = pg.evaluate("() => JSON.stringify(P())"); pg.evaluate("() => { document.querySelectorAll('.aiuto').forEach(x => x.remove()); AdattaPiano.modifica(P()); }"); ricalcolo_pronto(pg); d = pg.locator('.ric-piano input'); era = d.input_value(); d.evaluate("e => { e.min = ''; e.value = '2026-12-23'; e.dispatchEvent(new Event('change')); }")
    ok(d.input_value() == era and 'da domani in poi' in pg.evaluate(AVV), 'Ricalcola, data messa a oggi: torna quella di prima, e lo dice (%s)' % pg.evaluate(AVV))
    # caso vero: esame fra 5 giorni e si studia solo di domenica, che cade già nei giorni finali di ripasso
    d.evaluate("e => { e.value = '2026-12-28'; e.dispatchEvent(new Event('change')); }"); pg.wait_for_selector('.ric-attesa'); ricalcolo_pronto(pg); pg.locator('.ric .pai-indice summary').click()
    for x in pg.locator('.ric .pai-indice input[type=checkbox][value]').all():
        if x.get_attribute('value') != '0': x.uncheck()
    pg.wait_for_selector('.ric-attesa'); ricalcolo_pronto(pg); pg.locator('.foglio-testa button.forte').click(); pg.locator('#avvisi .avviso', has_text='non entra nessuna lezione').wait_for(); ok(pg.evaluate("() => JSON.stringify(P())") == prima, 'Ricalcola, esame fra 5 giorni e solo la domenica: non salva e dice che cosa fare'); ctx.close()
    ctx, pg = pagina(); pg.evaluate("() => PianiAI.apri()"); pg.wait_for_selector('.pai-base .prof-riga'); scegli_materia(pg, '.pai-base', 'Fisiologia'); pg.locator('.pai-base textarea').first.fill('1 Heart ..... 1\n2 Kidney ..... 20'); pg.locator('.pai-base input[type=date]').fill('2026-12-28')
    for x in pg.locator('.pai-giorni input').all(): x.set_checked(x.get_attribute('data-g') == '0')
    pg.locator('.foglio-testa button.forte', has_text='Crea').last.click(); pg.locator('.pai-gradino').last.click(); pg.get_by_text('non entra nessuna lezione').wait_for(); ok(pg.evaluate(N) == 0, 'Crea, stesso caso, anche con l’ultimo gradino: niente piano vuoto, e dice che cosa fare'); ctx.close()
    for lingua in ('it-IT', 'en-US'):
        b2 = pw.chromium.launch(args=['--lang=' + lingua], env={**os.environ, 'LANGUAGE': lingua[:2]}); ctx, pg = pagina(lingua, b2); piani(pg, UNO); valori = [('0,5', .5), ('3,5', 3.5), ('3.5', 3.5), ('12', 12), ('1,5 h', 1.5)]
        pg.evaluate("() => { window.__v = []; const f = Pianificatore.creaPiano; Pianificatore.creaPiano = (v, d) => { window.__v.push(v.maxOreGiorno); return f(v, d); }; document.querySelectorAll('.aiuto').forEach(x => x.remove()); AdattaPiano.modifica(P()); }"); ricalcolo_pronto(pg); r = []
        for testo, _ in valori: ore = pg.get_by_label('Ore al giorno'); ore.fill(''); pg.evaluate("() => { window.__v = []; }"); ore.press_sequentially(testo); pg.wait_for_function("() => window.__v.length"); ricalcolo_pronto(pg); r.append((testo, pg.evaluate("() => window.__v[0]"), ore.input_value()))
        ok([(t, v) for t, v, _ in r] == valori and all(t == s for t, _, s in r), 'Ricalcola, browser %s: virgola, punto e «h» letti uguale, il campo resta com’è scritto (%s)' % (lingua, r))
        ore.fill(''); ore.press_sequentially('3,,5'); pg.wait_for_function("() => document.querySelector('.ric-no')"); ok(ORE in pg.locator('.ric-esito').inner_text(), 'Ricalcola, browser %s: «3,,5» non è un numero, e lo dice' % lingua)
        pg.evaluate("() => { document.querySelectorAll('dialog').forEach(d => d.remove()); Studio.nascondiPiano('ai-r1', true); PianiAI.apri(); }"); pg.wait_for_selector('.pai-base .prof-riga'); scegli_materia(pg, '.pai-base', 'Fisiologia'); pg.locator('.pai-base textarea').first.fill('1 Heart ..... 1'); pg.locator('.pai-base input[type=date]').fill('2027-01-12'); pg.evaluate("() => { window.__v = []; }")
        ore = pg.locator('.pai-base input[aria-label="Ore al giorno"]'); ore.fill(''); ore.press_sequentially('0,5'); pg.locator('.foglio-testa button.forte', has_text='Crea').last.click(); pg.wait_for_function("() => window.__v.length"); ok(pg.evaluate("() => window.__v[0]") == .5, 'Crea, browser %s: «0,5» è mezz’ora (%s)' % (lingua, pg.evaluate("() => window.__v[0]"))); ctx.close(); b2.close()
    for conflitto in (True, False):
        ctx, pg = pagina(); piani(pg, UNO + [('ECO', 'Economics', 12, 33, 'ai-r2')], None if conflitto else {'maxOreGiorno': 14, 'personalizzata': True}); voce = "async si => { const p = Studio.pkPiani().find(p => p.id === 'ai-r2'), t = si ? 'Riprendi' : 'Pausa'; PianiAI.voci(p).find(v => v && v.testo.includes(t)).azione(); await new Promise(f => PianiAI.adatta(f)); }"
        pg.evaluate(voce, False)
        if conflitto: pg.evaluate("() => { document.querySelectorAll('.aiuto').forEach(x => x.remove()); AdattaPiano.modifica(Studio.pkPiani().find(p => p.id === 'ai-r1')); }"); ricalcolo_pronto(pg); pg.locator('.foglio-testa button.forte').click(); pg.wait_for_function("() => !document.querySelector('.ric')")
        pg.evaluate("() => document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove())"); pg.evaluate(voce, True); r = pg.evaluate(AVV)
        ok(('si accavalla' in r) == conflitto, 'N9 ripresa %s: %s' % ('con conflitto' if conflitto else 'senza conflitti', r or 'nessun avviso'))
        if conflitto: pg.locator('.avviso-azione', has_text='Ricalcola').click(); ricalcolo_pronto(pg); ok(pg.locator('.ric-piano').count() == 2, 'N9 «Ricalcola…» apre l’anteprima con tutti e due i piani')
        ctx.close()
    br.close()
srv.shutdown()
print('\n%s' % ('%d ERRORI' % len(err) if err else 'TUTTO OK')); [print(' -', e) for e in err]
raise SystemExit(1 if err else 0)
