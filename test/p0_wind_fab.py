"""P0-1 dell'audit (17/12) superato dalla Fase 1 (18/12, scelta dell'utente): Wind non sta più sulle schermate principali,
quindi non copre il «＋»; in Oggi torna il campo rapido; Wind compare solo nei visori marcati con conWind (lettore, quiz, lezione).
Misura: document.elementFromPoint al centro del «＋» = il «＋» stesso, a 360 px e a 390 px."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

MISURA = """() => {
  const f = document.querySelector('.fab'); if (!f || !f.getClientRects().length) return null;
  const rf = f.getBoundingClientRect(), sopra = document.elementFromPoint(rf.left + rf.width / 2, rf.top + rf.height / 2);
  return { wind: document.querySelectorAll('body > .masc-tasto').length, colpisce: !!sopra && !!sopra.closest('.fab') };
}"""

with sync_playwright() as p:
    b = p.chromium.launch()
    for larg in (360, 390):
        ctx = b.new_context(viewport={'width': larg, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
        chiudi_rete(ctx, forza=True)
        ctx.add_init_script("try { localStorage.setItem('imc-mascotte', '1'); } catch (e) {}")
        pg = ctx.new_page(); pagina_err = []
        pg.on('pageerror', lambda e: pagina_err.append(str(e)))
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
        pg.wait_for_function("() => typeof Mascotte !== 'undefined' && Mascotte.accesa", timeout=30000)
        # 18/12 (Fase 1, scelta dell'utente): sulle schermate principali Wind non c'è più, quindi non può coprire il «＋»
        for scheda, vista in (('cal', 'mese'), ('cal', 'settimana'), ('cal', 'agenda'), ('cal', 'giorno')):
            pg.evaluate("([s, v]) => vai(s, v)", [scheda, vista])
            pg.wait_for_function("v => UI.vista === v && document.querySelector('.fab')", arg=vista)
            m = pg.evaluate(MISURA)
            ok(m and m['wind'] == 0 and m['colpisce'], '%d · %s: niente Wind sulla pagina, il tocco al centro va al «＋» (%s)' % (larg, vista, m))
        pg.evaluate("() => vai('oggi')"); pg.wait_for_function("() => UI.scheda === 'oggi'")
        r = pg.evaluate("() => ({ wind: document.querySelectorAll('body > .masc-tasto').length, rapido: (e => !!e && getComputedStyle(e).display !== 'none')(document.querySelector('.rapido-box')) })")
        ok(r['wind'] == 0 and r['rapido'], '%d · Oggi: niente Wind, torna il campo rapido (%s)' % (larg, r))
        # nei visori marcati (lettore, quiz, lezione) Wind c'è; negli altri no
        pg.evaluate("() => { conWind(visore('Lettore di prova')); }")
        pg.wait_for_selector('dialog.con-wind .masc-tasto', timeout=5000)
        ok(pg.locator('dialog.con-wind .masc-tasto').count() == 1, '%d · visore con Wind: il tasto c\'è' % larg)
        pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
        pg.evaluate("() => { visore('Elenco qualsiasi'); }"); pg.wait_for_timeout(300)
        ok(pg.locator('dialog.visore .masc-tasto').count() == 0, '%d · visore qualsiasi: niente Wind' % larg)
        if larg == 360: pg.screenshot(path='test/artifacts/p0-wind-fab-360.png')
        ok(not pagina_err, '%d: nessun errore in pagina (%s)' % (larg, pagina_err[:2]))
        ctx.close()
    b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
