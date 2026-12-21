"""K-14: stile di stampa. Con media «print» (come quando si stampa o si salva in PDF):
- fondo bianco e testo nero anche col tema scuro;
- niente barra delle schede, «＋» flottante, avvisi, campo rapido, frecce e schede del Calendario (il titolo con le date resta);
- la pagina e la griglia oraria escono intere (prima: solo il pezzo visibile nello schermo, il resto tagliato dallo scorrimento interno).
Il PDF della settimana si genera davvero (Chromium) e occupa più di una pagina A4.
21/12: la linea «adesso» non si stampa. Dalle 23:56 alle 23:59 il suo pallino sporgeva sotto la griglia e il test era rosso solo a
quell'ora (CI del 14/12, 23:59 a Roma): l'ultimo caso fissa l'orologio alle 23:59 e controlla che a schermo la linea resti.
"""
import datetime, sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

STATO = """() => { const vis = s => { const e = document.querySelector(s); return !!e && getComputedStyle(e).display !== 'none' && e.getClientRects().length > 0; };
  const cs = getComputedStyle(document.body), m = document.querySelector('main'), g = document.querySelector('.gr-scroll');
  return { sfondo: cs.backgroundColor, testo: cs.color, barra: vis('.tabbar'), fab: vis('.fab'), rapido: vis('.rapido-box'), frecce: vis('.cal-nav .btn-ico'),
    titolo: vis('.cal-titolo'), mainTaglia: m.scrollHeight > m.clientHeight + 1, grigliaTaglia: g ? g.scrollHeight > g.clientHeight + 1 : null,
    alta: g ? Math.round(g.getBoundingClientRect().height) : 0 }; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    for tema, stile in (('chiaro', ''), ('scuro', '')):   # R13 (13/12): Vivace ritirato
        et = tema + (' ' + stile if stile else '')
        ctx = b.new_context(viewport={'width': 800, 'height': 900}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
        chiudi_rete(ctx, forza=True)
        pg = ctx.new_page(); pagina_err = []
        pg.on('pageerror', lambda e: pagina_err.append(str(e)))
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
        pg.evaluate("([t, s]) => { const i = imp(); i.tema = t; i.stile = s; Stato.salva(i); applicaTema(); vai('cal', 'settimana', oggi()); }", [tema, stile])
        pg.wait_for_selector('.gr-scroll')
        schermo = pg.evaluate(STATO)
        ok(schermo['barra'] and schermo['grigliaTaglia'], '%s · a schermo: barra visibile e griglia che scorre (com\'era: il controllo ha senso)' % et)
        pg.emulate_media(media='print')
        s = pg.evaluate(STATO)
        ok(s['sfondo'] in ('rgb(255, 255, 255)', 'rgba(0, 0, 0, 0)') and s['testo'] == 'rgb(0, 0, 0)', '%s · stampa: fondo bianco e testo nero (%s, %s)' % (et, s['sfondo'], s['testo']))
        ok(not (s['barra'] or s['fab'] or s['rapido'] or s['frecce']), '%s · stampa: niente barra, «＋», campo rapido e frecce (%s)' % (et, {k: s[k] for k in ('barra', 'fab', 'rapido', 'frecce')}))
        ok(s['titolo'], '%s · stampa: il titolo con le date resta' % et)
        ok(not s['mainTaglia'] and s['grigliaTaglia'] is False and s['alta'] > 900, '%s · stampa: pagina e griglia intere, nessun taglio (alta %d px)' % (et, s['alta']))
        if tema == 'chiaro':
            pdf = pg.pdf(format='A4', print_background=True)
            pagine = pdf.count(b'/Type /Page') - pdf.count(b'/Type /Pages')
            ok(pdf[:4] == b'%PDF' and pagine >= 2, 'stampa: il PDF della settimana si genera e ha tutte le ore (%d pagine A4)' % pagine)
            pg.emulate_media(media='screen')
            pg.evaluate("vai('oggi')"); pg.wait_for_selector('.pagina'); pg.emulate_media(media='print')
            ok(not pg.evaluate(STATO)['barra'], 'stampa di Oggi: niente barra delle schede')
        ok(not pagina_err, '%s: nessun errore in pagina (%s)' % (et, pagina_err[:2]))
        ctx.close()
    # 21/12: un minuto prima di mezzanotte (orologio fisso: l'esito non dipende dall'ora in cui gira la suite)
    ctx = b.new_context(viewport={'width': 800, 'height': 900}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pg.clock.install(time=datetime.datetime.fromisoformat('2026-12-14T23:59:10+01:00'))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.evaluate("vai('cal', 'settimana', oggi())"); pg.wait_for_selector('.gr-scroll')
    ADESSO = "() => [...document.querySelectorAll('.gr-adesso')].filter(e => e.getClientRects().length && e.getBoundingClientRect().width > 0).length"
    n = pg.evaluate(ADESSO); ok(n == 1, 'ore 23:59 · a schermo: la linea «adesso» si vede (%d)' % n)
    pg.emulate_media(media='print')
    n = pg.evaluate(ADESSO); ok(n == 0, 'ore 23:59 · stampa: niente linea «adesso» (%d)' % n)
    s = pg.evaluate(STATO)
    ok(not s['mainTaglia'] and s['grigliaTaglia'] is False, 'ore 23:59 · stampa: griglia intera, nessun taglio (alta %d px)' % s['alta'])
    ctx.close()
    b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
