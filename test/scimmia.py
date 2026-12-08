"""Scimmia: clic casuali nell'app; dopo ogni passo controlla che la barra in basso sia ancora toccabile.
Uso (dalla cartella del repo): python test/scimmia.py SEME PASSI LARGHEZZA (la lancia test/blocco_app.py)"""
import os, sys, random, json
sys.path.insert(0, os.getcwd())
src = open('test/bib_indice.py', encoding='utf-8').read()
exec(src.split('def apri_indice')[0])   # server su dist/, pdf(), CON, SENZA, PREPARA
from playwright.sync_api import sync_playwright

SEME, PASSI, W = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
rnd = random.Random(SEME)
VIETATI = r'/elimina|esci|disconnetti|ripristina|cancella|svuota|accedi|google|drive|ricarica|aggiorna app|esporta|scarica|condividi|account|ospite/i'
CANDIDATI = """(vietati) => { const re = new RegExp(vietati.slice(1, vietati.lastIndexOf('/')), 'i');
  const vis = e => { const r = e.getBoundingClientRect(); if (r.width < 2 || r.height < 2 || r.bottom < 0 || r.top > innerHeight || r.right < 0 || r.left > innerWidth) return false;
    const x = r.left + r.width / 2, y = r.top + r.height / 2, t = document.elementFromPoint(x, y); return !!t && (e === t || e.contains(t)); };
  return Array.from(document.querySelectorAll('button, [role=button], .chip, summary, a[href^="#"], .bib-apri, label.interruttore'))
    .filter(e => !e.disabled && vis(e) && !re.test((e.getAttribute('aria-label') || '') + ' ' + (e.textContent || '')))
    .map(e => { const r = e.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2, t: ((e.getAttribute('aria-label') || e.textContent || '').trim().replace(/\\s+/g, ' ').slice(0, 40)), c: e.className.toString().slice(0, 40) }; }); }"""
STATO = """() => { const tb = document.querySelector('.tabbar button, nav button'); let sopra = null, tab = null;
  if (tb) { const r = tb.getBoundingClientRect(); tab = r.width > 0; const t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
    sopra = t && !(tb === t || tb.contains(t)) ? (t.tagName + '.' + t.className.toString().slice(0, 60) + ' < ' + (t.parentElement ? t.parentElement.tagName + '.' + t.parentElement.className.toString().slice(0, 40) : '')) : null; }
  return { scheda: UI.scheda, sopra, tab,
    dialoghi: Array.from(document.querySelectorAll('dialog')).map(d => d.className + (d.open ? ':open' : '') + (d.matches(':modal') ? ':modal' : '')),
    fogli: document.querySelectorAll('.foglio-sfondo').length, lunghi: document.querySelectorAll('.lungo-sfondo').length,
    visori: document.querySelectorAll('.visore').length, aiuti: document.querySelectorAll('.aiuto').length, tendine: document.querySelectorAll('.tendina-menu').length,
    inert: document.querySelectorAll('[inert]').length, vt: document.documentElement.dataset.vt || '', occupati: document.querySelectorAll('[aria-busy=true]').length }; }"""
CHIUDI = """() => { const c = Array.from(document.querySelectorAll('button')).filter(b => /^(annulla|chiudi|indietro|fatto|ho capito|✕|×)$/i.test((b.textContent || '').trim()) || /chiudi|indietro/i.test(b.getAttribute('aria-label') || ''));
  const v = c.reverse().find(b => { const r = b.getBoundingClientRect(); const t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return t && (b === t || b.contains(t)); });
  if (v) { v.click(); return (v.getAttribute('aria-label') || v.textContent).trim(); } return null; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': W, 'height': 800}, service_workers='block')
    pg = ctx.new_page(); errori = []
    pg.on('pageerror', lambda e: errori.append(str(e)[:200]))
    pg.on('dialog', lambda d: d.dismiss())
    pg.on('filechooser', lambda f: None)
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1])
    pg.wait_for_function("() => typeof Stato !== 'undefined' && !!document.querySelector('main')")
    pg.evaluate(PREPARA, [CON, SENZA]); pg.wait_for_timeout(400)
    storia, blocchi = [], []
    for passo in range(PASSI):
        try:
            r = rnd.random()
            if r < 0.06: pg.keyboard.press('Escape'); storia.append('Esc')
            elif r < 0.10:
                c = pg.evaluate(CANDIDATI, VIETATI)
                if c: x = rnd.choice(c); pg.mouse.move(x['x'], x['y']); pg.mouse.down(); pg.wait_for_timeout(600); pg.mouse.up(); storia.append('LUNGO ' + x['t'])
            elif r < 0.13: pg.mouse.click(rnd.randint(5, W - 5), rnd.randint(5, 795)); storia.append('clic a caso')
            else:
                c = pg.evaluate(CANDIDATI, VIETATI)
                if not c: storia.append('nessun candidato')
                else:
                    x = rnd.choice(c); pg.mouse.click(x['x'], x['y'], delay=rnd.choice([0, 0, 30])); storia.append('%s [%s]' % (x['t'], x['c']))
                    if rnd.random() < 0.15: pg.mouse.click(x['x'], x['y']); storia.append('  (doppio)')
            pg.wait_for_timeout(rnd.choice([30, 120, 300]))
            if passo % 5 == 4:
                s = pg.evaluate(STATO)
                if s['sopra'] or not s['tab']:
                    for _ in range(3): pg.keyboard.press('Escape'); pg.wait_for_timeout(150)
                    for _ in range(4):
                        if not pg.evaluate(STATO)['sopra']: break
                        pg.evaluate(CHIUDI); pg.wait_for_timeout(350)
                    s2 = pg.evaluate(STATO)
                    if s2['sopra'] or not s2['tab']:
                        blocchi.append({'passo': passo, 'stato': s2, 'storia': storia[-14:], 'errori': errori[-5:]})
                        pg.screenshot(path='test/artifacts/scimmia-%d-%d-%d.png' % (SEME, W, passo))
                        print('BLOCCO al passo', passo, json.dumps(s2, ensure_ascii=False)); print('  ' + '\n  '.join(storia[-14:])); print('  errori:', errori[-5:])
                        # 08/12 (primo rosso WebKit bloccante, run 48010094063): cosa c'è in cima, per capire senza riprodurre
                        print('  IN CIMA:', pg.evaluate("""() => Array.from(document.querySelectorAll('dialog[open], .foglio-sfondo, .lungo-sfondo, .visore')).map(d => ({
                          cls: (d.className || d.tagName).toString().slice(0, 60), titolo: ((d.querySelector('h1,h2,h3,.foglio-testa') || {}).textContent || '').trim().slice(0, 80),
                          bottoni: Array.from(d.querySelectorAll('button'), b => (b.getAttribute('aria-label') || b.textContent || '').trim().slice(0, 30)).slice(0, 12) }))"""))
                        pg.evaluate("() => { document.querySelectorAll('.visore, .foglio-sfondo, .lungo-sfondo, .aiuto, .tendina-menu, dialog').forEach(x => x.remove()); vai('biblioteca'); }"); pg.wait_for_timeout(300)
                        if len(blocchi) >= 4: break
        except Exception as e:
            storia.append('ECCEZIONE ' + str(e)[:120])
            try: pg.evaluate("() => vai('biblioteca')")
            except Exception: pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_timeout(800)
    print('seme %d largh %d: %d passi, %d blocchi, %d errori JS' % (SEME, W, PASSI, len(blocchi), len(errori)))
    for e in sorted(set(errori))[:10]: print('  JS:', e)
    b.close()
