"""31/12/2026 (N79): banco delle domande della lezione. Le domande di verifica riguardano solo ciò che è stato spiegato fin lì?
STRUMENTO di misura, non test della suite. Percorso reale (come banco_lezione.py): Lezione.apri → «Dividi» → spiegazione e domande → Avanti fino in fondo,
su due build dell'artefatto: quella di oggi e quella nuova. Il visore finto passa ogni prompt dell'app a Groq e tiene la risposta su disco.

Fonti: 15 passi di 9 libri aperti (7 in italiano da 2 libri, 8 in inglese da 7), 4 pagine da 1.900 battute; 4 passi di riserva, in ordine. Lezioni da 3 concetti: si misurano i primi 2, così
ognuno ha un «concetto dopo» (condizione di D); il terzo non si fa scrivere. Nessun dato dell'utente. I testi stanno in --dir, mai nel repo.
Chi scrive spiegazioni e domande: --scrive (gpt-oss-20b). «Dividi» (solo titoli e pagine, uguali per le due versioni): --divide (gpt-oss-120b, per non togliere richieste a chi scrive).
Le stesse spiegazioni per le due versioni: il prompt della spiegazione è lo stesso, quindi la risposta è quella già su disco; se cambiasse il banco si ferma e lo dice.
Le opzioni troppo lunghe non si riscrivono (sarebbe un'altra richiesta e non cambia di che cosa parla la domanda).

Riprendibile: <dir>/risposte.jsonl si scrive dopo OGNI richiesta. A quota finita (100 richieste al giorno per modello, misurate il 31/12) esce con codice 3: lo stesso comando
riparte da dov'era, stesse lezioni; vecchia e nuova della stessa lezione sono di seguito. Le conte si stampano solo alla fine. <dir>/lezioni.jsonl: le conte per lezione. <dir>/errori.txt: il limite detto da Groq. <dir>/domande.jsonl, una riga per domanda proposta dal modello, scartate comprese, non mescolate:
  versione, lezione, lingua, materia, schermata, concetto, dopo (titoli), spiegazione (tutto ciò che lo studente ha letto fin lì, dove la domanda si vede), domanda, opzioni, giusta,
  perche (domanda aperta), spieg, prova, modello, esito (tenuta | spostata | in attesa | scartata; letto dal record della lezione), esito_subito (appena arrivate), motivo (solo per capire), attesa (è passata dall'attesa del concetto dopo), richiesta (1 o 2).

Che cosa NON dice: il tasso è di gpt-oss, non di Claude: vale il confronto fra i due prompt, non la cifra. Le 7 lezioni in italiano vengono da due soli libri. Le soglie a parole di 07-scrividomande.ts (0,5 e 0,25) sono congelate dal 31/12, prima di vedere un numero.

Uso: python3 test/corpus/banco_domande.py --dir D --oggi <dist-artefatto di main> --nuova <dist-artefatto del ramo> [--finto] [--lezioni gram,gdp]
  Senza --oggi si misura una versione sola, col nome dato da --nome (es. nuova2): divisioni e spiegazioni devono essere già in risposte.jsonl, dal giro di confronto. Se ne manca una si ferma. Niente lezioni di riserva: solo quelle del confronto.
  --finte-domande: divisioni e spiegazioni vere da disco, domande inventate, nessuna rete: prova che il giro riparta dalle stesse spiegazioni prima di spendere la quota.
  --finto: nessuna rete, risposte inventate dal testo delle pagine, per provare il banco stesso."""
import argparse, hashlib, html, json, os, re, sys, time, urllib.error, urllib.request
QUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(QUI, '..'))
from playwright.sync_api import sync_playwright
from comune import servi, MASCOTTE_SPENTA

