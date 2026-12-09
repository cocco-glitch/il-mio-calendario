"""09/12 (motore quiz · precisione 80-90%): banco offline del filtro, 0 token.

Riapplica FiltroQuiz.controlla (il filtro locale del chunk quiz-cervello.js) a domande già registrate:
- le domande PRONTE dei collaudi con AI vera (test/artifacts/coda-*.json), con i giudizi ciechi di Opus e Sonnet
  (file JSONL con: file, unita, i, distrattori, italiano, verdetto) per misurare quante difettose il filtro nuovo prende
  e quante buone scarta per errore;
- le risposte GREZZE dell'AI (x.grezzo nelle chiamate «genera», dal 09/12) per misurare la resa del filtro sulle candidate.

Uso: python3 test/corpus/banco_filtro.py [--giudici a.jsonl,b.jsonl] [--artefatti test/artifacts/coda-2-v2.json,...] [--json uscita.json]
Non è un test di CI: è uno strumento di misura. Serve dist/ compilato.
"""
import argparse, glob, json, os, sys, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from playwright.sync_api import sync_playwright
from comune import servi

ap = argparse.ArgumentParser()
ap.add_argument('--giudici', default='')
ap.add_argument('--artefatti', default='')
ap.add_argument('--json', default='')
a = ap.parse_args()

ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'artifacts')
_cache = {}
def artefatto(nome):
    if nome not in _cache: _cache[nome] = json.load(open(os.path.join(ART, nome)))
    return _cache[nome]

def fonti_unita(art, argomento):
    for f in art.get('fonti', []):
        if f.get('argomento') == argomento: return '\n\n'.join('[[p. %s]]\n%s' % (p.get('n'), p.get('testo', '')) for p in f.get('pagine', []))
    return ''

def da_risultato(r):
    if r.get('tipo') == 'completamento':
        return {'t': 'fill', 'lv': r.get('livello') or 'Completamento', 'q': r['domanda'], 'a': r.get('risposte') or [], 'show': r.get('show'),
                'e': r.get('passi') or [], 'ew': r.get('spiegazioneDistrattori') or [], 'cit': r.get('citazioni') or []}
    return {'t': 'mcq', 'lv': r.get('livello') or 'Applicativo', 'q': r['domanda'], 'o': r['opzioni'], 'e': r.get('passi') or [],
            'ew': r.get('spiegazioneDistrattori') or [], 'cit': r.get('citazioni') or []}

voci = []   # {id, d, fonti, giudizi: {giudice: rec}, origine}
if a.giudici:
    per = collections.defaultdict(dict)
    for g in a.giudici.split(','):
        nome = os.path.basename(g).split('-')[0]
        for l in open(g):
            l = l.strip()
            if not l: continue
            x = json.loads(l)
            if x.get('tipo') != 'pronta': continue
            per[(x['file'], x['unita'], int(x['i']))][nome] = x
    for (f, u, i), gz in sorted(per.items()):
        art = artefatto(f)
        lav = next((l for l in art['lavori'] if l['argomento'] == u), None)
        if not lav or i >= len(lav.get('risultati') or []): continue
        voci.append({'id': '%s|%s|%d' % (f, u, i), 'd': da_risultato(lav['risultati'][i]), 'fonti': fonti_unita(art, u), 'giudizi': gz, 'origine': 'pronta'})
if a.artefatti:
    for f in a.artefatti.split(','):
        art = json.load(open(f))
        for k, x in enumerate(art.get('chiamateTutte', [])):
            if x.get('fase') != 'genera' or not isinstance(x.get('grezzo'), dict): continue
            fonti = fonti_unita(art, x.get('arg') or '')
            for j, d in enumerate((x['grezzo'].get('domande') or [])):
                if isinstance(d, dict): voci.append({'id': '%s|%d|%d' % (os.path.basename(f), k, j), 'd': dict(d, t='fill' if isinstance(d.get('a'), (list, str)) and not d.get('o') else 'mcq'), 'fonti': fonti,
                                                     'giudizi': {}, 'origine': 'grezza', 'prov': x.get('prov')})
print('voci:', len(voci), collections.Counter(v['origine'] for v in voci))

srv, base = servi(os.environ.get('IMC_TEST_DIST') or os.path.abspath('dist'))
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page()
    pg.goto(base + 'index.html')
    pg.wait_for_function("typeof caricaStrumentiQuiz === 'function'")
    pg.evaluate("async () => { await caricaStrumentiQuiz(); await caricaChunk('quiz-cervello.js', () => typeof FiltroQuiz !== 'undefined'); }")
    esiti = pg.evaluate("""(voci) => voci.map(v => { const d = JSON.parse(JSON.stringify(v.d)); let p;
      try { p = FiltroQuiz.controlla(d, v.fonti, []); } catch (e) { p = ['ECCEZIONE ' + e.message]; }
      return { p, d }; })""", [{'d': v['d'], 'fonti': v['fonti']} for v in voci])
    b.close()
srv.shutdown()

def classe(m):
    return m.split(':')[0].split(' (')[0][:40]

for v, e in zip(voci, esiti): v['problemi'] = e['p']; v['dopo'] = e['d']
pr = [v for v in voci if v['origine'] == 'pronta']
if pr:
    print('\n== PRONTE giudicate: %d' % len(pr))
    for g in sorted({k for v in pr for k in v['giudizi']}):
        for crit in ('verdetto', 'distrattori', 'italiano'):
            cattive = [v for v in pr if g in v['giudizi'] and str(v['giudizi'][g].get(crit)) in ('0', 'False')]
            buone = [v for v in pr if g in v['giudizi'] and str(v['giudizi'][g].get(crit)) in ('1', 'True')]
            print('%-7s %-11s cattive %2d → prese %2d | buone %2d → scartate per errore %2d' % (g, crit, len(cattive), sum(1 for v in cattive if v['problemi']),
                  len(buone), sum(1 for v in buone if v['problemi'])))
    for v in pr:
        if v['problemi']: print('  ', v['id'][:70], '→', '; '.join(v['problemi'])[:200], '| giudici:', {g: (r.get('verdetto'), r.get('nota', '')[:80]) for g, r in v['giudizi'].items()})
gr = [v for v in voci if v['origine'] == 'grezza']
if gr:
    c = collections.Counter(classe(m) for v in gr for m in set(v['problemi']))
    print('\n== GREZZE: %d candidate, passano il filtro %d (%.0f%%)' % (len(gr), sum(1 for v in gr if not v['problemi']), 100 * sum(1 for v in gr if not v['problemi']) / len(gr)))
    for k, n in c.most_common(): print('   %3d  %s' % (n, k))
    pp = collections.defaultdict(lambda: [0, 0])
    for v in gr: pp[v.get('prov')][1] += 1; pp[v.get('prov')][0] += not v['problemi']
    for k, (ok, n) in pp.items(): print('   %-40s %d/%d' % (k, ok, n))
if a.json:
    json.dump([{k: v[k] for k in ('id', 'origine', 'problemi', 'dopo', 'giudizi')} for v in voci], open(a.json, 'w'), ensure_ascii=False, indent=1)
