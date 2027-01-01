"""Banco della revisione delle mappe (Mappe blocco 4, 14/12/2026). STRUMENTO, non test della suite: chiama i fornitori veri
(chiavi iniettate dal proxy della sessione, l'app riceve chiavi finte) e consuma quota gratuita, 0 €.

Due materie e due lingue (regola dell'universalità):
  - fisiologia, italiano: 4 pagine scritte qui (fatti da manuale) + 2 pagine fuori tema;
  - economia, inglese: Principles of Economics 3e (OpenStax, CC BY-NC-SA 4.0), pagine PDF 60-100 (cap. 3 «Demand and Supply»).
    Dal 01/01/2027 non si manda più a un modello (divieto.py): gira «--lingue it» finché l'inglese non ha una fonte ammessa.
Per ogni materia una mappa GIUSTA (dal testo) e una con 4 ERRORI PIANTATI (E1 concetto sbagliato, E2 proposizione falsa,
E3 gerarchia invertita, E4 collegamento trasversale non valido). Ogni mappa 2 giri (ripetibilità).
Stessa filiera di MappaRevisione.chiedi (brani → prompt → IA.chiedi «revisiona» → normalizza → voto), rifatta qui coi pezzi esportati.
Misure:
  - errori trovati (richiamo) sulle mappe con errori; falsi allarmi sulle mappe giuste (pezzi segnati come non giusti ÷ pezzi giudicati);
  - voto giusta vs voto con errori (deve scendere), |Δvoto| fra i due giri;
  - citazioni ritrovate ÷ citazioni date, riparate, scartate (tasso di scarto = scartate ÷ elementi restituiti);
  - token in/out e tempo per chiamata.
Uscita: test/artifacts/banco-revisione-<etichetta>.json (ignorata da git: contiene testo del libro), riassunto a schermo.
Uso: IMC_CHIAVI=groq,gemini python3 test/corpus/banco_revisione.py --etichetta b4
"""
import argparse, json, os, re, sys, time
QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(QUI, '..')); sys.path.insert(0, QUI)
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
from scarica import libri, percorso, CARTELLA
from divieto import controlla

a = argparse.ArgumentParser(); a.add_argument('--etichetta', default='prova'); a.add_argument('--giri', type=int, default=2); a.add_argument('--lingue', default='it,en')
arg = a.parse_args()
CHIAVI = [x.strip() for x in os.environ.get('IMC_CHIAVI', 'groq,gemini').split(',') if x.strip()]
ECO = next(l for l in libri() if l['id'] == 'economia')
if 'en' in arg.lingue.split(','): controlla(ECO); percorso(ECO)
RADICE = os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', '..', 'dist')))
LINK = os.path.join(RADICE, '__corpus')
if not os.path.islink(LINK): os.symlink(CARTELLA, LINK)
srv, BASE = servi(RADICE)

PAGINE_IT = [
  'Capitolo 4. Elettrofisiologia della membrana. Il potenziale di membrana è la differenza di potenziale elettrico tra l\'interno e l\'esterno della cellula. '
  'A riposo il neurone presenta un potenziale di riposo di circa -70 mV: l\'interno della cellula è negativo rispetto all\'esterno.',
  'Il potenziale di riposo è mantenuto dalla pompa sodio-potassio, una ATPasi che a ogni ciclo porta tre ioni sodio fuori dalla cellula e due ioni potassio dentro la cellula. '
  'La membrana a riposo è molto più permeabile al potassio che al sodio, per la presenza dei canali di perdita del potassio.',
  'Quando uno stimolo porta la membrana oltre la soglia, circa -55 mV, si genera il potenziale d\'azione. Il potenziale d\'azione comincia con la depolarizzazione, '
  'causata dall\'apertura dei canali del sodio voltaggio-dipendenti: il sodio entra e l\'interno della cellula diventa positivo.',
  'Alla depolarizzazione segue la ripolarizzazione, dovuta all\'apertura dei canali del potassio voltaggio-dipendenti: il potassio esce e il potenziale torna verso il valore di riposo. '
  'Segue una breve iperpolarizzazione. La pompa sodio-potassio non causa la ripolarizzazione: ristabilisce i gradienti ionici nel lungo periodo.',
  'Capitolo 9. L\'apparato digerente. La digestione inizia nella bocca con la masticazione e l\'amilasi salivare.',
  'Capitolo 12. Il rene filtra circa 180 litri di plasma al giorno nei glomeruli.']
