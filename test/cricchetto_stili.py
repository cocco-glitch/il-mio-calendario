"""N147 (02/01/2027, foto dell'utente dall'iPad): dopo essere passati da Impostazioni la scala L1–L4 aveva una cornice per livello e il riquadro «Lezione» mozzato.
Due pezzi a richiesta avevano dato lo stesso nome di classe a due cose diverse (`.rm-li`, `.rm-st`), e gli stili di un pezzo restano nella pagina fino al ricaricamento: valgono ovunque.
Statico, nessun browser: legge gli stili di TUTTI i pezzi in src/ e dice quali classi hanno due padroni.
- Padrone di una classe = il file con una regola che comincia da quella classe sola (`.x`, `.x:hover`, `.x > b`, `:is(.x, .y) c`), senza un recinto.
- Recinto = nel selettore c'è, ovunque (anche in :has o :not), una classe che nessun altro foglio (né public/style.css) nomina.
Due padroni = rosso: cambia il nome, o metti il recinto in TUTTI E DUE i pezzi (in uno solo cura un verso solo). I pochi voluti stanno in VOLUTI, col motivo; se uno non serve più, è rosso anche quello.
Non vede due classi condivise attaccate (`.a.b`): che l'aspetto non cambi davvero lo misura test/stili_pezzi.py. Uso: python3 test/cricchetto_stili.py"""
import glob, os, re, sys
RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
CLASSE = re.compile(r'\.(-?[A-Za-z_][\w-]*)')
# classe (o selettore senza classe) → perché va bene così. Misurato il 02/01/2027 su 48 viste, a 360 e 1180 px: nessuna cambia aspetto
# questi fogli ci sono in ogni schermata del layout a rami (lo controlla test/stili_pezzi.py): un pezzo che li ritocca dentro il suo recinto non sporca nessuno
SEMPRE = ('style.css', '07-rami1pezzi.ts', '07-rami3giorno.ts')
VOLUTI = {
    # il pezzo aggiunge alla base comune (rami.js, rami-voci.js) una cosa che usa solo lui
    'rm-el': 'giorno aperto: lo disegna solo il Calendario; la base gli dà solo l’area di tocco della spunta',
    'rm-se': 'settimana: la disegna solo il Calendario; la base gli dà solo la misura della riga piccola',
    'rm-gg': 'griglia del giorno: il Calendario la mette in colonna solo in un contenitore sotto i 240 px, e quel contenitore (.rm-ca) è solo suo',
    'rm': 'pagina del layout: la scala tocca solo la testata che mette dentro la pagina, il Calendario solo il suo campo .rapido',
    'rm-tronco': 'la riga piccola sta in rami-voci.js, che si carica sempre con la base',
    'cr-r': 'la coda usa le righe di «Crea» e ne colora la spunta .ok, che «Crea» non ha',
    ':root[data-tema=scuro] .rm-an': 'anello nel tema scuro, base comune: c’è sempre',
    'main[data-scheda^=studio] .rm-rami:not(.rm-gg) > .rm-b:not(.capo, .fatto, .tratteggio)': 'riquadri di Studio, base comune: c’è sempre',
    'cr': '«Prepara» è fatta con i pezzi di «Crea» e ne vuole l’aspetto: carica i suoi stili prima dei propri',
    'fatto': 'l’anello .pieno lo disegna solo la coda dei quiz',
    '#app:has(.rm > .testata)': 'vale solo finché nella pagina c’è la testata della scala',
    '#app .pagina.cal:has(> .cal-barra) .segmenti button:nth-child(n + 3)': 'Calendario di prima, a interruttore spento: tocca solo la sua barra',
    # il pezzo aggiunge a una classe di style.css una cosa che si vede solo nel layout a rami
    'masc-chat': 'la faccina accanto al messaggio c’è solo nella chat nuova', 'qp-indice': 'stessa riga con o senza «Crea» aperto', 'tessera-tit': 'sillabazione dei titoli, base comune', 'testata': 'titolo a fuoco e tasto «+», base comune',
}


def chiusa(s, i, a='(', b=')'):
    """Dall'apertura in i-1: la posizione dopo la chiusura che le corrisponde."""
    d = 1
    while d: d += (s[i] == a) - (s[i] == b); i += 1
    return i
def regole(css):
    """I selettori di ogni regola, anche dentro @media, @container e @supports."""
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S); out = []; i = s = 0
    while i < len(css):
        if css[i] == '{':
            t = css[s:i].strip(); j = chiusa(css, i + 1, '{', '}')
            if not t.startswith('@'): out.append(t)
            elif not t.startswith(('@keyframes', '@font-face')): out += regole(css[i + 1:j - 1])
            i = s = j
        else: i += 1; s = i if css[i - 1] == ';' else s
    return out
