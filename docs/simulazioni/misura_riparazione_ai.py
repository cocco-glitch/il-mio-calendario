"""07/12 (riparazione mirata, baseline R07 passo 1): «token per domanda pronta» e rifiuti del revisore con un'AI VERA.
STRUMENTO, non test della suite (sta qui e non in test/: le attese della quota del fornitore non sono attese di un E2E): chiama il fornitore reale e consuma quota.
Prova fissa: i 3 testi di test/fixture-ai/riparazione (2 di fisiologia + 1 di psichiatria «mai usato»), 6 multiple per quiz,
Crea quiz con testo incollato (CervelloQuiz.crea, fino a 3 giri), RIPETIZIONI giri per testo.
La chiave non è nel codice: nel cloud la inserisce il proxy della sessione (Authorization: Bearer); qui l'app ha una chiave finta.
Uso:  python3 docs/simulazioni/misura_riparazione_ai.py ETICHETTA [RIPETIZIONI]   → docs/scouting/misure/riparazione-ETICHETTA.json"""
import json, os, re, statistics, subprocess, sys, time
from playwright.sync_api import sync_playwright
RADICE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sys.path.insert(0, os.path.join(RADICE, 'test'))
from comune import servi
sys.path.insert(0, os.path.join(RADICE, 'test', 'corpus'))
from divieto import controlla

ETICHETTA = sys.argv[1] if len(sys.argv) > 1 else 'prova'
RIP = int(sys.argv[2]) if len(sys.argv) > 2 else 3
QUI = os.path.join(RADICE, 'test')
TESTI = sorted(f for f in os.listdir(os.path.join(QUI, 'fixture-ai', 'riparazione')) if f.endswith('.txt'))
controlla([{'id': f, 'testo': 'sì'} for f in TESTI])   # 01/01/2027: nessuno ha scritto da dove vengono questi testi. Chi lo sa aggiunge «fonte»
root = os.environ.get('IMC_TEST_DIST', os.path.join(RADICE, 'dist'))
srv, _ = servi(root)
proxy = os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy')
CREA = """async ([testo, argomento]) => {
  await caricaStrumentiQuiz(); await caricaChunk('quiz-cervello.js', () => typeof CervelloQuiz !== 'undefined');
  const t0 = Date.now();
  try {
    const r = await CervelloQuiz.crea({ argomento, materia: 'Medicina', cosa: 'mix di teoria, applicazioni, trabocchetti e problemi', extra: '', fonti: [], testoIncollato: testo, nMcq: 6, nFill: 0 }, () => {});
    return { ok: true, ms: Date.now() - t0, misure: r.misure || [], pronte: r.domande.length, daRivedere: (r.daRivedere || []).length, scartate: r.scartate, modelli: r.modelli };
  } catch (e) { return { ok: false, ms: Date.now() - t0, errore: String(e && e.message || e) }; }
}"""

