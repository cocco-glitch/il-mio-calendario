"""15/12/2026, intervento 8 dell'allineamento di «A lezione con Wind» L1 (confermato dall'utente): nella chat di Wind
dell'artefatto la risposta compare mentre arriva, come nella lezione (onText del `sample` del visore), non tutta alla fine.
La chat chiede JSON {"risposta": …, "azioni": […]}: durante l'arrivo si mostra solo il campo «risposta», senza graffe né
virgolette; «Thinking...» non si mostra. Chromium 360 px su dist-artefatto/, `sample` finto che si ferma a metà risposta.
"""
import json, os, subprocess
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
subprocess.run(['git', 'checkout', '-q', 'studio/pacchetti'], cwd=RAD, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# il finto `sample` manda «Thinking...», poi metà del JSON, e risponde solo quando il test chiama __via()
RISP = '{"risposta": "La mitosi divide una cellula in due \\"figlie\\" uguali.\\nPoi riparte il ciclo.", "azioni": []}'
SAMPLE = """window.__mascotteAuto = true; window.__stream = null; window.__via = null;
window.claude = { use: async c => c !== 'sample' ? null : async (turni, o) => {
  const t = window.__risp; window.__stream = typeof o.onText === 'function';
  if (o.onText) { o.onText({ text: 'Thinking...', delta: '' }); await new Promise(r => setTimeout(r, 50));
    o.onText({ text: t.slice(0, 62), delta: t.slice(0, 62) }); }
  await new Promise(r => { window.__via = r; });
  return { text: t, modelTierApplied: o.modelTier, modelApplied: null }; } };"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 740}, bypass_csp=True, service_workers='block')
    ctx.add_init_script("window.__risp = " + json.dumps(RISP) + ";" + SAMPLE)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(ruolo_url(base + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.wait_for_selector('body > .masc-tasto', timeout=10000)
    pg.locator('body > .masc-tasto').click(); pg.wait_for_selector('.masc-chat', timeout=5000)
    pg.get_by_label('Messaggio per la mascotte').fill('Spiegami la mitosi'); pg.get_by_label('Invia', exact=True).click()
    pg.wait_for_function("() => !!window.__via", timeout=15000)
    ok(pg.evaluate("window.__stream") is True, 'la chat passa onText al sample del visore')
    ult = "(() => { const m = document.querySelectorAll('.masc-msg.lei'); return m[m.length - 1].textContent; })()"
    pg.wait_for_function("() => { const m = document.querySelectorAll('.masc-msg.lei'); return m[m.length - 1].textContent !== '…'; }", timeout=5000)
    meta = pg.evaluate(ult)
    ok(meta.startswith('La mitosi divide una cellula'), 'testo in arrivo mostrato prima della fine (%r)' % meta)
    ok('{' not in meta and 'risposta' not in meta and 'Thinking' not in meta, 'in arrivo: solo il campo «risposta», senza JSON né «Thinking...» (%r)' % meta)
    ok('uguali' not in meta, 'in arrivo: la risposta non è ancora intera (%r)' % meta)
    pg.evaluate("window.__via()")
    pg.wait_for_function("() => { const m = document.querySelectorAll('.masc-msg.lei'); return /riparte il ciclo/.test(m[m.length - 1].textContent); }", timeout=5000)
    fin = pg.evaluate(ult)
    ok(fin == 'La mitosi divide una cellula in due "figlie" uguali.\nPoi riparte il ciclo.', 'risposta finale intera, virgolette e a capo leggibili (%r)' % fin)
    ok(pg.evaluate("document.documentElement.scrollWidth <= 360"), '360 px senza scorrimento laterale')
    ok(not perr, 'nessun errore di pagina (%s)' % perr[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'mascotte_arrivo: %d errori' % len(err))
raise SystemExit(1 if err else 0)
