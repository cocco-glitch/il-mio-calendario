"""07/12 (misura della riparazione con Gemini + Groq): quando la scrittura andava su Groq gpt-oss-120b, il revisore cieco (che deve
evitare il modello che ha scritto) scendeva a gpt-oss-20b, che dava esiti incompleti e senza applicazione_verificata → 0 pronte.
Ora, con 2+ fornitori con chiave, il revisore non scende al 20b: se il 120b ha scritto, rivede un altro fornitore (era Cohere, ritirato il 13/12: qui Gemini).
Con la sola Groq resta il 20b (decisione dell'utente 07/12: chi ha una chiave sola ha comunque i quiz).
09/12 (collaudo della coda con AI vera, 3 giri): in scrittura il 20b ha dato 0 pronte su 80 richieste; con 2+ fornitori nemmeno
la scrittura scende al 20b. Con la sola Groq la scrittura conserva il ripiego sul 20b.
Servizi simulati: fetch finto, chiavi Groq + Gemini."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

PREPARA = """
window.prepara = (chiavi, rifiuta) => {
  Object.keys(localStorage).filter(k => /^imc-(ai-keys|groq-chiave|gemini-chiave|cohere|modelli-)/.test(k)).forEach(k => localStorage.removeItem(k));
  IA.azzera(); for (const [p, k] of Object.entries(chiavi)) IA.impostaChiave(p, k); window.LOG = [];
  window.fetch = async (u, o) => { u = String(u); const chi = u.includes('groq') ? 'groq' : 'gemini';
    if (u.endsWith('/models')) return new Response(JSON.stringify({ data: ({ groq: ['openai/gpt-oss-120b', 'openai/gpt-oss-20b'], gemini: ['gemini-3.8-flash'] })[chi].map(id => ({ id })) }));
    const c = JSON.parse(o.body); LOG.push(c.model);
    if (rifiuta && rifiuta(c.model)) return new Response(JSON.stringify({ error: { message: 'rate' } }), { status: 429, headers: { 'retry-after': '30' } });
    return new Response(JSON.stringify({ choices: [{ message: { content: JSON.stringify({ ok: c.model }) } }], usage: { prompt_tokens: 10, completion_tokens: 2 } }), { status: 200 });
  };
};
window.chiedi = async (ruolo, o) => { try { const r = await IA.chiedi([{ role: 'user', content: 'json' }], ruolo, o || {}); return r.j.ok; } catch (e) { return 'ERR ' + e.message; } };
"""
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_context(service_workers='block').new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar'); pg.evaluate(PREPARA)
    E = lambda js: pg.evaluate(js)
    G, C = "'gsk_' + 'x'.repeat(48)", "'AIza' + 'x'.repeat(35)"
    r = E("async () => { prepara({ groq: %s, gemini: %s }); const a = await chiedi('revisiona', { evita: 'openai/gpt-oss-120b' }); return { a, log: LOG }; }" % (G, C))
    ok(r['a'] == 'gemini-3.8-flash' and 'openai/gpt-oss-20b' not in r['log'], 'il 120b ha scritto: rivede Gemini, mai il 20b (%s)' % r)
    # deterministico (la rotazione può mettere Gemini per primo): Gemini in pausa → la catena si esaurisce senza mai chiamare il 20b
    r = E("async () => { prepara({ groq: %s, gemini: %s }, m => m.startsWith('gemini')); const a = await chiedi('revisiona', { evita: 'openai/gpt-oss-120b' }); return { a, log: LOG }; }" % (G, C))
    ok(r['a'].startswith('ERR') and 'openai/gpt-oss-20b' not in r['log'], 'con 2 fornitori il 20b non rivede mai, nemmeno se l\'altro è in pausa (%s)' % r)
    r = E("async () => { prepara({ groq: %s }); const a = await chiedi('revisiona', { evita: 'openai/gpt-oss-120b' }); return { a, log: LOG }; }" % G)
    ok(r['a'] == 'openai/gpt-oss-20b', 'sola Groq e 120b escluso: rivede il 20b come prima, i quiz non si fermano (%s)' % r)
    r = E("async () => { prepara({ groq: %s }); const a = await chiedi('revisiona'); return { a, log: LOG }; }" % G)
    ok(r['a'] == 'openai/gpt-oss-120b', 'revisore Groq normale: il 120b (%s)' % r)
    r = E("async () => { prepara({ groq: %s }, m => m.includes('120b')); const a = await chiedi('genera'); return { a, log: LOG }; }" % G)
    ok(r['a'] == 'openai/gpt-oss-20b', 'sola Groq: la scrittura conserva il ripiego sul 20b quando il 120b è in pausa (%s)' % r)
    r = E("async () => { prepara({ groq: %s, gemini: %s }, m => m.includes('120b')); const a = await chiedi('genera'); return { a, log: LOG }; }" % (G, C))
    ok(r['a'] == 'gemini-3.8-flash' and 'openai/gpt-oss-20b' not in r['log'], 'Groq + Gemini, 120b in pausa: scrive Gemini, mai il 20b (%s)' % r)
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
raise SystemExit(1 if err else 0)
