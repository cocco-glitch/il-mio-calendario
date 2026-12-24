# 05/12/2026: pulsante «Prova» accanto alle chiavi AI per verificare una chiave senza console (iPad). Fornitore del test: era Cohere
# (xkiro ritirato il 12/12, Requesty e Cohere il 13/12); dal 13/12 notte Groq, che resta tra i fornitori e non addestra sui dati (Strict Privacy).
# Casi con fetch finto: chiave ok (elenco modelli + risposta dallo STESSO fornitore), chiave rifiutata (401), blocco CORS (TypeError),
# quota finita (429), risposta vuota, Strict Privacy. Controlla anche che la chiave non compaia mai nel messaggio e che il layout regga a 360 px.
# 12/12: listino che cambia (un gateway aveva reso a pagamento i suoi modelli «gratuiti»): /models dichiara access.available=false sui modelli
# che la chiave non può usare, Requesty un prezzo > 0 → l'app non li sceglie (solo quote gratuite); un 403 «modello premium / serve un piano» ferma solo quel modello, non la chiave.
import os, http.server, threading, functools
from playwright.sync_api import sync_playwright

RADICE = os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
class Muto(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Muto, directory=RADICE))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

FINTO = r"""
window.provaCon = async (modo, p = 'groq', privacy = false) => {
  Object.keys(localStorage).filter(k => /^imc-(ai-|modelli-|groq-chiave|gemini-chiave)/.test(k)).forEach(k => localStorage.removeItem(k)); IA.azzera(); if (privacy) IA.impostaOpzione('strictPrivacy', true);
  const H = [];
  const fetch0 = window.fetch0 || (window.fetch0 = window.fetch);   // i file dell'app (studio/*.json) passano dal fetch vero
  window.fetch = async (u, o = {}) => {
    u = String(u); if (!/^https:/.test(u)) return fetch0(u, o); H.push([u, o.method || 'GET', o.body ? JSON.parse(o.body).model : '']);
    if (modo === 'cors') throw new TypeError('Failed to fetch');
    if (modo === '401') return new Response('{"message":"Unauthorized"}', { status: 401 });
    if (u.endsWith('/models')) return new Response(JSON.stringify({ data: [{ id: 'whisper-large-v3-turbo' }, { id: 'llama-3.1-8b-instant' }, { id: 'openai/gpt-oss-120b' }, { id: 'openai/gpt-oss-20b' }] }));
    if (modo === '402') return new Response(JSON.stringify({ error: { message: 'No API budget configured for key gsk_SEGRETA123456xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx', type: 'payment_required' } }), { status: 402 });
    if (modo === '429') return new Response('{}', { status: 429 });
    if (modo === 'vuoto') return new Response(JSON.stringify({ choices: [{ message: { content: '' } }] }));
    return new Response(JSON.stringify({ choices: [{ message: { content: 'ok' } }] }));
  };
  if (modo !== 'senza') IA.impostaChiave(p, 'gsk_SEGRETA123456xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx');
  const r = await IA.provaFornitore(p); return { ...r, H, k: IA.chiave(p) };
};
0;
"""

