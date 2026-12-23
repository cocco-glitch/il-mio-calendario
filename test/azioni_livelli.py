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

# frasi: 31 + 9 di D, le altre scritte in tre giri; gli ultimi due giri (30 e 24) mai visti dalla regola: 2 e 1 sbagliate al primo colpo
CHIEDE = ["cancella l'evento di domani", "elimina la lezione di domani alle 10", "annulla l'esame del 12 gennaio", "disdici la visita di venerdì", "sposta la riunione di domani alle 15",
    "rimanda il mio appuntamento di lunedì alle 9", "anticipa la lezione di anatomia a domani alle 8", "posticipa l'esame di fisica al 20 gennaio", "modifica l'evento di oggi alle 18",
    "cambia l'orario della lezione di domani", "rinomina l'impegno di domani", "togli il promemoria di domani", "leva l'appuntamento di domani alle 11", "per favore cancella l'evento di domani", "domani cancella la lezione",
    "cancellami l'evento di domani", "voglio cancellare l'evento di domani alle 9", "puoi spostare la lezione di domani alle 10?", "eliminare la visita di domani", "l'evento di domani cancellalo",
    "sposta dentista di domani alle 16", "cancella dentista di domani", "disdire il dentista di domani alle 15", "elimina i miei impegni di domani", "cancella tutti gli eventi di domani", "elimina tutte le lezioni di lunedì",
    "annullare la lezione di prova: chiamare domani alle 9", "rimuovi la riunione delle 15", "sposta palestra a venerdì", "cancella lezione domani alle 10", "annulla quell'appuntamento di domani",
    "sposta dall'agenda la visita di domani alle 8", "togli i miei promemoria vecchi", "elimina il promemoria camice", "cancella l'evento di domani", "cancellami l'evento di domani", "elimina la lezione di domani alle 10",
    "puoi cancellare l'evento di domani?", "per favore cancella l'appuntamento di domani alle 9", "ciao Wind, elimina l'esame del 12 gennaio", "cancellare l'evento di domani", "eliminami il promemoria di domani",
    "togli dentista domani alle 10", "cancella dentista di domani", "annulla tutto domani", "sposta l'evento di domani alle 15", "sposta la lezione di domani a venerdì", "sposta il dentista a giovedì alle 10",
    "rimanda la riunione di domani", "rimanda a lunedì il promemoria", "modifica l'evento di domani alle 9", "cambia l'orario della lezione di domani alle 11", "rinomina l'evento di domani in Prova",
    "anticipa la lezione di domani alle 8", "disdici la visita di domani", "leva l'evento di domani", "cancella gli eventi di domani", "elimina tutti gli eventi di domani", "svuota domani", "delete tomorrow's event",
    "cancella la visita di domani", "cancella l'allenamento di oggi alle 18", "non voglio più l'evento di domani", "ho sbagliato, cancella l'evento di domani", "annullare la lezione di prova: chiamare domani alle 9",
    "mi cancelli la riunione di giovedì?", "dovrei posticipare la visita medica di martedì alle 11", "elimina quella lezione di sabato", "anticipiamo l'appuntamento col notaio alle 9 di domani",
    "togli dall'agenda l'esame di domani", "rinvia la riunione con Paolo a mercoledì", "l'appuntamento di domani alle 12 spostalo alle 15", "non mi serve più la visita di lunedì", "cancella parrucchiere sabato",
    "modificare l'orario dell'esame di biologia del 14 gennaio", "sposta corso di nuoto a martedì alle 18", "elimina yoga di stasera", "annulla la mia lezione di chitarra domani alle 17",
    "disdire l'appuntamento dal medico venerdì", "svuota la giornata di domani", "cancella pilates mercoledì alle 19", "sposta il colloquio a martedì prossimo", "vorrei annullare la prova di teatro di giovedì",
    "elimina la mia visita dall'oculista di mercoledì", "rimanda corso di inglese a lunedì", "cambia il titolo dell'evento di sabato", "non faccio più la lezione di guida domani", "toglimi l'impegno di mercoledì mattina",
    "disdici tennis domani", "posticipare la riunione delle 9 di domani", "scusa, sposta l'esame al 3 febbraio"]
