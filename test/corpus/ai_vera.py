"""Collaudo a corpus · quiz con AI VERA (08/12/2026). STRUMENTO, non test della suite: chiama i fornitori veri e consuma quota
(le chiavi le inietta il proxy della sessione; l'app riceve chiavi finte). Percorso reale: CreaQuiz.avvia → coda → CervelloQuiz.

Fonte: un argomento del corpus scelto dal seme (stessa regola di stress.py, seme «<seme>:quiz»), testo delle sue pagine.
Uscita (locale, test/artifacts/ è ignorata da git: contiene testo del libro e domande): test/artifacts/ai-<seme>-<etichetta>.json con
chiamate (fase, fornitore, modello, token, ms, errori), domande complete e controlli a 0 token:
  C1 citazioni (`cit`) presenti alla lettera nella fonte (spazi e trattini normalizzati) · C2 ≥ 4 opzioni distinte, la prima (la giusta) non vuota
  C3 nessun doppione (stessa radice della domanda).
Uso: IMC_CHIAVI=groq,gemini python3 test/corpus/ai_vera.py --seme N --n 12 --etichetta quiz12
     --n 30 --etichetta groq (con IMC_CHIAVI=groq) per i giri della rampa.
"""
import argparse, json, os, random, re, sys, time, unicodedata
QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(QUI, '..')); sys.path.insert(0, QUI)
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
from scarica import libri, percorso, CARTELLA
from divieto import controlla
from fonte import FONTE   # stessa scelta dell'argomento di stress.py

a = argparse.ArgumentParser()
a.add_argument('--seme', type=int, required=True)
a.add_argument('--n', type=int, default=12)
a.add_argument('--etichetta', default='prova')
a.add_argument('--tetto-min', type=int, default=int(os.environ.get('IMC_TETTO_MIN', '60')))
arg = a.parse_args()
CHIAVI = [x.strip() for x in os.environ.get('IMC_CHIAVI', 'groq,gemini').split(',') if x.strip()]
r = random.Random('%d:quiz' % arg.seme)
LIBRO = r.choice(libri()); SCELTA = r.random()
print('SEME', arg.seme, 'libro', LIBRO['id'], 'chiavi', CHIAVI, 'n', arg.n, flush=True)
controlla(LIBRO)

RADICE = os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', '..', 'dist')))
LINK = os.path.join(RADICE, '__corpus')
if not os.path.islink(LINK): os.symlink(CARTELLA, LINK)
srv, BASE = servi(RADICE)
controlla({**LIBRO, 'pdf': percorso(LIBRO)})

FALSE = {'gemini': "'AIza' + 'x'.repeat(35)", 'groq': "'gsk_' + 'x'.repeat(48)"}
REGISTRA = """() => { const base = IA.chiedi; window._chiamate = []; window._grezze = [];
  IA.chiedi = async (m, fase, o) => { const t0 = Date.now(), x = { fase: /revisore delle correzioni/.test(m[0].content) ? 'correzioni' : fase, t0, car: m.reduce((s, y) => s + String(y.content).length, 0) };
    window._chiamate.push(x);
    try { const r = await base(m, fase, o); Object.assign(x, { ms: Date.now() - t0, prov: r.prov, modello: r.modello, tokIn: r.uso?.in || 0, tokOut: r.uso?.out || 0 });
      // citazioni proposte dal modello prima dei controlli (per capire gli scarti «citazione»): solo in locale, mai in CI.
      // U-212: l'oggetto `cit` com'è (stringa, {t}, {text}…) e le chiavi della domanda, per vedere se un fornitore le scrive altrove
      if (x.fase === 'genera') { const ds = Array.isArray(r.j) ? r.j : (r.j && (r.j.domande || r.j.items)) || []; for (const d of ds) window._grezze.push({ prov: r.prov, q: String(d && d.q || '').slice(0, 160), chiavi: d && typeof d === 'object' ? Object.keys(d) : [], cit: d && d.cit !== undefined ? JSON.parse(JSON.stringify(d.cit)) : null }); }
      return r; }
    catch (e) { Object.assign(x, { ms: Date.now() - t0, errore: String(e && e.message || e).slice(0, 200) }); throw e; } }; }"""

norm = lambda s: re.sub(r'\s+', ' ', re.sub(r'[‐-―­-]', '-', unicodedata.normalize('NFKC', s or ''))).strip().lower()

