"""Forma JSON imposta al fornitore (09/12/2026, motore quiz · precisione: «servono 5 opzioni», «4 perché», «passi» = ~23% delle candidate del collaudo).
Prova con i fornitori veri (09/12): Groq gpt-oss-120b rispetta json_schema con minItems/maxItems (Cohere li rifiutava: ritirato il 13/12, con lui il taglio).
- A: la scrittura delle multiple chiede json_schema con o = 5, ew = 4, e ≥ 4 e le citazioni in testa (Groq).
- B: anche a Gemini lo schema arriva intero, con minItems/maxItems (13/12 notte: il taglio per Cohere è uscito con lui).
- C: un fornitore che rifiuta json_schema (400) → seconda richiesta con la modalità JSON semplice, risposta letta.
- D: il cervello passa lo schema al router quando scrive (multiple: o/ew; completamenti: a/show).
- E: nessun errore JS. Servizi simulati: fetch finto con chiavi Groq e Gemini, mock del cervello."""
import os
from playwright.sync_api import sync_playwright
from comune import servi
from mock_cervello import MOCK_CERVELLO

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

PREPARA = """
window.prepara = (chiavi, rifiutaSchema) => {
  Object.keys(localStorage).filter(k => /^imc-(ai-keys|groq-chiave|gemini-chiave|cohere|modelli-)/.test(k)).forEach(k => localStorage.removeItem(k));
  IA.azzera(); for (const [p, k] of Object.entries(chiavi)) IA.impostaChiave(p, k); window.LOG = [];
  window.fetch = async (u, o) => { u = String(u); const chi = u.includes('groq') ? 'groq' : 'gemini';
    if (u.endsWith('/models')) return new Response(JSON.stringify({ data: ({ groq: ['openai/gpt-oss-120b'], gemini: ['gemini-3.1-flash-lite'] })[chi].map(id => ({ id })) }));
    const c = JSON.parse(o.body); LOG.push({ chi, rf: c.response_format });
    if (rifiutaSchema && c.response_format && c.response_format.type === 'json_schema') return new Response(JSON.stringify({ error: { message: 'json_schema non supportato' } }), { status: 400 });
    return new Response(JSON.stringify({ choices: [{ message: { content: JSON.stringify({ ok: chi }) } }], usage: { prompt_tokens: 10, completion_tokens: 2 } }), { status: 200 });
  };
};
0
"""
SCH = "{ type: 'object', properties: { domande: { type: 'array', items: { type: 'object', properties: { o: { type: 'array', items: { type: 'string' }, minItems: 5, maxItems: 5 } } } } } }"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(service_workers='block'); ctx.add_init_script(MOCK_CERVELLO)
    # 12/12: F (perché dei distrattori su richiesta) è accesa per difetto; questo test controlla il braccio A, che resta con imc-quiz-perche = 'sempre'
    ctx.add_init_script("localStorage.setItem('imc-quiz-perche', 'sempre')")
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar'); pg.evaluate(PREPARA)
    G, C = "'gsk_' + 'x'.repeat(48)", "'AIza' + 'x'.repeat(35)"
    # D: lo schema che il cervello passa al router (il mock riceve le opzioni della chiamata)
    d = pg.evaluate("""async () => { await caricaStrumentiQuiz(); const acc = CodaQuiz.accountAttuale(); await CodaQuiz.svuotaTutto(); const base = mockCervello({ prov: 'mock' }), sch = [];
      const chiama = async (m, o) => { if (o && o.schema) sch.push(o.schema); return base(m, o); };
      const l = await CodaQuizRunner.creaDaTesto(acc, 'Il test del chi quadrato confronta frequenze osservate e attese: le frequenze attese devono essere almeno 5 in ogni cella.', { quantita: 1, materia: 'Statistica', maxPerBatch: 1 }, 'schema');
      try { await CodaQuizRunner.avanza(acc, "schema", { chiama, soloLavori: [l.id] }); } catch (e) { return String(e.stack); } return sch; }""")
    s0 = d[0] if d else {}
    it = (((s0.get('properties') or {}).get('domande') or {}).get('items') or {})
    pr = it.get('properties') or {}
    ok(bool(d) and pr.get('o', {}).get('minItems') == 5 and pr.get('o', {}).get('maxItems') == 5 and pr.get('ew', {}).get('minItems') == 4 and pr.get('e', {}).get('minItems') == 4,
       'D: il cervello chiede o = 5, ew = 4, e ≥ 4 (%s)' % {k: (v.get('minItems'), v.get('maxItems')) for k, v in pr.items() if isinstance(v, dict) and 'minItems' in v})
    ok(list(pr)[:2] == ['cit', 'lv'] and 'cit' in it.get('required', []), 'A: citazioni in testa e obbligatorie (%s, %s)' % (list(pr)[:3], it.get('required')))
    r = pg.evaluate("async () => { prepara({ groq: %s }); const x = await IA.chiedi([{ role: 'user', content: 'json' }], 'genera', { schema: %s }); return { j: x.j, log: LOG }; }" % (G, SCH))
    rf = r['log'][0]['rf'] if r['log'] else {}
    ok(rf.get('type') == 'json_schema' and '"minItems": 5' in __import__('json').dumps(rf), 'A: a Groq arriva json_schema con minItems (%s)' % str(rf)[:120])
    r = pg.evaluate("async () => { prepara({ gemini: %s }); const x = await IA.chiedi([{ role: 'user', content: 'json' }], 'genera', { schema: %s }); return { j: x.j, log: LOG }; }" % (C, SCH))
    rf = r['log'][0]['rf'] if r['log'] else {}
    ok(rf.get('type') == 'json_schema' and '"minItems": 5' in __import__('json').dumps(rf) and '"maxItems": 5' in __import__('json').dumps(rf), 'B: anche a Gemini arriva json_schema intero, con minItems e maxItems (%s)' % str(rf)[:140])
    r = pg.evaluate("async () => { prepara({ groq: %s }, true); const x = await IA.chiedi([{ role: 'user', content: 'json' }], 'genera', { schema: %s }); return { j: x.j, log: LOG }; }" % (G, SCH))
    tipi = [x['rf']['type'] if x['rf'] else None for x in r['log']]
    ok(r['j'] == {'ok': 'groq'} and tipi[:2] == ['json_schema', 'json_object'], 'C: 400 su json_schema → modalità JSON semplice, risposta letta (%s, %s)' % (tipi, r['j']))
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
raise SystemExit(1 if err else 0)
