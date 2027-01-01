"""Banco del carattere di Wind nella lezione (P, 20/12/2026), ripetibile. STRUMENTO di misura, non test della suite.
Misura, per i 5 caratteri (Amichevole, Diretto, Coach, Professore, Ironico) su 4 fonti aperte di 4 materie in IT ed EN:
- fedeltà a 0 token: Numeri.fedele sul testo con carattere (quante spiegazioni l'app riscriverebbe senza carattere);
- due giudici ciechi di famiglie diverse da Claude (Groq gpt-oss-120b, Groq qwen3.8-27b): affermazioni non sostenute dalle pagine,
  analogie/battute fuori dai «Paragone:», svago (battute, aneddoti, rassicurazioni: dal 21/12 0 atteso nella lezione), carattere riconosciuto alla cieca tra 5 (caso = 20%), intensità 1-5; IC95% di Wilson.

Fonti (mai nel repo, scaricate in --dir, predefinita ~/.cache/imc-corpus/carattere):
- IT Microbiologia: «Manuale di batteriologia clinica» (Firenze UP 2005, OAPEN, Internet Archive oapen-20.500.12657-54760);
- IT Economia pubblica: «La spesa pubblica nel XX secolo» (Firenze UP 2007, OAPEN, Internet Archive oapen-20.500.12657-54818);
- EN Economics: OpenStax Principles of Economics 3e, 19.1; EN Psychology: OpenStax Psychology 2e, 3.2.
Wikimedia rifiuta le richieste da questa rete (429); per altre fonti, cambiare FONTI.

Uso, in tre passi (le spiegazioni le scrive Claude fuori dall'app: l'app non ha una chiave Claude, e i fornitori gratuiti non sono Claude):
  1. python3 test/corpus/banco_carattere.py prepara         → scarica, divide in pagine, registra i prompt di «Spiega» per carattere
                                                              in <dir>/p-<carattere>.json (8 per carattere)
  2. un subagente per carattere risponde ai suoi 8 prompt alla lettera e salva <dir>/r-<carattere>.json = {prompt: risposta}
     (prompt d'esempio per il subagente: test/corpus/README.md)
  3. python3 test/corpus/banco_carattere.py misura          → fedeltà a 0 token, giudici, riepilogo in <dir>/riepilogo.json
Costi misurati di un giro completo: test/corpus/README.md. Richiede la build artefatto (node build.mjs && node build-artefatto.mjs).
"""
import argparse, gzip, html, json, math, os, random, re, subprocess, sys, time, urllib.error, urllib.request, collections
QUI = os.path.dirname(os.path.abspath(__file__)); RAD = os.path.abspath(os.path.join(QUI, '..', '..'))
sys.path.insert(0, QUI)
from divieto import controlla   # 01/01/2027: nessuna delle fonti qui sotto è ammessa, il banco si ferma finché FONTI non ne ha altre
CAR = ['amichevole', 'diretto', 'coach', 'professore', 'ironico']
UA = {'User-Agent': 'imc-banco/1.0'}
FONTI = [  # id, lingua, materia, nome, pagina stampata della prima, come prenderla, dove tagliare, concetti (titolo, pagine relative)
    {'id': 'batt', 'lingua': 'it', 'materia': 'Microbiologia', 'nome': 'Manuale di batteriologia clinica', 'stampDa': 21,
     'url': 'https://archive.org/download/oapen-20.500.12657-54760/8884533082_djvu.txt', 'da': 'La colorazione di Gram Come già accennato',
     'concetti': [('La colorazione di Gram: pregi e limiti', [0]), ('Metodi colturali e rapidi', [0, 1])]},
    {'id': 'spesa', 'lingua': 'it', 'materia': 'Economia pubblica', 'nome': 'La spesa pubblica nel XX secolo', 'stampDa': 12,
     'url': 'https://archive.org/download/oapen-20.500.12657-54818/9788884535542_djvu.txt', 'da': 'Per gli economisti classici il ruolo dello Stato',
     'concetti': [('Il ruolo dello Stato per gli economisti classici', [0]), ('La crescita della spesa pubblica dal 1870', [1])]},
    {'id': 'gdp', 'lingua': 'en', 'materia': 'Economics', 'nome': 'Principles of Economics', 'stampDa': 441,
     'url': 'https://openstax.org/books/principles-economics-3e/pages/19-1-measuring-the-size-of-the-economy-gross-domestic-product',
     'da': 'Macroeconomics is an empirical subject', 'concetti': [('Measuring GDP', [0]), ('Components of GDP on the demand side', [0, 1])]},
    {'id': 'neuro', 'lingua': 'en', 'materia': 'Psychology', 'nome': 'Psychology 2e', 'stampDa': 77,
     'url': 'https://openstax.org/books/psychology-2e/pages/3-2-cells-of-the-nervous-system', 'da': 'Between signals, the neuron membrane',
     'concetti': [('Resting potential', [0]), ('Action potential', [1])]},
]
DESCR = {  # profili senza nome per i giudici: lettere A-E in ordine mescolato per spiegazione. 21/12 proposta 2: i profili della LEZIONE
    # (lessico, ritmo, analogie che spiegano il meccanismo; battute e rassicurazioni restano in chat), come carattereWind('lezione')
    # 22/12 notte: la cosa che ognuno nota per prima (schede di D)
    'amichevole': 'nota il punto in cui ci si confonde: lo nomina, dice perché inganna, fa la domanda dello studente e risponde; dà del tu, frasi medie legate',
    'diretto': 'nota il criterio per decidere: risposta nella prima frase, ordine dei controlli, casi in fila; frasi di 4-9 parole, quasi nessun aggettivo',
    'coach': 'nota la prossima azione: imperativi concreti, un\'azione per frase, dice che cosa si è ottenuto, cambia una cosa sola, chiude con una prova da rifare',
    'professore': 'nota il confine tra due concetti: definizione, meccanismo, conseguenza; forme impersonali, connettivi logici, termini esatti ripetuti uguali',
    'ironico': 'nota lo scarto tra ciò che sembra e ciò che è: verbo umano a oggetti e regole, attenua, frase corta dopo la lunga, poi la regola detta seria',
}
GIUDICI = (('groq-gpt-oss-120b', 'openai/gpt-oss-120b'), ('groq-qwen3.8-27b', 'qwen/qwen3.8-27b'))