A = 'https://archive.org/download/oapen-20.500.12657-'; O = 'https://openstax.org/books/'
BATT, SPESA = A + '54760/8884533082_djvu.txt', A + '54818/9788884535542_djvu.txt'
FONTI = [  # id, lingua, materia, libro, pagina stampata della prima, file, indirizzo, da dove si taglia. Scelte il 31/12 prima di qualsiasi numero
    ('gram', 'it', 'Microbiologia', 'Manuale di batteriologia clinica', 21, 'batt', BATT, 'La colorazione di Gram Come già accennato'),
    ('gdp', 'en', 'Economics', 'Principles of Economics', 441, 'gdp', O + 'principles-economics-3e/pages/19-1-measuring-the-size-of-the-economy-gross-domestic-product', 'Macroeconomics is an empirical subject'),
    ('classici', 'it', 'Economia pubblica', 'La spesa pubblica nel XX secolo', 12, 'spesa', SPESA, 'Per gli economisti classici il ruolo dello Stato'),
    ('neuro', 'en', 'Psychology', 'Psychology 2e', 77, 'neuro', O + 'psychology-2e/pages/3-2-cells-of-the-nervous-system', 'Between signals, the neuron membrane'),
    ('enterococchi', 'it', 'Microbiologia', 'Manuale di batteriologia clinica', 51, 'batt', BATT, 'Gli enterococchi crescono bene nei terreni di coltura'),
    ('newton', 'en', 'Physics', 'Physics', 134, 'fisica', O + 'physics/pages/4-3-newtons-second-law-of-motion', 'Describing Newton’s Second Law of Motion'),
    ('regole', 'it', 'Economia pubblica', 'La spesa pubblica nel XX secolo', 171, 'spesa', SPESA, 'Negli anni Novanta è considerevolmente cresciuto l’interesse per le regole fiscali'),
    ('trasporto', 'en', 'Biology', 'Biology 2e', 142, 'trasporto', O + 'biology-2e/pages/5-2-passive-transport', 'The most direct forms of membrane transport are passive'),
    ('enteriti', 'it', 'Microbiologia', 'Manuale di batteriologia clinica', 78, 'batt', BATT, 'Alcune specie sono patogene per l’uomo e causano enteriti acute'),
    ('americhe', 'en', 'History', 'U.S. History', 8, 'storia', O + 'us-history/pages/1-1-the-americas', 'The first inhabitants of what would be named the Americas'),
    ('privati', 'it', 'Economia pubblica', 'La spesa pubblica nel XX secolo', 193, 'spesa', SPESA, 'Basandosi su questi criteri, la Banca Mondiale'),
    ('memoria', 'en', 'Psychology', 'Psychology 2e', 260, 'memoria', O + 'psychology-2e/pages/8-1-how-memory-functions', 'We get information into our brains through a process called encoding'),
    ('antibiogramma', 'it', 'Microbiologia', 'Manuale di batteriologia clinica', 121, 'batt', BATT, 'il momento più importante di tutta l’attività del laboratorio'),
    ('domanda', 'en', 'Economics', 'Principles of Economics', 48, 'domanda', O + 'principles-economics-3e/pages/3-1-demand-supply-and-equilibrium-in-markets-for-goods-and-services', 'Economists use the term demand to refer'),
    ('governo', 'en', 'Political science', 'American Government', 8, 'governo', O + 'american-government-3e/pages/1-1-what-is-government', 'The term government describes the means'),
]
RISERVA = [  # in quest'ordine, se una lezione ha meno di 3 concetti o se le domande sono meno di 120 per versione
    ('micobatteri', 'it', 'Microbiologia', 'Manuale di batteriologia clinica', 109, 'batt', BATT, 'La tecnica considerata, ormai universalmente, di riferimento'),
    ('chimica', 'en', 'Chemistry', 'Chemistry 2e', 330, 'chimica', O + 'chemistry-2e/pages/7-1-ionic-bonding', 'A cation (a positive ion) forms when'),
    ('parlamenti', 'it', 'Economia pubblica', 'La spesa pubblica nel XX secolo', 138, 'spesa', SPESA, 'Per quanto riguarda le imposte, i Parlamenti'),
    ('sociologia', 'en', 'Sociology', 'Introduction to Sociology', 112, 'sociologia', O + 'introduction-sociology-3e/pages/5-1-theories-of-self-development', 'Psychoanalyst Sigmund Freud'),
]
CONCETTI, MISURATI, PAGINE, BATTUTE, MINIMO = 3, 2, 4, 1900, 120
a = argparse.ArgumentParser(); a.add_argument('--dir', required=True); a.add_argument('--oggi', default=''); a.add_argument('--nuova', required=True); a.add_argument('--nome', default='nuova')
a.add_argument('--scrive', default='openai/gpt-oss-20b'); a.add_argument('--divide', default='openai/gpt-oss-120b'); a.add_argument('--finto', action='store_true'); a.add_argument('--finte-domande', action='store_true'); a.add_argument('--lezioni', default='')
arg = a.parse_args(); FINTE = arg.finto or arg.finte_domande; os.makedirs(arg.dir, exist_ok=True); VERS = [(v, d) for v, d in (('oggi', arg.oggi), (arg.nome, arg.nuova)) if d]
FILE = os.path.join(arg.dir, 'risposte.jsonl'); RISP = {}; FATTE = {}
if os.path.exists(FILE):
    for r in map(json.loads, open(FILE, encoding='utf-8')): RISP[r['k']] = r


