"""157 · Banco «programma d'esame → pagine del libro» (fase 0, 18/12/2026). Misura il generatore di piani VERO dell'app
(Biblioteca.estraiIndice → indice del libro → Pianificatore.creaPiano con il programma, 0 token, niente AI) su fogli d'esame
scritti per il banco con le risposte attese annotate a mano leggendo le pagine (test/corpus/programmi/*.json).

Libri: test/corpus/libri.json (es. Psychology 2e, EN) e test/corpus/programmi/libri.json (es. Patologia generale, IT, composto
da più PDF). Banchi locali fuori dal repo (es. il foglio di Biologia dell'utente col suo libro): IMC_PROGRAMMI_EXTRA = file JSON
{"banchi": [ {…stesso formato, "libro": {id, titolo, materia, file|url, sha256, byte}} ]}. Mai testo del libro nell'esito.

Misure per banco (criterio di fatto della scheda docs/scouting/2026-12-18-indice-profondo-programma.md):
  M1 sezioni del foglio ❌ (meno di metà delle voci presenti nel libro coperte da un'unità giusta)   soglia 0
  M2 falsi positivi: unità tenute che nessuna voce del foglio chiede                                  soglia ≤ 2
  M3 voci presenti con citazione verificata (testo trovato nella pagina dichiarata, dentro l'unità)   soglia ≥ 90%
  M4 ordine: Spearman ρ tra ordine delle sezioni del foglio e primo giorno in calendario             soglia ≥ 0,9
  M5 voci assenti dal libro dichiarate assenti                                                         soglia 100%
  M6 voci coperte ma fuori calendario                                                                  soglia 0
Contratto per il motore nuovo (fasi 1–4): piano.programma.voci = [{voce, unita: [uid], pagina (del PDF, da 1), citazione,
stato: 'verificata' | 'trovata' | 'assente'}]. Finché manca, M1/M5 si stimano da tenute e nonTrovati (stima generosa) e M3 = 0.

Uso: python3 test/corpus/banco_programma.py [id …] ; esito in test/artifacts/banco-programma.json (solo numeri).
Uscita 1 se un banco non rispetta le soglie (fase 0: rosso atteso).
"""
import glob, json, os, sys
QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(QUI, '..')); sys.path.insert(0, QUI)
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
from scarica import libri, percorso, CARTELLA

SOGLIE = {'M1': 0, 'M2': 2, 'M3': 0.9, 'M4': 0.9, 'M5': 1.0, 'M6': 0}


def banchi():
    tutti_libri = {l['id']: l for l in libri()}
    with open(os.path.join(QUI, 'programmi', 'libri.json'), encoding='utf-8') as f:
        tutti_libri.update({l['id']: l for l in json.load(f)['libri']})
    out = []
    for p in sorted(glob.glob(os.path.join(QUI, 'programmi', '*.json'))):
        if os.path.basename(p) == 'libri.json':
            continue
        with open(p, encoding='utf-8') as f:
            b = json.load(f)
        b['libro'] = tutti_libri[b['libro']]
        out.append(b)
    extra = os.environ.get('IMC_PROGRAMMI_EXTRA')
    if extra and os.path.exists(extra):
        with open(extra, encoding='utf-8') as f:
            out += json.load(f)['banchi']
    return out


CARICA = """async ([sha, titolo, materia, pagine]) => {   // eslint: pagine riassegnata se 0
  await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
  await caricaChunk('piano-mappa.js', () => typeof MappaPiano !== 'undefined');
  await caricaChunk('piano-programma.js', () => typeof ProgrammaPiano !== 'undefined');
  const b = new Uint8Array(await (await fetch('/__corpus/' + sha + '.pdf')).arrayBuffer());
  await PdfCache.conserva('locale-' + sha, b, 'v1');
  if (!pagine) pagine = await TestoPdf.con(new Blob([b]), async pdf => pdf.numPages);
  const lib = { id: 'bp-' + sha.slice(0, 8), type: 'libro', updatedAt: 0, nome: titolo, materia, fonte: 'auto', mappa: null, pdf: [{ nome: titolo + '.pdf', id: 'locale-' + sha, versione: 'v1', pagine }] };
  await Stato.salva(lib, true);
  const voci = await Biblioteca.estraiIndice(Stato.prendi(lib.id)), l = Stato.prendi(lib.id), tr = l.mappa && l.mappa.tratti[0];
  window._libro = { id: lib.id, sha, sc: tr ? tr.pdfDa - (+tr.stampDa || 1) : 0 };
  return { voci: voci.length, sc: window._libro.sc };
}"""

