"""16/12/2026 (R5 «Foto della pagina nei quiz», scheda docs/scouting/2026-12-16-foto-nei-quiz.md): banco della foto dopo la risposta.
STRUMENTO di misura, non test della suite. Domande vere del motore (test/artifacts/coda-*.json, campi `citazioni` e `domanda`) contro le
pagine vere dei PDF del corpus (IMC_CORPUS, predefinita ~/.cache/imc-corpus), con le funzioni pubblicate: PaginaLibro.righe e
QuizFoto.punta (dist/pagina-libro.js, dist/quiz-foto.js), pdf.js di public/lib.

Per ogni domanda (al più --n per libro, seme fisso, senza doppioni):
- trovata: la pagina citata, o quella dopo o prima (come candidate() dell'app), passa il controllo (foto mostrata);
- giusta: dentro la finestra mostrata c'è almeno metà delle coppie di parole della citazione;
- falso positivo: la stessa domanda su una pagina di controllo con testo (citata ±9, o la più vicina con testo) passa il controllo;
Senza citazione l'app non mostra la foto (16/12: le parole di domanda e risposta davano fino al 30% di pagine sbagliate in italiano).
Con --estratte (PDF senza domande del motore, per esempio le dispense italiane): la citazione è una frase di 60–240 caratteri presa dal
testo grezzo di pdf.js di una pagina a caso (solo la misura «con citazione»).
Solo numeri in uscita, mai testo dei libri. Uso: python3 test/corpus/banco_foto.py [--n 40] [--estratte sha:nome:it,…]
"""
import argparse, glob, json, os, random, re, sys, tempfile
QUI = os.path.dirname(os.path.abspath(__file__))
RAD = os.path.abspath(os.path.join(QUI, '..', '..'))
sys.path.insert(0, os.path.join(QUI, '..'))
from playwright.sync_api import sync_playwright
from comune import servi

a = argparse.ArgumentParser(); a.add_argument('--n', type=int, default=40)
a.add_argument('--estratte', default='', help="PDF in IMC_CORPUS senza domande del motore, 'sha256:nome:lingua,…': citazioni = frasi prese dal testo di pagine a caso")
a.add_argument('--domande', default='', help="JSON {libro: {sha256, domande:[{q, o, cit}]}} di PDF in IMC_CORPUS fuori da libri.json (lingua it)")
arg = a.parse_args()
CORPUS = os.environ.get('IMC_CORPUS', os.path.expanduser('~/.cache/imc-corpus'))
LIBRI = {l['id']: l for l in json.load(open(os.path.join(QUI, 'libri.json')))['libri']}
rnd = random.Random(20261216)
per = {}
for f in sorted(glob.glob(os.path.join(RAD, 'test', 'artifacts', 'coda-*.json'))):
    d = json.load(open(f)); lb = d.get('libro')
    if lb not in LIBRI or not os.path.exists(os.path.join(CORPUS, LIBRI[lb]['sha256'] + '.pdf')): continue
    for l in d.get('lavori', []):
        for x in l.get('risultati') or []:
            cit = [c for c in x.get('citazioni') or [] if c.get('t') and re.search(r'\d', str(c.get('f', '')))]
            if not cit or x.get('tipo') == 'completamento' or not x.get('opzioni'): continue
            per.setdefault(lb, {})[x['domanda']] = {'q': x['domanda'], 'o': [x['opzioni'][x.get('esatta') or 0]], 'cit': [{'t': c['t'], 'f': c['f']} for c in cit]}
dom = {lb: rnd.sample(sorted(v.values(), key=lambda y: y['q']), min(arg.n, len(v))) for lb, v in per.items()}

