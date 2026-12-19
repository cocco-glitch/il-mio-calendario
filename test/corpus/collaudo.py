"""Collaudo a corpus (08/12/2026): libri veri, regole sempre vere, 0 token.

Per ognuno dei 6 libri di test/corpus/libri.json (PDF veri, 755–1.229 pagine, scaricati da scarica.py):
  1. «Estrai indice» vero della Biblioteca (pdf.js locale, nessuna AI) e controlli sull'indice;
  2. piano dall'indice con il pianificatore (PianiAI.dipendenze con usaAI:false), parametri estratti dal SEME:
     giorno e ora di partenza, giorni all'esame, ore al giorno, finestre settimanali, livello obiettivo;
  3. regole sempre vere sul piano, su Oggi, sull'Agenda e su Ripianifica (ritardo simulato di K giorni, dal seme).
Il seme sceglie i parametri, non i libri: a 0 token si provano sempre tutti e 6 (~2 s l'uno). Un rosso si rifà identico
con lo stesso seme. Il seme e l'esito (solo numeri e id delle regole, mai testo del libro: il repo è pubblico) vanno in
test/artifacts/corpus-<seme>.json. Con --dettagli stampa anche i titoli (solo in locale).

Uso: python3 test/corpus/collaudo.py [--seme N] [--libri id,id] [--dettagli]
     seme predefinito: IMC_SEME, altrimenti uno nuovo (stampato in testa).
Regole (id stabili, usati nei rapporti e nelle mutazioni):
  I1 indice non vuoto e denso (≥ 1 argomento ogni 30 pagine)   I2 pagine dell'indice in ordine (mai indietro)
  I3 nessun argomento mancante o doppio                          I4 nessun argomento oltre la fine del PDF
  P0 piano creato, oppure «critico» dichiarato con ore necessarie > disponibili
  P1 ogni unità ha tutti i livelli fino all'obiettivo (una sessione L1–L4 li conta tutti), o il piano lo dichiara (nota «Piano parziale»; senza L1 → critico)
  P9 stima e piano concordano: fattibilità «ottimale» → il piano non esce «critico» (unità mai iniziate)
                                                                 P2 nessuna sessione nel passato (oggi: non prima di adesso)
  P3 nessun giorno oltre le ore massime                          P4 sessioni dentro le finestre del giorno
  P5 nessuna sovrapposizione                                     P6 livelli in ordine e prerequisiti rispettati
  P7 nessuna sessione dopo la data dell'esame                    P8 unità iniziate nell'ordine del libro
  O1 Oggi: la tessera degli step dice fatte/voci di oggi          A1 Agenda: giorni in ordine, da oggi, voci = voci del giorno
  R1 Ripianifica: ritardi = voci passate non fatte               R2 proposte da domani (lo stesso giorno solo in un buffer) all'esame
  R3 dopo «applica» nessun giorno oltre le ore massime           R4 fattibile() vero se e solo se almeno una proposta ha posto
"""
import argparse, json, os, random, sys, time
QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(QUI, '..')); sys.path.insert(0, QUI)
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
from scarica import libri, percorso, CARTELLA

a = argparse.ArgumentParser()
a.add_argument('--seme', type=int, default=int(os.environ['IMC_SEME']) if os.environ.get('IMC_SEME') else None)
a.add_argument('--libri', default='')
a.add_argument('--dettagli', action='store_true')
a.add_argument('--mutazioni', action='store_true', help='corrompe il piano salvato: ogni regola P deve diventare rossa')
arg = a.parse_args()
SEME = arg.seme if arg.seme is not None else random.SystemRandom().randrange(1, 10 ** 6)
print('SEME', SEME, '(rifai con --seme %d)' % SEME, flush=True)

RADICE = os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', '..', 'dist')))
LINK = os.path.join(RADICE, '__corpus')   # il PDF passa dal server locale: con page.route 57 MB costavano 27 s
if not os.path.islink(LINK): os.symlink(CARTELLA, LINK)
srv, BASE = servi(RADICE)


