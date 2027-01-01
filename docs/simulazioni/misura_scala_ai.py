"""07/12 (specifica capacità, docs/scouting/2026-12-07-capacita-quiz.md, fase 2): fino a quante domande arriva una run e in quanto,
con le chiavi date. STRUMENTO, non test della suite: chiama i fornitori veri e consuma quota (la chiave la mette il proxy).
Percorso reale: CreaQuiz.avvia → coda → CervelloQuiz.generaInCoda (lotti da 6, tetto dei lotti con resa minima 50%).
Fonte fissa: test/fixture-ai/scala/lombroso-genio-vol2.txt (116.832 caratteri, il massimo che una run legge con Gemini).
Uso:  IMC_CHIAVI=gemini,groq,cohere python3 docs/simulazioni/misura_scala_ai.py ETICHETTA [TAGLIE] [RIPETIZIONI_PICCOLE]
      TAGLIE es. 5,10,20,50,100,200 (ordine casuale con seme fisso); le taglie ≤ 20 si ripetono RIPETIZIONI_PICCOLE volte (default 3).
      IMC_MOCK=1: modelli simulati (mock_cervello), per provare lo strumento senza consumare quota.
Uscita: docs/scouting/misure/scala-ETICHETTA.json, salvato dopo ogni run."""
import json, os, random, sys, time
from playwright.sync_api import sync_playwright
RADICE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sys.path.insert(0, os.path.join(RADICE, 'test'))
from comune import servi
sys.path.insert(0, os.path.join(RADICE, 'test', 'corpus'))
from divieto import controlla

ETICHETTA = sys.argv[1] if len(sys.argv) > 1 else 'prova'
TAGLIE = [int(x) for x in (sys.argv[2] if len(sys.argv) > 2 else '5,10,20,50,100,200').split(',')]
RIP = int(sys.argv[3]) if len(sys.argv) > 3 else 3
CHIAVI = os.environ.get('IMC_CHIAVI', 'gemini,groq')
MOCK = os.environ.get('IMC_MOCK') == '1'
if not MOCK: controlla({'id': 'lombroso-genio-vol2', 'fonte': 'https://www.gutenberg.org/ebooks/59417'})
TESTO = open(os.path.join(RADICE, 'test', 'fixture-ai', 'scala', 'lombroso-genio-vol2.txt'), encoding='utf-8').read()
USCITA = os.path.join(RADICE, 'docs', 'scouting', 'misure', 'scala-' + ETICHETTA + '.json')
os.makedirs(os.path.dirname(USCITA), exist_ok=True)
piano = [n for n in TAGLIE for _ in range(RIP if n <= 20 else 1)]
random.Random(7).shuffle(piano)   # ordine casuale ma ripetibile: il carico dei fornitori cambia nel giorno
root = os.environ.get('IMC_TEST_DIST', os.path.join(RADICE, 'dist'))
srv, _ = servi(root)
proxy = os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy')
FALSE = {'gemini': "'AIza' + 'x'.repeat(35)", 'groq': "'gsk_' + 'x'.repeat(48)"}
REGISTRA = """() => { const base = IA.chiedi; window._chiamate = [];
  IA.chiedi = async (m, fase, o) => { const t0 = Date.now(), x = { fase: /revisore delle correzioni/.test(m[0].content) ? 'correzioni' : fase, t0 };
    window._chiamate.push(x);
    try { const r = await base(m, fase, o); Object.assign(x, { ms: Date.now() - t0, prov: r.prov, modello: r.modello, tokIn: r.uso?.in || 0, tokOut: r.uso?.out || 0 }); return r; }
    catch (e) { Object.assign(x, { ms: Date.now() - t0, errore: String(e && e.message || e).slice(0, 160) }); throw e; } }; }"""