cartella = tempfile.mkdtemp()
os.symlink(os.path.join(RAD, 'dist'), os.path.join(cartella, 'dist')); os.symlink(os.path.join(RAD, 'public', 'lib'), os.path.join(cartella, 'lib'))
os.symlink(CORPUS, os.path.join(cartella, 'pdf'))
srv, BASE = servi(cartella)
JS = """async ([url, ds]) => {
  pdfjsLib.GlobalWorkerOptions.workerSrc = '/lib/pdfjs-3.11.174/pdf.worker.min.js';
  const doc = await pdfjsLib.getDocument({ url, disableRange: true }).promise, out = [];
  const piano = s => s.normalize('NFD').replace(/[\\u0300-\\u036f]/g, '').toLowerCase().replace(/[^\\p{L}\\p{N}]+/gu, '');
  for (const d of ds) {
    const n = QuizFoto.numero(String(d.cit[0].f)), r = { n, ok: n > 0 && n <= doc.numPages };
    if (!r.ok) { out.push(r); continue; }
    const prova = async (m, k, bi) => {
      const { W, H, ls } = await PaginaLibro.righe(await doc.getPage(m), true), p = QuizFoto.punta(ls, W, H, k, bi);
      if (!p) return { mostra: false };
      // giusta: metà delle coppie di parole della citazione stanno nei pezzi di riga dentro la finestra mostrata
      const dentro = QuizFoto.coppie(ls.filter(x => x.y >= p.a * H && x.y - x.h <= p.z * H).map(x => x.s).join(' '));
      let c = 0; bi.forEach(x => { if (dentro.has(x)) c++; });
      return { mostra: true, giusta: c >= .5 * bi.size, alto: +(p.z - p.a).toFixed(3), ev: p.ev.length };
    };
    const kc = QuizFoto.radici(d.cit.map(c => c.t).join(' ')), bi = QuizFoto.coppie(d.cit.map(c => c.t).join(' '));
    // pagina di controllo: la prima con del testo (≥ 200 caratteri) a ±9, ±10, … ±30, poi ±3 … ±8
    let ctrl = 0;
    for (const o of [9, 10, 11, 12, 15, 20, 25, 30, 3, 4, 5, 6, 7, 8].flatMap(o => [o, -o])) {
      const m = n + o; if (m < 1 || m > doc.numPages) continue;
      if ((await (await doc.getPage(m)).getTextContent()).items.map(i => i.str).join('').length >= 200) { ctrl = m; break; }
    }
    const primo = async () => { for (const m of [n, n + 1, n - 1].filter(m => m >= 1 && m <= doc.numPages)) { const x = await prova(m, kc, bi); if (x.mostra) return { ...x, scarto: m - n }; } return { mostra: false }; };
    r.cit = await primo(); r.citCtrl = ctrl ? await prova(ctrl, kc, bi) : { mostra: false };
    out.push(r);
  }
  await doc.destroy(); return out;
}"""
ESTR = """async ([url, n, seme]) => {
  pdfjsLib.GlobalWorkerOptions.workerSrc = '/lib/pdfjs-3.11.174/pdf.worker.min.js';
  const doc = await pdfjsLib.getDocument({ url, disableRange: true }).promise, out = []; let x = seme;
  const caso = m => { x = (x * 1103515245 + 12345) % 2147483648; return x % m; };
  const piano = s => s.normalize('NFD').replace(/[\\u0300-\\u036f]/g, '').toLowerCase().replace(/[^\\p{L}\\p{N}]+/gu, '');
  for (let t = 0; t < n * 4 && out.length < n; t++) {
    const k = 1 + caso(doc.numPages), testo = (await (await doc.getPage(k)).getTextContent()).items.map(i => i.str + (i.hasEOL ? ' ' : '')).join('').replace(/\\s+/g, ' ');
    const fr = testo.split(/(?<=[.!?])\\s+/).filter(f => f.length >= 60 && f.length <= 240);
    const c = k + 9 <= doc.numPages ? k + 9 : k - 9, altrove = c >= 1 ? piano((await (await doc.getPage(c)).getTextContent()).items.map(i => i.str).join(' ')) : '';
    const buone = fr.filter(f => !altrove.includes(piano(f).slice(0, 40)));   // le frasi ripetute su più pagine (intestazioni) non sono citazioni
    if (buone.length) out.push({ q: '', o: [''], cit: [{ t: buone[caso(buone.length)], f: 'p. ' + k }] });
  }
  await doc.destroy(); return out;
}"""
EXTRA = [e.split(':') for e in arg.estratte.split(',') if e]
if arg.domande:
    for lb, v in json.load(open(arg.domande)).items():
        LIBRI[lb] = {'sha256': v['sha256'], 'lingua': 'it'}; dom[lb] = rnd.sample(v['domande'], min(arg.n, len(v['domande'])))
ris = {}
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page()
    pg.goto(BASE, wait_until='domcontentloaded')   # elenco della cartella: senza la CSP dell'app
    pg.add_script_tag(url=BASE + 'lib/pdfjs-3.11.174/pdf.min.js')
    pg.evaluate("window.TestoPdf = { contenuto: async (p) => (await p.getTextContent()).items }")
    pg.add_script_tag(url=BASE + 'dist/pagina-libro.js'); pg.add_script_tag(url=BASE + 'dist/quiz-foto.js')
    for h_, nome, lin in EXTRA:
        LIBRI[nome] = {'sha256': h_, 'lingua': lin}
        dom[nome] = pg.evaluate(ESTR, [BASE + 'pdf/' + h_ + '.pdf', arg.n, 20261216])
    for lb, ds in sorted(dom.items()):
        ris[lb] = pg.evaluate(JS, [BASE + 'pdf/' + LIBRI[lb]['sha256'] + '.pdf', ds])
    b.close()
srv.shutdown()

pct = lambda a, b: '%5.1f%%' % (100 * a / b) if b else '   – '
T = [0, 0, 0, 0]
print('%-16s %-3s %4s | %-8s %-8s %-8s' % ('libro', 'lin', 'n', 'mostra', 'giusta', 'FP'))
for lb, rs in sorted(ris.items()):
    v = [r for r in rs if r['ok']]; n = len(v)
    c = sum(r['cit']['mostra'] for r in v); g = sum(r['cit'].get('giusta', False) for r in v); f = sum(r['citCtrl']['mostra'] for r in v)
    T = [T[0] + n, T[1] + c, T[2] + g, T[3] + f]
    print('%-16s %-3s %4d | %s   %s   %s' % (lb, LIBRI[lb]['lingua'], n, pct(c, n), pct(g, c), pct(f, n)))
print('%-16s %-3s %4d | %s   %s   %s  (FP %d su %d)' % ('TOTALE', '', T[0], pct(T[1], T[0]), pct(T[2], T[1]), pct(T[3], T[0]), T[3], T[0]))
json.dump(ris, open(os.path.join(tempfile.gettempdir(), 'banco_foto.json'), 'w'))