with sync_playwright() as p:
    pg = p.chromium.launch().new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}, locale='it-IT').new_page()
    pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.evaluate(FINTO)
    E = lambda m: pg.evaluate("m => provaCon(m)", m)

    r = E('ok')
    ok(r['ok'] and r['msg'].startswith('✅ Groq funziona') and 'openai/gpt-oss-120b' in r['msg'] and '4 modelli' in r['msg'], 'chiave valida: %s' % r['msg'])
    ok([h[0] for h in r['H']] == ['https://api.groq.com/openai/v1/models', 'https://api.groq.com/openai/v1/chat/completions'] and r['H'][1][2] == 'openai/gpt-oss-120b',
       'prova solo su Groq (elenco + una risposta col modello «genera»), fuori dalla rotazione %s' % r['H'])
    r = E('401'); ok(not r['ok'] and 'rifiuta la chiave' in r['msg'] and len(r['H']) == 1, 'chiave rifiutata (401): %s' % r['msg'])
    r = E('402'); ok(not r['ok'] and 'HTTP 402' in r['msg'] and 'piano o il credito' in r['msg'] and 'raggiungibile' in r['msg'] and '«No API budget configured' in r['msg'] and '[risposta di openai/gpt-oss-120b' in r['msg'] and 'SEGRETA' not in r['msg'], 'senza piano attivo (402): %s' % r['msg'])
    r = pg.evaluate("async () => { await provaCon('402'); let e = ''; try { await IA.testo([{ role: 'user', content: 'ciao' }], 'genera'); } catch (x) { e = x.message; } const s = IA.stato().groq; return { e, s, ore: Math.round((s.finoA - Date.now()) / 36e5) }; }")
    r2 = pg.evaluate("async () => { window.fetch = async u => String(u).endsWith('/models') ? new Response(JSON.stringify({ data: [{ id: 'openai/gpt-oss-120b' }] })) : new Response(JSON.stringify({ choices: [{ message: { content: 'ok' } }] })); const x = await IA.provaFornitore('groq'); return { ok: x.ok, s: IA.stato().groq.ok }; }")
    ok(r2['ok'] and r2['s'], 'piano attivato: una Prova riuscita toglie la pausa e Groq torna pronto %s' % r2)
    ok(not r['s']['ok'] and r['s']['motivo'] == 'piano non attivo' and r['ore'] == 6, 'nella rotazione un 402 mette il fornitore in pausa 6 h (%s, %s h)' % (r['s'].get('motivo'), r['ore']))
    r = E('cors'); ok(not r['ok'] and 'CORS' in r['msg'], 'blocco CORS riconosciuto: %s' % r['msg'])
    r = pg.evaluate("async () => { const d = Object.getOwnPropertyDescriptor(Navigator.prototype, 'onLine'); Object.defineProperty(navigator, 'onLine', { get: () => false, configurable: true }); try { return await provaCon('cors'); } finally { delete navigator.onLine; } }")
    ok(not r['ok'] and 'offline' in r['msg'], 'dispositivo offline: %s' % r['msg'])
    r = E('429'); ok(not r['ok'] and 'quota' in r['msg'] and 'valida' in r['msg'], 'quota finita (429): %s' % r['msg'])
    r = E('vuoto'); ok(not r['ok'] and 'vuoto' in r['msg'], 'risposta vuota: %s' % r['msg'])
    r = E('senza'); ok(not r['ok'] and 'Incolla prima' in r['msg'] and r['H'] == [], 'senza chiave nessuna richiesta: %s' % r['msg'])
    # 12/12: listino cambiato. Forma di /models di un gateway (era xkiro; la regola vale per ogni fornitore): access.available false = la chiave non può usare il modello
    LISTINO = r"""async (cfg) => { const p = cfg.p, k = cfg.k;
      Object.keys(localStorage).filter(x => /^imc-(ai-|modelli-|groq-chiave|gemini-chiave)/.test(x)).forEach(x => localStorage.removeItem(x)); IA.azzera();
      const H = []; const no = m => ({ id: m, access_tier: 'premium', access: { available: false, reason: 'payment_required' } }), si = m => ({ id: m, access_tier: 'free', access: { available: true } });
      const elenco = cfg.prezzi ? [{ id: cfg.caro, input_price: 7.5e-7, output_price: 3.75e-6 }, { id: cfg.caro2, pricing: { input: 2, output: 10 } }, { id: cfg.libero, input_price: 0, output_price: 0, pricing: [{ input_price: 0 }] }]
        : cfg.campi ? [no(cfg.caro), no(cfg.caro2), si(cfg.libero), { id: cfg.vecchio }] : [{ id: cfg.caro }, { id: cfg.libero }];
      window.fetch = async (u, o = {}) => { u = String(u); if (!/^https:/.test(u)) return window.fetch0(u, o);
        const m = o.body ? JSON.parse(o.body).model : ''; H.push(m);
        if (u.endsWith('/models')) return new Response(JSON.stringify({ data: elenco }));
        if (m !== cfg.libero && m !== cfg.vecchio) return new Response(JSON.stringify({ error: { message: 'This premium model requires an active paid plan or real deposited balance. Subscribe to a plan or top up your wallet to use it.', type: 'permission_error', code: 'permission_denied' } }), { status: 403 });
        return new Response(JSON.stringify({ choices: [{ message: { content: 'ok' } }] })); };
      IA.impostaChiave(p, k);
      if (cfg.prova) { const r = await IA.provaFornitore(p); return { ...r, H }; }
      let t = '', e = ''; try { t = await IA.testo([{ role: 'user', content: 'ciao' }], 'genera'); } catch (x) { e = x.message; }
      return { t, e, H, s: IA.stato()[p] }; }"""
    X = { 'p': 'groq', 'k': 'gsk_SEGRETA123456xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx', 'caro': 'openai/gpt-oss-120b-2027', 'caro2': 'openai/gpt-oss-120b', 'libero': 'openai/gpt-oss-20b', 'vecchio': 'llama-3.1-8b-instant' }
    for cfg in (X,):   # 13/12: Requesty ritirato, il filtro su /models resta generico
        r = pg.evaluate(LISTINO, dict(cfg, campi=True, prova=True))
        ok(r['ok'] and cfg['libero'] in r['msg'] and cfg['caro'] not in r['H'] and cfg['caro2'] not in r['H'],
           '%s, Prova: i modelli che /models dichiara non disponibili per la chiave non si provano (%s · %s)' % (cfg['p'], r['msg'][:90], r['H']))
        r = pg.evaluate(LISTINO, dict(cfg, prezzi=True, prova=True))
        ok(r['ok'] and cfg['libero'] in r['msg'] and cfg['caro'] not in r['H'] and cfg['caro2'] not in r['H'],
           '%s, Prova: i modelli con un prezzo > 0 in /models non si usano mai, solo quelli gratuiti (%s · %s)' % (cfg['p'], r['msg'][:90], r['H']))
    r = pg.evaluate(LISTINO, dict(X, caro='openai/gpt-oss-120b', campi=False, prova=False))   # stesso pattern, versione più alta: si prova per primo
    ok((r['t'] or {}).get('testo') == 'ok' and r['s']['ok'] and r['s'].get('motivo') != 'chiave non valida' and [m for m in r['H'] if m] == ['openai/gpt-oss-120b', X['libero']],
       'Groq senza campi di accesso: il 403 «modello premium, serve un piano» ferma quel modello e si passa al gratuito; la chiave resta valida (%s · %s · %s)' % (r['H'], r['e'], r['s']))
    r2 = pg.evaluate("async () => { let t = '', e = ''; try { t = await IA.testo([{ role: 'user', content: 'ciao' }], 'genera'); } catch (x) { e = x.message; } return { t, e }; }")
    ok((r2['t'] or {}).get('testo') == 'ok' and r2['t'].get('modello') == X['libero'], 'Groq, richiesta seguente: il modello premium resta in pausa e il gratuito risponde (%s)' % r2)
    # 12/12 (forma vera di /models di Requesty, ritirato il 13/12: input_price/output_price, data_used_for_training), qui su Groq (prima Cohere).
    # Strict Privacy: un modello dichiarato «usa i dati per l'addestramento» non si usa, si passa a quello che non addestra
    RQ = r"""async (stretta) => { Object.keys(localStorage).filter(x => /^imc-(ai-|modelli-|groq-chiave|gemini-chiave)/.test(x)).forEach(x => localStorage.removeItem(x)); IA.azzera();
      if (stretta) IA.impostaOpzione('strictPrivacy', true);
      const H = []; const elenco = [{ id: 'openai/gpt-oss-120b-2027', input_price: 7.5e-7, output_price: 3.75e-6, data_used_for_training: false },
        { id: 'openai/gpt-oss-20b', input_price: 0, output_price: 0, data_used_for_training: false },
        { id: 'openai/gpt-oss-120b', input_price: 0, output_price: 0, data_used_for_training: true }];
      if (stretta) elenco.reverse();   // ordine opposto: la scelta non deve dipendere dalla posizione nell'elenco
      window.fetch = async (u, o = {}) => { u = String(u); if (!/^https:/.test(u)) return window.fetch0(u, o); if (o.body) H.push(JSON.parse(o.body).model);
        if (u.endsWith('/models')) return new Response(JSON.stringify({ data: elenco }));
        // modello che ragiona: con un tetto piccolo il ragionamento consuma tutto e il testo resta vuoto (come gemma su Requesty, 12/12)
        return new Response(JSON.stringify({ choices: [{ message: { content: (b => (b.max_tokens || b.max_completion_tokens) >= 600)(JSON.parse(o.body)) ? 'ok' : '' } }] })); };
      IA.impostaChiave('groq', 'gsk_SEGRETA123456xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'); const r = await IA.provaFornitore('groq'); IA.impostaOpzione('strictPrivacy', false); return { ...r, H }; }"""
    r = pg.evaluate(RQ, False)
    ok(r['ok'] and r['H'] == ['openai/gpt-oss-120b'], 'Groq: sceglie il modello gratuito preferito, mai quello a pagamento (%s · %s)' % (r['msg'][:80], r['H']))
    r = pg.evaluate(RQ, True)
    ok(r['ok'] and r['H'] == ['openai/gpt-oss-20b'], 'Groq con Strict Privacy: il modello che addestra sui dati è escluso, risponde quello che non addestra (%s · %s)' % (r['msg'][:80], r['H']))
    tutti = [E(m)['msg'] for m in ('ok', '401', '402', 'cors', '429', 'vuoto')]
    ok(not any('SEGRETA' in m or '123456' in m for m in tutti), 'il valore della chiave non compare mai nei messaggi')
    r = pg.evaluate("async () => { const q = IA.PROVIDER_FREE_QUOTAS.groq, prima = q.trainsOnFreeTier; q.trainsOnFreeTier = true; try { return await provaCon('ok', 'groq', true); } finally { q.trainsOnFreeTier = prima; IA.impostaOpzione('strictPrivacy', false); } }")
    ok(r['ok'] and 'Strict Privacy' in r['msg'], 'con Strict Privacy avvisa che resta escluso dai quiz')

    # interfaccia: incolla la chiave nel campo Groq, tocca «Prova», l'esito compare sotto la riga
    pg.evaluate("() => { provaCon('senza'); IA.impostaChiave('groq', ''); const s = Spiega.sezione(); s.id = 'sez-prova'; document.body.appendChild(s); s.querySelectorAll('details').forEach(d => d.open = true); }")
    riga = pg.locator('#sez-prova .riga', has=pg.locator('span', has_text='Groq')).first
    riga.locator('input').fill('gsk_SEGRETA123456xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'); riga.locator('xpath=following-sibling::div[contains(@class,"bottoni")][1]').locator('button', has_text='Prova').click()
    pg.wait_for_function("() => [...document.querySelectorAll('#sez-prova [aria-live]')].some(x => x.textContent.includes('Groq funziona'))", timeout=10000)
    # 13/12 notte: lo stato si aggiornava da solo solo per il campo di Cohere (dentro «Altri fornitori»); per Groq e Gemini serve «Aggiorna stato», come prima
    pg.locator('#sez-prova button', has_text='Aggiorna stato').click()
    r = pg.evaluate(r"""() => { const e = [...document.querySelectorAll('#sez-prova [aria-live]')].find(x => x.textContent.includes('Groq funziona'));
      return { t: e.textContent, sw: document.documentElement.scrollWidth, k: IA.chiave('groq'), st: /Groq: \S*\s*pronto/.test(document.querySelector('#sez-prova').textContent) }; }""")
    ok(r['k'] == 'gsk_SEGRETA123456xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx' and r['st'], 'Prova salva anche la chiave e aggiorna lo stato fornitori')
    ok('Groq funziona' in r['t'], 'esito visibile sotto la riga: %s' % r['t'][:60])
    ok(r['sw'] <= 360, 'nessuno scorrimento orizzontale a 360 px (%s)' % r['sw'])
    if os.environ.get('SCREEN_PROVA'): riga.scroll_into_view_if_needed(); pg.screenshot(path=os.environ['SCREEN_PROVA'])

print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
for e in err: print('  ' + e)
srv.shutdown()
raise SystemExit(1 if err else 0)
