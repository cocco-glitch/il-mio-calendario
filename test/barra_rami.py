"""N59.9 (26/12/2026, utente: «le sbarre di sotto vorrei che fossero quelle nuove»): barra a cinque voci dietro l'interruttore del layout nuovo.
- B1 spento: le sei voci di sempre, niente ingranaggio; B2 acceso: Home, Calendario, Studio, Biblioteca, Wind, ognuna apre la sua area;
- B3 niente si perde: ogni meta della barra vecchia si raggiunge dal nuovo (Altro dall'ingranaggio; Appunti in Studio › Materiali, due tocchi in più di prima, o tenendo premuto Materiali);
- B4 il numero dei promemoria, lo stesso di Altro, sta su Calendario e si dice a voce, non più sull'ingranaggio (utente, 26/12); aggiornamento pronto: puntino; B5 tenuto premuto: le stesse scorciatoie di prima;
- B6 Wind apre la sua pagina (utente, 26/12: prima un foglio) e con Indietro si torna a Home; spento dalle impostazioni non c'è; B7 sezioni nascoste rispettate, e chi nasconde Studio ma non gli Appunti li tiene in barra;
- B8 due tocchi per tornare al layout di prima; B9 niente sovrapposto, tagliato o sotto i 44 px a 360, 414, 820 e 1180 px, chiaro e scuro, testo grande; B10 con «Studio unico»."""
from playwright.sync_api import sync_playwright
import sys
from comune import servi, ruolo_url, chiudi_rete, attesa
from comune_ricalcola import CREA
from comune_rami import Raccolta
srv, BASE = servi(); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
    if not c: err.append(m)
