"""01/01/2027: le fonti che non si danno a un modello AI (test/corpus/divieto.py). OpenStax vieta di dare i suoi libri ai modelli senza permesso
scritto, e fino al 31/12 i banchi le mandavano.
A. il controllo: passa solo ciò che è in fonti_ammesse.json o è scritto da noi; indirizzi, PDF e pagine già sul disco, testo senza origine;
   le vietate restano vietate anche se qualcuno le aggiunge all'elenco; una voce incompleta dell'elenco ferma tutto.
B. i banchi veri, lanciati come li lancia chi misura: si fermano prima della prima chiamata. Il proxy è un indirizzo morto: se il divieto
   sparisse la prova sarebbe rossa, e niente uscirebbe comunque.
C. ogni strumento che parla con un fornitore o scrive prompt per un modello chiama il divieto: uno nuovo che se ne dimentica è rosso qui."""
import ast, copy, json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
QUI = os.path.dirname(os.path.abspath(__file__)); RAD = os.path.abspath(os.path.join(QUI, '..')); CORPUS = os.path.join(QUI, 'corpus')
sys.path.insert(0, CORPUS)
from divieto import controlla, difetti, impronta, FonteVietata, ELENCO
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
def fermo(*f, **k):
    try: controlla(*f, **k); return ''
    except FonteVietata as e: return str(e)

LIBRI = json.load(open(os.path.join(CORPUS, 'libri.json'), encoding='utf-8'))['libri']; FIS = next(l for l in LIBRI if l['id'] == 'fisica')
ALTRO = json.load(open(os.path.join(CORPUS, 'programmi', 'libri.json'), encoding='utf-8'))['libri'][0]
PAG = [{'n': 1, 'testo': 'Il rame conduce bene la corrente.'}]
VOCE = {'id': 'manuale', 'titolo': 'Manuale di prova', 'licenza': 'CC BY 4.0', 'url': 'https://example.org/libri/manuale/', 'termini': 'https://example.org/termini', 'letta': '2027-01-01', 'sha256': ['a' * 64]}
OSX = dict(VOCE, id='fisica', titolo='Physics', url='https://openstax.org/books/physics/', sha256=[FIS['sha256']])
CLA = 'No part of this work may be used in the training of large language models.'
# A. rifiutate. Le prime con l'elenco che ammette il manuale di prova: è ciò che sta fuori dall'elenco a fermarsi
NO = [('un sito che nessuno ha letto', 'https://example.com/libro', 'non è fra'), ('stesso sito, altro libro', {'url': 'https://example.org/libri/altro/p1'}, 'non è fra'), ('nome che comincia uguale', {'url': 'https://example.org/libri/manuale-2/p1'}, 'non è fra'),
      ('cartella sopra con «..»', {'url': 'https://example.org/libri/manuale/../altro'}, 'non è fra'), ('libro non OpenStax con licenza aperta, mai letto', ALTRO, 'viene|non è fra|non dichiara'), ('libro dell’utente', {'id': 'mio', 'fonte': 'libro dell’utente', 'pagine': PAG}, 'non è fra'),
      ('una fonte buona non copre quella accanto', [{'fonte': VOCE['url'] + 'p1', 'pagine': PAG}, {'titolo': 'senza niente'}], 'nessuna fonte'), ('pagina esterna dentro un testo nostro', {'fonte': 'scritta per il banco', 'fonti': [{'url': 'https://example.com/x', 'pagine': PAG}]}, 'non è registrata'), ('testo scaricato che si dichiara nostro', {'id': 'A1', 'fonte': 'scritta per il banco', 'pagine': PAG}, 'non è registrata'), ('la sola dicitura', {'fonte': 'scritta per il banco'}, 'non è registrata'),
      ('OpenStax, indirizzo', ('x', 'en', 'https://openstax.org/books/physics/pages/1-introduction'), 'OpenStax'), ('OpenStax, PDF', 'https://assets.openstax.org/a.pdf', 'OpenStax'), ('cnx.org', 'https://cnx.org/contents/abc', 'OpenStax'), ('OpenStax, libro di libri.json', FIS, 'OpenStax'),
      ('OpenStax, sola impronta', {'sha256': FIS['sha256']}, 'OpenStax'), ('OpenStax, impronta corta (figure.json)', {'id': 'f-1', 'sha256': FIS['sha256'][:8]}, 'OpenStax'), ('OpenStax, registro con il solo id', {'libro': 'fisica'}, 'OpenStax'),
      ('OpenStax fuori da libri.json', {'sha256': '32af1ea701864dbde9be9c279cfe2bd10de02924f622085805c5bb80f409ff9f'}, 'OpenStax'), ('OpenStax dichiarato col nome', {'id': 'A1', 'fonte': 'Anatomy, OpenStax', 'pagine': PAG}, 'OpenStax'),
      ('Firenze UP, batteriologia', {'url': 'https://archive.org/download/oapen-20.500.12657-54760/x.txt'}, 'Firenze'), ('Firenze UP, spesa pubblica', 'https://archive.org/stream/oapen-20.500.12657-54818/x.txt', 'Firenze'),
      ('pagine {testo} senza origine', {'id': 'A1', 'pagine': PAG}, 'non dichiara'), ('pagine nude senza origine', [{'id': 'gdp', 'pagine': ['Testo di una pagina.']}], 'non dichiara'), ('pagine in fondo a un registro', {'fonti': [{'argomento': 'onde', 'pagine': PAG}]}, 'non dichiara'),
      ('PDF locale senza origine', {'id': 'mio', 'file': '/tmp/x.pdf', 'pagine': 12}, 'non dichiara'), ('origine vuota', {'id': 'A1', 'fonte': '  ', 'pagine': PAG}, 'non dichiara'), ('clausola dentro una fonte ammessa', {'fonte': VOCE['url'] + 'p1', 'pagine': [CLA]}, 'vieta')]