def parametri(id_):
    """Parametri del piano di un libro, tutti dal seme (stesso seme → stesso piano)."""
    r = random.Random('%d:%s' % (SEME, id_))
    ore = r.choice([2, 3, 4])
    giorni = sorted(r.sample([1, 2, 3, 4, 5, 6, 0], r.randint(5, 7)))
    inizio = r.randint(8, 16)
    fine = min(23, inizio + ore + r.randint(1, 3))
    return {
        'avvio': '2026-%02d-%02dT%02d:%02d:00+01:00' % (r.choice([11, 12]), r.randint(1, 28), r.randint(7, 22), r.choice([0, 15, 30, 45])),
        'giorniEsame': r.randint(100, 220), 'ore': ore, 'livello': r.choice([3, 4]), 'ritardo': r.randint(2, 10),
        'finestre': [{'giornoSettimana': g, 'oraInizio': '%02d:00' % inizio, 'oraFine': '%02d:00' % fine} for g in giorni],
    }


INDICE = """async ([sha, titolo, materia, pagine]) => {
  await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
  const b = new Uint8Array(await (await fetch('/__corpus/' + sha + '.pdf')).arrayBuffer());
  await PdfCache.conserva('locale-' + sha, b, 'v1');
  const lib = { id: 'cx-' + sha.slice(0, 8), type: 'libro', updatedAt: 0, nome: titolo, materia, fonte: 'auto', mappa: null,
    pdf: [{ nome: titolo + '.pdf', id: 'locale-' + sha, versione: 'v1', pagine }] };
  await Stato.salva(lib, true);
  const t = performance.now(), voci = await Biblioteca.estraiIndice(Stato.prendi(lib.id)), ms = Math.round(performance.now() - t);
  const l = Stato.prendi(lib.id), k = voci.length ? IndiceArgomenti.controlla(voci) : { dubbie: new Set(), doppie: new Set(), lunghe: new Set(), mancanti: [] };
  const tr = l.mappa && l.mappa.tratti[0], scarto = tr ? tr.pdfDa - (+tr.stampDa || 1) : 0;
  const indietro = []; for (let i = 1; i < voci.length; i++) if (voci[i].pagina < voci[i - 1].pagina) indietro.push(i);
  return { ms, n: voci.length, scarto, indietro, oltre: voci.map((v, i) => [i, v.pagina + scarto]).filter(x => x[1] > pagine).map(x => x[0]),
    dubbie: k.dubbie.size, doppie: [...k.doppie], lunghe: [...k.lunghe], mancanti: k.mancanti || [],
    titoli: voci.map(v => v.capitolo + ' → ' + v.pagina) };
}"""

PIANO = """async ([sha, materia, par]) => {
  await caricaChunk('piano-mappa.js', () => typeof MappaPiano !== 'undefined');
  const pid = 'ai-cx-' + sha.slice(0, 8), g = ymd(piuGiorni(oggi(), par.giorniEsame));
  const v = { materiaCodice: 'CX' + sha.slice(0, 2).toUpperCase(), archetipo: 'scienze_sperimentali', sorgentiDriveIds: ['locale-' + sha], dataTarget: g,
    livelloPartenza: 'da_zero', livelloObiettivo: par.livello, finestreSettimanali: par.finestre, maxOreGiorno: par.ore };
  const t = performance.now(), r = await Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: false, materia, titolo: 'Corpus', pid })), ms = Math.round(performance.now() - t);
  const f = r.fatt || {};
  if (!r.piano) return { ms, stato: f.stato, oreNec: f.oreNecessarie, oreDisp: f.oreDisponibili, piano: false };
  PianiAI.salvaPiano(r.piano);
  return { ms, stato: f.stato, oreNec: f.oreNecessarie, oreDisp: f.oreDisponibili, piano: true, pid, unita: r.piano.unita.length,
    giorni: r.piano.giorni.length, voci: r.piano.giorni.reduce((s, x) => s + x.voci.length, 0), fonte: r.fonte, chiamate: r.chiamate,
    statoPiano: r.piano.statoFattibilita, avanzi: +((/\((\d+)\)/.exec(r.piano.nota || '') || [])[1] || 0) };
}"""