runs = []
with sync_playwright() as p:
    b = p.chromium.launch(proxy={'server': proxy, 'bypass': '127.0.0.1,localhost'} if proxy and not MOCK else None)
    for k, n in enumerate(piano):
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block', locale='it-IT')
        if MOCK:
            from mock_cervello import MOCK_CERVELLO
            ctx.add_init_script(MOCK_CERVELLO); ctx.route('https://**/*', lambda r: r.abort())
        pg = ctx.new_page(); pg.on('pageerror', lambda e: print('pageerror:', e, flush=True))
        pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
        pg.evaluate("async () => { await caricaStrumentiQuiz(); }")
        for prov in CHIAVI.split(','):
            pg.evaluate("p => IA.impostaChiave(p, (%s)[p] || 'x'.repeat(40))" % ('{ ' + ', '.join('%s: %s' % kv for kv in FALSE.items()) + ' }'), prov.strip())
        if MOCK: pg.evaluate("() => { const m = mockCervello({ lunga: true }); IA.chiedi = (msg, fase, o) => m(msg, { ...(o || {}), fase }); }")
        pg.evaluate(REGISTRA)
        t0 = time.time(); ora = time.strftime('%H:%M')
        pg.evaluate("t => { void CreaQuiz.avvia({ argomento: 'origine e natura del genio secondo Lombroso', materia: 'Psichiatria', cosa: 'mix di teoria, applicazioni, trabocchetti e problemi', extra: '', nMcq: %d, nFill: 0, fonti: [], testoIncollato: t }); }" % n, TESTO)
        # fine: pillola «pronte» oppure pillola con errore (⚠️); tetto IMC_TETTO_MIN minuti (default 360). Ogni minuto una riga di avanzamento.
        tetto = time.time() + 60 * int(os.environ.get('IMC_TETTO_MIN', '360')); fermo = False; giri = 0
        while not pg.evaluate("() => !!(document.querySelector('.audio-fine') || /⚠️/.test(document.querySelector('.audio-pillola')?.innerText || ''))"):
            if time.time() > tetto: fermo = True; break
            pg.wait_for_timeout(5000); giri += 1
            if giri % 12: continue
            st = pg.evaluate("() => { const c = window._chiamate || []; return { p: (document.querySelector('.audio-pillola')?.innerText || '').replace(/\\s+/g, ' ').slice(0, 90), n: c.length, err: c.filter(x => x.errore).length, ultimo: (c.filter(x => x.errore).pop() || {}).errore || '', prov: [...new Set(c.slice(-5).map(x => x.prov || 'err'))].join(',') }; }")
            print('  … %d min · %s · chiamate %d (errori %d, ultimi fornitori %s) %s' % ((time.time() - t0) // 60, st['p'], st['n'], st['err'], st['prov'], ('· ' + st['ultimo'][:100]) if st['ultimo'] else ''), flush=True)
        r = pg.evaluate("""() => { const q = Stato.tutti('qcreato').pop() || { domande: [] }, c = window._chiamate;
          const perProv = {}; for (const x of c) { const k = x.prov || 'errore'; const s = perProv[k] = perProv[k] || { chiamate: 0, tokIn: 0, tokOut: 0 }; s.chiamate++; s.tokIn += x.tokIn || 0; s.tokOut += x.tokOut || 0; }
          const perFase = {}; for (const x of c) perFase[x.fase] = (perFase[x.fase] || 0) + 1;
          const es = (q.misure || []).filter(m => m.fase === 'esito'), somma = k => es.reduce((t, m) => t + (m[k] || 0), 0);
          return { pillola: document.querySelector('.audio-pillola')?.innerText || '', pronte: q.domande.length, daRivedere: (q.daRivedere || []).length, scartate: q.scartate || 0,
            chiamate: c.length, errori: c.filter(x => x.errore).map(x => x.errore), perProv, perFase, candidate: somma('candidate'), revisionate: somma('revisionate'),
            pronteGiri: somma('pronte'), tokIn: c.reduce((t, x) => t + (x.tokIn || 0), 0), tokOut: c.reduce((t, x) => t + (x.tokOut || 0), 0) }; }""")
        r.update({'n': n, 'ordine': k + 1, 'ora': ora, 's': round(time.time() - t0), 'completo': r['pronte'] >= n, 'oltreTetto': fermo})
        r['tokPerPronta'] = round((r['tokIn'] + r['tokOut']) / r['pronte']) if r['pronte'] else None
        runs.append(r); ctx.close()
        print(n, 'pronte %d/%d' % (r['pronte'], n), '%d s' % r['s'], 'chiamate', r['chiamate'], 'tok/pronta', r['tokPerPronta'], 'per fornitore', r['perProv'], 'errori', len(r['errori']), '«%s»' % r['pillola'][:80], flush=True)
        json.dump({'etichetta': ETICHETTA, 'chiavi': CHIAVI, 'mock': MOCK, 'quando': time.strftime('%Y-%m-%d %H:%M'), 'runs': runs}, open(USCITA, 'w'), ensure_ascii=False, indent=1)
    b.close()
srv.shutdown()
print('salvato', USCITA)
