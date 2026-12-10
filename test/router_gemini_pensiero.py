# Test 10/12: i modelli Gemini che ragionano (flash non-lite, pro, hydrogen) contano il ragionamento interno dentro max_tokens.
# Collaudo v6d (sonda vera, gemini-3.6-flash, max_tokens 1000): ~957 token di ragionamento, 39 di risposta, finish «length» → JSON troncato,
# «Esito incerto: risposta malformata» a ogni lotto. Con 4000 token: JSON intero. Il limite gratuito di Gemini è in richieste, non in token.
# Atteso: con maxOut chiesto, ai Gemini che ragionano va maxOut + margine; flash-lite e gli altri fornitori ricevono maxOut com'è.
from playwright.sync_api import sync_playwright
from comune import servi
srv, _ = servi()
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

PREPARA = """
window.prova = async (modelli, ruolo) => {
  Object.keys(localStorage).filter(k => /^imc-(ai-|groq-chiave|gemini-chiave|modelli-)/.test(k)).forEach(k => localStorage.removeItem(k));
  IA.impostaChiave('gemini', 'AIzaProva'); IA.azzera(); const corpi = {};
  window.fetch = async (u, o) => { u = String(u);
    if (u.endsWith('/models')) return new Response(JSON.stringify({ data: modelli.map(id => ({ id })) }));
    const c = JSON.parse(o.body); corpi[c.model] = c.max_tokens;
    return new Response(JSON.stringify({ choices: [{ message: { content: '{"ok":true}' } }] }), { status: 200 });
  };
  await IA.chiedi([{ role: 'user', content: 'controlla' }], ruolo, { maxOut: 1000 });
  return corpi;
};
0;
"""

with sync_playwright() as p:
    pg = p.chromium.launch().new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.evaluate(PREPARA)
    for m in ('gemini-3.6-flash', 'gemini-4-hydrogen'):
        r = pg.evaluate("([m]) => prova([m], 'revisiona')", [m])
        ok(r.get(m, 0) >= 4000, '%s (ragiona): max_tokens con margine per il ragionamento %s' % (m, r))
    r = pg.evaluate("() => prova(['gemini-3.1-flash-lite'], 'genera')")
    ok(r.get('gemini-3.1-flash-lite') == 1000, 'flash-lite: max_tokens invariato %s' % r)
    pg.close()

print('\nTUTTO OK' if not err else '\nrouter_gemini_pensiero: %d FALLITI' % len(err))
raise SystemExit(1 if err else 0)