PIANO = """async ([foglio, materia]) => {
  const l = Stato.prendi(window._libro.id), oggi = new Date(), giorni = 60;
  const fine = new Date(oggi.getTime() + giorni * 864e5), ymd2 = d => d.toISOString().slice(0, 10);
  const v = { materiaCodice: materia, archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: ymd2(fine), livelloPartenza: 'da_zero', livelloObiettivo: 4,
    finestreSettimanali: [0, 1, 2, 3, 4, 5, 6].map(g => ({ giornoSettimana: g, oraInizio: '08:00', oraFine: '21:00' })), maxOreGiorno: 8, programma: foglio, gradino: 1 };
  // come «Libro della Biblioteca» del wizard (PianoCrea, usaLibro): il PDF dell'indice se c'è, l'indice incollato solo se no
  const pdf = (l.pdf || []).map(x => x.id).filter(Boolean), ids = l.indicePdf ? [l.indicePdf] : pdf.length === 1 ? pdf : [];
  if (ids.length) v.sorgentiDriveIds = ids;
  const dip = PianiAI.dipendenze({ usaAI: false, testoIndice: ids.length ? undefined : testoIndiceLibro(l), pid: 'bp-piano', titolo: 'Banco', materia });
  const x = await Pianificatore.creaPiano(v, dip), p = x.piano;
  if (!p) return { errore: 'nessun piano: ' + (x.errore || x.fatt && x.fatt.stato) };
  const primo = {};
  // 157 fase 4: giorno + posto nella giornata (la sequenza in cui si studia); con la sola data, più sezioni nello stesso giorno erano
  // pareggi e lo Spearman scendeva anche con l'ordine giusto (Patologia: 7 sezioni in 2 giorni, tutte in fila → ρ 0,866)
  for (const g of p.giorni) g.voci.forEach((vo, k) => { if (vo.uid && !(vo.uid in primo)) primo[vo.uid] = g.data + '#' + String(k).padStart(3, '0'); });
  const dentro = new Set((p.programma && p.programma.tenute) || p.unita.map(u => u.uid));
  return { unita: p.unita.map(u => ({ uid: u.uid, num: u.num || '', titolo: u.titolo, pagine: u.pagine || null, tenuta: dentro.has(u.uid) })),
    programma: p.programma || null, primo, sc: window._libro.sc, indice: (l.indice || []).length };
}"""

# voce del foglio → frammenti con cui l'app la cerca (stima per il motore di oggi, che non dice quale voce ha abbinato a quale unità)
FRAMMENTI = """(righe) => righe.map(r => ProgrammaPiano.argomentiProgramma('- ' + r).argomenti)"""

CITAZIONI = """async (cit) => {   // [[pagina PDF, citazione]] → true se la citazione (≥ 12 lettere) è nel testo della pagina riletto dal PDF
  // 157 fase 2: testo pulito della pagina (modo 'struttura': maiuscoletto riunito, finto grassetto senza doppioni) e chiave senza
  // spazi né legature; prima il testo grezzo («D D ESTINO ESTINO») bocciava le citazioni giuste dei titoli
  const norma = s => TestoPdf.chiave(s).replace(/ /g, '');
  const out = []; await TestoPdf.con(new Blob([await PdfCache.prendi('locale-' + window._libro.sha, undefined, 'v1', true)]), async pdf => {
    for (const [p, c] of cit) { const t = norma(await TestoPdf.pagina(pdf, p, 'struttura')), q = norma(c); out.push(q.length >= 12 && t.includes(q)); } });
  return out;
}"""


def spearman(xs, ys):
    def ranghi(v):
        o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]:
                j += 1
            for k in range(i, j + 1):
                r[o[k]] = (i + j) / 2.0
            i = j + 1
        return r
    rx, ry = ranghi(xs), ranghi(ys); n = len(xs)
    if n < 3:
        return None
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = (sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry)) ** 0.5
    return num / den if den else None


