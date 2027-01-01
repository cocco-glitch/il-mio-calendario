"""Leva 4 del laboratorio (13/12/2026): giudice Opus cieco sulle domande del cantiere fatte dalle frasi tradotte EN→IT in locale (OPUS-MT CT2).
Prima: leva4_cantiere.mjs estrai → leva4.py → leva4_cantiere.mjs misura (leva4-domande-it.jsonl). Scelta dell'utente: giudice nonostante R2 automatico
al 79% (audit 89–92%), voce 71 dell'handoff.

  prepara : 40 domande nuove (20 farmacologia, 20 fisica, fra le 100 pronte al filtro, seme fisso) + 12 CONTROLLI = domande del braccio L sui
            libri inglesi già giudicate (cantiere + traduzione e revisione AI, giudicate.jsonl), mescolate. Stesso formato per tutte: domanda, opzioni
            rimescolate, citazione = la frase INGLESE del libro (come farà l'app: citazioni nella lingua della fonte), estratto della fonte = ±700
            caratteri del testo dell'unità attorno alla citazione (le pagine intere costerebbero ~10× token). Chiave fuori dal lotto.
  calcola : unisce i verdetti alla chiave → precisione (IC95% di Wilson), italiano, gravità, livelli; accordo dei controlli con il giudizio di prima.

REGOLA DI DECISIONE fissata prima del giudizio (13/12, 17:50):
  riferimento storico = cantiere sui libri inglesi dopo traduzione e revisione AI (braccio L, giudicate.jsonl): 35/75 = 47% di verdetto 1;
  la traduzione locale REGGE (passa al piano di porting) se fra le 40 nuove verdetto 1 ≥ 37% (non inferiorità con margine 10 punti)
  e italiano = 1 in ≥ 80%. I controlli servono a tarare il giudice: se il loro accordo con il giudizio di prima è < 70%, il confronto con il 47%
  si legge con il tasso dei controlli di questo giro al posto di quello storico.
Limiti: 40 domande → IC95% largo (±15 punti); le nuove non sono passate dal revisore cieco L6 (nell'app ci passerebbero), i controlli sì;
l'estratto di ±700 caratteri può nascondere un'altra opzione vera altrove nell'unità (vale per tutte allo stesso modo).
Uso: python3 test/corpus/lab/leva4_giudice.py prepara | calcola    (uscite in test/artifacts/lab/leva4-giudice/, locali)
Esito 13/12: nuove 6/40 = 15% [7–29], italiano 40%; controlli 6/12 = 50%, accordo 10/12 → NON regge (scheda, seconda parte)."""
import json, os, re, sys, random, hashlib, math, collections
QUI = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(QUI, '..', '..', 'artifacts', 'lab'); G = os.path.join(A, 'leva4-giudice')
sys.path.insert(0, os.path.join(QUI, '..'))
from divieto import controlla
jl = lambda f: [json.loads(l) for l in open(f, encoding='utf-8') if l.strip()]
sp = lambda s: re.sub(r'\s+', ' ', s or '').strip()

def estratto(testo, frase, r=700):
    t, f = sp(testo), sp(frase); i = t.find(f[:80]) if f else -1
    if i < 0: return None
    a, b = max(0, i - r), min(len(t), i + len(f) + r)
    while a > 0 and t[a - 1] != ' ': a -= 1
    while b < len(t) and t[b] != ' ': b += 1
    return ('… ' if a else '') + t[a:b] + (' …' if b < len(t) else '')

