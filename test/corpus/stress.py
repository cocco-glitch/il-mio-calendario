"""Collaudo a corpus · stress a 0 token (08/12/2026): Crea quiz vero (CreaQuiz.avvia, coda, revisore) con il cervello finto
(test/mock_cervello.py) su un capitolo VERO del corpus, scala 10/20/50/100/200/400/1.000 domande.

Il seme sceglie libro e capitolo; la fonte è il testo delle pagine del capitolo letto con pdf.js (mai stampato).
Per ogni N misura: domande pronte, lotti chiesti (tetto ceil(N/6×2)+3), tempo, compiti lunghi del thread principale
(PerformanceObserver 'longtask'), peso del quiz salvato, apertura del quiz (primo fotogramma con la domanda).
Regole: S1 pronte = min(N, tetto dichiarato dall'app) · S2 lotti ≤ ceil(N/6×2)+3 · S3 nessun errore di pagina ·
S4 nessun compito lungo oltre 1 s · S5 apertura del quiz < 2 s.
Uso: python3 test/corpus/stress.py [--seme N] [--scala 10,20,50] ; esito in test/artifacts/stress-<seme>.json (solo numeri).
"""
import argparse, json, math, os, random, sys, time
QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(QUI, '..')); sys.path.insert(0, QUI)
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
from mock_cervello import MOCK_CERVELLO
from scarica import libri, percorso, CARTELLA

a = argparse.ArgumentParser()
a.add_argument('--seme', type=int, default=int(os.environ['IMC_SEME']) if os.environ.get('IMC_SEME') else None)
a.add_argument('--scala', default='10,20,50,100,200,400,1000')
arg = a.parse_args()
SEME = arg.seme if arg.seme is not None else random.SystemRandom().randrange(1, 10 ** 6)
r = random.Random('%d:stress' % SEME)
LIBRO = r.choice(libri())
print('SEME', SEME, 'libro', LIBRO['id'], flush=True)

RADICE = os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', '..', 'dist')))
LINK = os.path.join(RADICE, '__corpus')
if not os.path.islink(LINK): os.symlink(CARTELLA, LINK)
srv, BASE = servi(RADICE)
percorso(LIBRO)

FONTE = """async ([sha, titolo, materia, pagine, scelta]) => {
  await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
  const b = new Uint8Array(await (await fetch('/__corpus/' + sha + '.pdf')).arrayBuffer());
  await PdfCache.conserva('locale-' + sha, b, 'v1');
  const lib = { id: 'cx-' + sha.slice(0, 8), type: 'libro', updatedAt: 0, nome: titolo, materia, fonte: 'auto', mappa: null, pdf: [{ nome: titolo + '.pdf', id: 'locale-' + sha, versione: 'v1', pagine }] };
  await Stato.salva(lib, true);
  const voci = await Biblioteca.estraiIndice(Stato.prendi(lib.id)), l = Stato.prendi(lib.id), tr = l.mappa && l.mappa.tratti[0], sc = tr ? tr.pdfDa - (+tr.stampDa || 1) : 0;
  // argomento scelto dal seme fra quelli con un intervallo credibile (2–15 pagine, in avanti)
  const buone = voci.map((v, i) => [i, v.pagina, i + 1 < voci.length ? voci[i + 1].pagina - 1 : v.pagina]).filter(x => x[2] - x[1] >= 1 && x[2] - x[1] <= 14);
  const [i, da, a] = buone[Math.floor(scelta * buone.length)];
  const testo = []; await TestoPdf.con(new Blob([await PdfCache.prendi('locale-' + sha, undefined, 'v1', true)]), async pdf => {
    for (let p = da + sc; p <= a + sc; p++) testo.push(await TestoPdf.pagina(pdf, p)); });
  window._fonte = testo.join('\\n\\n'); window._argomento = voci[i].capitolo;
  return { voce: i, pagine: a - da + 1, caratteri: window._fonte.length };
}"""

PREPARA = """async () => {
  await caricaStrumentiQuiz(); await CodaQuiz.svuotaTutto(); IA.impostaChiave('groq', 'gsk_' + 'x'.repeat(48));
  window._lotti = 0; window._lunghi = []; window._err = [];
  try { new PerformanceObserver(l => l.getEntries().forEach(e => window._lunghi.push(Math.round(e.duration)))).observe({ type: 'longtask', buffered: false }); } catch (e) { console.warn(e); }
  const m = mockCervello({ genera: () => { window._lotti++; } });
  IA.chiedi = (msg, fase, o) => m(msg, { ...(o || {}), fase });
  document.querySelectorAll('.audio-pillola').forEach(x => x.remove());
}"""