class QuotaFinita(Exception): pass


def testo_di(nome, url):
    p = os.path.join(arg.dir, nome + '.txt')
    if not os.path.exists(p):
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (imc-banco)'}), timeout=90) as r: t = r.read().decode('utf-8', 'replace')
        if '<html' in t[:2000].lower():
            m = re.search(r'<main.*?</main>', t, re.S); t = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', m.group(0) if m else t, flags=re.S)
            t = html.unescape(re.sub(r'<[^>]+>', '', re.sub(r'<br\s*/?>|</p>|</li>|</h\d>|</td>|</th>', '\n', t)))
        open(p, 'w', encoding='utf-8').write(t)
    return open(p, encoding='utf-8').read()


def pagine(t, da):
    piano = lambda x: re.sub(r'\s+', ' ', re.sub(r'-\s?\n\s?(?=\w)', '', x)).replace("'", '’').strip()
    t = piano(t); i = t.find(piano(da))
    if i < 0: sys.exit('fonte cambiata: non trovo «%s»' % da)
    out = []
    for _ in range(PAGINE):
        j = min(len(t), i + BATTUTE); k = t.rfind('. ', i + int(BATTUTE * .7), j); j = k + 1 if k > 0 else j; out.append(t[i:j].strip()); i = j
    return out


def tipo(p): return 'dividi' if 'Dividi queste pagine' in p else 'domande' if 'domande di verifica' in p else 'spiega' if 'Spiega il concetto' in p else 'altro'


def groq(modello, p):
    corpo = {'model': modello, 'messages': [{'role': 'user', 'content': p}], 'temperature': 0, 'max_completion_tokens': 3000, 'reasoning_effort': 'low'}
    req = urllib.request.Request('https://api.groq.com/openai/v1/chat/completions', data=json.dumps(corpo).encode(),
                                 headers={'Content-Type': 'application/json', 'Authorization': 'Bearer x', 'User-Agent': 'imc-banco/1.0'})   # la chiave la mette il proxy
    for n in range(8):
        try:
            with urllib.request.urlopen(req, timeout=180) as r: j = json.load(r)
            t = j['choices'][0]['message'].get('content') or ''
            if not t.strip(): raise RuntimeError('risposta vuota (%s)' % j['choices'][0].get('finish_reason'))
            return t, j.get('usage') or {}
        except urllib.error.HTTPError as e:
            c = e.read().decode('utf-8', 'replace')
            if e.code == 429 and re.search(r'per day|\bRPD\b|\bTPD\b', c): raise QuotaFinita(c[:300])
            if e.code not in (429, 500, 502, 503): raise RuntimeError('%s %s' % (e.code, c[:300]))
            time.sleep(min(90, float(e.headers.get('retry-after') or 10 * (n + 1)) + 1))
        except (urllib.error.URLError, TimeoutError): time.sleep(10 * (n + 1))
    raise RuntimeError('troppi tentativi')


def finta(p):
    """Risposte inventate a 0 rete: spiegazione = prime frasi di una pagina; domande = una frase spiegata, una delle pagine e non spiegata, una senza prova, una del concetto dopo."""
    pag = re.findall(r'\[p\. (\d+)\]\s*(.*?)(?=\n*\[p\. \d+\]|\n\n[A-ZÀÈ]{4}|\Z)', p.split('\nPAGINE\n')[-1], re.S); frasi = lambda t: [x for x in re.split(r'(?<=\.)\s+', t.strip()) if len(x.split()) > 7]
    if tipo(p) == 'dividi': return json.dumps({'concetti': [{'titolo': 'Parte %d: %s' % (k + 1, ' '.join(t.split()[:4])), 'pagine': ['[p. %s]' % n]} for k, (n, t) in enumerate(pag[:4])]})
    n, t = pag[0]; f = frasi(' '.join(x for _, x in pag))
    if tipo(p) == 'spiega': return '%s [p. %s].\n\n%s [p. %s].' % (f[0].rstrip('.'), n, f[1].rstrip('.'), n)
    dom = lambda q, g, x: {'q': q, 'opts': [g, 'niente di tutto questo', 'il contrario esatto', 'non si può sapere'], 'giusta': g, 'spieg': 'Lo dice il libro [p. %s].' % n, 'prova': x}
    w = lambda x, da, a: ' '.join(x.split()[da:a]).strip('.,;')
    m = re.search(r'vengono dopo: Parte \d+: ([^;.]+)', p); poi = [dom('Di che cosa parla il seguito?', m.group(1), '')] if m else []   # del concetto dopo: deve aspettare
    return json.dumps({'domande': poi + [dom('Che cosa completa «%s»?' % w(f[0], 0, 4), w(f[0], 4, 9), w(f[0], 0, 9)), dom('E che cosa viene dopo «%s»?' % w(f[-1], 0, 4), w(f[-1], 4, 9), w(f[-1], 0, 9)), dom('Quanto pesa la Luna di zucchero?', 'dodici fragole viola', '')],
                       'perche': {'q': 'Perché «%s»?' % w(f[1], 0, 5), 'attesa': w(f[1], 5, 12) + ' [p. %s].' % n, 'prova': w(f[1], 0, 10)}}, ensure_ascii=False)


