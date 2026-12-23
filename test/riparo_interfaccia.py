"""23/12/2026, caccia agli errori, zona interfaccia (A). Dati inventati, rete chiusa, AI simulata. Un caso per difetto: [A-n]."""
import os, re, subprocess
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attesa, FERMO
RAD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
srv, base = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(RAD, 'dist'))
FOTO, err = os.environ.get('IMC_FOTO'), []
PUL = "() => { document.querySelectorAll('dialog[open], .aiuto, .tendina-menu, .lungo-sfondo').forEach(x => x.remove()); document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove()); }"
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
def pagina(br, w=360, h=780, tema='chiaro', scala=1):
    ctx = br.new_context(viewport={'width': w, 'height': h}, has_touch=True, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pg.set_default_timeout(8000); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.goto(ruolo_url(base + 'index.html', 'owner'))
    pg.wait_for_function("() => Studio.pkStep().length >= 3", timeout=20000)
    pg.evaluate("([t, s]) => { const i = imp(); i.tema = t; i.scala = s; Stato.salva(i); applicaTema(); disegna(); }", [tema, scala]); return pg
def apri(pg, js, sel=None):
    pg.evaluate(PUL); pg.evaluate('() => { ' + js + ' }')
    if sel: pg.locator(sel).first.wait_for()
    pg.wait_for_function(FERMO)   # fine dell'entrata: qui si misurano posizioni
def foto(pg, n):
    if FOTO: pg.screenshot(path=os.path.join(FOTO, n + '.png'))
def doppio(pg, loc, ms):
    """Due tocchi nello stesso punto a distanza di `ms`, come un dito: il secondo cade su ciò che c'è lì in quel momento."""
    r = loc.bounding_box(); pg.mouse.click(r['x'] + r['width'] / 2, r['y'] + r['height'] / 2, click_count=2, delay=ms / 2); pg.wait_for_function(FERMO)
def indietro(pg, cond): pg.evaluate("history.back()"); return attesa(pg.wait_for_function, cond, timeout=2000)
FUORI = "s => { const c = document.querySelector(s), r = c.getBoundingClientRect(); return [c.scrollWidth - c.clientWidth, ...[...c.querySelectorAll('*')].map(e => Math.round(e.getBoundingClientRect().right - r.right))].reduce((a, b) => Math.max(a, b), 0); }"

with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = pagina(br)
    # [A-1] Indietro chiude prima il menu aperto, e solo quello
    apri(pg, "UI.studioSub = null; vaiStudio('piano')", 'main .tendina-btn'); pg.locator('main .tendina-btn').first.click(); pg.locator('.tendina-menu').wait_for()
    ok(indietro(pg, "() => !document.querySelector('.tendina-menu')") and pg.evaluate("UI.scheda") == 'studio', 'A-1 tendina aperta: Indietro la chiude e resta in Studio')
    ok(indietro(pg, "() => UI.scheda === 'oggi'"), 'A-1 il secondo Indietro torna a Oggi, come prima')
    apri(pg, "vai('biblioteca')"); pg.locator('.tabbar button').nth(2).dispatch_event('contextmenu'); pg.locator('.lungo-menu').wait_for()
    ok(indietro(pg, "() => !document.querySelector('.lungo-sfondo')") and pg.evaluate("UI.scheda") == 'biblioteca', 'A-1 menu del tocco prolungato: Indietro lo chiude e resta nella pagina')
    pg.wait_for_function("() => performance.now() - lungoAppena > 500")   # dopo un tocco prolungato l'app ignora i clic per mezzo secondo
    apri(pg, "apriAppunto()", 'dialog[open] .tendina-btn'); pg.locator('dialog[open] .tendina-btn').first.click(); pg.locator('.tendina-menu').wait_for()
    ok(indietro(pg, "() => !document.querySelector('.tendina-menu')") and pg.locator('dialog[open]').count() == 1, 'A-1 menu dentro un visore: si chiude il menu, il visore resta')
    br.close()
srv.shutdown()
print('TUTTO OK riparo_interfaccia' if not err else 'FALLITI: ' + ' | '.join(err)); raise SystemExit(1 if err else 0)