# Regole sul piano salvato (dalle voci con la loro data vera, spostamenti compresi). Solo numeri e chiavi.
REGOLE = """([pid, par, oggiK, adesso]) => {
  const p = Studio.pkPiani().find(x => x.id === pid), cap = par.ore * 60, fin = {}, ko = {};
  const add = (r, x) => (ko[r] = ko[r] || []).push(x);
  for (const f of par.finestre) fin[f.giornoSettimana] = [+f.oraInizio.slice(0, 2) * 60, +f.oraFine.slice(0, 2) * 60];
  const minDi = s => +s.slice(0, 2) * 60 + +s.slice(3, 5), adessoM = minDi(adesso), perGiorno = {}, primoL = {}, ultimoL = {}, livelli = {}, sess = {};
  for (const g of p.giorni) for (const v of g.voci) {
    if (v.speciale || !v.min) continue;
    const d = Studio.dataVoce(v, g, pid), s = v.ora ? minDi(v.ora) : null;
    (perGiorno[d] = perGiorno[d] || []).push([s, v]);
    if (d < oggiK || (d === oggiK && s != null && s < adessoM)) add('P2', d + ' ' + (v.ora || ''));
    if (d > p.vincoliAI.dataTarget) add('P7', d);
    if (s != null && !v.isBuffer) { const w = fin[daYmd(d).getDay()]; if (!w || s < w[0] || s + v.min > w[1]) add('P4', d + ' ' + v.ora + '+' + v.min); }
    if (v.livelloCognitivo && !v.isRipassoFSRS) {
      // 157 fase 4: una sessione delle unità brevi copre la fascia L(livelloCognitivo)–L(livelloFino)
      const t = d + ' ' + (v.ora || '99:99'), fino = Math.max(v.livelloCognitivo, +v.livelloFino || 0);
      (sess[v.uid] = sess[v.uid] || []).push([t, v.livelloCognitivo, fino]);
      for (let l = v.livelloCognitivo; l <= fino; l++) {
        const c = v.uid + '~L' + l; (livelli[v.uid] = livelli[v.uid] || new Set()).add(l);
        if (!primoL[c] || t < primoL[c]) primoL[c] = t; if (!ultimoL[c] || t > ultimoL[c]) ultimoL[c] = t;   // data e ora: anche nello stesso giorno
      }
    }
  }
  for (const [d, xs] of Object.entries(perGiorno)) {
    const tot = xs.reduce((s, x) => s + x[1].min, 0); if (tot > cap) add('P3', d + ' ' + tot + '/' + cap);
    const t = xs.filter(x => x[0] != null).map(x => [x[0], x[0] + x[1].min]).sort((a, b) => a[0] - b[0]);
    for (let i = 1; i < t.length; i++) if (t[i][0] < t[i - 1][1]) add('P5', d);
  }
  const u = p.unita || [];
  u.forEach((x, i) => {
    // un livello che manca va dichiarato: nota «Piano parziale» con l'unità e, se manca L1, stato «critico» (compilaTimelineNeuro)
    for (let l = 1; l <= par.livello; l++) if (!(livelli[x.uid] || new Set()).has(l)) {
      const detto = (p.nota || '').indexOf(x.titolo + ' · ') >= 0 && (l > 1 || p.statoFattibilita === 'critico');
      add(detto ? 'P1d' : 'P1', i + ' L' + l);
    }
    // P6 sulle fasce [da, fino] in ordine di tempo: né l'inizio né la fine della fascia tornano indietro. Con sessioni di un livello
    // equivale a «l'ultimo L(n) prima del primo L(n+1)»; le parti 1/2, 2/2 di una sessione L1–L4 hanno la stessa fascia e non scattano.
    let maxDa = 0, maxFino = 0;
    for (const [, da, fino] of (sess[x.uid] || []).sort((a, b) => a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : a[1] - b[1] || a[2] - b[2])) {
      if (da < maxDa || fino < maxFino) add('P6', i + ' L' + da + (fino > da ? '–L' + fino : ''));
      maxDa = Math.max(maxDa, da); maxFino = Math.max(maxFino, fino);
    }
    for (const q of x.prereq || []) { const a = primoL[q + '~L1'], b = primoL[x.uid + '~L1']; if (a && b && a > b) add('P6', i + ' prereq'); }
    const prima = i && primoL[u[i - 1].uid + '~L1'], ora = primoL[x.uid + '~L1']; if (prima && ora && ora < prima) add('P8', i);
  });
  return Object.fromEntries(Object.entries(ko).map(([k, v]) => [k, { n: v.length, primi: v.slice(0, 3) }]));
}"""

