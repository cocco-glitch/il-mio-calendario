# Test 10/12 (giro v6e economia): Groq e Gemini fermi per la quota, xkiro giù (fetch rifiutato) → l'unità finiva «in pausa» con
# «L'AI non è raggiungibile da questo browser (blocco CORS o chiave rifiutata)»: l'unico fornitore provato era xkiro, gli altri erano solo in attesa.
# Atteso: se un fornitore con chiave è soltanto in pausa per i limiti, l'errore è transitorio con l'ora di ripresa (la coda rimanda), non un blocco.
# Controllo: con il solo fornitore giù (nessun altro) il blocco resta un blocco.
# 12/12: xkiro ritirato; il fornitore giù (fetch rifiutato come col CORS) si simula su Requesty, stesso posto nella catena «revisiona»; 13/12 Requesty ritirato: su Cohere;
# 13/12 notte Cohere ritirato: il fornitore giù è Groq (primo della catena «revisiona»), l'altro con chiave resta Gemini in pausa per la quota.
from playwright.sync_api import sync_playwright
from comune import servi
srv, _ = servi()
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

PREPARA = """
window.prova = async (conGemini) => {
  Object.keys(localStorage).filter(k => /^imc-(ai-|groq-chiave|gemini-chiave|xkiro-chiave|modelli-)/.test(k)).forEach(k => localStorage.removeItem(k));
  if (conGemini) IA.impostaChiave('gemini', 'AIzaProva'); IA.impostaChiave('groq', 'gsk_' + 'x'.repeat(48)); IA.azzera();
  window.fetch = async (u, o) => { u = String(u);
    if (u.endsWith('/models')) return new Response(JSON.stringify({ data: (u.includes('groq') ? [{ id: 'openai/gpt-oss-120b' }] : [{ id: 'gemini-3.6-flash' }]) }));
    if (u.includes('groq')) throw new TypeError('Failed to fetch');
    return new Response(JSON.stringify([{ error: { code: 429, details: [{ '@type': 'type.googleapis.com/google.rpc.RetryInfo', retryDelay: '900s' } ] } }]), { status: 429 });
  };
  const esiti = [], d0 = Date.now.bind(Date); let sposta = 0; Date.now = () => d0() + sposta;
  // come nel giro vero: 1ª chiamata (Gemini 429, Groq fallisce la 1ª volta → fornitore in pausa 30 s, modello 60 s); dopo 61 s la 2ª trova Gemini in pausa e Groq fallisce di nuovo
  for (let k = 0; k < 2; k++) { if (k) sposta += 61e3;
    try { await IA.testo([{ role: 'user', content: 'controlla' }], 'revisiona'); esiti.push('ok'); }
    catch (e) { esiti.push({ m: String(e.message).slice(0, 140), transitorio: !!e.transitorio, blocco: !!e.bloccoRete, riprova: !!e.riprovaIl }); } }
  Date.now = d0; return esiti;
};
0;
"""

with sync_playwright() as p:
    pg = p.chromium.launch().new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.evaluate(PREPARA)
    r = pg.evaluate("() => prova(true)")
    ok(all(isinstance(x, dict) and not x['blocco'] and x['transitorio'] for x in r), 'Gemini in pausa per la quota + Groq giù → transitorio, mai blocco %s' % r)
    ok(any(isinstance(x, dict) and x['riprova'] for x in r), "l'errore porta l'ora di ripresa della quota %s" % r)
    pg.close(); pg = p.chromium.launch().new_page(); pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.evaluate(PREPARA)
    r = pg.evaluate("() => prova(false)")
    ok(isinstance(r[-1], dict) and r[-1]['blocco'], 'solo Groq, giù più volte di fila → resta un blocco %s' % r[-1])
    pg.close()

print('\nTUTTO OK' if not err else '\nrouter_blocco_e_quota: %d FALLITI' % len(err))
raise SystemExit(1 if err else 0)
