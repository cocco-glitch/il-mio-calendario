"""R1 (23/12/2026, sessione E): nella lezione un rimando scritto in un'altra forma non fa sparire testo né spende una seconda chiamata.
- A «[pag. 1]» e «(p. 1)»: una sola chiamata, la frase resta e il rimando diventa la linguetta «p. 1» di sempre.
- B «[S1 p. 1]» (fonte che l'app non conosce ancora): una sola chiamata, la frase resta, nessuna linguetta: mai letta come pagina 1 del libro.
- C un numero inventato accanto a [p. 1]: due chiamate e il numero non arriva allo studente (il controllo non si è allentato).
- E «(p. 9871)», pagina che Wind non ha visto: come «[p. 9871]», resta «p. 9871?», tratteggiata e non toccabile (scelta di lezione_schermate.py).
- D 360 px senza scorrimento orizzontale, 0 errori di pagina.
Servizi simulati: window.claude (sample, tts) da test/lezione_rispiega_voce.py. Chromium 360×780, build artefatto."""
import json, os, re, subprocess, sys
RAD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, os.path.join(RAD, 'test'))
from playwright.sync_api import sync_playwright
from comune import servi, MASCOTTE_SPENTA
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
src = open(os.path.join(RAD, 'test', 'lezione_rispiega_voce.py')).read()
ns = {'json': json}; exec(re.search(r"^BIO = .*?(?=^aspetta = )", src, re.S | re.M).group(0), ns)
SPIA = """(() => { const u = window.claude.use; window.__n = 0; window.claude.use = async c => { const f = await u(c); return c !== 'sample' ? f
  : async (t, o) => { const p = t.map(x => typeof x.content === 'string' ? x.content : JSON.stringify(x.content)).join('\\n');
    if (p.includes('Spiega il concetto') && p.includes('«potenziale di membrana»')) { window.__n++; return { text: window.__testo, modelTierApplied: o.modelTier, modelApplied: null }; }
    return f(t, o); }; }; })()"""
FRASE = 'Il potenziale a riposo nasce dai gradienti degli ioni'
ALTRO = '\n\nLo mantengono i gradienti degli ioni [p. 1].'   # senza un altro paragrafo l'app non toglie mai l'unica frase rimasta
CASI = [('A', '[pag. 1]', FRASE + ' [pag. 1].' + ALTRO, 1, True), ('A', '(p. 1)', FRASE + ' (p. 1).' + ALTRO, 1, True), ('B', '[S1 p. 1]', FRASE + ' [S1 p. 1].' + ALTRO, 1, False),
        ('C', 'numero inventato', FRASE + ' [p. 1]. In ogni cellula ci sono 987 canali [p. 1].', 2, True)]
CASI += [('E', 'pagina mai vista', FRASE + ' (p. 9871).' + ALTRO, 1, True)]
with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    for s in (ns['SAMPLE'], ns['TTS'], SPIA, MASCOTTE_SPENTA): ctx.add_init_script(s)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    for i, (k, nome, testo, chiamate, linguetta) in enumerate(CASI):
        pg.evaluate("t => { document.querySelectorAll('dialog').forEach(x => x.remove()); window.__n = 0; window.__testo = t; }", testo)
        pg.evaluate(ns['LIBRO'], [f'lz-rim{i}', f'Fisiologia {i}', 'Fisiologia', ns['BIO']])
        pg.evaluate("i => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined').then(() => Lezione.apri('lz-rim' + i, [1, 2, 3], { titolo: 'Rimandi ' + i, concetti: ['potenziale di membrana', 'pompa sodio potassio'] }))", i)
        salvato = "i => [...Stato.rec.values()].find(r => r.type === 'lezione' && r.titolo === 'Rimandi ' + i)?.schermate?.[0]?.testo || ''"
        pg.wait_for_function("i => !!(" + salvato + ")(i)", arg=i, timeout=15000); pg.wait_for_selector('.lz-dom .lz-q', timeout=15000)
        r = pg.evaluate("i => ({ n: window.__n, t: (" + salvato + ")(i), v: document.querySelector('.lz-testo').innerText, l: [...document.querySelectorAll('.lz-testo .linguetta')].filter(x => !x.closest('.lz-fig')).map(x => x.textContent.trim()), w: document.documentElement.scrollWidth })", i)
        ok(r['n'] == chiamate, f'{k} {nome}: chiamate {r["n"]}, attese {chiamate}')
        ok(FRASE in r['t'] and FRASE in r['v'] and '987 canali' not in r['t'], f'{k} {nome}: la frase resta sullo schermo e nel record («{r["t"]}»)')
        ok(len(r['l']) == (1 if nome == 'numero inventato' else 1 + linguetta), f'{k} {nome}: linguetta della frase {"sì" if linguetta else "no"} ({r["l"]})')
        ok(r['w'] <= 360, f'D {nome}: nessuno scorrimento orizzontale ({r["w"]} px)')
        if nome == 'pagina mai vista':
            d = pg.evaluate("() => [...document.querySelectorAll('.lz-testo .linguetta.dubbia')].map(x => [x.tagName, x.textContent])")
            ok(d == [['SPAN', 'p. 9871?']], f'E {nome}: si vede che è dubbia e non si tocca ({d})')
        if os.environ.get('IMC_FOTO'): pg.screenshot(path=os.path.join(os.environ['IMC_FOTO'], f'rimandi_{i}.png'))
    ok(not perr, f'D 0 errori di pagina {perr[:2]}')
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else f'{len(err)} FALLITI')
sys.exit(1 if err else 0)
