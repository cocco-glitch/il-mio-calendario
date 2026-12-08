"""R22 U-184 (08/12): il primo quiz di una materia scaricava la banca della materia intera (79-170 KB gzip, fino a 1,1 MB)
per usarne una scheda. Ora la build scrive anche un file per scheda e l'app scarica solo quello. Controlli:
1. build: ogni scheda delle banche ha il suo file; insieme contengono tutte le domande, nessuna in più, e le immagini usate;
2. primo quiz di una scheda: si scarica solo `scheda/<id>.json`, non la banca della materia;
3. le domande sono le stesse che dà la banca della materia (stessi id, stesso ordine);
4. se il file della scheda non arriva si ripiega sulla banca della materia (le domande ci sono lo stesso);
5. con la banca della materia già in memoria non si scaricano più file di scheda."""
import json, os, re
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
url = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# 1. build
cart = os.path.join(root, 'studio', 'banca')
for f in sorted(x for x in os.listdir(cart) if re.match(r'^banca-step-\d+\.json$', x)):
    b = json.load(open(os.path.join(cart, f), encoding='utf-8'))
    mancanti, ids, img_ok = [], [], True
    for sk in b['schede']:
        p = os.path.join(cart, 'scheda', sk + '.json')
        if not os.path.exists(p): mancanti.append(sk); continue
        s = json.load(open(p, encoding='utf-8'))
        ids += [d['id'] for d in s['domande']]
        usate = {i['i'] for d in s['domande'] for i in (d.get('img') or [])}
        img_ok &= usate <= set(s['immagini']) and list(s['schede']) == [sk] and all(d['sk'] == sk for d in s['domande'])
    ok(not mancanti, '1: %s: un file per ognuna delle %d schede (mancano %s)' % (f, len(b['schede']), mancanti[:3]))
    ok(sorted(ids) == sorted(d['id'] for d in b['domande']), '1: %s: i file di scheda hanno tutte le %d domande, nessuna in più' % (f, len(b['domande'])))
    ok(img_ok, '1: %s: ogni file ha solo la sua scheda e le immagini che usa' % f)

SPIA = r"""window.__banca = []; const f0 = window.fetch;
window.fetch = function (u, ...r) { const s = String(u && u.url || u); if (/studio\/banca\//.test(s)) window.__banca.push(s.replace(/.*studio\/banca\//, '')); return f0.call(this, u, ...r); };"""
SK = 'C-3.1.1-1'
DOMANDE = "sk => { const t = trovaScheda(sk); return Banca.scheda(t.pk, t.m, t.micro, t.s).then(b => b.domande.map(d => d.id)); }"

with sync_playwright() as p:
    b = p.chromium.launch()
    def pagina(blocca_scheda=False):
        ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
        ctx.route('https://**/*', lambda r: r.abort())
        if blocca_scheda: ctx.route('**/studio/banca/scheda/**', lambda r: r.abort())
        pg = ctx.new_page(); pg.add_init_script(SPIA); pg.goto(url); pg.wait_for_selector('.tabbar')
        pg.wait_for_function("sk => !!trovaScheda(sk)", arg=SK, timeout=15000)
        return ctx, pg
    ctx, pg = pagina()
    ids = pg.evaluate(DOMANDE, SK)
    scaricati = pg.evaluate("() => window.__banca.slice()")
    ok(scaricati == ['scheda/' + SK + '.json'], '2: primo quiz: scaricato solo il file della scheda (%s)' % scaricati)
    # 3. stesse domande della banca della materia
    rif = pg.evaluate("sk => fetch('studio/banca/banca-step-3-C.json').then(r => r.json()).then(B => B.domande.filter(d => d.sk === sk).map(d => d.id))", SK)
    nascoste = pg.evaluate("sk => [...Banca.nascoste(sk)]", SK) if pg.evaluate("() => typeof Banca.nascoste === 'function'") else []
    ok(len(ids) >= 5 and ids == [x for x in rif if x not in nascoste], '3: stesse domande della banca della materia (%d, stesso ordine)' % len(ids))
    # 5. banca della materia già in memoria → niente più file di scheda
    pg.evaluate("() => { window.__banca.length = 0; return Banca.carica(3, 'C'); }")
    pg.evaluate("() => { window.__banca.length = 0; }")
    altra = pg.evaluate("() => { const s = Studio.pkStep().flatMap(pk => pk.materie.filter(m => m.m === 'C').flatMap(m => m.sottostep.flatMap(x => Studio.schedeDi(x)))).map(x => x.id).find(id => /^C-3\\./.test(id) && id !== 'C-3.1.1-1'); return s; }")
    if altra:
        pg.evaluate(DOMANDE, altra)
        ok(pg.evaluate("() => window.__banca.slice()") == [], '5: con la materia in memoria la scheda %s non scarica altro (%s)' % (altra, pg.evaluate("() => window.__banca.slice()")))
    else:
        ok(False, '5: nessuna seconda scheda di chimica dello step 3 trovata')
    ctx.close()
    # 4. il file della scheda non arriva → ripiego sulla materia
    ctx, pg = pagina(blocca_scheda=True)
    ids4 = pg.evaluate(DOMANDE, SK)
    sc4 = pg.evaluate("() => window.__banca.slice()")
    ok(ids4 == ids and 'banca-step-3-C.json' in sc4, '4: file della scheda irraggiungibile: domande dalla banca della materia (%s)' % sc4)
    ctx.close()
    b.close()

srv.shutdown()
print('\n' + ('TUTTO OK' if not err else '%d FALLITI' % len(err)))
raise SystemExit(1 if err else 0)
