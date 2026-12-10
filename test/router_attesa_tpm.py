# Test 10/12 notte: finestra dei token al minuto (TPM) piena per pochi secondi.
# Giro v6 farmacologia: 0 pronte su 36. Il revisore cieco su Groq consumava la finestra di 8000 token/min, la «correzione» subito dopo
# trovava Groq «in pausa» per pochi secondi (x-ratelimit-remaining-tokens basso, reset in 2-10 s) e l'altro revisore a quota del giorno
# finita: il router lanciava «Tutti i modelli AI sono in pausa» e il lotto si rigenerava da capo, all'infinito.
# Atteso: con `attendi` (ms massimi) il router aspetta la fine della finestra breve e riprova; oltre `attendi`, o senza l'opzione
# (chiamate dell'interfaccia), l'errore resta immediato.
import os, time
from playwright.sync_api import sync_playwright
from comune import servi
QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi()
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

PREPARA = """
window.prepara = (reset) => {
  Object.keys(localStorage).filter(k => /^imc-(ai-|groq-chiave|gemini-chiave|modelli-)/.test(k)).forEach(k => localStorage.removeItem(k));
  IA.impostaChiave('groq', 'gsk_prova'); IA.azzera(); window.LOG = [];
  window.fetch = async (u, o) => { u = String(u);
    if (u.endsWith('/models')) return new Response(JSON.stringify({ data: [{ id: 'openai/gpt-oss-120b' }] }));
    const c = JSON.parse(o.body); LOG.push(c.model);
    return new Response(JSON.stringify({ choices: [{ message: { content: 'ok ' + LOG.length } }] }), { status: 200,
      headers: { 'x-ratelimit-limit-tokens': '8000', 'x-ratelimit-remaining-tokens': '100', 'x-ratelimit-reset-tokens': reset } });
  };
};
window.prova = async (o) => { const t = Date.now(), lungo = 'parola '.repeat(6000);
  try { const r = await IA.testo([{ role: 'user', content: lungo }], 'revisiona', o); return [r.testo, Date.now() - t]; }
  catch (e) { return ['ERR ' + e.message, Date.now() - t]; } };
"""

with sync_playwright() as p:
    pg = p.chromium.launch().new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.evaluate(PREPARA)
    E = lambda js, arg=None: pg.evaluate(js, arg)

    # finestra di 2 s: senza `attendi` errore subito (comportamento dell'interfaccia invariato)
    r = E("async () => { prepara('2s'); await IA.testo([{ role: 'user', content: 'ciao' }], 'revisiona'); return await prova(); }")
    ok(r[0].startswith('ERR') and r[1] < 1500, 'senza attendi: finestra TPM piena → errore immediato %s' % r)

    # con `attendi` 10 s: aspetta i 2 s e risponde
    r = E("async () => { prepara('2s'); await IA.testo([{ role: 'user', content: 'ciao' }], 'revisiona'); return await prova({ attendi: 10000 }); }")
    ok(r[0] == 'ok 2' and 1500 <= r[1] < 8000, 'con attendi 10 s: aspetta la finestra di 2 s e risponde %s' % r)

    # finestra di 2 minuti oltre `attendi`: nessuna attesa lunga, errore subito con l'ora di ripresa
    r = E("async () => { prepara('2m0s'); await IA.testo([{ role: 'user', content: 'ciao' }], 'revisiona'); return await prova({ attendi: 10000 }); }")
    ok(r[0].startswith('ERR') and r[1] < 1500, 'finestra di 2 min oltre attendi: errore immediato %s' % r)
    ok('riprova verso' in r[0], "l'errore dice quando riprovare anche se la pausa è solo la finestra TPM %s" % r[0][:120])
    pg.close()

print('\nTUTTO OK' if not err else '\nrouter_attesa_tpm: %d FALLITI' % len(err))
raise SystemExit(1 if err else 0)