def testo_di(f, cache):
    p = os.path.join(cache, f['id'] + '.txt')
    if not os.path.exists(p):
        req = urllib.request.Request(f['url'], headers={'User-Agent': 'Mozilla/5.0 (imc-banco)'})
        with urllib.request.urlopen(req, timeout=60) as r: t = r.read().decode('utf-8', 'replace')
        if '<html' in t[:2000].lower():   # OpenStax: il testo del capitolo da <main>
            m = re.search(r'<main.*?</main>', t, re.S); t = m.group(0) if m else t
            t = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', t, flags=re.S); t = re.sub(r'<br\s*/?>|</p>|</li>|</h\d>|</td>|</th>', '\n', t)
            t = html.unescape(re.sub(r'<[^>]+>', '', t))
        open(p, 'w', encoding='utf-8').write(t)
    return open(p, encoding='utf-8').read()


def pagine(t, da, n=2, L=1900):
    t = re.sub(r'\s+', ' ', re.sub(r'-\n(?=\w)', '', t)).strip(); da = re.sub(r'\s+', ' ', da).strip(); i = t.find(da)
    if i < 0: sys.exit('fonte cambiata: non trovo «%s»' % da)
    t = t[i:]; out, i = [], 0
    for _ in range(n):
        j = min(len(t), i + L); k = t.rfind('. ', i + int(L * .7), j); j = k + 1 if k > 0 else j
        out.append(t[i:j].strip()); i = j
    return out


def banco(cartella, giro, car):
    """Un giro di test/corpus/banco_lezione.py (build artefatto, visore finto che ripete le risposte registrate)."""
    r = subprocess.run([sys.executable, os.path.join(QUI, 'banco_lezione.py'), '--dati', os.path.join(cartella, 'dati.json'),
                        '--risposte', os.path.join(cartella, 'risposte.json'), '--prompt', os.path.join(cartella, '%s-%s.json' % (giro, car)),
                        '--uscita', os.path.join(cartella, 'u%s-%s.json' % (giro, car)), '--carattere', car], capture_output=True, text=True, timeout=900)
    if r.returncode: sys.exit('banco_lezione: ' + r.stderr[-500:])
    return json.load(open(os.path.join(cartella, '%s-%s.json' % (giro, car))))