VISTE = """async ([pid, oggiK]) => {
  const ko = {}, add = (r, x) => (ko[r] = ko[r] || []).push(x);
  vai('oggi'); await new Promise(r => setTimeout(r, 300));
  // 19/12 (Oggi a 3 elementi): il riquadro «Studio di oggi» non c'è più; in Oggi lo studio è la tessera «fatte/voci» degli step di oggi
  const attese = Studio.vociDelGiorno(oggi()).length;   // voci di oggi, anche speciali: servono alla regola A1 dell'Agenda qui sotto
  const voci = Studio.vociDelGiorno(oggi()).filter(x => !x.v.speciale), fatte = voci.filter(x => Studio.stepFatto(x.v.k, x.p)).length;
  const tes = [...document.querySelectorAll('.og-riepilogo .og-tessera')].find(t => /step|piano|niente oggi/.test(t.textContent || ''));
  const cifra = tes ? (tes.querySelector('b') || {}).textContent || '' : '', attesa = voci.length ? fatte + '/' + voci.length : '—';
  if (cifra.trim() !== attesa) add('O1', 'tessera «' + cifra.trim() + '» contro ' + attesa + (tes ? '' : ' (tessera assente)'));
  vai('cal', 'agenda'); await new Promise(r => setTimeout(r, 300));
  const gg = [...document.querySelectorAll('.agenda .agenda-giorno')];
  let prec = '';
  for (const el of gg) {
    const n = el.querySelectorAll('.agenda-voci > *').length, btn = el.querySelector('.agenda-data');
    const d = el.dataset.data || null; if (d && d < prec) add('A1', 'ordine ' + d); if (d) prec = d;
    if (!n) add('A1', 'giorno vuoto');
  }
  // giorni attesi: dai dati, da oggi, solo quelli con voci; nell'agenda i primi N devono coincidere per numero di voci
  const attesi = []; for (let i = 0; i < 120 && attesi.length < gg.length; i++) { const g = piuGiorni(oggi(), i), n = Studio.vociDelGiorno(g).length; if (n) attesi.push(n); }
  const visti = gg.map(el => el.querySelectorAll('.agenda-voci > *').length);
  if (JSON.stringify(visti) !== JSON.stringify(attesi.slice(0, visti.length))) add('A1', 'voci per giorno ' + visti.slice(0, 5).join(',') + ' contro ' + attesi.slice(0, 5).join(','));
  return { ko, oggiAttese: attese, agendaGiorni: gg.length };
}"""

RIPIANIFICA = """([pid, par, oggiK, k]) => {
  const p = Studio.pkPiani().find(x => x.id === pid), dopo = ymd(piuGiorni(daYmd(oggiK), k)), ko = {}, add = (r, x) => (ko[r] = ko[r] || []).push(x);
  let attesi = 0; for (const g of p.giorni) for (const v of g.voci) if (!v.speciale && Studio.dataVoce(v, g, pid) < dopo && !Studio.stepFatto(v.k, p)) attesi++;
  const rit = Ripianifica.inRitardo(dopo, p); if (rit.length !== attesi) add('R1', rit.length + ' contro ' + attesi);
  const prop = Ripianifica.proponi('presto', dopo, p), conPosto = prop.filter(x => x.a);
  const chiusura = (p.giorni.find(g => g.voci.some(v => /^CHIUSURA/.test(v.k))) || p.giorni[p.giorni.length - 1]).data;
  for (const x of conPosto) if (x.a < dopo || (x.a === dopo && !x.buffer) || x.a > p.vincoliAI.dataTarget) add('R2', x.a);   // lo stesso giorno solo in un buffer (riassorbi)
  if (Ripianifica.fattibile(dopo, p) !== conPosto.length > 0) add('R4', String(conPosto.length));
  const annulla = Ripianifica.applica(prop, p), q = Studio.pkPiani().find(x => x.id === pid), cap = par.ore * 60, tot = {};
  for (const g of q.giorni) for (const v of g.voci) if (!v.speciale && v.min) { const d = Studio.dataVoce(v, g, pid); if (d > dopo) tot[d] = (tot[d] || 0) + v.min; }
  for (const [d, m] of Object.entries(tot)) if (m > cap) add('R3', d + ' ' + m + '/' + cap);
  annulla();
  return { ko: Object.fromEntries(Object.entries(ko).map(([r, v]) => [r, { n: v.length, primi: v.slice(0, 3) }])), ritardi: rit.length, conPosto: conPosto.length, senzaPosto: prop.length - conPosto.length, dopo };
}"""


