# E1 (05/12/2026): rotazione AI su tutti i fornitori e failover automatico.
# Coda reale (CodaQuizRunner.avanza → cervello → IA.chiedi) con 5 fornitori finti, nessun `chiama` iniettato.
#  A) 30 domande con le 5 chiavi: almeno 3 fornitori usati, nessuno oltre il 60% delle richieste. 13/12 notte (Cohere ritirato, restano
#     Groq e Gemini): entrambi usati, nessuno oltre il 75% (la quota equa è 50%; prima 60% su 3 fornitori, quota equa 33%).
#  B) 30 domande con 1 timeout, 1 HTTP 500 e 1 JSON malformato iniettati: 30/30, 0 tocchi, 0 pause incerte, 0 doppioni.
#  C) Strict Privacy: un fornitore con trainsOnFreeTier non riceve richieste.
#  D) riga di diagnostica compatta («Gemini 4 · Groq 3 · … · 1 errore → ripresa su …»).
import os, http.server, threading, functools, json
from playwright.sync_api import sync_playwright

RADICE = os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
http.server.ThreadingHTTPServer.request_queue_size = 128
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'
class Muto(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Muto, directory=RADICE))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

FONTE = "Una leva è una macchina semplice costituita da un'asta rigida che può ruotare attorno a un punto fisso detto fulcro."
TESTO = ' '.join([FONTE] * 6)

FINTI = r"""
window.preparaE1 = (opz = {}) => {
  Object.keys(localStorage).filter(k => /^imc-(ai-|groq-chiave|gemini-chiave|modelli-)/.test(k)).forEach(k => localStorage.removeItem(k));
  IA.azzera();
  const chiavi = { groq: 'gsk_finta', gemini: 'AIza-finta' };
  for (const p of IA.PROVS) IA.impostaChiave(p, chiavi[p]);
  for (const p of IA.PROVS) IA.impostaTimeout(p, { primoByte: 400, risposta: 400, totale: 800 });
  const MODELLI = { groq: ['openai/gpt-oss-120b', 'openai/gpt-oss-20b'], googleapis: ['gemini-3.1-flash-lite', 'gemini-3.8-flash', 'gemini-4-hydrogen'] };   // 12/12 xkiro, 13/12 Requesty e Cohere ritirati
  window.E1 = { log: [], guasti: (opz.guasti || []).slice(), gen: 0, k: 0, difettosi: opz.difettosi || [], rotti: opz.rotti || [] };
  const mcq = i => ({ lv: ['Sbarramento','Applicativo','Trabocchetto','Problema'][i % 4],
    q: ['Fulcro','Bicipite','Avambraccio','Testa','Colonna','Braccio','Resistenza','Motrice','Asta','Guadagno','Rotazione','Equilibrio','Momento','Forbici','Carriola','Pinzette','Piede','Caviglia','Gomito','Ginocchio','Mandibola','Remo','Altalena','Martello'][i % 24]
      + ' ' + ['alfa','beta','gamma','delta','epsilon','zeta','eta','theta','iota','kappa','lambda','mu','nu','xi','omicron','pi','rho','sigma','tau','upsilon','phi','chi','psi','omega'][(i * 7) % 24]
      + ' ' + i + ' w' + i + 'a w' + i + 'b w' + i + 'c w' + i + 'd: quale affermazione è corretta?',
    o: ['Giusta ' + i, 'Sbagliata A' + i + ' più lunga', 'Sbagliata B' + i + ' più lunga', 'Sbagliata C' + i + ' più lunga', 'Sbagliata D' + i + ' più lunga'],
    e: ['Cosa chiede: x', 'Il concetto: y', 'Passaggio 1: z', 'In sintesi: w'], ew: ['a','b','c','d'], r: 'Leve, p. 1',
    cit: [{ t: "Una leva è una macchina semplice costituita da un'asta rigida che può ruotare attorno a un punto fisso detto fulcro", f: 'Leve, p. 1' }] });
  window.fetch = async (u, o = {}) => {
    u = String(u); const host = new URL(u).host, p = host.split('.').slice(-2, -1)[0], prov = p === 'googleapis' ? 'gemini' : p;
    if (u.endsWith('/models')) return new Response(JSON.stringify({ data: MODELLI[p].map(id => ({ id })) }));
    const b = JSON.parse(o.body), sys = b.messages[0].content, us = b.messages[1].content;
    const fase = sys.includes('revisore delle correzioni') ? 'correzioni' : sys.includes('revisore') ? 'revisione' : 'genera';
    E1.log.push([prov, b.model, fase]);
    if (E1.rotti.includes(prov)) return new Response(JSON.stringify({ error: { message: 'server' } }), { status: 500 });   // E3: fornitore sempre guasto
    if (fase === 'genera') {
      E1.gen++;
      // guasti alla 2ª, 4ª e 6ª generazione: il primo della lista è il prossimo
      if (E1.guasti.length && E1.gen % 2 === 0) {
        const g = E1.guasti.shift(); E1.log[E1.log.length - 1].push(g);
        if (g === 'timeout') return await new Promise((_, no) => o.signal.addEventListener('abort', () => no(new DOMException('aborted', 'AbortError'))));
        if (g === '500') return new Response(JSON.stringify({ error: { message: 'server' } }), { status: 500 });
        if (g === 'json') return new Response(JSON.stringify({ choices: [{ message: { content: 'non è json {' } }] }));
      }
    }
    let out;
    if (fase === 'correzioni') out = { correzioni: JSON.parse(us.split('\n')[1]).map(d => ({ i: d.i, problema: '' })) };
    else if (fase === 'revisione') {
      const bl = us.split('DOMANDE:')[1].split('FONTI:')[0].trim().split(/\n\n(?=\d+\))/);
      out = { esiti: bl.map(x => { const m = x.match(/\n\s+([A-E])\) Giusta/); return { i: +x.match(/^(\d+)\)/)[1], applicazione_verificata: true, risposta: m ? m[1] : 'A', ambigua: false, errori_contenuto: '', errori_italiano: '' }; }) };
    } else { const nm = +((us.match(/Scrivi (\d+) domande a risposta multipla/) || [])[1] || 0); out = { domande: Array.from({ length: nm }, () => E1.difettosi.includes(prov) ? { ...mcq(E1.k++), q: 'Corta?' } : mcq(E1.k++)) }; }
    return new Response(JSON.stringify({ choices: [{ message: { content: JSON.stringify(out) } }] }), { status: 200 });
  };
};
window.corsaE1 = async (id, quantita, opz = {}) => {
  await caricaStrumentiQuiz(); const a = CodaQuiz.accountAttuale();
  const l = await CodaQuizRunner.creaDaTesto(a, window.TESTO_E1, { quantita, argomento: 'fulcro della leva', materia: 'Fisica', ...opz }, id);
  const esiti = []; let spost = 0, l2 = l;
  for (let i = 0; i < 40; i++) {
    const r = await CodaQuizRunner.avanza(a, 'e1', { soloLavori: [l.id], ora: () => Date.now() + spost });
    esiti.push(r.esito + (r.errore ? ': ' + r.errore.slice(0, 120) : ''));
    if (r.lavoro) l2 = r.lavoro;
    if (r.esito === 'rimandato') spost = r.prossimoTentativoIl - Date.now() + 1;   // ripresa automatica, senza tocchi
    if (r.esito === 'pausa_incerta' || (r.lavoro && ['completato', 'in_pausa', 'annullato'].includes(r.lavoro.stato))) break;
  }
  const fin = (await CodaQuiz.lista(a)).find(x => x.id === l.id), dom = (fin.risultati || []).map(q => q.domanda);
  const per = {}; for (const [p] of E1.log) per[p] = (per[p] || 0) + 1;
  return { stato: fin.stato, pronte: dom.length, uniche: new Set(dom).size, esiti, per, tot: E1.log.length, log: E1.log, riga: IA.rigaDiagnostica ? IA.rigaDiagnostica() : '' };
};
0;   // valore finale non-funzione: Playwright invoca l'espressione se è una funzione
"""

