"""Fase D2: schermate di confronto a 360 px (chiaro e scuro, stile attuale e «vivace»).
  python3 design/d2-foto.py <cartella-uscita> [vivace]"""
import functools, http.server, os, sys, threading
from playwright.sync_api import sync_playwright
QUI = os.path.dirname(os.path.abspath(__file__)); RADICE = os.path.join(QUI, '..', 'dist')
OUT = sys.argv[1]; STILE = sys.argv[2] if len(sys.argv) > 2 else ''
os.makedirs(OUT, exist_ok=True)
http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=RADICE))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
QUIZ = '''async () => { const t = trovaScheda('C-3.1.1-1');
  const f = [{id:'d2-mcq',sk:t.s.id,t:'mcq',lv:'Sbarramento',q:'Quanta energia libera serve per sintetizzare una mole di ATP?',o:['7,3 kcal','2 kcal','30 kcal','12 kcal','0,5 kcal'],e:'Circa 7,3 kcal/mol.'}];
  await QuizApp.apri(t.pk,t.m,t.micro,t.s,()=>f,{occh:'Prova',titolo:'Quiz di prova',modo:'neuro',verifica:true}); }'''
with sync_playwright() as p:
    br = p.chromium.launch()
    for tema in ['chiaro', 'scuro']:
        ctx = br.new_context(viewport={'width': 360, 'height': 780}, device_scale_factor=2, locale='it-IT', service_workers='block', color_scheme='dark' if tema == 'scuro' else 'light')
        pg = ctx.new_page(); pg.clock.set_fixed_time('2026-12-03T09:00:00'); pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_timeout(500)
        pg.evaluate("([t, s]) => { const i = imp(); i.tema = t; i.stile = s; applicaTema(); }", [tema, STILE])
        def foto(nome):
            pg.wait_for_timeout(450); pg.screenshot(path=os.path.join(OUT, '%s-%s.png' % (nome, tema)))
        def pulisci():
            pg.keyboard.press('Escape'); pg.evaluate("document.querySelectorAll('.visore, .foglio-sfondo').forEach(e => e.remove())")
        for s in ['oggi', 'studio', 'cal']:
            pulisci(); pg.evaluate("s => { UI.altroSez = null; vai(s); }", s); foto(s)
        pulisci(); pg.evaluate("UI.altroSez = 'aspetto'; vai('altro')"); foto('aspetto')
        pulisci(); pg.evaluate("UI.altroSez = null; vai('studio')"); pg.wait_for_function("!!trovaScheda('C-3.1.1-1')", timeout=15000)
        pg.evaluate(QUIZ); pg.wait_for_selector('.qz-domanda'); foto('quiz')
        pg.locator('.visore button.qz-opz-b').first.click(); foto('quiz-risposta')
        ctx.close()
    br.close()
print('foto in', OUT)
