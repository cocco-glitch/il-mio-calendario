"""01/01/2027: quali fonti si possono dare a un modello AI. Un punto solo per tutti i banchi.

Prima di una chiamata vera, o di scrivere un prompt che un modello leggerà (Groq, Gemini, Claude, un giudice), il banco passa qui le sue
fonti. Si passa solo se la fonte è in fonti_ammesse.json («fonti»: titolo, licenza, indirizzo, termini, data di lettura) o se il testo è nostro:
«fonte» dice «scritta per il banco» e la sua impronta è in «nostre», così la dicitura non apre a un testo scaricato. Le misure a 0 token e le risposte finte non passano di qui.

Perché un elenco di ammesse: una licenza aperta non basta. OpenStax pubblica libri CC BY e in fondo alle pagine scrive «This book may not be
used in the training of large language models or otherwise be ingested into large language models or generative AI offerings without
OpenStax's prior written permission». Un elenco di vietate lascia passare tutto ciò che nessuno ha ancora letto.

Le fonti si dichiarano, non si indovinano: un libro già scaricato è testo nudo e non dice da dove viene (25 sezioni OpenStax provate, nessuna
la nomina). Ogni gruppo di pagine, o chi lo contiene, porta «fonte» o «url»; un libro si riconosce anche dall'id o dall'impronta.
VIETATE vale più dell'elenco: una voce aggiunta per sbaglio non apre OpenStax, i due libri italiani senza licenza aperta o un testo con
una clausola contro i modelli. Limite: una «fonte» falsa non si scopre.

Da Python: from divieto import controlla; controlla(libro, dati, …)   → niente, oppure si ferma con il motivo.
Da altri linguaggi: python3 test/corpus/divieto.py file.json …        → uscita 0, oppure 3 con il motivo.
Impronta di un testo nostro da registrare: python3 test/corpus/divieto.py --impronta file.json"""
import datetime, hashlib, json, os, re, shutil, subprocess, sys
QUI = os.path.dirname(os.path.abspath(__file__)); ELENCO = os.path.join(QUI, 'fonti_ammesse.json')
NOSTRA = 'scritta per il banco'
VIETATE = [(re.compile(r'\bopen\s?stax\b|\bcnx\.org\b', re.I), 'viene da OpenStax'),
           (re.compile(r'oapen-20\.500\.12657-(?:54760|54818)\b', re.I), 'è un libro © Firenze University Press senza licenza aperta'),
           (re.compile(r'(?:(?:may|must|shall) not be|no part[^.]{0,80}may be) (?:used|ingested|input|reproduced)[^.]{0,160}(?:large language model|generative ai|\bai\b|artificial intelligence)[^.]{0,40}'
                       r'|including[^.]{0,60}text and data mining, ai training|non può essere usat[oa][^.]{0,120}(?:addestra\w+|intelligenza artificiale)[^.]{0,40}', re.I), 'vieta l\'uso con i modelli AI')]
IMPRONTE = ['32af1ea701864dbde9be9c279cfe2bd10de02924f622085805c5bb80f409ff9f']   # OpenStax fuori da libri.json: Introduction to Behavioral Neuroscience (banco_figure)
CAMPI = ('id', 'titolo', 'licenza', 'url', 'termini', 'letta')


class FonteVietata(SystemExit):
    """Ferma il banco: stampa il motivo, uscita 1."""


def _json(p):
    with open(p, encoding='utf-8') as f: return json.load(f)


