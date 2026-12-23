"""R5 (23/12/2026, D-7): il tetto di spesa di Claude si PRENOTA prima di partire. API simulata, nessuna spesa vera.
- Dieci richieste insieme con posto per due: la spesa vera non supera mai il tetto (prima passavano tutte); anche da due schede.
- Vicino al tetto la risposta può essere più corta (max_tokens ridotto), sotto un minimo non si parte. Finita la richiesta il prenotato si libera.
- Errore del server o di rete: non resta prenotato niente. Risposta mai arrivata (4 minuti): resta contata, Anthropic può averla fatturata. Scheda chiusa a metà: dopo 5 minuti vale come spesa.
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
    if st['modo'] == 'tagliata': paga(route, c, cors, 'max_tokens'); return
    paga(route, c, cors)
def paga(route, c, cors={'access-control-allow-origin': '*', 'content-type': 'application/json'}, fine='end_turn'):
    route.fulfill(status=200, headers=cors, body=json.dumps({'model': c['model'], 'stop_reason': fine, 'content': [{'type': 'text', 'text': 'ok'}], 'usage': {'input_tokens': 100, 'output_tokens': c['max_tokens']}}))   # il caso peggiore: usa tutto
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
    st['modo'] = 'ok'; azzera(0.7); a.evaluate("() => { const u = { giorno: ymd(new Date()), dollari: 0, chiamate: 0, tin: 0, tout: 0, pren: { x: [0.66, Date.now() - 6 * 60000] } }; localStorage.setItem('imc-claude-uso', JSON.stringify(u)); }"); r = a.evaluate(CHIEDI, [1, 'genera']); u = a.evaluate(USO); ok('Tetto di spesa' in r[0] and not viste, 'prenotazione di una scheda chiusa a metà: dopo 5 minuti vale come spesa, può essere stata fatturata (%s)' % r[0][:60])
    g = scheda(); st['modo'] = 'ferma'; azzera(2); g.evaluate("() => { const v = window.setTimeout; window.setTimeout = (f, ms, ...x) => v(f, ms >= 240e3 ? 3500 : ms, ...x); }"); r = g.evaluate(CHIEDI, [1, 'genera']); u = g.evaluate(USO); ferme.clear(); st['modo'] = 'ok'; ok('4 minuti' in r[0] and u['dollari'] > 0.3 and not u.get('pren'), 'risposta mai arrivata: resta contata (%.2f $), perché può essere stata fatturata' % u['dollari']); g.close()
    # rilievi di D (23/12)
    st['modo'] = 'ok'; azzera(0); r = a.evaluate(CHIEDI, [1, 'genera']); ok('Claude è spento' in r[0] and not viste, 'tetto a 0: dice che Claude è spento (%s)' % r[0])
    azzera(0.2); r = a.evaluate("() => IA.testo([{ role: 'user', content: 'ciao' }], 'genera', { attese: 12000 }).then(() => 'ok', e => e.message)"); ok('non basta per questo lavoro' in r and not viste, 'ne servono 12.000 token e ce ne stanno 9.800: non parte, uscirebbe tagliata')
    st['modo'] = 'tagliata'
    for t, m in ((0.2, 'il tetto di spesa'), (50, 'troppo lunga')):
        azzera(t); r = a.evaluate(CHIEDI, [1, 'genera']); ok('tagliata' in r[0] and m in r[0] and len(viste) == 1, 'testo a metà con %s $: è un errore, non un testo buono, e non si ripaga da solo (%s)' % (t, r[0]))
    st['modo'] = 'ok'; TANTE = "n => { window.__r = null; (async () => { let k = 0; for (let i = 0; i < 6; i++) k += (await Promise.all(Array.from({ length: n }, () => IA.testo([{ role: 'user', content: 'ciao' }], 'genera').then(() => 1, () => 0)))).reduce((x, y) => x + y, 0); window.__r = k; })(); }"
    azzera(500); [g.evaluate(TANTE, 5) for g in (a, c)]; [g.wait_for_function('() => window.__r !== null', timeout=60000) for g in (a, c)]
    u = a.evaluate(USO); vera = sum((100 * 4 + x['max_tokens'] * 20) / 1e6 for x in viste); ok(len(viste) == 60 and u['chiamate'] == 60 and abs(u['dollari'] - vera) < 0.001 and not u['pren'], 'trenta e trenta da due schede: spesa vera %.2f $, contata %.2f $ (%d richieste), nessuna prenotazione appesa (%d)' % (vera, u['dollari'], u['chiamate'], len(u['pren'])))
    azzera(5); st['modo'] = 'ferma'; a.evaluate("() => { window.__r = null; void IA.testo([{ role: 'user', content: 'ciao' }], 'genera').then(() => 'ok', e => e.message).then(x => { window.__r = x; }); }"); a.wait_for_function("() => Object.keys(JSON.parse(localStorage.getItem('imc-claude-uso') || '{}').pren || {}).length === 1")
    a.evaluate("() => new Promise(r => setTimeout(r, 3300))"); ferme[0][0].abort(); ferme.clear(); a.wait_for_function('() => window.__r'); u = a.evaluate(USO); ok('rete' in a.evaluate('() => window.__r') and u['dollari'] > 0.3 and not u['pren'], 'rete caduta dopo oltre 3 secondi: resta contata (%.2f $)' % u['dollari'])
    azzera(5); a.evaluate("() => localStorage.setItem('imc-claude-uso', JSON.stringify({ giorno: '2026-01-01', dollari: 4, chiamate: 9, tin: 1, tout: 1, pren: { m: [0.5, Date.now() - 1000] } }))"); u = a.evaluate('() => AiClaude.uso()'); ok(u['dollari'] == 0 and list(u['pren']) == ['m'], 'a mezzanotte la spesa riparte da zero, la richiesta aperta resta prenotata')
    st['modo'] = 'ok'
    for rotto in ('null', '[]', '"x"', '{"giorno":"OGGI","dollari":"tre","chiamate":null,"tin":{},"tout":1,"pren":{"a":null,"b":[1],"c":["x",2],"d":7},"lavori":{"per scrivere":"due","risposte brevi":2}}', '{"giorno":"OGGI","dollari":1.5,"pren":"boh","lavori":null}'):
        azzera(5); a.evaluate("t => localStorage.setItem('imc-claude-uso', t.replace('OGGI', ymd(new Date())))", rotto); x = a.evaluate(CHIEDI, [1, 'genera']); u = a.evaluate(USO); ok(x == ['ok'] and u['chiamate'] == 1 and 0.3 < u['dollari'] < 1.9 and not u['pren'] and (u['dollari'] > 1.5) == ('1.5' in rotto), 'registro rovinato %s: si tengono solo i numeri (%.2f $)' % (rotto[:28], u['dollari']))
    azzera(50); a.evaluate(CHIEDI, [2, 'genera']); a.evaluate(CHIEDI, [1, 'revisiona']); a.evaluate(CHIEDI, [3, 'veloce']); t = a.evaluate("() => AiClaude.campo(IA.CLAUDE).textContent"); ok('Oggi: 6 richieste (3 risposte brevi, 2 per scrivere, 1 per rivedere)' in t, 'il riquadro dice quante e per quale lavoro (%s)' % t[t.find('Oggi:'):][:120]); b.close()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
