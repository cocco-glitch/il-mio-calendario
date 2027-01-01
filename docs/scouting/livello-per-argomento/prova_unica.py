"""Prova alla cieca: spiegazione e domande in UNA chiamata contro le DUE di oggi. 24 schermate in coppia, 4 materie, 2 IT + 2 EN. Soglie: PROTOCOLLO.md.
Non chiama nessun modello: scrive i prompt, legge le risposte. Build prima: node build.mjs && node build-artefatto.mjs. Testi e risposte mai nel repo.
  python3 prova_unica.py fonti <dir>    scarica i 4 testi aperti (archive.org, openstax.org) e li divide in pagine
  python3 prova_unica.py giro <dir>     percorre le lezioni dal percorso vero dell'app; scrive in da-fare.json i prompt senza risposta. Si ripete (6 giri: ogni
                                        spiegazione entra nel prompt della successiva) finché dice «0 da fare». Risposte: risposte.json = {chiave: testo}
  python3 prova_unica.py prossimo <dir> <1-4>   per un agente: salva la risposta scritta in bozza-N.txt, poi stampa UN prompt (turni: PROTOCOLLO.md)
  python3 prova_unica.py giudica <dir>  i due giudici ciechi su Groq, una coppia alla volta; riprende da dove si era fermato
  python3 prova_unica.py coppie <dir>   coppie.json per i giudici, lati A e B a caso; la chiave sta a parte (segreta.json)
  python3 prova_unica.py misura <dir>   misure a 0 token, poi i giudizi (giudizi-*.json) contro le soglie
  python3 prova_unica.py stima <dir>    quante risposte e quanti caratteri, con risposte finte lunghe come quelle vere"""
import hashlib, html, json, math, os, random, re, statistics as st, sys, time, urllib.error, urllib.request
QUI = os.path.dirname(os.path.abspath(__file__)); RAD = os.path.join(QUI, '..', '..', '..'); sys.path.insert(0, os.path.join(RAD, 'test')); sys.path.insert(0, os.path.join(RAD, 'test', 'corpus'))
from divieto import controlla
FONTI = [('batt', 'it', 'Microbiologia', 15, 'https://archive.org/stream/oapen-20.500.12657-54760/8884533082_djvu.txt', 'La colorazione di Gram Come già accennato',
          ['La colorazione di Gram', 'I metodi colturali', 'La semina e l’isolamento', 'Il prelievo dei campioni', 'L’emocoltura', 'I terreni di coltura']),
         ('spesa', 'it', 'Economia pubblica', 12, 'https://archive.org/download/oapen-20.500.12657-54818/9788884535542_djvu.txt', 'Per gli economisti classici il ruolo dello Stato',
          ['Il ruolo dello Stato per gli economisti classici', 'La redistribuzione della ricchezza', 'Le guerre mondiali e la spesa pubblica', 'La spesa durante la Grande Depressione', 'La politica keynesiana della domanda aggregata', 'La programmazione e i sistemi di bilancio']),
         ('neuro', 'en', 'Psychology', 77, 'https://openstax.org/books/psychology-2e/pages/3-2-cells-of-the-nervous-system', 'Psychologists striving',
          ['Glial cells and neurons', 'Myelin sheath', 'Membrane potential and resting potential', 'Action potential', 'Synapse and reuptake', 'Agonists and antagonists']),
         ('fisica', 'en', 'Physics', 130, 'https://openstax.org/books/physics/pages/4-3-newtons-second-law-of-motion', 'Newton’s second law',
          ['Newton’s second law', 'Weight and mass', 'Free fall', 'Net external force', 'Free-body diagrams', 'Rocket sled example'])]
CH = lambda x: hashlib.sha256(x.encode()).hexdigest()[:16]
def carica(d, f, z):
    p = os.path.join(d, f); x = json.load(open(p, encoding='utf8')) if os.path.exists(p) else z
    if f == 'risposte.json': x = {**x, **{k: v for n in '1234' for k, v in carica(d, 'risposte-%s.json' % n, {}).items()}}   # un file per agente: niente scritture insieme
    return x
