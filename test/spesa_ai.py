"""R5 (23/12/2026, D-7): il tetto di spesa di Claude si PRENOTA prima di partire. API simulata, nessuna spesa vera.
- Dieci richieste insieme con posto per due: la spesa vera non supera mai il tetto (prima passavano tutte); anche da due schede.
- Vicino al tetto la risposta può essere più corta (max_tokens ridotto), sotto un minimo non si parte. Finita la richiesta il prenotato si libera.
- Errore del server o di rete: non resta prenotato niente. Risposta mai arrivata (4 minuti): resta contata, Anthropic può averla fatturata. Scheda chiusa a metà: scade da sola.
- Il riquadro dice quante richieste e per quale lavoro.
Uso: python3 test/spesa_ai.py"""
import json, os, threading
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
srv, base = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
st = {'modo': 'ok'}; viste = []; ferme = []
def api(route):
    cors = {'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'content-type': 'application/json'}
    if route.request.method == 'OPTIONS': route.fulfill(status=204, headers=cors); return
    c = json.loads(route.request.post_data or '{}'); viste.append(c)
    if st['modo'] == 'rete': route.abort(); return
    if st['modo'] == '500': route.fulfill(status=500, headers=cors, body='{"error":{"message":"x"}}'); return
    if st['modo'] == 'ferma': ferme.append((route, c)); return
    paga(route, c, cors)
def paga(route, c, cors={'access-control-allow-origin': '*', 'content-type': 'application/json'}):
    route.fulfill(status=200, headers=cors, body=json.dumps({'model': c['model'], 'stop_reason': 'end_turn', 'content': [{'type': 'text', 'text': 'ok'}], 'usage': {'input_tokens': 100, 'output_tokens': c['max_tokens']}}))   # il caso peggiore: usa tutto
USO = "() => JSON.parse(localStorage.getItem('imc-claude-uso') || '{}')"; CHIEDI = "([n, r]) => Promise.all(Array.from({ length: n }, () => IA.testo([{ role: 'user', content: 'ciao' }], r).then(() => 'ok', e => e.message)))"
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome'); ctx.route('https://**/*', lambda r: r.abort()); ctx.route('https://api.anthropic.com/**', api)
    def scheda():
        g = ctx.new_page(); g.goto(ruolo_url(base + 'index.html', 'ospite')); g.wait_for_selector('.tabbar'); g.evaluate("async () => { Object.keys(IA.tutteChiavi()).forEach(k => IA.impostaChiave(k, '')); localStorage.setItem('imc-claude-chiave', 'sk-ant-prova'); await caricaChunk('ai-claude.js', () => typeof AiClaude !== 'undefined'); }"); return g
    a = scheda(); azzera = lambda t: (a.evaluate("t => { localStorage.removeItem('imc-claude-uso'); localStorage.setItem('imc-claude-tetto', t); }", str(t)), viste.clear())
    azzera(0.7); r = a.evaluate(CHIEDI, [10, 'genera']); u = a.evaluate(USO)   # 16.000 token a 20 $ = 0,32 $: ce ne stanno due, più il resto accorciato
    ok(u['dollari'] <= 0.7 and r.count('ok') >= 2 and any('Tetto di spesa' in x for x in r), 'dieci insieme con 0,70 $: spesi %.3f $, %d partite, le altre fermate prima di partire' % (u['dollari'], r.count('ok')))
    ok(u['pren'] == {}, 'finite le richieste non resta prenotato niente'); ok(len(viste) == r.count('ok'), 'nessuna richiesta fermata è arrivata al server')
    c = scheda(); azzera(0.7); st['modo'] = 'ferma'
    for g in (a, c): g.evaluate("([n, r]) => { window.__r = null; Promise.all(Array.from({ length: n }, () => IA.testo([{ role: 'user', content: 'ciao' }], r).then(() => 'ok', e => e.message))).then(x => { window.__r = x; }); }", [5, 'revisiona'])
    a.wait_for_function("() => { const u = JSON.parse(localStorage.getItem('imc-claude-uso') || '{}'); return Object.keys(u.pren || {}).length >= 2; }"); a.evaluate('() => new Promise(r => setTimeout(r, 300))'); st['modo'] = 'ok'
    for x in list(ferme): paga(*x)
    ferme.clear(); [g.wait_for_function('() => window.__r') for g in (a, c)]; u = a.evaluate(USO); n = sum(g.evaluate('() => window.__r').count('ok') for g in (a, c)); ok(u['dollari'] <= 0.7 and n >= 2, 'cinque e cinque da due schede: spesi %.3f $, %d partite' % (u['dollari'], n))
    azzera(0.2); r = a.evaluate(CHIEDI, [1, 'veloce']); ok(r == ['ok'] and 4000 <= viste[-1]['max_tokens'] < 16000 and a.evaluate(USO)['dollari'] <= 0.2, 'con 0,20 $ la risposta può essere più corta (%s token) e sta nel tetto' % (viste and viste[-1]['max_tokens']))
    azzera(0.05); r = a.evaluate(CHIEDI, [1, 'veloce']); ok('Tetto di spesa' in r[0] and not viste, 'sotto il minimo utile non si parte (%s)' % r[0][:70])
    for m in ('500', 'rete'):
        azzera(2); st['modo'] = m; a.evaluate(CHIEDI, [3, 'genera']); u = a.evaluate(USO); ok(not u.get('pren') and u.get('dollari', 0) == 0, 'errore «%s»: niente resta prenotato o contato' % m)
    st['modo'] = 'ok'; azzera(0.7); a.evaluate("() => { const u = { giorno: ymd(new Date()), dollari: 0, chiamate: 0, tin: 0, tout: 0, pren: { x: [0.6, Date.now() - 6 * 60000] } }; localStorage.setItem('imc-claude-uso', JSON.stringify(u)); }"); ok(a.evaluate(CHIEDI, [1, 'genera']) == ['ok'], 'prenotazione di una scheda chiusa a metà: dopo 5 minuti non pesa più')
    g = scheda(); st['modo'] = 'ferma'; azzera(2); g.evaluate("() => { const v = window.setTimeout; window.setTimeout = (f, ms, ...x) => v(f, ms >= 240e3 ? 200 : ms, ...x); }"); r = g.evaluate(CHIEDI, [1, 'genera']); u = g.evaluate(USO); ferme.clear(); st['modo'] = 'ok'; ok('4 minuti' in r[0] and u['dollari'] > 0.3 and not u.get('pren'), 'risposta mai arrivata: resta contata (%.2f $), perché può essere stata fatturata' % u['dollari']); g.close()
    azzera(50); a.evaluate(CHIEDI, [2, 'genera']); a.evaluate(CHIEDI, [1, 'revisiona']); a.evaluate(CHIEDI, [3, 'veloce']); t = a.evaluate("() => AiClaude.campo(IA.CLAUDE).textContent"); ok('Oggi: 6 richieste (3 risposte brevi, 2 per scrivere, 1 per rivedere)' in t, 'il riquadro dice quante e per quale lavoro (%s)' % t[t.find('Oggi:'):][:120]); b.close()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