def rispondi(p):
    """La risposta a un prompt dell'app: da disco, o da Groq e subito su disco."""
    t = tipo(p)
    if t == 'altro': return json.dumps({'domande': []})   # opzioni troppo lunghe e simili: niente richieste
    m = 'finto' if arg.finto or arg.finte_domande and t == 'domande' else arg.divide if t == 'dividi' else arg.scrive; k = hashlib.sha256((m + '\n' + p).encode()).hexdigest()
    if k not in RISP:
        if t != 'domande' and not arg.oggi and not arg.finto: sys.exit('una versione sola: manca su disco una risposta «%s» del giro di confronto, e chiederla di nuovo cambierebbe la spiegazione. Mi fermo.' % t)
        if FINTE: testo, uso = finta(p), {}
        else: testo, uso = groq(m, p)
        RISP[k] = {'k': k, 'tipo': t, 'modello': m, 'prompt': p, 'testo': testo, 'uso': uso}; FATTE[t] = FATTE.get(t, 0) + 1
        with open(FILE, 'a', encoding='utf-8') as f: f.write(json.dumps(RISP[k], ensure_ascii=False) + '\n'); f.flush(); os.fsync(f.fileno())
        print('   %s %s (%s token)' % (t, m, uso.get('total_tokens', 0)), flush=True)
    x = RISP[k]['testo']
    if t == 'dividi':   # 3 concetti a lezione: i primi 3 che il modello ha dato
        try: j = json.loads(x[x.index('{'):x.rindex('}') + 1]); x = json.dumps({'concetti': j['concetti'][:CONCETTI]}, ensure_ascii=False)
        except (ValueError, KeyError): pass
    return x


SAMPLE = """window.__att = []; window.__reg = []; window.claude = { use: async c => c !== 'sample' ? null : async (turni, o) => {
  const p = turni.map(t => typeof t.content === 'string' ? t.content : (t.content || []).filter(x => x.type === 'text').map(x => x.text).join('\\n')).join('\\n');
  const x = { p }; const r = new Promise(s => { x.dai = s; }); __att.push(x); const t = await r; __reg.push({ p, t }); return { text: t, modelTierApplied: o.modelTier, modelApplied: 'banco' }; } };"""
# pronta la schermata: spiegazione scritta e domande arrivate (o dette «non pronte»)
STATO = """() => { const v = document.querySelector('.visore'); if (!v) return ''; if (/Non riesco a preparare/.test(v.innerText)) return 'errore: ' + v.innerText.slice(0, 200);
  const z = Lezione.tutte().find(l => l.id === window.__id), s = z && z.schermate[z.pos]; return s && s.testo && s.domande.length ? 'ok' : /non pronte|non è riuscito/.test(v.innerText) ? 'senza domande' : ''; }"""
