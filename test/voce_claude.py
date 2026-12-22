"""16/12/2026: un solo motore della voce (VoceStudio) per quiz, flashcard e lezione; nell'artefatto è la voce di Claude (tts).
Prima: quiz e flashcard usavano sempre la voce del sistema; la lezione aspettava la voce di Claude 3 s e, se tardava, restava per sempre
sulla voce del sistema (claude.use può metterci decine di secondi la prima volta).
- A artefatto, tts che risponde dopo 4 s: la prima frase può andare alla voce del sistema, quelle dopo vanno alla voce di Claude.
- B lingua e velocità passano alla voce di Claude (lettura inglese: anche la frase dell'app in inglese, 154; velocità scelta).
- C ferma() interrompe anche la voce di Claude; Ascolta.puo() vero nell'artefatto anche senza speechSynthesis.
- D PWA: nessuna voce di Claude, sempre speechSynthesis.
Servizi simulati: window.claude (tts), speechSynthesis. Chromium a 360 px."""
import os, subprocess
from playwright.sync_api import sync_playwright
from comune import servi

QUI = os.path.dirname(os.path.abspath(__file__))
RAD = os.path.join(QUI, '..')
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv1, base1 = servi(os.path.join(RAD, 'dist'))
srv2, base2 = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

FINTI = """(lenta) => { window.__tl = []; window.__sis = []; let rif = [];
  const tts = { speak(x) { const r = Array.isArray(x) ? x : [{ text: x }]; r.forEach(l => __tl.push({ t: l.text, l: l.language || '', r: l.rate || 1 }));
      return new Promise((ok, no) => { rif.push(no); setTimeout(() => { rif = rif.filter(f => f !== no); ok(); }, 50); }); },
    stop() { __tl.push({ stop: 1 }); const r = rif; rif = []; r.forEach(f => f({ code: 'viewer_stopped' })); }, onState() {}, onLine() {} };
  window.claude = { use: c => c === 'tts' ? new Promise(r => setTimeout(() => r(tts), lenta)) : Promise.resolve(null) };
  class U { constructor(t) { this.text = t; } }
  Object.defineProperty(window, 'speechSynthesis', { configurable: true, value: { speaking: false, speak(u) { __sis.push(u.text); setTimeout(() => u.onend && u.onend(), 10); }, cancel() {}, getVoices: () => [] } });
  window.SpeechSynthesisUtterance = U; }"""

with sync_playwright() as p:
    br = p.chromium.launch()
    def apri(base, lenta):
        ctx = br.new_context(viewport={'width': 360, 'height': 780}); pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.add_init_script('(' + FINTI + ')(%d)' % lenta)
        pg.goto(base + 'index.html'); pg.wait_for_function("() => typeof caricaChunk === 'function'")
        pg.evaluate("() => caricaChunk('voce-studio.js', () => typeof VoceStudio !== 'undefined')")
        return pg, errs

    # ---------- artefatto: la voce di Claude arriva dopo 4 s ----------
    pg, errs = apri(base2, 4000)
    pg.evaluate("() => VoceStudio.dici(['Prima frase detta subito.'])")
    pg.wait_for_function("() => __tl.length + __sis.length > 0", timeout=8000)
    pg.evaluate("() => new Promise(r => setTimeout(r, 4500))")   # la voce di Claude arriva dopo 4 s
    pg.evaluate("() => { localStorage.setItem('imc-voce-ritmo', '1.25'); return VoceStudio.dici([{ app: 'Giusto.', en: 'Correct.' }, 'Marginal cost is the cost of one more unit of output.']); }")
    tl = pg.evaluate("() => __tl.filter(x => x.t)")
    ok(any('Marginal cost' in x['t'] for x in tl), 'A dopo l\'attesa la voce è quella di Claude (%s)' % [x['t'][:20] for x in tl])
    ok(not any('Marginal' in s for s in pg.evaluate("() => __sis")), 'A la frase successiva non va più alla voce del sistema')
    righe = {x['t']: x for x in tl}
    ok(righe.get('Correct.', {}).get('l') == 'en' and 'Giusto.' not in righe and righe.get('Marginal cost is the cost of one more unit of output.', {}).get('l') == 'en', 'B lingua: una per lettura, la frase dell\'app in inglese con il contenuto inglese')
    ok(all(x['r'] == 1.25 for x in tl if x['t'] in righe and 'Marginal' in x['t']), 'B velocità scelta passata alla voce di Claude')
    pg.evaluate("() => VoceStudio.dici(['La variazione Δ di x² vale tre.'])")
    ul = pg.evaluate("() => __tl.filter(x => x.t).slice(-1)[0].t")
    ok('delta' in ul and 'x al quadrato' in ul and 'Δ' not in ul, 'B simboli a parole nella lingua della riga (Pronuncia.detto): %s' % ul)
    # 22/12 (pronuncia): dal quiz passano anche pedici e «>», che prima `pulisci` toglieva; se il chunk della pronuncia non arriva si legge com'è scritto
    pg.evaluate("() => VoceStudio.dici(['Se E_K &gt; 0 la velocità è 5 m/s. Il ___ manca.'])"); x = pg.evaluate("() => __tl.filter(x => x.t).slice(-1)[0].t")
    ok(x == 'Se E K maggiore di 0 la velocità è 5 metri al secondo. Il manca.', 'B pedici, «>» e unità dal quiz (%r)' % x)
    p3, e3 = apri(base2, 0); p3.route('**/studio-verifica.js*', lambda r: r.abort())
    p3.evaluate("() => VoceStudio.dici(['La velocità è 5 m/s.'])"); x = p3.evaluate("() => __tl.concat(__sis.map(t => ({ t }))).filter(x => x.t).slice(-1)[0].t")
    ok(x == 'La velocità è 5 m/s.' and not e3, 'B senza il file della pronuncia si legge com\'è scritto (%r, %s)' % (x, e3[:1])); p3.close()
    pg.evaluate("() => { void VoceStudio.dici(['Una spiegazione lunga da interrompere.']); }")
    pg.wait_for_function("() => __tl.some(x => /interrompere/.test(x.t || ''))", timeout=4000)
    pg.evaluate("() => VoceStudio.ferma()")
    ok(pg.evaluate("() => __tl.some(x => x.stop)"), 'C ferma() interrompe la voce di Claude')
    pg.evaluate("() => { Object.defineProperty(window, 'speechSynthesis', { configurable: true, value: undefined }); }")
    ok(pg.evaluate("() => Ascolta.puo()"), 'C nell\'artefatto 🔊 c\'è anche senza la voce del sistema')
    ok(not errs, 'artefatto: nessun errore JS (%s)' % errs[:2])

    # ---------- PWA: sempre la voce del sistema ----------
    pg, errs = apri(base1, 0)
    pg.evaluate("() => VoceStudio.dici(['Il DNA si duplica nella fase S.'])")
    pg.wait_for_function("() => __sis.length > 0", timeout=4000)
    ok(pg.evaluate("() => __tl.length") == 0, 'D PWA: voce del sistema, mai quella di Claude')
    ok(not errs, 'PWA: nessun errore JS (%s)' % errs[:2])
    br.close()
srv1.shutdown(); srv2.shutdown()
print('FALLITI: ' + str(len(err)) if err else 'TUTTO OK'); import sys; sys.exit(1 if err else 0)