def somma(ms, k): return sum(m.get(k) or 0 for m in ms)
runs = []
with sync_playwright() as p:
    b = p.chromium.launch(proxy={'server': proxy, 'bypass': '127.0.0.1,localhost'} if proxy else None)
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block', locale='it-IT')
    pg = ctx.new_page(); pg.on('pageerror', lambda e: print('pageerror:', e))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    # 07/12: chiavi finte dei fornitori scelti (IMC_CHIAVI, es. «gemini,groq»): il proxy mette quelle vere. Default: sola Gemini (baseline del mattino)
    for prov in os.environ.get('IMC_CHIAVI', 'gemini').split(','):
        pg.evaluate("p => IA.impostaChiave(p, ({ gemini: 'AIza' + 'x'.repeat(35), groq: 'gsk_' + 'x'.repeat(48) })[p] || 'x'.repeat(40))", prov.strip())
    # 07/12: Gemini risponde 503 «high demand» a circa 1 richiesta su 3 e il router non passa ai modelli «flash» (vedi scheda, «Osservazioni»).
    # Il 503 arriva prima dell'elaborazione (nessun token): la misura ripete la sola chiamata rifiutata, fino a 5 volte, e conta le riprove.
    pg.evaluate("""() => { const base = IA.chiedi; window._riprove = 0;
      IA.chiedi = async (...a) => { for (let i = 0; ; i++) { try { return await base(...a); } catch (e) {
        if (i >= 5 || !/demand|503|pausa|Nessun modello/i.test(String(e && e.message || e))) throw e;
        window._riprove++; await new Promise(ok => setTimeout(ok, 20000 * (i + 1))); } } }; }""")
    for k in range(RIP):
        for f in TESTI:
            testo = open(os.path.join(QUI, 'fixture-ai', 'riparazione', f), encoding='utf-8').read()
            for t in range(4):   # fornitore in pausa o sovraccarico (503 «high demand»): si aspetta e si ripete il run, non si conta come dato
                r = pg.evaluate(CREA, [testo, f[:-4].replace('-', ' ')])
                if r['ok'] or not re.search(r'pausa|demand|limit|429|503|Nessun modello', r.get('errore', '')): break
                print('   attesa 65 s:', r['errore'][:100], flush=True); time.sleep(65)
            r['testo'] = f; r['giro'] = k + 1; r['tentativi'] = t + 1; r['riprove503'] = pg.evaluate('window._riprove'); pg.evaluate('window._riprove = 0')
            ms = [m for m in r.get('misure', []) if m['fase'] != 'esito']; es = [m for m in r.get('misure', []) if m['fase'] == 'esito']
            r['sintesi'] = {'chiamate': len(ms), 'tokIn': somma(ms, 'tokIn'), 'tokOut': somma(ms, 'tokOut'), 'carIn': somma(ms, 'caratteri'), 'carOut': somma(ms, 'uscita'),
                            'candidate': somma(es, 'candidate'), 'revisionate': somma(es, 'revisionate'), 'pronteGiri': somma(es, 'pronte'),
                            'riparate': somma(es, 'riparate'), 'riuscite': somma(es, 'riuscite'), 'tokRipara': sum((m.get('tokIn') or 0) + (m.get('tokOut') or 0) for m in ms if m['fase'] == 'ripara')}   # 07/12 fase A
            runs.append(r)
            os.makedirs(os.path.join(RADICE, 'docs', 'scouting', 'misure'), exist_ok=True)   # salvataggio parziale dopo ogni run
            json.dump({'parziale': True, 'run': runs}, open(os.path.join(RADICE, 'docs', 'scouting', 'misure', 'riparazione-%s.json' % ETICHETTA), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            print(f, k + 1, 'ok' if r['ok'] else 'ERRORE ' + r.get('errore', '')[:120], r['sintesi'], 'pronte', r.get('pronte'), 'motivi', {c: n for m in r.get('misure', []) for c, n in (m.get('motivi') or {}).items()}, 'riprove', r.get('riprove503'), '%.0f s' % (r['ms'] / 1000), flush=True)
    b.close()
srv.shutdown()

buoni = [r for r in runs if r['ok'] and r.get('pronte')]
def per_pronta(r): return (r['sintesi']['tokIn'] + r['sintesi']['tokOut']) / r['pronte']
motivi = {}
for r in runs:
    for m in r.get('misure', []):
        for c, n in (m.get('motivi') or {}).items(): motivi[c] = motivi.get(c, 0) + n
tot = {k: sum(r['sintesi'][k] for r in runs) for k in ('chiamate', 'tokIn', 'tokOut', 'carIn', 'carOut', 'candidate', 'revisionate', 'pronteGiri', 'riparate', 'riuscite', 'tokRipara')}
riass = {'etichetta': ETICHETTA, 'chiavi': os.environ.get('IMC_CHIAVI', 'gemini'), 'commit': subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True).stdout.strip(), 'quando': time.strftime('%Y-%m-%d %H:%M'),
         'run': len(runs), 'riusciti': len(buoni), 'totali': tot, 'motivi': motivi,
         'tokPerPronta': {'media': round(statistics.mean(map(per_pronta, buoni))) if buoni else None, 'ds': round(statistics.stdev(map(per_pronta, buoni))) if len(buoni) > 1 else None,
                          'aggregato': round((tot['tokIn'] + tot['tokOut']) / max(1, sum(r['pronte'] for r in buoni)))},
         'resa': round(tot['pronteGiri'] / max(1, tot['candidate']), 3), 'rifiutoRevisore': round(1 - tot['pronteGiri'] / max(1, tot['revisionate']), 3),
         'riprove503': sum(r.get('riprove503', 0) for r in runs),
         'caratteriPerToken': round(tot['carIn'] / max(1, tot['tokIn']), 2)}
print(json.dumps(riass, ensure_ascii=False, indent=1))
os.makedirs(os.path.join(RADICE, 'docs', 'scouting', 'misure'), exist_ok=True)
json.dump({'riassunto': riass, 'run': runs}, open(os.path.join(RADICE, 'docs', 'scouting', 'misure', 'riparazione-%s.json' % ETICHETTA), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