proxy = os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy')
with sync_playwright() as p:
    b = p.chromium.launch(proxy={'server': proxy, 'bypass': '127.0.0.1,localhost'} if proxy else None)
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    pg = ctx.new_page(); pg.set_default_timeout(600000); errori = []
    pg.on('pageerror', lambda e: errori.append(str(e)[:200]))
    pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
    fonte = pg.evaluate(FONTE, [LIBRO['sha256'], LIBRO['titolo'], LIBRO['materia'], LIBRO['pagine'], SCELTA])
    print('fonte', fonte, flush=True)
    pg.evaluate("async () => { await caricaStrumentiQuiz(); await CodaQuiz.svuotaTutto(); }")
    for prov in CHIAVI:
        pg.evaluate("p => IA.impostaChiave(p, (%s)[p] || 'x'.repeat(40))" % ('{ ' + ', '.join('%s: %s' % kv for kv in FALSE.items()) + ' }'), prov)
    pg.evaluate(REGISTRA)
    t0 = time.time()
    pg.evaluate("n => { void CreaQuiz.avvia({ argomento: window._argomento, materia: %r, cosa: 'mix di teoria, applicazioni, trabocchetti e problemi come nelle schede', extra: '', nMcq: n, nFill: 0, fonti: [], testoIncollato: window._fonte }); }" % LIBRO['materia'], arg.n)
    tetto = time.time() + 60 * arg.tetto_min; fermo = False
    FINE = "() => !!(document.querySelector('.audio-fine') || /⚠️/.test(document.querySelector('.audio-pillola')?.innerText || ''))"
    while True:   # una riga di avanzamento al minuto; nessuna attesa fissa (cricchetto_attese)
        try: pg.wait_for_function(FINE, timeout=60000); break
        except Exception: pass
        if time.time() > tetto: fermo = True; break
        st = pg.evaluate("() => { const c = window._chiamate || []; return [ (document.querySelector('.audio-pillola')?.innerText || '').replace(/\\s+/g, ' ').slice(0, 90), c.length, c.filter(x => x.errore).length, [...new Set(c.slice(-4).map(x => x.prov || 'err'))].join('/'), (c.filter(x => x.errore).pop() || {}).errore || '' ]; }")
        print('  … %d min · %s · chiamate %d (errori %d) · %s %s' % ((time.time() - t0) // 60, st[0], st[1], st[2], st[3], ('· ultimo errore: ' + st[4][:140]) if st[4] else ''), flush=True)
    out = pg.evaluate("""() => { const q = Stato.tutti('qcreato').filter(x => !x.deleted).pop() || { domande: [] }, c = window._chiamate;
      const perProv = {}; for (const x of c) { const k = (x.prov || 'errore') + (x.modello ? ':' + x.modello : ''); const s = perProv[k] = perProv[k] || { chiamate: 0, tokIn: 0, tokOut: 0, fasi: {} }; s.chiamate++; s.tokIn += x.tokIn || 0; s.tokOut += x.tokOut || 0; s.fasi[x.fase] = (s.fasi[x.fase] || 0) + 1; }
      const grezze = window._grezze || []; const motivi = {}; for (const m of (q.misure || []).filter(m => m.fase === 'esito')) for (const [k, n] of Object.entries(m.motivi || {})) motivi[k] = (motivi[k] || 0) + n;
      return { grezze, motivi, misure: q.misure || [], pillola: document.querySelector('.audio-pillola')?.innerText || '', domande: q.domande, daRivedere: q.daRivedere || [], scartate: q.scartate || 0,
        chiamate: c, perProv, tokIn: c.reduce((t, x) => t + (x.tokIn || 0), 0), tokOut: c.reduce((t, x) => t + (x.tokOut || 0), 0), fonte: window._fonte, argomento: window._argomento }; }""")
    b.close()

F = norm(out['fonte'])
controlli = []
radici = {}
for i, d in enumerate(out['domande']):
    cits = d.get('cit') or []   # citazioni della domanda (campo `cit`), ognuna «[[fonte, p. N]] testo» o testo
    cits = [re.sub(r'^\[\[[^\]]*\]\]\s*', '', str(c if isinstance(c, str) else (c.get('testo') or c.get('t') or ''))) for c in (cits if isinstance(cits, list) else [cits])]
    c1 = bool(cits) and all(norm(c)[:160] in F for c in cits if c)
    c2 = isinstance(d.get('o'), list) and len(d['o']) >= 4 and bool(str(d['o'][0]).strip()) and len(set(map(str, d['o']))) == len(d['o'])   # la giusta è la prima (si mescola a schermo)
    rad = norm(d.get('q', ''))[:60]; c3 = rad not in radici; radici[rad] = i
    controlli.append({'i': i, 'C1': c1, 'C2': c2, 'C3': c3})
s = time.time() - t0
pronte = len(out['domande'])
riassunto = {'seme': arg.seme, 'libro': LIBRO['id'], 'etichetta': arg.etichetta, 'chiavi': CHIAVI, 'n': arg.n, 'pronte': pronte, 'daRivedere': len(out['daRivedere']),
             'scartate': out['scartate'], 's': round(s), 'oltreTetto': fermo, 'chiamate': len(out['chiamate']), 'errori': [x['errore'] for x in out['chiamate'] if x.get('errore')],
             'tokIn': out['tokIn'], 'tokOut': out['tokOut'], 'tokPerPronta': round((out['tokIn'] + out['tokOut']) / pronte) if pronte else None, 'perProv': out['perProv'],
             'motivi': out['motivi'], 'C1': sum(c['C1'] for c in controlli), 'C2': sum(c['C2'] for c in controlli), 'C3': sum(c['C3'] for c in controlli), 'erroriPagina': errori, 'pillola': out['pillola'][:120]}
os.makedirs(os.path.join(QUI, '..', 'artifacts'), exist_ok=True)
json.dump({**riassunto, 'fonteInfo': fonte, 'argomento': out['argomento'], 'controlli': controlli, 'misure': out['misure'], 'domande': out['domande'], 'daRivedereDomande': out['daRivedere'], 'chiamateTutte': out['chiamate'], 'grezze': out['grezze'], 'fonte': out['fonte']},
          open(os.path.join(QUI, '..', 'artifacts', 'ai-%d-%s.json' % (arg.seme, arg.etichetta)), 'w'), ensure_ascii=False, indent=1)
print(json.dumps(riassunto, ensure_ascii=False, indent=1))