def scrivi(d, f, x): json.dump(x, open(os.path.join(d, f), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
def fonti(d):
    out = []
    for i, l, m, s, u, da, cc in FONTI:
        t = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (imc-banco)'}), timeout=90).read().decode('utf8', 'replace')
        if '<html' in t[:3000].lower():
            x = re.search(r'<main.*?</main>', t, re.S) or re.search(r'<pre>.*?</pre>', t, re.S); t = x.group(0) if x else t
            t = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', t, flags=re.S); t = html.unescape(re.sub(r'<[^>]+>', '', re.sub(r'<br\s*/?>|</p>|</li>|</h\d>|</td>|</th>', '\n', t)))
        t = re.sub(r'\s+', ' ', re.sub(r'-\s?\n\s*(?=\w)', '', t)).strip(); k = t.find(da)
        if k < 0: sys.exit('fonte cambiata: ' + i)
        t = t[k:]; pp, k = [], 0
        while len(pp) < 8 and k < len(t) - 200: j = min(len(t), k + 2900); z = t.rfind('. ', k + 2000, j); j = z + 1 if z > 0 else j; pp.append(t[k:j].strip()); k = j
        if l == 'it' and i == 'spesa': pp = [p for p in pp if len(re.findall(r'\b[a-zà-ù]{3,}\b', p)) > 250]   # via la tabella illeggibile della scansione
        out.append(dict(id=i, fonte=u, lingua=l, materia=m, stampDa=s, pagine=pp, concetti=cc)); print(i, l, len(pp), 'pagine', sum(map(len, pp)), 'caratteri')
    scrivi(d, 'dati.json', out)
SAMPLE = """window.__c=[]; window.__r=%s; window.__h=%s; window.claude={use:async c=>c!=='sample'?null:async(turni,o)=>{ const m=turni.map(t=>typeof t.content==='string'?t.content:(t.content||[]).filter(x=>x.type==='text').map(x=>x.text).join('\\n')).join('\\n');
 const tipo=/domande di verifica/.test(m)?'domande':/Spiega il concetto/.test(m)?'spiega':'altro', b=new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(m))), k=[...b].map(x=>x.toString(16).padStart(2,'0')).join('').slice(0,16);
 let t=window.__r[k], vera=t!==undefined; if(!vera&&/La versione di prima aveva/.test(m)&&window.__u) t=window.__u; else if(vera&&tipo==='spiega') window.__u=t; if(t===undefined) t=tipo==='domande'?JSON.stringify({domande:[1,2].map(i=>({q:'Q'+i+'?',opts:['uno','due','tre','sei'],giusta:'due',spieg:'x'})),perche:{q:'Perché?',attesa:'x'}}):window.__h?[...m.split('\\n\\n').join('\\n').matchAll(/^\\[p\\. (\\d+)\\]\\n(.+)$/gm)].slice(0,3).map(([,n,x])=>x.slice(0,740).replace(/\\.$/,'')+' [p. '+n+'].').join('\\n\\n'):'SEGNAPOSTO [p. 0].';
 window.__c.push({tipo,k,m,vera}); if(o.onText) o.onText({text:t,delta:t}); return {text:t,modelTierApplied:o.modelTier,modelApplied:'registrato'}; }};"""
def percorri(d, finte=False, solo=None):
    """Le chiamate di ogni schermata, nell'ordine: [{id, i, concetto, spiega, domande}]. Si ferma alla prima spiegazione senza risposta."""
    from playwright.sync_api import sync_playwright
    from comune import servi, MASCOTTE_SPENTA
    srv, base = servi(os.path.join(RAD, 'dist-artefatto')); out = []; R = carica(d, 'risposte.json', {})
    with sync_playwright() as p:
        b = p.chromium.launch()
        for L in [x for x in carica(d, 'dati.json', []) if solo in (None, x['id'])]:
            c = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); c.add_init_script(SAMPLE % (json.dumps(R), json.dumps(finte))); c.add_init_script(MASCOTTE_SPENTA); g = c.new_page(); g.goto(base + 'index.html'); g.wait_for_selector('.tabbar')
            g.evaluate("""async L => { document.querySelectorAll('.aiuto,.foglio-sfondo').forEach(x => x.remove()); await caricaFontiStudio(); const n = L.pagine.length;
              await Promise.all([Stato.salva({ id: 'pu', type: 'libro', updatedAt: 0, nome: L.materia, materia: L.materia, fonte: 'auto', mappa: { fonte: 'mano', affidabilita: 'esatta', tratti: [{ pdfDa: 1, pdfA: n, stampDa: L.stampDa }] }, pdf: [{ nome: 'a.pdf', id: 'locale-pu', versione: 'v1', pagine: n }] }), TestoPdf.inCache('bib:locale-pu', 'eol', L.pagine)]);
              await caricaChunk('lezione.js', () => typeof Lezione !== 'undefined'); Lezione.apri('pu', L.pagine.map((_, i) => i + 1), { titolo: L.materia, materia: L.materia, concetti: L.concetti }); }""", L)
            for i in range(len(L['concetti'])):
                g.wait_for_function("n => new Set(window.__c.filter(x => x.tipo === 'domande').map(x => x.k)).size > n && document.querySelector('.lz-dom button')", arg=i, timeout=30000)
                pos = g.locator('.lz-pos').inner_text(); con = pos.split(' · ', 1)[1]; cc = g.evaluate('() => window.__c')
                sp = [x for x in cc if x['tipo'] == 'spiega' and 'Spiega il concetto «' + con + '»' in x['m']][0]; do = [x for x in cc if x['tipo'] == 'domande' and 'sul concetto «' + con + '»' in x['m']][0]
                out.append(dict(id=L['id'], lingua=L['lingua'], i=i, concetto=con, spiega=sp, domande=do))
                if not sp['vera'] and not finte: break
                if i < len(L['concetti']) - 1: g.locator('.lz-nav .btn:not(.neutro)').click(); g.wait_for_function("p => document.querySelector('.lz-pos').innerText !== p", arg=pos)
            c.close()
        b.close()
    srv.shutdown(); return out
def unisci(sp, do):
    """Il prompt unico: quello della spiegazione; dopo le pagine, le regole delle domande tolte le pagine, separate da === come nella rispiegazione."""
    regole = do[do.index('Da 2 a 5 domande'):do.index('\n\n[p. ')].replace('Solo JSON: {', 'Solo JSON valido, senza testo dopo: {')
    return sp + '\n\nFINITA LA SPIEGAZIONE, una riga con solo === e sotto le domande di verifica sullo stesso concetto, in italiano, dalle stesse pagine. Le regole sul carattere e sui paragrafi valgono solo per la spiegazione. La spiegazione non annuncia le domande.\n' + regole
def chiavi(x): u = unisci(x['spiega']['m'], x['domande']['m']); return x['spiega']['k'], x['domande']['k'], CH(u), u
def giro(d):
    R = carica(d, 'risposte.json', {}); da = []
    for x in percorri(d):
        a, b, c, u = chiavi(x)
        for chi, k, m in (('due-spiegazione', a, x['spiega']['m']), ('due-domande', b, x['domande']['m']), ('una', c, u)):
            if k not in R: da.append(dict(chi=chi, k=k, schermata=x['id'] + '-' + str(x['i']), prompt=m))
    scrivi(d, 'da-fare.json', da); print(len(da), 'da fare', {c: sum(x['chi'] == c for x in da) for c in ('due-spiegazione', 'due-domande', 'una')}); return da
def prossimo(d, n):
    n = int(n); st0 = carica(d, 'agente-%d.json' % n, dict(fatte=0, attesa=None)); boz = os.path.join(d, 'bozza-%d.txt' % n); L = [f[0] for f in FONTI]
    if st0['attesa']:
        t = open(boz, encoding='utf8').read().strip() if os.path.exists(boz) else ''
        if not t: print('MANCA LA RISPOSTA al prompt %d di 18. Scrivila in %s\n<<<\n%s\n>>>' % (st0['fatte'] + 1, boz, st0['attesa']['m'])); return False   # il prompt si ridà: un agente ripreso può averlo perso
        R = carica(d, 'risposte-%d.json' % n, {}); R[st0['attesa']['k']] = t; scrivi(d, 'risposte-%d.json' % n, R); os.makedirs(os.path.join(d, 'grezze'), exist_ok=True)
        os.replace(boz, os.path.join(d, 'grezze', '%d-%02d-%s-%s.txt' % (n, st0['fatte'] + 1, st0['attesa']['chi'], st0['attesa']['schermata']))); st0 = dict(fatte=st0['fatte'] + 1, attesa=None); scrivi(d, 'agente-%d.json' % n, st0)
    if st0['fatte'] == 18: print('FINITO: 18 risposte su 18.'); return
    chi, j = ('due-spiegazione', 'una', 'due-domande')[st0['fatte'] // 6], st0['fatte'] % 6; x = percorri(d, solo=L[(n - 1 + st0['fatte'] // 6) % 4])
    if chi != 'due-spiegazione' and not (len(x) == 6 and all(z['spiega']['vera'] for z in x)): print('PAUSA: %d risposte su 18 salvate. Fermati qui, verrai ripreso.' % st0['fatte']); return
    a, b, c, u = chiavi(x[j]); k, m = {'due-spiegazione': (a, x[j]['spiega']['m']), 'due-domande': (b, x[j]['domande']['m']), 'una': (c, u)}[chi]
    st0['attesa'] = dict(k=k, chi=chi, schermata=x[j]['id'] + '-' + str(j), m=m); scrivi(d, 'agente-%d.json' % n, st0); print('PROMPT %d di 18. Scrivi la risposta in %s\n<<<\n%s\n>>>' % (st0['fatte'] + 1, boz, m))
def groq(modello, p, n=8, **extra):
    q = urllib.request.Request('https://api.groq.com/openai/v1/chat/completions', headers={'Content-Type': 'application/json', 'Authorization': 'Bearer x', 'User-Agent': 'Mozilla/5.0 (imc-banco)'},   # la chiave la mette il proxy
        data=json.dumps({'model': modello, 'messages': [{'role': 'user', 'content': p}], 'temperature': 0, **extra}).encode())   # senza response_format: EMENDAMENTI.md
    for t in range(n):
        try:
            with urllib.request.urlopen(q, timeout=180) as r: j = json.load(r); return j['choices'][0]['message']['content'], j.get('usage') or {}
        except urllib.error.HTTPError as e:
            c = e.read().decode('utf8', 'replace')
            if 'tokens per day' in c or e.code not in (429, 500, 502, 503): sys.exit('%s: %s %s' % (modello, e.code, c[:300]))
            time.sleep(15 * (t + 1))
    sys.exit(modello + ': troppi tentativi, ultimo ' + c[:300])
GIUDICI = (('gpt-oss-120b-low', 'openai/gpt-oss-120b', {'reasoning_effort': 'low'}), ('qwen3.8-27b', 'qwen/qwen3.8-27b', {}))   # EMENDAMENTI.md, 2
CAMPI = ('par', 'no', 'contro', 'dom', 'ok', 'eco')
def valido(j): return isinstance(j, dict) and j.get('meglio') in ('A', 'B', 'pari') and all(isinstance(j.get(s), dict) and all(type(j[s].get(k)) is int and j[s][k] >= 0 for k in CAMPI) and j[s]['no'] <= j[s]['par'] and j[s]['ok'] <= j[s]['dom'] for s in 'AB')
def giudica(d, solo=None):
    ist = open(os.path.join(QUI, 'PROTOCOLLO.md'), encoding='utf8').read().split('## Prompt del giudice\n')[1].strip().lstrip('> '); f = os.path.join(d, 'giudizi.jsonl'); cp = carica(d, 'coppie.json', [])
    fatti = [json.loads(x) for x in open(f, encoding='utf8')] if os.path.exists(f) else []
    for nome, mod, extra in GIUDICI:
        if solo and nome != solo: continue
        for c in cp:
            if any(x['giudice'] == nome and x['coppia'] == c['coppia'] for x in fatti): continue
            p = ist + '\n\nCONCETTO: ' + c['concetto'] + '\n\nPAGINE\n' + c['pagine'] + ''.join('\n\nVERSIONE %s\n%s\n\nDOMANDE DI %s\n%s' % (s, c[s]['spiegazione'], s, json.dumps(c[s]['domande'], ensure_ascii=False)) for s in 'AB')
            for giro_ in range(3):   # un giudizio illeggibile o impossibile si richiede, al massimo 3 volte; tutti restano nel file
                t, u = groq(mod, p, **extra); m = re.search(r'\{.*\}', t or '', re.S)
                try: j = json.loads(m.group(0))
                except Exception: j = None
                if valido(j): break
                open(os.path.join(d, 'scartati.jsonl'), 'a', encoding='utf8').write(json.dumps(dict(giudice=nome, coppia=c['coppia'], testo=t, uso=u), ensure_ascii=False) + '\n')
            else:   # EMENDAMENTI.md, 2: la coppia è «mancante» e si va avanti
                x = dict(giudice=nome, coppia=c['coppia'], mancante=True, uso=[0, 0]); fatti.append(x); open(f, 'a', encoding='utf8').write(json.dumps(x) + '\n'); print(nome, c['coppia'], 'MANCANTE'); continue
            x = {**{k: j[k] for k in ('A', 'B', 'meglio')}, 'giudice': nome, 'coppia': c['coppia'], 'uso': [u.get('prompt_tokens'), u.get('completion_tokens')]}; fatti.append(x); open(f, 'a', encoding='utf8').write(json.dumps(x, ensure_ascii=False) + '\n')
        g = [x for x in fatti if x['giudice'] == nome]; scrivi(d, 'giudizi-%s.json' % nome, g); print(nome, len(g), 'giudizi, token', sum(x['uso'][0] or 0 for x in g), sum(x['uso'][1] or 0 for x in g))
def dividi(t): m = re.split(r'\n\s*===+\s*\n?', t, maxsplit=1); return m[0].strip(), m[1] if len(m) > 1 else ''
def tutte(d):
    R = carica(d, 'risposte.json', {}); out = []
    for x in percorri(d):
        a, b, c, _ = chiavi(x)
        if not all(k in R for k in (a, b, c)): sys.exit('mancano risposte: lancia «giro»')
        t, j = dividi(R[c]); out.append(dict(x=x, due=(R[a].strip(), R[b]), una=(t, j)))
    if len(out) != 24: sys.exit('schermate %d, non 24' % len(out))
    return out
def leggi_app(v):
    """Quello che ne farebbe l'app: domande valide, paragrafi senza pagina, esito di Locale.fedele, giuste riconoscibili dalla lunghezza."""
    from playwright.sync_api import sync_playwright
    from comune import servi
    srv, base = servi(os.path.join(RAD, 'dist-artefatto'))
    with sync_playwright() as p:
        b = p.chromium.launch(); g = b.new_context(service_workers='block').new_page(); g.goto(base + 'index.html'); g.wait_for_selector('.tabbar')
        o = g.evaluate("""async v => { await caricaFontiStudio(); await caricaMotoreStudio(); await caricaChunk('lezione.js', () => typeof Lezione !== 'undefined'); await caricaChunk('testo-wind.js', () => typeof TestoWind !== 'undefined');
          return v.map(([t, j, pag]) => { let ds = []; try { ds = DomandeLezione.da(JsonAI.leggi(j)); } catch (_) {} const mc = ds.filter(d => d.opts);
            return { ds, mc: mc.length, perche: ds.some(d => d.perche), lunghe: mc.length ? Locale.lungheDaRiparare(mc.map(d => ({ ...d, opts: [...d.opts] }))).da.length : 0, fedele: Locale.fedele(t, pag.map(p => p.testo).join('\\n'), pag), cit: Lezione.citazioni(t, pag.map(p => p.s)) }; }); }""", v)
        b.close()
    srv.shutdown(); return o
def coppie(d):
    r = random.Random(2312); cp, seg = [], {}; tt = tutte(d); D = {L['id']: L for L in carica(d, 'dati.json', [])}
    pag = lambda x: re.split(r'\n\n(?:GIÀ RACCONTATO|PASSAGGI GIÀ)', x['spiega']['m'][x['spiega']['m'].index('\n\n[p. '):])[0].strip()
    app = leggi_app([[*z[b], []] for z in tt for b in ('due', 'una')])
    def lato(z, b, a): return dict(spiegazione=z[b][0], domande=[{k: q[k] for k in ('q', 'opts', 'giusta', 'spieg', 'perche') if q.get(k)} for q in a['ds']])
    # lati bilanciati: 3 e 3 per libro, a caso (un giudice che preferisce sempre un lato non sposta il conto)
    lati = [x for _ in range(4) for x in r.sample([True] * 3 + [False] * 3, 6)]
    for n, z in enumerate(tt):
        due, una = lato(z, 'due', app[2 * n]), lato(z, 'una', app[2 * n + 1]); s = lati[n]; i = 'c%02d' % r.randrange(100)
        while i in seg: i = 'c%02d' % r.randrange(100)
        seg[i] = dict(A='una' if s else 'due', B='due' if s else 'una', schermata=z['x']['id'] + '-' + str(z['x']['i']), lingua=z['x']['lingua']); cp.append(dict(coppia=i, concetto=z['x']['concetto'], pagine=pag(z['x']), A=una if s else due, B=due if s else una))
    r.shuffle(cp); scrivi(d, 'coppie.json', cp); scrivi(d, 'segreta.json', seg); print(len(cp), 'coppie,', sum(v['A'] == 'una' for v in seg.values()), 'con «una» a sinistra'); return cp
def wilson(k, n, w=1.96):
    if not n: return 0, 1
    p = k / n; c = 1 + w * w / n; m = (p + w * w / (2 * n)) / c; h = w * math.sqrt(p * (1 - p) / n + w * w / (4 * n * n)) / c; return max(0, m - h), min(1, m + h)
def sensibile(d, n):
    """Quante delle 4 coppie di controllo il giudice ha riconosciuto: il contatore dell'errore messo è più alto sul lato con l'errore."""
    k = os.path.join(d, 'controllo'); seg = carica(k, 'segreta.json', {}); conta = lambda x, s, c: x[s]['dom'] - x[s]['ok'] if c == 'ok' else x[s][c]
    return sum(not x.get('mancante') and conta(x, seg[x['coppia']][0], seg[x['coppia']][1]) > conta(x, 'B' if seg[x['coppia']][0] == 'A' else 'A', seg[x['coppia']][1]) for x in carica(k, n, []))
def misura(d):
    tt = tutte(d); D = {L['id']: L for L in carica(d, 'dati.json', [])}; pg = lambda z: [dict(n=k + 1, s=str(D[z['x']['id']]['stampDa'] + k), testo=t) for k, t in enumerate(D[z['x']['id']]['pagine'])]
    app = leggi_app([[*z[b], pg(z)] for z in tt for b in ('due', 'una')]); esiti = []
    def riga(ok, m): esiti.append(ok); print(('  passa      ' if ok else '  NON PASSA  ') + m)
    due, una = app[::2], app[1::2]; buone = lambda a: sum(x['mc'] >= 2 and x['perche'] for x in a); ko = 24 - buone(una); lo, hi = wilson(ko, 24)
    SP, DO = [st.mean(len(z['x'][k]['m']) for z in tt) for k in ('spiega', 'domande')]; U = st.mean(len(chiavi(z['x'])[3]) for z in tt); us, ud, uu = st.mean(len(z['due'][0]) for z in tt), st.mean(len(z['due'][1]) for z in tt), st.mean(len(z['una'][0]) + len(z['una'][1]) for z in tt)
    oggi, dom = SP + DO + 5 * (us + ud), DO + 5 * ud; netto = lambda f: 1 - (U + 5 * uu + f * dom) / oggi; kd = (24 - buone(due)) / 24
    print('domande illeggibili o incomplete: oggi %d su 24, una chiamata %d su 24 (IC95%% %.0f–%.0f%%)' % (24 - buone(due), ko, 100 * lo, 100 * hi)); print('risparmio lordo %.0f%%, netto delle seconde richieste %.0f%% (nel caso peggiore dell’IC %.0f%%)' % (100 * netto(0), 100 * netto(ko / 24), 100 * netto(hi)))
    riga(ko <= 2, 'S1 domande da richiedere: al massimo 2 su 24'); riga(netto(ko / 24) >= .10, 'S2 risparmio netto almeno 10%')
    inizio = sum(bool(z['una'][0]) and not z['una'][0].lstrip().startswith(('{', '```', '===')) for z in tt); sep = sum(bool(z['una'][1]) for z in tt); riga(inizio == 24 and sep >= 22, 'S3 la risposta comincia dalla spiegazione (%d su 24) e ha il separatore (%d su 24, almeno 22)' % (inizio, sep))
    print('attesa: fino a === %.0f caratteri, oggi %.0f; tutta la risposta %.0f (+%.0f%%): il testo va chiuso a ===, non alla fine' % (st.mean(len(z['una'][0]) for z in tt), us, uu, 100 * (uu / us - 1)))
    m = st.median(len(z['una'][0]) / max(1, len(z['due'][0])) for z in tt); riga(.85 <= m <= 1.15, 'S4 lunghezza della spiegazione: mediana %.2f di quella di oggi (0,85–1,15)' % m)
    f = [sum(bool(x['fedele']) for x in a) for a in (due, una)]; riga(f[1] <= f[0] + 2, 'S5 spiegazioni che l’app farebbe riscrivere: %d contro %d (al massimo 2 in più)' % (f[1], f[0])); print('giuste riconoscibili dalla lunghezza: %d contro %d' % tuple(sum(x['lunghe'] for x in a) for a in (una, due)))
    nm = []; seg = carica(d, 'segreta.json', {}); gg = [(n, carica(d, n, [])) for n in sorted(os.listdir(d)) if n.startswith('giudizi-')]
    for n, l in gg:
        if sorted(x['coppia'] for x in l) != sorted(seg): sys.exit(n + ': coppie mancanti o doppie')
        via = [x['coppia'] for x in l if x.get('mancante')]; l = [x for x in l if not x.get('mancante')]; vede = sensibile(d, n); print(n, 'coppie mancanti:', via or 'nessuna', '- errori di controllo trovati: %d su 4' % vede); prima = len(esiti)
        T = {b: dict(par=0, no=0, contro=0, dom=0, ok=0, eco=0) for b in ('due', 'una')}; pref = dict(due=0, una=0, pari=0)
        for x in l:
            for s in 'AB':
                b = seg[x['coppia']][s]
                for k in T[b]: T[b][k] += int(x[s][k])
            pref['pari' if x['meglio'] == 'pari' else seg[x['coppia']][x['meglio']]] += 1
        q = {b: (100 * v['no'] / max(1, v['par']), 100 * v['ok'] / max(1, v['dom'])) for b, v in T.items()}; print(n, 'paragrafi non sostenuti: una %.1f%%, due %.1f%%; domande valide: una %.0f%%, due %.0f%%; preferenze %s; domande che ripetono una frase: una %d, due %d' % (q['una'][0], q['due'][0], q['una'][1], q['due'][1], pref, T['una']['eco'], T['due']['eco']))
        riga(q['una'][0] <= q['due'][0] + 3 and T['una']['contro'] <= T['due']['contro'] + 1, 'S6 fedeltà: al massimo 3 punti in più di paragrafi non sostenuti e 1 contraddizione in più'); riga(q['una'][1] >= q['due'][1] - 5, 'S7 domande valide: al massimo 5 punti in meno'); riga(pref['due'] + len(via) < 17, 'S8 «due» preferita in meno di 17 coppie su 24 (una coppia mancante conta contro)')
        if vede < 3 or len(via) > 2: nm.append(n); print('  NON MISURATE per questo giudice: ' + ('S6 e S7' if len(via) <= 2 else 'S6, S7 e S8')); esiti[prima:] = esiti[prima + 2:] if len(via) <= 2 else []
    if len(gg) < 2: print('  MANCANO I GIUDICI: %d su 2' % len(gg)); return False
    r = 'NON SUPERATA' if not all(esiti) else 'NON CONCLUSA' if nm else 'SUPERATA'; print('ESITO:', r); return r == 'SUPERATA'
def stima(d):
    x = percorri(d, True); assert len(x) == 24, len(x); sp = sum(len(z['spiega']['m']) for z in x); do = sum(len(z['domande']['m']) for z in x); un = sum(len(chiavi(z)[3]) for z in x); pag = sum(len(z['domande']['m']) - z['domande']['m'].index('\n\n[p. ') for z in x)
    us, ud = 24 * 2230, 24 * 1572; gi, go = 2 * (pag + 2 * (us + ud) + 24 * 200), 2 * 24 * 600
    for n, e, u, k in (('due: spiegazioni', sp, us, 24), ('due: domande', do, ud, 24), ('una', un, us + ud, 24), ('giudici (2 × 24)', gi, go, 48)): print('%-20s %3d risposte, entrata %7d caratteri, uscita %6d' % (n, k, e, u))
    E, U = sp + do + un + gi, us + ud + us + ud + go; print('totale 120 risposte: entrata %d caratteri = %d–%d mila token; uscita %d = %d–%d mila token' % (E, E / 4000, E / 3000, U, U / 4000, U / 3000))
    print('una contro due, solo entrata: %d contro %d caratteri (%.0f%%); costo con uscita × 5: %.0f%%' % (un, sp + do, 100 * (un / (sp + do) - 1), 100 * ((un + 5 * (us + ud)) / (sp + do + 5 * (us + ud)) - 1)))
if __name__ == '__main__':
    # 01/01/2027: nessuna delle quattro fonti è ammessa. I passi che scrivono o mandano un prompt si fermano; scaricare e misurare a 0 token no
    if sys.argv[1] in ('giro', 'prossimo', 'coppie', 'giudica'): controlla(FONTI, carica(sys.argv[2], 'dati.json', []))
    r = {'fonti': fonti, 'giro': giro, 'coppie': coppie, 'misura': misura, 'stima': stima, 'prossimo': prossimo, 'giudica': giudica}[sys.argv[1]](*sys.argv[2:4]); sys.exit(1 if r is False else 0)
