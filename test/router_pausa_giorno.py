# Test 10/12 notte: un modello fermo per la quota del giorno non occupa uno dei 3 posti del fornitore.
# Collaudo notturno: Gemini hydrogen, 3.8-flash e 3.7-flash in 429 «PerDay» (retryDelay ~8,5 h) occupavano i 3 posti del revisore,
# mentre 3.6-flash e 3.5-flash rispondevano: il revisore Gemini restava muto per tutta la notte e i lotti si fermavano.
# Atteso: dopo il 429 del giorno, la richiesta seguente scende al modello vivo dello stesso gruppo; una pausa breve (secondi) non libera il posto.
# 13/12 (U-082, voce 62 dell'handoff): la PRIMA richiesta già scende al modello vivo. Prima rispondeva «riprova verso le …» (pausa di 6 h, il tetto):
# la coda quiz metteva l'unità in pausa per 6 h con 4 modelli Gemini liberi. E i modelli non testuali dell'elenco (lyria, nano-banana) non entrano.
import os
from playwright.sync_api import sync_playwright
from comune import servi
srv, _ = servi()
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

PREPARA = """
window.prepara = (morti, ritardo) => {
  Object.keys(localStorage).filter(k => /^imc-(ai-|groq-chiave|gemini-chiave|modelli-)/.test(k)).forEach(k => localStorage.removeItem(k));
  IA.impostaChiave('gemini', 'AIzaProva'); IA.azzera(); window.LOG = [];
  const L = ['gemini-4-hydrogen', 'gemini-3.8-flash', 'gemini-3.7-flash', 'gemini-3.6-flash', 'gemini-3.5-flash', 'lyria-3-pro-preview', 'nano-banana-pro-preview'];
  window.fetch = async (u, o) => { u = String(u);
    if (u.endsWith('/models')) return new Response(JSON.stringify({ data: L.map(id => ({ id })) }));
    const c = JSON.parse(o.body); LOG.push(c.model);
    if (morti.includes(c.model)) return new Response(JSON.stringify([{ error: { code: 429, details: [{ '@type': 'type.googleapis.com/google.rpc.RetryInfo', retryDelay: ritardo }] } }]), { status: 429 });
    return new Response(JSON.stringify({ choices: [{ message: { content: 'ok ' + c.model } }] }), { status: 200 });
  };
};
window.chiedi = async () => { try { return (await IA.testo([{ role: 'user', content: 'controlla' }], 'revisiona')).testo; } catch (e) { return 'ERR ' + e.message; } };
"""
MORTI = ['gemini-4-hydrogen', 'gemini-3.8-flash', 'gemini-3.7-flash']

with sync_playwright() as p:
    pg = p.chromium.launch().new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.evaluate(PREPARA)
    E = lambda js, arg=None: pg.evaluate(js, arg)

    # quota del giorno finita sui primi tre: la prima richiesta li scopre, la seconda scende a 3.6-flash
    r = E("async (m) => { prepara(m, '30600s'); const a = await chiedi(); const b = await chiedi(); return [a, b, LOG]; }", MORTI)
    ok(r[0] == 'ok gemini-3.6-flash', 'tre modelli fermi per il giorno → già la prima richiesta scende a 3.6-flash, senza pausa di ore %s' % r)
    ok(r[1] == 'ok gemini-3.6-flash', 'tre modelli fermi per il giorno → il revisore scende a 3.6-flash %s' % r)
    ok(not any(m.startswith(('lyria', 'nano-banana')) for m in r[2]), 'i modelli di musica e immagini non fanno da revisore %s' % r[2])
    ok(r[2].count('gemini-4-hydrogen') == 1, 'i modelli fermi non si richiamano %s' % r[2])
    # tutti fermi per il giorno: la catena rifatta non ha modelli nuovi → un solo giro in più al massimo, poi l'errore con l'ora di ripresa
    r = E("async (m) => { prepara(m, '30600s'); const a = await chiedi(); return [a, LOG.length]; }", MORTI + ['gemini-3.6-flash', 'gemini-3.5-flash'])
    ok(r[0].startswith('ERR') and 'riprova verso' in r[0] and r[1] <= 5, 'tutti fermi: errore con l\'ora di ripresa, ogni modello provato una volta %s' % r)

    # pausa breve (40 s): il posto non si libera, resta l'ordine di preferenza
    r = E("async (m) => { prepara(m, '40s'); await chiedi(); const b = await chiedi(); return [b, LOG]; }", MORTI)
    ok(r[0].startswith('ERR') and 'gemini-3.6-flash' not in r[1], 'pausa di 40 s: nessun cambio di modello, si aspetta %s' % r)
    pg.close()

print('\nTUTTO OK' if not err else '\nrouter_pausa_giorno: %d FALLITI' % len(err))
raise SystemExit(1 if err else 0)
