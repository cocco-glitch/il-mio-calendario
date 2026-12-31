"""N94, misura a 0 token, seconda parte: le ricomparse si cercano NEL TESTO, perché l'indice analitico non le dà (95,9% delle voci rimanda
a una sola sezione). Definizione e soglie in ../n94-soglia.md, scritte prima dei dati. Uso: python3 -I misura2.py
"""
import json, os, random, re, statistics

QUI = os.path.dirname(os.path.abspath(__file__))
PEZZI = json.load(open(os.path.join(QUI, 'pezzi.json'), encoding='utf8'))

def capitolo(slug):
    m = re.match(r'^(\d+)-', slug)
    return m.group(1) if m else slug

# --- i termini che il libro stesso definisce: pagine «N-key-terms», dove ogni definizione è un <dt>/<dd>
def termini():
    """I termini che il libro definisce: i <dt> delle pagine «N-key-terms» (struttura del libro, non materia)."""
    fuori = {}
    for p in PEZZI:
        if re.match(r'^\d+-key-terms$', p['s']) and p['t'] == 'termine':
            fuori.setdefault(p['x'].strip().lower(), capitolo(p['s']))
    return fuori

REL = (r'produc\w*|regulat\w*|depend\w*|caus\w*|requir\w*|deriv\w*|inhibit\w*|transport\w*|convert\w*|consist\w*|contain\w*|'
       r'result\w*|lead\w*|allow\w*|enabl\w*|trigger\w*|control\w*|affect\w*|generat\w*|releas\w*|bind\w*|activat\w*|'
       r'determin\w*|influenc\w*|increas\w*|decreas\w*|prevent\w*|break\w*|form\w*|use[sd]?|using|'
       r'produc\w*|regola\w*|dipend\w*|caus\w*|richied\w*|deriv\w*|inibisc\w*|trasport\w*|convert\w*|contien\w*|permett\w*')
RELre = re.compile(r'\b(?:' + REL + r')\b', re.I)

def giudica(term, p, cap_def):
    """Le tre condizioni scritte prima: paragrafo vero, relazione esplicita nella frase, capitolo diverso da quello della definizione."""
    if capitolo(p['s']) == cap_def: return None, 'stesso capitolo della definizione'
    if p['t'] != 'paragrafo': return False, 'sta in %s' % p['t']
    frasi = [f for f in re.split(r'(?<=[.;:])\s+', p['x']) if re.search(r'(?<!\w)' + re.escape(term) + r'(?!\w)', f, re.I)]
    if not frasi: return False, 'il termine è in un altra frase del paragrafo'
    if not any(RELre.search(f) for f in frasi): return False, 'nessun verbo di relazione nella frase del termine'
    return True, frasi[0][:150]

def main():
    T = termini()
    print('termini definiti dal libro (key terms): %d' % len(T))
    # ricomparse grezze: in quante SEZIONI di altri capitoli compare il termine
    sezioni = {}
    for p in PEZZI:
        if re.search(r'-(key-terms|chapter-summary|review-questions|critical-thinking-questions|visual-connection-questions)$', p['s']): continue
        sezioni.setdefault(p['s'], []).append(p)
    print('sezioni di contenuto: %d, pezzi: %d' % (len(sezioni), sum(len(v) for v in sezioni.values())))
    r = random.Random(94)
    cand = sorted(T)
    scelti = []
    for term in r.sample(cand, len(cand)):
        if len(term) < 4 or len(term.split()) > 3: continue
        rx = re.compile(r'(?<!\w)' + re.escape(term) + r'(?!\w)', re.I)
        dove = {s for s, pp in sezioni.items() if capitolo(s) != T[term] and any(rx.search(p['x']) for p in pp)}
        if len(dove) >= 3:
            scelti.append((term, T[term], sorted(dove)))
        if len(scelti) == 20: break
    print('venti argomenti con almeno 3 ricomparse grezze, scelti a caso (seme 94):\n  %s\n' % ', '.join(t for t, _, _ in scelti))
    righe = []
    for term, cap_def, dove in scelti:
        rx = re.compile(r'(?<!\w)' + re.escape(term) + r'(?!\w)', re.I)
        utili, nominate, esempi = 0, 0, []
        for s in dove:
            visto = False; perche = ''
            for p in sezioni[s]:
                if not rx.search(p['x']): continue
                ok, m = giudica(term, p, cap_def)
                if ok: visto = True; esempi.append(('UTILE', s, m)); break
                perche = m
            if visto: utili += 1
            else: nominate += 1; esempi.append(('nominata', s, perche))
        righe.append({'termine': term, 'capitolo': cap_def, 'grezze': len(dove), 'utili': utili, 'nominate': nominate, 'esempi': esempi[:6]})
        print('%-28s cap %-3s ricomparse grezze %3d | utili %3d | nominate soltanto %3d' % (term[:28], cap_def, len(dove), utili, nominate), flush=True)
    g = sum(x['grezze'] for x in righe); u = sum(x['utili'] for x in righe); n = sum(x['nominate'] for x in righe)
    print('\nTOTALI su 20 argomenti: ricomparse grezze %d (mediana %.0f per argomento), utili %d (%.0f%%), nominate soltanto %d (%.0f%%)'
          % (g, statistics.median([x['grezze'] for x in righe]), u, 100.0 * u / g, n, 100.0 * n / g))
    print('mediana delle utili per argomento: %.0f; argomenti con piu di 12 utili: %d su 20'
          % (statistics.median([x['utili'] for x in righe]), sum(1 for x in righe if x['utili'] > 12)))
    json.dump(righe, open(os.path.join(QUI, 'misura2.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    print('dettaglio con gli esempi in misura2.json')

main()
