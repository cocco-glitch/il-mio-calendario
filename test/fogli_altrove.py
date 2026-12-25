"""25/12/2026 (famiglia «copia vecchia riscritta», rilievo di D): i fogli di un solo record e gli «Annulla» riscrivevano la copia presa all'apertura. Se intanto il record cambia o
viene eliminato su un altro dispositivo, ora si salva solo ciò che è scritto qui. Dai pulsanti, 360 px, due corsi inventati (IT, EN), rete chiusa.
- G1 campo diverso cambiato altrove: restano tutti e due; G2 eliminato altrove: non torna, il foglio resta aperto e lo dice;
- G3 stesso campo: niente salvato, il foglio si riapre com'è ora, è «da salvare», e il secondo «Salva» vale;
- G4 evento di una serie: «Tutta la serie» e «Solo questo evento», anche con l'ora spostata qui;
- G5 «Metodi di studio» non riporta indietro le altre impostazioni; G6 categoria;
- G7 «Annulla» di un promemoria fatto e del risultato di un quiz (progresso, domande, memoria, padronanza, flashcard); G8 senza cambi da altrove torna tutto com'era;
- G9 indice di un libro, il suo «Annulla» e il foglio «Pagine» del Quiz. Le carte sostituite sono in carte_sostituite.py.
Uso: python3 test/fogli_altrove.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, ai_libri

ns = {}; s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bib_indice.py'), encoding='utf-8').read(); exec(s[s.index('def pdf('):s.index('CON = pdf(')], ns); PDF = bytes(ns['pdf']([['Pagina %d' % k, str(k)] for k in range(1, 13)]))
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m, dato=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → %s' % str(dato)[:300]))
    if not c: err.append(m)
SAL = "l => { for (const r of l) Stato.salva({ updatedAt: 0, ...r }, true); }"
ALTROVE = """([id, c]) => { const r = JSON.parse(JSON.stringify(Stato.rec.get(id))); r.updatedAt = Math.max(Date.now(), r.updatedAt) + 5; if (c === 'via') r.deleted = true; else Object.assign(r, c);
  if (r.mt) { if (c !== 'via') for (const k of Object.keys(c)) r.mt[k] = r.updatedAt; r.mt['*'] = r.updatedAt; } Stato.unisci([r], 'unisci', true); }"""
ORA = "id => { const r = Stato.rec.get(id); return !r || r.deleted ? null : JSON.parse(JSON.stringify(r)); }"
G, IERI = '2027-01-11', '2026-12-20'   # un lunedì

with sync_playwright() as pw:
    b = pw.chromium.launch()
    def pagina(rec):
        x = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome', reduced_motion='reduce'); chiudi_rete(x, forza=True); pg = x.new_page(); pg.on('pageerror', lambda e: err.append('pageerror ' + str(e)) or print(' FAIL pageerror', e))
        pg.clock.install(time='2026-12-25T09:00:00+01:00'); pg.set_default_timeout(8000); pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); pg.evaluate("() => document.querySelectorAll('.aiuto').forEach(x => x.remove())"); pg.evaluate(SAL, rec); return pg
    avviso = lambda pg: ' '.join(pg.locator('#avvisi').all_inner_texts())
    def detto(pg, frase):
        try: pg.wait_for_function("f => document.getElementById('avvisi').textContent.includes(f)", arg=frase, timeout=4000); return True
        except Exception: return False
    aperti = lambda pg: pg.locator('.foglio').count()
    altrove = lambda pg, id, c: pg.evaluate(ALTROVE, [id, c])
    ora = lambda pg, id: pg.evaluate(ORA, id)
    salva = lambda pg: pg.locator('.foglio-testa button', has_text='Salva').last.click()
    def chiuso(pg): pg.locator('.foglio').wait_for(state='detached')
    CONF = 'Ricontrolla, poi salva.'

    def foglio(nome, rec, apri, campo, k, altro, via, extra=(), id=None, scrivi=None, valore=None):
        """`campo` = il campo che scrivo qui (nome `k`), `altro` = ciò che cambia altrove in un campo diverso."""
        id = id or rec['id']; tutti = [*extra, rec]; mio = lambda pg, t: (scrivi or (lambda pg, t: pg.locator(campo).first.fill(t)))(pg, t); val = valore or (lambda r: r.get(k))
        def via_(): pg = pagina(tutti); apri(pg); pg.locator('.foglio').wait_for(); return pg
        pg = via_(); mio(pg, 'Scritto qui'); altrove(pg, id, altro); salva(pg); chiuso(pg); r = ora(pg, id) or {}; ok(val(r) == 'Scritto qui' and all(r.get(x) == y for x, y in altro.items()), 'G1 %s: resta ciò che è scritto qui e ciò che arriva' % nome, r); pg.context.close()
        pg = via_(); mio(pg, 'Scritto qui'); altrove(pg, id, 'via'); salva(pg); s = detto(pg, via); ok(ora(pg, id) is None and aperti(pg) == 1 and s, 'G2 %s eliminato altrove: non torna, il foglio lo dice' % nome, [ora(pg, id), aperti(pg), avviso(pg)]); pg.context.close()
        return via_, mio, val, altro
    def stesso(nome, via_, mio, val, altro, id, la, campo):
        pg = via_(); mio(pg, 'Scritto qui'); altrove(pg, id, {**altro, **la}); salva(pg); s = detto(pg, CONF); r = ora(pg, id) or {}
        ok(val(r) == 'Di là' and s and aperti(pg) == 1, 'G3 %s, stesso campo: niente salvato, il foglio lo dice' % nome, [val(r), avviso(pg), aperti(pg)])
        if not s: pg.context.close(); return
        ok(pg.locator(campo).first.input_value() == 'Di là', 'G3 %s: si riapre com’è ora' % nome, pg.locator(campo).first.input_value())
        pg.keyboard.press('Escape'); q = pg.locator('dialog[open]', has_text='Salvare le modifiche?'); q.wait_for(); q.locator('button', has_text='Annulla').or_(q.locator('button').last).last.press('Escape'); q.wait_for(state='detached')
        mio(pg, 'Deciso qui'); salva(pg); chiuso(pg); r = ora(pg, id) or {}; ok(val(r) == 'Deciso qui' and all(r.get(x) == y for x, y in altro.items()), 'G3 %s: il secondo «Salva» vale, e gli altri campi cambiati di là restano' % nome, r); pg.context.close()
    TIT = '.foglio .titolo-grande'

    for lingua, corso, cod, q, giusta in (('IT', 'Fisica', 'QF', 'La forza è ……', 'massa'), ('EN', 'Contract law', 'QL', 'An offer is ……', 'promise')):
        print(corso); sch = cod + '-1'
        PK = {'id': 'pk-c1', 'type': 'pacchetto', 'contenuto': {'formato': 'pacchetto-studio', 'tipo': 'step', 'id': 'c1', 'step': 1000, 'titolo': corso, 'aggiornato': IERI, 'proprio': True, 'risorse': {'libri': {}, 'quiz': {}}, 'materie': [{'m': cod, 'nome': corso, 'libro': '', 'sottostep': [{'k': cod + '1.1', 'n': '1.1', 'titolo': 'Uno', 'posizione': '', 'microstep': [{'n': '1.1.1', 'schede': [{'id': sch, 'k': 1, 'n': 1, 'titolo': 'Uno', 'tipo': 'P', 'problemi': False, 'pagine': '1-9', 'quizFile': ''}]}]}]}]}}
        EV = {'id': 'ev1', 'type': 'evento', 'titolo': corso, 'inizio': G + 'T09:00', 'fine': G + 'T10:00', 'tuttoIlGiorno': False, 'promemoria': [], 'checklist': []}
        f = foglio('evento', EV, lambda pg: pg.evaluate("() => { const e = Stato.prendi('ev1'); apriEvento(e, { ev: e, inizio: daDt(e.inizio), fine: daDt(e.fine), chiave: e.inizio.slice(0, 10) }); }"), TIT, 'titolo', {'luogo': 'Aula 3', 'inizio': G + 'T11:00', 'fine': G + 'T12:00'}, 'Questo evento non c’è più'); stesso('evento', *f, 'ev1', {'titolo': 'Di là'}, TIT)
        TK = {'id': 't1', 'type': 'task', 'titolo': corso, 'priorita': 0, 'fatto': False, 'scadenza': G}
        f = foglio('promemoria', TK, lambda pg: pg.evaluate("() => apriTask(Stato.prendi('t1'))"), TIT, 'titolo', {'note': 'altrove', 'fatto': True}, 'Questo promemoria non c’è più'); stesso('promemoria', *f, 't1', {'titolo': 'Di là'}, TIT)
        ES = {'id': 'esame-1', 'type': 'esame', 'nome': corso, 'data': G}
        f = foglio('esame', ES, lambda pg: pg.evaluate("() => editorEsame(Stato.prendi('esame-1'))"), TIT, 'nome', {'ora': '11:00', 'nota': 'Aula 2'}, 'Questo esame non c’è più'); stesso('esame', *f, 'esame-1', {'nome': 'Di là'}, TIT)
        MZ = {'id': 'mz1', 'type': 'mazzo', 'nome': 'M'}; CA = {'id': 'ca1', 'type': 'carta', 'mazzo': 'mz1', 'f': 'fronte', 'r': 'retro', 'tipo': 'base'}; AREA = '.foglio textarea'
        f = foglio('flashcard', CA, lambda pg: pg.evaluate("() => editorCarta('mz1', Stato.prendi('ca1'))"), AREA, 'f', {'r': 'altrove', 'inversa': True}, 'Questa flashcard non c’è più', [MZ]); stesso('flashcard', *f, 'ca1', {'f': 'Di là'}, AREA)
        CAMPI = {'t': 'fill', 'lv': 'Completamento', 'q': q, 'a': [giusta], 'show': giusta, 'e': ['passo'], 'ew': []}; MQ = {'id': 'mq-d1', 'type': 'modq', 'qid': 'd1', 'sk': sch, 'nuova': True, 'campi': CAMPI}
        dom = lambda pg: pg.evaluate("sk => { const r = Stato.prendi('mq-d1'); Editor.con(() => Editor.apri({ ...r.campi, id: 'd1', sk, nuova: true, mod: true }, sk, () => 0)); }", sch); scr = lambda pg, t: pg.locator(AREA).first.fill(t + ' ……'); val = lambda r: ((r.get('campi') or {}).get('q') or '').replace(' ……', '')
        pg = pagina([PK, MQ]); dom(pg); pg.locator('.foglio').wait_for(); scr(pg, 'Scritto qui'); altrove(pg, 'mq-d1', {'campi': {**CAMPI, 'e': ['altro', 'passo'], 'a': [giusta, 'altro']}}); salva(pg); chiuso(pg); r = ora(pg, 'mq-d1')['campi']; ok(r['q'] == 'Scritto qui ……' and r['e'] == ['altro', 'passo'] and r['a'] == [giusta, 'altro'], 'G1 domanda: resta ciò che è scritto qui e ciò che arriva', r); pg.context.close()
        pg = pagina([PK, MQ]); dom(pg); pg.locator('.foglio').wait_for(); scr(pg, 'Scritto qui'); altrove(pg, 'mq-d1', 'via'); salva(pg); s = detto(pg, 'Questa domanda non c’è più'); ok(ora(pg, 'mq-d1') is None and s and aperti(pg) == 1, 'G2 domanda creata da me ed eliminata altrove: non torna, il foglio lo dice', [ora(pg, 'mq-d1'), avviso(pg)]); pg.context.close()
        pg = pagina([PK, MQ]); dom(pg); pg.locator('.foglio').wait_for(); scr(pg, 'Scritto qui'); altrove(pg, 'mq-d1', {'campi': {**CAMPI, 'q': 'Di là ……'}}); salva(pg); s = detto(pg, CONF); ok(val(ora(pg, 'mq-d1')) == 'Di là' and s, 'G3 domanda, stesso campo: niente salvato, il foglio lo dice', [ora(pg, 'mq-d1')['campi'], avviso(pg)])
        if s: scr(pg, 'Deciso qui'); salva(pg); chiuso(pg); ok(val(ora(pg, 'mq-d1')) == 'Deciso qui', 'G3 domanda: il secondo «Salva» vale', ora(pg, 'mq-d1'))
        pg.context.close()
        # G3, due conflitti di fila (il primo sulla domanda, il secondo sulla correzione): la risposta mostrata, scritta solo qui, non si perde
        MOSTRA, PASSI = '.foglio input[placeholder^="Risposta da"]', '.foglio textarea[placeholder^="Correzione"]'; pg = pagina([PK, MQ]); dom(pg); pg.locator('.foglio').wait_for(); scr(pg, 'Scritto qui'); pg.locator(MOSTRA).fill('mia'); altrove(pg, 'mq-d1', {'campi': {**CAMPI, 'q': 'Di là ……'}}); salva(pg); detto(pg, CONF); pg.wait_for_function("() => document.querySelector('.foglio textarea')?.value.startsWith('Di là')")
        pg.locator(PASSI).fill('passo mio'); altrove(pg, 'mq-d1', {'campi': {**CAMPI, 'q': 'Di là ……', 'e': 'passo di là'}}); salva(pg); pg.wait_for_function("() => [...document.querySelectorAll('.foglio textarea')].some(x => x.value === 'passo di là')"); salva(pg); chiuso(pg); r = ora(pg, 'mq-d1')['campi']
        ok([r['q'], r['show'], r['e']] == ['Di là ……', 'mia', 'passo di là'], 'G3 domanda, due conflitti di fila: ciò che è scritto solo qui non si perde', r); pg.context.close()
        # G9 PDF nuovo dalla scheda (fonti): mentre si leggono le etichette delle pagine, il libro cambia o si elimina altrove
        for via in (0, 1):
            pg = pagina([PK]); pg.evaluate("async ([sk, via]) => { await caricaFontiStudio(); await caricaChunk('pdf-pezzi.js', () => typeof PdfPezzi !== 'undefined'); PdfPezzi.con = async () => { const l = Stato.tutti('libro')[0], r = JSON.parse(JSON.stringify(Stato.rec.get(l.id))); window.__id = l.id; r.updatedAt = Math.max(Date.now(), r.updatedAt) + 5; if (via) r.deleted = true; else r.nome = 'Nome di là'; Stato.unisci([r], 'unisci', true); return { fonte: 'auto-etichette', affidabilita: 'esatta', tratti: [{ pdfDa: 1, pdfA: 12, stampDa: 1 }] }; }; const t = trovaScheda(sk); FontiStudioUI.apri(t.pk, t.m, t.micro, t.s); }", [sch, via])
            pg.get_by_label('Scegli il PDF da studiare').set_input_files({'name': 'Dispensa.pdf', 'mimeType': 'application/pdf', 'buffer': PDF}); pg.wait_for_function("via => window.__id && (via ? /non c’è più/.test(document.getElementById('avvisi').textContent) || Stato.prendi(__id) : Stato.prendi(__id)?.mappa)", arg=via, timeout=30000); r = pg.evaluate("() => { const l = Stato.prendi(__id); return l ? [l.nome, !!l.mappa] : null; }")
            ok(r == (None if via else ['Nome di là', True]), 'G9 PDF nuovo dalla scheda, libro %s mentre si legge: %s' % (('eliminato altrove', 'non torna') if via else ('rinominato altrove', 'il nome resta e la mappa c’è')), [r, avviso(pg)]); pg.context.close()
        EE = {'id': 'ee-1', 'type': 'esitoesame', 'chiave': 'esame-1', 'chiavi': ['esame-1'], 'data': IERI, 'nome': corso, 'materie': [], 'stato': 'fatto', 'usciti': [], 'difficolta': []}; E0 = {**ES, 'data': IERI}
        def esito(pg): pg.evaluate("d => conEsito(x => x.apri(esamiTutti().find(e => e.data === d), true))", IERI); pg.locator('.esito').wait_for()
        for che in ({'pronto': 3}, 'via'):
            pg = pagina([E0, EE]); esito(pg); pg.locator('.esito .chip', has_text='Non superato').click(); altrove(pg, 'ee-1', che); salva(pg)
            if che == 'via': s = detto(pg, 'Questo questionario non c’è più'); ok(ora(pg, 'ee-1') is None and s, 'G2 questionario eliminato altrove: non torna, il foglio lo dice', [ora(pg, 'ee-1'), avviso(pg)])
            else: chiuso(pg); r = ora(pg, 'ee-1'); ok(r['voto'] == 'no' and r.get('pronto') == 3, 'G1 questionario: voto di qui, risposta di là', r)
            pg.context.close()
        # G4
        SE = {**EV, 'rrule': {'freq': 'W', 'interval': 1}}
        def serie(pg): pg.evaluate("() => { const e = Stato.prendi('ev1'); apriEvento(e, { ev: e, inizio: daDt(e.inizio), fine: daDt(e.fine), chiave: e.inizio.slice(0, 10) }); }"); pg.locator(TIT).fill('Scritto qui'); pg.locator('.foglio input[type=time]').first.fill('10:00'); pg.locator('.foglio input[type=time]').first.dispatch_event('change')
        def scegli(pg, t): salva(pg); pg.locator('dialog[open] button', has_text=t).last.click()
        for t in ('Tutta la serie', 'Solo questo evento'):
            pg = pagina([SE]); serie(pg); altrove(pg, 'ev1', {'luogo': 'Aula 3'}); scegli(pg, t); chiuso(pg); l = pg.evaluate("() => Stato.tutti('evento').map(e => [e.titolo, e.luogo || '', e.inizio.slice(11), !!e.rrule, (e.exdate || []).length])")
            ok(sorted(l) == sorted([['Scritto qui', 'Aula 3', '10:00', True, 0]] if t[0] == 'T' else [[corso, 'Aula 3', '09:00', True, 1], ['Scritto qui', 'Aula 3', '10:00', False, 0]]), 'G4 «%s»: titolo e ora di qui, luogo di là' % t, l); pg.context.close()
            pg = pagina([SE]); serie(pg); altrove(pg, 'ev1', 'via'); scegli(pg, t); s = detto(pg, 'Questo evento non c’è più'); ok(pg.evaluate("() => Stato.tutti('evento').length") == 0 and s and aperti(pg) == 1, 'G4 «%s», serie eliminata altrove: avvisa, niente errore' % t, avviso(pg)); pg.context.close()
        pg = pagina([SE]); serie(pg); altrove(pg, 'ev1', {'titolo': 'Di là'}); scegli(pg, 'Tutta la serie'); s = detto(pg, CONF); ok(s and pg.locator(TIT).input_value() == 'Di là' and pg.locator('.foglio input[type=time]').first.input_value() == '10:00', 'G4 serie, stesso campo: si riapre com’è ora, l’ora scritta qui resta', avviso(pg)); pg.context.close()
        # G5
        pg = pagina([]); pg.evaluate("() => caricaMotoreStudio()"); pg.evaluate("() => { Stato.salva(imp(), true); StudiaOraUI.preferenze(); }"); pg.locator('.foglio').wait_for(); pg.locator('.foglio .chip', has_text='Mai').click(); altrove(pg, pg.evaluate('() => imp().id'), {'modoAppunti': 'altrove', 'scala': 1.25}); salva(pg); chiuso(pg); r = pg.evaluate("() => [imp().carteAuto, imp().modoAppunti, imp().scala]"); ok(r == ['mai', 'altrove', 1.25], 'G5 Metodi di studio: scelta di qui, impostazioni di là', r); pg.context.close()
        # G6
        CAT = {'id': 'cat1', 'type': 'categoria', 'nome': 'Sport', 'colore': '#ff0000', 'visibile': True, 'ordine': 50}
        for che in ({'colore': '#0000ff'}, {'nome': 'Di là'}, 'via'):
            pg = pagina([CAT]); pg.evaluate("() => { UI.scheda = 'altro'; UI.altroSez = 'calendario'; disegna(); }"); pg.locator('.cat-voce', has_text='Sport').click(); pg.locator('.foglio').wait_for(); altrove(pg, 'cat1', che); i = pg.locator('.foglio input[type=text]'); i.fill('Scritto qui'); i.press('Tab'); r = ora(pg, 'cat1')
            if che == 'via': ok(r is None and detto(pg, 'Questa categoria non c’è più'), 'G6 categoria eliminata altrove: non torna, l’app lo dice', [r, avviso(pg)])
            elif 'nome' in che: ok(r['nome'] == 'Di là' and i.input_value() == 'Di là' and detto(pg, CONF), 'G6 categoria, stesso campo: si vede com’è ora', [r, avviso(pg)])
            else: ok(r['nome'] == 'Scritto qui' and r['colore'] == '#0000ff', 'G6 categoria: nome di qui, colore di là', r)
            pg.context.close()
        # G7, G8
        annulla = lambda pg: pg.locator('.avviso-azione', has_text='Annulla').last.click()
        for rr in ({}, {'rrule': {'freq': 'W', 'interval': 1}}):
            for che in (None, {'note': 'altrove'}, 'via'):
                T = {**TK, **rr}; pg = pagina([T]); pg.evaluate("() => spuntaTask(Stato.prendi('t1'))"); pg.locator('.avviso-azione').last.wait_for(); m = ora(pg, 't1')
                if che: altrove(pg, 't1', che)
                annulla(pg); r = ora(pg, 't1'); nome = 'promemoria%s' % (' ricorrente' if rr else '')
                if che == 'via': ok(r is None and detto(pg, 'Questo promemoria non c’è più'), 'G7 «Annulla» di un %s eliminato altrove: non torna' % nome, [r, avviso(pg)])
                else: ok((m['fatto'], m['scadenza']) != (False, G) == (r['fatto'], r['scadenza']) and r.get('note') == (che or {}).get('note'), '%s «Annulla» di un %s: torna da fare%s' % ('G7' if che else 'G8', nome, ', la nota di là resta' if che else ''), r)
                pg.context.close()
        did = pagina([]); dom_id = did.evaluate("([s, q]) => 'dom-' + impronta(s + '|' + q.toLowerCase())", [sch, q]); did.context.close()
        DO = {'id': dom_id, 'type': 'domanda', 'schedaId': sch, 'titolo': 'x', 'q': q, 'giusta': giusta, 'volte': 1, 'giuste': 0, 'ultima': IERI, 'esito': 'sbagliata'}; PR = {'id': 'prog-' + sch, 'type': 'progresso', 'fatta': False, 'nota': 'prima'}
        QUIZ = """async ([sk, q, a]) => { await caricaMotoreStudio(); window.annulla = Cattura.salva(sk, { imc: 'quiz-risultato', pct: 50, giuste: 1, totale: 2, errori: false, debole: null, livelli: [], sbagliate: [[q, a, 'perché']], focus: 'Alfa; Beta',
          dettagli: [{ id: q, q, ok: false, giusta: a, spieg: 'perché', concetto: 'Alfa', lv: 'Completamento' }, { q: 'due', ok: true, giusta: 'x', concetto: 'Beta', lv: 'Completamento' }] }); }"""
        STATO = "() => Stato.esporta().filter(r => !r.deleted && ['progresso', 'domanda', 'memoria', 'carta'].includes(r.type)).map(r => [r.id, UnioneCampi.testo({ ...r, updatedAt: 0, mt: 0, np: 0, acc: 0 })]).sort()"
        for prima in ([], [PR, DO]):
            pg = pagina([PK, MZ, *prima]); s0 = pg.evaluate(STATO); pg.evaluate(QUIZ, [sch, q, giusta]); pg.wait_for_function("() => Stato.esporta().some(r => r.id.startsWith('mem-con-'))"); s1 = pg.evaluate(STATO); mem = [x[0] for x in s1 if x[0].startswith('mem-con-')]
            pg.evaluate('() => window.annulla()'); s2 = pg.evaluate(STATO); ok(s1 != s0 == s2 and mem and detto(pg, 'Annullato: risultato non salvato.'), 'G8 «Annulla» di un quiz, %s: tutto com’era' % ('con dati di prima' if prima else 'il primo'), [x for x in s2 if x not in s0]); pg.context.close()
        for id, che, atteso, nome in ((PR['id'], {'nota': 'altrove'}, {'fatta': False, 'nota': 'altrove\nprima'}, 'nota della scheda cambiata altrove: resta (unita alla mia, come alla sincronizzazione), il resto torna'), (PR['id'], 'via', None, 'progresso eliminato altrove: non torna'), (dom_id, {'giuste': 5, 'esito': 'giusta'}, {'giuste': 5, 'esito': 'giusta'}, 'domanda cambiata altrove: resta com’è'),
                                      (dom_id, 'via', None, 'domanda eliminata altrove: non torna'), ('con', {'d': 9}, {'d': 9}, 'padronanza cambiata altrove: resta com’è'), ('con', 'via', None, 'padronanza eliminata altrove: non torna')):
            pg = pagina([PK, MZ, PR, DO]); pg.evaluate(QUIZ, [sch, q, giusta]); pg.wait_for_function("() => Stato.esporta().some(r => r.id.startsWith('mem-con-'))"); x = pg.evaluate("() => Stato.esporta().find(r => r.id.startsWith('mem-con-')).id") if id == 'con' else id
            altrove(pg, x, che); pg.evaluate('() => window.annulla()'); r = ora(pg, x); ok((r is None) if atteso is None else r is not None and all(r.get(k) == v for k, v in atteso.items()), 'G7 «Annulla» di un quiz, ' + nome, r); pg.context.close()
        # G7: memoria dell'argomento e flashcard aggiornate dal quiz
        SUB = 'mem-sub-' + cod + '1.1'; CARTE = "() => Stato.tutti('carta').map(c => [c.id, (c.origine?.domande || []).length])"
        for che, atteso in ((None, lambda r: r is None), ({'due': '2027-05-05'}, lambda r: r and r['due'] == '2027-05-05'), ('via', lambda r: r is None)):
            pg = pagina([PK]); pg.evaluate("async sk => { await caricaMotoreStudio(); window.annulla = Cattura.salva(sk, { imc: 'quiz-risultato', pct: 95, giuste: 19, totale: 20, errori: false, debole: null, livelli: [], sbagliate: [], focus: '' }); }", sch); m = ora(pg, SUB)
            if che: altrove(pg, SUB, che)
            pg.evaluate('() => window.annulla()'); r = ora(pg, SUB); ok(m and atteso(r), '%s «Annulla» di un quiz, memoria dell’argomento %s' % ('G7' if che else 'G8', 'cambiata altrove: resta' if isinstance(che, dict) else 'eliminata altrove: non torna' if che else 'nata col quiz: se ne va'), [m, r]); pg.context.close()
        for che, atteso in ((None, lambda r: len(r['origine']['domande']) == 1), ({'r': 'altrove'}, lambda r: r['r'] == 'altrove'), ('via', lambda r: r is None)):
            pg = pagina([PK]); pg.evaluate("() => { imp().carteAuto = 'auto'; Stato.salva(imp(), true); }"); pg.evaluate(QUIZ, [sch, q, giusta]); pg.wait_for_function("() => Stato.tutti('carta').length"); x = pg.evaluate(CARTE)[0][0]; pg.evaluate(QUIZ, [sch, q + ' bis', giusta]); pg.wait_for_function("id => Stato.prendi(id).origine.domande.length > 1", arg=x)
            if che: altrove(pg, x, che)
            pg.evaluate('() => window.annulla()'); r = ora(pg, x); ok(atteso(r), '%s «Annulla» di un quiz, flashcard %s' % ('G7' if che else 'G8', 'cambiata altrove: resta' if isinstance(che, dict) else 'eliminata altrove: non torna' if che else 'aggiornata: com’era'), r); pg.context.close()
        # G9: indice di un libro («Correggi una pagina» e il suo «Annulla»), foglio «Pagine» del Quiz
        nl = 'Manuale ' + cod; IND = [{'capitolo': 'Uno', 'pagina': 5}, {'capitolo': 'Due', 'pagina': 20}, {'capitolo': 'Tre', 'pagina': 40}]; LIB = {'id': 'lib-x', 'type': 'libro', 'nome': nl, 'materia': corso, 'fonte': 'auto', 'pdf': [{'id': 'f1', 'nome': 'a.pdf', 'pagine': 90}], 'indice': IND}
        MAT = {'id': 'mat-' + cod, 'type': 'materia', 'codice': cod, 'nome': corso}; pag = lambda r: r and [x['pagina'] for x in r['indice']]; DILA = {'indice': [IND[0], IND[1], {'capitolo': 'Tre', 'pagina': 44}], 'autore': 'Di là'}
        def correggi(che, dopo=None, due='22'):
            pg = pagina([MAT, LIB]); pg.evaluate("() => vai('biblioteca')"); ai_libri(pg, nl); pg.locator('.bib-riga', has_text=nl).locator('.bib-apri').click(); pg.locator('.bib-dettaglio .segmenti button', has_text='Indice').click(); pg.locator('.bib-indice-menu').click(); pg.locator('.tendina-menu button', has_text='Correggi una pagina').first.click(); pg.locator('.bib-arg', has_text='Due').click(); pg.locator('dialog input').fill(due)
            if che: altrove(pg, 'lib-x', che)
            pg.locator('dialog[open] button', has_text='Salva').click(); pg.locator('dialog[open]').wait_for(state='detached')
            if dopo is not None:
                pg.wait_for_function("() => Stato.prendi('lib-x').indice[1].pagina === 22"); pg.locator('.bib-msg button', has_text='Annulla').wait_for()
                if dopo: altrove(pg, 'lib-x', dopo)
                pg.locator('.bib-msg button', has_text='Annulla').click(); pg.locator('.bib-msg button', has_text='Annulla').wait_for(state='detached')
            return pg
        pg = correggi(DILA); pg.wait_for_function("() => Stato.prendi('lib-x').indice[1].pagina === 22") if pag(ora(pg, 'lib-x')) != [5, 22, 44] else None; r = ora(pg, 'lib-x'); ok(pag(r) == [5, 22, 44], 'G9 «Correggi una pagina»: la mia voce, e quella corretta di là', pag(r)); pg.context.close()
        pg = correggi('via'); s = detto(pg, 'Questo libro non c’è più'); ok(ora(pg, 'lib-x') is None and s, 'G9 libro eliminato altrove col dialogo aperto: non torna, l’app lo dice', avviso(pg)); pg.context.close()
        pg = correggi({'indice': [IND[0], {'capitolo': 'Due', 'pagina': 30}, IND[2]]}); s = detto(pg, 'Cambiato su un altro dispositivo: «Due». Ricontrolla, poi salva.'); ok(pag(ora(pg, 'lib-x')) == [5, 30, 40] and s, 'G9 stessa voce corretta di là: resta, l’app lo dice', [pag(ora(pg, 'lib-x')), avviso(pg)]); pg.context.close()
        pg = correggi(None, {'indice': [IND[0], {'capitolo': 'Due', 'pagina': 22}, {'capitolo': 'Tre', 'pagina': 44}]}); s = detto(pg, 'Annullato, tranne ciò che intanto è cambiato.'); ok(pag(ora(pg, 'lib-x')) == [5, 22, 44] and s, 'G9 «Annulla» di una correzione, indice cambiato di là: resta', [pag(ora(pg, 'lib-x')), avviso(pg)]); pg.context.close()
        pg = correggi(None, ''); ok(pag(ora(pg, 'lib-x')) == [5, 20, 40], 'G8 «Annulla» di una correzione: indice com’era', pag(ora(pg, 'lib-x'))); pg.context.close()
        for che in (DILA, 'via'):
            pg = pagina([MAT]); x = pg.evaluate("""async ([l, m]) => { await caricaStrumentiQuiz(); const id = Centro.idLibro(m, l.nome); await Stato.salva({ ...l, updatedAt: 0, id, fonte: 'mano', pdf: [{ nome: l.nome + '.pdf' }] }, true); const r = StrumentiQuiz.raccoltaFonti(() => m); r.el.id = 'prova-fonti'; document.querySelector('main, .contenuto, body').prepend(r.el); return id; }""", [LIB, corso])
            pg.locator('#prova-fonti').get_by_label('Scegli i PDF del libro da misurare').set_input_files([{'name': nl + '.pdf', 'mimeType': 'application/pdf', 'buffer': PDF}]); pg.locator('#prova-fonti').get_by_role('button', name='Pagine di ' + nl).click(); pg.locator('.foglio details summary').first.click()
            altrove(pg, x, che); pg.get_by_label('Oppure una riga per ancora').fill('pagina 5 = PDF 9'); pg.get_by_role('button', name='Salva le ancore scritte').click(); r = ora(pg, x)
            if che == 'via': ok(r is None and detto(pg, 'Questo libro non c’è più'), 'G9 «Pagine», libro eliminato altrove: non torna, l’app lo dice', [r, avviso(pg)])
            else: ok(r['ancore'] == [{'stampata': 5, 'pdf': 9}] and pag(r) == [5, 20, 44] and r['autore'] == 'Di là', 'G9 «Pagine»: le ancore di qui, indice e autore di là', r)
            pg.context.close()
    b.close()
srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
raise SystemExit(1 if err else 0)
