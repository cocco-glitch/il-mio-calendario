"""Leva 4 del laboratorio a 0 token (13/12/2026): traduzione EN→IT locale per il cantiere sui libri inglesi. Solo laboratorio, nessuna dipendenza nell'app.
Scheda: docs/scouting/2026-12-13-laboratorio-0token.md (leva 4, piano punto 4). Modelli e dizionario: leva4_prepara.py (fonti, licenze, impronte).

Passi: node test/corpus/lab/leva4_cantiere.mjs estrai → questo script → node test/corpus/lab/leva4_cantiere.mjs misura.
  1. Traduce EN→IT tutte le frasi delle 18 unità inglesi del banco (OPUS-MT en-it, CTranslate2 int8, CPU, beam 4).
  2. Sulle 200 frasi del campione (leva4-campione.jsonl) ritraduce IT→EN (OPUS-MT it-en) e misura:
     M1 ritorno: chrF2 (n-grammi di caratteri 1–6, β = 2, senza spazi, come sacrebleu) fra la frase inglese e la sua ritraduzione;
     M2 termine chiave (termine definito o risposta della domanda del cantiere) conservato nella frase italiana: una traduzione WikDict del termine,
        oppure lo stesso termine adattato (affini per trigrammi dopo le regole di grafia IT/EN: «Omeprazole» ~ «omeprazolo»), oppure il numero con la
        sua unità; a parte, il termine ritrovato nella ritraduzione.
Soglie fissate PRIMA di vedere le traduzioni (13/12, 16:40): il ritorno «regge» se
  R1 chrF2 mediano ≥ 60 sulle 200 frasi;
  R2 termine chiave conservato in italiano in ≥ 80% delle frasi che ne hanno uno;
  R3 (leva4_cantiere.mjs misura) il cantiere sulle frasi tradotte fa ≥ 50% delle domande che fa sull'inglese, e ≥ 70% di esse non ha «parole inglesi».
Solo se reggono tutte e tre: giudice Opus cieco su un campione (~50k token). Limite noto: il ritorno misura la coerenza fra due modelli, non la
fedeltà (un errore che si annulla nel ritorno non si vede, e la parafrasi corretta abbassa il punteggio): è un cancello, non la misura finale.
Uso: test/artifacts/lab/.venv/bin/python3 -I test/corpus/lab/leva4.py   (uscite locali in test/artifacts/lab/: leva4-tradotte.jsonl, leva4-ritorno.jsonl)"""
import os, sys, json, re, time, sqlite3, statistics, unicodedata, functools, collections
import ctranslate2, sentencepiece as spm

QUI = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(QUI, '..', '..', 'artifacts', 'lab'); S = os.path.join(A, 'scaricati')
FILI = int(os.environ.get('LEVA4_FILI', os.cpu_count() or 4))

class Traduttore:
    def __init__(s, coppia):
        d = os.path.join(S, 'opus-' + coppia)
        s.m = ctranslate2.Translator(os.path.join(d, 'ct2-int8'), device='cpu', compute_type='int8', intra_threads=FILI)
        s.src = spm.SentencePieceProcessor(model_file=os.path.join(d, 'orig', 'source.spm'))
        s.tgt = spm.SentencePieceProcessor(model_file=os.path.join(d, 'orig', 'target.spm'))
    def __call__(s, frasi, beam=4):
        idx = [i for i, f in enumerate(frasi) if f and f.strip()]; out = [''] * len(frasi)
        tok = [s.src.encode(frasi[i], out_type=str)[:500] + ['</s>'] for i in idx]
        for i, r in zip(idx, s.m.translate_batch(tok, beam_size=beam, max_batch_size=32, batch_type='examples', max_decoding_length=400)):
            out[i] = s.tgt.decode([t for t in r.hypotheses[0] if t != '</s>'])
        return out

def chrf(ipotesi, riferimento, n=6, beta=2):
    """chrF di Popović (2015), una frase: media sugli ordini 1..n della F_β di precisione e richiamo degli n-grammi di caratteri (spazi tolti)."""
    h, r = re.sub(r'\s+', '', ipotesi), re.sub(r'\s+', '', riferimento); P = R = 0; k = 0
    for o in range(1, n + 1):
        H = collections.Counter(h[i:i + o] for i in range(len(h) - o + 1)); G = collections.Counter(r[i:i + o] for i in range(len(r) - o + 1))
        if not H or not G: continue
        m = sum((H & G).values()); P += m / sum(H.values()); R += m / sum(G.values()); k += 1
    if not k: return 0.0
    P, R = P / k, R / k
    return 100 * (1 + beta ** 2) * P * R / (beta ** 2 * P + R) if P + R else 0.0

def n(s): return ''.join(c for c in unicodedata.normalize('NFD', str(s).lower()) if unicodedata.category(c) != 'Mn')
@functools.lru_cache(maxsize=None)
def grafia(w):   # stesse regole di grafia IT/EN di leva1b.py: «bisacodyl» ~ «bisacodile», «phosphate» ~ «fosfato»
    w = w.replace('ph', 'f').replace('th', 't').replace('y', 'i').replace('k', 'c').replace('ch', 'c').replace('zz', 'z').replace('ss', 's').replace('tt', 't')
    return re.sub(r'(?<=[a-z]{4})(e|o|a|i|es|s)$', '', w)