VOCI = "() => [...document.querySelectorAll('.tabbar .tab-eti')].map(e => e.textContent)"
MALE = """() => { const o = [], R = e => e.getBoundingClientRect(), vis = e => R(e).width > 0;
  const t = document.querySelector('.testata h1'), az = [...document.querySelectorAll('.testata-azioni button')].filter(vis), g = document.createRange(); g.selectNodeContents(t); const rt = g.getBoundingClientRect();
  for (const b of az) { const r = R(b); if (r.left < rt.right - 1 && r.right > rt.left + 1 && r.top < rt.bottom - 1 && r.bottom > rt.top + 1) o.push('sul titolo: ' + (b.getAttribute('aria-label') || b.textContent)); }
  for (const b of [...az.filter(x => x.matches('.rm-ing')), ...document.querySelectorAll('.tabbar button, .rm-radici button')].filter(vis)) { const r = R(b); if (r.width < 43.5 || r.height < 43.5) o.push('piccolo: ' + b.textContent + ' ' + r.width + 'x' + r.height); if (r.right > innerWidth + 1 || r.left < -1) o.push('fuori: ' + b.textContent); }
  for (const e of document.querySelectorAll('.tab-eti')) { if (e.scrollWidth > e.clientWidth + 1) o.push('tagliato: ' + e.textContent); }
  const e = [...document.querySelectorAll('.tab-eti')].map(R); if (innerWidth < 900 && Math.max(...e.map(r => r.top)) - Math.min(...e.map(r => r.top)) > 1) o.push('etichette non in riga');
  for (let i = 1; i < e.length; i++) if (innerWidth < 900 && e[i].left < e[i - 1].right) o.push('etichette attaccate ' + i);
  if (document.documentElement.scrollWidth > innerWidth) o.push('la pagina scorre di lato'); return o; }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 740}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(ctx, forza=True)
    g = ctx.new_page(); g.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar')
    g.evaluate("""async () => { const k = ymd(oggi()), s = r => Stato.salva({ updatedAt: 0, ...r }, true);
      s({ id: 'ta-1', type: 'task', titolo: 'Uno', scadenza: k, priorita: 0, fatto: false }); s({ id: 'ta-2', type: 'task', titolo: 'Due', scadenza: ymd(piuGiorni(oggi(), -2)), priorita: 0, fatto: false });
      s({ id: 'no-1', type: 'appunto', titolo: 'Il cuore', testo: 'x' }); await Stato.scritto(); vai('oggi'); }""")
    scheda = lambda: g.evaluate("() => UI.scheda")
    tocca = lambda t: g.locator('.tabbar button', has_text=t).click()
    menu = lambda sel: (g.wait_for_function('() => performance.now() - lungoAppena > 600'), g.evaluate("s => { document.querySelector(s).dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true })); }", sel))   # 600 ms: la pausa voluta di lungo() fra due menu
    titoli = lambda: g.evaluate("() => [...document.querySelectorAll('.lungo-menu button')].map(e => e.innerText.split('\\n')[0].trim())")
    chiudi = lambda: (g.keyboard.press('Escape'), g.wait_for_function("() => !document.querySelector('.lungo-menu')"), g.wait_for_function('() => performance.now() - lungoAppena > 500'))
    ok(g.evaluate(VOCI) == ['Oggi', 'Calendario', 'Studio', 'Biblioteca', 'Appunti', 'Altro'] and not g.locator('.rm-ing').count(), 'B1 spento: le sei voci di sempre', g.evaluate(VOCI))
    n0 = g.inner_text('.tabbar .badge'); vecchi = {}
    for s in ('oggi', 'cal', 'studio', 'biblioteca', 'appunti', 'altro'): vecchi[s] = g.evaluate("s => MenuLungo.sezione(s).map(v => v.t)", s)
    ok(vecchi['cal'] == ['Giorno', 'Settimana', 'Mese', 'Agenda', 'Nuovo evento'], 'B5 le voci di sempre di «Calendario» sono ancora cinque', vecchi['cal'])
    accendi = "async () => { await caricaChunk('rami.js', () => typeof Rami !== 'undefined'); localStorage.setItem('imc-rami', '1'); vai('oggi'); }"
    g.evaluate(accendi); g.wait_for_selector('.rm-ing')
    ok(g.evaluate(VOCI) == ['Home', 'Calendario', 'Studio', 'Biblioteca', 'Wind'], 'B2 acceso: cinque voci', g.evaluate(VOCI))
    for t, s in (('Calendario', 'cal'), ('Studio', 'studio'), ('Biblioteca', 'biblioteca'), ('Home', 'oggi')):
        tocca(t); ok(scheda() == s and g.locator('.tabbar [aria-current]').count() == 1 and t in g.inner_text('.tabbar [aria-current]'), 'B2 «%s» apre la sua area e resta accesa' % t, scheda())
    tocca('Studio'); g.locator('.rm-apri', has_text='Materiali').click(); r = g.locator('.rm-b', has_text='Appunti e mappe'); ok('1 appunto' in r.inner_text(), 'B3 in Studio › Materiali «Appunti e mappe» dice quanti sono', r.inner_text()); r.locator('.rm-apri').click()
    ok(scheda() == 'appunti' and 'Studio' in g.inner_text('.tabbar [aria-current]') and g.locator('.fab').count() == 1, 'B3 Appunti in tre tocchi, con Studio acceso e il suo «+»', scheda())
    g.click('.indietro'); ok(scheda() == 'studio', 'B3 da Appunti si torna a Studio', scheda())
    p2 = ctx.new_page(); p2.clock.install(time='2027-01-11T09:20:00+01:00'); p2.goto(ruolo_url(BASE + 'index.html', 'ospite')); p2.wait_for_selector('.tabbar')   # con un piano le quattro strade stanno sotto la mappa del giorno: in fondo si vedono e si toccano
    p2.evaluate(CREA, ['BIO', 'Biologia', 10, 16, {'gradino': 1}, 'ai-r1']); p2.evaluate("() => Stato.scritto()"); p2.clock.set_system_time('2027-01-14T09:20:00+01:00'); p2.reload(); p2.wait_for_selector('.rm-ing'); p2.evaluate("() => Studio.pronto()"); p2.locator('.tabbar button', has_text='Studio').click(); p2.wait_for_selector('.rm-radici'); p2.evaluate("() => { document.querySelector('main').scrollTop = 1e6; }")
    y = p2.evaluate("() => { const l = [...document.querySelectorAll('.rm-radici button')], t = document.querySelector('.tabbar').getBoundingClientRect().top; return { nomi: l.map(b => b.lastChild.textContent), sotto: Math.max(...l.map(b => b.getBoundingClientRect().bottom)) - t, tocca: l.every(b => { const r = b.getBoundingClientRect(); return !!document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2)?.closest('.rm-radici'); }) }; }")
    ok(y['nomi'] == ['Materie', 'Ripassa', 'Materiali', 'Crea'] and y['tocca'] and y['sotto'] <= -8, 'B3 con un piano, sotto il giorno: Materie, Ripassa, Materiali, Crea, visibili e da toccare', y)
    p2.locator('.rm-pn').dispatch_event('contextmenu'); p2.wait_for_selector('.lungo-menu'); a = p2.evaluate("() => [...document.querySelectorAll('.lungo-menu button')].map(e => e.innerText.split('\\n')[0].trim())"); ok([x for x in a if x in ('Tutto il piano', 'Progressi', 'Gestisci')] == ['Tutto il piano', 'Progressi', 'Gestisci'], 'B5 tenuto premuto «Il piano»: le sue scorciatoie', a)
    p2.close()
    g.click('.rm-ing'); g.wait_for_selector('.rm-im .rm-b'); ok(scheda() == 'altro' and g.inner_text('.testata h1') == 'Impostazioni' and g.locator('.rm-im .rm-b').count() == 5, 'B3 l’ingranaggio apre le Impostazioni, in un tocco: cinque rami', scheda())
    n = g.evaluate("() => document.querySelector('#app').innerText.split('\\n').filter(r => r.trim() === 'Impostazioni').length"); ok(n == 1, 'B3 «Impostazioni» è scritto una volta sola', n)
    g.locator('.rm-im .rm-apri').first.click(); et = g.get_attribute('.indietro', 'aria-label'); g.click('.indietro'); ok(et == 'Torna a Impostazioni' and g.locator('.rm-tema').count() == 1, 'B3 da un ramo si torna alla mappa delle Impostazioni', et)
    nt = g.evaluate("() => Stato.tutti('task').filter(t => !t.fatto).map(t => t.titolo)"); tocca('Calendario'); g.wait_for_selector('.rm-cg'); g.locator('.rm button', has_text='Da fare').first.click(); ok(nt and attesa(g.wait_for_function, "n => n.some(t => document.querySelector('.rm-fa')?.innerText.includes(t)) && !!document.querySelector('.rm-un .rapido')", arg=nt, timeout=5000), 'B3 i promemoria restano a due tocchi: Calendario, Da fare; ci sono e se ne aggiunge uno', [nt, g.inner_text('main')])
    CAL = '.tabbar button:has-text("Calendario")'; et = g.get_attribute(CAL, 'aria-label'); ok(g.inner_text(CAL + ' .badge') == n0 == '2' and et == 'Calendario, 2 promemoria' and not g.locator('.rm-ing .badge').count() and g.get_attribute('.rm-ing', 'aria-label') == 'Impostazioni', 'B4 lo stesso numero di prima (%s) sta su Calendario, detto anche a voce, e non sull’ingranaggio' % n0, et)
    g.evaluate("() => vai('oggi')"); g.set_viewport_size({'width': 1180, 'height': 820}); a = g.inner_text(CAL + ' .badge'); g.set_viewport_size({'width': 360, 'height': 740}); g.evaluate("() => { window.__t = Stato.tutti('task').filter(t => !t.fatto && t.scadenza); Stato.salva({ ...__t[0], fatto: true }); }"); r = attesa(g.wait_for_function, "() => document.querySelector('.tabbar .badge')?.textContent === '1'", timeout=5000); v = g.get_attribute(CAL, 'aria-label'); g.evaluate("() => Stato.salva({ ...__t[0], fatto: false })"); ok(a == '2' and r and v == 'Calendario, 1 promemoria' and attesa(g.wait_for_function, "() => document.querySelector('.tabbar .badge')?.textContent === '2'", timeout=5000), 'B4 il numero c’è anche con la barra laterale, e cala con la spunta', [a, v])
    g.evaluate("() => { window.__pr = Aggiornamento.pronto; Aggiornamento.pronto = () => true; Stato.tutti('task').forEach(t => Stato.salva({ ...t, fatto: true }, true)); vai('oggi'); }")
    ok(not g.locator('.tabbar .badge').count() and g.get_attribute(CAL, 'aria-label') == 'Calendario' and g.locator('.rm-ing .punto-agg').count() == 1 and 'aggiornamento pronto' in g.get_attribute('.rm-ing', 'aria-label'), 'B4 senza promemoria il numero sparisce, e l’aggiornamento pronto si vede e si dice'); a = g.evaluate("() => { Aggiornamento.pronto = () => false; Rami.punto(); const p = document.querySelectorAll('.rm-ing .punto-agg').length, b = document.querySelector('.rm-ing'); Aggiornamento.pronto = () => true; Rami.punto(); return [p, document.querySelectorAll('.rm-ing .punto-agg').length, b === document.querySelector('.rm-ing')]; }"); ok(a == [0, 1, True], 'B4 l’aggiornamento che arriva a schermata ferma accende il puntino senza ridisegnare', a); g.evaluate("() => { Aggiornamento.pronto = __pr; }")
    for i, s in enumerate(('oggi', 'cal', 'studio', 'biblioteca')):
        g.evaluate("i => { document.querySelectorAll('.tabbar button')[i].id = 'v' + i; }", i); menu('#v%d' % i); g.wait_for_selector('.lungo-menu'); t = titoli(); att = [x for x in vecchi[s] if s != 'cal' or x not in ('Giorno', 'Agenda')]; ok([x for x in vecchi[s] if x in t] == att, 'B5 tenuto premuto «%s»: le scorciatoie di prima%s' % (s, ', senza Giorno e Agenda (viste tolte, utente 26/12)' if s == 'cal' else ''), (t, att)); chiudi()
    menu('.rm-ing'); g.wait_for_selector('.lungo-menu'); t = titoli(); ok([x for x in vecchi['altro'] if x in t] == vecchi['altro'], 'B5 tenuto premuto l’ingranaggio: quelle di Altro', (t, vecchi['altro'])); chiudi()
    tocca('Studio'); g.locator('.rm-radici button', has_text='Materiali').click(); g.locator('.rm-apri', has_text='Appunti e mappe').evaluate("e => { e.id = 'v-app'; }"); menu('#v-app'); g.wait_for_selector('.lungo-menu'); t = titoli(); ok([x for x in vecchi['appunti'] if x in t] == vecchi['appunti'], 'B5 tenuta premuta la riga: quelle di Appunti', (t, vecchi['appunti'])); chiudi()
    tocca('Home'); tocca('Wind'); g.wait_for_selector('.rm-w .rm-cam input'); ok(scheda() == 'wind' and g.locator('.rm-w .rm-wt .m-anello').count() == 1 and g.locator('.tabbar [aria-current=page]').all_inner_texts() == ['Wind'], 'B6 Wind apre la sua pagina, a colori, e la barra lo segna', scheda()); g.go_back(); g.wait_for_function("() => !document.querySelector('.rm-w')"); ok(scheda() == 'oggi', 'B6 Indietro torna a Home', scheda())
    menu('.rm-wind'); g.wait_for_selector('.lungo-menu'); ok('Scrivi' in titoli(), 'B6 tenuto premuto Wind: le sue scorciatoie', titoli()); chiudi()
    g.evaluate("() => { localStorage.setItem('imc-mascotte', '0'); disegna(); }"); ok(g.evaluate(VOCI) == ['Home', 'Calendario', 'Studio', 'Biblioteca'], 'B6 Wind spento dalle impostazioni non sta in barra', g.evaluate(VOCI)); g.evaluate("() => { localStorage.removeItem('imc-mascotte'); disegna(); }")
    nasc = lambda l: g.evaluate("l => { const i = imp(); i.tabNascoste = l; Stato.salva(i); vai('oggi'); }", l)
    nasc(['cal', 'appunti']); a = g.evaluate(VOCI); tocca('Studio'); g.locator('.rm-radici button', has_text='Materiali').click(); g.wait_for_function("() => document.querySelector('.testata h1').textContent === 'Materiali'"); ok(a == ['Home', 'Studio', 'Biblioteca', 'Wind'] and not g.locator('.rm-b', has_text='Appunti e mappe').count(), 'B7 Calendario e Appunti nascosti: fuori dalla barra e da Studio', a)
    nasc(['studio']); a = g.evaluate(VOCI); tocca('Appunti'); ok(a == ['Home', 'Calendario', 'Appunti', 'Biblioteca', 'Wind'] and scheda() == 'appunti' and g.locator('.tabbar [aria-current]').count() == 1 and not g.locator('.indietro').count(), 'B7 Studio nascosto: gli Appunti restano in barra', a); nasc(['studio', 'appunti']); a = g.evaluate(VOCI); ok(a == ['Home', 'Calendario', 'Biblioteca', 'Wind'], 'B7 nascosti tutti e due: nessuno dei due', a); nasc([])
    g.evaluate("() => Stato.tutti('task').forEach(t => Stato.salva({ ...t, fatto: false }, true))")
    for w, h, tema, sc in ((360, 740, 'chiaro', 1), (360, 740, 'scuro', 1.3), (414, 896, 'chiaro', 1.3), (820, 1180, 'chiaro', 1), (1180, 820, 'scuro', 1)):
        g.set_viewport_size({'width': w, 'height': h}); g.evaluate("([t, s]) => { const i = imp(); i.tema = t; i.scala = s; Stato.salva(i); applicaTema(); }", [tema, sc]); rac = Raccolta(MALE)
        for s in ('oggi', 'cal', 'studio', 'appunti', 'biblioteca', 'altro', 'task'): g.evaluate("s => { UI.altroSez = null; vai(s); }", s); ok(attesa(g.wait_for_function, "s => document.querySelector('main').dataset.scheda.startsWith(s) && (s !== 'studio' || document.querySelector('.rm.pagina')) && !document.getAnimations().some(a => a.playState === 'running' && a.effect.getComputedTiming().iterations !== Infinity)", arg=s, timeout=5000), 'B9 %s ferma a %d px' % (s, w)); rac.guarda(g, s)
        e = rac.esito(g, 7, '.tabbar button'); ok(e[0], 'B9 %dx%d %s testo %s: niente sovrapposto, tagliato o piccolo' % (w, h, tema, sc), e[1])
    g.set_viewport_size({'width': 360, 'height': 740}); g.evaluate("() => { const i = imp(); i.tema = 'chiaro'; i.scala = 1; Stato.salva(i); applicaTema(); window.__sy = { ...Drive.stato }; Object.assign(Drive.stato, { sync: 'ok', ultimoSync: Date.now() }); }"); rac = Raccolta(MALE)
    for s in ('oggi', 'cal', 'studio', 'biblioteca', 'altro'):
        g.evaluate("s => { UI.altroSez = null; vai(s); }", s); ok(s != 'studio' or attesa(g.wait_for_selector, '.pagina.rm', timeout=5000), 'B11 %s disegnata' % s)
        y = g.evaluate("() => { const t = document.querySelector('.testata h1').getBoundingClientRect(), b = document.querySelector('.rm-ing').getBoundingClientRect(); return b.top < t.bottom; }"); rac.male += [] if y else [s + ' a capo']; rac.guarda(g, s)
    e = rac.esito(g, 5, '.tabbar button'); ok(e[0], 'B11 con Drive collegato, a 360 px titolo e pulsanti restano su una riga', e[1])
    a = g.evaluate("() => { Object.assign(Drive.stato, { sync: 'errore', messaggio: 'accesso scaduto' }); aggiornaSyncInd(); const s = document.querySelectorAll('.sync-ind'), b = document.querySelector('.rm-ing'); return [s.length, b.contains(s[0]), s[0].getAttribute('aria-label'), s[0].firstChild.className, b.getAttribute('aria-labelledby').split(' ').every(i => document.getElementById(i))]; }")
    ok(a[0] == 1 and a[1] and 'accesso scaduto' in a[2] and 'sync-errore' in a[3] and a[4], 'B11 il pallino di Drive sta sull’ingranaggio e cambia dal vivo, anche a voce', a)
    g.evaluate("() => { window.__log = 0; window.__li = Drive.login; Drive.login = () => { __log++; }; vai('oggi'); }"); g.click('.rm-ing'); a = g.inner_text('.rm-b.tratteggio'); g.locator('.rm-b.tratteggio .rm-apri').click(); g.locator('.rm-st button', has_text='Accedi').click(); ok('Accedi a Google Drive' in a and g.evaluate("() => __log") == 1, 'B11 accesso scaduto: ingranaggio, «Accedi a Google Drive», Accedi', a); g.evaluate("() => { Drive.login = __li; Object.assign(Drive.stato, __sy); }")
    for z in (1.3, 1.5):
        g.evaluate("z => { Stato.salva({ ...imp(), scala: z }); applicaTema(); vai('altro'); }", z); l = g.evaluate("() => { const m = document.querySelector('main'); return [m.scrollWidth, m.clientWidth]; }"); ok(l[0] <= l[1], 'B12 Impostazioni a testo %s: niente scorrimento di lato' % z, l)
    g.evaluate("() => { Stato.salva({ ...imp(), scala: 1 }); applicaTema(); }")
    g.evaluate("() => { const i = imp(); i.strutturaNuova = true; Stato.salva(i); vai('studio'); }"); su = g.evaluate("() => studioNuovo()")
    if su:
        g.click('.rm-pn'); g.locator('.rm-tre button', has_text='Punti deboli').click(); ok(scheda() == 'progressi' and 'Studio' in g.inner_text('.tabbar [aria-current]'), 'B10 «Studio unico»: la pagina Progressi in tre tocchi: Studio, Il piano, Punti deboli', scheda())
    else: ok(False, 'B10 «Studio unico» non si è acceso: la prova non misura niente')
    g.evaluate("() => { const i = imp(); i.strutturaNuova = false; Stato.salva(i); vai('oggi'); }"); g.click('.rm-ing'); q = g.locator('.rm-radici button:has-text("Layout")'); y = q.bounding_box(); q.click(); ok(y['y'] + y['height'] < 660 and g.evaluate(VOCI) == ['Oggi', 'Calendario', 'Studio', 'Biblioteca', 'Appunti', 'Altro'] and g.evaluate("() => localStorage.getItem('imc-rami')") is None, 'B8 ingranaggio, «Layout»: due tocchi e senza scorrere', (y, g.evaluate(VOCI)))
    b.close()
srv.shutdown(); print('\nTUTTO OK' if not err else '\nFALLITI: %d %s' % (len(err), err)); sys.exit(1 if err else 0)