def giusta(num, attese):
    """Un'unità risponde a una voce se ha il numero atteso o ne è una sottosezione (3.2 → 3.2, 3.2.1)."""
    return bool(num) and any(num == a or num.startswith(a + '.') for a in attese)


def richiesta(num, tutte_attese):
    """Un'unità è chiesta dal foglio se risponde a una voce, o se è l'introduzione del capitolo di una sezione chiesta (3 per 3.2)."""
    return bool(num) and any(num == a or num.startswith(a + '.') or a.startswith(num + '.') for a in tutte_attese)


def misura(b, r, frammenti, verifica):
    unita = {u['uid']: u for u in r['unita']}
    tenute = [u for u in r['unita'] if u['tenuta']]
    prog = r['programma'] or {}
    nontrovati = set(prog.get('nonTrovati') or [])
    voci_motore = {v['voce']: v for v in (prog.get('voci') or [])}
    presenti = [v for v in b['voci'] if v['attese']]
    assenti = [v for v in b['voci'] if not v['attese']]
    esito_voce = {}
    for i, v in enumerate(b['voci']):
        m = voci_motore.get(v['voce'])
        if m is not None:
            us = [unita[x] for x in m.get('unita') or [] if x in unita]
            coperta = any(giusta(u['num'], v['attese']) for u in us)
            esito_voce[i] = {'coperta': coperta and m.get('stato') != 'assente', 'assente': m.get('stato') == 'assente',
                             'unita': [u['uid'] for u in us if giusta(u['num'], v['attese'])], 'cit': m if m.get('pagina') and m.get('citazione') else None}
        else:   # stima per il motore di oggi: trovata se almeno un frammento non è tra i non trovati, coperta se un'unità giusta è tenuta
            fr = frammenti[i]
            trovata = any(f not in nontrovati for f in fr) if fr else False
            us = [u for u in tenute if giusta(u['num'], v['attese'])]
            esito_voce[i] = {'coperta': trovata and bool(us), 'assente': not trovata, 'unita': [u['uid'] for u in us], 'cit': None}
    # M1 sezioni
    sez = []
    for s in range(1, len(b['sezioni']) + 1):
        vs = [i for i, v in enumerate(b['voci']) if v['sezione'] == s and v['attese']]
        if not vs:
            continue
        q = sum(esito_voce[i]['coperta'] for i in vs) / len(vs)
        sez.append({'sezione': s, 'quota': round(q, 2), 'stato': '✅' if q >= 0.8 else '🟡' if q >= 0.5 else '❌'})
    # M2 falsi positivi
    tutte_attese = [a for v in presenti for a in v['attese']]
    fp = [u for u in tenute if not richiesta(u['num'], tutte_attese)]
    # M3 citazioni verificate: pagina dentro un'unità giusta (pagine stampate + scarto) e testo trovato nella pagina
    cit, idx = [], []
    for i, v in enumerate(b['voci']):
        e = esito_voce[i]
        if v['attese'] and e['cit']:
            pag = int(e['cit']['pagina'])
            # 157 fase 2: le unità del libro della Biblioteca hanno già le pagine del PDF (Biblioteca.leggiFonte → sintetico); prima qui si
            # sommava lo scarto stampata→PDF una seconda volta e nessuna citazione poteva cadere dentro l'unità
            dentro = any(unita[u]['pagine'] and unita[u]['pagine'][0] <= pag <= unita[u]['pagine'][1] for u in e['unita'])
            if dentro:
                cit.append([pag, e['cit']['citazione']]); idx.append(i)
    ok_cit = sum(verifica(cit)) if cit else 0
    # M4 ordine e M6 fuori calendario
    xs, ys, fuori = [], [], 0
    for s in range(1, len(b['sezioni']) + 1):
        date = [r['primo'][u] for i, v in enumerate(b['voci']) if v['sezione'] == s for u in esito_voce[i]['unita'] if u in r['primo']]
        if date:
            xs.append(s); ys.append(min(date))
    for i, v in enumerate(b['voci']):
        e = esito_voce[i]
        if e['coperta'] and not any(u in r['primo'] for u in e['unita']):
            fuori += 1
    rho = spearman(xs, [sorted(set(ys)).index(y) for y in ys]) if xs else None
    m = {'M1': sum(1 for x in sez if x['stato'] == '❌'), 'M2': len(fp),
         'M3': round(ok_cit / len(presenti), 3) if presenti else 1.0,
         'M4': round(rho, 3) if rho is not None else None,
         'M5': round(sum(esito_voce[b['voci'].index(v)]['assente'] for v in assenti) / len(assenti), 3) if assenti else 1.0,
         'M6': fuori}
    passa = {'M1': m['M1'] <= SOGLIE['M1'], 'M2': m['M2'] <= SOGLIE['M2'], 'M3': m['M3'] >= SOGLIE['M3'],
             'M4': m['M4'] is not None and m['M4'] >= SOGLIE['M4'], 'M5': m['M5'] >= SOGLIE['M5'], 'M6': m['M6'] <= SOGLIE['M6']}
    return {'misure': m, 'passa': passa, 'sezioni': sez, 'falsi_positivi': [u['num'] or '(senza numero)' for u in fp],
            'pagine_fp': [u['pagine'] for u in fp][:8],
            'unita_indice': len(r['unita']), 'unita_tenute': len(tenute), 'voci': len(b['voci']), 'voci_presenti': len(presenti),
            'voci_coperte': sum(esito_voce[i]['coperta'] for i, v in enumerate(b['voci']) if v['attese']),
            'contratto_voci': bool(voci_motore), 'applicato': bool(prog.get('applicato')), 'motivo': prog.get('motivo'),
            'non_trovati': len(nontrovati)}


