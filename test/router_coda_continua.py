# Intervento 1 «coda quiz che non si ferma» (11/12/2026), parte router. Uso dell'utente su iPad (65 domande di Biologia): 47 tentativi falliti su 62.
# 1) Cohere con la chiave di prova finita («Trial key … 1000 API calls / month») si riprovava ogni 65 s: ora resta fuori fino al mese nuovo.
#    Il limite al minuto della stessa chiave («20 API calls / minute») resta una pausa breve. 13/12 notte: Cohere ritirato; la regola vale per
#    qualsiasi fornitore che dichiari un tetto al mese, qui simulato su Groq (un solo modello, così la pausa è del fornitore intero).
# 2) Groq 413 «Request too large … Limit 8000, Requested N»: prima il tetto del modello scendeva a stima×0,9 e un lotto da 6 domande
#    (max 3.900 token) non entrava più per tutta la sessione. Misura vera (11/12): il «Requested» è solo l'ingresso, max_tokens non conta;
#    i testi densi stanno sotto i 3,5 caratteri per token stimati. Ora resta il limite vero e si impara il rapporto reale.
# 3) Richiesta rotta dal sistema mentre l'app è in sottofondo (schermo spento): non è un guasto del fornitore, né un blocco CORS.
# Fornitori simulati con window.fetch nella pagina; nessuna chiamata vera.
from playwright.sync_api import sync_playwright
from comune import servi
srv, _ = servi()
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

PREPARA = """
window.prepara = (chiavi, rispondi) => {
  Object.keys(localStorage).filter(k => /^imc-(ai-|groq-chiave|gemini-chiave|cohere-chiave|modelli-)/.test(k)).forEach(k => localStorage.removeItem(k));
  for (const p of IA.PROVS) IA.impostaChiave(p, '');
  for (const [p, k] of Object.entries(chiavi)) IA.impostaChiave(p, k);
  IA.azzera(); window.LOG = [];
  window.fetch = async (u, o) => { u = String(u);
    if (u.endsWith('/models')) return new Response(JSON.stringify({ data: (u.includes('groq') ? ['openai/gpt-oss-120b'] : ['gemini-3.1-flash-lite']).map(id => ({ id })) }));
    const c = JSON.parse(o.body), testo = c.messages.map(x => x.content).join('\\n'); LOG.push(c.model);
    return rispondi(u, c, testo);
  };
};
window.json = (s, j) => new Response(JSON.stringify(j), { status: s, headers: { 'content-type': 'application/json' } });
window.chiedi = async (testo, maxOut) => { try { return (await IA.chiedi([{ role: 'user', content: testo }], 'genera', { maxOut, tronca: false, prudente: true })).j.ok; }
  catch (e) { return 'ERR ' + (e.transitorio ? '[transitorio] ' : '') + e.message; } };
window.meseNuovo = () => { const d = new Date(); return new Date(d.getFullYear(), d.getMonth() + 1, 1).getTime(); };
"""
MESE = ("You are using a Trial key, which is limited to 1000 API calls / month. You can continue to use the Trial key for free or upgrade "
        "to a Production key with higher rate limits.")
MINUTO = MESE.replace('1000 API calls / month', '20 API calls / minute')
MENSILE = "(msg) => prepara({ groq: 'gsk_' + 'x'.repeat(48) }, (u, c) => json(429, { id: 'x', message: msg }))"
# Groq: 1,4 caratteri per token, misurato su Groq l'11/12 con testo scientifico denso (⟨n⟩, apici, frecce, greco: 1,31–1,40; italiano piano 2,7–3,4).
# Oltre 8.000 token d'ingresso → 413 col messaggio vero
GROQ = """() => prepara({ groq: 'gsk_' + 'x'.repeat(48) }, (u, c, t) => { const n = Math.ceil(t.length / 1.4);
  if (n > 8000) return json(413, { error: { message: 'Request too large for model `openai/gpt-oss-120b` in organization `org_x` service tier `on_demand` on tokens per minute (TPM): Limit 8000, Requested ' + n + ', please reduce your message size and try again.', type: 'tokens', code: 'rate_limit_exceeded' } });
  return json(200, { choices: [{ message: { content: '{"ok":' + n + '}' } }], usage: { prompt_tokens: n, completion_tokens: 40 } }); })"""
TESTO = "(n) => ('⟨12⟩ La membrana (Na⁺/K⁺‑ATPasi, 3:2) ⇌ ΔG° ≤ −7,3 kJ·mol⁻¹; α‑β ').repeat(Math.ceil(n / 60)).slice(0, n)"

