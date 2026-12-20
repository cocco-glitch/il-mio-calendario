"""Critica del 18/12: «Wind (52×52 px fisso) copre un controllo in 3 schermate su 4 a 360 px». Misura di C (20/12) sulle schede
principali a 360×780, in cima e a fine scorrimento: Oggi, Calendario, Studio (Piano, Carte, Statistiche), Biblioteca, Appunti,
Altro e le sue 4 pagine di impostazioni. Sovrapposizione = un controllo toccabile della schermata sotto il rettangolo di Wind.
Dal 18/12 (Fase 1) Wind vive solo nei visori `con-wind` (07-mascotte.ts, aggancia): qui deve risultare assente o senza sovrapposizioni.
I visori (quiz, lettore, lezione) li misura test/wind_spazio.py."""
import os, sys
RAD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, os.path.join(RAD, 'test'))
from playwright.sync_api import sync_playwright
from comune import servi
srv, base = servi(os.path.join(RAD, 'dist'))
OUT = os.environ.get('IMC_FOTO')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
MISURA = """(nome) => { const vis = e => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden';
  const winds = [...document.querySelectorAll('.masc-tasto')].filter(vis);
  const ctl = [...document.querySelectorAll('button, a[href], input, select, textarea, summary, [role=button], [tabindex="0"]')]
    .filter(e => vis(e) && !e.closest('.masc-tasto') && !e.closest('dialog:not([open])'));
  const cop = [];
  for (const w of winds) { const r = w.getBoundingClientRect();
    for (const e of ctl) { const q = e.getBoundingClientRect();
      const ox = Math.max(0, Math.min(q.right, r.right) - Math.max(q.left, r.left)), oy = Math.max(0, Math.min(q.bottom, r.bottom) - Math.max(q.top, r.top));
      if (ox * oy > 0) cop.push({ el: (e.getAttribute('aria-label') || e.textContent || e.tagName).trim().slice(0, 30), px: Math.round(ox * oy), area: Math.round(q.width * q.height) }); } }
  return { nome, wind: winds.length, coperti: cop }; }"""
FONDO = "() => document.querySelectorAll('main, main *').forEach(e => { if (e.scrollHeight > e.clientHeight + 4 && /auto|scroll/.test(getComputedStyle(e).overflowY)) e.scrollTop = e.scrollHeight; })"
FERMO = "() => new Promise(ok => requestAnimationFrame(() => requestAnimationFrame(ok)))"
ris = []
def misura(pg, nome):
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo, #avvisi .avviso').forEach(x => x.remove())")
    pg.wait_for_function("() => !document.getAnimations().some(a => a.playState === 'running' && a.effect && a.effect.getComputedTiming().iterations !== Infinity)", timeout=10000)
    ris.append(pg.evaluate(MISURA, nome))
    if OUT: pg.screenshot(path=os.path.join(OUT, 'windschede_' + nome + '.png'))
    pg.evaluate(FONDO); pg.evaluate(FERMO)
    ris.append(pg.evaluate(MISURA, nome + '-fondo'))
SCHEDE = [
    ('oggi', "() => vai('oggi')"),
    ('calendario', "() => vai('cal')"),
    ('studio-piano', "() => vaiStudio('piano')"),
    ('studio-carte', "() => vaiStudio('carte')"),
    ('studio-statistiche', "() => vaiStudio('statistiche')"),
    ('biblioteca', "() => vai('biblioteca')"),
    ('appunti', "() => vai('appunti')"),
    ('altro', "() => { UI.altroSez = null; vai('altro'); }"),
] + [('altro-' + k, "() => { UI.altroSez = '%s'; vai('altro'); }" % k) for k in ('aspetto', 'studio', 'calendario', 'dati')]  # GRUPPI_ALTRO (08-viste.ts:661)
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script("try { localStorage.setItem('imc-mascotte', '1'); } catch (e) {}")
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.wait_for_function("() => typeof Mascotte !== 'undefined' && Mascotte.accesa", timeout=30000)
    ok(True, 'Wind accesa (Mascotte.accesa): la misura non è vuota per mascotte spenta')
    for nome, js in SCHEDE:
        pg.evaluate(js); pg.wait_for_selector('main'); pg.evaluate(FERMO)
        ok(pg.evaluate("() => UI.scheda") == {'calendario': 'cal'}.get(nome, nome.split('-')[0]), '%s: la scheda è aperta' % nome)
        misura(pg, nome)
    # controllo positivo: in un visore con-wind Wind compare e la misura lo conta (la misura non è cieca)
    pg.evaluate("() => { const d = document.createElement('dialog'); d.className = 'con-wind'; d.id = 'prova-wind'; document.body.append(d); d.showModal(); }")
    pg.wait_for_selector('#prova-wind .masc-tasto', timeout=10000)
    ok(pg.evaluate(MISURA, 'prova')['wind'] == 1, 'controllo positivo: Wind visibile e contata nel visore con-wind di prova')
    b.close()
srv.shutdown()
print('  schermata → Wind visibili · controlli coperti')
for r in ris: print('   %-26s %d · %s' % (r['nome'], r['wind'], [(c['el'], c['px'], c['area']) for c in r['coperti']] or '—'))
cop = [r for r in ris if r['coperti']]
print('  schermate con un controllo sotto Wind: %d su %d' % (len(cop), len(ris)))
for r in ris: ok(not r['coperti'], '%s: nessun controllo sotto Wind' % r['nome'])
if err: print('\n'.join('FAIL ' + e for e in err)); raise SystemExit(1)
print('TUTTO OK')