# Mutazioni (--mutazioni): ogni corruzione del piano salvato deve far scattare la sua regola, poi il piano torna com'era.
MUTA = """([pid, par, oggiK, nome]) => {
  const p = Studio.pkPiani().find(x => x.id === pid), q = JSON.parse(JSON.stringify(p)), voci = [];
  for (const g of q.giorni) for (const v of g.voci) if (!v.speciale && v.min && !v.isBuffer) voci.push([g, v]);
  const futuro = voci.filter(([g, v]) => g.data > oggiK && v.ora && v.livelloCognitivo && !v.isRipassoFSRS);
  const [g, v] = futuro[Math.floor(futuro.length / 2)], fin = par.finestre.find(f => f.giornoSettimana === daYmd(g.data).getDay());
  const sposta = (d) => { g.voci = g.voci.filter(x => x !== v); let gg = q.giorni.find(x => x.data === d); if (!gg) { gg = { data: d, voci: [] }; q.giorni.push(gg); q.giorni.sort((a, b) => a.data < b.data ? -1 : 1); } gg.voci.push(v); };
  if (nome === 'P1') { for (const gg of q.giorni) gg.voci = gg.voci.filter(x => !(x.uid === v.uid && x.livelloCognitivo === 1 && !x.isRipassoFSRS)); }
  if (nome === 'P2') sposta(ymd(piuGiorni(daYmd(oggiK), -1)));
  if (nome === 'P3') v.min += par.ore * 60;
  if (nome === 'P4') v.ora = '03:00';
  if (nome === 'P5') { const w = g.voci.find(x => x !== v && x.ora && x.min); if (w) v.ora = w.ora; else { g.voci.push({ ...v, k: v.k + '~bis' }); } }
  if (nome === 'P6') {   // il primo L1 diventa l'ultimo livello: prima dei livelli intermedi. In un'unità con almeno 2 sessioni (una sola sessione L1–L4 non ha un ordine da violare)
    const n = uid => voci.filter(([gg, x]) => x.uid === uid && x.livelloCognitivo && !x.isRipassoFSRS).length, uid = n(v.uid) > 1 ? v.uid : (voci.find(([gg, x]) => x.livelloCognitivo === 1 && n(x.uid) > 1) || [, v])[1].uid;
    const l1 = voci.find(([gg, x]) => x.uid === uid && x.livelloCognitivo === 1 && !x.isRipassoFSRS); l1[1].livelloCognitivo = par.livello; delete l1[1].livelloFino;
  }
  if (nome === 'P7') sposta(ymd(piuGiorni(daYmd(q.vincoliAI.dataTarget), 2)));
  if (nome === 'P8') { const u = q.unita, con = new Set(voci.filter(([gg, x]) => x.livelloCognitivo === 1).map(([gg, x]) => x.uid)), j = u.map((x, i) => con.has(x.uid) ? i : -1).filter(i => i > 1).pop(); [u[1], u[j]] = [u[j], u[1]]; }   // con l'ultima unità che ha sessioni
  q.aggiornato = new Date().toISOString(); Studio.importa(q, false, true);
  return () => 0;
}"""
RIMETTI = """([pid, orig]) => { orig.aggiornato = new Date().toISOString(); Studio.importa(orig, false, true); }"""

