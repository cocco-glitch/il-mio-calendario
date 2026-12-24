"""24/12/2026: i campi con decimali si leggono uguale con il browser in italiano e in inglese (con type=number l'inglese buttava la virgola: «0,5» → 5).
- schede dei corsi in «Crea piano»: «0,5» è mezz'ora; «3,,5» si rifiuta e non crea; passare da «Schede» a «Libro» e tornare non perde «1,5 h»;
- tetto di spesa di Claude (soldi): «0,5» è mezzo dollaro, «0» spegne; ciò che non si legge («abc», vuoto, «-1», «1e9») non cambia il tetto e lo si dice,
  mai «nessun limite»; un valore rovinato in memoria vale il tetto di partenza, 2 $;
- voto in decimi: «7,5» e «7.5» sono 7,5; un voto illeggibile non si salva. (Le ore in «Crea piano» e «Ricalcola»: piano_campi.py.)
Uso: python3 test/numeri_lingua.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete, MASCOTTE_SPENTA

QUI = os.path.dirname(os.path.abspath(__file__))
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
AVV = "() => [...document.querySelectorAll('#avvisi .avviso')].map(x => x.textContent).join(' ')"
PULISCI = "() => document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove())"

with sync_playwright() as pw:
    for lingua in ('it-IT', 'en-US'):
        b = pw.chromium.launch(args=['--lang=' + lingua], env={**os.environ, 'LANGUAGE': lingua[:2]}); c = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale=lingua, timezone_id='Europe/Rome'); chiudi_rete(c, forza=True)
        c.add_init_script(MASCOTTE_SPENTA); pg = c.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.clock.install(time='2026-12-14T09:00:00+01:00'); pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
        pg.wait_for_function("() => Studio.pkStep().length >= 3 && Stato.tutti('esame').length")
        def scrivi(campo, t): campo.fill(''); campo.press_sequentially(t)

        # schede dei corsi
        pg.evaluate("() => { window.__n = Studio.pkPiani().length; UI.studioVista = 'piano'; vai('studio'); scegliPiano(); }"); pg.wait_for_selector('.pai-parti'); vai = lambda t: (pg.click('.pai-parti button:has-text("%s")' % t), pg.wait_for_function("t => document.querySelector('.pai-parti .attivo').textContent.includes(t)", arg=t))
        vai('Schede'); ore = pg.locator('dialog[open] [aria-label="Ore al giorno"]'); scrivi(ore, '1,5 h'); vai('Libro'); vai('Schede'); ok(ore.input_value() == '1,5 h', '%s, schede: «1,5 h» resta passando a «Libro» e tornando (%s)' % (lingua, ore.input_value()))
        for s in ('12,', 'abc'): scrivi(ore, s); pg.wait_for_function("() => /un numero fra 0,5 e 14/.test(document.querySelector('.gen-resa').textContent)"); r = pg.locator('.pai-schede').inner_text(); ok('al giorno (' not in r and 'Anteprima ·' not in r, '%s, schede: con «%s» niente conti con le ore di prima' % (lingua, s))
        crea = pg.locator('.foglio-testa button.forte', has_text='Crea').last; scrivi(ore, '3,,5'); pg.evaluate(PULISCI); crea.click(); pg.wait_for_selector('#avvisi .avviso'); ok('un numero fra 0,5 e 14' in pg.evaluate(AVV) and pg.evaluate("() => Studio.pkPiani().length === window.__n"), '%s, schede: «3,,5» si rifiuta, niente piano (%s)' % (lingua, pg.evaluate(AVV)))
        pg.evaluate("() => document.querySelectorAll('.pai-schede details').forEach(d => { d.open = true; })"); minuti = pg.locator('.pai-schede label.riga', has_text='Minuti per argomento').locator('input'); minuti.fill('120')
        for s in ('0,5', '1', '1,5'): pg.evaluate(PULISCI); scrivi(ore, s); pg.wait_for_function("() => /non entra nessun argomento/.test(document.querySelector('.gen-resa').textContent)"); crea.click(); pg.wait_for_selector('#avvisi .avviso'); a = pg.evaluate(AVV); ok('non entra nessun argomento: alza le ore, o abbassa i minuti' in a and pg.evaluate("() => Studio.pkPiani().length === window.__n"), '%s, schede: %s ore e 120 minuti per argomento, niente piano vuoto (%s)' % (lingua, s, a))
        minuti.fill('30'); scrivi(ore, '2'); d = pg.locator('.pai-riga-data input'); era = d.input_value(); d.fill('2026-12-17'); pg.evaluate(PULISCI); crea.click(); pg.wait_for_selector('#avvisi .avviso'); a = pg.evaluate(AVV); ok('non resta nessun giorno per gli argomenti' in a and pg.evaluate("() => Studio.pkPiani().length === window.__n"), '%s, schede: esame fra 3 giorni, tutti di ripasso finale, niente piano vuoto (%s)' % (lingua, a)); d.fill(era)
        scrivi(ore, '0,5'); pg.wait_for_function("() => /^1 argomento al giorno/.test(document.querySelector('.gen-resa').textContent)"); crea.click(); pg.wait_for_function("() => Studio.pkPiani().length > window.__n"); r = pg.evaluate("() => Studio.pkPiani().filter(p => p.generato).pop().generato.ore"); ok(r == .5, '%s, schede: «0,5» è mezz’ora (%s)' % (lingua, r))

        # tetto di spesa
        pg.evaluate("async () => { document.querySelectorAll('dialog').forEach(d => d.remove()); await caricaChunk('ai-claude.js', () => typeof AiClaude !== 'undefined'); document.querySelector('main').replaceChildren(AiClaude.campo()); }")
        t = pg.get_by_label('Tetto di spesa giornaliero in dollari'); T = "() => localStorage.getItem('imc-claude-tetto')"; r = []
        for s in ('0,5', '3.5', '12', '0'): scrivi(t, s); t.blur(); r.append(pg.evaluate(T))
        ok(r == ['0.5', '3.5', '12', '0'], '%s, tetto: «0,5», «3.5», «12», «0» letti giusti (%s)' % (lingua, r)); scrivi(t, '0,5'); t.blur()
        for s in ('abc', '', '-1', '1e9', '0,5,5'):
            pg.evaluate(PULISCI); scrivi(t, s or ' '); t.blur(); pg.wait_for_selector('#avvisi .avviso'); a = pg.evaluate(AVV); ok(pg.evaluate(T) == '0.5' and t.input_value() == '0,5' and 'Tetto non cambiato' in a, '%s, tetto: «%s» non lo cambia, resta 0,5 $ e lo dice' % (lingua, s))
        r = pg.evaluate("() => ['abc', 'NaN', 'Infinity', '-3', ''].map(x => { localStorage.setItem('imc-claude-tetto', x); return AiClaude.campo().querySelector('[aria-label^=Tetto]').value; })"); ok(r == ['2'] * 5, '%s, tetto rovinato in memoria: vale 2 $, mai senza limite (%s)' % (lingua, r))

        # voto in decimi
        pg.evaluate("async () => { Stato.salva({ id: 'esame-zz', type: 'esame', updatedAt: 0, data: '2026-12-10', materie: ['BIO'], nome: 'Biology' }); await caricaChunk('esito.js', () => typeof Esito !== 'undefined'); }")
        for s, atteso in (('7,5', 7.5), ('7.5', 7.5), ('sette', None)):
            pg.evaluate("() => { document.querySelectorAll('dialog').forEach(d => d.remove()); document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove()); const e = Stato.tutti('esitoesame')[0]; if (e) Stato.elimina(e.id); Esito.apri(esamiTutti().find(e => e.chiave === 'esame-zz'), true); }"); pg.wait_for_selector('.foglio .esito'); pg.locator('.foglio .chip', has_text='In decimi').click(); scrivi(pg.locator('.esito-voto input'), s); pg.locator('.foglio-testa button.forte').last.click(); pg.wait_for_selector('#avvisi .avviso')
            v = pg.evaluate("() => { const e = Stato.tutti('esitoesame').pop(); return e && e.voto ? e.voto.n : null; }"); ok(v == atteso and (atteso or 'va da 0 a 10' in pg.evaluate(AVV)), '%s, voto: «%s» → %s' % (lingua, s, v))
        b.close()
srv.shutdown()
print('\n%s' % ('%d ERRORI' % len(err) if err else 'TUTTO OK')); [print(' -', e) for e in err]
raise SystemExit(1 if err else 0)
