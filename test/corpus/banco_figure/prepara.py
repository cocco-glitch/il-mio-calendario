"""Punto 16, D3 (16/12/2026): banco di misura delle domande nate dalle figure. STRUMENTO di misura, niente codice nel motore.
Passo 1: sceglie 20 figure da 4 fonti (Fisica e Biologia × IT/EN) con seme fisso, scrive pagina in PNG e testo della pagina
nella cartella di lavoro (fuori dal repo: i testi dei libri non entrano mai nel repo) e l'elenco delle figure (solo numeri e id).
Regole di scelta fissate prima di vedere le figure (universali, sulla struttura del libro):
- libro EN: righe di didascalia «FIGURE c.n», esclusa n = 1 (apertura di capitolo: foto decorativa);
- slide IT (nessuna didascalia «Figura N» nelle fonti IT del corpus): pagine con un'immagine ≥ 300×200 px usata in una sola pagina
  (un'immagine ripetuta è lo sfondo del modello), esclusa la copertina (pagina 1). Corretta dopo la prima estrazione: la slide 1 era la copertina.
Uso: python3 test/corpus/banco_figure/prepara.py CARTELLA"""
import os, random, re, subprocess, sys, json, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from divieto import controlla
CORPUS = os.environ.get('IMC_CORPUS', os.path.expanduser('~/.cache/imc-corpus'))
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
FONTI = [  # id, materia, lingua, sha256 (in IMC_CORPUS), tipo
    ('fisica-en', 'Fisica', 'en', ['a3f75487411ef13d0270c65fc801ceff2b28e6b339afed9b407fe477f7e8453e'], 'didascalia'),
    ('biologia-en', 'Biologia (neuroscienze)', 'en', ['32af1ea701864dbde9be9c279cfe2bd10de02924f622085805c5bb80f409ff9f'], 'didascalia'),
    ('fisica-it', 'Fisica', 'it', ['9cac2a2aa441dd9af0b3e6d06b3c75eb95621be66badd36dc78be87900abf0cd', 'f3eb04c6b327895f2145625a1e9931735cb1af6168fc84bd0d80e011e768becb'], 'immagine'),
    ('biologia-it', 'Biologia', 'it', ['da37cbb12bac769949d483c33e20b198f239d354111b78a3145baba60c240878'], 'immagine'),
]
controlla([{'id': f[0], 'sha256': s, 'pdf': os.path.join(CORPUS, s + '.pdf')} for f in FONTI for s in f[3]])   # pagine e foto vanno a un modello
N = 5; rnd = random.Random(20261216)
def pagine(pdf): return int(re.search(r'Pages:\s+(\d+)', subprocess.run(['pdfinfo', pdf], capture_output=True, text=True).stdout).group(1))
def testo(pdf, p): return subprocess.run(['pdftotext', '-layout', '-f', str(p), '-l', str(p), pdf, '-'], capture_output=True, text=True).stdout
elenco = []
for fid, mat, lin, shas, tipo in FONTI:
    cand = []
    for sha in shas:
        pdf = os.path.join(CORPUS, sha + '.pdf')
        if tipo == 'didascalia':
            for p in range(1, pagine(pdf) + 1):
                for m in re.finditer(r'^\s*FIGURE (\d+)\.(\d+)\b', testo(pdf, p), re.M):
                    if m.group(2) != '1': cand.append((sha, p, 'FIGURE %s.%s' % m.groups()))
        else:
            out = subprocess.run(['pdfimages', '-list', pdf], capture_output=True, text=True).stdout.splitlines()[2:]
            righe = [r.split() for r in out]; usi = collections.Counter(r[10] for r in righe)   # colonna «object ID»
            ps = sorted({int(r[0]) for r in righe if int(r[3]) >= 300 and int(r[4]) >= 200 and usi[r[10]] == 1 and int(r[0]) > 1})
            cand += [(sha, p, 'slide %d' % p) for p in ps]
    cand = sorted(set(cand)); scelte = rnd.sample(cand, N)
    for i, (sha, p, nome) in enumerate(sorted(scelte, key=lambda x: (x[0], x[1]))):
        k = '%s-%d' % (fid, i + 1); pdf = os.path.join(CORPUS, sha + '.pdf')
        subprocess.run(['pdftoppm', '-f', str(p), '-l', str(p), '-r', '100', '-png', '-singlefile', pdf, os.path.join(OUT, k)], check=True)
        open(os.path.join(OUT, k + '.txt'), 'w').write(testo(pdf, p))
        elenco.append({'id': k, 'fonte': fid, 'materia': mat, 'lingua': lin, 'sha256': sha[:8], 'pagina': p, 'figura': nome, 'candidate_fonte': len(cand)})
json.dump(elenco, open(os.path.join(OUT, 'figure.json'), 'w'), ensure_ascii=False, indent=1)
for e in elenco: print('%-14s %-24s %-3s p.%-4d %-14s (su %d)' % (e['id'], e['materia'], e['lingua'], e['pagina'], e['figura'], e['candidate_fonte']))
