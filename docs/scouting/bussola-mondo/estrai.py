"""N94, bussola a mondo: da un libro alla sua mappa (struttura, termini definiti, dove ritornano). Regole di lingua e di struttura, niente di materia.
uso: python3 -I estrai.py biologia|psicologia   →  dati-<libro>.js
Una ricomparsa conta se il termine sta in un paragrafo vero di un ALTRO capitolo, in una frase con un verbo di relazione (definizione di F, 00-soglia-scritta-prima.md).
Biologia: l'edizione attuale è CC BY-NC-SA e non si può dare in pasto a un'AI: qui escono solo titoli, termini, posizioni e conteggi, mai una frase. Psicologia: CC BY 4.0, con definizioni e frasi."""
import html, json, os, re, sys, xml.etree.ElementTree as ET
QUI = os.path.dirname(os.path.abspath(__file__)); CHI = sys.argv[1]
def piano(x): return re.sub(r'\s+([,.;:)])', r'\1', re.sub(r'\s+', ' ', html.unescape(re.sub('<[^>]+>', ' ', x)))).replace('( ', '(').strip()
REL = re.compile(r'\b(?:produc\w*|regulat\w*|depend\w*|caus\w*|requir\w*|deriv\w*|inhibit\w*|transport\w*|convert\w*|consist\w*|contain\w*|result\w*|lead\w*|allow\w*|enabl\w*|trigger\w*|control\w*|affect\w*|generat\w*|releas\w*|bind\w*|activat\w*|determin\w*|influenc\w*|increas\w*|decreas\w*|prevent\w*|break\w*|form\w*|use[sd]?|using)\b', re.I)
def forme(t):
    """Il termine e i suoi plurali: inglese regolare e latino/greco (-on -um → -a, -us → -i, -a → -ae, -is → -es)."""
    f = {t, t + 's'}
    if re.search(r'(s|x|ch|sh)$', t): f.add(t + 'es')
    if re.search(r'[^aeiou]y$', t): f.add(t[:-1] + 'ies')
    for a, b in (('on', 'a'), ('um', 'a'), ('us', 'i'), ('a', 'ae'), ('is', 'es')):
        if t.endswith(a) and len(t) > len(a) + 3: f.add(t[:-len(a)] + b)
    return f
# --- lettura: sezioni = [(numero, titolo, capitolo, [paragrafi], {termini in evidenza})], capitoli = [(n, titolo, unità)], glossario = [(termine, capitolo, definizione)]
def biologia():
    unita, cap, sez, glo = [], [], [], []
    for l, t, s in json.load(open(os.path.join(QUI, 'bio_indice.json'), encoding='utf8')):
        if l == 1 and not re.match(r'(Preface|[A-Z] \||Index|Answer|References|Measure|The Periodic)', t): unita.append(t)
        m = re.match(r'^(\d+) (.+)', t)
        if l == 2 and m: cap.append((int(m[1]), m[2], len(unita) - 1))
        m = re.match(r'^(\d+)\.(\d+) (.+)', t)
        if not (m or re.match(r'^\d+-key-terms$', s)): continue
        x = open(os.path.join(QUI, 'pagine', s + '.html'), encoding='utf8').read(); i = x.find('id="main-content"'); x = x[max(i, 0):]; j = min([k for k in (x.find('attribution-content'), x.find('<footer')) if k > 0] or [len(x)]); x = x[:j]   # il riquadro della citazione sta in ogni pagina: contato, «style» risultava in 204 sezioni su 208
        if m:
            par = [p for a, p in re.findall(r'<p\b([^>]*)>(.*?)</p>', x, re.S)]
            sez.append(('%s.%s' % (m[1], m[2]), m[3], len(cap) - 1, [piano(p) for p in par], {piano(k).lower() for k in re.findall(r'<(?:span|strong)[^>]*data-type="term"[^>]*>(.*?)</(?:span|strong)>', x, re.S)}))
        else: glo += [(piano(k), len(cap) - 1, '') for k in re.findall(r'<dt\b[^>]*>(.*?)</dt>', x, re.S)]
    return 'Biology 2e', unita, cap, sez, glo