scelti = [x for x in arg.libri.split(',') if x]
rapporto = {'seme': SEME, 'libri': {}}
rossi = 0
with sync_playwright() as p:
    b = p.chromium.launch()
    for l in libri():
        if scelti and l['id'] not in scelti: continue
        par = parametri(l['id']); percorso(l)
        ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
        ctx.route('https://**/*', lambda r: r.abort())   # rete esterna chiusa: 0 token per costruzione
        pg = ctx.new_page(); pg.set_default_timeout(180000); errori = []
        pg.on('pageerror', lambda e: errori.append(str(e)[:160]))
        pg.clock.install(time=par['avvio'])
        pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
        t0 = time.time(); esito = {'par': {k: v for k, v in par.items() if k != 'finestre'} | {'giorniSett': [f['giornoSettimana'] for f in par['finestre']], 'fascia': par['finestre'][0]['oraInizio'] + '-' + par['finestre'][0]['oraFine']}}
        ko = {}
        try:
            ind = pg.evaluate(INDICE, [l['sha256'], l['titolo'], l['materia'], l['pagine']])
            titoli = ind.pop('titoli')
            if ind['n'] < l['pagine'] / 30: ko['I1'] = {'n': 1, 'primi': ['%d argomenti per %d pagine' % (ind['n'], l['pagine'])]}
            if ind['indietro']: ko['I2'] = {'n': len(ind['indietro']), 'primi': ind['indietro'][:3]}
            if ind['mancanti'] or ind['doppie']: ko['I3'] = {'n': len(ind['mancanti']) + len(ind['doppie']), 'primi': (ind['mancanti'] + ind['doppie'])[:3]}
            if ind['oltre']: ko['I4'] = {'n': len(ind['oltre']), 'primi': ind['oltre'][:3]}
            esito['indice'] = {k: (len(v) if isinstance(v, list) else v) for k, v in ind.items()}
            if arg.dettagli:
                for i in sorted(set(ind['indietro'] + ind['oltre'] + [j - 1 for j in ind['indietro']])): print('   indice[%d] %s' % (i, titoli[i]))
            pia = pg.evaluate(PIANO, [l['sha256'], l['materia'], par]); esito['piano'] = pia
            if not pia['piano'] and not (pia['stato'] == 'critico' and pia['oreNec'] > pia['oreDisp']): ko['P0'] = {'n': 1, 'primi': [pia['stato']]}
            if pia['piano']:
                oggiK, adesso = par['avvio'][:10], par['avvio'][11:16]
                ko.update(pg.evaluate(REGOLE, [pia['pid'], par, oggiK, adesso]))
                if pia['stato'] == 'ottimale' and pia['statoPiano'] == 'critico': ko['P9'] = {'n': pia['avanzi'], 'primi': ['%.0f h su %.0f, %d fuori calendario' % (pia['oreNec'], pia['oreDisp'], pia['avanzi'])]}
                if 'P1d' in ko: esito['dichiarati'] = ko.pop('P1d')['n']   # livelli fuori calendario detti nella nota: non è un rosso
                if arg.mutazioni:
                    orig = pg.evaluate("pid => Studio.pkPiani().find(x => x.id === pid)", pia['pid']); esito['mutazioni'] = {}
                    for m in ('P1', 'P2', 'P3', 'P4', 'P5', 'P6', 'P7', 'P8'):
                        pg.evaluate(MUTA, [pia['pid'], par, oggiK, m]); r = pg.evaluate(REGOLE, [pia['pid'], par, oggiK, adesso]); pg.evaluate(RIMETTI, [pia['pid'], orig])
                        esito['mutazioni'][m] = m in r and r[m]['n'] > ko.get(m, {'n': 0})['n']   # scatta, o scatta di più se era già rossa
                    print('     mutazioni rosse %d/8 %s' % (sum(esito['mutazioni'].values()), ' '.join(k for k, v in esito['mutazioni'].items() if not v) or ''), flush=True)
                    if not all(esito['mutazioni'].values()): ko['MUT'] = {'n': 1, 'primi': [k for k, v in esito['mutazioni'].items() if not v]}
                vis = pg.evaluate(VISTE, [pia['pid'], oggiK]); ko.update({k: {'n': len(v), 'primi': v[:3]} for k, v in vis.pop('ko').items()}); esito['viste'] = vis
                rip = pg.evaluate(RIPIANIFICA, [pia['pid'], par, oggiK, par['ritardo']]); ko.update(rip.pop('ko')); esito['ripianifica'] = rip
        except Exception as e:
            ko['ERR'] = {'n': 1, 'primi': [str(e).split('\n')[0][:200]]}
        if errori: ko['ERR-pagina'] = {'n': len(errori), 'primi': errori[:2]}
        esito['ko'] = ko; esito['s'] = round(time.time() - t0, 1)
        rapporto['libri'][l['id']] = esito
        rossi += bool(ko)
        print(('  ok  ' if not ko else ' FAIL ') + '%-12s %s · indice %s · piano %s · %ss %s' % (
            l['id'], 'avvio %s, esame +%dg, %dh/g, L%d' % (par['avvio'][:16], par['giorniEsame'], par['ore'], par['livello']),
            esito.get('indice', {}).get('n', '?'), (esito.get('piano') or {}).get('stato', '?'), esito['s'],
            ' '.join('%s×%d' % (k, v['n']) for k, v in sorted(ko.items()))), flush=True)
        if ko and arg.dettagli:
            for k, v in sorted(ko.items()): print('       %s %s' % (k, v['primi']))
        ctx.close()
    b.close()
os.makedirs(os.path.join(QUI, '..', 'artifacts'), exist_ok=True)
with open(os.path.join(QUI, '..', 'artifacts', 'corpus-%d.json' % SEME), 'w', encoding='utf-8') as f: json.dump(rapporto, f, ensure_ascii=False, indent=1)
print('CORPUS seme %d: %d libri, %d con regole violate' % (SEME, len(rapporto['libri']), rossi))
sys.exit(1 if rossi else 0)
