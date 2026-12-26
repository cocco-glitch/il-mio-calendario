"""25/12/2026 (sì dell'utente): riquadro «Qui avevi scritto». Stesso campo cambiato qui e su un altro dispositivo: il foglio mostra com'è ora, e il testo scritto qui
resta in cima finché non si salva o si chiude. Dai pulsanti, 360 px, due corsi inventati (IT, EN), rete chiusa.
- Q1 ogni foglio (evento, serie, promemoria, esame, flashcard, domanda, corso, argomento, scheda): l'avviso dice i campi, il riquadro il testo; «Rimetti il mio» riporta
  solo quelli, non salva e non tocca ciò che è cambiato solo di là né ciò che si è scritto dopo; poi «Salva» vale;
- Q2 senza «Rimetti» resta ciò che è arrivato; Q3 due conflitti di fila: l'ultimo testo scritto qui, e il campo del primo non si perde;
- Q4 testo lungo: tutto leggibile nel suo spazio, niente esce dai 360 px, anche col testo 1,25; Q5 campo svuotato qui; Q6 eliminato altrove prima di «Rimetti»: non torna;
- Q7 cambiato ancora di là tra il conflitto e «Rimetti»: si richiede. FOTO=cartella salva le foto, chiaro e scuro. Uso: python3 test/qui_avevi.py"""
import json, os
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m, dato=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → %s' % str(dato)[:300]))
    if not c: err.append(m)
SAL = "l => { for (const r of l) Stato.salva({ updatedAt: 0, ...r }, true); }"
ALTROVE = """([id, c]) => { const r = JSON.parse(JSON.stringify(Stato.rec.get(id))); r.updatedAt = Math.max(Date.now(), r.updatedAt) + 5; if (c === 'via') r.deleted = true; else Object.assign(r, c);
  if (r.mt) { if (c !== 'via') for (const k of Object.keys(c)) r.mt[k] = r.updatedAt; r.mt['*'] = r.updatedAt; } Stato.unisci([r], 'unisci', true); }"""
ORA = "id => { const r = Stato.rec.get(id); return !r || r.deleted ? null : JSON.parse(JSON.stringify(r)); }"
G = '2027-01-11'   # un lunedì
CORSO = """([titolo, cod, mat, arg, scheda]) => { const s = (k, t) => ({ k, n: k.replace(/^[A-Z]+/, ''), titolo: t, posizione: '', microstep: [{ n: '1.1.1', schede: [{ id: cod + '-s1', k: 1, n: 1, titolo: scheda, tipo: 'P', problemi: false, pagine: '1-9', quizFile: '' }] }] });
  Stato.salva({ id: 'mat-' + cod, type: 'materia', updatedAt: 0, codice: cod, nome: mat, colore: '#447744' });
  Stato.salva({ id: 'pk-corso-p', type: 'pacchetto', updatedAt: 0, contenuto: { formato: 'pacchetto-studio', tipo: 'step', id: 'corso-p', step: 1000, titolo, aggiornato: ymd(new Date()), proprio: true, risorse: { libri: {}, quiz: {} },
    materie: [{ m: cod, nome: mat, libro: '', sottostep: [s(cod + '1.1', arg)] }, { m: 'ZZ', nome: 'Zoologia', libro: '', sottostep: [] }] } }); }"""
# una versione più nuova del corso (o la lapide), dallo stesso punto d'ingresso della sincronizzazione; p = corso, m = prima materia, s = primo argomento
ALTROVE_CORSO = """f => { const r = JSON.parse(JSON.stringify(Stato.rec.get('pk-corso-p'))); r.updatedAt = Date.now() + 5; if (f === 'via') { delete r.contenuto; r.deleted = true; } else { const p = r.contenuto, m = p.materie[0]; new Function('p', 'm', 's', f)(p, m, m.sottostep[0]); } Stato.unisci([r], 'unisci', true); }"""
P = "const p = Studio.pkStep().find(x => x.id === 'corso-p'), m = p.materie[0], s = m.sottostep[0]; "

