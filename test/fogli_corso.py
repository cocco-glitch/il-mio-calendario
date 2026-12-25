"""25/12/2026 (rilievo di D, «copia vecchia riscritta»): i fogli «Corso», «Argomento» e «Scheda» lavorano su una copia. Se intanto il corso cambia su un altro
dispositivo, «Salva» ci riporta solo ciò che è cambiato qui. Dai pulsanti, 360 px, due corsi inventati (IT, EN), rete chiusa.
- F1 ciò che arriva da altrove resta (argomenti, schede, descrizione, giorno, pagine) insieme a ciò che è scritto qui; vale anche per «Elimina»;
- F2 corso, argomento o scheda eliminati altrove: non tornano, il foglio lo dice e resta aperto;
- F3 lo stesso campo cambiato in tutti e due: niente si salva, il foglio mostra com'è ora, e il secondo «Salva» vale;
- F4 aggiunte uguali in tutti e due: argomenti e materie nuove non si coprono (codici diversi); una materia riempita altrove non si toglie; l'argomento importato segue le stesse regole.
Rosso prima: l'altro dispositivo perdeva tutto, e un corso eliminato ricompariva. Uso: python3 test/fogli_corso.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete

srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m, dato=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → %s' % (dato,)))
    if not c: err.append(m)
CORSO = """([titolo, cod, mat, arg, scheda]) => { const s = (k, t) => ({ k, n: k.replace(/^[A-Z]+/, ''), titolo: t, posizione: '', microstep: [{ n: '1.1.1', schede: [{ id: cod + '-s1', k: 1, n: 1, titolo: scheda, tipo: 'P', problemi: false, pagine: '1-9', quizFile: '' }] }] });
  Stato.salva({ id: 'mat-' + cod, type: 'materia', updatedAt: 0, codice: cod, nome: mat, colore: '#447744' });
  Stato.salva({ id: 'pk-corso-p', type: 'pacchetto', updatedAt: 0, contenuto: { formato: 'pacchetto-studio', tipo: 'step', id: 'corso-p', step: 1000, titolo, aggiornato: ymd(new Date()), proprio: true, risorse: { libri: {}, quiz: {} },
    materie: [{ m: cod, nome: mat, libro: '', sottostep: [s(cod + '1.1', arg)] }, { m: 'ZZ', nome: 'Zoologia', libro: '', sottostep: [] }] } }); }"""
# una versione più nuova del corso (o la lapide), dallo stesso punto d'ingresso della sincronizzazione; p = corso, m = prima materia, s = primo argomento
ALTROVE = """f => { const r = JSON.parse(JSON.stringify(Stato.rec.get('pk-corso-p'))); r.updatedAt = Date.now() + 5; if (f === 'via') { delete r.contenuto; r.deleted = true; } else { const p = r.contenuto, m = p.materie[0]; new Function('p', 'm', 's', f)(p, m, m.sottostep[0]); } Stato.unisci([r], 'unisci', true); }"""
ORA = """() => { const p = Stato.prendi('pk-corso-p')?.contenuto; return p ? { t: p.titolo, d: p.descrizione || '', m: p.materie.map(m => [m.m, m.nome]), a: p.materie[0].sottostep.map(s => [s.k, s.titolo, s.data || '']), s: (p.materie[0].sottostep[0]?.microstep[0].schede || []).map(x => [x.titolo, x.pagine]), f: (x => x ? [x.tipo, x.file?.nome || ''] : [])(p.materie[0].sottostep[0]?.microstep[0].schede[0]) } : null; }"""
P = "const p = Studio.pkStep().find(x => x.id === 'corso-p'), m = p.materie[0], s = m.sottostep[0]; "
APRI = {'corso': 'editorCorso(p)', 'argomento': 'editorSottostep(p, m, s)', 'nuovo argomento': 'editorSottostep(p)', 'scheda': 'editorSchedaPropria(p, m, s, s.microstep[0].schede[0])', 'nuova scheda': 'editorSchedaPropria(p, m, s)'}
ALTRO_ARG = "m.sottostep.push({ ...JSON.parse(JSON.stringify(s)), k: m.m + '1.2', n: '1.2', titolo: 'Altrove' }); "
VIA = {'corso': 'Questo corso non c’è più: è stato eliminato da un altro dispositivo.', 'argomento': 'Questo argomento non c’è più: è stato eliminato da un altro dispositivo.', 'scheda': 'Questa scheda non c’è più: è stata eliminata da un altro dispositivo.'}

with sync_playwright() as pw:
    b = pw.chromium.launch()
    def apri(c, foglio, scrivi=None):
        x = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', reduced_motion='reduce'); chiudi_rete(x, forza=True); pg = x.new_page(); pg.on('pageerror', lambda e: err.append('pageerror ' + str(e)))
        pg.goto(BASE + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate(CORSO, c); pg.evaluate('() => { ' + P + APRI[foglio] + '; }'); titolo(pg).wait_for()
        if scrivi: titolo(pg).fill(scrivi)
        return pg
    titolo = lambda pg: pg.locator('.foglio .titolo-grande')
    def salva(pg, chiude=True):
        pg.locator('.foglio-testa button', has_text='Salva').click()
        if chiude: pg.locator('.foglio').wait_for(state='detached', timeout=5000)
        return pg.evaluate(ORA)
    avviso = lambda pg: ' '.join(pg.locator('#avvisi').all_inner_texts())
    aperto = lambda pg: pg.locator('.foglio').count() == 1
    altrove = lambda pg, f: pg.evaluate(ALTROVE, f)
    def elimina(pg):
        pg.locator('.foglio button', has_text='Elimina').click(); pg.locator('dialog[open]').last.locator('button', has_text='Elimina').click(); pg.locator('.foglio').wait_for(state='detached', timeout=5000); return pg.evaluate(ORA)

    for c in (['Corso di fisica', 'FI', 'Fisica', 'Moto', 'Quiz uno'], ['Law school', 'CO', 'Contract law', 'Offer', 'Case brief']):
        n, cod, mat, arg, sch = c; print(n)
        # F1
        pg = apri(c, 'corso', 'Titolo mio'); altrove(pg, ALTRO_ARG + "p.descrizione = 'Descritto altrove';"); r = salva(pg); ok(r['t'] == 'Titolo mio' and r['d'] == 'Descritto altrove' and len(r['a']) == 2, 'F1 corso: titolo di qui, argomento e descrizione di là', r); pg.context.close()
        pg = apri(c, 'argomento', 'Arg mio'); altrove(pg, ALTRO_ARG + "s.data = '2027-01-20'; s.posizione = 'x';"); r = salva(pg); ok(r['a'] == [[cod + '1.1', 'Arg mio', '2027-01-20'], [cod + '1.2', 'Altrove', '']], 'F1 argomento: titolo di qui, giorno e argomento nuovo di là', r['a']); pg.context.close()
        pg = apri(c, 'scheda', 'Scheda mia'); altrove(pg, "const l = s.microstep[0].schede; l[0].pagine = '3-4'; l.push({ ...l[0], id: 'altra', titolo: 'Altrove' });"); r = salva(pg); ok(r['s'] == [['Scheda mia', '3-4'], ['Altrove', '3-4']], 'F1 scheda: titolo di qui, pagine e scheda nuova di là', r['s']); pg.context.close()
        pg = apri(c, 'nuova scheda', 'Seconda'); altrove(pg, "s.microstep[0].schede[0].titolo = 'Rinominata';"); r = salva(pg); ok([x[0] for x in r['s']] == ['Rinominata', 'Seconda'], 'F1 scheda nuova: si aggiunge al corso di adesso', r['s']); pg.context.close()
        pg = apri(c, 'argomento'); altrove(pg, ALTRO_ARG); r = elimina(pg); ok([x[1] for x in r['a']] == ['Altrove'], 'F1 argomento eliminato qui: quello aggiunto altrove resta', r['a']); pg.context.close()
        pg = apri(c, 'scheda'); altrove(pg, "s.microstep[0].schede.push({ ...s.microstep[0].schede[0], id: 'altra', titolo: 'Altrove' });"); r = elimina(pg); ok([x[0] for x in r['s']] == ['Altrove'], 'F1 scheda eliminata qui: quella aggiunta altrove resta', r['s']); pg.context.close()
        # F2
        for f in APRI:
            pg = apri(c, f, 'Scritto qui'); altrove(pg, 'via'); r = salva(pg, False); ok(r is None and aperto(pg) and VIA['corso'] in avviso(pg), 'F2 %s, corso eliminato altrove: non torna, il foglio lo dice' % f, [r, avviso(pg)]); pg.context.close()
        for f, via, che in (('argomento', 'm.sottostep = [];', 'argomento'), ('scheda', 'm.sottostep = [];', 'argomento'), ('scheda', 's.microstep[0].schede = [];', 'scheda')):
            pg = apri(c, f, 'Scritto qui'); altrove(pg, via); r = salva(pg, False); ok('Scritto qui' not in str(r) and aperto(pg) and VIA[che] in avviso(pg), 'F2 foglio %s, %s eliminato altrove: non torna, il foglio lo dice' % (f, che), [r, avviso(pg)]); pg.context.close()
        for f in ('argomento', 'scheda'):
            pg = apri(c, f); altrove(pg, 'via'); r = elimina(pg); ok(r is None, 'F2 «Elimina» %s di un corso eliminato altrove: il corso non torna' % f, r); pg.context.close()
        # F3
        for f, cambia, i in (('corso', "p.titolo = 'Di là';", lambda r: r['t']), ('argomento', "s.titolo = 'Di là';", lambda r: r['a'][0][1]), ('scheda', "s.microstep[0].schede[0].titolo = 'Di là';", lambda r: r['s'][0][0])):
            pg = apri(c, f, 'Di qua'); altrove(pg, cambia); r = salva(pg, False)
            ok(i(r) == 'Di là' and aperto(pg) and 'Cambiato su un altro dispositivo: «Di là» (titolo). Ricontrolla, poi salva.' in avviso(pg), 'F3 %s, stesso campo: niente salvato, il foglio lo dice' % f, [r, avviso(pg)])
            if os.environ.get('FOTO') and cod == 'FI': pg.screenshot(path=os.path.join(os.environ['FOTO'], 'corso-%s.png' % f))
            if not aperto(pg): pg.context.close(); continue
            ok(titolo(pg).input_value() == 'Di là', 'F3 %s: si vede com’è ora' % f, titolo(pg).input_value()); titolo(pg).fill('Deciso qui'); r = salva(pg); ok(i(r) == 'Deciso qui', 'F3 %s: il secondo «Salva» vale' % f, r); pg.context.close()
        # F3, due campi (rilievo di D su 166aecba): il conflitto è su uno; ciò che è cambiato solo di là si vede subito, e il secondo «Salva» senza toccare niente non lo riporta indietro
        GIORNO = '.foglio input[type=date]'; PAG = '.foglio input[placeholder^="es. 12-18"]'
        for f, campo, qui, cambia, visti, i, atteso in (
            ('corso', '.foglio .titolo-grande', 'Di qua', "p.titolo = 'Di là'; p.descrizione = 'Descritto altrove'; m.nome = 'Rinominata';", {'.foglio .titolo-grande': 'Di là'}, lambda r: [r['t'], r['d'], r['m'][0][1]], ['Di là', 'Descritto altrove', 'Rinominata']),
            ('argomento', GIORNO, '2027-01-11', "s.data = '2027-01-20'; s.titolo = 'Titolo di là';", {'.foglio .titolo-grande': 'Titolo di là', GIORNO: '2027-01-20'}, lambda r: r['a'][0][1:], ['Titolo di là', '2027-01-20']),
            ('scheda', PAG, '7-8', "Object.assign(s.microstep[0].schede[0], { pagine: '3-4', titolo: 'Titolo di là', tipo: 'R', file: { id: 'f1', nome: 'Altrove.pdf' } });", {'.foglio .titolo-grande': 'Titolo di là', PAG: '3-4', '.foglio select': 'R'}, lambda r: [r['s'][0], r['f']], [['Titolo di là', '3-4'], ['R', 'Altrove.pdf']])):
            pg = apri(c, f); pg.locator(campo).first.fill(qui); altrove(pg, cambia); r = salva(pg, False); v = {k: pg.locator(k).first.input_value() for k in visti} if aperto(pg) else None
            ok(v == visti and i(r) == atteso, 'F3 %s, due campi: dopo l’avviso il foglio mostra tutto com’è ora' % f, [v, r]); r = salva(pg); ok(i(r) == atteso, 'F3 %s, due campi: il secondo «Salva» senza toccare niente non riporta indietro niente' % f, r); pg.context.close()
        pg = apri(c, 'argomento', 'Titolo di qui'); pg.locator(GIORNO).fill('2027-01-11'); altrove(pg, "s.data = '2027-01-20';"); salva(pg, False); r = salva(pg); ok(r['a'][0][1:] == ['Titolo di qui', '2027-01-20'], 'F3 argomento: ciò che ho scritto qui e non è in conflitto resta scritto', r['a']); pg.context.close()
        # F4
        pg = apri(c, 'nuovo argomento', 'Nuovo qui'); altrove(pg, ALTRO_ARG); r = salva(pg); ok([x[1] for x in r['a']] == [arg, 'Altrove', 'Nuovo qui'] and len({x[0] for x in r['a']}) == 3, 'F4 un argomento nuovo per parte: tutti e due, con codici diversi', r['a']); pg.context.close()
        pg = apri(c, 'corso'); k = pg.locator('.foglio input[placeholder^="+ Materia"]'); k.fill('Anatomia'); k.press('Enter'); mio = pg.evaluate("() => nuovoCodice('Anatomia')"); altrove(pg, "p.materie.push({ m: '%s', nome: 'Antropologia', libro: '', sottostep: [] });" % mio); r = salva(pg)
        ok({'Antropologia', 'Anatomia'} <= {x[1] for x in r['m']} and len({x[0] for x in r['m']}) == len(r['m']) == 4, 'F4 una materia nuova per parte con lo stesso codice: tutte e due, codici diversi', r['m'])
        ok(pg.evaluate("ms => ms.every(([k, n]) => n === 'Antropologia' || Stato.prendi('mat-' + k)?.nome === n)", r['m']), 'F4 il record della materia ha il codice nuovo', pg.evaluate("() => Stato.tutti('materia').map(m => [m.codice, m.nome])")); pg.context.close()
        pg = apri(c, 'corso'); pg.get_by_label('Togli materia').last.click(); altrove(pg, "p.materie[1].sottostep.push({ ...JSON.parse(JSON.stringify(s)), k: 'ZZ1.1' });"); r = salva(pg, False); ok('Zoologia' in [x[1] for x in r['m']] and 'Prima togli gli argomenti di questa materia.' in avviso(pg), 'F4 materia tolta qui e riempita altrove: resta', [r, avviso(pg)]); pg.context.close()
        # F5 (rilievo di D, K-01): due argomenti con la stessa chiave, dati di prima. Si lavora su quello aperto, mai sull'altro
        DOPPIO = "const d = JSON.parse(JSON.stringify(s)); d.titolo = 'Doppio'; d.microstep[0].schede = []; m.sottostep.push(d); "; ARGS = lambda r: [x[1:] for x in r['a']]
        def doppio(foglio=None):
            pg = apri(c, 'argomento'); pg.keyboard.press('Escape'); pg.locator('.foglio').wait_for(state='detached'); altrove(pg, DOPPIO); pg.evaluate('() => { ' + P + (foglio or 'editorSottostep(p, m, m.sottostep[1])') + '; }'); titolo(pg).wait_for(); return pg
        pg = doppio(); titolo(pg).fill('Doppio mio'); pg.locator(GIORNO).fill('2027-01-11'); r = salva(pg, False); ok(ARGS(r) == [[arg, ''], ['Doppio mio', '2027-01-11']] and not aperto(pg), 'F5 chiave doppia: titolo e giorno vanno sull’argomento aperto', r['a']); pg.context.close()
        pg = doppio(); altrove(pg, "m.sottostep[1].titolo = 'Doppio di là';"); r = elimina(pg); ok(ARGS(r) == [[arg, '']], 'F5 chiave doppia, rinominato altrove: «Elimina» toglie quello, non il primo', r['a']); pg.context.close()
        pg = doppio(); altrove(pg, "m.sottostep.splice(1, 1);"); titolo(pg).fill('Doppio mio'); r = salva(pg, False); ok(ARGS(r) == [[arg, '']] and VIA['argomento'] in avviso(pg), 'F5 chiave doppia, eliminato altrove: il primo non si tocca, il foglio lo dice', [r['a'], avviso(pg)]); pg.context.close()
        pg = doppio(); altrove(pg, "m.sottostep[0].titolo = 'Uno'; m.sottostep[1].titolo = 'Due';"); titolo(pg).fill('Doppio mio'); r = salva(pg, False); ok(ARGS(r) == [['Uno', ''], ['Due', '']] and 'Cambiato su un altro dispositivo: «Doppio»' in avviso(pg), 'F5 chiave doppia, rinominati tutti e due altrove: non si sa quale sia, non si salva', [r['a'], avviso(pg)]); pg.context.close()
        pg = doppio('editorSchedaPropria(p, m, m.sottostep[1])'); titolo(pg).fill('Nuova'); salva(pg); r = pg.evaluate("() => Stato.prendi('pk-corso-p').contenuto.materie[0].sottostep.map(s => s.microstep[0].schede.map(x => x.titolo))"); ok(r == [[sch], ['Nuova']], 'F5 chiave doppia: la scheda nuova va nell’argomento aperto', r); pg.context.close()
        # F6 «Annulla» di «Elimina argomento»: altrove ne è nato uno con la stessa chiave. Chi torna tiene la sua (memoria, appunti e mazzi la seguono), l'altro ne prende una nuova; le schede tengono il loro id
        pg = apri(c, 'argomento'); pg.evaluate("k => { Stato.salva({ id: 'mem-sub-' + k, type: 'memoria', updatedAt: 0, er: 'sub:' + k, d: 5, s: 3, due: '2027-01-10', ultimo: '2026-12-20', n: 1, log: [] }, true); Stato.salva({ id: 'ap-1', type: 'appunto', updatedAt: 0, titolo: 'A', testo: '', sub: k }, true); }", cod + '1.1'); elimina(pg)
        altrove(pg, "m.sottostep.push({ k: m.m + '1.1', n: '1.1', titolo: 'Nato altrove', posizione: '', microstep: [{ n: '1.1.1', schede: [{ id: 'sk-la', k: 1, n: 1, titolo: 'Sua', tipo: 'P', problemi: false, pagine: '', quizFile: '' }] }] });"); pg.evaluate("() => Studio.segna('sk-la', { fatta: true, punteggio: 80 })"); DUE = "k => Stato.prendi('mem-sub-' + k)?.due"; due = pg.evaluate(DUE, cod + '1.1'); pg.locator('.avviso-azione', has_text='Annulla').last.click(); r = pg.evaluate(ORA)
        ok([x[:2] for x in r['a']] == [[cod + '1.1', arg], [cod + '1.2', 'Nato altrove']], 'F6 restano tutti e due, con chiavi diverse', r['a'])
        r = pg.evaluate("k => { const t = trovaScheda('sk-la'); return [t?.k, t?.mi?.n || t?.micro, Studio.prog('sk-la')?.punteggio, Stato.prendi('mem-sub-' + k)?.due, Stato.prendi('ap-1')?.sub]; }", cod + '1.1'); ok(r == [cod + '1.2', '1.2.1', 80, due, cod + '1.1'], 'F6 il punteggio segue la scheda del nuovo; memoria e appunti restano a chi è tornato', [r, due]); pg.context.close()
        # F7 (25/12): i fogli stanno in editor-scheda.js. Se il file non si scarica l'avviso lo dice, e «Riprova» apre lo stesso foglio
        for f, js in (('corso', APRI['corso']), ('argomento', APRI['argomento']), ('scheda', APRI['scheda'])):
            x = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', reduced_motion='reduce'); chiudi_rete(x, forza=True); pg = x.new_page(); pg.on('pageerror', lambda e: err.append('pageerror ' + str(e)) or print(' FAIL pageerror', e)); giu = [1]
            pg.route('**/editor-scheda.js*', lambda r: r.abort() if giu else r.fallback()); pg.goto(BASE + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate(CORSO, c); pg.evaluate('() => { ' + P + js + '; }'); t = pg.locator('#avvisi button', has_text='Riprova'); t.wait_for(); s = avviso(pg)
            t.click(); t.wait_for(); ok(pg.locator('.foglio').count() == 0 and 'Serve la connessione la prima volta.' in s, 'F7 %s, il file non si scarica: lo dice, anche al secondo giro (%s)' % (f, ' '.join(s.split())), s)
            giu.clear(); t.last.click(); titolo(pg).wait_for(); ok(titolo(pg).input_value() in (n, arg, sch), 'F7 %s: tornata la rete, «Riprova» apre lo stesso foglio' % f, titolo(pg).input_value()); x.close()
    # un argomento importato sta in un record suo (innesto), non nel corso
    INN = """() => Stato.salva({ id: 'inn-FI7.1', type: 'innesto', updatedAt: 0, k: 'FI7.1', cod: 'FI', nome: 'Fisica', titolo: 'Onde', corso: 'corso-p', piano: '', data: '2027-01-10', banche: [], sub: { k: 'FI7.1', n: '7.1', titolo: 'Onde', posizione: '', microstep: [{ n: '7.1.1', schede: [] }] } }, true)"""
    LA = "f => { const r = JSON.parse(JSON.stringify(Stato.rec.get('inn-FI7.1'))); r.updatedAt = Date.now() + 5; if (f === 'via') r.deleted = true; else r.data = f; Stato.unisci([r], 'unisci', true); }"
    for f in ('2027-02-02', 'via'):
        pg = apri(['Corso di fisica', 'FI', 'Fisica', 'Moto', 'Quiz uno'], 'corso'); pg.locator('.foglio-testa button', has_text='Annulla').click(); pg.locator('.foglio').wait_for(state='detached'); pg.evaluate(INN)
        pg.evaluate("() => { const p = Studio.pkStep().find(x => x.id === 'corso-p'), m = p.materie[0]; editorSottostep(p, m, m.sottostep.find(s => s.k === 'FI7.1')); }"); titolo(pg).fill('Onde e suono'); pg.evaluate(LA, f); salva(pg, f != 'via'); r = pg.evaluate("() => { const x = Stato.prendi('inn-FI7.1'); return x ? [x.titolo, x.data] : null; }")
        ok(r == (None if f == 'via' else ['Onde e suono', f]) and (f != 'via' or VIA['argomento'] in avviso(pg)), 'argomento importato, %s: %s' % (('eliminato altrove', 'non torna') if f == 'via' else ('giorno cambiato altrove', 'titolo di qui, giorno di là')), [r, avviso(pg)]); pg.context.close()
    b.close()
srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
raise SystemExit(1 if err else 0)