def wilson(k, n, z=1.96):
    if not n: return (0, 0, 0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (100 * p, 100 * (c - m), 100 * (c + m))

def prepara():
    controlla([{'libro': l} for l in ('farmacologia', 'fisica')])   # il lotto, con gli estratti, lo legge un giudice
    rnd = random.Random(20261213); os.makedirs(G, exist_ok=True)
    unita = {u['id']: u for u in jl(os.path.join(A, 'leva4-unita.jsonl'))}
    testi = {}
    for r in jl(os.path.join(A, 'giudicate.jsonl')):
        if r['lingua'] == 'en': testi[(r['libro'], r['argomento'])] = r['testo']
    nuove = [d for d in jl(os.path.join(A, 'leva4-domande-it.jsonl')) if not d['problemi']]
    scelte = []
    for libro in ('farmacologia', 'fisica'):
        g = [d for d in nuove if d['libro'] == libro]; scelte += [('nuova', d) for d in rnd.sample(g, min(20, len(g)))]
    ctrl = [r for r in jl(os.path.join(A, 'giudicate.jsonl')) if r['braccio'] == 'L' and r['lingua'] == 'en']
    for libro in ('farmacologia', 'fisica'):
        g = [r for r in ctrl if r['libro'] == libro]; scelte += [('controllo', r) for r in rnd.sample(g, 6)]
    lotto, chiave = [], {}
    for orig, x in scelte:
        if orig == 'nuova':
            u = unita[x['u']]; d = x['domanda']; testo = testi[(u['libro'], u['argomento'])]; cit = [x['en']]
            fill = d['t'] == 'fill'; q = d['q']; ops = None if fill else d['o']; ind = None if fill else 0; ris = d.get('a') if fill else None
        else:
            testo = x['testo']; cit = [c['testo'] for c in (x['citazioni'] or [])]
            fill = x['tipo'] == 'completamento'; q = x['domanda']; ops = x['opzioni']; ind = x['indicata']; ris = x['risposte']
        if ops:
            o = list(range(len(ops))); rnd.shuffle(o); ind = o.index(ind); ops = [ops[k] for k in o]
        es = next((e for e in (estratto(testo, c) for c in cit) if e), None) or sp(testo)[:1500]
        h = 'q' + hashlib.sha1(f'{orig}|{q}|{x.get("id", "")}'.encode()).hexdigest()[:8]
        chiave[h] = {'origine': orig, 'libro': x['libro'], 'tipo_cantiere': x.get('tipo'), 'id_prima': x.get('id'), 'serie': x.get('serie'),
                     'giudizio_prima': x.get('giudizio'), 'stato_prima': x.get('stato')}
        item = {'id': h, 'tipo': 'completamento' if fill else 'scelta multipla', 'domanda': q, 'citazioni': [{'testo': c} for c in cit], 'estratto_fonte': es}
        if fill: item['risposte'] = ris
        else: item['opzioni'] = ops; item['indicata'] = ind
        lotto.append(item)
    rnd.shuffle(lotto)
    json.dump({'domande': lotto}, open(os.path.join(G, 'lotto.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(chiave, open(os.path.join(G, 'chiave.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(len(lotto), 'domande,', sum(len(json.dumps(d, ensure_ascii=False)) for d in lotto), 'caratteri;', collections.Counter(v['origine'] + ' ' + v['libro'] for v in chiave.values()))

def calcola():
    ch = json.load(open(os.path.join(G, 'chiave.json'), encoding='utf-8')); V = {v['id']: v for v in jl(os.path.join(G, 'esito-opus.jsonl'))}
    assert set(V) == set(ch), f'verdetti mancanti o in più: {len(set(ch) - set(V))} / {len(set(V) - set(ch))}'
    def riga(nome, ids):
        n = len(ids); k = sum(V[i]['verdetto'] == 1 for i in ids); p, lo, hi = wilson(k, n); it = sum(V[i]['italiano'] == 1 for i in ids)
        grav = collections.Counter(V[i].get('gravita') for i in ids if V[i]['verdetto'] != 1); liv = collections.Counter(V[i].get('livello') for i in ids)
        print(f'{nome:<26} n={n:>2} verdetto 1: {k:>2} = {p:4.0f}% [{lo:.0f}–{hi:.0f}] · italiano {it}/{n} · gravità {dict(grav)} · livelli {dict(liv)}')
        return p, it / max(1, n)
    print('Precisione (giudice Opus cieco, IC95% di Wilson)')
    nu = [i for i, v in ch.items() if v['origine'] == 'nuova']; co = [i for i, v in ch.items() if v['origine'] == 'controllo']
    pn, itn = riga('nuove (traduzione locale)', nu)
    for libro in ('farmacologia', 'fisica'): riga('  ' + libro, [i for i in nu if ch[i]['libro'] == libro])
    pc, _ = riga('controlli (L, AI)', co)
    acc = sum(V[i]['verdetto'] == ch[i]['giudizio_prima']['verdetto'] for i in co)
    print(f'Accordo dei controlli con il giudizio di prima: {acc}/{len(co)}; braccio L storico sui libri inglesi 35/75 = 47%')
    rif = 47 if acc / len(co) >= .7 else pc
    print(f'Regola: nuove ≥ {rif - 10:.0f}% e italiano ≥ 80% → {"REGGE" if pn >= rif - 10 and itn >= .8 else "NON regge"} (nuove {pn:.0f}%, italiano {100 * itn:.0f}%)')
    print('\nNote delle nuove bocciate:')
    for i in nu:
        if V[i]['verdetto'] != 1: print(f'  [{ch[i]["libro"][:4]} {ch[i]["tipo_cantiere"]} {V[i].get("gravita")}] {V[i].get("nota")}')

if __name__ == '__main__': {'prepara': prepara, 'calcola': calcola}[sys.argv[1]]()