def tri(w): w = '_' + w + '_'; return {w[i:i + 3] for i in range(len(w) - 2)}
def affine(a, b): A_, B = tri(a), tri(b); return len(A_ & B) / len(A_ | B) if A_ | B else 0
def parole(s): return [grafia(w) for w in re.findall(r'[a-z]+', n(s)) if len(w) >= 3]

class Dizionario:
    def __init__(s):
        s.c = sqlite3.connect('file:' + os.path.join(S, 'wikdict', 'en-it.sqlite3') + '?mode=ro', uri=True)
    def traduzioni(s, termine):
        t = termine.strip(); out = []
        for forma in dict.fromkeys([t, t.lower(), re.sub(r's$', '', t.lower())]):
            for (tl,) in s.c.execute('select trans_list from simple_translation where written_rep = ?', (forma,)): out += [x.strip() for x in tl.split('|') if x.strip()]
        return out

NUM = re.compile(r'\d+(?:[.,]\d+)?')
def conservato(chiave, it, diz):
    """Il termine chiave c'è nella frase italiana? → (sì/no, come)."""
    if NUM.search(chiave):   # numero con unità: il valore (virgola o punto) deve restare
        v = NUM.search(chiave).group(0); return (v in it or v.replace('.', ',') in it or v.replace(',', '.') in it), 'numero'
    ni = ' ' + re.sub(r'[^a-z0-9]+', ' ', n(it)) + ' '
    for tr in diz.traduzioni(chiave):
        if ' ' + re.sub(r'[^a-z0-9]+', ' ', n(tr)).strip() + ' ' in ni: return True, 'wikdict'
        T = parole(tr)
        if T and all(max((affine(a, b) for b in parole(it)), default=0) >= .6 for a in T): return True, 'wikdict-forma'
    K = parole(chiave)
    if K and all(max((affine(a, b) for b in parole(it)), default=0) >= .5 for a in K): return True, 'affine'
    return False, 'perso'

def main():
    unita = [json.loads(l) for l in open(os.path.join(A, 'leva4-unita.jsonl'), encoding='utf-8')]
    camp = [json.loads(l) for l in open(os.path.join(A, 'leva4-campione.jsonl'), encoding='utf-8')]
    en_it = Traduttore('en-it'); t0 = time.time(); tutte = 0
    trad = {}
    for u in unita:
        trad[u['id']] = en_it(u['frasi']); tutte += sum(1 for f in u['frasi'] if f)
    dt = time.time() - t0
    with open(os.path.join(A, 'leva4-tradotte.jsonl'), 'w', encoding='utf-8') as w:
        for u in unita: w.write(json.dumps({'u': u['id'], 'frasi': trad[u['id']]}, ensure_ascii=False) + '\n')
    print(f'EN→IT: {tutte} frasi in {dt:.0f} s ({tutte / dt:.1f} frasi/s, {FILI} fili)')
    it_en = Traduttore('it-en'); diz = Dizionario()
    for c in camp: c['it'] = trad[c['u']][c['n']]
    t0 = time.time(); ritorno = it_en([c['it'] for c in camp]); print(f'IT→EN: {len(camp)} frasi in {time.time() - t0:.0f} s')
    righe = []
    for c, r in zip(camp, ritorno):
        c['ritorno'] = r; c['chrf'] = round(chrf(r, c['en']), 1)
        if c['chiave']:
            c['termine'], c['come'] = conservato(c['chiave'], c['it'], diz)
            c['termine_ritorno'] = n(c['chiave']) in n(r) or (NUM.search(c['chiave']) and NUM.search(c['chiave']).group(0) in r)
            c['wikdict'] = diz.traduzioni(c['chiave'])[:4]
        righe.append(c)
    with open(os.path.join(A, 'leva4-ritorno.jsonl'), 'w', encoding='utf-8') as w:
        for c in righe: w.write(json.dumps(c, ensure_ascii=False) + '\n')
    def riass(g, nome):
        ch = [c['chrf'] for c in g]; k = [c for c in g if c['chiave']]
        q = statistics.quantiles(ch, n=4) if len(ch) >= 4 else [0, 0, 0]
        cons = sum(c['termine'] for c in k); rit = sum(bool(c['termine_ritorno']) for c in k)
        print(f'{nome:<28} n={len(g):>3} chrF mediana {statistics.median(ch):5.1f} (IQR {q[0]:.1f}–{q[2]:.1f}) <40: {sum(x < 40 for x in ch):>2} · '
              f'termine in IT {cons}/{len(k)} ({100 * cons / max(1, len(k)):.0f}%) · nel ritorno {rit}/{len(k)}')
    print('\nM1/M2 sul campione (soglie: R1 mediana ≥ 60, R2 ≥ 80%)')
    riass(righe, 'tutte')
    for libro in ('farmacologia', 'fisica'): riass([c for c in righe if c['libro'] == libro], libro)
    for ruolo in sorted({c['ruolo'] for c in righe}): riass([c for c in righe if c['ruolo'] == ruolo], ruolo)
    print('come:', collections.Counter(c.get('come') for c in righe if c['chiave']))
    ch = [c['chrf'] for c in righe]; k = [c for c in righe if c['chiave']]
    r1 = statistics.median(ch) >= 60; r2 = sum(c['termine'] for c in k) / len(k) >= .8
    print(f'\nR1 {"PASSA" if r1 else "NON passa"} · R2 {"PASSA" if r2 else "NON passa"} (R3: node test/corpus/lab/leva4_cantiere.mjs misura)')

if __name__ == '__main__': main()
