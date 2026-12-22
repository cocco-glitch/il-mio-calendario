"""23/12/2026, caccia agli errori, difetti minori della zona sicurezza (diario/progetti/caccia-errori-22-12.md). Rete e AI simulate, dati inventati.
- D-6 un quiz HTML che chiede spiegazioni da solo si ferma a 40 per apertura.
- D-8 con la rete lenta un tocco che aspetta un file lo dice dopo 4 s, una volta sola; un precaricamento non dice nulla.
- D-9 la chiave Gemini non finisce mai nell'indirizzo; un 400 «prompt is too long» di Claude non si ripete, quello dello schema sì.
Uso: python3 test/riparo_minori.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url

srv, base = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

with sync_playwright() as pw:
    br = pw.chromium.launch(); ctx = br.new_context(viewport={'width': 390, 'height': 800}, locale='it-IT', service_workers='block'); ctx.route('https://**/*', lambda r: r.abort())
    ctx.clock.install(); pg = ctx.new_page(); pg.goto(ruolo_url(base + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
    pg.evaluate("document.querySelectorAll('.aiuto').forEach(x => x.remove())")
    # D-9
    r = pg.evaluate("""async () => { const vero = window.fetch, viste = []; localStorage.setItem('imc-gemini-chiave', 'AQ.chiave-finta');
      window.fetch = async (u, o) => { viste.push(String(u)); return new Response('{"error":{"message":"API key not valid"}}', { status: 401 }); };
      try { await IA.chiedi([{ role: 'user', content: 'ciao' }], 'veloce'); } catch (e) { /* atteso: chiave rifiutata */ }
      localStorage.removeItem('imc-gemini-chiave'); window.fetch = vero; return { n: viste.filter(u => /generativelanguage/.test(u)).length, chiave: viste.filter(u => /key=/.test(u)).length }; }""")
    ok(r['n'] > 0 and r['chiave'] == 0, 'D-9 chiave Gemini rifiutata: mai nell’indirizzo (%s)' % r)
    CL = """async msg => { localStorage.setItem('imc-claude-chiave', 'sk-ant-prova'); await caricaChunk('ai-claude.js', () => typeof AiClaude !== 'undefined'); let n = 0; const vero = window.fetch;
      window.fetch = async () => { n++; return new Response(JSON.stringify({ type: 'error', error: { type: 'invalid_request_error', message: msg } }), { status: 400 }); };
      try { await IA.chiedi([{ role: 'user', content: 'ciao' }], 'veloce', { schema: { type: 'object', properties: { a: { type: 'string' } } } }); } catch (e) { /* atteso */ }
      window.fetch = vero; localStorage.removeItem('imc-claude-chiave'); return n; }"""
    a, b = pg.evaluate(CL, 'prompt is too long: 210000 tokens'), pg.evaluate(CL, 'output_config.format: unsupported schema')
    ok(a == 1 and b == 2, 'D-9 Claude 400: «troppo lungo» 1 richiesta, schema non accettato 2 (%d, %d)' % (a, b))
    # D-6
    n = pg.evaluate("""async () => { let passate = 0, rifiuti = 0; const vero = window.fetch, t = Date.now; let ora = t(); Date.now = () => ora; localStorage.setItem('imc-groq-chiave', 'gsk_x');
      window.fetch = async () => new Response('{"error":{"message":"finta"}}', { status: 401 });
      const f = document.createElement('iframe'); f.className = 'visore-frame'; document.body.append(f); const w = f.contentWindow; w.addEventListener('message', e => { if (/Troppe spieg/.test(e.data.errore || '')) rifiuti++; else passate++; });
      for (let i = 0; i < 55; i++) { ora += 3000; window.dispatchEvent(new MessageEvent('message', { source: w, data: { imc: 'spiega-chiedi', k: i, l: 'breve', forza: true, d: { q: 'Domanda ' + i, opts: ['a', 'b'], corretta: 'a', scelta: 'b', cit: '', passi: '', titolo: 't' } } })); await new Promise(r => { const c = new MessageChannel(); c.port1.onmessage = r; c.port2.postMessage(0); }); }
      for (let i = 0; i < 200 && passate + rifiuti < 55; i++) await new Promise(r => { const c = new MessageChannel(); c.port1.onmessage = r; c.port2.postMessage(0); });
      Date.now = t; window.fetch = vero; localStorage.removeItem('imc-groq-chiave'); f.remove(); return [passate, rifiuti]; }""")
    ok(n == [40, 15], 'D-6 55 richieste da sole: 40 passano, 15 rifiutate (%s)' % n)
    # D-8: il file resta appeso; l'orologio è finto, quindi niente attese vere
    pg.route('**/finto-*.js*', lambda r: None); AVV = "() => [...document.querySelectorAll('.avviso, .toast, [role=status]')].map(x => x.textContent).join('|').includes('Rete lenta')"
    TOCCO = "si => Object.defineProperty(navigator, 'userActivation', { configurable: true, value: { isActive: si } })"   # Playwright esegue evaluate come se fosse un tocco
    pg.evaluate(TOCCO, False); pg.evaluate("() => { void caricaChunk('finto-a.js', () => false); }"); pg.clock.run_for(6000); ok(not pg.evaluate(AVV), 'D-8 un precaricamento appeso non dice nulla')
    pg.evaluate(TOCCO, True); pg.evaluate("() => { void caricaChunk('finto-b.js', () => false); }"); pg.clock.run_for(3000); prima = pg.evaluate(AVV); pg.clock.run_for(1500); ok(not prima and pg.evaluate(AVV), 'D-8 dopo un tocco lo dice a 4 s, non prima'); br.close()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
