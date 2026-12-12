"""Variante L, blocco 1 (11/12/2026, docs/architettura/quiz-variante-L.md): B e C nel percorso vero della coda, in Chromium, con il cervello finto.
Prima il revisore cieco e quello delle correzioni leggevano tutto il testo del lotto; ora leggono le frasi citate ± 2 (perRevisori in
src/su-richiesta/07-cervelloquiz.ts). La scrittura di sole multiple non porta più regole e chiavi dei completamenti (C).
⭐ Universalità: una fonte di biologia in italiano e una di economia in inglese, stesse attese (solo frasi e pagine).
- A: domande pronte come prima (la finestra non cambia l'esito).
- B: il cieco e le correzioni leggono la frase citata e le 2 dopo, non la decima frase del lotto; FONTI più corte del testo intero.
- C: imc-quiz-finestra = 'no' (braccio A del collaudo) → i revisori leggono di nuovo tutto il testo del lotto.
- D: il prompt di scrittura di sole multiple non ha la regola né le chiavi dei completamenti; ha ancora le regole delle multiple.
- F (allineamento, 11/12): la correzione su richiesta di una domanda sospesa (stato «da_correggere», CodaQuizQualita.promptCorrezione)
  legge le frasi citate ± 2 della domanda con «[[Pagina N]]», non la pagina intera; con 'no' di nuovo «--- PAGINA N ---» e tutta la pagina.
- G (allineamento): CervelloQuiz.finestra, usata da test/corpus/banco_revisore.py, dà la stessa finestra con le intestazioni «[[p. N]]» del banco.
- H (blocco 2, F): imc-quiz-perche = 'richiesta' → la scrittura non chiede «ew» (né regola né schema), le correzioni non ricevono né chiedono «perche»;
  il fornitore finto scrive gli «ew» lo stesso e l'app li toglie (nessun revisore li ha controllati); 2 pronte su 2, niente scarti.
- I (allineamento di F, intervento 2): una sospesa del cervello nata con F (spiegazioneDistrattori = []) non passa mai dal Validatore
  a 4 confutazioni: riprovaCorrezione la rifiuta («usa Rigenera»), rapporto e rivalidaLocale la saltano, nessuna «confutazione» chiesta.
- E: nessun errore JS. Servizi simulati: fornitore AI (test/mock_cervello.py, che cita la prima frase della fonte), nessuna rete."""
import os
from playwright.sync_api import sync_playwright
from comune import servi
from mock_cervello import MOCK_CERVELLO

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

def testo(prima, tema):
    return prima + ' ' + ' '.join('%s sentence number %d carries enough words to be numbered by the engine.' % (tema, i) for i in range(1, 15))
FONTI = [('Biologia', testo('La membrana plasmatica è formata da un doppio strato di fosfolipidi con proteine integrali.', 'Membrana')),
         ('Economics', testo('The law of demand states that quantity demanded falls when the price of a good rises.', 'Demand'))]
REGISTRA = """() => { window._p = { cieco: '', corr: '', gen: '', corrTutto: '', schema: null }; const base = mockCervello({ prov: 'mock' });
  window._chiama = async (m, o) => { const s = m[0].content, u = m[1].content;
    if (s.includes('revisore delle correzioni')) { _p.corr = u.split('\\nFONTI:\\n')[1] || ''; _p.corrTutto = u; } else if (s.includes('revisore')) _p.cieco = u.split('\\n\\nFONTI:\\n')[1] || ''; else { _p.gen = m.map(x => x.content).join('\\n'); _p.schema = o && o.schema || null; }
    return base(m, o); }; }"""
GIRO = """async ([materia, testo, fin, per]) => { const acc = CodaQuiz.accountAttuale(); await CodaQuiz.svuotaTutto();
  fin ? localStorage.setItem('imc-quiz-finestra', fin) : localStorage.removeItem('imc-quiz-finestra');
  per ? localStorage.setItem('imc-quiz-perche', per) : localStorage.removeItem('imc-quiz-perche');
  const l = await CodaQuizRunner.creaDaTesto(acc, testo, { quantita: 2, materia, maxPerBatch: 2 }, 'fin-' + materia + fin);
  let r, k = 0; do { r = await CodaQuizRunner.avanza(acc, 'fin', { chiama: _chiama, soloLavori: [l.id] }); } while (r.esito === 'checkpoint' && ++k < 3);
  const x = (await CodaQuiz.lista(acc)).find(y => y.id === l.id);
  return { pronte: (x.risultati || []).length, sospese: (x.revisioni || []).map(s => (s.motivi || []).join(' · ')), cit: (x.risultati || []).map(d => (d.citazioni || []).map(c => c.t || c)),
    ew: (x.risultati || []).map(d => d.spiegazioneDistrattori || []), ..._p }; }"""

