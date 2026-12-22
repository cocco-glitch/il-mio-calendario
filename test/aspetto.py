# Redesign blocco 1 (27/11/2026): fondamenta dell'aspetto. Contrasto ≥ 4,5:1 (WCAG 2.1 AA) delle coppie di token nei due temi,
# testo sopra l'accento calcolato per TUTTI gli accenti di Aspetto, font locale Atkinson caricato e in cache del service worker,
# nessuna etichetta in maiuscolo tracciato. 0 chiamate di rete esterne.
import os, re, http.server, threading, functools
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attesa
RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'
srv, _ = servi(RADICE)
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
URL = ruolo_url(URL, 'owner')  # K-12: proprietario locale esplicito (senza ?ruolo=owner la prova locale gira come utente qualunque)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

CONTRASTO = """(coppie) => { const v = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const rgb = c => { const d = document.createElement('div'); d.style.color = c; document.body.appendChild(d); const x = getComputedStyle(d).color.match(/[\\d.]+/g).slice(0, 3).map(Number); d.remove(); return x; };
  const lum = c => { const l = rgb(c).map(x => { x /= 255; return x <= .03928 ? x / 12.92 : Math.pow((x + .055) / 1.055, 2.4); }); return .2126 * l[0] + .7152 * l[1] + .0722 * l[2]; };
  return coppie.map(([a, b]) => { const A = lum(v(a)), B = lum(v(b)); return [a + '/' + b, Math.round((Math.max(A, B) + .05) / (Math.min(A, B) + .05) * 100) / 100]; }); }"""
COPPIE = [['--testo', '--bg'], ['--testo', '--sup'], ['--testo', '--sup2'], ['--tenue', '--bg'], ['--tenue', '--sup'], ['--tenue', '--sup2'],
          ['--accento-testo', '--sup'], ['--accento-testo', '--sup2'], ['--su-accento', '--accento'], ['--rosso', '--sup'],
          ['--serie-testo', '--serie-bg'], ['--su-ok', '--ok'], ['--testo', '--ok-bg']]   # D2: ruoli del gioco