for nome, f, motivo in NO: m = fermo(f, ammesse=[VOCE]); ok('FONTE VIETATA' in m and re.search(motivo, m), 'A rifiutata, %s → %s' % (nome, m[33:115]))
# A. ammesse
SI = [('indirizzo dell’elenco', VOCE['url'] + 'cap-1'), ('con www e http', {'url': 'http://www.example.org/libri/manuale/cap-1?x=1'}), ('pagine con origine', {'id': 'A1', 'fonte': 'Manuale di prova, ' + VOCE['url'] + 'cap-1', 'pagine': PAG}), ('sola impronta', {'id': 'f', 'sha256': 'a' * 8}), ('registro con l’id', {'libro': 'manuale', 'fonti': [{'argomento': 'onde', 'pagine': PAG}]}),
      ('origine sopra, pagine sotto', {'fonte': VOCE['url'], 'fonti': [{'argomento': 'onde', 'pagine': PAG}]}), ('un libro può parlare di modelli', {'fonte': VOCE['url'], 'pagine': ['Methods used in large language models predict the next word.', 'L’intelligenza artificiale non può essere usata da sola per una diagnosi.']})]
for nome, f in SI: m = fermo(f, ammesse=[VOCE]); ok(not m, 'A ammessa, %s%s' % (nome, ' → ' + m if m else '')); ok('FONTE VIETATA' in fermo(f), 'A la stessa con l’elenco vero: rifiutata')
# A. testi nostri: questi tre e basta, nel repo, con l'impronta di adesso. Aggiungerne uno vuol dire scriverlo anche qui
REV = next(ast.literal_eval(n.value) for n in ast.parse(open(os.path.join(CORPUS, 'banco_revisione.py'), encoding='utf-8').read()).body if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'PAGINE_IT')
NOSTRI = {'test/corpus/chiedi.json': json.load(open(os.path.join(CORPUS, 'chiedi.json'), encoding='utf-8')), 'test/corpus/legami.json': json.load(open(os.path.join(CORPUS, 'legami.json'), encoding='utf-8')),
          'test/corpus/banco_revisione.py, PAGINE_IT': {'fonte': 'scritta per il banco', 'pagine': REV}}
REG = {v['testo']: v['sha256'] for v in json.load(open(ELENCO, encoding='utf-8'))['nostre']}
ok(set(REG) == set(NOSTRI), 'A testi nostri registrati: solo quelli scritti qui (%s)' % sorted(set(REG) ^ set(NOSTRI)))
for n, x in NOSTRI.items():
    m = fermo(x); ok(REG.get(n) == impronta(x) and not m, 'A testo nostro, %s: ammesso con la sua impronta %s%s' % (n, '' if REG.get(n) == impronta(x) else '(da registrare: %s) ' % impronta(x), m))
    y = copy.deepcopy(x); (y.get('pagine') or y['lezioni']).append('Una pagina scaricata.'); ok('non è registrata' in fermo(y), 'A lo stesso con una pagina in più: rifiutato')