CORREZIONE = """async ([testo, citata, fin]) => { const acc = CodaQuiz.accountAttuale(); await CodaQuiz.svuotaTutto();
  fin ? localStorage.setItem('imc-quiz-finestra', fin) : localStorage.removeItem('imc-quiz-finestra');
  const l = await CodaQuizRunner.creaDaTesto(acc, testo, { quantita: 1, materia: 'Biologia' }, 'fin-corr' + fin), owner = 'fin-corr', t = Date.now();
  await CodaQuiz.acquisisciLease(acc, owner, t, 120000); await CodaQuiz.prossimo(acc, owner, t);
  const q = { id: 'fin-S01-01', stepId: 'fin', scheda: 'fin-S01', sottoStep: '', categoria: 'prioritaria', livelloCognitivo: 2, livello: 'L2', tipo: 'mcq', tipoItem: '', coppiaGemellaId: '',
    domanda: 'Da che cosa è formata la membrana plasmatica?', opzioni: ['Un doppio strato di fosfolipidi', 'Un solo strato di zuccheri', 'Una parete di cellulosa', 'Fibre di collagene'], esatta: 0,
    spiegazione: 'Breve.', spiegazioneDistrattori: ['a', 'b', 'c'], citazioni: [{ t: citata, f: 'Testo, p. 1' }], fonte: 'Pagina 1', sourceRef: 'Pagina 1' };
  await CodaQuiz.salvaBatchQualita(acc, l.id, { id: 'v', da: 1, richieste: 1, ottenute: 1, provider: 'mock', modello: 'v', salvatoIl: t + 1 },
    [{ id: q.id, domanda: q, stato: 'da_correggere', tentativi: 0, motivi: ['Spiegazione: troppo corta'], pagine: [1] }], 1, t + 1);
  await CodaQuiz.rilasciaLease(acc, owner);
  let prompt = ''; const chiama = async m => { prompt = m.map(x => x.content).join('\\n'); return { prov: 'mock', modello: 'm', j: [] }; };
  const r = await CodaQuizRunner.avanza(acc, 'fin-corr', { chiama, soloLavori: [l.id] });
  return { esito: r.esito, prompt }; }"""