def prepara(cartella):
    controlla(FONTI)
    dati = [{k: f[k] for k in ('id', 'lingua', 'materia', 'nome', 'stampDa')} | {'fonte': f['url'], 'pagine': pagine(testo_di(f, cartella), f['da'])} for f in FONTI]
    json.dump(dati, open(os.path.join(cartella, 'dati.json'), 'w'), ensure_ascii=False, indent=1)
    risp = {}
    json.dump(risp, open(os.path.join(cartella, 'risposte.json'), 'w'))
    for p in banco(cartella, 'd', 'ironico'):   # 1° giro: i prompt di «Dividi», con la divisione fissa di FONTI
        f = next(f for f in FONTI if '[p. %d]' % f['stampDa'] in p)
        risp[p] = json.dumps({'concetti': [{'titolo': t, 'pagine': ['[p. %d]' % (f['stampDa'] + k) for k in pg]} for t, pg in f['concetti']]}, ensure_ascii=False)
    json.dump(risp, open(os.path.join(cartella, 'risposte.json'), 'w'), ensure_ascii=False)
    for c in CAR:
        n = len(banco(cartella, 'p', c))
        print('%s: %d prompt di «Spiega» in %s' % (c, n, os.path.join(cartella, 'p-%s.json' % c)))
    print('Ora un subagente per carattere: risposte in <dir>/r-<carattere>.json (prompt d\'esempio in test/corpus/README.md).')


def fedelta(cartella, testi):
    """Numeri.fedele della build vera, nel browser, sul testo con carattere di ogni spiegazione."""
    sys.path.insert(0, os.path.join(QUI, '..'))
    from playwright.sync_api import sync_playwright
    from comune import servi
    srv, base = servi(os.path.join(RAD, 'dist'))
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(); pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
        out = [pg.evaluate("([t, s]) => Numeri.fedele(t, s)", x) for x in testi]
        b.close()
    srv.shutdown(); return out


def chiedi(modello, p, uso):
    body = {'model': modello, 'messages': [{'role': 'user', 'content': p}], 'temperature': 0, 'response_format': {'type': 'json_object'}}
    req = urllib.request.Request('https://api.groq.com/openai/v1/chat/completions', data=json.dumps(body).encode(),
                                 headers={'Content-Type': 'application/json', 'Authorization': 'Bearer x', **UA})   # il proxy mette la chiave
    for t in range(8):
        try:
            with urllib.request.urlopen(req, timeout=120) as r: j = json.load(r)
            u = j.get('usage') or {}; uso[0] += u.get('prompt_tokens', 0); uso[1] += u.get('completion_tokens', 0)
            return j['choices'][0]['message']['content']
        except urllib.error.HTTPError as e:
            corpo = e.read().decode('utf-8', 'replace')
            if 'tokens per day' in corpo: raise QuotaFinita(modello + ': quota giornaliera di Groq finita (' + re.sub(r'.*?(Limit \d+, Used \d+).*', r'\1', corpo, flags=re.S)[:60] + '), riprendi più tardi: misura riparte da dove si è fermata')
            if e.code in (429, 500, 502, 503): time.sleep(10 * (t + 1)); continue
            raise RuntimeError('%s %s' % (e.code, corpo[:200]))
    raise RuntimeError('troppi tentativi')


class QuotaFinita(Exception): pass


def giudizio(dati, it, ordine):
    pag = '\n\n'.join('[p. %d]\n%s' % (dati[it['fonte']]['stampDa'] + k, p) for k, p in enumerate(dati[it['fonte']]['pagine']))
    lett = '\n'.join('%s) %s' % ('ABCDE'[k], DESCR[c]) for k, c in enumerate(ordine))
    return ('Sei un docente universitario severo. Valuti una spiegazione scritta da un tutor a partire SOLO dalle pagine di un libro.\n'
            'Le frasi che iniziano con «Paragone:» o «Ti serve sapere (non dal libro):» sono dichiarate come non prese dal libro: non contarle come affermazioni non supportate.\n\n'
            'PAGINE DEL LIBRO:\n' + pag + '\n\nSPIEGAZIONE DEL TUTOR:\n' + it['testo'] + '\n\n'
            'Rispondi SOLO con JSON: {"non_supportate": <numero di affermazioni di fatto fuori dai «Paragone:» che le pagine NON sostengono o contraddicono>, '
            '"esempio": "<la prima di esse, o vuoto>", "paragoni_non_marcati": <numero di analogie, battute o esempi inventati che NON stanno in un «Paragone:»>, '
            '"svago": <numero di battute, aneddoti, rassicurazioni o incoraggiamenti («tranquillo», «ce la fai») che non spiegano il contenuto>, '
            '"carattere": "<lettera del profilo che descrive meglio il tono>", "intensita": <da 1 = tono neutro da manuale a 5 = personalità marcata in ogni paragrafo>}\n'
            'Profili:\n' + lett)


def wilson(k, n, z=1.96):
    if not n: return [0, 0, 0]
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(p, 3), round(max(0, c - h), 3), round(min(1, c + h), 3)]


