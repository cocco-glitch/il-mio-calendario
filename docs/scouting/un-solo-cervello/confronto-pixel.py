"""N59, soglia A2 di D (27/12/2026): a layout nuovo SPENTO l'app è uguale, pixel per pixel, a quella di riferimento.
Uso: PYTHONPATH=test python3 docs/scouting/un-solo-cervello/confronto-pixel.py <dist di riferimento> <dist nuova> [cartella per le immagini diverse]
Due pagine con gli stessi gesti, stessa ora ferma, stesso caso; 360, 390, 768 e 1280 px, chiaro e scuro; ogni schermata a misura normale e lunga 3.000 px (tutto il contenuto).
Unica differenza ammessa: la riga «Nuovo layout (in prova)». Dati inventati. Controprova: un pixel spostato a mano si deve vedere.
Chromium ridipinge a pezzi e i bordi tondi cambiano di 1 tono fra due foto della stessa pagina: --disable-partial-raster lo ferma (27/12: da 2 schermate rumorose su 2 giri a 0).
Se torna del rumore (regola di D, 27/12): PRIMA si confronta il riferimento con sé stesso, RUMORE=<file.json> GIRI=5 e due volte la stessa cartella: i pixel che cambiano da soli finiscono nel file, che da lì non si tocca.
Poi il confronto vero con lo stesso RUMORE: dove il controllo dà zero, zero; nelle schermate rumorose al più 2 toni su 255, e solo su quei pixel. SOLO=<nomi separati da |> e LARGHE=360,390 per guardarne poche."""
import http.server, io, json, os, socketserver, sys, threading
from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright
from comune import ruolo_url, chiudi_rete, attendi_async
from comune_ricalcola import CREA
from comune_finequiz import QUIZ, rispondi, via_avvisi
VECCHIA, NUOVA = sys.argv[1:3]; FOTO = sys.argv[3] if len(sys.argv) > 3 else ''; err = []; tot = rifatte = tollerati = 0
FILE, CONTROLLO = os.environ.get('RUMORE', ''), os.path.realpath(VECCHIA) == os.path.realpath(NUOVA); GIRI = int(os.environ.get('GIRI', 1)) if CONTROLLO else 1; SOLO = [x for x in os.environ.get('SOLO', '').split('|') if x]; LARGHE = [int(x) for x in os.environ.get('LARGHE', '360,390,768,1280').split(',')]
rumore = {} if CONTROLLO or not FILE else {k: {tuple(x) for x in v} for k, v in json.load(open(FILE)).items()}
def toni(a, z):
    """{(x, y): scarto massimo fra i tre colori} dei soli pixel diversi."""
    d = ImageChops.difference(a, z); s = d.getbbox(); r = d.crop(s); w = r.width; return {(s[0] + i % w, s[1] + i // w): max(p) for i, p in enumerate(r.get_flattened_data()) if any(p)}
def servi(d):
    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(s, *a, **k): super().__init__(*a, directory=d, **k)
        def log_message(s, *a): pass
    s = socketserver.ThreadingTCPServer(('127.0.0.1', 0), H); s.daemon_threads = True; threading.Thread(target=s.serve_forever, daemon=True).start(); return 'http://127.0.0.1:%d/' % s.server_address[1]
CASO = "(() => { let s = 7; Math.random = () => (s = (s * 16807) % 2147483647) / 2147483647; })()"
SEME = """async () => { const g = n => ymd(piuGiorni(oggi(), n)); Stato.salva({ ...imp(), modoEsame: 'no' }, true);
  for (const [i, t, d, a, b] of [[1, 'Dentista', 0, '16:00', '17:00'], [2, 'Tirocinio in reparto', 1, '08:00', '13:00'], [3, 'Cena', 3, '20:00', '22:00']]) Stato.salva({ id: 'ev' + i, type: 'evento', updatedAt: 0, titolo: t, inizio: g(d) + 'T' + a, fine: g(d) + 'T' + b, categoria: '' }, true);
  for (const [i, t, d, f] of [[1, 'Comprare il quaderno', 0, false], [2, 'Iscrizione all’esame', -2, false], [3, 'Fatto ieri', -1, true]]) Stato.salva({ id: 'pr' + i, type: 'task', updatedAt: 0, titolo: t, scadenza: g(d), priorita: i - 1, fatto: f }, true);
  for (const [i, n, m] of [[1, 'Biologia cellulare', 'BIO'], [2, 'Economics, a short introduction', 'ECO'], [3, 'Storia moderna', 'STO']]) await Stato.salva({ id: 'l' + i, type: 'libro', updatedAt: 0, nome: n, materia: m, pdf: [{ id: 'drv-' + i, nome: n + '.pdf', pagine: 90 + i }], fonte: 'auto', mappa: null, indice: [{ capitolo: 'Capitolo 1', da: 1, a: 20 }, { capitolo: 'Capitolo 2', da: 21, a: 50 }] });
  for (let i = 1; i < 4; i++) Stato.salva({ id: 'ap' + i, type: 'appunto', updatedAt: 0, titolo: 'Appunto ' + i, testo: '# Titolo\\nUna riga di prova ' + i + '.', materia: 'BIO' }, true);
  await caricaChunk('cartelle.js', () => typeof Cartelle !== 'undefined'); const c = await Cartelle.crea('Primo semestre'); await Cartelle.sposta(['l1', 'l3'], c); await Stato.scritto(); disegna(); }"""
QUIETE = """() => new Promise(ok => { let t = setTimeout(ok, 350); const o = new MutationObserver(() => { clearTimeout(t); t = setTimeout(ok, 350); }); o.observe(document.documentElement, { subtree: true, childList: true, attributes: true, characterData: true }); setTimeout(ok, 6000); }).then(() => document.fonts.ready).then(() => { document.activeElement?.blur(); document.querySelectorAll('.aiuto').forEach(e => e.remove()); })"""
def gesti(g):
    """[nome, gesto]: gli stessi sulle due pagine. Ognuno parte da dove si trova la pagina."""
    vai = lambda s, **ui: lambda: g.evaluate("([s, u]) => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); document.querySelectorAll('.foglio-sfondo').forEach(d => d.remove()); Object.assign(UI, u); vai(s); if ('altroSez' in u) { UI.altroSez = u.altroSez; disegna(); } }", [s, ui])
    b = lambda nome, exact=False: lambda: g.get_by_role('button', name=nome, exact=exact).first.click()
    l = [('oggi', vai('oggi'))] + [('calendario ' + v, vai('cal', vista=v)) for v in ('mese', 'settimana', 'giorno', 'agenda')] + [('studio', vai('studio')), ('progressi', vai('progressi')), ('appunti', vai('appunti')), ('promemoria', vai('task')), ('cerca', vai('cerca')), ('biblioteca', vai('biblioteca')),
        ('cartella', lambda: g.locator('.bc-cart', has_text='Primo semestre').first.click()), ('libro', lambda: g.locator('.bib-apri', has_text='Biologia').first.click()), ('altro', vai('altro', altroSez=''))] + [('altro ' + s, vai('altro', altroSez=s)) for s in ('aspetto', 'studio', 'calendario', 'dati')]
    return l + [('barra e vista iniziale', lambda: (vai('altro', altroSez='aspetto')(), g.locator('[aria-label^="Barra e vista iniziale"]').click(), g.locator('dialog[open]').first.wait_for(), g.evaluate("() => document.querySelector('[data-layout].riga')?.remove()"))),
        ('evento nuovo', lambda: (vai('oggi')(), g.evaluate('() => { apriEvento(); }'), g.locator('dialog[open]').first.wait_for())), ('studia ora', lambda: (vai('oggi')(), g.evaluate('() => { apriStudiaOra(); }'), g.locator('dialog[open]').first.wait_for())),
        ('wind', lambda: (vai('oggi')(), g.evaluate("() => caricaChunk('mascotte.js', () => typeof Mascotte !== 'undefined').then(() => { Mascotte.apri(); })"), g.locator('.masc-corpo').wait_for())),
        ('wind, chat lunga', lambda: g.evaluate("""async () => { for (let i = 0; i < 9; i++) { const c = document.querySelector('.masc-corpo input'); c.value = 'Come funziona il ripasso? ' + i; c.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true })); const n = 2 * (i + 1); while (document.querySelectorAll('.masc-chat .masc-msg').length < n) await new Promise(r => setTimeout(r, 20)); } }""")),
        ('quiz', lambda: (vai('studio')(), g.evaluate(QUIZ, [4, 'neuro', False]), g.wait_for_selector('.qz-domanda'))), ('fine del quiz', lambda: (rispondi(g, sbaglia=(1,)), g.wait_for_selector('.qz-livelli', state='attached'), via_avvisi(g)))]
def uguali(a, z):
    a, z = (Image.open(io.BytesIO(x)).convert('RGB') for x in (a, z)); return (None if a.size == z.size and not ImageChops.difference(a, z).getbbox() else (a.size, z.size, ImageChops.difference(a, z.resize(a.size)).getbbox())), a, z
with sync_playwright() as p:
    br = p.chromium.launch(args=['--font-render-hinting=none', '--disable-lcd-text', '--disable-partial-raster', *os.environ.get('OPZIONI', '').split()]); basi = [servi(VECCHIA), servi(NUOVA)]
    for giro, w, hh in [(n, *x) for n in range(GIRI) for x in ((360, 780), (390, 844), (768, 1024), (1280, 800)) if x[0] in LARGHE]:
        for tema in ('chiaro', 'scuro'):
            pg = []
            for base in basi:
                c = br.new_context(bypass_csp=True, viewport={'width': w, 'height': hh}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(c, forza=True); c.add_init_script(CASO); g = c.new_page(); g.set_default_timeout(15000); g.on('pageerror', lambda e: err.append('pageerror ' + str(e)))
                g.clock.set_fixed_time('2027-01-13T09:20:00+01:00'); g.goto(ruolo_url(base + 'index.html', 'owner')); g.wait_for_selector('.tabbar'); attendi_async(g, "async () => { const B = await Banca.carica(3); return Object.keys(B.schede).some(k => k[0] === 'C' && trovaScheda(k)); }", timeout=15000)
                g.evaluate(CREA, ['BIO', 'Biologia', 10, 16, {'gradino': 1}, 'ai-r1']); g.evaluate(SEME); g.evaluate("t => { Stato.salva({ ...imp(), tema: t }); applicaTema(); }", tema); pg.append(g)
            for (nome, fa), (_, fb) in zip(gesti(pg[0]), gesti(pg[1])):
                male = []
                if SOLO and nome not in SOLO: continue
                try: fa(); fb()
                except Exception as e: err.append('%d %s %s: gesto non riuscito, %s' % (w, tema, nome, str(e)[:200])); print(' FAIL ' + err[-1]); continue
                for h in (hh, 3000):
                    for g in pg: g.set_viewport_size({'width': w, 'height': h}); g.evaluate(QUIETE)
                    d, a, z = uguali(*[g.screenshot(caret='hide', animations='disabled') for g in pg]); tot += 1; n = 0
                    while d and n < 6:   # Chromium ridipinge a pezzi: i bordi sfumati cambiano di pochi toni anche fra due foto della stessa pagina. Si ridisegna tutto e si rifà
                        n += 1; rifatte += n == 1
                        for g in pg: g.evaluate("() => new Promise(r => { const s = document.documentElement.style; s.visibility = 'hidden'; requestAnimationFrame(() => requestAnimationFrame(() => { s.visibility = ''; requestAnimationFrame(() => requestAnimationFrame(() => r())); })); })")
                        d, a, z = uguali(*[g.screenshot(caret='hide', animations='disabled') for g in pg])
                    if d and a.size == z.size:
                        t = toni(a, z); k = '%d %s %s %d' % (w, tema, nome, h)
                        if CONTROLLO: rumore.setdefault(k, set()).update(t); print('  rumore %s: %d pixel, al più %d toni' % (k, len(t), max(t.values())), flush=True)
                        elif max(t.values()) <= 2 and set(t) <= rumore.get(k, set()): tollerati += 1; print('  rumore già visto nel controllo, %s: %d pixel' % (k, len(t))); d = None
                        else: d += (len(t), 'al più %d toni' % max(t.values()), 'fuori dal controllo: %d' % len(set(t) - rumore.get(k, set())))
                    if d: male.append((h, d)); FOTO and (os.makedirs(FOTO, exist_ok=True), a.save('%s/%d-%s-%s-%d-a.png' % (FOTO, w, tema, nome, h)), z.save('%s/%d-%s-%s-%d-z.png' % (FOTO, w, tema, nome, h)))
                for g in pg: g.set_viewport_size({'width': w, 'height': hh})
                if male: err.append('%d %s %s: %s' % (w, tema, nome, male)); print(' FAIL ' + err[-1], flush=True)
            if w == LARGHE[0] and tema == 'chiaro' and not giro:
                pg[1].evaluate("() => { const e = document.createElement('i'); e.style.cssText = 'position:fixed;left:9px;top:9px;width:1px;height:1px;background:#f00;z-index:99999'; (document.querySelector('dialog[open]') || document.body).append(e); }"); d = uguali(*[g.screenshot(caret='hide', animations='disabled') for g in pg])[0]
                print('  controprova: un pixel in più si vede: %s' % (d,)); d or err.append('controprova')
            print('  fatto %d %s: %d confronti in tutto, %d diversi, %d rifatti' % (w, tema, tot, len(err), rifatte), flush=True); [g.context.close() for g in pg]
    br.close()
if CONTROLLO and FILE: json.dump({k: sorted(v) for k, v in rumore.items()}, open(FILE, 'w')); print('controllo: %d confronti, rumore in %d schermate, scritto in %s' % (tot, len(rumore), FILE)); sys.exit(0)
print('TUTTO OK: %d confronti, 0 pixel diversi (%d rifatti dopo un ridisegno, %d col rumore del controllo)' % (tot, rifatte, tollerati) if not err else 'DIVERSI: %d su %d' % (len(err), tot)); sys.exit(1 if err else 0)