SOSPESA_F = """async () => { const acc = CodaQuiz.accountAttuale(); await CodaQuiz.svuotaTutto(); localStorage.setItem('imc-quiz-perche', 'richiesta');
  const l = await CodaQuizRunner.creaDaTesto(acc, 'La membrana plasmatica è formata da un doppio strato di fosfolipidi con proteine integrali. ' + 'Le proteine di trasporto spostano gli ioni attraverso la membrana con un consumo di energia. '.repeat(3), { quantita: 2, materia: 'Biologia', maxPerBatch: 2 }, 'fin-sosp');
  await CodaQuizRunner.avanza(acc, 'fin-sosp', { chiama: mockCervello({ prov: 'mock', sbaglia: i => i === 0 }), soloLavori: [l.id] });
  let x = (await CodaQuiz.lista(acc)).find(y => y.id === l.id); const s = (x.revisioni || []).find(r => r.domanda.motore === 'cervello');
  let rifiuto = ''; try { await CodaQuiz.riprovaCorrezione(acc, l.id, s.id); } catch (e) { rifiuto = String(e.message || e); }
  const rap = CodaQuizQualita.rapporto(x.risultati || [], x.revisioni || []); x = await CodaQuiz.rivalidaLocale(acc, l.id);
  const dopo = (x.revisioni || []).find(r => r.id === s.id); localStorage.removeItem('imc-quiz-perche');
  return { sd: s.domanda.spiegazioneDistrattori, stato: s.stato, rifiuto, pacchetto: rap.problemiPacchetto, motiviDopo: dopo ? dopo.motivi : null, statoDopo: dopo ? dopo.stato : null }; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort()); ctx.add_init_script(MOCK_CERVELLO)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar')
    pg.evaluate("caricaStrumentiQuiz()"); pg.wait_for_function("() => typeof CodaQuiz !== 'undefined' && typeof CodaQuizRunner !== 'undefined'")
    pg.evaluate(REGISTRA)
    for materia, t in FONTI:
        frasi = [s.strip() for s in t.replace('. ', '.\n').split('\n') if len(s.strip()) > 20]
        r = pg.evaluate(GIRO, [materia, t, '', 'sempre'])   # 12/12: F è accesa per difetto; 'sempre' = braccio A
        citata = r['cit'][0][0] if r['cit'] and r['cit'][0] else ''
        ok(r['pronte'] == 2 and citata == frasi[0], 'A %s: 2 pronte con la prima frase citata (%d, %s, %s)' % (materia, r['pronte'], citata[:40], r['sospese']))
        for nome in ('cieco', 'corr'):
            f = r[nome]
            ok(all(x in f for x in frasi[:3]) and not any(x in f for x in frasi[3:]) and len(f) < len(t) / 3,
               'B %s · %s: frase citata ± 2 e niente oltre (%d car su %d del lotto; decima frase %s)' % (materia, nome, len(f), len(t), 'presente' if frasi[9] in f else 'assente'))
        a = pg.evaluate(GIRO, [materia, t, 'no', 'sempre'])
        ok(a['pronte'] == 2 and all(frasi[9] in a[n] and frasi[-1] in a[n] for n in ('cieco', 'corr')), "C %s: 'no' → i revisori leggono tutto il lotto (%d e %d car)" % (materia, len(a['cieco']), len(a['corr'])))
        g = r['gen']
        ok('Completamenti (t:"fill"' not in g and 'Per i completamenti' not in g and '"a","show"' not in g and 'CORRETTA È SEMPRE LA PRIMA' in g and '"ew" (solo mcq) = 4 testi' in g,
           'D %s: scrittura di sole multiple senza le regole dei completamenti (%d car)' % (materia, len(g)))
        h = pg.evaluate(GIRO, [materia, t, '', 'richiesta'])
        props = ((((h['schema'] or {}).get('properties') or {}).get('domande') or {}).get('items') or {}).get('properties') or {}
        ok(h['pronte'] == 2 and not h['sospese'] and all(not e for e in h['ew']) and all(len(e) == 4 for e in r['ew']),
           "H %s: F → 2 pronte senza «perché» salvati, nessuna sospesa (braccio A: %s «perché» a domanda)" % (materia, [len(e) for e in r['ew']]))
        ok('"ew"' not in h['gen'] and 'ew' not in props and 'o' in props and 'ew' in ((((r['schema'] or {}).get('properties') or {}).get('domande') or {}).get('items') or {}).get('properties', {}),
           'H %s: scrittura senza «ew» né nel prompt né nello schema (%d car in meno)' % (materia, len(r['gen']) - len(h['gen'])))
        ok('perche' not in h['corrTutto'] and '"opzione"' in h['corrTutto'] and '"perche_ok"' in r['corrTutto'],
           'H %s: correzioni senza «perche» (%d car → %d, FONTI escluse)' % (materia, len(r['corrTutto'].split('\nFONTI:\n')[0]), len(h['corrTutto'].split('\nFONTI:\n')[0])))
    # 12/12: F accesa per difetto; giri dopo gli altri, perché ogni giro cambia la storia vista dal successivo
    for materia, t in FONTI:
        h = pg.evaluate(GIRO, [materia, t, '', 'richiesta']); p = pg.evaluate(GIRO, [materia, t, '', ''])
        ok(p['pronte'] == 2 and all(not e for e in p['ew']) and p['gen'] == h['gen'] and 'perche' not in p['corrTutto'],
           "H %s: senza chiave (per difetto) = F: stessa scrittura, nessun «perché» salvato" % materia)
    t = FONTI[0][1]
    frasi = [x.strip() for x in t.replace('. ', '.\n').split('\n') if len(x.strip()) > 20]
    c = pg.evaluate(CORREZIONE, [t, frasi[0], ''])
    ok('[[Pagina 1]]' in c['prompt'] and '--- PAGINA' not in c['prompt'] and all(x in c['prompt'] for x in frasi[:3]) and not any(x in c['prompt'] for x in frasi[3:]),
       'F: correzione su richiesta con le frasi citate ± 2 (%s, %d car)' % (c['esito'], len(c['prompt'])))
    c2 = pg.evaluate(CORREZIONE, [t, frasi[0], 'no'])
    ok('--- PAGINA 1 ---' in c2['prompt'] and frasi[9] in c2['prompt'], "F: 'no' → la pagina intera come prima (%d car)" % len(c2['prompt']))
    pg.evaluate("localStorage.removeItem('imc-quiz-finestra'); localStorage.removeItem('imc-quiz-perche')")
    banco = '\n\n'.join('[[p. %d]]\n%s' % (n, x) for n, x in ((1, t), (2, FONTI[1][1])))
    g = pg.evaluate("([t, c]) => typeof CervelloQuiz.finestra !== 'function' ? '' : CervelloQuiz.finestra([{ nome: '', id: '', pagine: '', testo: t }], c, t)", [banco, [frasi[5]]])
    ok(g.startswith('[[p. 1]]') and all(x in g for x in frasi[3:8]) and frasi[0] not in g and frasi[9] not in g and len(g) < len(banco) / 4,
       'G: CervelloQuiz.finestra con le pagine del banco «[[p. N]]» (%d car su %d)' % (len(g), len(banco)))
    i = pg.evaluate(SOSPESA_F)
    ok(i['sd'] == [] and i['stato'] == 'da_rivedere' and 'Rigenera' in i['rifiuto'] and not any('Distrattori' in m or 'confutazion' in m for m in i['pacchetto'] + (i['motiviDopo'] or []))
       and i['statoDopo'] == 'da_rivedere', 'I: sospesa del cervello con F fuori dal Validatore (%s)' % {k: (v[:60] if isinstance(v, str) else v) for k, v in i.items()})
    ok(not pagina_err, 'E: nessun errore JS (%s)' % pagina_err[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