with sync_playwright() as p:
    ctx = p.chromium.launch().new_context(viewport={'width': 375, 'height': 760})
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    accenti = pg.evaluate("ACCENTI")
    ok(accenti[0] == '#0f6e78', 'accento predefinito: verde petrolio (%s)' % accenti[0])
    for stile in ['']:   # R13 (13/12): lo stile «Vivace» è ritirato, resta solo la combinazione A
      for tema in ['chiaro', 'scuro']:
        peggiori = []
        for a in accenti + ['#5b3df5']:
            pg.evaluate("([t, a, s]) => { const i = imp(); i.tema = t; i.accento = a; i.stile = s; applicaTema(); }", [tema, a, stile])
            for nome, c in pg.evaluate(CONTRASTO, COPPIE):
                if c < 4.5: peggiori.append('%s %s %.2f' % (a, nome, c))
        ok(not peggiori, 'stile %s, tema %s: tutte le coppie ≥ 4,5:1 con i %d accenti %s' % (stile or 'attuale', tema, len(accenti) + 1, peggiori[:4]))
    pg.evaluate("() => { const i = imp(); i.stile = 'vivace'; i.tema = 'chiaro'; delete i.accento; applicaTema(); }")
    ok(pg.evaluate("[document.documentElement.dataset.stile || '', getComputedStyle(document.documentElement).getPropertyValue('--accento').trim()]") == ['', '#0f6e78'], 'Vivace ritirato (13/12): uno stile «vivace» salvato è ignorato, accento petrolio')
    pg.evaluate("() => { const i = imp(); i.accento = '#e9a23b'; applicaTema(); }")
    ok(pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--accento').trim()") == '#e9a23b', "l'accento scelto dall'utente resta")
    pg.evaluate("() => { const i = imp(); i.stile = ''; applicaTema(); }")
    pg.evaluate("() => { const i = imp(); delete i.accento; i.tema = 'chiaro'; applicaTema(); }")
    ok(pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--accento').trim()") == '#0f6e78', 'senza scelta (o col vecchio blu predefinito) l\'accento è il nuovo')
    pg.evaluate("() => { imp().accento = '#2f6bea'; applicaTema(); }")
    ok(pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--accento').trim()") == '#0f6e78', 'il vecchio blu predefinito #2f6bea migra al nuovo')
    pg.evaluate("document.fonts.load('16px \"Atkinson Next\"')"); pg.wait_for_timeout(500)
    ok(pg.evaluate("document.fonts.check('16px \"Atkinson Next\"') && [...document.fonts].some(f => f.family.includes('Atkinson') && f.status === 'loaded')"), 'font Atkinson Next caricato dal sito (nessuna rete esterna)')
    ff = pg.evaluate("getComputedStyle(document.body).fontFamily")
    ok('Atkinson Next' in ff.split(',')[0], 'il corpo usa Atkinson Next (%s)' % ff[:60])
    sw = open(os.path.join(RADICE, 'sw.js'), encoding='utf-8').read()
    ok('font/atkinson-hyperlegible-next-latin-400-normal.woff2' in sw and 'latin-600' in sw and 'newsreader-latin-500' in sw, 'font nella cache del service worker (funziona offline)')
    css = pg.evaluate("[...document.styleSheets].flatMap(s => { try { return [...s.cssRules].map(r => r.cssText); } catch (e) { return []; } }).join('\\n')")
    ok('uppercase' not in css, 'nessuna etichetta in maiuscolo tracciato')
    ok(os.path.exists(os.path.join(RADICE, 'font', 'OFL.txt')), 'licenza OFL distribuita con il font')
    # blocco 2: transizione tra sezioni e onda al tocco
    pg.evaluate("() => { const i = imp(); i.tema = 'chiaro'; applicaTema(); window._vt = 0; const o = document.startViewTransition.bind(document); document.startViewTransition = f => { window._vt++; return o(f); }; }")
    pg.evaluate("() => { window._vtFine = 0; const r = document.documentElement; new MutationObserver((_, o) => { if (!('vt' in r.dataset)) { window._vtFine = performance.now(); o.disconnect(); } }).observe(r, { attributes: true }); }")
    t0 = pg.evaluate("performance.now()"); pg.locator('.tabbar button', has_text='Studio').click()
    # 08/12: non 500 ms fissi (WebKit in CI rosso, ma verde al giro prima con lo stesso CSS): la fine della transizione.
    # Tetto 2 s = la chiusura forzata di transizione() a 1,5 s (src/09-main.ts) più margine: oltre, il segno è davvero rimasto
    try: pg.wait_for_function("() => window._vt === 1 && !('vt' in document.documentElement.dataset)", timeout=2000); finita = True
    except Exception: finita = False
    ok(pg.evaluate("window._vt") == 1 and 'verso' not in pg.evaluate("Object.keys(document.documentElement.dataset)") and pg.evaluate("UI.scheda") == 'studio', 'tocco sulla barra: View Transition in dissolvenza (14/12: senza verso), poi la vista giusta')
    ok(finita, 'a transizione finita nessun segno residuo (niente doppia animazione; tolto dopo %s ms dal clic, tetto 2000)'
       % (round(pg.evaluate("window._vtFine") - t0) if pg.evaluate("window._vtFine") else 'mai'))
    # 19/12: come sopra, si aspetta la fine della transizione (tetto 2 s) invece di 500 ms fissi: su WebKit in CI l'andata a Studio
    # (ora apre il Piano) è finita a 643 ms e il ritorno a Oggi non era ancora disegnato a 500 ms
    pg.locator('.tabbar button', has_text='Oggi').click()
    attesa(lambda: pg.wait_for_function("() => UI.scheda === 'oggi' && window._vt === 2", timeout=2000))
    ok(pg.evaluate("UI.scheda") == 'oggi' and pg.evaluate("window._vt") == 2, 'tornando a Oggi la stessa dissolvenza (nessun verso)')
    pg.evaluate("vai('studio')")
    ok(pg.evaluate("UI.scheda") == 'studio' and pg.evaluate("window._vt") == 2, 'vai() dal codice resta sincrono (nessuna transizione)')
    b = pg.locator('.studio-altro:visible').first; b.scroll_into_view_if_needed(); bb = b.bounding_box()   # 03/12: il vecchio primo .btn (pacchetti da Drive) non c'è più
    pg.mouse.move(bb['x'] + 10, bb['y'] + 8); pg.mouse.down()
    # 14/12 (allineamento degli effetti, scelta dell'utente): niente onda decorativa; il tocco si vede dalla pressione (scala)
    ok(b.evaluate("e => !e.classList.contains('onda') && getComputedStyle(e, '::after').animationName === 'none'"), 'al tocco nessuna onda decorativa')
    # La prova riguarda pointerdown: rilasciare fuori evita di avviare anche l'azione
    # del primo pulsante, che dipende dai pacchetti già caricati (es. aggiorna Drive).
    pg.mouse.move(0, 0); pg.mouse.up()
    pg.emulate_media(reduced_motion='reduce'); pg.evaluate("vai('oggi')")
    pg.locator('.tabbar button', has_text='Studio').click(); pg.wait_for_timeout(300)
    ok(pg.evaluate("window._vt") == 2, 'riduci movimento: nessuna transizione')
    # blocco 3: sfondo a puntini, vivo al tocco solo fuori dallo studio
    pg.emulate_media(reduced_motion='no-preference'); pg.evaluate("vai('oggi')"); pg.wait_for_timeout(100)
    R = "document.documentElement"
    ok(pg.evaluate(R + ".dataset.sfondo") == 'vivo' and 'radial-gradient' in pg.evaluate("getComputedStyle(document.body, '::before').backgroundImage"), 'Oggi: sfondo a puntini vivo')
    # Lettura e controllo della geometria insieme: un ridisegno/una transizione
    # può rendere temporaneamente priva di box la pagina appena selezionata.
    vuoto = pg.wait_for_function("""() => {
      const r = document.querySelector('main .pagina')?.getBoundingClientRect();
      return UI.scheda === 'oggi' && r?.width > 0 && r.height > 0 ? {x:r.x, y:r.y} : null;
    }""").json_value()
    pg.evaluate(R + ".classList.remove('tocco')"); pg.mouse.click(4, vuoto['y'] + 200)
    ok(pg.evaluate(R + ".classList.contains('tocco')") and pg.evaluate("getComputedStyle(document.body, '::after').animationName") == 'sboccia'
       and pg.evaluate(R + ".style.getPropertyValue('--sx')") == '4px', 'tocco su uno spazio vuoto: i puntini si accendono dal punto toccato')
    pg.evaluate(R + ".classList.remove('tocco')"); pg.locator('.tabbar button', has_text='Calendario').dispatch_event('pointerdown'); pg.locator('.tabbar button', has_text='Calendario').dispatch_event('pointerup')
    ok(not pg.evaluate(R + ".classList.contains('tocco')"), 'tocco su un pulsante: lo sfondo non reagisce')
    pg.evaluate("vai('studio')")
    ok(pg.evaluate(R + ".dataset.sfondo") == 'fermo', 'Studio: sfondo fermo')
    pg.mouse.click(vuoto['x'] + 3, vuoto['y'] + 5)
    ok(not pg.evaluate(R + ".classList.contains('tocco')"), 'Studio: il tocco non accende lo sfondo (niente dettagli seducenti)')
    pg.emulate_media(reduced_motion='reduce'); pg.evaluate("vai('oggi')")
    ok(pg.evaluate("getComputedStyle(document.body, '::after').display") == 'none', 'riduci movimento: niente accensione dello sfondo')
    # blocco 4: Oggi con una sola card in risalto, esami in una riga, ritardo compatto, timer senza doppioni, selettore dello step
    pg.emulate_media(reduced_motion='no-preference')
    # 11/12: il piano vero ha il primo appello il 10/12: dal giorno dopo resta un solo esame futuro. Un esame di prova a +20 giorni
    # rende il controllo indipendente dalla data (la riga mostra comunque i 2 più vicini). 22/12: gli esami di prova sono due (+20 e
    # +40 giorni), perché dal 12/01/2027 nei dati veri non ne resta nessuno
    pg.evaluate("() => [20, 40].forEach(n => { const d = new Date(); d.setDate(d.getDate() + n); Stato.salva({ id: 'esame-prova-aspetto-' + n, type: 'esame', updatedAt: 1, nome: 'Esame di prova ' + n, data: ymd(d) }); })")
    pg.wait_for_function("() => (Studio.pkPiani().length > 0 && esamiNoti().filter(e => giorniA(e.data) >= 0).length >= 2)"); pg.evaluate("vai('oggi')"); pg.wait_for_timeout(300)
    # 19/12 Oggi a 3 elementi: l'esame più vicino sta in una tessera del riepilogo (tutti gli esami in Studio › Esami)
    vicino = pg.evaluate("esamiNoti().filter(e => giorniA(e.data) >= 0).sort((a, b) => a.data < b.data ? -1 : 1)[0].nome")
    tes = pg.locator('.og-riepilogo .og-tessera')
    ok(tes.count() == 3 and vicino in (tes.first.get_attribute('aria-label') or '') and pg.locator('.oggi-esami, .tessere, .modo-esame').count() == 0,
       'Oggi: l\'esame più vicino nella prima tessera (%s), niente banner né riga degli esami' % vicino)
    # 22/12: dopo un esame la riga «Com'è andato…» prende il posto di questa (test/esito_esame.py); qui la data è quella vera
    ok(pg.locator('.oggi-modo:not(.oggi-esito)').count() == (1 if pg.evaluate("(() => { const m = modalitaEsame(); return m !== null && m <= 3 && !esameDaChiedere(); })()") else 0) and pg.locator('.oggi-modo').count() <= 1, 'Modalità esame: una riga solo negli ultimi 3 giorni, con «Spegni»')
    ok('giorni' not in pg.locator('.adesso-testa').inner_text(), 'card Adesso senza la riga di stato doppia')
    ok(pg.locator('main .card:has-text("Tempo di studio")').count() == 0, 'Tempo di studio non è più in Oggi')
    rit = pg.evaluate("Studio.pkPiani().length ? Studio.inRitardo().length : 0")
    r = pg.locator('.og-riepilogo .og-ritardo')
    ok(r.count() == (1 if rit else 0) and (not rit or (':' not in r.inner_text() and str(rit) in r.inner_text())), 'ritardo in una riga nella tessera degli step (%d)' % rit)
    ok(pg.evaluate("[...document.querySelectorAll('.adesso .btn.studia-ora')].every(b => b.scrollWidth <= b.clientWidth && b.getBoundingClientRect().height < 64)"), 'pulsante di Adesso su una riga a 375 px')
    pg.evaluate("UI.studioVista = 'statistiche'; vai('studio')"); pg.wait_for_timeout(300)
    t = pg.locator('main .card:has-text("Tempo di studio")')
    ok(t.count() == 1 and t.locator('button').count() == 0 and 'oggi' in t.inner_text(), 'Tempo di studio in Statistiche: i minuti di oggi, nessun pulsante ▶ doppio')
    # 19/12 (Studio a 3 viste): niente più selettore degli step in Altro; gli argomenti di ogni corso stanno in Progressi, per materia
    pg.evaluate("UI.studioVista = 'schede'; UI.studioSub = null; vai('studio')"); pg.wait_for_selector('.studio-altro')
    ok(pg.locator('main .chip', has_text='Nuovo corso').count() == 0 and pg.locator('.studio-altro').get_attribute('aria-label').startswith('Altro'), 'Studio: «Altro» con nome accessibile dal testo visibile')
    pg.locator('.studio-altro').click()
    voci = pg.locator('.tendina-menu [role=menuitem]').all_inner_texts()
    titoli_step = pg.evaluate("Studio.pkStep().map(p => p.titolo)")
    ok(voci and voci[-1] == '+ Nuovo corso' and not any(v in titoli_step for v in voci), 'menu Altro: «+ Nuovo corso» in fondo, nessuno step (%s)' % voci)
    pg.keyboard.press('Escape'); pg.wait_for_timeout(100)
    ok(pg.locator('main details.st-argomenti').count() >= 1, 'gli argomenti dei corsi sono in Progressi, per materia')
    # blocco 6: accessibilità delle 4 schermate principali (nome accessibile, bersagli ≥ 24 px = WCAG 2.2 AA 2.5.8), niente emoji nella fila di Studio
    CONTROLLI = """() => [...document.querySelectorAll('button, a[href], input, select, summary, [role=button], [role=tab]')].filter(e => e.offsetParent).map(e => {
      const r = e.getBoundingClientRect(), n = (e.getAttribute('aria-label') || e.textContent || e.placeholder || e.title || '').trim();
      return { n: n.slice(0, 30), w: Math.round(r.width), h: Math.round(r.height) }; })"""
    for v in ['oggi', 'cal', 'studio', 'altro']:
        pg.evaluate("v => vai(v)", v); pg.wait_for_timeout(250)
        c = pg.evaluate(CONTROLLI)
        ok(c and all(x['n'] for x in c), '%s: tutti i %d controlli hanno un nome accessibile' % (v, len(c)))
        piccoli = [x for x in c if x['w'] < 24 or x['h'] < 24]
        ok(not piccoli, '%s: bersagli ≥ 24×24 px %s' % (v, piccoli[:3]))
    pg.evaluate("vai('studio')")
    pg.wait_for_selector('.st-riga > .segmenti > button')   # 19/12: la fila di Studio è quella del pilota (unica forma)
    eti = pg.locator('.st-riga > .segmenti > button').all_inner_texts()
    ok(eti and not any(any(ord(ch) > 0x2700 for ch in t) for t in eti), 'Studio: etichette della fila senza emoji (icone SVG) %s' % eti)
    pg.evaluate("vai('altro')")
    ok(pg.locator('.drive-mini').count() == 0 and pg.locator('.riga-gruppo', has_text='Dati e backup').count() == 1, 'Altro: lo stato di Drive è una riga di «Dati e backup», non una card doppia')

print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