CREA = ["ricordami di eliminare le mail domani", "cancella abbonamento palestra domani", "togli i punti dal dentista venerdì alle 10", "ricordami di annullare la prenotazione domani",
    "ritirare gli esami del sangue domani alle 8", "sposta la macchina domani alle 8", "svuota la lavastoviglie domani alle 7", "togli la torta dal forno alle 18", "elimina i carboidrati da lunedì",
    "sposta la macchina domani alle 8", "togli la torta dal forno alle 18", "svuota la lavastoviglie domani alle 7", "ritirare gli esami del sangue domani alle 8", "ricordami di eliminare le mail domani",
    "ricordami di spostare la lezione domani", "domani alle 9 lezione di anatomia", "esame di fisica il 12 gennaio", "dentista domani alle 15", "annulla l abbonamento della corsa domani", "cambiare le gomme domani alle 9",
    "modificare la tesi domani alle 10", "domani 15 cancellare iscrizione", "levare il gesso venerdì alle 9", "visita di controllo domani alle 8", "consegna delle modifiche domani alle 12",
    "elimina gli esercizi doppi domani", "cambiare le lenzuola sabato", "spostare i mobili in salotto domani alle 10", "eliminare le erbacce in giardino domenica alle 9", "ricordami di disdire l'abbonamento lunedì",
    "togliere il cappotto dalla tintoria giovedì alle 17", "annullare la carta di credito domani alle 9", "modificare il curriculum venerdì alle 15", "levare le tende martedì",
    "riunione per cambiare fornitore domani alle 11", "cancellare la lavagna dell'aula domani alle 8", "rimuovere i punti di sutura giovedì alle 12", "svuotare la cantina sabato alle 10", "cambio gomme domani alle 9",
    "visita guidata al museo sabato alle 16", "chiamare la banca per annullare il bonifico domani", "spostare la cyclette in garage mercoledì", "cambiare il filtro dell'acqua il 15 gennaio",
    "eliminare lo zucchero dalla dieta da martedì", "esame orale di storia mercoledì alle 11", "togliere la polvere dagli scaffali sabato", "cambio turno domani alle 14",
    "modificare la presentazione di chimica domani alle 16", "promemoria: cancellare la prova gratuita lunedì", "levatrice domani alle 10", "cancelleria da comprare domani alle 17", "riunione di condominio martedì alle 21"]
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

    pg.evaluate("async () => { await Stato.salva({ id: 'pl', type: 'evento', updatedAt: 0, titolo: 'Palestra', inizio: '2030-01-02T09:00', fine: '2030-01-02T10:00' }); }"); n0 = pg.evaluate(CONTA)
    LEGGI = "l => l.map(f => { const r = rapidoPer(f); return !r ? 'niente' : daCambiare(f, r) ? 'chiede' : 'crea'; })"
    r = pg.evaluate(LEGGI, CHIEDE); ok('crea' not in r, '%d frasi che cambiano o eliminano: nessuna crea da sola %s' % (len(r), [f for f, x in zip(CHIEDE, r) if x == 'crea']))
    r = pg.evaluate(LEGGI, ["accorcia la riunione di domani a mezz'ora", 'la visita di giovedì è spostata alle 15', "allunga la lezione di martedì alle 18", 'la riunione di domani è alle 16 invece che alle 15', 'la lezione di sabato non si fa più'])
    ok('crea' not in r, 'senza un verbo noto: articolo, tipo e «di giorno» in testa parlano di un evento che c\'è già (%s)' % r)
    r = pg.evaluate(LEGGI, ['domani alle 9 la lezione di anatomia', 'portare i referti alla visita di domani', "l'esame di chimica il 14 gennaio", 'la visita dal dentista giovedì alle 15', 'chiamare Anna per la visita di giovedì domani alle 13'])
    ok('chiede' not in r, 'e un impegno nuovo che la nomina si crea come prima (%s)' % r)
    r = pg.evaluate(LEGGI, CREA); ok(set(r) == {'crea'}, '%d impegni normali: si creano come prima, senza domande %s' % (len(r), [f for f, x in zip(CREA, r) if x != 'crea']))
    r = pg.evaluate("l => l.map(f => daCambiare(f, rapidoPer(f)).q)", ['anticipa la lezione di anatomia a domani alle 8', 'sposta dentista di domani alle 16', "cancella l'evento di domani", 'posticipa l’esame di storia del teatro al 20 gennaio', "cambia l'orario della lezione di domani", 'cancella tutto quello che ho domani', "cancella anche l'evento di oggi", 'annulla tutto domani'])
    ok(r == ['anatomia', 'dentista', '', 'storia del teatro', '', '', '', ''], 'che cosa si cerca: %s' % r)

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
    # dal campo vero di Oggi (la mascotte lo nasconde: qui spenta)
    pg.add_init_script('window.__mascotteAuto = false;'); pg.reload(); pg.wait_for_selector('input.rapido')
    def scrivi(f): pg.locator('input.rapido').fill(f); pg.keyboard.press('Enter'); pg.get_by_text('Vuoi cambiare una cosa che c’è già?').wait_for()
    pg.locator('input.rapido').fill('sposta palestra a venerdì'); ok('Invio: cerco' in pg.locator('.rapido-anteprima').inner_text(), 'Oggi: anche l\'anteprima non promette un evento')
    scrivi('sposta palestra a venerdì'); pg.evaluate("() => Promise.all(document.getAnimations().filter(a => a.effect.getTiming().iterations !== Infinity).map(a => a.finished.catch(() => 0)))")
    ok(pg.evaluate("() => [...document.querySelectorAll('.dialogo button')].every(b => { const r = b.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth && b.scrollWidth <= b.clientWidth + 1; })"), 'le due scelte sono intere a 360 px')
    if os.environ.get('FOTO'): pg.screenshot(path=os.path.join(os.environ['FOTO'], 'azioni-oggi.png'))
    pg.get_by_role('button', name='Cerca «palestra»').click(); pg.wait_for_function("() => UI.scheda === 'cerca'"); pg.locator('main').get_by_text('Palestra').first.wait_for(); ok(pg.evaluate(CONTA) == n0, 'Oggi: «Cerca» apre la ricerca già compilata e trova l\'evento, senza creare')
    pg.evaluate("() => { UI.q = ''; vai('oggi'); }"); scrivi("cancella l'evento di domani"); pg.get_by_role('button', name='Apri quel giorno').click(); pg.wait_for_function("() => UI.scheda === 'cal'"); ok(pg.evaluate("() => ymd(UI.data) === ymd(piuGiorni(oggi(), 1))") and pg.evaluate(CONTA) == n0, 'Oggi: senza un nome si apre il giorno')
    pg.evaluate("() => vai('oggi')"); scrivi('annullare la lezione di prova: chiamare domani alle 9'); pg.get_by_role('button', name='Crea un evento').click(); pg.get_by_text('Creato:').first.wait_for(); ok(pg.evaluate(CONTA) == n0 + 1, 'Oggi: «Crea» lo crea, con un tocco in più'); n0 += 1
    pg.evaluate("() => { window.__fatte = []; CreaQuiz.perArgomento = (t) => __fatte.push(t); void Assistente.chiedi('crea un quiz sulle leve'); }")
    pg.wait_for_function("() => __fatte.length")
    ok(pg.evaluate("() => __fatte.join()") == 'leve' and pg.get_by_role('button', name='Fai', exact=True).count() == 0, 'Oggi: «crea un quiz sulle leve» è un comando tuo, riconosciuto senza AI: parte subito come prima')
    stato['j'] = {'azioni': [{'tipo': 'elimina', 'titolo': 'tutto'}]}; pg.evaluate("() => void Assistente.chiedi('butta via la roba che non serve')")
    pg.get_by_text('Cosa vuoi fare con').wait_for(); ok(pg.evaluate(CONTA) == n0, 'Oggi: un\'azione fuori tabella non parte, si propone altro')
    ok(not pe, 'nessun errore di pagina %s' % pe[:2]); br.close()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
