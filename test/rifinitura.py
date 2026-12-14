# ⭐ Regola della rifinitura e del movimento (13/12), punto 2: anteprima del link (og:) in index.html.
# Statico su public/index.html e dinamico sulla pagina servita da dist: titolo, descrizione, immagine assoluta che esiste
# davvero in dist, nessun dato personale (la descrizione è quella pubblica del manifest). Il punto 11 (anello di focus) è in a11y.py.
import os, re, json, http.server
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
from comune import servi
QUI = os.path.dirname(os.path.abspath(__file__))
RADICE = os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist')
SITO = 'https://cocco-glitch.github.io/il-mio-calendario/'
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

html = open(os.path.join(QUI, '..', 'public', 'index.html'), encoding='utf-8').read()
man = json.load(open(os.path.join(QUI, '..', 'public', 'manifest.webmanifest'), encoding='utf-8'))
def meta(attr, nome, testo=html):
    m = re.search(r'<meta %s="%s" content="([^"]*)"' % (attr, re.escape(nome)), testo)
    return m.group(1) if m else None
og = {k: meta('property', 'og:' + k) for k in ('type', 'url', 'title', 'description', 'image', 'image:width', 'image:height', 'image:alt', 'locale', 'site_name')}
ok(og['title'] == man['name'], 'og:title = nome del manifest (%r)' % og['title'])
ok(og['description'] == man['description'] and meta('name', 'description') == man['description'], 'og:description e description = descrizione pubblica del manifest (%r)' % og['description'])
ok(og['type'] == 'website' and og['locale'] == 'it_IT' and og['site_name'] == man['name'], 'og:type, og:locale, og:site_name')
ok(og['url'] == SITO, 'og:url assoluto sul sito (%r)' % og['url'])
img = og['image'] or ''
ok(img.startswith(SITO), 'og:image assoluta sul sito: le anteprime di WhatsApp e simili non risolvono i percorsi relativi (%r)' % img)
locale = os.path.join(RADICE, urlparse(img).path.replace('/il-mio-calendario/', '', 1)) if img else ''
ok(bool(img) and os.path.isfile(locale), 'og:image esiste in dist (%s)' % locale)
if os.path.isfile(locale):
    with open(locale, 'rb') as f: testa = f.read(24)
    w, h = int.from_bytes(testa[16:20], 'big'), int.from_bytes(testa[20:24], 'big')
    ok(testa[:8] == b'\x89PNG\r\n\x1a\n' and (str(w), str(h)) == (og['image:width'], og['image:height']), 'og:image:width/height = misure vere del PNG (%dx%d)' % (w, h))
ok(bool(og['image:alt']), 'og:image:alt presente')
ok(meta('name', 'twitter:card') == 'summary', 'twitter:card summary (immagine quadrata)')
ok(meta('name', 'robots') == 'noindex, nofollow', 'robots noindex resta: l’anteprima non rende il sito indicizzabile')

http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'
srv, _ = servi(RADICE)
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(viewport={'width': 360, 'height': 740})
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    viva = pg.evaluate("[...document.head.querySelectorAll('meta[property^=\"og:\"]')].map(m => m.getAttribute('property'))")
    ok(len(viva) == 10, 'la pagina servita ha i 10 og: nella testa (%d)' % len(viva))
    # 14/12 (voce 81): un @property con inherits:false sul nome di un token lo azzera fuori da :root (schede a 0 px)
    r = pg.evaluate("(() => { const c = document.createElement('section'); c.className = 'card'; document.querySelector('#app').appendChild(c); const v = [getComputedStyle(document.documentElement).getPropertyValue('--raggio').trim(), getComputedStyle(c).borderTopLeftRadius]; c.remove(); return v; })()")
    ok(r[0] not in ('', '0px') and r[1] == r[0], 'le schede usano il token --raggio (radice %s, .card %s)' % tuple(r))
    import re as _re
    css = open(os.path.join(RADICE, 'style.css'), encoding='utf-8').read()
    tok = set(t for b in _re.findall(r':root[^{]*\{([^}]*)\}', css) for t in _re.findall(r'(--[\w-]+)\s*:', b))
    reg = set(_re.findall(r'@property\s+(--[\w-]+)', css))
    ok(not (tok & reg), 'nessun @property registra un token di :root (%s)' % ', '.join(sorted(tok & reg)))
    br.close()
print('TUTTO OK' if not err else '%d FAIL' % len(err))
