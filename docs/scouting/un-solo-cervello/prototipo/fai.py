"""Mette insieme il prototipo in un file solo: python3 fai.py → prototipo.html"""
import base64, os
Q = os.path.dirname(os.path.abspath(__file__)); L = lambda f: open(os.path.join(Q, f), encoding='utf-8').read(); B = lambda f: base64.b64encode(open(os.path.join(Q, 'pezzi', f), 'rb').read()).decode()
car = ''.join('@font-face{font-family:%s;font-weight:%d;font-display:swap;src:url(data:font/woff2;base64,%s)}' % (n, p, B(f)) for n, p, f in [('A', w, 'atkinson-hyperlegible-next-latin-%d-normal.woff2' % w) for w in (400, 500, 600)] + [('N', 500, 'newsreader-latin-500-normal.woff2')])
js = '(()=>{' + L('dati.js') + L('app.js').replace('WIND_PNG', 'data:image/png;base64,' + B('wind.png')) + '})()'
open(os.path.join(Q, 'prototipo.html'), 'w', encoding='utf-8').write('<!doctype html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>Prototipo</title><style>' + car + L('stile.css') + '</style></head><body><div id="app"></div><dialog id="foglio"></dialog><div id="avviso" role="status"></div><script>' + js + '</script></body></html>')
