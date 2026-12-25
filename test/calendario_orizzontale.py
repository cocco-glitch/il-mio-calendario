"""I6 (23/12/2026, scelta dell'utente): il Calendario col telefono girato. Prima sopra la griglia stavano testata, comandi, viste e campo rapido su 4 righe:
95 px di calendario a 844×390, 22 col testo al massimo, e nessuna ora visibile.
- a 844×390, 667×375 e 932×430: almeno 160 px di calendario, almeno una riga delle ore intera nella settimana, niente di lato, niente uno sopra l'altro;
- col testo al massimo (1,25) almeno 100 px; - il «+» sta nella testata, ne resta uno solo e apre «Nuovo»; tutti i comandi si toccano davvero;
- in verticale e su iPad non cambia nulla (posizioni come prima).
Uso: python3 test/calendario_orizzontale.py (IMC_TEST_DIST = un'altra build)"""
import re
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete, FERMO
srv, BASE = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
MIS = """() => { const nav = document.querySelector('.tabbar').getBoundingClientRect(), pag = document.querySelector('.pagina.cal'), corpo = pag.lastElementChild.getBoundingClientRect(), basso = nav.width > nav.height ? nav.top : innerHeight;
  const vis = [...document.querySelectorAll('.testata-azioni button, .cal-nav button, .cal-barra .segmenti button, .rapido-box input, .rapido-box button, .fab')].filter(e => e.checkVisibility() && e.getClientRects().length);
  const coperti = vis.filter(e => { const r = e.getBoundingClientRect(), s = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return !(s && (e === s || e.contains(s))); }).map(e => e.getAttribute('aria-label') || e.textContent);
  const ore = [...document.querySelectorAll('.gr-scroll *')].filter(e => /^\\d\\d:00$/.test(e.textContent.trim()) && !e.children.length).map(e => e.getBoundingClientRect()), sc = document.querySelector('.gr-scroll')?.getBoundingClientRect();
  return { utili: Math.round(basso - corpo.top), alto: Math.round(corpo.top), coperti, ore: ore.filter(r => sc && r.top >= sc.top - 1 && r.bottom <= basso).length, lato: document.documentElement.scrollWidth - innerWidth,
    fuori: vis.filter(e => { const r = e.getBoundingClientRect(); return r.right > innerWidth + 1 || r.left < -1 || e.matches('.segmenti button') && e.scrollWidth > e.clientWidth + 1; }).map(e => e.textContent), piu: vis.filter(e => e.getAttribute('aria-label') === 'Nuovo').map(e => e.className) }; }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    for w, h, s, minimo in [(844, 390, 1, 200), (667, 375, 1, 160), (932, 430, 1, 200), (844, 390, 1.25, 100), (390, 844, 1, None), (1180, 820, 1, None)]:
        ctx = b.new_context(bypass_csp=True, viewport={'width': w, 'height': h}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(ctx, forza=True)
        pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
        pg.evaluate("s => { document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); const i = imp(); i.scala = s; Stato.salva(i, true); document.documentElement.style.setProperty('--scala', String(s)); }", s)
        for v in ('settimana', 'mese', 'giorno', 'agenda'):
            pg.evaluate("v => { UI.vista = v; UI.data = piuGiorni(oggi(), v === 'mese' ? 40 : 9); vai('cal'); }", v); pg.wait_for_selector('.cal-barra'); pg.wait_for_function(FERMO); r = pg.evaluate(MIS)
            if minimo is None: ok(r['alto'] == 229 and len(r['piu']) == 1, '%d×%d %s: come prima (inizia a %s px)' % (w, h, v, r['alto'])); continue
            ok(r['utili'] >= minimo and not r['coperti'] and not r['fuori'] and r['lato'] <= 0, '%d×%d testo %s %s: %d px di calendario, tutto toccabile (%s)' % (w, h, s, v, r['utili'], [r['coperti'], r['fuori'], r['lato']]))
            if v == 'settimana': ok(r['ore'] >= 1, '%d×%d testo %s: si vedono %d ore' % (w, h, s, r['ore'])); ok(len(r['piu']) == 1 and 'fab' not in r['piu'][0], '%d×%d un solo «+», nella testata (%s)' % (w, h, r['piu']))
        if (w, s) == (667, 1):
            pg.evaluate("() => { for (let i = 0; i < 5; i++) Stato.salva({ id: 'ev-t' + i, type: 'evento', updatedAt: 0, titolo: 'Convegno ' + i, tuttoIlGiorno: true, inizio: ymd(oggi()), fine: ymd(oggi()) }, true); UI.vista = 'giorno'; UI.data = oggi(); vai('cal'); }"); pg.wait_for_selector('.gr-fascia .mese-chip >> nth=4'); pg.wait_for_function(FERMO)
            r = pg.evaluate(MIS); x = pg.locator('.gr-fascia .mese-chip').nth(4); x.scroll_into_view_if_needed(); f, z = pg.locator('.gr-fascia').bounding_box(), x.bounding_box()
            ok(r['ore'] >= 1 and z['y'] + z['height'] <= f['y'] + f['height'] + 1, 'Giorno con 5 voci «tutto il giorno»: %d ore visibili e la quinta voce si raggiunge scorrendo' % r['ore'])
            pg.locator('.rapido-box input').click(); pg.wait_for_function(FERMO); c = pg.locator('.rapido-box input').bounding_box()
            ok(c['width'] >= 400 and not pg.locator('.tabbar').is_visible(), 'mentre si scrive il campo rapido è largo %d px e la barra in basso si toglie' % c['width'])
            pg.locator('.rapido-box input').blur(); pg.wait_for_selector('.tabbar'); ok(pg.locator('.scrive').count() == 0, 'finito di scrivere la barra torna')
        if minimo == 200 and w == 844:
            pg.locator('.testata-azioni [aria-label=Nuovo]').click(); pg.wait_for_selector('dialog[open]'); t = pg.inner_text('dialog[open]'); ok('Evento' in t and 'Promemoria' in t, 'il «+» della testata apre «Nuovo» (%s)' % ' '.join(t.split())[:60])
        ctx.close()
    # 24/12: la prova cadeva fra mezzanotte e le 2, quando la griglia parte dall'inizio. Ore scomode con l'orologio fissato, anche nel giorno del cambio d'ora (28/03 e 31/10/2027)
    for quando in ('2026-12-24T00:20:00+01:00', '2026-12-24T01:10:00+01:00', '2026-12-24T23:40:00+01:00', '2027-03-28T00:20:00+01:00', '2027-03-28T03:10:00+02:00', '2027-10-31T00:20:00+02:00', '2027-10-31T02:30:00+01:00'):
        ctx = b.new_context(bypass_csp=True, viewport={'width': 844, 'height': 390}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(ctx, forza=True)
        pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.clock.install(time=quando); pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar'); n = {}
        for s in (1, 1.25):
            pg.evaluate("s => { document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); const i = imp(); i.scala = s; Stato.salva(i, true); document.documentElement.style.setProperty('--scala', String(s)); }", s)
            for v, fra in (('settimana', 0), ('giorno', 0), ('settimana', 9), ('giorno', 9)): pg.evaluate("([v, n]) => { vai('oggi'); UI.vista = v; UI.data = piuGiorni(oggi(), n); vai('cal'); }", [v, fra]); pg.wait_for_selector('.cal-barra'); pg.wait_for_function(FERMO); n['%s +%d testo %s' % (v, fra, s)] = pg.evaluate(MIS)['ore']
        ok(all(x >= 1 for x in n.values()), '844×390 alle %s: si vede sempre almeno un’ora (%s)' % (quando[:16].replace('T', ' '), n)); ctx.close()
    # 25/12: sotto il mese l'ultimo impegno restava dietro la barra in basso, anche scorrendo fino in fondo. Uno o tanti impegni, Mese e Agenda, girato e in verticale
    FONDO = """() => { const m = document.querySelector('main'), l = [...document.querySelectorAll('.giorno-sel, .agenda-giorno')].pop(); m.scrollTop = 1e6; const t = document.querySelector('.tabbar').getBoundingClientRect(), giu = t.top > innerHeight / 2, r = l.getBoundingClientRect(), u = [...l.querySelectorAll('.voce-lista')].pop(), z = u && u.getBoundingClientRect(), su = z && document.elementFromPoint(z.left + z.width / 2, z.bottom - 3);
      return { tocca: !u || u.contains(su), conto: l.querySelectorAll('.voce-lista').length, resto: Math.round((giu ? t.top : innerHeight) - r.bottom), lato: document.documentElement.scrollWidth - innerWidth }; }"""
    for w, h, s in [(844, 390, 1), (740, 360, 1), (844, 390, 1.25), (667, 375, 1), (667, 375, 1.25), (932, 430, 1), (390, 844, 1)]:
        ctx = b.new_context(bypass_csp=True, viewport={'width': w, 'height': h}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(ctx, forza=True)
        pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar'); x = {}
        pg.evaluate("s => { document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); const i = imp(); i.scala = s; Stato.salva(i, true); document.documentElement.style.setProperty('--scala', String(s)); }", s)
        for n in (0, 1, 6):
            pg.evaluate("n => { const g = ymd(oggi()); for (let i = 0; i < n; i++) Stato.salva({ id: 'ev-f' + i, type: 'evento', updatedAt: 0, titolo: 'Impegno ' + i, tuttoIlGiorno: false, inizio: g + 'T' + pad2(9 + i) + ':00', fine: g + 'T' + pad2(9 + i) + ':50' }, true); }", n)
            for v in ('mese', 'agenda') if n else ('mese',): pg.evaluate("v => { vai('oggi'); UI.vista = v; UI.data = oggi(); vai('cal'); }", v); pg.wait_for_selector('.giorno-sel .voce-lista, .agenda-giorno .voce-lista' if n else '.giorno-sel'); pg.wait_for_function(FERMO); x['%s con %d' % (v, n)] = pg.evaluate(FONDO)
        ok(all(r['conto'] == int(k[-1]) and r['tocca'] and r['resto'] >= 8 and (r['resto'] <= 40 * s or k[0] == 'a') and r['lato'] <= 0 for k, r in x.items()), '%d×%d testo %s: scorrendo in fondo l’ultimo impegno sta sopra la barra (%s)' % (w, h, s, {k: r['resto'] for k, r in x.items()})); ctx.close()
    # D (23/12): il tocco che chiude la scrittura fa quello che si è toccato, girato e in verticale, col campo pieno e vuoto
    for w, h, testo in [(844, 390, 'Dentista domani 15:30'), (844, 390, ''), (390, 844, ''), (390, 844, 'Dentista domani 15:30')]:
        ctx = b.new_context(bypass_csp=True, viewport={'width': w, 'height': h}, has_touch=True, is_mobile=True, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(ctx, forza=True)
        pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
        pg.evaluate("() => { document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); const g = ymd(oggi()); for (let i = 0; i < 23; i++) Stato.salva({ id: 'ev-o' + i, type: 'evento', updatedAt: 0, titolo: 'Impegno ' + String.fromCharCode(65 + i), tuttoIlGiorno: false, inizio: g + 'T' + pad2(i) + ':00', fine: g + 'T' + pad2(i) + ':50' }, true); UI.vista = 'giorno'; UI.data = oggi(); vai('cal'); }")
        pg.locator('.rapido-box input').tap(); pg.locator('.rapido-box input').fill(testo); pg.wait_for_function(FERMO)
        x = pg.evaluate("() => { const s = document.querySelector('.gr-scroll').getBoundingClientRect(), e = [...document.querySelectorAll('.gr-ev')].find(e => { const r = e.getBoundingClientRect(); return r.top >= s.top && r.bottom <= Math.min(s.bottom, innerHeight); }), r = e.getBoundingClientRect(); return [e.textContent, r.left + r.width / 2, r.top + 6]; }")
        pg.touchscreen.tap(x[1], x[2]); pg.wait_for_selector('dialog[open], .foglio'); t = pg.locator('dialog[open], .foglio').first.evaluate("e => e.textContent + [...e.querySelectorAll('input')].map(i => i.value).join(' ')")
        n = re.search(r'Impegno [A-Z]', x[0])[0]; ok(n in t, '%d×%d, campo «%s»: toccando «%s» si apre quello (%s)' % (w, h, testo, n, ' '.join(t.split())[:50])); ctx.close()
    b.close()
print('TUTTO OK calendario col telefono girato' if not err else 'ERRORI: %d' % len(err)); raise SystemExit(1 if err else 0)
