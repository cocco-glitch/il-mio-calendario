# R2 (06/12/2026) — modali e chiusure sicure. Un solo modale: foglio(), visore() e chiedi() sono <dialog> aperti con
# showModal() (U-021): sfondo inerte, fuoco dentro e restituito alla chiusura, titolo h2, Esc che chiude solo il modale in
# cima. Tendina da tastiera (U-023), «Chiudi» al posto di un «Annulla» che non annulla (U-150), contenuto prima della barra
# nel Tab (U-174), ascoltatori e timer che non restano accesi (U-157), «Salvare su Drive?» che ricorda il no (U-091),
# tocco lungo in Biblioteca e senza perdere il giorno (U-141). 0 chiamate esterne. IMC_TEST_DIST = altra build (prova rossa).
import os, http.server, threading, functools
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, voce_penna, attesa
RADICE = os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'
srv, _ = servi(RADICE)
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
URL = ruolo_url(URL, 'owner')  # K-12: proprietario locale esplicito (senza ?ruolo=owner la prova locale gira come utente qualunque)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# conta gli ascoltatori globali ancora attivi (anche quelli tolti da un AbortSignal) e gli intervalli al secondo del Timer
SPIA = r"""
(() => {
  const vivi = new Map(); window.__ascolti = (bersaglio, tipo) => [...vivi.values()].filter(x => x.b === bersaglio && x.t === tipo).length;
  const add = EventTarget.prototype.addEventListener, rem = EventTarget.prototype.removeEventListener;
  const chiave = (b, t, f, o) => { const cap = typeof o === 'boolean' ? o : !!(o && o.capture); return [t, cap, f]; };
  const ids = new WeakMap(); let n = 0; const idDi = f => { if (!ids.has(f)) ids.set(f, ++n); return ids.get(f); };
  EventTarget.prototype.addEventListener = function (t, f, o) {
    if ((this === window || this === document) && f) {
      const [tt, cap] = chiave(this, t, f, o), k = (this === window ? 'w' : 'd') + tt + cap + idDi(f);
      if (!(o && o.signal && o.signal.aborted)) {
        vivi.set(k, { b: this === window ? 'window' : 'document', t: tt });
        if (o && o.signal) o.signal.addEventListener('abort', () => vivi.delete(k));
      }
    }
    return add.call(this, t, f, o);
  };
  EventTarget.prototype.removeEventListener = function (t, f, o) {
    if ((this === window || this === document) && f) { const [tt, cap] = chiave(this, t, f, o); vivi.delete((this === window ? 'w' : 'd') + tt + cap + idDi(f)); }
    return rem.call(this, t, f, o);
  };
  const si = window.setInterval, ci = window.clearInterval, attivi = new Map();
  window.setInterval = function (f, ms, ...r) { const id = si.call(window, f, ms, ...r); if (ms === 1000) attivi.set(id, String(new Error().stack)); return id; };
  window.clearInterval = function (id) { attivi.delete(id); return ci.call(window, id); };
  window.__intervalliTimer = () => [...attivi.values()].filter(s => /\bat (Object\.)?(parti|aggiorna)\b/.test(s)).length;   // Timer.parti / Timer.aggiorna
})();
"""

def finche(pg, js, t=5000): pg.wait_for_function(js, timeout=t)   # una condizione, non un tempo (cricchetto_attese)
def giro(pg): pg.evaluate("new Promise(r => requestAnimationFrame(() => setTimeout(r)))")   # un frame e un turno del ciclo degli eventi
NIENTE = lambda sel: "!document.querySelector('%s')" % sel

