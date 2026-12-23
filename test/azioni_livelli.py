"""R6 (23/12/2026): una tabella sola dice che cosa l'AI può fare, per il campo di Oggi e per la chat di Wind.
Libera = apre o mostra; conferma = crea, spende o accende il microfono; chi non è in elenco = mai.
Richiesto: nessuna azione che chiedeva conferma è diventata libera; eliminare, svuotare e gli account non ci sono;
ogni azione che l'app sa eseguire o che il prompt propone è in tabella; le due chat si comportano allo stesso modo."""
import json, os, re
from playwright.sync_api import sync_playwright
from comune import servi, wind

QUI = os.path.dirname(os.path.abspath(__file__)); srv, _ = servi(); base = 'http://127.0.0.1:%d/' % srv.server_address[1]; err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
stato = {'j': {}}
def anthropic(r):
    cors = {'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'content-type': 'application/json'}
    if r.request.method == 'OPTIONS': r.fulfill(status=204, headers=cors); return
    c = json.loads(r.request.post_data or '{}')
    r.fulfill(status=200, headers=cors, body=json.dumps({'model': c['model'], 'stop_reason': 'end_turn', 'content': [{'type': 'text', 'text': json.dumps(stato['j'])}], 'usage': {'input_tokens': 9, 'output_tokens': 9}}))

# 1) i sorgenti: tabella completa e niente di pericoloso
src = lambda f: open(os.path.join(QUI, '..', 'src', 'su-richiesta', f), encoding='utf-8').read()
A, M = src('07-assistenteai.ts'), src('07-mascotte.ts')
t = re.search(r'const LIVELLI[^{]*\{(.*?)\n  \};', A, re.S); tab = dict(re.findall(r"(\w+): '(\w+)'", t[1])) if t else {}
CHIEDEVANO = {'carte_pagina', 'quiz', 'evento', 'promemoria', 'appunto', 'mappa', 'lezione_audio', 'quiz_pagina', 'quiz_pagine', 'lezione'}
ok(all(tab.get(x) == 'conferma' for x in CHIEDEVANO), 'le %d azioni che chiedevano conferma la chiedono ancora' % len(CHIEDEVANO))
corpo = A[A.index('function esegui('):A.index('function contesto(')]; casi = set(re.findall(r"case '(\w+)'", corpo))
ok(casi and casi <= set(tab), 'ogni azione che l\'app sa eseguire è in tabella (%d; fuori: %s)' % (len(casi), sorted(casi - set(tab))))
ok(not [x for x in tab if re.search(r'elimin|cancell|svuot|colleg|account|delete|remove', x)], 'eliminare, svuotare e gli account non sono in tabella')
ok(not re.search(r'elimina|svuota|scollega|removeItem', corpo), 'nessuna azione dell\'AI chiama una funzione che elimina o scollega')
ok('new Set([' not in M and 'innocue' not in A, 'nessun secondo elenco di azioni nelle due chat')

VIETATE = ['elimina', 'svuota', 'scollega', 'collega_account', 'constructor', '__proto__', 'toString', 'Evento', ' evento', 7, None, ['apri'], {'tipo': 'apri'}]
CONTA = "() => ['evento', 'task', 'appunto', 'mappa', 'mazzo', 'qcreato'].reduce((n, t) => n + Stato.tutti(t).length, 0)"
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block'); pg = ctx.new_page(); pe = []
    pg.add_init_script('window.__mascotteAuto = true;')
    pg.on('pageerror', lambda e: pe.append(str(e))); pg.route('https://api.anthropic.com/**', anthropic)
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("async () => { document.querySelectorAll('.aiuto').forEach(x => x.remove()); localStorage.setItem('imc-claude-chiave', 'sk-ant-prova'); await caricaChunk('assistente.js', () => typeof AssistenteAI !== 'undefined'); }")
    pg.wait_for_function("() => typeof Mascotte !== 'undefined'")
    r = pg.evaluate("v => typeof AssistenteAI.livello === 'function' ? v.map(x => AssistenteAI.livello(x)) : ['manca']", VIETATE)
    ok(set(r) == {'mai'}, 'fuori tabella vale «mai», anche per nomi interni di JavaScript (%s)' % sorted(set(r)))
    n0 = pg.evaluate(CONTA)

    r = pg.evaluate("v => v.map(f => !!rapidoPer(f))", ["cancella l'evento di domani", 'elimina la lezione di domani alle 10', 'togli i miei promemoria vecchi', 'ricordami di eliminare le mail', "annulla l'abbonamento della palestra domani"])
    ok(r == [False, False, False, True, True], '«cancella l\'evento di domani» non crea un evento con quel titolo; «ricordami di eliminare…» resta un promemoria %s' % r)

    # 2) Wind
    def chiedi(frase, risposta, azioni):
        stato['j'] = {'risposta': risposta, 'azioni': azioni}; pg.get_by_label('Messaggio per la mascotte').fill(frase); pg.keyboard.press('Enter')
        pg.wait_for_function("t => [...document.querySelectorAll('.masc-msg.lei')].some(x => x.textContent === t)", arg=risposta)
    wind(pg).click(); pg.wait_for_selector('.masc-chat')
    chiedi('fai un po\' di pulizia', 'Provo a toglierli.', [{'tipo': 'elimina', 'id': 'x'}, {'tipo': 'svuota'}])
    ok(pg.locator('.masc-msg.lei', has_text='Questo non posso farlo io').count() == 2 and pg.locator('.masc-azione').count() == 0, 'Wind: due azioni fuori tabella, lo dice e non fa nulla')
    chiedi('prepara tutto', 'Ecco le proposte.', [{'tipo': 'quiz', 'argomento': 'Leve'}, {'tipo': 'evento', 'titolo': 'Prova', 'data': '2030-01-02'}, {'tipo': 'lezione_audio'}])
    ok(pg.locator('.masc-azione').count() == 3 and pg.evaluate(CONTA) == n0, 'Wind: quiz, evento e registrazione aspettano un tocco (%d schede)' % pg.locator('.masc-azione').count())
    ok(pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth && document.querySelector('.masc-chat').scrollWidth <= document.querySelector('.masc-chat').clientWidth"), '360 px: niente scorrimento laterale')
    if os.environ.get('FOTO'): pg.screenshot(path=os.path.join(os.environ['FOTO'], 'azioni-wind.png'))
    chiedi('fammi vedere il calendario', 'Apro il calendario.', [{'tipo': 'apri', 'vista': 'calendario'}]); pg.wait_for_function("() => UI.scheda !== 'oggi'")
    ok(pg.evaluate("() => UI.scheda") == 'cal' and pg.evaluate("() => document.querySelectorAll('.masc-azione').length") == 3, 'Wind: aprire resta immediato')

    # 3) il campo di Oggi, stessa tabella: la frase la legge l'AI
    pg.reload(); pg.wait_for_selector('.tabbar')
    for az, nome in (({'tipo': 'quiz', 'argomento': 'Leve'}, 'quiz'), ({'tipo': 'lezione_audio'}, 'registrazione')):
        pg.evaluate("() => { window.__fatte = []; CreaQuiz.perArgomento = (t) => __fatte.push(t); vai('oggi'); }"); stato['j'] = {'azioni': [az]}
        pg.evaluate("() => void Assistente.chiedi('mi servirebbe una mano con la fisica')")
        pg.wait_for_function("() => __fatte.length || UI.scheda !== 'oggi' || [...document.querySelectorAll('button')].some(b => b.textContent.trim() === 'Fai')")
        ok(pg.evaluate("() => !__fatte.length && UI.scheda === 'oggi'") and pg.get_by_role('button', name='Fai', exact=True).count() == 1, 'Oggi: %s letta dall\'AI aspetta «Fai»' % nome)
        pg.reload(); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => void Assistente.chiedi('elimina la lezione di domani alle 10')"); pg.get_by_text('Eliminare tocca a te').wait_for()
    ok(pg.evaluate(CONTA) == n0, 'Oggi: «elimina la lezione…» dice come si fa, senza AI, e non tocca nulla')
    if os.environ.get('FOTO'): pg.screenshot(path=os.path.join(os.environ['FOTO'], 'azioni-oggi.png'))
    pg.reload(); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { window.__fatte = []; CreaQuiz.perArgomento = (t) => __fatte.push(t); void Assistente.chiedi('crea un quiz sulle leve'); }")
    pg.wait_for_function("() => __fatte.length")
    ok(pg.evaluate("() => __fatte.join()") == 'leve' and pg.get_by_role('button', name='Fai', exact=True).count() == 0, 'Oggi: «crea un quiz sulle leve» è un comando tuo, riconosciuto senza AI: parte subito come prima')
    stato['j'] = {'azioni': [{'tipo': 'elimina', 'titolo': 'tutto'}]}; pg.evaluate("() => void Assistente.chiedi('butta via la roba che non serve')")
    pg.get_by_text('Cosa vuoi fare con').wait_for(); ok(pg.evaluate(CONTA) == n0, 'Oggi: un\'azione fuori tabella non parte, si propone altro')
    ok(not pe, 'nessun errore di pagina %s' % pe[:2]); br.close()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
