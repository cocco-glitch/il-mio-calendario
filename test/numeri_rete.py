"""24/12/2026 (condizione di B sullo spostamento di `Numeri` in studio-verifica.js): i controlli su numeri e unità sono una sicurezza. Se il loro file non
arriva (rete caduta, o una pagina HTML al suo posto) niente passa per controllato. Build vera di sito e artefatto; simulati: `sample`, Drive, la rete del file.
- A una lezione già scritta si apre lo stesso (artefatto e sito): leggere non usa quei controlli;
- B spiegazione nuova: nessuna richiesta a Claude, niente di salvato, la causa e «Prova di nuovo»; tornato il file, il numero inventato si vede e si riscrive;
- C «Chiedi a Wind»: idem, e tornato il file risponde con la pagina;
- D risposta sbagliata: nessuna rispiegazione senza il file, con «Prova di nuovo». Uso: python3 test/numeri_rete.py"""
import os, re, subprocess
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, MASCOTTE_SPENTA
RAD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
src = open(os.path.join(RAD, 'test', 'chiedi_lezione.py'), encoding='utf8').read(); ns = {}
exec(re.search(r'^P = \[.*?(?=^FOTO = )', src, re.S | re.M).group(0), ns)
SAMPLE = """window.__rs = []; window.__sp = []; window.__ch = []; window.__ris = []; window.claude = { use: async c => c !== 'sample' ? null : async (turni, o) => { const p = turni.map(t => typeof t.content === 'string' ? t.content : JSON.stringify(t.content)).join('\\n'), r = text => ({ text, modelTierApplied: o.modelTier, modelApplied: null });
  if (p.includes('ti fa una domanda')) { window.__ch.push(p); return r(JSON.stringify(window.__ris.shift())); }
  if (p.includes('ha sbagliato')) { window.__rs.push(p); return r('La Dieta stava a Lubecca [p. 1].'); }
  if (p.includes('Spiega il concetto')) { window.__sp.push(p); return r(p.includes('La versione di prima aveva') ? 'La cocca portava circa cento tonnellate [p. 3].' : 'La cocca portava 950 tonnellate [p. 3].'); } return r('{}'); } };"""
# una lezione con la prima spiegazione scritta e la seconda da scrivere; nel sito è tutta scritta (lì non si genera)
PREP = ns['PREP'].replace("pagine: [1, 2], titolo", "pagine: [1, 3], titolo").replace("perche: true }] }];", "perche: true }] }, { concetto: 'La cocca', pagine: [3], livello: 'media', testo: IN_ARTEFATTO ? '' : 'Portava cento tonnellate [p. 3].', domande: [] }];").replace("[1, 2]", "[1, 3]")
assert PREP.count('[1, 3]') == 2 and 'La cocca' in PREP
SCRITTE = "() => Stato.prendi(window.__id).schermate.map(s => s.testo)"
with sync_playwright() as p:
    br = p.chromium.launch()
    def apri(base, guasto):
        ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); ctx.add_init_script(SAMPLE); ctx.add_init_script(MASCOTTE_SPENTA)
        rete = {'giu': True, 'n': 0}
        def file(r):
            if not rete['giu']: return r.continue_()
            rete['n'] += 1
            return r.abort() if guasto == 'rete' else r.fulfill(status=200, body='<!doctype html><p>Accedi al Wi-Fi</p>', content_type='text/html')
        ctx.route('**/studio-verifica.js*', file); pg = ctx.new_page(); pg.perr = []; pg.on('pageerror', lambda e: pg.perr.append(str(e)))
        pg.goto(ruolo_url(base + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); pg.evaluate(PREP, ns['P']); return ctx, pg, rete
    srv, base = servi(os.path.join(RAD, 'dist-artefatto'))
    for guasto in ('rete', 'html'):
        ctx, pg, rete = apri(base, guasto); pg.locator('.lz-testo', has_text='SPIEGAZIONE').wait_for(timeout=15000)
        ok(pg.evaluate("() => typeof Numeri") == 'undefined', 'A %s: la lezione già scritta si apre senza il file dei controlli' % guasto)
        pg.get_by_role('button', name='A Bruges').click(); pg.wait_for_function("() => /non è riuscito|connessione|modulo non valido/.test(document.querySelector('.lz-lato').innerText)", timeout=15000)
        ok(pg.evaluate('() => __rs.length') == 0 and not pg.evaluate("() => Stato.prendi(window.__id).schermate[0].domande.some(d => d.ripara)"), 'D %s: risposta sbagliata, nessuna rispiegazione senza controlli (%s)' % (guasto, pg.locator('.lz-lato').inner_text()[-160:].replace('\n', ' ')))
        pg.locator('.lz-nav .btn:not(.neutro)').click(); pg.locator('.lz-testo button', has_text='Prova di nuovo').wait_for(timeout=15000)
        t = pg.locator('.lz-testo').inner_text(); ok('non è riuscito a scrivere' in t and pg.evaluate('() => __sp.length') == 0 and pg.evaluate(SCRITTE)[1] == '' and rete['n'] > 0, 'B %s: nessuna richiesta, niente salvato, la causa a schermo (%s)' % (guasto, t[:110].replace('\n', ' ')))
        ris = {'esito': 'libro', 'prove': [{'p': '2', 'frase': 'Una cocca di buone dimensioni trasportava circa cento tonnellate di merci'}], 'risposta': 'Circa cento tonnellate [p. 2].'}
        no = pg.evaluate("async a => { try { await (%s)(a); return 'risposta'; } catch (e) { return e.message; } }" % ns['CHIEDI'], ['quante tonnellate portava una cocca?', [ris]])
        ok(no != 'risposta' and pg.evaluate('() => __ch.length') == 0, 'C %s: «Chiedi a Wind» non chiede e non risponde (%s)' % (guasto, no))
        rete['giu'] = False; pg.locator('.lz-testo button', has_text='Prova di nuovo').click(); pg.locator('.lz-testo', has_text='cento tonnellate').wait_for(timeout=15000)
        ok(pg.evaluate('() => __sp.length') == 2 and '950' not in pg.evaluate(SCRITTE)[1], 'B %s: tornato il file, «950 tonnellate» si riscrive (%s)' % (guasto, pg.evaluate(SCRITTE)[1]))
        x = pg.evaluate(ns['CHIEDI'], ['quante tonnellate portava una cocca?', [ris]]); ok(x['r']['esito'] == 'libro' and x['r']['testo'].startswith('Circa cento tonnellate [p.'), 'C %s: tornato il file, risponde (%s)' % (guasto, x['r'])); e = [x for x in pg.perr if guasto == 'rete' or "Unexpected token '<'" not in x]; ok(not e, '%s: 0 errori di pagina, a parte la pagina HTML finta %s' % (guasto, e[:2])); ctx.close()
    srv.shutdown(); srv, base = servi(os.path.join(RAD, 'dist'))
    ctx, pg, rete = apri(base, 'rete'); pg.locator('.lz-testo', has_text='SPIEGAZIONE').wait_for(timeout=15000); ok(not pg.evaluate('() => IN_ARTEFATTO') and pg.evaluate("() => typeof Numeri") == 'undefined', 'A sito: la lezione già scritta si apre')
    ok(not pg.perr, 'sito: 0 errori di pagina %s' % pg.perr[:2]); ctx.close(); br.close(); srv.shutdown()
print('TUTTO OK' if not err else '%d ERRORI' % len(err)); raise SystemExit(bool(err))
