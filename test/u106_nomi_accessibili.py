"""U-106 (WCAG 4.1.2): ogni campo, interruttore e pulsante ha un nome che il lettore di schermo può leggere.
Prima: gli interruttori di Aspetto, Calendario e notifiche e Chiusura erano «casella di controllo» senza nome (18 + 7 + 1);
l'ora di «Inizio» e «Fine» dell'evento era un campo senza nome (la <label> nomina solo il primo campo che contiene);
i 5 colori della penna si chiamavano tutti «Colore».
Il nome si calcola come il browser (aria-labelledby, aria-label, <label>, testo del pulsante, title, placeholder).
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

SENZA = """(radice) => { const R = radice ? document.querySelector(radice) : document;
  const nome = e => { const lb = e.getAttribute('aria-labelledby');
    if (lb) return lb.split(/\\s+/).map(id => (document.getElementById(id) || {}).textContent || '').join(' ').trim();
    if ((e.getAttribute('aria-label') || '').trim()) return e.getAttribute('aria-label').trim();
    const l = e.labels ? [...e.labels].map(x => x.textContent.trim()).join(' ').trim() : ''; if (l) return l;
    if (e.tagName === 'BUTTON' || e.getAttribute('role') === 'button') { const t = e.textContent.trim(); if (t) return t; }
    return (e.title || e.getAttribute('placeholder') || '').trim(); };
  return [...R.querySelectorAll('input:not([type=hidden]), select, textarea, button, [role=switch], [role=button]')]
    .filter(e => e.getClientRects().length && !e.closest('[aria-hidden=true]'))
    .filter(e => !nome(e)).map(e => e.outerHTML.slice(0, 120)); }"""

SCHERMI = [('Oggi', "vai('oggi')"), ('Calendario', "vai('cal')"), ('Studio', "vai('studio')"), ('Biblioteca', "vai('biblioteca')"), ('Appunti', "vai('appunti')"),
           ('Promemoria', "vai('task')"), ('Altro', "UI.altroSez = ''; vai('altro')"),
           ('Altro › Aspetto', "UI.altroSez = 'aspetto'; vai('altro'); document.querySelectorAll('main details').forEach(d => d.open = true)"),
           ('Altro › Studio e AI', "UI.altroSez = 'studio'; vai('altro'); document.querySelectorAll('main details').forEach(d => d.open = true)"),
           ('Altro › Calendario e notifiche', "UI.altroSez = 'calendario'; vai('altro'); document.querySelectorAll('main details').forEach(d => d.open = true)"),
           ('Altro › Dati e backup', "UI.altroSez = 'dati'; vai('altro')")]
CHIUDI = "() => document.querySelectorAll('dialog, .foglio-sfondo, .visore').forEach(x => x.remove())"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    # specchio Google, notifiche e titoli accesi: compaiono anche gli interruttori per categoria
    pg.evaluate("() => Stato.salva({ ...imp(), gcal: true, ntfy: true, ntfyTopic: 'prova-u106', ntfyTitoli: true })")
    for n, js in SCHERMI:
        pg.evaluate(CHIUDI); pg.evaluate("() => { " + js + " }")
        pg.wait_for_function("() => document.querySelector('main') && document.querySelector('main').children.length > 0")
        r = pg.evaluate(SENZA, 'main')
        ok(not r, '%s: nessun controllo senza nome (%d: %s)' % (n, len(r), r[:3]))
    nInt = pg.evaluate("() => { UI.altroSez = 'calendario'; vai('altro'); return document.querySelectorAll('main .interruttore input[aria-label]').length; }")
    ok(nInt >= 8, 'Calendario e notifiche: gli interruttori hanno un nome (%d)' % nInt)

    # editor dell'evento: data e ora di Inizio e Fine
    pg.evaluate(CHIUDI); pg.evaluate("() => apriEvento()"); pg.wait_for_selector('dialog .riga input[type=time]')
    r = pg.evaluate(SENZA, 'dialog')
    ok(not r, 'editor evento: nessun controllo senza nome (%s)' % r[:3])
    ore = pg.evaluate("() => [...document.querySelectorAll('dialog .riga input[type=time]')].map(i => i.getAttribute('aria-label'))")
    ok(ore[:2] == ['Inizio (ora)', 'Fine (ora)'], 'editor evento: l\'ora si chiama «Inizio (ora)» e «Fine (ora)» (%s)' % ore)

    # chiusura della giornata
    pg.evaluate(CHIUDI); pg.evaluate("() => apriChiusura()"); pg.wait_for_selector('dialog .interruttore input')
    r = pg.evaluate(SENZA, 'dialog')
    ok(not r, 'Chiudi la giornata: nessun controllo senza nome (%s)' % r[:3])

    # penna: 5 colori con nomi diversi e stato premuto
    pg.evaluate(CHIUDI); pg.evaluate("vai('appunti')")
    pg.get_by_role('button', name='Nuovo appunto', exact=True).first.click()   # U-101: lo stato vuoto nomina il pulsante nel suo testo; pg.wait_for_selector('.appunto-modo')
    pg.locator('.appunto-modo button', has_text='A mano').click(); pg.wait_for_selector('.mano-barra .mano-cerchio')
    ok(pg.evaluate("document.querySelector('.mano-cerchio').getAttribute('aria-label')").startswith('Colori'), 'penna: il cerchio dei colori ha un nome')
    pg.locator('.mano-cerchio').click(); pg.wait_for_selector('.mano-colori .mano-colore')
    col = pg.evaluate("() => [...document.querySelectorAll('.mano-colori button.mano-colore')].map(b => [b.getAttribute('aria-label'), b.getAttribute('aria-pressed')])")
    ok(len(col) >= 5 and len({c[0] for c in col}) == len(col), 'penna: ogni colore ha un nome diverso (%s)' % [c[0] for c in col])
    ok(sum(c[1] == 'true' for c in col) == 1, 'penna: un solo colore risulta premuto (%s)' % [c[1] for c in col])
    pg.locator('.mano-colori button.mano-colore[aria-label="Colore rosso"]').click(); pg.wait_for_selector('.mano-colori', state='detached')
    ok('rosso' in pg.evaluate("document.querySelector('.mano-cerchio').getAttribute('aria-label')"), 'penna: il cerchio dice il colore scelto')
    pg.locator('.mano-cerchio').click(); pg.wait_for_selector('.mano-colori .mano-colore')
    pg.wait_for_function("() => (document.querySelector('.mano-colori button.mano-colore[aria-pressed=true]') || {}).ariaLabel === 'Colore rosso'", timeout=5000)
    ok(pg.evaluate("() => [...document.querySelectorAll('.mano-colori button.mano-colore[aria-pressed=true]')].map(b => b.getAttribute('aria-label'))") == ['Colore rosso'], 'penna: toccato il rosso, risulta premuto solo il rosso')
    r = pg.evaluate(SENZA, '.mano-barra') + pg.evaluate(SENZA, '.mano-opzioni')
    ok(not r, 'penna: nessun controllo senza nome nella barra (%s)' % r[:3])
    ok(not pagina_err, 'nessun errore in pagina (%s)' % pagina_err[:2])
    b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