# A. l'elenco
rotte = [('OpenStax aggiunto per sbaglio', OSX)] + [('senza «%s»' % k, {x: y for x, y in VOCE.items() if x != k}) for k in ('titolo', 'licenza', 'url', 'termini', 'letta')] + [('un sito intero', dict(VOCE, url='https://archive.org/')), ('data di domani', dict(VOCE, letta='2999-01-01')), ('data scritta a parole', dict(VOCE, letta='ieri'))]
for nome, v in rotte: ok('fonti_ammesse.json' in fermo(VOCE['url'] + 'cap-1', ammesse=[v]), 'A elenco, voce respinta: ' + nome)
ELE = json.load(open(ELENCO, encoding='utf-8'))['fonti']; ok(not [v for v in ELE if difetti(v)], 'A elenco vero: %d voci, tutte complete' % len(ELE))
ok(all(fermo(l) for l in LIBRI), 'A tutti e %d i libri di libri.json sono rifiutati' % len(LIBRI))

# B. i banchi veri
T = tempfile.mkdtemp(); J = lambda n, x: (json.dump(x, open(os.path.join(T, n), 'w')), os.path.join(T, n))[1]
nudo = J('nudo.json', {'id': 'mio', 'titolo': 'T', 'materia': 'M', 'lingua': 'it', 'unita': [{'argomento': 'rame', 'pagine': PAG}]})
finto = J('finto.json', dict(json.load(open(nudo)), fonte='scritta per il banco'))
lez = J('lez.json', [{'id': 'l', 'lingua': 'it', 'materia': 'M', 'nome': 'N', 'stampDa': 1, 'pagine': ['Testo.']}])
chi = J('chi.json', {'lezioni': [{'id': 'A', 'titolo': 'T', 'concetto': 'c', 'spiegazione': 's', 'pagine': [{'s': '1', 'testo': 'Testo.'}]}], 'domande': [{'id': 'A1', 'l': 'A', 'q': 'Che cos’è?', 'tipo': 'x'}]})
leg = J('leg.json', {'lezioni': [{'id': 'L1', 'titolo': 'T', 'schermate': [{'concetto': 'c', 'testo': 'Testo.'}]}], 'errori': [], 'coppie': []})
os.makedirs(os.path.join(T, 'pu')); J('pu/dati.json', [{'id': 'neuro', 'pagine': ['Testo.']}]); os.makedirs(os.path.join(T, 'car')); J('car/dati.json', [{'id': 'gdp', 'pagine': ['Testo.']}])
PY, C = sys.executable, lambda f: os.path.join(CORPUS, f)
GIRI = [('ai_vera', [PY, C('ai_vera.py'), '--seme', '1']), ('coda_vera, libro del corpus', [PY, C('coda_vera.py'), '--seme', '1', '--libro', 'fisica']), ('coda_vera, testo sul disco', [PY, C('coda_vera.py'), '--seme', '1', '--testo', nudo]),
        ('coda_vera, testo sul disco che si dichiara nostro', [PY, C('coda_vera.py'), '--seme', '1', '--testo', finto]),
        ('coda_vera con il sottoagente', [PY, C('coda_vera.py'), '--seme', '1', '--libro', 'economia', '--sim', os.path.join(T, 'sim')]), ('banco_revisione', [PY, C('banco_revisione.py')]),
        ('banco_carattere prepara', [PY, C('banco_carattere.py'), 'prepara', '--dir', T]), ('banco_carattere misura, pagine sul disco', [PY, C('banco_carattere.py'), 'misura', '--dir', os.path.join(T, 'car')]),
        ('banco_lezione, pagine sul disco', [PY, C('banco_lezione.py'), '--dati', lez, '--prompt', os.path.join(T, 'p.json'), '--uscita', os.path.join(T, 'u.json')]), ('banco_figure', [PY, C('banco_figure/prepara.py'), os.path.join(T, 'fig')]),
        ('sim/lancia', [PY, C('sim/lancia.py'), '--variante', 'prova']), ('giudici_p3', [PY, C('giudici_p3/prepara.py'), os.path.join(T, 'p3')]), ('leva4_giudice', [PY, C('lab/leva4_giudice.py'), 'prepara']),
        ('prova_unica giudica', [PY, os.path.join(RAD, 'docs/scouting/livello-per-argomento/prova_unica.py'), 'giudica', os.path.join(T, 'pu')]), ('banco_chiedi, pagine sul disco', ['node', C('banco_chiedi.mjs'), '--prompt', os.path.join(T, 'ch'), '--banco', chi]),
        ('misura_riparazione_ai', [PY, os.path.join(RAD, 'docs/simulazioni/misura_riparazione_ai.py'), 'prova-divieto']), ('misura_scala_ai', [PY, os.path.join(RAD, 'docs/simulazioni/misura_scala_ai.py'), 'prova-divieto', '5', '1']),
        ('banco_legami, lezioni sul disco', ['node', C('banco_legami.mjs'), '--prompt', os.path.join(T, 'le'), '--banco', leg])]
