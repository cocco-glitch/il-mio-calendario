# Test 10/12 (giri v6e/v6f, economia e biologia 4-8 pronte su 36): Groq (8000 token/min) veniva saltato per la finestra TPM piena
# e l'altro revisore, Gemini, rispondeva 503 «high demand» o 429 del giorno: il router non aspettava i pochi secondi della finestra
# di Groq perché l'ultimo errore non era un 429, e il lotto si rimandava di minuti, di nuovo, fino a fine quota.
# Atteso: con `attendi`, se un fornitore saltato torna libero entro l'attesa, si aspetta e si riprova anche dopo un 503 o un 429 del giorno
# degli altri. Senza `attendi` (interfaccia) l'errore resta immediato.
from playwright.sync_api import sync_playwright
from comune import servi
srv, _ = servi()
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

PREPARA = """
window.prepara = (gem) => {
  Object.keys(localStorage).filter(k => /^imc-(ai-|groq-chiave|gemini-chiave|modelli-)/.test(k)).forEach(k => localStorage.removeItem(k));
  IA.impostaChiave('groq', 'gsk_prova'); IA.impostaChiave('gemini', 'AIzaProva'); IA.azzera(); window.LOG = [];
  window.fetch = async (u, o) => { u = String(u);
    if (u.endsWith('/models')) return new Response(JSON.stringify({ data: (u.includes('groq') ? ['openai/gpt-oss-120b'] : ['gemini-3.6-flash']).map(id => ({ id })) }));
    const c = JSON.parse(o.body); LOG.push(c.model);
    if (!u.includes('groq')) return gem === '503' ? new Response(JSON.stringify([{ error: { code: 503, message: 'This model is currently experiencing high demand.', status: 'UNAVAILABLE' } }]), { status: 503 })
      : new Response(JSON.stringify([{ error: { code: 429, details: [{ '@type': 'type.googleapis.com/google.rpc.RetryInfo', retryDelay: '30000s' }] } }]), { status: 429 });
    return new Response(JSON.stringify({ choices: [{ message: { content: 'groq ' + LOG.length } }] }), { status: 200,
      headers: { 'x-ratelimit-limit-tokens': '8000', 'x-ratelimit-remaining-tokens': '100', 'x-ratelimit-reset-tokens': '2s' } });
  };
};
window.prova = async (o) => { const t = Date.now(), lungo = 'parola '.repeat(6000);
  try { const r = await IA.testo([{ role: 'user', content: lungo }], 'revisiona', o); return [r.testo, Date.now() - t, LOG]; }
  catch (e) { return ['ERR ' + e.message.slice(0, 120), Date.now() - t, LOG]; } };
0;
"""

with sync_playwright() as p:
    pg = p.chromium.launch().new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.evaluate(PREPARA)
    E = lambda js: pg.evaluate(js)
    for gem in ('503', '429'):
        # 1ª chiamata: risponde Groq e la sua finestra TPM resta piena per 2 s; 2ª chiamata lunga con `attendi`
        r = E("async () => { prepara('%s'); await IA.testo([{ role: 'user', content: 'ciao' }], 'revisiona'); return await prova({ attendi: 15000 }); }" % gem)
        ok(r[0].startswith('groq') and r[1] < 12000, 'Gemini %s, Groq con finestra TPM di 2 s → si aspetta e risponde Groq %s' % (gem, r[:2]))
    r = E("async () => { prepara('503'); await IA.testo([{ role: 'user', content: 'ciao' }], 'revisiona'); return await prova(); }")
    ok(r[0].startswith('ERR') and r[1] < 1500, 'senza attendi: errore immediato come prima %s' % r[:2])
    pg.close()

print('\nTUTTO OK' if not err else '\nrouter_attesa_sovraccarico: %d FALLITI' % len(err))
raise SystemExit(1 if err else 0)
