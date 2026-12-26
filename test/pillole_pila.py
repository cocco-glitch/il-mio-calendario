"""Le pillole non si coprono (24/12/2026, trovato da D sull'app online). Prima: tutte nello stesso punto, l'ultima arrivata copriva i tasti delle altre
(«Fine» della registrazione, «Apri» del quiz pronto).
- A in ogni ordine d'arrivo, a 360, 820 e 1180 px: ogni tasto di ogni pillola si tocca, e la registrazione è quella in fondo.
- B con un foglio aperto, dopo la chiusura e con un quiz aperto; C col timer acceso; D con la tastiera aperta (simulata: visualViewport più basso).
- F con un dialogo di conferma aperto (anche alto, anche in orizzontale) la pila non copre nessun suo tasto e la registrazione si raggiunge; le altre pillole tornano alla chiusura.
- E gli avvisi stanno sopra la pila, non sulle pillole. La lezione letta a voce con la pila sopra: registra_voce, H.
Microfono finto; trascrizione simulata; il quiz pronto e l'errore sono pillole vere di `impila` col loro aspetto. Mai provato su iPhone o Android veri."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
srv, BASE = servi(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); URL = ruolo_url(BASE + 'index.html', 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
REG = """() => caricaChunk('lezioni-audio.js', () => typeof Lezioni !== 'undefined').then(() => { Spiega.pronta = async () => true; lezioneAudio({ titolo: '', step: '', testo: '' }, () => {}); })"""
QUIZ = "() => impila(h('div.audio-pillola.pronta', { role: 'status' }, h('button.audio-fine', { type: 'button' }, '✓ 30/30 pronte — Apri')))"
ERR = "() => impila(h('div.audio-pillola.lavora.lez-parte.errore', { role: 'status' }, h('span.audio-giro'), h('span.audio-stato', null, '⚠️ La rete non risponde · l’audio resta salvato'), h('button', { type: 'button' }, '↻ Riprova'), h('button', { type: 'button' }, 'Scarica'), h('button', { type: 'button', 'aria-label': 'Chiudi' }, '✕')))"
# un tasto è raggiungibile se sta nello schermo visibile e i suoi quattro angoli (3 px dentro) e il centro sono suoi
COPERTI = """(sotto = 0) => [...document.querySelectorAll('.audio-pillola button, button.audio-pillola')].filter(b => b.checkVisibility()).flatMap(b => { const r = b.getBoundingClientRect(), H = innerHeight - sotto, m = Math.min(r.width, r.height) / 3;
  return [[r.left + m, r.top + m], [r.right - m, r.top + m], [r.left + m, r.bottom - m], [r.right - m, r.bottom - m], [r.x + r.width / 2, r.y + r.height / 2]].every(([x, y]) => x >= 0 && x <= innerWidth && y >= 0 && y <= H && b.contains(document.elementFromPoint(x, y))) && r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= H ? [] : [b.textContent + b.ariaLabel]; })"""
# a fondo pagina l'ultimo comando sta sopra la pila, non sotto né dietro
ULTIMO = """s => { const l = [...document.querySelectorAll(s)].filter(x => x.checkVisibility()), u = l.at(-1); for (let q = u; q; q = q.parentElement) if (/auto|scroll/.test(getComputedStyle(q).overflowY)) q.scrollTop = 1e6; return [Math.round(u.getBoundingClientRect().bottom), Math.round(document.querySelector('#pillole').getBoundingClientRect().top)]; }"""
N = "() => [...document.querySelectorAll('.audio-pillola')].filter(e => e.checkVisibility()).length"
FONDO = "() => { const l = [...document.querySelectorAll('.audio-pillola')].filter(e => e.checkVisibility()).sort((a, b) => b.getBoundingClientRect().bottom - a.getBoundingClientRect().bottom); return !!l[0].querySelector('.audio-orologio'); }"
def fermo(pg): pg.evaluate("() => Promise.all(document.getAnimations().filter(a => a.effect.getTiming().iterations !== Infinity).map(a => a.finished.catch(() => 0))).then(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))))")
def liberi(pg, m, n, sotto=0):
    fermo(pg); c, v = pg.evaluate(COPERTI, sotto), pg.evaluate(N); ok(not c and v == n, '%s: %d pillole, tutti i tasti si toccano %s' % (m, v, c)); ok(pg.evaluate(FONDO), m + ': la registrazione è in fondo')
def foto(pg, n):
    if os.environ.get('IMC_FOTO'): pg.screenshot(path=os.path.join(os.environ['IMC_FOTO'], 'pila_%s.png' % n))
def registra(pg): pg.evaluate(REG); pg.get_by_role('button', name='Registra ora').click(); pg.wait_for_selector('.audio-orologio')
def via(pg): pg.evaluate("() => document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove())")
# i tasti del dialogo, portati in vista uno alla volta se il dialogo scorre, toccati al centro e a un terzo dai bordi
TASTI = """() => { const l = [...document.querySelectorAll('dialog.dialogo-sfondo[open] .dialogo button')], coperti = l.filter(b => { b.scrollIntoView({ block: 'nearest' }); const r = b.getBoundingClientRect(), m = Math.min(r.width, r.height) / 3; return ![[r.left + m, r.top + m], [r.right - m, r.bottom - m], [r.x + r.width / 2, r.y + r.height / 2]].every(([x, y]) => y >= 0 && y <= innerHeight && b.contains(document.elementFromPoint(x, y))); }).map(b => b.textContent); return { n: l.length, coperti }; }"""
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'])
    for w, h in ((360, 640), (820, 1180), (1180, 820)):
        for ordine in ('RQE', 'QRE', 'EQR'):
            ctx = b.new_context(bypass_csp=True, viewport={'width': w, 'height': h}, locale='it-IT', service_workers='block', permissions=['microphone']); pg = ctx.new_page(); er = []; pg.on('pageerror', lambda e: er.append(str(e)))
            pg.goto(URL); pg.wait_for_selector('.tabbar')
            for x in ordine: registra(pg) if x == 'R' else pg.evaluate(QUIZ if x == 'Q' else ERR)
            fermo(pg); s = pg.evaluate("() => { const a = document.querySelector('#avvisi .avviso'), p = document.querySelector('#pillole'); return a ? [a.getBoundingClientRect().bottom, p.getBoundingClientRect().top] : null; }")
            ok(s and s[0] <= s[1], 'E %d %s: l’avviso sta sopra la pila %s' % (w, ordine, s)); foto(pg, '%d_%s' % (w, ordine)); via(pg); liberi(pg, 'A %d %s' % (w, ordine), 3)
            u = pg.evaluate(ULTIMO, 'main .pagina button'); ok(u[0] <= u[1], 'A %d %s: a fondo pagina l’ultimo comando di Oggi sta sopra la pila %s' % (w, ordine, u))
            if ordine == 'RQE':
                pg.evaluate("() => { window.__f = foglio({ titolo: 'Prova', corpo: h('p', null, 'x') }); }"); liberi(pg, 'B %d foglio aperto' % w, 3); pg.evaluate("() => __f.chiudi()"); liberi(pg, 'B %d foglio chiuso' % w, 3)
                pg.evaluate("() => { const t = h('div', { id: 'timer-barra' }, h('span.timer-testo', null, '25:00 Chimica'), h('button.timer-btn', { type: 'button' }, '⏸')); document.body.append(t); }"); liberi(pg, 'C %d timer acceso' % w, 3)
                ok(pg.evaluate("() => { const b = document.querySelector('.timer-btn'), r = b.getBoundingClientRect(); return b.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2)) && document.querySelector('#pillole').getBoundingClientRect().bottom <= document.querySelector('#timer-barra').getBoundingClientRect().top; }"), 'C %d: la pila non copre il timer' % w); foto(pg, '%d_timer' % w)
                k = 280 if h < 1000 else 400
                pg.evaluate("k => { Object.defineProperty(visualViewport, 'height', { value: innerHeight - k, configurable: true }); visualViewport.dispatchEvent(new Event('resize')); }", k); liberi(pg, 'D %d tastiera aperta' % w, 3, k); foto(pg, '%d_tastiera' % w)
                pg.evaluate("() => { delete visualViewport.height; visualViewport.dispatchEvent(new Event('resize')); }"); liberi(pg, 'D %d tastiera chiusa' % w, 3)
                pg.evaluate("() => document.querySelectorAll('.pronta, .errore').forEach(x => x.remove())"); liberi(pg, 'A %d resta la registrazione' % w, 1)
            ok(not er, 'nessun errore di pagina %s' % er[:2]); ctx.close()
    for w, h, scala in ((740, 360, 1), (844, 390, 1), (360, 640, 1), (320, 568, 1), (360, 780, 1.25)):
        ctx = b.new_context(bypass_csp=True, viewport={'width': w, 'height': h}, locale='it-IT', service_workers='block', permissions=['microphone']); pg = ctx.new_page(); pg.goto(URL); pg.wait_for_selector('.tabbar'); registra(pg); via(pg); pg.evaluate("s => document.documentElement.style.setProperty('--scala', s)", scala)
        for n in (1, 2, 3):
            if n > 1: pg.evaluate(QUIZ if n == 2 else ERR)
            for voci in (['Elimina', 'Tieni'], ['Uno', 'Due', 'Tre', 'Quattro', 'Cinque']):
                pg.evaluate("v => { chiedi('Eliminare la registrazione?', v.map(x => ({ testo: x, valore: x })), 'Non si può recuperare. L’audio resta salvato solo su questo dispositivo.'); }", voci); pg.wait_for_function("() => document.querySelector('dialog.dialogo-sfondo[open]')?.style.pointerEvents !== 'none'"); fermo(pg); t = pg.evaluate(TASTI)   # 24/12: nei primi 400 ms la conferma non sente il dito
                ok(t['n'] >= len(voci) and not t['coperti'], 'F %dx%d, %d pillole, %d scelte: i tasti del dialogo si toccano (coperti %s)' % (w, h, n, len(voci), t['coperti'])); liberi(pg, 'F %dx%d, %d pillole: la registrazione si raggiunge' % (w, h, n), 1)
                if voci[0] == 'Elimina': foto(pg, 'dialogo_%dx%d_%d' % (w, h, n))
                pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('dialog.dialogo-sfondo[open]')")
            fermo(pg); liberi(pg, 'F %dx%d: chiuso il dialogo ci sono tutte' % (w, h), n)
        ctx.close()
    b.close()
srv.shutdown(); print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(1 if err else 0)
