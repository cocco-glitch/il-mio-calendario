"""07/12: fallback del router su «flash» quando «flash-lite» è sovraccarico (servizi simulati: fetch finto, solo chiave Gemini).
Misura reale dello stesso giorno: Gemini rispondeva 503 «high demand» a ~1 richiesta su 3 e Crea quiz si fermava su «Nessun modello ha
risposto», per due cause: (1) `scegli` teneva i primi 3 modelli e i 4 «flash-lite» stabili riempivano i posti, «flash» mai in catena;
(2) un 503 contava come «forse consumato» e con un solo fornitore il tetto (1) chiudeva la richiesta dopo il primo modello, mettendo
in pausa 30 s tutto Gemini. Ora: un 503 che DICHIARA il sovraccarico è un rifiuto prima dell'elaborazione (RFC 9110 §15.6.4) →
pausa 60 s del solo modello, si passa al seguente; ogni pattern del ruolo ha almeno un posto. Il 503 generico resta prudente (E1)."""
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
window.prepara = (fn) => {
  Object.keys(localStorage).filter(k => /^imc-(ai-keys|groq-chiave|gemini-chiave|modelli-)/.test(k)).forEach(k => localStorage.removeItem(k));
  IA.impostaChiave('gemini', 'AIza' + 'x'.repeat(35)); IA.azzera(); window.LOG = [];
  window.fetch = async (u, o) => { u = String(u);
    if (u.endsWith('/models')) return new Response(JSON.stringify({ data: ['gemini-3.5-flash-lite', 'gemini-3.1-flash-lite', 'gemini-2.5-flash-lite',
      'gemini-flash-lite-latest', 'gemini-3.5-flash', 'gemini-3.8-flash', 'gemini-3.1-flash-lite-preview'].map(id => ({ id: 'models/' + id })) }));
    const c = JSON.parse(o.body); LOG.push(c.model);
    const x = fn(c.model) || {};
    return new Response(JSON.stringify(x.body || { choices: [{ message: { content: JSON.stringify({ ok: c.model }) } }], usage: { prompt_tokens: 10, completion_tokens: 2 } }), { status: x.status || 200 });
  };
};
window.SOVRA = { status: 503, body: [{ error: { code: 503, message: 'This model is currently experiencing high demand. Spikes in demand are usually temporary.', status: 'UNAVAILABLE' } }] };
window.chiedi = async (o) => { try { const r = await IA.chiedi([{ role: 'user', content: 'json' }], 'genera', o || {}); return r.j.ok; } catch (e) { return 'ERR ' + e.message; } };
window.pausa = (m) => { const s = IA._r.RM['gemini:' + m]; return s ? Math.round((s.finoA - Date.now()) / 1000) : 0; };
"""
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_context(service_workers='block').new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar'); pg.evaluate(PREPARA)
    E = lambda js, arg=None: pg.evaluate(js, arg)

    r = E("""async () => { prepara(m => /flash-lite/.test(m) ? SOVRA : null);
      const a = await chiedi(), la = LOG.slice(), st = IA.stato().gemini, p = [pausa('gemini-3.5-flash-lite'), pausa('gemini-3.1-flash-lite')];
      LOG.length = 0; const b = await chiedi(); return { a, la, st, p, b, lb: LOG.slice() }; }""")
    ok(r['la'] == ['gemini-3.5-flash-lite', 'gemini-3.1-flash-lite', 'gemini-3.8-flash'], 'catena «genera»: 2 flash-lite poi flash, non 3 flash-lite (%s)' % r['la'])
    ok(r['a'] == 'gemini-3.8-flash', 'flash-lite sovraccarico (503 «high demand») → risponde flash (%s)' % r['a'])
    ok(all(55 <= x <= 60 for x in r['p']), 'in pausa 60 s solo i modelli sovraccarichi (%s)' % r['p'])
    ok(r['st'].get('motivo') != 'non raggiungibile', 'Gemini resta disponibile: nessuna pausa del fornitore (%s)' % r['st'])
    ok(r['b'] == 'gemini-3.8-flash' and r['lb'] == ['gemini-3.8-flash'], 'la richiesta dopo salta i modelli in pausa (%s)' % r['lb'])

    r = E("""async () => { prepara(m => m === 'gemini-3.5-flash-lite' ? SOVRA : null); return { a: await chiedi({ prudente: true }), l: LOG.slice() }; }""")
    ok(r['a'] == 'gemini-3.1-flash-lite' and len(r['l']) == 2, 'coda (prudente): il sovraccarico dichiarato non è un «esito incerto», passa al modello seguente (%s · %s)' % (r['a'], r['l']))

    r = E("""async () => { prepara(m => ({ status: 503, body: { error: { message: 'server' } } })); return { a: await chiedi({ prudente: true }), l: LOG.slice() }; }""")
    ok(r['a'].startswith('ERR') and 'incerto' in r['a'].lower() and len(r['l']) == 1, '503 generico prudente: resta «esito incerto», nessun secondo invio (E1) (%s · %s)' % (r['a'][:60], r['l']))
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
raise SystemExit(1 if err else 0)