with sync_playwright() as p:
    pg = p.chromium.launch().new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.evaluate(PREPARA)
    E = lambda js, arg=None: pg.evaluate(js, arg)

    print('1) Fornitore con la chiave di prova finita per il mese (era Cohere; qui Groq)')
    r = E("async (m) => { (%s)(m); const e = await chiedi('ciao', 300); const s = IA.stato().groq, c = IA._r.contatori('groq:openai/gpt-oss-120b');"
          " const e2 = await chiedi('ciao', 300); return { e, ok: s.ok, fino: s.finoA || 0, persist: c.finoA, mese: meseNuovo(), chiamate: LOG.length, e2 }; }" % MENSILE, MESE)
    print('   ', {k: v for k, v in r.items() if k not in ('e', 'e2')}, r['e'][:90])
    ok(not r['ok'] and r['fino'] >= r['mese'] - 36e5, 'tetto al mese: fornitore fuori fino al mese nuovo, non 65 s (fino a %s, mese nuovo %s)' % (r['fino'], r['mese']))
    ok(r['persist'] >= r['mese'] - 36e5, 'la pausa del mese è salvata nei contatori (resta dopo un riavvio dell\'app)')
    ok(r['chiamate'] == 1, 'la seconda richiesta non richiama il fornitore (%d chiamate)' % r['chiamate'])
    r = E("async (m) => { (%s)(m); await chiedi('ciao', 300); const s = IA.stato().groq; return (s.finoA || 0) - Date.now(); }" % MENSILE, MINUTO)
    ok(0 < r < 5 * 6e4, 'limite al minuto della chiave di prova: pausa breve (%d s)' % (r / 1000))

    print('2) Groq 413 «Request too large»')
    r = E("""async () => { (%s)(); const T = %s, M = 'groq:openai/gpt-oss-120b';
      const b0 = IA.budgetCaratteriPrudente(900, 'groq', 'openai/gpt-oss-120b'); const a = await chiedi(T(b0 - 40), 900);
      const tpm = (IA._r.RM[M] || {}).tpm, b1 = IA.budgetCaratteriPrudente(900, 'groq', 'openai/gpt-oss-120b'), b6 = IA.budgetCaratteriPrudente(3900, 'groq', 'openai/gpt-oss-120b');
      const b = await chiedi(T(b1 - 40), 900), c = await chiedi(T(b6 - 40), 3900); return { b0, a, tpm, b1, b6, b, c, log: LOG.length }; }""" % (GROQ, TESTO))
    print('   ', r)
    ok(str(r['a']).startswith('ERR'), 'primo lotto a budget pieno su testo denso: 413 (come sull\'iPad)')
    ok(r['tpm'] == 8000, 'dopo il 413 il limite resta quello vero di Groq, 8.000 (era %s)' % r['tpm'])
    ok(r['b6'] > 0, 'un lotto da 6 domande (max 3.900) entra ancora in Groq: %d caratteri' % r['b6'])
    ok(r['b1'] < r['b0'], 'il budget si riduce col rapporto vero dei token (%d → %d caratteri)' % (r['b0'], r['b1']))
    ok(isinstance(r['b'], int) and isinstance(r['c'], int), 'i lotti seguenti, col budget nuovo, passano senza un altro 413 (%s, %s)' % (r['b'], r['c']))
    r = E("async () => { const x = localStorage.getItem('imc-ai-uso') + '|' + (localStorage.getItem('imc-ai-scala') || ''); IA.azzera('groq'); return [x, IA.budgetCaratteriPrudente(900, 'groq', 'openai/gpt-oss-120b')]; }")
    ok(r[1] < 16000, 'il rapporto imparato resta anche con la chiave nuova (%d caratteri)' % r[1])

    print('3) Richiesta rotta mentre l\'app è in sottofondo')
    r = E("""async () => { prepara({ groq: 'gsk_' + 'x'.repeat(48) }, async () => {
        Object.defineProperty(document, 'hidden', { value: true, configurable: true }); Object.defineProperty(document, 'visibilityState', { value: 'hidden', configurable: true });
        document.dispatchEvent(new Event('visibilitychange')); await new Promise(r => setTimeout(r, 50)); throw new TypeError('Load failed'); });
      const a = await chiedi('ciao', 300), b = await chiedi('ciao', 300), s = IA.stato().groq;
      Object.defineProperty(document, 'hidden', { value: false, configurable: true }); Object.defineProperty(document, 'visibilityState', { value: 'visible', configurable: true });
      return { a, b, ok: s.ok, motivo: s.motivo || '', bloccati: IA.soloBloccati() }; }""")
    print('   ', r)
    ok(r['ok'] and not r['bloccati'], 'Groq resta disponibile: niente «non raggiungibile», niente blocco CORS (%s)' % r['motivo'])
    ok('[transitorio]' in r['a'] and '[transitorio]' in r['b'], 'l\'errore passa aspettando: la coda rimanda, non mette in pausa')
    pg.close()

print('\nTUTTO OK' if not err else '\nrouter_coda_continua: %d FALLITI' % len(err))
raise SystemExit(1 if err else 0)
