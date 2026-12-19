# Test v0.19: generatore di piani — algoritmo, procedura guidata, rigenera, ripianifica.
import os, http.server, threading, functools, json
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, azione_piano
RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'   # Windows: con HTTP/1.0 la chiusura del socket a volte tronca app.js (ERR_CONNECTION_RESET)
srv, _ = servi(RADICE)
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
URL = ruolo_url(URL, 'owner')  # K-12: proprietario locale esplicito (senza ?ruolo=owner la prova locale gira come utente qualunque)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

with sync_playwright() as p:
    ctx = p.chromium.launch().new_context(bypass_csp=True, viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='it-IT', timezone_id='Europe/Rome')
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.clock.install(time='2026-11-12T09:00:00+01:00')
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => (!!Studio.pkPiano() && Studio.pkStep().length >= 3)")
    # i due appelli (10/12 e 10/01) arrivano dal pacchetto del piano; Chi 2.2 con punteggi bassi, Bio 1.1 alto
    pg.evaluate("""() => {
      for (const s of Studio.schedeDi(Studio.trovaSotto('C2.2').sub).filter(s => s.tipo === 'P')) Studio.segna(s.id, { fatta: true, punteggio: 35 });
      for (const s of Studio.schedeDi(Studio.trovaSotto('B1.1').sub).filter(s => s.tipo === 'P')) Studio.segna(s.id, { fatta: true, punteggio: 95 });
      Stato.salva({id:'mazzo-generatore',type:'mazzo',nome:'Ripasso',sub:'C2.2',updatedAt:0},true);
      Stato.salva({id:'carta-generatore',type:'carta',mazzo:'mazzo-generatore',f:'Fronte',r:'Retro',tipo:'base',updatedAt:0},true);
      Stato.salva({id:'nota-generatore',type:'appunto',titolo:'Nota',testo:'Testo',sub:'C2.2',updatedAt:0},true);
    }""")
    w = pg.evaluate("[Generatore.debolezza('C2.2'), Generatore.debolezza('B1.1'), Generatore.debolezza('F1.1')]")
    ok(w[0] > .6 and w[1] < .1 and abs(w[2] - .6) < .01, 'debolezza: Chi 2.2 alta, Bio 1.1 bassa, mai fatto = 0.6 (%s)' % w)

    # --- procedura guidata con la proposta iniziale (raffinamento tra i due appelli) ---
    pg.evaluate("UI.studioVista = 'piano'; vai('studio')"); pg.wait_for_timeout(200)
    azione_piano(pg, 'Crea piano'); pg.click('.dialogo button:has-text("Uso le schede")'); pg.wait_for_selector('.gen-passi')
    pg.screenshot(path='test/gen-esame.png')
    ok(pg.input_value('.visore input[type=date] >> nth=0') == '2027-01-10' and pg.input_value('.visore input[type=date] >> nth=1') == '2026-12-11', 'proposta: dal 11/12 al secondo appello 10/01')
    ok(pg.locator('.segmenti button.attivo', has_text='Raffinamento').count() == 1, 'proposta: modo raffinamento')
    pg.click('.gen-piede button:has-text("Avanti")'); pg.wait_for_selector('.gen-arg')
    n_arg = pg.locator('.gen-arg input:checked').count()
    ok(n_arg == pg.evaluate("Generatore.catalogo().length") and n_arg >= 20, 'argomenti: tutti selezionati (%d)' % n_arg)
    pg.screenshot(path='test/gen-argomenti.png', full_page=True)
    pg.click('.gen-piede button:has-text("Avanti")'); pg.wait_for_selector('.gen-resa')
    ok('= 3 argomenti al giorno' in pg.inner_text('.gen-resa'), 'tempo: 6 h / 100 min = 3 al giorno')
    pg.click('.gen-piede button:has-text("Avanti")'); pg.click('.gen-piede button:has-text("Avanti")'); pg.wait_for_selector('.gen-anteprima')
    pg.screenshot(path='test/gen-anteprima.png', full_page=True)
    ok('Flashcard' in pg.locator('.gen-anteprima').inner_text() and 'Richiamo attivo' in pg.locator('.gen-anteprima').inner_text(),
       'fase 10: i metodi con durata sono visibili nei giorni dell’anteprima')
    r = pg.evaluate("Generatore.genera(Object.assign({}, %s))" % json.dumps({'titolo': 'x', 'esame': '2027-01-10', 'inizio': '2026-12-11', 'modo': 'raffinamento', 'argomenti': [], 'deboliPrima': True, 'giorniSett': [0,1,2,3,4,5,6], 'ore': 6, 'minArg': 100, 'riservaOgni': 7, 'simulazioni': 3, 'finale': 2, 'riposo': True, 'secondoGiro': True}))
    ok(r['piano']['giorni'][-1]['voci'][0]['k'] == 'RIPOSO' and r['piano']['giorni'][-1]['data'] == '2027-01-09', 'vigilia di riposo 09/01')
    # fase 12 (27/11): le ultime 2 simulazioni a D−6 e D−3 nella settimana finale, revisione il giorno dopo; le altre prima
    def sim_rev(finale):
      q = pg.evaluate("Generatore.genera(Object.assign({}, %s)).piano" % json.dumps({'titolo': 'x', 'esame': '2027-01-10', 'inizio': '2026-12-11', 'modo': 'teoria', 'argomenti': [], 'deboliPrima': True, 'giorniSett': [0,1,2,3,4,5,6], 'ore': 6, 'minArg': 100, 'riservaOgni': 7, 'simulazioni': 3, 'finale': finale, 'riposo': True, 'secondoGiro': False}))
      return {v['k']: g['data'] for g in q['giorni'] for v in g['voci'] if v['k'][:4] in ('SIM-', 'REV-')}
    sr = sim_rev(7)
    ok(sr.get('SIM-2') == '2027-01-04' and sr.get('REV-2') == '2027-01-05' and sr.get('SIM-3') == '2027-01-07' and sr.get('REV-3') == '2027-01-08' and sr.get('SIM-1', '9') < '2027-01-03', 'finale 7: SIM a D−6/D−3, REV a D−5/D−2, la prima prima della settimana finale %s' % sr)
    sr = sim_rev(3)
    ok(sr.get('SIM-3') == '2027-01-07' and sr.get('REV-3') == '2027-01-08' and sr.get('SIM-2', '9') < '2027-01-07', 'finale 3 (emergenza): solo D−3 nella finestra %s' % sr)
    sr = sim_rev(0)
    ok(len([k for k in sr if k.startswith('SIM-')]) == 3 and all(v < '2027-01-09' for v in sr.values()), 'senza settimana finale: tutte nella fase prestazione %s' % sr)
    pg.click('text=✓ Crea il piano'); pg.wait_for_timeout(300)
    pg.wait_for_selector('.dialogo'); ok('Piano di raffinamento' in pg.inner_text('.dialogo'), 'propone di nascondere il raffinamento che si sovrappone')
    pg.click('.dialogo button:has-text("Sì, nascondi")'); pg.wait_for_timeout(200)
    ok(pg.evaluate("Studio.pianiAttivi().map(p => p.id).includes('piano-raffinamento')") is False and pg.evaluate("Studio.pkPiani().some(p => p.id === 'piano-raffinamento')"), 'nascosto, non cancellato')
    pg.evaluate("UI.studioPiano = 'piano-raffinamento'; disegna()"); pg.wait_for_timeout(150)
    # redesign Piano (14/12): «Mostra di nuovo» sta nel ⋯ unico «Altre azioni del piano»
    pg.get_by_role('button', name='Altre azioni del piano').click(); pg.wait_for_selector('.tendina-menu')
    ok(pg.locator('text=Piano nascosto').count() == 1 and pg.locator('.tendina-menu button', has_text='Mostra di nuovo').count() == 1, 'vista Piano: avviso + «Mostra di nuovo»')
    pg.keyboard.press('Escape'); pg.wait_for_selector('.tendina-menu', state='detached')
    pg.evaluate("UI.studioPiano = Studio.pkPiani().find(p => /^gen-/.test(p.id)).id; disegna()"); pg.wait_for_timeout(150)
    pid = pg.evaluate("Studio.pkPiani().find(p => /^gen-/.test(p.id)).id")
    piano = pg.evaluate("Studio.pkPiani().find(p => p.id === '%s')" % pid)
    ks = [v['k'] for g in piano['giorni'] for v in g['voci']]
    ok(len(Studio_cat := [k for k in ks if not any(k.startswith(x) for x in ('SIM', 'REV', 'RISERVA', 'FINALE', 'RIPOSO', 'G2-'))]) == n_arg, 'ogni argomento compare una volta (%d)' % len(Studio_cat))
    ok(sum(1 for k in ks if k.startswith('SIM-')) == 3 and sum(1 for k in ks if k.startswith('REV-')) == 3, '3 simulazioni + 3 revisioni')
    ok(any(k.startswith('RISERVA') for k in ks), 'giorni di riserva presenti')
    prima = [v['k'] for g in piano['giorni'] for v in g['voci'] if v['k'].startswith('C')]
    ok(prima[0] == 'C2.2', 'Chimica: il più debole (Chi 2.2) per primo')
    giorno1 = [v['k'][0] for v in piano['giorni'][0]['voci']]
    ok(len(giorno1) >= 2 and len(set(giorno1)) == len(giorno1), 'primo giorno: materie diverse (%s)' % giorno1)
    ultimo1 = max(g['data'] for g in piano['giorni'] for v in g['voci'] if not v.get('speciale'))
    ok('2026-12-19' <= ultimo1 <= '2027-01-02', 'primo giro distribuito sulle prime settimane (ultimo %s)' % ultimo1)
    g2 = [v['k'] for g in piano['giorni'] for v in g['voci'] if v['k'].startswith('G2-')]
    ok(g2 == ['G2-C2.2'], 'secondo giro solo per i deboli misurati (%s)' % g2)
    d1 = next(g['data'] for g in piano['giorni'] for v in g['voci'] if v['k'] == 'C2.2')
    d2 = next((g['data'] for g in piano['giorni'] for v in g['voci'] if v['k'] == 'G2-C2.2'), None)
    import datetime as dt
    ok(d2 and (dt.date.fromisoformat(d2) - dt.date.fromisoformat(d1)).days >= 7, 'secondo giro di Chi 2.2 dopo ≥7 giorni (%s → %s)' % (d1, d2))
    ok(all(len([v for v in g['voci'] if not v.get('speciale')]) <= 3 for g in piano['giorni']), 'massimo 3 argomenti al giorno')
    ok(all(v['min'] == piano['generato']['minArg'] for g in piano['giorni'] for v in g['voci'] if not v.get('speciale')),
       'fase 10: il carico previsto di ciascun argomento conserva il tempo scelto nel piano')
    voci_piano = {v['k']: v for g in piano['giorni'] for v in g['voci']}
    debole = {x['metodo']: x['min'] for x in voci_piano['C2.2']['metodi']}
    solido = {x['metodo']: x['min'] for x in voci_piano['B1.1']['metodi']}
    secondo = {x['metodo']: x['min'] for x in voci_piano['G2-C2.2']['metodi']}
    ok(debole.get('errori',0)>solido.get('quiz',0) and {'carte','appunto','richiamo'}.issubset(secondo) and 'fonte' not in secondo,
       'fase 10: debolezza e metodi disponibili cambiano la distribuzione fra primo e secondo giro')
    ok(all(sum(x['min'] for x in v['metodi']) <= v['min'] for v in voci_piano.values() if v.get('metodi')),
       'fase 10: le durate dei metodi restano entro il budget delle voci e dei giorni')
    limitati = pg.evaluate("""o => {
      const i=imp(), copia={...i};
      Stato.salva({...i,metodi:{quiz:false,carte:false,appunti:false}},true);
      const {piano}=Generatore.genera({...o,argomenti:['C2.2']});
      SessioneStudioUI.metodiPiano(piano); Stato.salva(copia,true);
      return piano.giorni.flatMap(g=>g.voci.flatMap(v=>(v.metodi||[]).map(v=>v.metodo)));
    }""", piano['generato'])
    ok(limitati and set(limitati)<= {'fonte','richiamo'}, 'fase 10: il generatore rispetta le preferenze globali sui metodi')
    poco = pg.evaluate('(o) => Generatore.genera({ ...o, ore:0.5, argomenti:["C2.2"], simulazioni:0, secondoGiro:false })', piano['generato'])
    ok(poco['piano']['capienza']==0 and poco['fuori']==['C2.2'] and not any(v['k']=='C2.2' for g in poco['piano']['giorni'] for v in g['voci']),
       'fase 10: una giornata da 30 minuti non riceve un argomento da 100 minuti')
    ok(pg.evaluate("Studio.pkPiano().id") == 'piano', 'il piano principale resta quello di prima')
    ok(pg.locator('.piano-testa .piano-nome', has_text='Raffinamento verso Secondo appello').count() == 1, 'il nuovo piano è selezionato nella vista Piano')   # redesign 14/12: selettore a tendina

    # --- in Oggi l'11/12 ---
    pg.clock.set_fixed_time('2026-12-11T09:00:00+01:00'); pg.evaluate("vai('oggi')"); pg.wait_for_timeout(200)
    ok('Chi 2.2' in pg.inner_text('body'), 'Oggi 11/12: compare Chi 2.2 dal piano generato')

    # --- ritardi e ripianifica per il piano generato ---
    pg.clock.set_fixed_time('2026-12-14T09:00:00+01:00')
    rit = pg.evaluate("Ripianifica.inRitardo(ymd(new Date()), Studio.pkPiani().find(p => p.id === '%s')).length" % pid)
    ok(rit >= 6, 'ritardi del piano generato: %d' % rit)
    prop = pg.evaluate("Ripianifica.proponi('leggeri', ymd(new Date()), Studio.pkPiani().find(p => p.id === '%s'))" % pid)
    ok(all(x['a'] and x['a'] > '2026-12-14' for x in prop[:3]), 'proposta di ripianifica con nuove date')
    pg.evaluate("UI.studioVista = 'piano'; UI.studioPiano = '%s'; vai('studio')" % pid); pg.wait_for_timeout(200)
    ok(pg.locator('.piano-righello button', has_text='Ripianifica').count() == 1, 'pulsante ripianifica per il piano generato (nel righello, redesign 14/12)')

    # --- rigenera: i giorni passati restano, gli step già fatti escono ---
    azione_piano(pg, 'Rigenera con i dati di oggi'); pg.wait_for_selector('.gen-passi')
    ok(pg.input_value('.visore input[type=date] >> nth=1') == '2026-12-14', 'rigenera: riparte da oggi')
    for _ in range(4): pg.click('.gen-piede button:has-text("Avanti")')
    pg.click('text=✓ Sostituisci il piano'); pg.wait_for_timeout(300)
    p2 = pg.evaluate("Studio.pkPiani().filter(p => /^gen-/.test(p.id))")
    ok(len(p2) == 1 and p2[0]['id'] == pid, 'rigenera: stesso piano, nessun doppione')
    ok(p2[0]['giorni'][0]['data'] == '2026-12-11', 'rigenera: i giorni passati restano')

    # --- argomenti incollati ---
    r = pg.evaluate("Generatore.genera(Object.assign({}, %s))" % json.dumps({'titolo': 'Storia', 'esame': '2026-12-20', 'inizio': '2026-12-15', 'modo': 'teoria', 'argomenti': ['TXT-1', 'TXT-2'], 'testi': {'TXT-1': 'Rinascimento', 'TXT-2': 'Riforma'}, 'deboliPrima': False, 'giorniSett': [1,2,3,4,5], 'ore': 2, 'minArg': 120, 'riservaOgni': 0, 'simulazioni': 0, 'finale': 0, 'riposo': False, 'secondoGiro': False}))
    ok([v['t'] for g in r['piano']['giorni'] for v in g['voci']] == ['Rinascimento', 'Riforma'] and r['piano']['giorni'][1]['data'] == '2026-12-16', 'elenco incollato, solo giorni feriali')
    r = pg.evaluate("Generatore.genera(Object.assign({}, %s))" % json.dumps({'titolo': 'x', 'esame': '2026-12-17', 'inizio': '2026-12-15', 'modo': 'teoria', 'argomenti': ['C1.1','C1.2','B1.1','B1.2','F1.1'], 'deboliPrima': False, 'giorniSett': [0,1,2,3,4,5,6], 'ore': 2, 'minArg': 120, 'riservaOgni': 0, 'simulazioni': 0, 'finale': 0, 'riposo': False, 'secondoGiro': False}))
    ok(len(r['fuori']) == 3 and 'non entrano' in r['avvisi'][0], 'avviso quando gli argomenti non entrano')

    # --- elimina ---
    azione_piano(pg, 'Elimina il piano'); pg.click('.dialogo button:has-text("Elimina il piano")'); pg.wait_for_timeout(200)
    ok(not pg.evaluate("Studio.pkPiani().some(p => /^gen-/.test(p.id))"), 'piano generato eliminato')

print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
