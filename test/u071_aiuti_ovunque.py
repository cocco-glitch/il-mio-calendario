"""U-071 (09/12): il «?» dei suggerimenti c'era solo in Oggi e Studio, ma ogni scheda ha suggerimenti in ELENCO
(Calendario, Promemoria, Appunti, Biblioteca, Cerca, Altro). Ora il «?» è nella testata di ogni scheda e apre i
suggerimenti di quella schermata (o dice che non ce ne sono). I fumetti automatici restano solo in Oggi e Studio.
A 360 px la testata non scorre di lato.
23/12 (5.1): il «?» spiega anche ciò che sta sotto il bordo dello schermo: ci porta lo schermo, un suggerimento alla volta. Prima lo saltava
(in Statistiche il riquadro dei progressi, nel Calendario le azioni del piano e gli impegni)."""
import os
from playwright.sync_api import sync_playwright
from comune import ruolo_url, servi

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 360, 'height': 800})
    pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { const a = window.avviso; window.avviso = (t, ...r) => { (window.__avvisi = window.__avvisi || []).push(String(t)); return a(t, ...r); }; }")
    for s in ('cal', 'task', 'appunti', 'biblioteca', 'cerca', 'altro'):
        pg.evaluate("(s) => { document.querySelectorAll('.aiuto').forEach(x => x.remove()); window.__avvisi = []; vai(s); }", s)
        pg.wait_for_function("(s) => UI.scheda === s && !!document.querySelector('.testata .aiuti-btn')", arg=s)
        larga = pg.evaluate("() => { const t = document.querySelector('.testata'); return t.scrollWidth > t.clientWidth + 1; }")
        pg.locator('.testata .aiuti-btn').click()
        esito = pg.wait_for_function("() => document.querySelector('.aiuto') ? 'fumetto' : window.__avvisi.join(' ')").json_value()   # 25/12: atteso e letto insieme
        ok(not larga and (esito == 'fumetto' or 'non ci sono suggerimenti' in esito), '%s: «?» nella testata, risponde (%s), testata senza scorrimento' % (s, esito))

    # ---------- 5.1: anche sotto il bordo ----------
    TUTTI = """() => new Promise(r => conAiuti(r)).then(() => Aiuti.ELENCO.filter(a => a.dove.includes(UI.scheda)).filter(a => { const e = document.querySelector(a.sel), r = e && e.getBoundingClientRect(); return e && e.offsetParent && r.width && e.checkVisibility() && r.left >= 0 && r.right <= innerWidth; }).map(a => a.id))"""
    ORA = """u => { const f = document.querySelector('.aiuto'); if (!f || f.dataset.aiuto === u) return false; const a = Aiuti.ELENCO.find(x => x.id === f.dataset.aiuto), e = document.querySelector(a.sel).getBoundingClientRect(), b = f.getBoundingClientRect(), t = document.querySelector('.tabbar').getBoundingClientRect(), fine = t.top > innerHeight / 2 && !a.sel.startsWith('.tabbar') ? t.top : innerHeight;
      return { id: a.id, btn: f.querySelector('.btn').textContent, vista: e.top >= -1 && e.bottom <= fine + 1, dentro: b.top >= 0 && b.bottom <= innerHeight + 1 && b.left >= 0 && b.right <= innerWidth + 1, coperta: b.top < e.bottom - 1 && b.bottom > e.top + 1, conto: (f.querySelector('.aiuto-piede > span') || {}).textContent || '' }; }"""
    pg.goto(ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => !!Studio.pkPiano()")   # con un piano e un esame: più cose da spiegare
    # 24/12: anche con la dimensione del testo: a «Molto grande» il fumetto (300 px × 1,25 = 375) usciva a destra su un telefono da 360 e tagliava «Tutorial»
    for lar, alt, scala in ((360, 800, 1), (390, 640, 1), (844, 390, 1), (360, 640, 1.25), (412, 915, 1.25), (844, 390, 1.25), (360, 640, .9)):
        pg.set_viewport_size({'width': lar, 'height': alt}); sotto = 0; pg.evaluate("x => { const i = Stato.prendi('impostazioni'); i.scala = x; Stato.salva(i); applicaTema(); }", scala)
        for s, vista in (('cal', ''), ('studio', 'statistiche'), ('studio', 'ripassa'), ('oggi', '')):
            pg.evaluate("([s, v]) => { document.querySelectorAll('.aiuto').forEach(x => x.remove()); if (v) { UI.studioVista = v; UI.studioSub = null; } vai(s); }", [s, vista]); pg.wait_for_function("s => UI.scheda === s && !!document.querySelector('.testata .aiuti-btn')", arg=s)
            if vista == 'statistiche': pg.wait_for_selector('.pr-piega > summary')   # 26/12: le pieghe le disegna prog-pilota.js, che arriva dopo: contate prima, gli attesi erano 4 e gli spiegati 5 (o 4 e 4, e «progpiega» non si provava)
            pg.evaluate("() => Stato.scritto().then(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))))"); attesi = pg.evaluate(TUTTI); pg.locator('.testata .aiuti-btn').click(); visti = []
            while len(visti) < 20:   # 25/12: posizione e pulsante letti insieme, sul fumetto dopo l'ultimo visto; un ridisegno in mezzo lo riapre uguale
                pg.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))"); x = pg.wait_for_function(ORA, arg=visti[-1]['id'] if visti else '').json_value(); visti.append(x); pg.locator('.aiuto button.btn').click(timeout=3000)
                if x['btn'] == 'Ho capito': break
            male = [x for x in visti if not (x['vista'] and x['dentro']) or x['coperta']]
            ok([x['id'] for x in visti] == attesi and (vista != 'statistiche' or 'progpiega' in attesi) and not male and pg.locator('.aiuto').count() == 0, '%d×%d testo %s %s %s: spiegati tutti e %d, ognuno a schermo col suo fumetto accanto %s' % (lar, alt, scala, s, vista, len(attesi), '' if not male and [x['id'] for x in visti] == attesi else (attesi, [x['id'] for x in visti], male)))
    b.close()

print('U-071: %d controlli falliti' % len(err) if err else 'TUTTO OK U-071')
raise SystemExit(1 if err else 0)
