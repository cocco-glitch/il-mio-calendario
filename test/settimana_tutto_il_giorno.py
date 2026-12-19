"""Calendario › Settimana (19/12): un evento «tutto il giorno» restava nascosto dietro il «+N» della fascia.
Causa: la fascia disegnava prima gli step del piano senza orario, poi gli eventi «tutto il giorno», poi i promemoria;
il pilota (07-calpilota.ts) lascia visibili le prime 2 voci per colonna. Con 2 step nel giorno l'esame o il viaggio non si vedeva.
Ora: prima gli eventi, poi gli step, poi i promemoria. Controlli (owner, 0 token, nessuna rete), a 360 e 1280 px:
1. Settimana: nella colonna di oggi la prima voce visibile è l'evento, il «+N» conta le voci nascoste (≥ 3 step + 1 promemoria;
   il programma del sito può aggiungere i suoi step, per questo i conti sono relativi);
2. Settimana con 2 eventi «tutto il giorno»: sono le 2 voci visibili;
3. Giorno: la prima voce della fascia è l'evento e nessuna voce è nascosta;
4. nessun errore in pagina.
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# voci della colonna di oggi: testo e visibilità, nell'ordine del DOM
COLONNA = """() => { const i = [...document.querySelectorAll('.gr-giorno')].findIndex(b => b.classList.contains('oggi'));
  const c = document.querySelectorAll('.gr-fascia-col')[i];
  return c ? [...c.children].map(x => ({ t: x.textContent.trim().slice(0, 30), v: x.getClientRects().length > 0 && getComputedStyle(x).display !== 'none', piu: x.classList.contains('cl-piu') })) : null; }"""

SEMINA = """() => { const g = ymd(oggi());
  const voci = [{ k: 'STA-1', t: 'Ripasso uno' }, { k: 'STA-2', t: 'Ripasso due' }, { k: 'STA-3', t: 'Ripasso tre' }];
  Studio.importa({ formato: 'pacchetto-studio', versione: 1, tipo: 'piano', id: 'piano-sta', titolo: 'Piano STA', aggiornato: '2030-01-01', giorniTeoria: 1, giorni: [{ data: g, n: 1, voci }] });
  Stato.salva({ id: 'ev-sta-1', type: 'evento', updatedAt: 0, titolo: 'Esame STA', inizio: g + 'T00:00', fine: g + 'T23:59', tuttoIlGiorno: true }, true);
  Stato.salva({ id: 'tk-sta-1', type: 'task', updatedAt: 0, titolo: 'Promemoria STA', scadenza: g, fatto: false }, true); }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    for larg in (360, 1280):
        ctx = b.new_context(viewport={'width': larg, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
        chiudi_rete(ctx, forza=True)
        pg = ctx.new_page(); pagina_err = []
        pg.on('pageerror', lambda e: pagina_err.append(str(e)))
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
        pg.evaluate(SEMINA)

        # 1. settimana: 3 step + 1 evento + 1 promemoria
        pg.evaluate("() => vai('cal', 'settimana', oggi())")
        pg.wait_for_function("() => document.querySelector('.cl-pilota .cl-piu')")
        c = pg.evaluate(COLONNA) or []
        visibili = [x['t'] for x in c if x['v'] and not x['piu']]
        piu = [x['t'] for x in c if x['piu'] and x['v']]
        ok(bool(visibili) and visibili[0].startswith('Esame STA'), '%d · settimana: la prima voce visibile è l\'evento «tutto il giorno» (%s)' % (larg, visibili))
        nasc = sum(1 for x in c if not x['v'] and not x['piu'])
        ok(piu == ['+%d' % nasc] and nasc >= 3, '%d · settimana: «+N» conta le voci nascoste (%s, nascoste %d)' % (larg, piu, nasc))

        # 2. due eventi «tutto il giorno»: sono le due voci visibili
        pg.evaluate("() => { const g = ymd(oggi()); Stato.salva({ id: 'ev-sta-2', type: 'evento', updatedAt: 0, titolo: 'Viaggio STA', inizio: g + 'T00:00', fine: g + 'T23:59', tuttoIlGiorno: true }, true); vai('cal', 'giorno', oggi()); vai('cal', 'settimana', oggi()); }")
        pg.wait_for_function("() => document.querySelector('.cl-pilota .cl-piu')")
        c = pg.evaluate(COLONNA) or []
        visibili = sorted(x['t'][:11] for x in c if x['v'] and not x['piu'])
        ok(visibili == ['Esame STA', 'Viaggio STA'], '%d · settimana: con 2 eventi «tutto il giorno» si vedono quelli (%s)' % (larg, visibili))

        # 3. giorno: evento per primo, niente nascosto
        pg.evaluate("() => vai('cal', 'giorno', oggi())")
        pg.wait_for_function("() => document.querySelectorAll('.gr-fascia-col .mese-chip').length >= 6")
        c = pg.evaluate("() => [...document.querySelector('.gr-fascia-col').children].map(x => ({ t: x.textContent.trim().slice(0, 30), v: getComputedStyle(x).display !== 'none' }))")
        ok(c[0]['t'].startswith('Esame STA') or c[0]['t'].startswith('Viaggio STA'), '%d · giorno: la prima voce della fascia è un evento (%s)' % (larg, [x['t'] for x in c]))
        ok(all(x['v'] for x in c) and len(c) >= 6, '%d · giorno: tutte le voci visibili, nessuna nascosta (%d)' % (larg, len(c)))

        ok(not pagina_err, '%d: nessun errore in pagina (%s)' % (larg, pagina_err[:2]))
        ctx.close()
    b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