def main():
    scelti = sys.argv[1:]
    RADICE = os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', '..', 'dist')))
    LINK = os.path.join(RADICE, '__corpus')
    if not os.path.islink(LINK):
        os.symlink(CARTELLA, LINK)
    srv, BASE = servi(RADICE)
    esito, rossi = {}, []
    with sync_playwright() as p:
        br = p.chromium.launch()
        for b in banchi():
            if scelti and b['id'] not in scelti:
                continue
            l = b['libro']; percorso(l)
            ctx = br.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
            ctx.route('https://**/*', lambda q: q.abort())
            pg = ctx.new_page(); pg.set_default_timeout(600000); errori = []
            pg.on('pageerror', lambda e: errori.append(str(e)[:160]))
            pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
            pagine = l.get('pagine') or 0
            c = pg.evaluate(CARICA, [l['sha256'], l['titolo'], b['materia'], int(pagine) if pagine else 0])
            r = pg.evaluate(PIANO, [b['foglio'], b['materia']])
            if r.get('errore'):
                esito[b['id']] = {'errore': r['errore']}; rossi.append(b['id'] + ': ' + r['errore']); ctx.close(); continue
            fr = pg.evaluate(FRAMMENTI, [v['voce'] for v in b['voci']])
            e = misura(b, r, fr, lambda cit: pg.evaluate(CITAZIONI, cit))
            e['indice'] = c; e['errori_pagina'] = len(errori)
            esito[b['id']] = e
            m = e['misure']
            print(f"{b['id']} ({b['lingua']}, {b['materia']}): indice {c['voci']} voci, unità tenute {e['unita_tenute']}/{e['unita_indice']}, "
                  f"voci coperte {e['voci_coperte']}/{e['voci_presenti']}, programma applicato: {e['applicato']} {e['motivo'] or ''}", flush=True)
            for k in ('M1', 'M2', 'M3', 'M4', 'M5', 'M6'):
                print(f"  {'ok  ' if e['passa'][k] else 'ROSSO'} {k} = {m[k]} (soglia {'≤' if k in ('M1', 'M2', 'M6') else '≥'} {SOGLIE[k]})")
            print('  sezioni:', ' '.join(f"{x['sezione']}{x['stato']}" for x in e['sezioni']))
            if not all(e['passa'].values()):
                rossi.append(b['id'])
            ctx.close()
        br.close()
    srv.shutdown()
    os.makedirs(os.path.join(QUI, '..', 'artifacts'), exist_ok=True)
    with open(os.path.join(QUI, '..', 'artifacts', 'banco-programma.json'), 'w', encoding='utf-8') as f:
        json.dump(esito, f, ensure_ascii=False, indent=1)
    print('ROSSO: ' + ', '.join(rossi) if rossi else 'TUTTO OK')
    sys.exit(1 if rossi else 0)


if __name__ == '__main__':
    main()