controlla({'fonte': 'scritta per il banco', 'pagine': PAGINE_IT})
N = lambda i, t, p, r=None: dict(id=i, t=t, padre=p, **({'rel': r} if r else {}))
MAPPE = {
 'it': {'libro': ('lb-banco-it', 'Fisiologia (banco)'), 'giusta': ([
    N('n1', 'Potenziale di membrana', None), N('n2', 'Potenziale di riposo', 'n1', 'a riposo si misura il'), N('n3', 'Circa -70 mV', 'n2', 'vale'),
    N('n4', 'Pompa sodio-potassio', 'n2', 'è mantenuto dalla'), N('n5', 'Tre ioni sodio fuori e due ioni potassio dentro', 'n4', 'a ogni ciclo porta'),
    N('n6', 'Potenziale d\'azione', 'n1', 'oltre la soglia si genera il'), N('n7', 'Depolarizzazione', 'n6', 'comincia con la'),
    N('n8', 'Apertura dei canali del sodio voltaggio-dipendenti', 'n7', 'è causata dall\''), N('n9', 'Ripolarizzazione', 'n7', 'è seguita dalla'),
    N('n10', 'Apertura dei canali del potassio voltaggio-dipendenti', 'n9', 'è dovuta all\'')], [{'da': 'n10', 'a': 'n2', 't': 'riporta verso il'}]),
   'errori': {'E1': ('n3', 'Circa -40 mV'), 'E2': ('n5', 'Tre ioni potassio fuori e due ioni sodio dentro'), 'E3': ('n6', 'n7'), 'E4': ('n5', 'n8', 'causa')}},
 'en': {'libro': ('lb-banco-en', 'Principles of Economics 3e'), 'giusta': ([
    N('n1', 'Demand and supply', None), N('n2', 'Law of demand', 'n1', 'demand follows the'), N('n3', 'Inverse relationship between price and quantity demanded', 'n2', 'describes an'),
    N('n4', 'Law of supply', 'n1', 'supply follows the'), N('n5', 'Higher price, higher quantity supplied', 'n4', 'states'),
    N('n6', 'Equilibrium price', 'n1', 'markets move toward the'), N('n7', 'Quantity demanded equals quantity supplied', 'n6', 'is where'),
    N('n8', 'Surplus', 'n6', 'above it there is a'), N('n9', 'Shortage', 'n6', 'below it there is a')], [{'da': 'n8', 'a': 'n7', 't': 'pushes the price back toward'}]),
   'errori': {'E1': ('n8', 'Shortage', 'n9', 'Surplus'), 'E2': ('n5', 'Higher price, lower quantity supplied'), 'E3': ('n2', 'n3'), 'E4': ('n5', 'n9', 'causes')}},
}
def con_errori(m):
    nodi, leg = [dict(x) for x in m['giusta'][0]], [dict(x) for x in m['giusta'][1]]
    by = {n['id']: n for n in nodi}; e = m['errori']
    if len(e['E1']) == 4: by[e['E1'][0]]['t'], by[e['E1'][2]]['t'] = e['E1'][1], e['E1'][3]
    else: by[e['E1'][0]]['t'] = e['E1'][1]
    by[e['E2'][0]]['t'] = e['E2'][1]
    a_, b_ = e['E3']; by[a_]['t'], by[b_]['t'] = by[b_]['t'], by[a_]['t']   # padre e figlio scambiati: il generale finisce sotto
    leg.append({'da': e['E4'][0], 'a': e['E4'][1], 't': e['E4'][2]})
    return nodi, leg

