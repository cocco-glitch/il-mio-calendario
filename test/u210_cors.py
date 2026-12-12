"""U-210: un fornitore che il browser non raggiunge (CORS: era xkiro, che risponde 401 senza intestazioni; dal 12/12 ritirato, qui il blocco si simula su Requesty) non si ritenta ogni minuto.

Prima: ogni fetch bloccato era «errore di rete» transitorio → pausa 30 s → ritentato all'infinito e la coda quiz ripianificava.
Ora: dal secondo fallimento di fila è un blocco (pausa 5 min, poi 6 h) e, se resta solo lui, l'errore non è transitorio
e dice cosa fare. Un fornitore che risponde azzera il conto; tornata la rete si riprova.
Servizi simulati: router.requesty.ai con elenco di 3 modelli gratuiti (come i 3 di riserva che aveva xkiro: il 2° tentativo trova un modello non in pausa) e route.abort() sulle risposte (come il blocco CORS), api.groq.com 200/503.
"""
import json, sys
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url

H = {'content-type': 'application/json', 'access-control-allow-origin': '*'}
OK = json.dumps({"choices": [{"message": {"content": '{"ok":1}'}}], "usage": {"prompt_tokens": 10, "completion_tokens": 5}})
CHIEDI = "() => IA.chiedi([{ role: 'user', content: 'ciao' }], 'genera').then(x => 'ok ' + x.prov, e => 'ERR ' + e.message + ' |t=' + !!e.transitorio)"


def giro(groq):
    srv, BASE = servi()
    conta = {'rq': 0, 'groq': 0}

    def xk(route):
        if route.request.method == 'GET':
            return route.fulfill(status=200, body='{"data":[{"id":"nvidia/nemotron-3-ultra-550b-a55b","input_price":0,"output_price":0},{"id":"google/gemma-4-31b-it","input_price":0,"output_price":0},{"id":"meta/llama-5-8b:free","input_price":0,"output_price":0}]}', headers=H)
        conta['rq'] += 1
        route.abort('failed')   # il browser vede solo TypeError: Failed to fetch

    def gq(route):
        if route.request.method == 'GET':
            return route.fulfill(status=200, body='{"data":[]}', headers=H)
        conta['groq'] += 1
        route.fulfill(status=200, body=OK, headers=H)

    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_context(bypass_csp=True).new_page()
        pg.clock.install(time='2026-12-09T02:00:00+01:00')
        pg.route('https://router.requesty.ai/**', xk)
        pg.route('https://api.groq.com/**', gq)
        pg.goto(ruolo_url(BASE + 'index.html', 'owner'))
        pg.wait_for_selector('.tabbar')
        pg.evaluate("() => { IA.impostaChiave('requesty', 'rq-' + 'a'.repeat(40)); %s }"
                    % ("IA.impostaChiave('groq', 'gsk_' + 'a'.repeat(48));" if groq else ""))
        esiti = []
        for passo in (0, 31, 31, 60, 400):   # secondi da far passare prima di ogni domanda
            if passo:
                pg.clock.fast_forward(passo * 1000)
            esiti.append((pg.evaluate(CHIEDI), conta['rq']))
        pg.evaluate("() => dispatchEvent(new Event('online'))")
        esiti.append((pg.evaluate(CHIEDI), conta['rq']))
        b.close()
    srv.shutdown()
    return esiti


err = []


class v:
    @staticmethod
    def ok(m, c, dato=''):
        print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → %s' % (dato,)))
        if not c: err.append(m)


solo = giro(groq=False)
v.ok('1° fallimento di rete: transitorio (può essere la rete)', solo[0][0].endswith('|t=true') and solo[0][1] == 1, solo[0])
v.ok('2° di fila dopo la pausa: blocco, NON transitorio, dice cosa fare',
     solo[1][1] == 2 and solo[1][0].endswith('|t=false') and 'non è raggiungibile da questo browser' in solo[1][0], solo[1])
v.ok('subito dopo: non lo richiama, errore non transitorio', solo[2][1] == 2 and solo[2][0].endswith('|t=false') and 'CORS' in solo[2][0], solo[2])
v.ok('entro 5 min non lo richiama ancora', solo[3][1] == 2, solo[3])
v.ok('dopo 5 min un solo tentativo, poi pausa lunga', solo[4][1] == 3 and solo[4][0].endswith('|t=false'), solo[4])
v.ok('tornata la rete si riprova subito', solo[5][1] == 4, solo[5])

con = giro(groq=True)
v.ok('con Groq: risponde Groq ogni volta', all(e[0] == 'ok groq' for e in con), con)
v.ok('con Groq: Requesty bloccato provato al massimo 4 volte in ~9 min (prima: ogni 30 s)', con[4][1] <= 3, con)
# 3) la coda dei quiz (dove il difetto si vedeva: «Limite del provider raggiunto» ogni minuto, per sempre)
PREP = """async () => { await caricaStrumentiQuiz(); await CodaQuiz.svuotaTutto(); const acc = CodaQuiz.accountAttuale();
  IA.impostaChiave('requesty', 'rq-' + 'a'.repeat(40));
  const T = 'La membrana cellulare contiene un doppio strato di fosfolipidi con proteine di trasporto selettivo.\\n\\nIl trasporto attivo usa ATP per spostare ioni contro gradiente.';
  const id = (await CodaQuizRunner.creaDaTesto(acc, T, { quantita: 2, materia: 'Biologia', argomento: 'membrana', step: '3.1', maxPerBatch: 2 })).id;
  CodaQuizUI.apri(); return id; }"""
STATO = "async (id) => { const l = (await CodaQuiz.lista(CodaQuiz.accountAttuale())).find(x => x.id === id); return [l.stato, l.ultimoErrore || '']; }"
srv, BASE = servi()
n = {'x': 0}
def xk3(r):
    if r.request.method == 'GET': return r.fulfill(status=200, body='{"data":[{"id":"nvidia/nemotron-3-ultra-550b-a55b","input_price":0,"output_price":0},{"id":"google/gemma-4-31b-it","input_price":0,"output_price":0},{"id":"meta/llama-5-8b:free","input_price":0,"output_price":0}]}', headers=H)
    n['x'] += 1; r.abort('failed')
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', bypass_csp=True)
    ctx.route('https://**/*', lambda r: r.abort()); ctx.route('https://router.requesty.ai/**', xk3)
    pg = ctx.new_page(); pg.clock.install(time='2026-12-09T03:00:00+01:00')
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    lid = pg.evaluate(PREP); pg.get_by_role('button', name='Genera nella coda').wait_for(timeout=20000)
    pg.get_by_role('button', name='Continua').last.click()
    for _ in range(200): pg.clock.run_for(3000)   # 10 minuti
    st = pg.evaluate(STATO, lid)
    foglio = pg.locator('.foglio p[role=status]').first.inner_text()
    import os
    pg.screenshot(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'artifacts', 'u210_coda.png'))
    b.close()
srv.shutdown()
v.ok('coda: in 10 min Requesty bloccato chiamato al massimo 2 volte (prima ~20)', n['x'] <= 2, n['x'])
v.ok('coda: il lavoro va in pausa col motivo vero, non «rimandato» per sempre', st[0] == 'in_pausa' and 'CORS' in st[1], st)
v.ok('coda: il foglio non dice più «Limite del provider raggiunto»', 'Limite del provider' not in foglio and 'non è raggiungibile' in foglio, foglio)
print('\nTUTTO OK' if not err else '\nFALLITI: %d\n%s' % (len(err), '\n'.join(err)))
sys.exit(1 if err else 0)