def alternative(s):
    """`:is(a, b) c, d` → [`a c`, `b c`, `d`]."""
    o, d, u = [], 0, ''
    for c in s:
        d += (c in '([') - (c in ')]')
        if c == ',' and not d: o.append(u); u = ''
        else: u += c
    fuori = []
    for x in o + [u]:
        m = re.search(r':(?:is|where)\(', x)
        if m: j = chiusa(x, m.end()); fuori += [z for a in alternative(x[m.end():j - 1]) for z in alternative(x[:m.start()] + a.strip() + x[j:])]
        else: fuori.append(x.strip())
    return fuori
def prima(s):
    """Le classi del primo elemento del selettore, senza ciò che sta in :has e :not."""
    while (m := re.search(r':(?:has|not)\(', s)): s = s[:m.start()] + s[chiusa(s, m.end()):]
    return set(CLASSE.findall(re.split(r'[\s>+~]', s.strip())[0]))
def stili(t):
    """Il CSS che un file mette nella pagina: ogni h('style', …, NOME) deve avere il suo NOME = `…`, se no il controllo sarebbe cieco."""
    nomi = re.findall(r"h\('style',\s*(?:null|\{[^}]*\}),\s*(\w+)\)", t); css = [re.search(r'\b' + n + r'\s*=\s*`(.*?)`', t, re.S) for n in nomi]
    return ''.join(m[1] + '\n' for m in css if m), len(re.findall(r"h\('style'", t)) != len(nomi) or not all(css)
def padroni(file, css_pubblico):
    """file = {nome: testo}: classe (o selettore, se comincia senza classe) → {file che la comanda senza recinto: il selettore}."""
    fogli = {f: [a for r in regole(stili(t)[0]) for a in alternative(r)] for f, t in file.items()}; fogli['style.css'] = [a for r in regole(css_pubblico) for a in alternative(r)]
    usa = {}   # classe → i pezzi che la mettono per prima, recinto o no: il recinto di uno solo non basta (.rm-du nudo in Wind, .rm-im.rm-du nelle Impostazioni)
    nomi = {f: set(CLASSE.findall(' '.join(l))) for f, l in fogli.items()}; p = {}
    for f, l in fogli.items():
        for s in l:
            for c in prima(s): usa.setdefault(c, {}).setdefault(f, s)
            if f != 'style.css' and any(not any(c in v for g, v in nomi.items() if g != f) for c in CLASSE.findall(s)): continue
            c = prima(s)
            if len(c) == 1: p.setdefault(c.pop(), {}).setdefault(f, s)
            elif not c and f != 'style.css': p.setdefault(s, {}).update({f: s, 'tutta l’app': 'nessuna classe davanti'})
    for c, d in p.items():
        if set(d) - set(SEMPRE): d.update({f: s for f, s in usa.get(c, {}).items() if f not in d and f != 'style.css'})
    return {c: d for c, d in p.items() if len(d) > 1}


if __name__ == '__main__':
    err = []; css = open(RADICE + '/public/style.css', encoding='utf-8').read()
    F = {os.path.basename(f): open(f, encoding='utf-8').read() for f in glob.glob(RADICE + '/src/**/*.ts', recursive=True)}
    def ok(c, m, d=''):
        print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
        if not c: err.append(m)
    ciechi = [f for f, t in F.items() if stili(t)[1] and f != '07-spiegazioni.ts']   # 07-spiegazioni scrive in un documento suo, dentro una cornice
    con = [f for f, t in F.items() if stili(t)[0]]; ok(not ciechi and len(con) >= 12, 'S1 letti gli stili di %d pezzi, nessuno illeggibile' % len(con), ciechi)
    p = padroni(F, css); male = {c: d for c, d in p.items() if c not in VOLUTI}
    ok(not male, 'S2 nessuna classe con due padroni (%d voluti, col motivo)' % len(VOLUTI), '; '.join('%s: %s' % (c, ' contro '.join('%s «%s»' % x for x in d.items())) for c, d in male.items()))
    ok(not set(VOLUTI) - set(p), 'S3 ogni voluto serve ancora', sorted(set(VOLUTI) - set(p)))
    # S4 i quattro difetti del 02/01, rimessi a mano: deve vederli tutti
    def rimetti(f, a, b): assert a in F[f], (f, a); return set(padroni({**F, f: F[f].replace(a, b)}, css)) - set(p)
    visti = [rimetti('07-rami9zimpostazioni.ts', 'rm-il', 'rm-li'), rimetti('07-rami7biblioteca.ts', 'rm-bt', 'rm-tes'), rimetti('07-rami9wind.ts', ':where(.rm-w) .rm-rg:focus-within', '.rm-rg:focus-within'), rimetti('07-sceltaargomentiui.ts', ':where(.sa) summary', 'summary')]
    ok(visti == [{'rm-li'}, {'rm-tes'}, {'rm-rg'}, {'summary .ico'}], 'S4 rimessi i quattro difetti di N147, li vede tutti', visti)
    print('\n%s' % ('ROSSO: %d\nCambia nome alla classe, o metti davanti una classe tua (:where(.mia) se il peso non deve cambiare), in tutti e due i pezzi.' % len(err) if err else 'TUTTO VERDE')); sys.exit(1 if err else 0)