MORTO = 'http://127.0.0.1:9'; ENV = {k: v for k, v in os.environ.items() if k.lower() not in ('no_proxy', 'imc_libri_extra')} | dict(HTTPS_PROXY=MORTO, https_proxy=MORTO, HTTP_PROXY=MORTO, http_proxy=MORTO, IMC_CORPUS=os.path.join(T, 'vuoto'), IMC_CHIAVI='groq', IMC_TETTO_MIN='1')
def lancia(g):
    try: r = subprocess.run(g[1], cwd=RAD, env=ENV, capture_output=True, text=True, timeout=60); return g[0], r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired: return g[0], 0, 'non si è fermato in 60 s'
with ThreadPoolExecutor(4) as ex: esiti = list(ex.map(lancia, GIRI))
for nome, rc, out in esiti: ok(rc != 0 and 'FONTE VIETATA' in out, 'B %s si ferma%s' % (nome, '' if 'FONTE VIETATA' in out else ' → uscita %s, %s' % (rc, out.strip()[-160:])))
r = subprocess.run(['node', C('banco_chiedi.mjs'), '--prompt', os.path.join(T, 'buono')], cwd=RAD, env=ENV, capture_output=True, text=True); n = len(os.listdir(os.path.join(T, 'buono'))) if os.path.isdir(os.path.join(T, 'buono')) else 0
ok(r.returncode == 0 and n > 0, 'B il banco di «Chiedi a Wind» con le fonti dichiarate scrive ancora i suoi prompt (%d) %s' % (n, r.stderr[-200:]))

# C. nessuno strumento senza divieto
PARLA = re.compile(r'IMC_CHIAVI|api\.groq\.com|generativelanguage\.googleapis|api\.cohere|router\.requesty|api\.anthropic|claude -p\b|sottoagent|subagent|BRIEF\.md|lotti (?:anonimi|ciechi)|--prompt\b')
SENZA = {  # perché non serve
    'test/corpus/divieto.py': 'è il divieto', 'test/corpus/giudici_u082/giri.sh': 'lancia coda_vera.py, che controlla', 'test/corpus/sim/stato.py': 'conta le richieste in attesa, non le mostra',
    'docs/scouting/un-solo-cervello/prova-app/controlla.py': 'prova che la rete è chiusa: gli indirizzi devono fallire',
    }
visti = []
for base in ('test/corpus', 'docs/scouting', 'docs/simulazioni'):
    for d, cc, ff in os.walk(os.path.join(RAD, base)):
        cc[:] = [c for c in cc if c not in ('node_modules', '__pycache__')]
        for f in ff:
            if not f.endswith(('.py', '.mjs', '.sh')): continue
            p = os.path.relpath(os.path.join(d, f), RAD).replace(os.sep, '/'); s = open(os.path.join(d, f), encoding='utf-8', errors='replace').read()
            if PARLA.search(s): visti.append((p, bool(re.search(r'^(?!\s*(?:#|from|import)).*\bcontrolla\(|divieto\.py\'\)', s, re.M))))
nudi = [p for p, c in visti if not c and p not in SENZA]
ok(not nudi and len(visti) >= 15, 'C %d strumenti parlano con un modello, tutti col divieto%s' % (len(visti), ': mancano ' + ', '.join(nudi) if nudi else ''))
ok(all(os.path.exists(os.path.join(RAD, p)) for p in SENZA), 'C le eccezioni esistono ancora')
print('FALLITI: %d' % len(err) if err else 'TUTTO OK divieto_fonti'); sys.exit(1 if err else 0)