with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={'width': 375, 'height': 760}, bypass_csp=True); ctx.add_init_script(SPIA)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar'); finche(pg, 'Studio.pkPiani().length > 0', 15000)

    # ---- U-021: foglio modale vero ----
    try:
        def apri_evento():   # «＋» → chiedi «Nuovo» → Evento → foglio dell'evento
            pg.locator('.piu-testa').click(); pg.wait_for_selector('.dialogo-sfondo'); pg.locator('.dialogo-sfondo .btn', has_text='Evento').click(); pg.wait_for_selector('.foglio-sfondo')
        apri_evento()
        info = pg.evaluate("""() => { const d = document.querySelector('.foglio-sfondo'), t = d && document.getElementById(d.getAttribute('aria-labelledby') || '-');
          let modale = false; try { modale = d.matches(':modal'); } catch (_) {}
          return { tag: d.tagName, modale, titolo: t ? t.tagName + ':' + t.textContent : '', dentro: d.contains(document.activeElement) }; }""")
        ok(info['tag'] == 'DIALOG' and info['modale'], 'foglio: <dialog> aperto in modo modale (era un div sopra la pagina: %s)' % info['tag'])
        ok(info['titolo'].startswith('H2:'), 'foglio: etichettato da un titolo h2 (%s)' % info['titolo'])
        ok(info['dentro'], 'foglio: all\'apertura il fuoco entra nel foglio')
        fuori = pg.evaluate("""() => { const b = document.querySelector('.tabbar button'); b.focus(); return document.activeElement === b; }""")
        ok(not fuori, 'foglio: la barra sotto è inerte (non prende il fuoco)')
        pg.evaluate("document.querySelector('.foglio-sfondo').focus()")
        usciti = 0
        for _ in range(30):
            pg.keyboard.press('Tab')
            if pg.evaluate("(() => { const a = document.activeElement; return !!a && a !== document.body && a !== document.documentElement && !a.closest('.foglio-sfondo'); })()"): usciti += 1   # il body è la tappa «barra del browser» del modale nativo, non la pagina sotto
        ok(usciti == 0, 'foglio: 30 Tab senza mai raggiungere un elemento della pagina sotto (uscite: %d)' % usciti)
        pg.keyboard.press('Escape'); finche(pg, NIENTE('.foglio-sfondo'))
        ok(pg.locator('.foglio-sfondo').count() == 0, 'foglio senza modifiche: Esc chiude')
        ok(pg.evaluate("document.activeElement && document.activeElement.classList.contains('piu-testa')"), 'foglio chiuso: il fuoco torna al pulsante che l\'ha aperto')
        # Un ridisegno a foglio aperto (sync, caricamento: sotto carico arriva l'ultimo disegno dell'avvio) sostituisce il pulsante.
        apri_evento(); pg.evaluate("disegna()"); giro(pg); pg.keyboard.press('Escape'); finche(pg, NIENTE('.foglio-sfondo'))
        ok(pg.evaluate("!!document.activeElement && document.activeElement.isConnected && document.activeElement.classList.contains('piu-testa')"), 'foglio chiuso dopo un ridisegno: il fuoco va al pulsante nuovo (%s)' % pg.evaluate("document.activeElement.tagName"))
        # Pillole (registrazione audio, coda in sottofondo): con un modale aperto restano sopra e toccabili, e sopravvivono alla chiusura.
        r = pg.evaluate("""async () => { const p = h('button.audio-pillola', { type: 'button', onclick: () => { window.__pil = 1; } }, 'pillola'); radice().appendChild(p);
          const f = foglio({ titolo: 'Sopra', corpo: h('p', null, 'x') }); await new Promise(r => setTimeout(r, 400));
          const b = p.getBoundingClientRect(), sopra = document.elementFromPoint(b.x + b.width / 2, b.y + b.height / 2) === p;
          f.chiudi(); const dopo = p.isConnected; p.remove(); return [sopra, dopo]; }""")
        ok(r == [True, True], 'pillola nata prima di un foglio: resta sopra il foglio e toccabile, e c\'è ancora dopo la chiusura (%s)' % r)

    except Exception as e: ok(False, 'sezione interrotta: ' + str(e).split(chr(10))[0][:160]); pg.evaluate("document.querySelectorAll('dialog, .tendina-menu').forEach(x => x.remove())")
    # con modifiche: Esc chiede, Esc sul dialogo chiude solo il dialogo
    try:
        apri_evento()
        pg.locator('.foglio-sfondo input[type=text]').first.fill('Prova R2')
        pg.keyboard.press('Escape'); pg.wait_for_selector('.dialogo-sfondo')
        ok('Salvare' in pg.locator('.dialogo-titolo').inner_text(), 'foglio con modifiche: Esc chiede «Salvare le modifiche?»')
        pg.keyboard.press('Escape'); finche(pg, NIENTE('.dialogo-sfondo'))
        ok(pg.locator('.dialogo-sfondo').count() == 0 and pg.locator('.foglio-sfondo').count() == 1, 'Esc sul dialogo chiude solo il dialogo: il foglio resta aperto')
        pg.locator('.foglio-sfondo .foglio-testa .btn-testo').first.click(); pg.wait_for_selector('.dialogo-sfondo')
        pg.locator('.dialogo-sfondo .btn.pericolo').click(); finche(pg, NIENTE('.foglio-sfondo'))
        ok(pg.locator('.foglio-sfondo').count() == 0, '«Non salvare» chiude il foglio')

    except Exception as e: ok(False, 'sezione interrotta: ' + str(e).split(chr(10))[0][:160]); pg.evaluate("document.querySelectorAll('dialog, .tendina-menu').forEach(x => x.remove())")
    # avvisi e menu dentro un foglio: cliccabili; l'avviso nato nel foglio sopravvive alla chiusura
    try:
        pg.evaluate("""() => { window.__f = foglio({ titolo: 'Prova', corpo: h('div', null, h('p', null, 'corpo'), tendina('⋯', () => [{ testo: 'Uno', azione: () => { window.__voce = 'uno'; } }, { testo: 'Due', azione: () => { window.__voce = 'due'; } }, { testo: 'Tre', azione: () => { window.__voce = 'tre'; } }], 'Menu di prova')) });
          avviso('Avviso nel foglio', 0, undefined, [{ testo: 'Azione', fn: () => { window.__az = 1; } }]); }""")
        pg.locator('.avviso-azione', has_text='Azione').click(timeout=3000)
        ok(pg.evaluate("window.__az === 1"), 'avviso con pulsante sopra un foglio: si tocca davvero')
        pg.locator('.foglio-sfondo .tendina-btn').click(); pg.wait_for_selector('.tendina-menu')
        pg.locator('.tendina-menu button', has_text='Due').click(timeout=3000)
        ok(pg.evaluate("window.__voce === 'due'"), 'menu a tendina dentro un foglio: la voce si tocca')
        # U-023: da tastiera
        pg.locator('.foglio-sfondo .tendina-btn').focus(); pg.keyboard.press('Enter'); pg.wait_for_selector('.tendina-menu')
        att = lambda: pg.evaluate("document.activeElement ? document.activeElement.textContent : ''")
        ok(att() == 'Uno', 'tendina aperta da tastiera: il fuoco va sulla prima voce (%r)' % att())
        pg.keyboard.press('ArrowDown'); a1 = att(); pg.keyboard.press('End'); a2 = att(); pg.keyboard.press('Home'); a3 = att(); pg.keyboard.press('ArrowUp'); a4 = att()
        ok((a1, a2, a3, a4) == ('Due', 'Tre', 'Uno', 'Tre'), 'tendina: freccia giù, Fine, Inizio, freccia su in giro (%s)' % ', '.join((a1, a2, a3, a4)))
        pg.keyboard.press('Escape'); finche(pg, NIENTE('.tendina-menu'))
        ok(pg.locator('.tendina-menu').count() == 0 and pg.locator('.foglio-sfondo').count() == 1, 'Esc nel menu chiude solo il menu, non il foglio')
        ok(pg.evaluate("document.activeElement && document.activeElement.classList.contains('tendina-btn')"), 'menu chiuso con Esc: il fuoco torna al pulsante ⋯')
        pg.keyboard.press('Enter'); pg.wait_for_selector('.tendina-menu'); pg.keyboard.press('Tab'); giro(pg)
        ok(pg.locator('.tendina-menu').count() == 0, 'Tab chiude il menu')
        pg.evaluate("avviso('Eliminato', 10000, undefined, [{ testo: 'Annulla', fn: () => { window.__ann = 1; } }]); window.__f.chiudi()"); finche(pg, NIENTE('.foglio-sfondo'))
        ok(pg.locator('#avvisi .avviso', has_text='Eliminato').count() == 1, 'l\'avviso «Eliminato · Annulla» nato nel foglio resta dopo la chiusura')
        pg.locator('#avvisi .avviso-azione', has_text='Annulla').click(timeout=3000)
        ok(pg.evaluate("window.__ann === 1"), '…e il suo «Annulla» funziona a foglio chiuso')
        # La pagina si ridisegna con il menu aperto (caricamento, sync, timer): il pulsante viene sostituito da uno uguale.
        pg.evaluate("vai('studio')"); pg.wait_for_selector('main button.tendina-btn')
        pg.locator('main button.tendina-btn').first.focus(); pg.keyboard.press('Enter'); pg.wait_for_selector('.tendina-menu')
        pg.evaluate("disegna()"); giro(pg); pg.keyboard.press('Escape'); finche(pg, NIENTE('.tendina-menu'))
        ok(pg.evaluate("document.activeElement && document.activeElement.classList.contains('tendina-btn') && document.activeElement.isConnected"), 'Esc dopo un ridisegno a menu aperto: il fuoco va al pulsante nuovo, non al body (%s)' % pg.evaluate("document.activeElement.tagName"))
        pg.locator('nav.tabbar button', has_text='Biblioteca').first.click(button='right'); pg.wait_for_selector('.lungo-sfondo [role=menuitem]')
        pg.evaluate("disegna()"); giro(pg); pg.keyboard.press('Escape'); finche(pg, NIENTE('.lungo-sfondo'))
        ok(pg.evaluate("!!document.activeElement && !!document.activeElement.closest('nav.tabbar button') && /Biblioteca/.test(document.activeElement.textContent)"), 'tocco lungo: Esc dopo un ridisegno riporta il fuoco alla scheda Biblioteca (%s)' % pg.evaluate("document.activeElement.tagName"))

    except Exception as e: ok(False, 'sezione interrotta: ' + str(e).split(chr(10))[0][:160]); pg.evaluate("document.querySelectorAll('dialog, .tendina-menu').forEach(x => x.remove())")
    # ---- U-150: testate ----
    try:
        pg.evaluate("window.__f = foglio({ titolo: 'Solo lettura', corpo: h('p', null, 'x') })")
        testa = pg.locator('.foglio-sfondo .foglio-testa button').all_inner_texts()
        ok(testa == ['Chiudi'], 'foglio senza nulla da salvare: «Chiudi», non «Annulla» (%s)' % testa)
        pg.evaluate("window.__f.chiudi(); window.__f = foglio({ titolo: 'Impostazioni', corpo: h('p', null, 'x'), salva: () => {}, etichettaSalva: 'Chiudi' })")
        testa = pg.locator('.foglio-sfondo .foglio-testa button').all_inner_texts()
        ok(testa == ['Chiudi'], 'foglio con «Chiudi»: un solo «Chiudi» in testata, nessun «Annulla» (%s)' % testa)
        pg.evaluate("window.__f.chiudi(); window.__f = foglio({ titolo: 'Modulo', corpo: h('input'), salva: () => {} })")
        testa = pg.locator('.foglio-sfondo .foglio-testa button').all_inner_texts()
        ok(testa == ['Annulla', 'Salva'], 'foglio con un modulo da salvare: «Annulla» e «Salva» (%s)' % testa)
        pg.evaluate("window.__f.chiudi()")

    except Exception as e: ok(False, 'sezione interrotta: ' + str(e).split(chr(10))[0][:160]); pg.evaluate("document.querySelectorAll('dialog, .tendina-menu').forEach(x => x.remove())")
    # ---- visore modale; foglio sopra il visore ----
    try:
        pg.evaluate("""() => { window.__v = visore('Visore di prova'); window.__v.corpo.append(h('textarea', { id: 'ta-prova' }), h('button', { id: 'b-prova' }, 'b')); }""")
        v = pg.evaluate("""() => { const d = document.querySelector('.visore'); let m = false; try { m = d.matches(':modal'); } catch (_) {} return { tag: d.tagName, m, dentro: d.contains(document.activeElement) }; }""")
        ok(v['tag'] == 'DIALOG' and v['m'] and v['dentro'], 'visore: <dialog> modale con il fuoco dentro (%s)' % v)
        pg.locator('#ta-prova').click(); pg.keyboard.press('Escape'); giro(pg)
        ok(pg.locator('.visore').count() == 1, 'Esc mentre si scrive nel visore non lo chiude')
        pg.keyboard.press('Escape'); giro(pg)
        ok(pg.locator('.visore').count() == 1 and pg.evaluate("document.querySelector('.visore').open"), 'secondo Esc senza tocchi in mezzo: il visore resta aperto (il browser non lo chiude da sé)')
        pg.evaluate("window.__f = foglio({ titolo: 'Sopra il visore', corpo: h('input', { id: 'in-sopra' }) })")
        pg.locator('#in-sopra').click(timeout=3000)
        ok(pg.evaluate("document.activeElement && document.activeElement.id === 'in-sopra'"), 'foglio aperto da un visore: sopra e usabile')
        pg.keyboard.press('Escape'); finche(pg, NIENTE('.foglio-sfondo'))
        ok(pg.locator('.foglio-sfondo').count() == 0 and pg.locator('.visore').count() == 1, 'Esc chiude il foglio, il visore sotto resta')
        pg.locator('#b-prova').focus(); pg.keyboard.press('Escape'); finche(pg, NIENTE('.visore'))
        ok(pg.locator('.visore').count() == 0, 'Esc fuori dai campi chiude il visore')
        # visore aperto da un foglio che poi si chiude (es. «Quiz cumulativo» dalla selezione degli appunti): il visore resta
        pg.evaluate("() => { const f = foglio({ titolo: 'Origine', corpo: h('p', null, 'x') }); visore('Nato dal foglio'); f.chiudi(); }"); giro(pg)
        ok(pg.locator('.visore').count() == 1 and pg.evaluate("document.querySelector('.visore').open"), 'visore aperto da un foglio che poi si chiude: resta aperto')
        pg.evaluate("document.querySelector('.visore').chiudi()")
        # v0.80.1, allineamento 1: Esc chiude lo zoom dell'immagine del quiz, non il visore (prima Esc non faceva nulla);
        # 153-bis (17/12): lo zoom è il visore unico delle figure (FigureLibro.zoom), con il suo Esc
        pg.evaluate("async () => { await caricaFigure(); const v = visore('Quiz con figura'), b = h('button', { id: 'b-zoom' }, 'figura'); v.corpo.append(b); FigureLibro.zoom(b, h('div', null, 'zoom'), { dida: 'Figura' }); }")
        finche(pg, "() => !!document.querySelector('.fig-zoom')")
        pg.keyboard.press('Escape'); finche(pg, NIENTE('.fig-zoom'))
        ok(pg.locator('.fig-zoom').count() == 0 and pg.locator('.visore').count() == 1, 'Esc chiude lo zoom del quiz e il visore resta')
        pg.keyboard.press('Escape'); finche(pg, NIENTE('.visore'))
        ok(pg.locator('.visore').count() == 0, 'secondo Esc: chiude il visore')
        # v0.80.1, allineamento 2: Esc esce dal tutto schermo dell'appunto a mano, il visore resta
        pg.evaluate("() => { vai('appunti'); apriAppunto(); }"); pg.wait_for_selector('.appunto-testo')
        pg.locator('.visore').get_by_role('button', name='A mano', exact=True).click()
        voce_penna(pg, 'Tutto schermo'); finche(pg, "() => !!document.querySelector('.mano-zona.pieno')")
        pg.locator('.mano-barra > .tendina-btn').focus(); pg.keyboard.press('Escape'); finche(pg, NIENTE('.mano-zona.pieno'))
        ok(pg.locator('.mano-zona.pieno').count() == 0 and pg.locator('.visore').count() == 1 and not pg.evaluate("document.body.classList.contains('mano-pieno')"), 'Esc esce dal tutto schermo della mano; l’appunto resta aperto')
        pg.evaluate("document.querySelector('.visore').chiudi()"); finche(pg, NIENTE('.visore'))

    except Exception as e: ok(False, 'sezione interrotta: ' + str(e).split(chr(10))[0][:160]); pg.evaluate("document.querySelectorAll('dialog, .tendina-menu').forEach(x => x.remove())")
    # ---- U-174: a 360 px il primo Tab entra nella pagina prima della barra ----
    try:
        pg.set_viewport_size({'width': 360, 'height': 740}); pg.evaluate("disegna()"); giro(pg)
        pg.evaluate("document.activeElement && document.activeElement.blur()")
        sequenza = []
        for _ in range(12):
            pg.keyboard.press('Tab')
            sequenza.append(pg.evaluate("(() => { const a = document.activeElement; return !a ? '' : a.closest('.tabbar') ? 'barra' : a.closest('main') ? 'pagina' : a.closest('.testata') ? 'testata' : 'altro'; })()"))
        primo = next((x for x in sequenza if x in ('barra', 'pagina')), '')
        ok(primo == 'pagina', 'a 360 px il Tab arriva al contenuto prima della barra delle sezioni (%s)' % ' → '.join(sequenza[:6]))

    except Exception as e: ok(False, 'sezione interrotta: ' + str(e).split(chr(10))[0][:160]); pg.evaluate("document.querySelectorAll('dialog, .tendina-menu').forEach(x => x.remove())")
    # ---- U-157: ascoltatori e timer ----
    try:
        ok(pg.evaluate("window.__intervalliTimer()") == 0, 'senza timer avviato nessun intervallo al secondo')
        pg.evaluate("Timer.avvia({ titolo: 'R2', durata: 25 })")
        ok(pg.evaluate("window.__intervalliTimer()") == 1, 'con il timer avviato un intervallo al secondo')
        pg.evaluate("Timer.ferma()"); finche(pg, 'window.__intervalliTimer() === 0', 3000)
        ok(pg.evaluate("window.__intervalliTimer()") == 0, 'timer fermato: l\'intervallo si spegne')
        base = pg.evaluate("[__ascolti('window', 'popstate'), __ascolti('document', 'visibilitychange'), __ascolti('window', 'pagehide')]")
        for _ in range(3):
            pg.evaluate("apriAppunto()"); pg.wait_for_selector('.visore'); pg.evaluate("document.querySelector('.visore').chiudi()"); giro(pg)
        dopo = pg.evaluate("[__ascolti('window', 'popstate'), __ascolti('document', 'visibilitychange'), __ascolti('window', 'pagehide')]")
        ok(dopo == base, '3 appunti aperti e chiusi: nessun ascoltatore globale in più (popstate, visibilitychange, pagehide: %s → %s)' % (base, dopo))

    except Exception as e: ok(False, 'sezione interrotta: ' + str(e).split(chr(10))[0][:160]); pg.evaluate("document.querySelectorAll('dialog, .tendina-menu').forEach(x => x.remove())")
    # ---- U-091: «Salvare su Drive?» ricorda il no finché l'appunto non cambia ----
    try:
        pg.evaluate("""() => { Object.defineProperty(Drive, 'collegato', { get: () => true, configurable: true });
          const a = Appunti.nuovo({ titolo: 'Appunto R2', testo: 'testo' }); Appunti.salva(a); window.__ap = a.id; }""")
        giro(pg)
        def apri_chiudi():
            pg.evaluate("apriAppunto(Stato.prendi(window.__ap))"); pg.wait_for_selector('.visore'); giro(pg)
            pg.evaluate("document.querySelector('.visore').chiudi()"); giro(pg)   # chiediDrive crea il dialogo in modo sincrono alla chiusura
            c = pg.locator('.dialogo-titolo', has_text='su Drive').count()
            if c: pg.keyboard.press('Escape'); finche(pg, NIENTE('.dialogo-sfondo'))
            return c
        c1, c2 = apri_chiudi(), apri_chiudi()
        ok(c1 == 1, 'Drive collegato: alla prima chiusura chiede «Salvare su Drive?»')
        ok(c2 == 0, 'dopo un no non lo richiede alla chiusura successiva')
        pg.evaluate("() => { const a = Stato.prendi(window.__ap); a.testo += ' cambiato'; Appunti.salva(a); }"); giro(pg)
        ok(apri_chiudi() == 1, 'appunto modificato: la domanda torna')

    except Exception as e: ok(False, 'sezione interrotta: ' + str(e).split(chr(10))[0][:160]); pg.evaluate("document.querySelectorAll('dialog, .tendina-menu').forEach(x => x.remove())")
    # ---- U-141: tocco lungo ----
    try:
        pg.set_viewport_size({'width': 375, 'height': 760})
        pg.evaluate("UI.data = new Date(2026, 11, 20); vai('cal', 'mese')"); giro(pg)
        voci = pg.evaluate("MenuLungo.sezione('cal')")
        giorno = pg.evaluate("(() => { MenuLungo.sezione('cal')[0].f(); return ymd(UI.data); })()")
        ok(giorno == '2026-12-20', 'menu lungo del Calendario: cambiare vista non riporta a oggi (%s)' % giorno)
        bib = pg.evaluate("MenuLungo.sezione('biblioteca').map(v => v.t)")
        ok(len(bib) >= 3, 'menu lungo della Biblioteca: scorciatoie alle viste (%s)' % bib)
        if bib:
            pg.evaluate("MenuLungo.sezione('biblioteca').find(v => v.t === 'Preferiti').f()")
            ok(attesa(lambda: pg.wait_for_function("() => (document.querySelector('main') && /Preferiti/.test(document.querySelector('main').innerText))", timeout=8000)), 'scorciatoia «Preferiti» apre la Biblioteca su quella vista')
    except Exception as e: ok(False, 'sezione interrotta: ' + str(e).split(chr(10))[0][:160]); pg.evaluate("document.querySelectorAll('dialog, .tendina-menu').forEach(x => x.remove())")
    br.close()

print('TUTTO OK' if not err else '%d FAIL' % len(err))
