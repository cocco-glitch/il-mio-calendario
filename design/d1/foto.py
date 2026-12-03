"""Fase D1 — anteprima delle 3 direzioni sul DOM reale (nessun byte in app.js).
  python3 design/d1/foto.py   → test/artifacts/d1/<dir>-<tema>-<fase>.png, video della risposta e tavole di confronto"""
import functools, http.server, os, threading, shutil
from playwright.sync_api import sync_playwright
QUI = os.path.dirname(os.path.abspath(__file__)); RAD = os.path.join(QUI, '..', '..')
OUT = os.path.join(RAD, 'test', 'artifacts', 'd1'); os.makedirs(OUT, exist_ok=True)
http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=os.path.join(RAD, 'dist')))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
STR = open(os.path.join(QUI, 'struttura.js'), encoding='utf-8').read()
CSS = [os.path.join(QUI, f) for f in ('base.css', 'a.css', 'b.css', 'c.css')]
APRI = '''async () => { const t = trovaScheda('C-3.1.1-1');
  const f = [{id:'d1-mcq',sk:t.s.id,t:'mcq',lv:'Sbarramento',q:'Quanta energia serve per scaldare 1 kg di acqua di 1 °C?',o:['4186 J','418 J','1000 J','4,186 J','41860 J'],e:'Il calore specifico dell’acqua è 4186 J/(kg·°C): per 1 kg e 1 °C servono 4186 J.'},
             {id:'d1-2',sk:t.s.id,t:'mcq',lv:'Sbarramento',q:'Seconda?',o:['a','b','c','d','e'],e:'x'}];
  await QuizApp.apri(t.pk,t.m,t.micro,t.s,()=>f,{occh:'Fisica',titolo:'Calorimetria',modo:'neuro',verifica:true}); }'''

def pagina(b, tema, video=False):
    kw = dict(viewport={'width': 360, 'height': 780}, device_scale_factor=2, locale='it-IT', service_workers='block', bypass_csp=True,
              color_scheme='dark' if tema == 'scuro' else 'light')
    if video: kw.update(record_video_dir=os.path.join(OUT, 'video-tmp'), record_video_size={'width': 360, 'height': 780}, device_scale_factor=1)
    c = b.new_context(**kw); pg = c.new_page(); pg.clock.set_fixed_time('2026-12-03T09:00:00')
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_timeout(700)
    pg.evaluate("document.querySelectorAll('.foglio-sfondo, .visore').forEach(e => e.remove()); document.querySelectorAll('dialog[open]').forEach(d => d.close())")
    for f in CSS: pg.add_style_tag(path=f)
    pg.evaluate("t => { document.documentElement.dataset.tema = t; }", tema)
    return c, pg

def applica(pg, d, fase, tema):
    pg.evaluate("t => { document.documentElement.dataset.tema = t; }", tema)
    return pg.evaluate(STR, {'dir': d, 'fase': fase})

def quiz(pg):
    pg.evaluate("vai('studio')"); pg.wait_for_function("!!trovaScheda('C-3.1.1-1')", timeout=15000)
    pg.evaluate(APRI); pg.wait_for_selector('.qz-domanda'); pg.wait_for_timeout(300)

def rispondi(pg):
    pg.locator('.visore .qz-cert button').nth(2).click()
    pg.locator('.visore button.qz-opz-b').filter(has_text='4186 J').first.click(); pg.wait_for_timeout(250)

with sync_playwright() as p:
    b = p.chromium.launch()
    for d in 'abc':
        for tema in ('chiaro', 'scuro'):
            c, pg = pagina(b, tema)
            applica(pg, d, 'oggi', tema); pg.wait_for_timeout(200); pg.screenshot(path=os.path.join(OUT, f'{d}-{tema}-oggi.png'))
            quiz(pg); applica(pg, d, 'domanda', tema); pg.wait_for_timeout(200); pg.screenshot(path=os.path.join(OUT, f'{d}-{tema}-1-domanda.png'))
            applica(pg, d, 'menu', tema); pg.wait_for_timeout(350); pg.screenshot(path=os.path.join(OUT, f'{d}-{tema}-2-menu.png'))
            pg.evaluate("document.querySelectorAll('.d1-menu, .d1-fumetto').forEach(e => e.remove())")
            rispondi(pg); applica(pg, d, 'risposta', tema); pg.wait_for_timeout(1000); pg.screenshot(path=os.path.join(OUT, f'{d}-{tema}-3-risposta.png'))
            c.close()
        # video della risposta nel tema «naturale» della direzione
        tema = 'scuro' if d == 'c' else 'chiaro'
        c, pg = pagina(b, tema, video=True); quiz(pg); applica(pg, d, 'video', tema); pg.wait_for_timeout(900)
        pg.locator('.visore .qz-cert button').nth(2).click(); pg.wait_for_timeout(500)
        pg.locator('.visore button.qz-opz-b').filter(has_text='4186 J').first.click(); applica(pg, d, 'risposta', tema); pg.wait_for_timeout(1800)
        v = pg.video.path(); c.close(); shutil.move(v, os.path.join(OUT, f'{d}-video-risposta.webm'))
    b.close()
shutil.rmtree(os.path.join(OUT, 'video-tmp'), ignore_errors=True)

# tavole: una per direzione, righe chiaro/scuro × colonne Oggi, Domanda, Menu, Risposta (composte con il browser, senza PIL)
NOMI = {'a': 'A · Studio calmo', 'b': 'B · Vivace', 'c': 'C · Notte di studio'}
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 1520, 'height': 1700})
    for d in 'abc':
        celle = ''.join(f'<img src="{d}-{t}-{f}.png">' for t in ('chiaro', 'scuro') for f in ('oggi', '1-domanda', '2-menu', '3-risposta'))
        html = f'''<html><body style="margin:0;background:#8a8f96;font:700 22px system-ui;color:#fff"><div style="padding:14px 16px 0">{NOMI[d]} — Oggi · Domanda · Menu ⋯ con tutorial · Risposta giusta (sopra chiaro, sotto scuro)</div>
          <div style="display:grid;grid-template-columns:repeat(4,360px);gap:16px;padding:16px">{celle.replace('<img', '<img style="width:360px;border-radius:10px"')}</div></body></html>'''
        f = os.path.join(OUT, f'_tavola-{d}.html'); open(f, 'w', encoding='utf-8').write(html)
        pg.goto('file:///' + f.replace(os.sep, '/')); pg.wait_for_timeout(300)
        pg.screenshot(path=os.path.join(OUT, f'tavola-{d}.png'), full_page=True); os.remove(f)
    b.close()
print('ok', sorted(os.listdir(OUT)))