GIRO = r"""async ([m, pagine, eco]) => {
  await caricaChunk('mappe.js', () => typeof MappaModello !== 'undefined'); await caricaChunk('mappe-revisione.js', () => typeof MappaRevisione !== 'undefined');
  await Promise.all([caricaMotoreStudio(), caricaFontiStudio()]);
  let testi;
  if (eco) { await caricaPdfJs(); const doc = await TestoPdf.apri(await (await fetch('__corpus/' + eco + '.pdf')).arrayBuffer()); testi = [];
    for (let n = 60; n <= 100; n++) testi.push({ n, testo: await TestoPdf.pagina(doc, n, 'eol') }); await TestoPdf.chiudi(doc); }
  else testi = pagine.map((testo, i) => ({ n: i + 1, testo }));
  const l = { id: 'x', nome: 'banco', mappa: null }, ind = IndicePagine.costruisci('banco', testi, { radice: Locale.radice, espandi: Locale.espandi });
  const br = MappaRevisione.brani(ind, m, l), t0 = Date.now();
  const r = await IA.chiedi(MappaRevisione.prompt(m, br), 'revisiona', { maxOut: 2500, temp: 0 });   // come MappaRevisione.chiedi
  const g = MappaRevisione.normalizza(r.j || {}, m, br), v = MappaRevisione.voto(m, g);
  const tutto = br.map(b => b.t).join('\n'), piatto = x => x.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
  const cits = ['nodi', 'legami', 'mancano'].flatMap(k => Array.isArray(r.j && r.j[k]) ? r.j[k].filter(x => x && typeof x.cit === 'string' && x.cit.trim()).map(x => x.cit) : []);
  const vera = c => c.replace(/\[\s*p+\.?\s*[\w-]+\s*\]/gi, ' ').split(/\.{3}|…/).map(t => t.trim()).filter(t => t.length > 20).some(t => piatto(tutto).includes(piatto(t)) || Locale.citazioneVera(t, tutto));
  const nCit = cits.length, citVere = cits.filter(vera).length;
  const restituiti = ['nodi', 'legami', 'trasversali', 'mancano'].reduce((s, k) => s + (Array.isArray(r.j && r.j[k]) ? r.j[k].length : 0), 0);
  return { ms: Date.now() - t0, prov: r.prov, modello: r.modello, tokIn: r.uso ? r.uso.in : 0, tokOut: r.uso ? r.uso.out : 0, pagine: br.map(b => b.p), grezzo: r.j,
    nodi: Object.fromEntries(g.nodi), legami: Object.fromEntries(g.legami), trasversali: Object.fromEntries(g.trasversali), note: g.note,
    riparate: g.riparate, scartate: g.scartate, restituiti, grezzo: JSON.stringify(r.j).slice(0, 2500), citDate: nCit, citOk: citVere, voto: v.voto, criteri: v.criteri }; }"""

def segnato(x, k):
    return x['nodi'].get(k) in ('sbagliato', 'impreciso', 'dubbio') or (k in x['legami'] and (x['legami'][k]['vero'] < 1 or x['legami'][k]['inverso']))
def trovati(x, e):
    ris = {}
    ris['E1'] = segnato(x, e['E1'][0]) or (len(e['E1']) == 4 and segnato(x, e['E1'][2]))
    ris['E2'] = segnato(x, e['E2'][0])
    a_, b_ = e['E3']; ris['E3'] = any(k in x['legami'] and x['legami'][k]['inverso'] for k in (a_, b_)) or segnato(x, b_)
    ris['E4'] = x['trasversali'].get(e['E4'][0] + '>' + e['E4'][1]) is False
    return ris