scala = [int(x) for x in arg.scala.split(',')]
esito = {'seme': SEME, 'libro': LIBRO['id'], 'scala': {}}
rossi = []
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.add_init_script(MOCK_CERVELLO)
    ctx.route('https://**/*', lambda q: q.abort())
    pg = ctx.new_page(); pg.set_default_timeout(600000); errori = []
    pg.on('pageerror', lambda e: errori.append(str(e)[:160]))
    pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
    esito['fonte'] = pg.evaluate(FONTE, [LIBRO['sha256'], LIBRO['titolo'], LIBRO['materia'], LIBRO['pagine'], r.random()])
    print('fonte', esito['fonte'], flush=True)
    for n in scala:
        pg.evaluate(PREPARA); e0 = len(errori)
        t = time.time()
        pg.evaluate("n => { CreaQuiz.avvia({ argomento: window._argomento, materia: 'Corpus', cosa: 'mcq', extra: '', nMcq: n, nFill: 0, fonti: [], testoIncollato: window._fonte }); }", n)
        try:
            pg.wait_for_selector('.audio-fine', timeout=int(60000 + n * 1500)); finito = True
        except Exception:
            finito = False
        s = round(time.time() - t, 1)
        m = pg.evaluate("() => { const q = Stato.tutti('qcreato').filter(x => !x.deleted).pop(); return { pronte: q ? q.domande.length : 0, sospese: q && q.daRivedere ? q.daRivedere.length : 0, kb: q ? Math.round(JSON.stringify(q).length / 1024) : 0, lotti: window._lotti, lunghi: window._lunghi.slice() }; }")
        apertura = None
        if finito:
            t1 = time.time(); pg.locator('.audio-fine').first.click()
            try: pg.wait_for_selector('.qz-app .qz-opz', timeout=20000); apertura = round(time.time() - t1, 2)
            except Exception: apertura = -1
            pg.keyboard.press('Escape'); pg.evaluate("() => document.querySelectorAll('.visore, .foglio-sfondo, dialog, .quiz, .audio-pillola').forEach(x => x.remove())")
        tetto = math.ceil(n / 6 * 2) + 3
        ko = []
        if not finito: ko.append('S1 non finito in %ds' % s)
        elif m['pronte'] != min(n, 200) and m['pronte'] != n: ko.append('S1 pronte %d su %d' % (m['pronte'], n))
        if m['lotti'] > tetto: ko.append('S2 lotti %d > %d' % (m['lotti'], tetto))
        if len(errori) > e0: ko.append('S3 errori %s' % errori[e0:e0 + 2])
        if m['lunghi'] and max(m['lunghi']) > 1000: ko.append('S4 compito lungo %d ms' % max(m['lunghi']))
        if apertura is not None and (apertura < 0 or apertura > 2): ko.append('S5 apertura %s s' % apertura)
        esito['scala'][n] = {**m, 'lunghiN': len(m['lunghi']), 'lunghiMax': max(m['lunghi'] or [0]), 'lunghi': None, 's': s, 'apertura': apertura, 'tetto': tetto, 'ko': ko}
        print(('  ok  ' if not ko else ' FAIL ') + 'N=%-5d pronte %-4d lotti %-4d/%-4d %6.1fs  lunghi %3d (max %4d ms)  quiz %4d KB  apertura %s  %s' % (
            n, m['pronte'], m['lotti'], tetto, s, len(m['lunghi']), max(m['lunghi'] or [0]), m['kb'], apertura, ' · '.join(ko)), flush=True)
        rossi += ko
    b.close()
os.makedirs(os.path.join(QUI, '..', 'artifacts'), exist_ok=True)
json.dump(esito, open(os.path.join(QUI, '..', 'artifacts', 'stress-%d.json' % SEME), 'w'), ensure_ascii=False, indent=1)
print('STRESS seme %d: %d regole violate' % (SEME, len(rossi)))
sys.exit(1 if rossi else 0)