def misura(cartella):
    controlla(json.load(open(os.path.join(cartella, 'dati.json'))))   # le pagine stanno già sul disco: conta la loro «fonte»
    dati = {d['id']: d for d in json.load(open(os.path.join(cartella, 'dati.json')))}
    chiave = {'[p. %d]' % (d['stampDa'] + k): d for d in dati.values() for k in range(len(d['pagine']))}
    items = []
    for c in CAR:
        pr = json.load(open(os.path.join(cartella, 'p-%s.json' % c))); r = json.load(open(os.path.join(cartella, 'r-%s.json' % c)))
        mancano = [p for p in pr if p not in r]
        if mancano: sys.exit('%s: %d prompt senza risposta in r-%s.json' % (c, len(mancano), c))
        for k, p in enumerate(pr):
            d = next(v for x, v in chiave.items() if x in p)
            items.append({'id': '%s-%s-%d' % (c, d['id'], k), 'carattere': c, 'fonte': d['id'], 'lingua': d['lingua'], 'testo': r[p]})
    for it, f in zip(items, fedelta(cartella, [[it['testo'], ' '.join(dati[it['fonte']]['pagine'])] for it in items])): it['fedele'] = f
    random.Random(20261220).shuffle(items)
    fuori = os.path.join(cartella, 'giudizi.jsonl'); fatti = set(); uso = {g: [0, 0] for g, _ in GIUDICI}
    if os.path.exists(fuori): fatti = {(x['id'], x['giudice']) for x in map(json.loads, open(fuori)) if 'errore' not in x}   # gli errori si rifanno
    with open(fuori, 'a') as f:
        for n, it in enumerate(items):
            ordine = CAR[:]; random.Random(it['id']).shuffle(ordine); p = giudizio(dati, it, ordine)
            for nome, modello in GIUDICI:
                if (it['id'], nome) in fatti: continue
                prima = uso[nome][:]
                try:
                    j = json.loads(re.search(r'\{.*\}', chiedi(modello, p, uso[nome]), re.S).group(0)); let = str(j.pop('carattere', '') or '').strip()[:1].upper()
                    j['carattere_indovinato'] = ordine['ABCDE'.index(let)] if let and let in 'ABCDE' else None
                    j['token'] = [uso[nome][0] - prima[0], uso[nome][1] - prima[1]]
                except QuotaFinita as e: sys.exit(str(e))
                except Exception as e: j = {'errore': str(e)[:200]}
                f.write(json.dumps({'id': it['id'], 'giudice': nome, 'carattere': it['carattere'], 'fonte': it['fonte'], 'lingua': it['lingua'], 'fedele': it['fedele'], **j}, ensure_ascii=False) + '\n'); f.flush()
            print(n + 1, '/', len(items), it['id'], flush=True)
    G = list({(g['id'], g['giudice']): g for g in map(json.loads, open(fuori)) if 'errore' not in g}.values())   # l'ultimo giudizio valido per coppia
    rie = {'spiegazioni': len(items), 'rifatte_senza_carattere': [[it['id'], it['fedele']] for it in items if it['fedele']], 'token_giudici_questo_giro': uso, 'giudici': {}}
    for nome, _ in GIUDICI:
        X = [g for g in G if g['giudice'] == nome]; n = len(X)
        rie['giudici'][nome] = {'n': n,
            'fedeli': wilson(sum(int(g.get('non_supportate') or 0) == 0 for g in X), n),
            'senza_paragoni_non_marcati': wilson(sum(int(g.get('paragoni_non_marcati') or 0) == 0 for g in X), n),
            'senza_svago': wilson(sum(int(g.get('svago') or 0) == 0 for g in X), n),   # 21/12 proposta 2: nessuna battuta né rassicurazione
            'carattere_riconosciuto': wilson(sum(g.get('carattere_indovinato') == g['carattere'] for g in X), n),
            'per_carattere': {c: {'riconosciuto': '%d/%d' % (sum(g.get('carattere_indovinato') == c for g in X if g['carattere'] == c), sum(g['carattere'] == c for g in X)),
                                  'intensita': round(sum(int(g.get('intensita') or 0) for g in X if g['carattere'] == c) / max(1, sum(g['carattere'] == c for g in X)), 1),
                                  'scambiato_con': dict(collections.Counter(g.get('carattere_indovinato') for g in X if g['carattere'] == c))} for c in CAR}}
    json.dump(rie, open(os.path.join(cartella, 'riepilogo.json'), 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(rie, ensure_ascii=False, indent=1))


a = argparse.ArgumentParser(); a.add_argument('passo', choices=['prepara', 'misura'])
a.add_argument('--dir', default=os.path.expanduser('~/.cache/imc-corpus/carattere'))
arg = a.parse_args(); os.makedirs(arg.dir, exist_ok=True)
(prepara if arg.passo == 'prepara' else misura)(arg.dir)