ESITI = """([id, q]) => { const z = Lezione.prendi(id), D = typeof ScriviDomande !== 'undefined' && ScriviDomande._, i = q.i, S = z.schermate; let j = null; try { const t = q.t; j = JSON.parse(t.slice(t.indexOf('{'), t.lastIndexOf('}') + 1)); } catch { return null; }
  const stessa = (a, b) => a.q === b.q && a.giusta === b.giusta;
  return DomandeLezione.da(j).map(d => { let k = S[i].domande.some(x => stessa(x, d)) ? i : S.findIndex(s => s.domande.some(x => stessa(x, d))), e = k < 0 ? 'scartata' : k === i ? 'tenuta' : 'spostata', m = '';
    if (k < 0) { k = S.findIndex(s => (s.attesa || []).some(x => stessa(x, d))); if (k >= 0) { e = 'in attesa'; m = 'il concetto dopo non l\\'ha ancora presa'; } else { k = i; m = !D ? 'non è nella lezione' : D.posto(z, i, d) === 'qui' ? 'doppione, o oltre le 5' : 'nessuna spiegazione la regge fin qui'; } }
    const f = s => [s.testo, ...Object.values(s.altri || {}).map(x => x.testo)].filter(Boolean).join('\\n');
    return { schermata: k + 1, nata: i + 1, concetto: S[k].concetto, dopo: S.slice(k + 1).map(s => s.concetto), spiegazione: S.slice(0, k + 1).map(s => s.concetto + '\\n' + f(s)).join('\\n\\n'),
      domanda: d.q, opzioni: d.opts || [], giusta: d.giusta, perche: !!d.perche, spieg: d.spieg || '', prova: d.prova ?? null, provata: D && d.prova ? D.provata(d, S.slice(0, i + 1).map(DomandeLezione.spiegato).join('\\n')) : null, esito: e, motivo: m, attesa: k > i }; }); }"""


def lezione(b, base, versione, f, pag):
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); ctx.add_init_script(SAMPLE); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')"); lid, n = 'bd-' + f[0], list(range(1, len(pag) + 1))
    pg.evaluate("""([id, nome, materia, da, testi]) => Promise.all([Stato.salva({ id, type: 'libro', updatedAt: 0, nome, materia, fonte: 'mano', mappa: { fonte: 'mano', affidabilita: 'esatta', tratti: [{ pdfDa: 1, pdfA: testi.length, stampDa: da }] },
        pdf: [{ nome: id + '.pdf', id: 'locale-' + id, versione: 'v1', pagine: testi.length }] }), TestoPdf.inCache('bib:locale-' + id, 'eol', testi)])""", [lid, f[3], f[2], f[4], pag])
    pg.evaluate("([id, p]) => { window.__id = Lezione.idDi(id, p); void Lezione.apri(id, p); }", [lid, n]); fermo = time.time(); righe, fatte = [], {}

    def leggi():
        z = pg.evaluate("() => __id"); S = pg.evaluate("id => Lezione.prendi(id).schermate.map(s => s.concetto)", z); reg = [r for r in pg.evaluate("() => __reg") if tipo(r['p']) == 'domande']
        for r in reg[sum(fatte.values()):]:
            i = next(k for k, c in enumerate(S) if '«%s»' % c in r['p'][:len(c) + 160]); fatte[i] = fatte.get(i, 0) + 1
            for d in pg.evaluate(ESITI, [z, {'i': i, 't': r['t']}]) or []:
                righe.append({'versione': versione, 'lezione': f[0], 'lingua': f[1], 'materia': f[2], **d, 'modello': 'finto' if FINTE else arg.scrive, 'richiesta': fatte[i], 'testo': (i, r['t'])})
    while True:
        att, conc = pg.evaluate("() => [__att.map(x => x.p), (Lezione.tutte().find(l => l.id === __id)?.schermate || []).map(s => s.concetto)]")
        n = next((n for n, p in enumerate(att) if not (tipo(p) == 'spiega' and any('Spiega il concetto «%s»' % c in p for c in conc[MISURATI:]))), None)
        if n is not None: t = rispondi(att[n]); pg.evaluate("([n, t]) => __att.splice(n, 1)[0].dai(t)", [n, t]); fermo = time.time(); continue
        if conc and len(conc) < CONCETTI: ctx.close(); return None, len(conc)
        s = pg.evaluate(STATO)
        if s.startswith('errore'): raise RuntimeError(f[0] + ': ' + s)
        if s:
            if s != 'ok': print('   ! %s, schermata senza domande' % f[0], flush=True)
            leggi()   # l'esito com'è adesso, prima di andare avanti
            if pg.evaluate("() => Lezione.tutte().find(l => l.id === __id).pos") >= MISURATI - 1: break
            if pg.evaluate("() => { const b = document.querySelector('.lz-nav .btn:not(.neutro)'); if (!b || b.textContent === 'Fine') return true; b.click(); return false; }"): break
            pg.wait_for_timeout(150); fermo = time.time(); continue
        if time.time() - fermo > 60: raise RuntimeError('%s: ferma da 60 s: %s' % (f[0], pg.evaluate("() => document.querySelector('.visore')?.innerText.slice(0, 300)")))
        pg.wait_for_timeout(100)
    lid = pg.evaluate("() => __id"); S = pg.evaluate("id => Lezione.prendi(id).schermate.map(s => s.testo || '')", lid)
    for x in righe:   # chi aspettava può essere entrato nella schermata dopo: solo questo cambia, e resta scritto l'esito del momento
        i, t = x.pop('testo'); x['esito_subito'] = x['esito']
        if x['esito'] == 'in attesa':
            d = next(d for d in pg.evaluate(ESITI, [lid, {'i': i, 't': t}]) if (d['domanda'], d['giusta']) == (x['domanda'], x['giusta']))
            if d['esito'] == 'spostata': x.update({k: d[k] for k in ('esito', 'schermata', 'concetto', 'dopo', 'spiegazione')}, motivo='', attesa=True)
            elif d['esito'] == 'scartata': x.update(esito='scartata', motivo='aspettava, ma la spiegazione dopo non la regge o è un doppione')
    ctx.close(); return righe, S