def impronta(x):
    """Del testo, non del file: spazi e ordine delle chiavi non contano, una parola cambiata sì."""
    return hashlib.sha256(json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def vietata(s):
    return next(('%s («%s»)' % (che, m.group(0)) for r, che in VIETATE for m in [r.search(s)] if m), '')


def difetti(v):
    """Che cosa manca a una voce di fonti_ammesse.json; [] se è completa."""
    d = ['manca «%s»' % k for k in CAMPI if not (isinstance(v.get(k), str) and v[k].strip())]
    if not d and not all(re.match(r'https?://[^/\s]+/\S', v[k]) for k in ('url', 'termini')): d.append('«url» e «termini» sono indirizzi di una pagina o di una cartella, non di un sito intero')
    if not d:
        try: fut = datetime.date.fromisoformat(v['letta']) > datetime.date.today() + datetime.timedelta(1)
        except ValueError: fut = True
        if fut: d.append('«letta» non è una data passata (AAAA-MM-GG)')
    if any(not re.fullmatch(r'[0-9a-f]{64}', str(h)) for h in v.get('sha256') or []): d.append('«sha256» è un elenco di impronte intere')
    x = vietata(json.dumps(v, ensure_ascii=False)); return d + ([x] if x else [])


class _Giro:
    def __init__(self, voci, nostre):
        self.nostre = {v['sha256'] for v in nostre}
        libri = [l for l in _json(os.path.join(QUI, 'libri.json'))['libri'] if vietata(l.get('url') or '')]
        self.no_id = {l['id'] for l in libri}; self.no_sha = [l['sha256'] for l in libri] + IMPRONTE
        for v in voci:
            d = difetti(v)
            if d: raise FonteVietata('fonti_ammesse.json, voce «%s»: %s' % (v.get('id') or v.get('titolo') or '?', '; '.join(d)))
        self.voci = voci; self.motivi = []

    def nota(self, s): self.motivi.append(s); return 0

    def sha(self, h, elenco): return len(h) >= 8 and any(s.startswith(h) for s in elenco)

    def ammessa(self, s):
        """L'indirizzo dichiarato è quello di una voce, o sta sotto il suo (se finisce con «/»)."""
        s = s.strip()
        def netto(u): return re.sub(r'^https?://(?:www\.)?', '', re.split(r'[?#]', u)[0], flags=re.I)
        u = re.search(r'https?://[^\s»)\]]+', s); u = netto(u.group(0)) if u else ''
        return bool(u) and '/..' not in u and any(u.rstrip('/') == netto(v['url']).rstrip('/') or (v['url'].endswith('/') and u.startswith(netto(v['url']))) for v in self.voci)

    def guarda(self, x, dove='', sotto=False):
        """Quante fonti ammesse ci sono in x. «sotto»: chi contiene x ha già dichiarato una fonte ammessa."""
        if isinstance(x, str):
            v = vietata(x)
            if v: return self.nota('%s %s' % (dove or 'il testo', v))
            if x.lower().endswith('.pdf') and not re.match(r'https?:', x) and os.path.isfile(x) and shutil.which('pdftotext'):
                v = vietata(subprocess.run(['pdftotext', '-l', '15', x, '-'], capture_output=True, text=True, errors='replace').stdout)   # colophon e licenza
                if v: return self.nota('%s %s' % (os.path.basename(x)[:16], v))
            if sotto or not re.match(r'https?://', x): return 0
            return 1 if self.ammessa(x) else self.nota('%s non è fra le fonti ammesse' % x[:90])
        if isinstance(x, dict):
            nome = '%s«%s»' % (dove + ' › ' if dove else '', x.get('id') or x.get('titolo') or x.get('argomento') or x.get('libro') or '?')
            h, lib = str(x.get('sha256') or ''), x.get('libro') if isinstance(x.get('libro'), str) else ''
            if self.sha(h, self.no_sha) or lib in self.no_id: return self.nota(nome + ' è un libro OpenStax')
            dette = [x[k] for k in ('fonte', 'url') if isinstance(x.get(k), str) and x[k].strip()]; qui = 0
            if NOSTRA in [d.strip() for d in dette]:
                if impronta(x) not in self.nostre: return self.nota('%s si dichiara «%s» ma la sua impronta non è registrata in «nostre»' % (nome, NOSTRA))
                qui = 1
            elif dette:
                fuori = [d for d in dette if not self.ammessa(d)]
                if fuori: return self.nota('%s %s' % (nome, vietata(fuori[0]) or 'non è fra le fonti ammesse: ' + fuori[0][:90]))
                qui = 1
            elif self.sha(h, [s for v in self.voci for s in v.get('sha256') or []]) or lib and lib in {v['id'] for v in self.voci}: qui = 1
            elif not sotto and (h or lib or any(x.get(k) for k in ('pagine', 'schermate', 'testo', 'file'))): return self.nota(nome + ' non dichiara una fonte ammessa: manca «fonte»')
            return qui + sum(self.guarda(v, nome, sotto or bool(qui)) for v in x.values() if isinstance(v, (str, dict, list)))
        if isinstance(x, (list, tuple)): return sum(self.guarda(v, dove, sotto) for v in x)
        return 0


def controlla(*fonti, ammesse=None):
    """Da chiamare PRIMA della prima chiamata vera o del primo prompt scritto per un modello. «ammesse» serve solo alla prova."""
    e = _json(ELENCO); g = _Giro(e['fonti'] if ammesse is None else ammesse, e['nostre'])
    for f in fonti:
        # ogni pezzo di un elenco vale per sé: una fonte buona non copre quella accanto che non dice niente
        for x in (f if isinstance(f, list) else [f]):
            prima = len(g.motivi)
            if x and not g.guarda(x) and len(g.motivi) == prima: g.nota('«%s» non dichiara nessuna fonte' % str(x)[:60])
    m = list(dict.fromkeys(g.motivi))
    if m: raise FonteVietata('FONTE VIETATA, nessuna chiamata: ' + '; '.join(m[:4]) + (' (e altri %d)' % (len(m) - 4) if len(m) > 4 else '') + '. Regole in test/corpus/divieto.py, elenco in fonti_ammesse.json')


if __name__ == '__main__':
    if sys.argv[1:2] == ['--impronta']: print(impronta(_json(sys.argv[2]))); sys.exit()
    try: controlla(*[_json(p) for p in sys.argv[1:]])
    except FonteVietata as e: print(e, file=sys.stderr); sys.exit(3)
