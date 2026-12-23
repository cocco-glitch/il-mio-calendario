"""23/12/2026: scritto «il dentista di giovedì è alle 12» con un Dentista già in calendario quel giorno, l'app chiede «Intendi modificare…?» invece di crearne un altro. Senza AI.
Calendario inventato: 4 materie ripetute ogni settimana, palestra, 7 impegni singoli. Le materie ripetute non fanno chiedere: è un limite dichiarato, non un errore.
FRASI=<file> (una per riga, «M|frase» = modifica, «N|frase» = nuovo) stampa solo i numeri: serve a chi ha frasi che chi scrive la regola non ha visto."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, MASCOTTE_SPENTA
srv, base = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
EV = lambda i, t, g, a, b, **x: {'id': i, 'type': 'evento', 'updatedAt': 1, 'titolo': t, 'inizio': g + 'T' + a, 'fine': g + 'T' + b, 'tuttoIlGiorno': False, **x}
SETT = lambda *g: {'freq': 'W', 'interval': 1, 'byday': list(g)}
CAL = [EV('fis', 'Fisica', '2026-12-07', '09:00', '11:00', rrule=SETT(0, 1, 3)), EV('bio', 'Biologia', '2026-12-07', '11:00', '13:00', rrule=SETT(0, 2, 4)), EV('chi', 'Chimica', '2026-12-08', '14:00', '16:00', rrule=SETT(1, 3, 4)), EV('sta', 'Statistica', '2026-12-07', '14:00', '16:00', rrule=SETT(0, 2)), EV('pal', 'Palestra', '2026-12-07', '18:00', '19:00', rrule=SETT(0, 2, 4)),
       EV('den', 'Dentista', '2026-12-24', '10:00', '11:00'), EV('col', 'Colloquio tirocinio', '2026-12-28', '15:00', '16:00'), EV('cen', 'Cena con Marta', '2026-12-26', '20:00', '22:00'), EV('tut', 'Tutor Rossi', '2026-12-29', '16:00', '17:00'), EV('riu', 'Riunione gruppo progetto', '2026-12-25', '10:00', '11:00'), EV('esa', 'Esame di Statistica', '2027-01-14', '09:00', '12:00'), EV('all', 'Allenamento pallavolo', '2026-12-30', '18:00', '20:00')]
CHIEDE = ['il dentista di giovedì è alle 12', 'colloquio di lunedì alle 16 non alle 15', 'cena con Marta sabato alle 21 invece delle 20', 'tutor martedì alle 17 e non alle 16', 'accorcia la riunione del gruppo di venerdì alle 11', 'allenamento di pallavolo mercoledì prossimo alle 19', 'dentista giovedì alle 15']
CREA = ['fisica domani alle 17 ripetizione', 'studiare chimica venerdì alle 16', 'esercizi di statistica lunedì alle 15', 'oculista giovedì alle 17', 'chiamare il dentista lunedì alle 9', 'cinema con Marta domenica alle 21', 'palestra domani alle 19', 'ricordami il dentista giovedì alle 9', 'corsa domenica alle 9', 'dentista ogni giovedì alle 15', 'visita alla mostra della scuola sabato alle 10']
LEGGI = "l => l.map(f => { const r = rapidoPer(f); return !r ? 'niente' : giaCe(f, r) || daCambiare(f, r) ? 'chiede' : 'crea'; })"; CONTA = "() => Stato.tutti('evento').length + Stato.tutti('task').length"
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); c.route('https://**/*', lambda r: r.abort()); c.add_init_script(MASCOTTE_SPENTA)
    q = c.new_page(); pe = []; q.on('pageerror', lambda e: pe.append(str(e))); q.clock.set_fixed_time('2026-12-23T10:00:00+01:00'); q.goto(ruolo_url(base + 'index.html', 'ospite')); q.wait_for_selector('input.rapido')
    q.evaluate("async l => { document.querySelectorAll('.aiuto').forEach(x => x.remove()); Stato.unisci(l); await Stato.scritto(); const i = imp(); i.scala = 1.25; await Stato.salva(i); applicaTema(); vai('oggi'); }", CAL); n0 = q.evaluate(CONTA)
    if os.environ.get('FRASI'):
        l = [x.rstrip('\n').split('|', 1) for x in open(os.environ['FRASI'], encoding='utf-8') if '|' in x]; r = q.evaluate(LEGGI, [x[1] for x in l]); m = [(x[1], y) for x, y in zip(l, r) if x[0] == 'M']; n = [(x[1], y) for x, y in zip(l, r) if x[0] == 'N']
        print('modifiche: %d su %d creano un doppione\nnuovi: %d su %d chiedono senza motivo' % (sum(y == 'crea' for _, y in m), len(m), sum(y == 'chiede' for _, y in n), len(n))); raise SystemExit(0)
    r = q.evaluate(LEGGI, CHIEDE); ok(r == ['chiede'] * len(r), 'un evento di quel giorno con una parola rara in comune: chiede %s' % [f for f, x in zip(CHIEDE, r) if x != 'chiede'])
    r = q.evaluate(LEGGI, CREA); ok('chiede' not in r, 'materie ripetute, altri giorni, promemoria e ricorrenze: come prima %s' % [f for f, x in zip(CREA, r) if x == 'chiede'])
    def scrivi(f): q.locator('input.rapido').fill(f); q.keyboard.press('Enter'); q.get_by_text('Intendi modificare «').wait_for()
    scrivi('il dentista di giovedì è alle 12'); q.evaluate("() => Promise.all(document.getAnimations().filter(a => a.effect.getTiming().iterations !== Infinity).map(a => a.finished.catch(() => 0)))"); t = q.inner_text('.dialogo')
    ok('«Dentista», gio 24 dic 10:00?' in t and 'Modifica' in t and 'Crea nuovo' in t and q.evaluate("() => [...document.querySelectorAll('.dialogo button')].every(b => { const r = b.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth && b.scrollWidth <= b.clientWidth + 1; })"), 'dice quale evento, due scelte intere a 360 px e testo 1,25 (%s)' % t[:60].replace('\n', ' '))
    if os.environ.get('FOTO'): q.screenshot(path=os.path.join(os.environ['FOTO'], 'frase-evento.png'))
    q.keyboard.press('Escape'); q.wait_for_selector('.dialogo', state='detached'); ok(q.evaluate(CONTA) == n0 and q.evaluate("() => Stato.prendi('den').inizio") == '2026-12-24T10:00', 'chiuso senza rispondere: non cambia e non crea niente')
    scrivi('il dentista di giovedì è alle 12'); q.get_by_role('button', name='Modifica').click(); q.wait_for_function("() => [...document.querySelectorAll('.foglio input')].some(x => x.value === 'Dentista')"); ok(q.evaluate(CONTA) == n0 and q.evaluate("() => Stato.prendi('den').inizio") == '2026-12-24T10:00', '«Modifica» apre quell\'evento, da cambiare a mano'); q.keyboard.press('Escape'); q.wait_for_selector('.foglio', state='detached')
    scrivi('dentista giovedì alle 15'); q.get_by_role('button', name='Crea nuovo').click(); q.wait_for_function("n => Stato.tutti('evento').length + Stato.tutti('task').length === n", arg=n0 + 1); ok(q.evaluate("() => Stato.tutti('evento').filter(e => e.titolo === 'Dentista').map(e => e.inizio).sort()") == ['2026-12-24T10:00', '2026-12-24T15:00'], '«Crea nuovo» lo crea, con un tocco in più')
    q.evaluate("() => { Stato.unisci(Array.from({ length: 2000 }, (_, i) => ({ id: 'x' + i, type: 'evento', updatedAt: 1, titolo: 'Impegno numero ' + i, inizio: '2026-12-' + String(1 + i % 28).padStart(2, '0') + 'T09:00', fine: '2026-12-' + String(1 + i % 28).padStart(2, '0') + 'T10:00', tuttoIlGiorno: false }))); }")
    ms = q.evaluate("() => { const f = 'il dentista di giovedì è alle 12', r = rapidoPer(f), t = performance.timeOrigin && performance.now(); for (let i = 0; i < 20; i++) giaCe(f, r); return (performance.now() - t) / 20; }"); ok(ms < 40, 'con 2.000 eventi, a ogni tasto: %.1f ms' % ms)
    ok(not pe, 'nessun errore di pagina %s' % pe[:2]); b.close()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