with sync_playwright() as p:
    pg = p.chromium.launch().new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}, locale='it-IT').new_page()
    pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate("t => { window.TESTO_E1 = t; }", TESTO)
    pg.evaluate(FINTI)

    # A) distribuzione con tutte e 5 le chiavi
    r = pg.evaluate("async () => { preparaE1(); return await corsaE1('e1-a', 30); }")
    quota = {k: round(v / r['tot'], 2) for k, v in r['per'].items()}
    print('     A: %s richieste · per fornitore %s · quote %s' % (r['tot'], r['per'], quota))
    ok(r['stato'] == 'completato' and r['pronte'] == 30, 'A: 30/30 domande pronte (%s, %s)' % (r['stato'], r['pronte']))
    ok(sorted(r['per']) == ['gemini', 'groq'], 'A: entrambi i fornitori usati (%d: %s)' % (len(r['per']), sorted(r['per'])))
    ok(max(quota.values()) <= 0.75, 'A: nessun fornitore oltre il 75%% (massimo %.0f%%)' % (100 * max(quota.values())))
    rev = [x for x in r['log'] if x[2] == 'revisione']; gen = [x for x in r['log'] if x[2] == 'genera']
    ok(len(rev) == len(gen) and all(rv[0] != g[0] for g, rv in zip(gen, rev)), 'A: il revisore cieco usa sempre un fornitore diverso dal generatore')

    # B) tre guasti iniettati: timeout, HTTP 500, JSON malformato
    r = pg.evaluate("async () => { preparaE1({ guasti: ['timeout', '500', 'json'] }); return await corsaE1('e1-b', 30); }")
    guasti = [x for x in r['log'] if len(x) > 3]
    print('     B: %s richieste · per fornitore %s · guasti %s' % (r['tot'], r['per'], guasti))
    print('     B: esiti %s' % r['esiti'])
    ok(len(guasti) == 3, 'B: i 3 guasti sono stati davvero iniettati (%d)' % len(guasti))
    ok(r['stato'] == 'completato' and r['pronte'] == 30, 'B: 30/30 domande nonostante i guasti (%s, %s)' % (r['stato'], r['pronte']))
    ok(not any(e.startswith('pausa_incerta') for e in r['esiti']) and r['stato'] != 'in_pausa', 'B: 0 lavori in pausa incerta')
    ok(not any(e.startswith('rimandato') for e in r['esiti']), 'B: nessun rinvio, il failover avviene nella stessa richiesta')
    ok(r['uniche'] == r['pronte'], 'B: 0 doppioni (%d uniche su %d)' % (r['uniche'], r['pronte']))
    ok(r['riga'] and '3 tentativi falliti' in r['riga'] and '→ ripresa su' in r['riga'], 'D: riga di diagnostica compatta: «%s»' % r['riga'])

    # C) Strict Privacy: i fornitori che addestrano sul piano gratuito restano esclusi
    r = pg.evaluate("""async () => { preparaE1(); IA.impostaOpzione('strictPrivacy', true);
      try { return await corsaE1('e1-c', 10); } finally { IA.impostaOpzione('strictPrivacy', false); } }""")
    ok(r['pronte'] == 10 and 'gemini' not in r['per'], 'C: Strict Privacy esclude il fornitore che addestra, Gemini (%s)' % r['per'])

    # E) E3 (prima xkiro e Requesty, poi Cohere, ritirati il 12 e il 13/12). Con due fornitori i casi sono due corse:
    #    E1 Gemini scrive sempre domande difettose (scartate dai controlli locali): il peso per qualità lo porta in riserva;
    #    E2 Gemini risponde sempre 500: il fornitore guasto paga il turno e non resta primo a ogni richiesta.
    #    06/12: lotti da 5 fissati qui. Con il lotto predefinito (6) bastano 7 richieste e la rotazione non dà mai un turno di scrittura
    #    al fornitore difettoso: il controllo della riserva non verrebbe messo alla prova.
    r = pg.evaluate("async () => { preparaE1({ difettosi: ['gemini'] }); return await corsaE1('e1-e', 30, { maxPerBatch: 5 }); }")
    gen = [x for x in r['log'] if x[2] == 'genera']; gx = sum(1 for x in gen if x[0] == 'gemini')
    s = pg.evaluate("() => IA.sli()")
    print('     E1: %s richieste genera · gemini %d · per fornitore %s · SLI %s · %s' % (len(gen), gx, r['per'], s, r['riga']))
    ok(r['stato'] == 'completato' and r['pronte'] == 30, 'E1: 30/30 domande anche con un fornitore difettoso (%s, %s)' % (r['stato'], r['pronte']))
    q = {x['prov']: x for x in pg.evaluate("() => IA.qualita()")}
    ok('gemini' in q and q['gemini']['buone'] == 0, 'E1: la qualità di Gemini è misurata (0 valide su %s)' % (q.get('gemini') or {}).get('totali'))
    ok(gx <= 12, 'E1: dopo la riserva Gemini scrive pochi lotti (%d su %d)' % (gx, len(gen)))
    ok('domande valide' in r['riga'] and s['totali'] > 0, 'E1: SLI «domande valide x/y» nella riga di diagnostica')
    rs = pg.evaluate("async () => { IA.azzera(); IA.segnalaQualita('genera', 'gemini', 0, 8); IA.segnalaQualita('genera', 'groq', 8, 8); const p = await IA.pianificaBudgetCaratteri('genera', 2000); return { riga: IA.rigaDiagnostica(), primo: p && p.prov, x: IA.qualita().find(x => x.prov === 'gemini'), s: IA.sli() }; }")
    ok('Gemini in riserva (qualità 0%)' in rs['riga'] and rs['x']['escluso'] and rs['primo'] != 'gemini', 'E1: con 8 domande e 0 valide Gemini passa in riserva («%s», primo %s)' % (rs['riga'], rs['primo']))
    ok(rs['s'] == {'buone': 8, 'totali': 16, 'sottoSlo': True}, 'E1: SLI 8/16 = 50%% sotto l\'obiettivo del 90%% %s' % rs['s'])
    r = pg.evaluate("async () => { preparaE1({ rotti: ['gemini'] }); return await corsaE1('e1-e2', 30, { maxPerBatch: 5 }); }")
    gen = [x for x in r['log'] if x[2] == 'genera']; gc = sum(1 for x in gen if x[0] == 'gemini')
    print('     E2: %s richieste genera · gemini %d · per fornitore %s · %s' % (len(gen), gc, r['per'], r['riga']))
    ok(r['stato'] == 'completato' and r['pronte'] == 30, 'E2: 30/30 domande anche con un fornitore sempre guasto (%s, %s)' % (r['stato'], r['pronte']))
    ok(gc <= len(gen) // 3, 'E2: il fornitore sempre guasto non resta primo: %d tentativi su %d' % (gc, len(gen)))

print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
for e in err: print('  ' + e)
srv.shutdown()
raise SystemExit(1 if err else 0)