def psicologia():
    R = '/home/user/cnx-user-books/cnxbook-psychology-2e/'; C = '{http://cnx.rice.edu/collxml}'; M = '{http://cnx.rice.edu/mdml}'; cap, sez, glo = [], [], []
    for sub in ET.parse(R + 'collections/psychology-2e.collection.xml').getroot().iter(C + 'subcollection'):
        cap.append((len(cap) + 1, sub.find(M + 'title').text, -1)); k = 0
        for mod in sub.iter(C + 'module'):
            x = open(R + 'modules/%s/index.cnxml' % mod.get('document'), encoding='utf8').read(); t = piano(re.search(r'<(?:md:)?title[^>]*>(.*?)</', x, re.S)[1])
            for a, d in re.findall(r'<definition\b[^>]*>\s*<term[^>]*>(.*?)</term>\s*<meaning[^>]*>(.*?)</meaning>', x, re.S): glo.append((piano(a), len(cap) - 1, piano(d)))
            if t.lower().startswith('introduction'): continue
            k += 1; y = re.sub(r'<(glossary|note|exercise|figure|table)\b.*?</\1>|<section[^>]*class="(?:summary|review|critical|personal)[^"]*".*?</section>', ' ', x, flags=re.S)
            sez.append(('%d.%d' % (len(cap), k), t, len(cap) - 1, [piano(p) for p in re.findall(r'<para\b[^>]*>(.*?)</para>', y, re.S)], {piano(q).lower() for q in re.findall(r'<term\b[^>]*>(.*?)</term>', y, re.S)}))
    return 'Psychology 2e', [], cap, sez, glo
titolo, unita, cap, sez, glo = {'biologia': biologia, 'psicologia': psicologia}[CHI]()
frasi = [[[f for f in re.split(r'(?<=[.;:?!])\s+', p)] for p in s[3]] for s in sez]; testi = [[p.lower() for p in s[3]] for s in sez]
visti, termini, frammenti = {}, [], []
for nome, c, d in glo:
    k = re.sub(r'\s*\([^)]*\)\s*', ' ', nome).strip().lower()
    if len(k) < 3 or k in visti: continue
    visti[k] = 1; F = forme(k); rx = re.compile(r'(?<![\w-])(?:' + '|'.join(map(re.escape, sorted(F, key=len, reverse=True))) + r')(?![\w-])', re.I)
    mie = [i for i, s in enumerate(sez) if s[2] == c]; conta = {i: sum(len(rx.findall(p)) for p in testi[i]) for i in mie}
    casa = next((i for i in mie if F & sez[i][4]), None)
    if casa is None: casa = max(mie, key=lambda i: conta[i]) if any(conta.values()) else None
    if casa is None: continue
    leg, nom = [], 0
    for i, s in enumerate(sez):
        if s[2] == c or not any(any(q in p for q in F) for p in testi[i]): continue
        n, meglio = 0, ''
        for p in frasi[i]:
            b = [f for f in p if rx.search(f) and REL.search(f)]
            if b: n += 1; w = [f for f in b if 50 <= len(f) <= 230]; meglio = meglio or (min(w, key=lambda f: abs(len(f) - 130)) if w else '')
        if n:
            leg += [i, n]
            if CHI == 'psicologia': leg.append(meglio)
        elif any(rx.search(p) for p in testi[i]): nom += 1
    termini.append([nome, casa, nom, leg] + ([d] if d else []))
passo = 3 if CHI == 'psicologia' else 2; NS = len(sez)
D = {'id': CHI, 'titolo': titolo, 'frasi': CHI == 'psicologia', 'unita': unita, 'capitoli': [list(c) for c in cap], 'sezioni': [[s[0], s[1], s[2]] for s in sez], 'termini': termini}
out = 'window.LIBRI = window.LIBRI || {}; LIBRI.%s = %s;\n' % (CHI, json.dumps(D, ensure_ascii=False, separators=(',', ':'))); open(os.path.join(QUI, 'dati-%s.js' % CHI), 'w', encoding='utf8').write(out)
import gzip, statistics as st
L = [len(t[3]) // passo for t in termini]; print(CHI, '| unità', len(unita), '| capitoli', len(cap), '| sezioni', NS, '| paragrafi', sum(len(s[3]) for s in sez), '| glossario', len(glo), '| termini', len(termini), '| legami', sum(L), '| mediana', st.median(L), '| max', max(L), '| nominati', sum(t[2] for t in termini), '| ovunque >25%', sum(x > NS / 4 for x in L), '| byte', len(out), 'gz', len(gzip.compress(out.encode(), 9)))
