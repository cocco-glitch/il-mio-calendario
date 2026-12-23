"""U-075 (passo S): «Scarica JSON» della coda quiz scrive lo stesso pacchetto dell'innesto ({meta, quiz}), che l'import rilegge.
Prima scriveva {formato: 'quiz-v2', quiz} senza materia né step: ImportaQuiz.traduci lo rifiutava («Manca il sotto-step»),
quindi il file scaricato non si poteva reimportare. Senza step numerico resta il vecchio formato, con un avviso che lo dice."""
import json, sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, attesa

srv, BASE = servi()
err, fallimenti = [], 0
def ok(c, m):
    global fallimenti
    print(('  ok  ' if c else '  FAIL ') + m)
    if not c: fallimenti += 1

DOM = [{'id': 'u075-%d' % i, 'tipo': 'mcq', 'livello': 2, 'domanda': 'Quale struttura trasporta l’acqua nella cellula, caso %d?' % i,
        'opzioni': ['Acquaporina', 'Actina', 'Miosina', 'Tubulina'], 'esatta': 0, 'spiegazione': 'Le acquaporine sono canali per l’acqua [[Manuale, p. 3]].', 'fonte': 'Pagina 3'} for i in range(3)]
LAVORO = """async ([spec, dom]) => { const acc = CodaQuiz.accountAttuale();
  const l0 = await CodaQuiz.aggiungi(acc, { tipo: 'pdf', id: 'u075-' + (spec.step || 'senza'), versione: 'v1' }, spec);
  await CodaQuiz.acquisisciLease(acc, 'prova', Date.now(), 120000); const l = await CodaQuiz.prossimo(acc, 'prova', Date.now(), [l0.id]);
  const es = dom.map(d => ({ id: d.id + (spec.step || ''), domanda: { ...d, id: d.id + (spec.step || '') }, stato: 'pronta', tentativi: 0, motivi: [], pagine: [] }));
  const x = await CodaQuiz.salvaBatchQualita(acc, l.id, { id: 'cp-' + l.id, da: 1, richieste: dom.length, ottenute: dom.length, provider: 'prova', modello: 'prova', salvatoIl: Date.now() }, es, spec.quantita, Date.now());
  await CodaQuiz.rilasciaLease(acc, 'prova'); return [x.id, x.stato]; }"""

with sync_playwright() as p:
    ctx = p.chromium.launch().new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome', accept_downloads=True)
    chiudi_rete(ctx)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto(BASE + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => caricaStrumentiQuiz()"); pg.wait_for_function("() => typeof CodaQuiz !== 'undefined' && typeof CodaQuizQualita !== 'undefined'")
    pg.evaluate("() => CodaQuiz.svuotaTutto()")
    con = pg.evaluate(LAVORO, [{'quantita': 3, 'materia': 'Biologia', 'argomento': 'Acqua nella cellula', 'step': '3.3', 'microstep': '3.3.1'}, DOM])
    senza = pg.evaluate(LAVORO, [{'quantita': 3, 'materia': 'Biologia', 'argomento': 'Senza step'}, DOM])
    ok(con[1] == 'completato' and senza[1] == 'completato', 'due lavori completati, con e senza step (%s, %s)' % (con, senza))
    pg.evaluate("() => CodaQuizUI.apri()")
    def scarica(id):
        btn = pg.locator('section.card[data-coda-id="%s"] button' % id, has_text='Scarica JSON')
        btn.wait_for()
        with pg.expect_download() as d: btn.click()
        return json.load(open(d.value.path(), encoding='utf-8'))
    j = scarica(con[0])
    ok(j.get('meta', {}).get('sottoStep') == '3.3' and j['meta'].get('materia') == 'Biologia' and len(j.get('quiz', [])) == 3,
       'con step: il file ha meta (materia, sotto-step 3.3) e 3 domande (%s)' % json.dumps(j.get('meta'), ensure_ascii=False))
    r = pg.evaluate("async j => { try { await caricaImportaQuiz(); const t = ImportaQuiz.traduci(j); return ['ok', t.domande, t.scartate, t.sotto]; } catch (e) { return ['errore', String(e.message || e)]; } }", j)
    ok(r == ['ok', 3, 0, '3.3'], 'il file scaricato si reimporta: ImportaQuiz.traduci lo accetta con 3 domande e 0 scartate nel 3.3 (%s)' % r)
    j2 = scarica(senza[0])
    ok(len(j2.get('quiz', [])) == 3, 'senza step: il file ha comunque le 3 domande')
    ok(attesa(lambda: pg.wait_for_function("() => [...document.querySelectorAll('.avviso, [role=status], [role=alert]')].some(a => /step/i.test(a.textContent) && /reimport/i.test(a.textContent))", timeout=5000)), 'senza step: un avviso dice che per reimportarlo serve lo step')
    ok(not err, 'nessun errore JS: %s' % err[:3])
srv.shutdown()
print('TUTTO OK' if not fallimenti else 'FALLITI: %d' % fallimenti)
sys.exit(1 if fallimenti else 0)
