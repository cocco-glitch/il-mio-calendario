"""P0-1 dell'audit di solidità (17/12/2026): Wind non copre il «＋».
Prima: .masc-tasto (z 6) e .fab (z 5) avevano lo stesso bordo basso e la stessa colonna (right 14/16 px): un tocco sul «＋»
in Mese, Settimana, Giorno, Agenda e Promemoria apriva la chat di Wind invece di «Nuovo».
Ora con il «＋» in pagina Wind sale sopra di lui (anche con la barra del timer); senza «＋» (Oggi, Studio) resta in basso.
Misura: rettangoli disgiunti e document.elementFromPoint al centro del «＋» = il «＋» stesso, a 360 px e a 390 px."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

MISURA = """() => {
  const f = document.querySelector('.fab'), w = document.querySelector('body > .masc-tasto');
  if (!w) return null;
  const rw = w.getBoundingClientRect();
  if (!f || !f.getClientRects().length) return { fab: false, wBasso: Math.round(innerHeight - rw.bottom) };
  const rf = f.getBoundingClientRect();
  const sopra = document.elementFromPoint(rf.left + rf.width / 2, rf.top + rf.height / 2);
  const disgiunti = rw.right <= rf.left || rw.left >= rf.right || rw.bottom <= rf.top || rw.top >= rf.bottom;
  return { fab: true, disgiunti, colpisce: !!sopra && !!sopra.closest('.fab'), wBasso: Math.round(innerHeight - rw.bottom), fAlto: Math.round(innerHeight - rf.top) };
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
        pg.wait_for_selector('body > .masc-tasto')
        for scheda, vista in (('cal', 'mese'), ('cal', 'settimana'), ('cal', 'agenda'), ('cal', 'giorno')):
            pg.evaluate("([s, v]) => vai(s, v)", [scheda, vista])
            pg.wait_for_function("v => UI.vista === v && document.querySelector('.fab')", arg=vista)
            m = pg.evaluate(MISURA)
            ok(m and m['fab'] and m['disgiunti'] and m['colpisce'], '%d · %s: Wind non copre il «＋» e il tocco al centro va al «＋» (%s)' % (larg, vista, m))
        # con la barra del timer il «＋» sale: Wind deve salire ancora sopra
        pg.evaluate("() => { const t = document.createElement('div'); t.id = 'timer-barra'; t.style.cssText = 'position:fixed;left:0;right:0;height:50px'; t.style.bottom = 'calc(var(--tab-h) + 8px)'; document.body.append(t); }")
        m = pg.evaluate(MISURA)
        ok(m and m['disgiunti'] and m['colpisce'], '%d · con la barra del timer Wind resta sopra il «＋» (%s)' % (larg, m))
        pg.evaluate("() => document.getElementById('timer-barra').remove()")
        # senza «＋» Wind torna nella sua posizione bassa di sempre
        pg.evaluate("() => vai('oggi')"); pg.wait_for_function("() => UI.scheda === 'oggi' && !document.querySelector('.fab')")
        m = pg.evaluate(MISURA)
        ok(m and not m['fab'] and m['wBasso'] < 140, '%d · Oggi (senza «＋»): Wind resta in basso (%s)' % (larg, m))
        # Wind trascinato dall'utente (left/top in linea): la regola non lo sposta
        pg.evaluate("() => vai('cal', 'mese')"); pg.wait_for_function("() => document.querySelector('.fab')")
        if larg == 360: pg.screenshot(path='test/artifacts/p0-wind-fab-360.png')
        pg.evaluate("() => { const w = document.querySelector('body > .masc-tasto'); w.style.left = '20px'; w.style.top = '200px'; w.style.bottom = w.style.right = 'auto'; }")
        top = pg.evaluate("() => Math.round(document.querySelector('body > .masc-tasto').getBoundingClientRect().top)")
        ok(top == 200, '%d · Wind spostato a mano resta dove l\'utente l\'ha messo (top %s)' % (larg, top))
        ok(not pagina_err, '%d: nessun errore in pagina (%s)' % (larg, pagina_err[:2]))
        ctx.close()
    b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