with sync_playwright() as pw:
    b = pw.chromium.launch()
    def pagina(rec):
        x = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome', reduced_motion='reduce'); chiudi_rete(x, forza=True); pg = x.new_page(); pg.on('pageerror', lambda e: err.append('pageerror ' + str(e)) or print(' FAIL pageerror', e))
        pg.clock.install(time='2026-12-25T09:00:00+01:00'); pg.set_default_timeout(8000); pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); pg.evaluate("() => document.querySelectorAll('.aiuto').forEach(x => x.remove())"); pg.evaluate(SAL, rec); return pg
    avviso = lambda pg: ' '.join(pg.locator('#avvisi').all_inner_texts())
    def detto(pg, frase):
        try: pg.wait_for_function("f => document.getElementById('avvisi').textContent.includes(f)", arg=frase, timeout=4000); return True
        except Exception: return False
    altrove = lambda pg, id, c: pg.evaluate(ALTROVE, [id, c])
    ora = lambda pg, id: pg.evaluate(ORA, id) or {}
    riq = lambda pg: pg.locator('.qui-avevi')
    def salva(pg): pg.locator('.foglio-testa button', has_text='Salva').last.click()
    def chiuso(pg): pg.locator('.foglio').wait_for(state='detached')
    def confl(pg):
        try: riq(pg).wait_for(timeout=4000); return riq(pg).inner_text()
        except Exception: return ''
    def rimetti(pg): riq(pg).locator('button', has_text='Rimetti il mio').click(); riq(pg).wait_for(state='detached')
    TIT, AREE = '.foglio .titolo-grande', '.foglio textarea'
    def foto(pg, nome):
        if not os.environ.get('FOTO'): return
        for t in ('chiaro', 'scuro'):
            pg.evaluate("t => { imp().tema = t; applicaTema(); }", t); pg.screenshot(path=os.path.join(os.environ['FOTO'], '%s-%s.png' % (nome, t)))

    for corso, cod, arg, sch in (('Fisica', 'QF', 'Moto', 'Quiz uno'), ('Contract law', 'QL', 'Offer', 'Case brief')):
        print(corso); C = [corso, cod, corso, arg, sch]; it = cod == 'QF'
        EV = {'id': 'ev1', 'type': 'evento', 'titolo': corso, 'inizio': G + 'T09:00', 'fine': G + 'T10:00', 'tuttoIlGiorno': False, 'promemoria': [], 'checklist': []}
        APRI_EV = "() => { const e = Stato.prendi('ev1'); apriEvento(e, { ev: e, inizio: daDt(e.inizio), fine: daDt(e.fine), chiave: e.inizio.slice(0, 10) }); }"
        CAMPI = {'t': 'fill', 'lv': 'Completamento', 'q': corso + ' ……', 'a': ['massa'], 'show': 'massa', 'e': 'passo', 'ew': []}
        def dal(campi): return lambda r: [r.get(k) for k in campi]
        def corso_apri(f): return lambda pg: (pg.evaluate(CORSO, C), pg.evaluate('() => { ' + P + f + '; }'))
        def corso_ora(js): return lambda pg: pg.evaluate('() => { ' + P + 'return ' + js + '; }')
        def corso_la(f): return lambda pg, v: pg.evaluate(ALTROVE_CORSO, f % json.dumps(v))
        # nome, record, apri, campo A (conflitto), campo B (scritto solo qui), nome di A nell'avviso, di là: A e un terzo campo, leggi [A, B, C], valori di qui e di là
        def rec(id, k): return dict(la=lambda pg, v: altrove(pg, id, {k[0]: v, **TERZO[id]}), leggi=lambda pg: dal(k)(ora(pg, id)))
        TERZO = {'ev1': {'luogo': 'Aula 3'}, 't1': {'fatto': True}, 'esame-1': {'ora': '11:00'}, 'ca1': {'inversa': True}}
        NOTE = '.foglio textarea[placeholder^="Note"]'
        def aprinote(pg): pg.locator('.foglio details.ev-altri').evaluate('d => { d.open = true; }')
        dom = lambda pg: pg.evaluate("sk => { const r = Stato.prendi('mq-d1'); Editor.con(() => Editor.apri({ ...r.campi, id: 'd1', sk, nuova: true, mod: true }, sk, () => 0)); }", cod + '-1')
        FOGLI = {
            'evento': dict(rec=[EV], apri=lambda pg: pg.evaluate(APRI_EV), a=TIT, b=NOTE, campo='titolo', prima=aprinote, c='Aula 3', **rec('ev1', ('titolo', 'note', 'luogo'))),
            'serie': dict(rec=[{**EV, 'rrule': {'freq': 'WEEKLY', 'interval': 1}}], apri=lambda pg: pg.evaluate(APRI_EV), a=TIT, b=NOTE, campo='titolo', prima=aprinote, c='Aula 3', serie=True, **rec('ev1', ('titolo', 'note', 'luogo'))),
            'promemoria': dict(rec=[{'id': 't1', 'type': 'task', 'titolo': corso, 'priorita': 0, 'fatto': False, 'scadenza': G}], apri=lambda pg: pg.evaluate("() => apriTask(Stato.prendi('t1'))"), a=TIT, b=AREE, campo='titolo', c=True, **rec('t1', ('titolo', 'note', 'fatto'))),
            'esame': dict(rec=[{'id': 'esame-1', 'type': 'esame', 'nome': corso, 'data': G}], apri=lambda pg: pg.evaluate("() => editorEsame(Stato.prendi('esame-1'))"), a=TIT, b=AREE, campo='nome', c='11:00', **rec('esame-1', ('nome', 'nota', 'ora'))),
            'flashcard': dict(rec=[{'id': 'mz1', 'type': 'mazzo', 'nome': 'M'}, {'id': 'ca1', 'type': 'carta', 'mazzo': 'mz1', 'f': 'fronte', 'r': 'retro', 'tipo': 'base'}], apri=lambda pg: pg.evaluate("() => editorCarta('mz1', Stato.prendi('ca1'))"), a=AREE, b=AREE + ' >> nth=1', campo='fronte', c=True, **rec('ca1', ('f', 'r', 'inversa'))),
            'domanda': dict(rec=[{'id': 'mq-d1', 'type': 'modq', 'qid': 'd1', 'sk': cod + '-1', 'nuova': True, 'campi': CAMPI}], apri=dom, a=AREE, b='.foglio input[placeholder^="Risposta da"]', campo='domanda', c=['massa', 'altro'], suff=' ……',
                la=lambda pg, v: altrove(pg, 'mq-d1', {'campi': {**CAMPI, 'q': v, 'a': ['massa', 'altro']}}), leggi=lambda pg: dal(('q', 'show', 'a'))(ora(pg, 'mq-d1')['campi'])),
            'corso': dict(rec=[], apri=corso_apri('editorCorso(p)'), a=TIT, b=AREE, campo='titolo', c='Rinominata', la=corso_la("p.titolo = %s; m.nome = 'Rinominata';"), leggi=corso_ora('[p.titolo, p.descrizione, m.nome]')),
            'argomento': dict(rec=[], apri=corso_apri('editorSottostep(p, m, s)'), a=TIT, b='.foglio input[type=date]', campo='titolo', c=2, bv=['2027-01-12', '2027-01-13'], la=corso_la("s.titolo = %s; m.sottostep.push({ ...s, k: m.m + '1.9', n: '1.9', titolo: 'Altro' }); m.sottostep.splice(2);"), leggi=corso_ora('[s.titolo, s.data, m.sottostep.length]')),
            'scheda': dict(rec=[], apri=corso_apri('editorSchedaPropria(p, m, s, s.microstep[0].schede[0])'), a=TIT, b='.foglio input[placeholder^="es. 12-18"]', campo='titolo', c='R', la=corso_la("Object.assign(s.microstep[0].schede[0], { titolo: %s, tipo: 'R' });"), leggi=corso_ora('(x => [x.titolo, x.pagine, x.tipo])(s.microstep[0].schede[0])')),
        }
        for nome, f in FOGLI.items():
            su = f.get('suff', ''); b1, b2 = f.get('bv', ['7-8', '9-10']); prep = f.get('prima', lambda pg: 0); A = lambda pg: pg.locator(f['a']).first; B = lambda pg: pg.locator(f['b']).first
            def salva_(pg):
                salva(pg)
                if f.get('serie'): pg.locator('dialog[open]').last.locator('button', has_text='Tutta la serie').click()
            def via():
                pg = pagina(f['rec']); f['apri'](pg); pg.locator('.foglio').wait_for(); prep(pg); return pg
            def primo(pg): A(pg).fill('Scritto qui' + su); B(pg).fill(b1); f['la'](pg, 'Di là' + su); salva_(pg); return confl(pg)
            # Q1
            pg = via(); t = primo(pg); s = avviso(pg); ok('Scritto qui' in t and 'Cambiato su un altro dispositivo: «Di là%s» (%s). Ricontrolla, poi salva.' % (su, f['campo']) in s, 'Q1 %s: il riquadro ha il testo, l’avviso dice il campo' % nome, [t, s])
            if not t: pg.context.close(); continue
            if it and nome in ('evento', 'argomento'): foto(pg, nome)
            ok(A(pg).input_value() == 'Di là' + su and f['leggi'](pg)[0] == 'Di là' + su, 'Q1 %s: il campo mostra com’è ora, niente salvato' % nome, [A(pg).input_value(), f['leggi'](pg)]); prep(pg); B(pg).fill(b2); fermo = f['leggi'](pg); rimetti(pg); prep(pg)
            ok(A(pg).input_value() == 'Scritto qui' + su and B(pg).input_value() == b2 and f['leggi'](pg) == fermo and pg.locator('.foglio').count() == 1, 'Q1 %s: «Rimetti il mio» riporta il testo, tiene ciò che ho scritto dopo e non salva' % nome, [A(pg).input_value(), B(pg).input_value(), f['leggi'](pg)])
            salva_(pg); chiuso(pg); r = f['leggi'](pg); ok(r == ['Scritto qui' + su, b2, f['c']], 'Q1 %s: poi «Salva» vale, e ciò che è cambiato solo di là resta' % nome, r); pg.context.close()
            # Q2
            pg = via(); primo(pg); salva_(pg); chiuso(pg); r = f['leggi'](pg); ok(r == ['Di là' + su, b1, f['c']], 'Q2 %s: senza «Rimetti» resta ciò che è arrivato, e il resto scritto qui' % nome, r); pg.context.close()
            # Q3
            pg = via(); primo(pg); A(pg).fill('Secondo' + su); f['la'](pg, 'Ancora di là' + su); salva_(pg); pg.wait_for_function("() => /Ancora di là/.test(document.getElementById('avvisi').textContent)"); t = confl(pg); ok('Secondo' in t and 'Scritto qui' not in t, 'Q3 %s: due conflitti di fila, resta l’ultimo testo scritto qui' % nome, t)
            rimetti(pg); salva_(pg); chiuso(pg); r = f['leggi'](pg); ok(r == ['Secondo' + su, b1, f['c']], 'Q3 %s: rimesso e salvato, l’altro campo scritto qui non si perde' % nome, r); pg.context.close()
            # Q7
            pg = via(); primo(pg); f['la'](pg, 'Terzo di là' + su); rimetti(pg); salva_(pg); t = confl(pg); ok('Scritto qui' in t and f['leggi'](pg)[0] == 'Terzo di là' + su, 'Q7 %s: cambiato ancora di là prima di «Rimetti», si richiede' % nome, [t, f['leggi'](pg)]); pg.context.close()
        T = [{'id': 't1', 'type': 'task', 'titolo': corso, 'priorita': 0, 'fatto': False, 'scadenza': G, 'note': 'prima'}]; apri = lambda pg: (pg.evaluate("() => apriTask(Stato.prendi('t1'))"), pg.locator('.foglio').wait_for())
        # Q3: il campo del primo conflitto resta nel riquadro col secondo
        pg = pagina(T); apri(pg); pg.locator(TIT).fill('Titolo mio'); altrove(pg, 't1', {'titolo': 'Di là'}); salva(pg); confl(pg); pg.locator(AREE).fill('Note mie'); altrove(pg, 't1', {'note': 'Note di là'}); salva(pg); pg.wait_for_function("() => /\\(note\\)/.test(document.getElementById('avvisi').textContent)"); t = confl(pg)
        ok('Titolo mio' in t and 'Note mie' in t, 'Q3 conflitti su due campi, uno dopo l’altro: nel riquadro ci sono tutti e due', t); rimetti(pg); ok([pg.locator(TIT).input_value(), pg.locator(AREE).input_value()] == ['Titolo mio', 'Note mie'], 'Q3 «Rimetti il mio» li riporta tutti e due'); pg.context.close()
        # Q4
        LUNGO = '\n'.join('Riga %d: %s' % (i, ('la forza è massa per accelerazione ' if it else 'an offer is a promise, consideration ') * 3) for i in range(40)) + '\n' + 'x' * 200
        for scala in (1, 1.25):
            pg = pagina(T); pg.evaluate("s => { imp().scala = s; applicaTema(); }", scala); apri(pg); pg.locator(TIT).fill('Titolo mio'); pg.locator(AREE).fill(LUNGO);
            altrove(pg, 't1', {'note': 'Note di là', 'titolo': 'Di là', 'scadenza': '2027-01-20'}); salva(pg); confl(pg); m = pg.evaluate("""() => { const r = document.querySelector('.qui-avevi'), t = [...r.querySelectorAll('.qui-testo')].pop(), c = r.closest('.foglio-corpo'), b = r.querySelector('button').getBoundingClientRect();
              return { tutto: t.textContent, scorre: t.scrollHeight > t.clientHeight, alto: t.getBoundingClientRect().height / innerHeight, largo: c.scrollWidth - c.clientWidth, riga: t.scrollWidth - t.clientWidth, sotto: [b.top + 3, b.bottom - 3].every(y => document.elementFromPoint(b.left + b.width / 2, y)?.closest('button') === r.querySelector('button')), h: b.height }; }""")
            if it: foto(pg, 'lungo-%s' % scala)
            ok(m['tutto'] == LUNGO and m['scorre'] and m['alto'] < .4 and m['largo'] <= 0 and m['riga'] <= 0 and m['sotto'] and m['h'] >= 40, 'Q4 testo lungo, scala %s: tutto nel riquadro, scorre lì, il pulsante è tutto scoperto' % scala, {**m, 'tutto': len(m['tutto'])}); rimetti(pg); ok(pg.locator(AREE).input_value() == LUNGO, 'Q4 il testo lungo torna intero'); pg.context.close()
        # Q5, Q6
        pg = pagina(T); apri(pg); pg.locator(AREE).fill(''); pg.locator('.foglio input[type=date]').fill('2027-02-03'); altrove(pg, 't1', {'note': 'Note di là', 'scadenza': '2028-02-04'}); salva(pg); t = confl(pg); s = avviso(pg); ok('(vuoto)' in t and '3 febbraio 2027' in t and ('(scadenza, note)' in s or '(note, scadenza)' in s), 'Q5 campo svuotato e giorno: il riquadro li dice a parole', [t, s])
        altrove(pg, 't1', 'via'); riq(pg).locator('button').click(); pg.wait_for_function("() => /non c’è più/.test(document.getElementById('avvisi').textContent)"); ok(not ora(pg, 't1') and pg.locator('.foglio').count() == 1, 'Q6 eliminato altrove prima di «Rimetti»: non torna, e si dice'); pg.context.close()
        pg = pagina(T); apri(pg); pg.locator(TIT).fill('Titolo mio'); altrove(pg, 't1', {'titolo': 'Di là'}); salva(pg); confl(pg); pg.locator('.foglio-testa button', has_text='Annulla').click(); pg.locator('dialog[open] button', has_text='Non salvare').click(); chiuso(pg); apri(pg); ok(not riq(pg).count() and pg.locator(TIT).input_value() == 'Di là', 'Q6 chiuso il foglio, il riquadro non resta'); pg.context.close()
    b.close()
srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
raise SystemExit(1 if err else 0)