def main():
    scelte = [f for f in FONTI + RISERVA if f[0] in arg.lezioni.split(',')] if arg.lezioni else list(FONTI); riserva = [] if arg.lezioni or not arg.oggi else list(RISERVA); tutte, note = [], []
    n = lambda v: sum(x['versione'] == v and not x['perche'] and x['esito'] in ('tenuta', 'spostata') for x in tutte)
    with sync_playwright() as pw:
        b = pw.chromium.launch(); siti = [(v, *servi(os.path.abspath(d))) for v, d in VERS]
        while scelte:
            f = scelte.pop(0); print(f[0], flush=True); mie, prima = [], None
            for v, _, base in siti:
                r, S = lezione(b, base, v, f, pagine(testo_di(f[5], f[6]), f[7]))
                if r is None: note.append('%s: solo %d concetti, entra la riserva' % (f[0], S)); mie = None; break
                if prima is not None and prima != S: raise RuntimeError(f[0] + ': le due versioni hanno spiegazioni diverse, il confronto non vale')
                prima = S; mie += r
            tutte += mie or []
            if riserva and (mie is None or not scelte and min(n(v) for v, _ in VERS) < MINIMO): scelte.append(riserva.pop(0))
        for _, srv, _ in siti: srv.shutdown()
        b.close()
    with open(os.path.join(arg.dir, 'domande.jsonl'), 'w', encoding='utf-8') as g: g.writelines(json.dumps(x, ensure_ascii=False) + '\n' for x in tutte)
    with open(os.path.join(arg.dir, 'lezioni.jsonl'), 'w', encoding='utf-8') as g:   # per lezione e versione, chiesto da D
        for z in dict.fromkeys(x['lezione'] for x in tutte):
            for v, _ in VERS:
                l = [x for x in tutte if x['lezione'] == z and x['versione'] == v]; c = lambda *e: sum(x['esito'] in e for x in l)
                g.write(json.dumps({'lezione': z, 'versione': v, 'chieste': len(l), 'tenute': c('tenuta'), 'spostate': c('spostata'), 'in attesa': c('in attesa'), 'scartate': c('scartata'), 'mostrate': c('tenuta', 'spostata'),
                                    'mostrate a scelta': sum(x['esito'] in ('tenuta', 'spostata') and not x['perche'] for x in l), 'richieste': len({(x['nata'], x['richiesta']) for x in l})}, ensure_ascii=False) + '\n')
    for v, _ in VERS:
        l = [x for x in tutte if x['versione'] == v]; c = lambda e: sum(x['esito'] == e for x in l)
        print('%-6s proposte %d · tenute %d · spostate %d · in attesa %d · scartate %d · richieste in più %d · a scelta mostrate %d' % (v, len(l), c('tenuta'), c('spostata'), c('in attesa'), c('scartata'), len({(x['lezione'], x['nata']) for x in l if x['richiesta'] == 2}), n(v)))
    print('\n'.join(note)); print('FINITO: %d righe in domande.jsonl; richieste nuove %s; token in tutto %d' % (len(tutte), FATTE, sum((r.get('uso') or {}).get('total_tokens', 0) for r in RISP.values())))


try: main()
except QuotaFinita as e:
    open(os.path.join(arg.dir, 'errori.txt'), 'a').write(time.strftime('%Y-%m-%dT%H:%M:%SZ ', time.gmtime()) + str(e) + '\n')   # il limite detto da Groq, con i numeri
    print('QUOTA DEL GIORNO FINITA, tutto salvato (%d risposte): rilancia lo stesso comando più tardi.\n%s' % (len(RISP), e), flush=True); os._exit(3)