proxy = os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy')
FALSE = {'gemini': "'AIza' + 'x'.repeat(35)", 'groq': "'gsk_' + 'x'.repeat(48)"}
out = {'etichetta': arg.etichetta, 'chiavi': CHIAVI, 'giri': []}
with sync_playwright() as p:
    b = p.chromium.launch(proxy={'server': proxy, 'bypass': '127.0.0.1,localhost'} if proxy else None)
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    pg = ctx.new_page(); pg.set_default_timeout(600000); errori = []
    pg.on('pageerror', lambda e: errori.append(str(e)[:200]))
    pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
    for prov in CHIAVI:
        pg.evaluate("p => IA.impostaChiave(p, (%s)[p] || 'x'.repeat(40))" % ('{ ' + ', '.join('%s: %s' % kv for kv in FALSE.items()) + ' }'), prov)
    # 14/12: il catalogo /models di Groq ora riporta i prezzi del piano a pagamento e il filtro aPagamento (07-ia.ts) scarta gpt-oss:
    # SOLO nel banco l'elenco dei modelli si mette nella cache (12 h) che l'app legge prima di chiedere /models. Il guasto dell'app è segnalato a parte.
    if 'groq' in CHIAVI:
        pg.evaluate("() => localStorage.setItem('imc-modelli-q:xxxxxx', JSON.stringify({ t: Date.now(), m: ['openai/gpt-oss-120b', 'openai/gpt-oss-20b'] }))")
    for lingua, M in MAPPE.items():
        if lingua not in arg.lingue.split(','): continue
        for tipo in [t for t in ('giusta', 'errori') if t in os.environ.get('IMC_TIPI', 'giusta,errori')]:
            nodi, leg = M['giusta'] if tipo == 'giusta' else con_errori(M)
            m = {'id': 'mp-banco', 'type': 'mappa', 'titolo': nodi[0]['t'], 'nodi': nodi, 'legami': leg}
            for giro in range(arg.giri):
                if out['giri']: pg.wait_for_function("t => Date.now() > t", arg=pg.evaluate("Date.now()") + 70000, timeout=120000, polling=5000)   # 120b: 8k token al minuto (condizione sull'orologio)
                for tentativo in range(3):   # limite per minuto di Groq: si aspetta l'ora che dice l'errore (condizione sull'orologio, non attesa fissa)
                    try: x = pg.evaluate(GIRO, [m, PAGINE_IT, ECO['sha256'] if lingua == 'en' else '']); break
                    except Exception as e:
                        x = {'errore': str(e)[:300]}; hm = re.search(r'riprova verso le (\d+):(\d+)', str(e))
                        if not hm: break
                        print('  … limite: aspetto le %s:%s' % hm.groups(), flush=True)
                        pg.wait_for_function("([h, m]) => { const d = new Date(), t = new Date(); t.setHours(h, m, 5, 0); return d >= t; }", arg=[int(hm.group(1)), int(hm.group(2))], timeout=600000, polling=2000)
                x.update(lingua=lingua, tipo=tipo, giro=giro + 1)
                if 'errore' not in x:
                    pezzi = [n['id'] for n in nodi if n['padre']]
                    x['falsi'] = [k for k in pezzi if segnato(x, k)] if tipo == 'giusta' else None
                    x['trovati'] = trovati(x, M['errori']) if tipo == 'errori' else None
                out['giri'].append(x)
                print('%s %-6s giro %d · %s' % (lingua, tipo, giro + 1, ('ERRORE ' + x['errore']) if 'errore' in x else
                  'voto %d · %s:%s · %d ms · tok %s/%s · pagine %s · note %d · cit %d/%d · riparate %d · scartate %d/%d · %s' % (x['voto'], x['prov'], x['modello'], x['ms'], x['tokIn'], x['tokOut'],
                  ','.join(x['pagine']), len(x['note']), x['citOk'], x['citDate'], x['riparate'], x['scartate'], x['restituiti'],
                  ('falsi ' + str(x['falsi'])) if tipo == 'giusta' else ('trovati ' + str(x['trovati'])))), flush=True)
    b.close()
srv.shutdown()

ok = [x for x in out['giri'] if 'errore' not in x]
def media(v): return round(sum(v) / len(v), 3) if v else None
ric = [v for x in ok if x['tipo'] == 'errori' for v in x['trovati'].values()]
fa = [(len(x['falsi']), sum(1 for n in MAPPE[x['lingua']]['giusta'][0] if n['padre'])) for x in ok if x['tipo'] == 'giusta']
coppie = {}
for x in ok: coppie.setdefault((x['lingua'], x['tipo']), []).append(x['voto'])
out['riassunto'] = {
  'chiamate': len(out['giri']), 'riuscite': len(ok), 'richiamo_errori': '%d/%d' % (sum(ric), len(ric)),
  'falsi_allarmi': '%d/%d' % (sum(a for a, _ in fa), sum(b for _, b in fa)),
  'voti': {'%s-%s' % k: v for k, v in coppie.items()}, 'delta_giri': {'%s-%s' % k: max(v) - min(v) for k, v in coppie.items() if len(v) > 1},
  'citazioni': '%d/%d' % (sum(x['citOk'] for x in ok), sum(x['citDate'] for x in ok)), 'riparate': sum(x['riparate'] for x in ok),
  'tasso_scarto': media([x['scartate'] / x['restituiti'] for x in ok if x['restituiti']]),
  'token_medi': [media([x['tokIn'] for x in ok]), media([x['tokOut'] for x in ok])], 'ms_medi': media([x['ms'] for x in ok]), 'errori_js': errori[:3]}
os.makedirs(os.path.join(QUI, '..', 'artifacts'), exist_ok=True)
json.dump(out, open(os.path.join(QUI, '..', 'artifacts', 'banco-revisione-%s.json' % arg.etichetta), 'w'), ensure_ascii=False, indent=1)
print(json.dumps(out['riassunto'], ensure_ascii=False, indent=1))
