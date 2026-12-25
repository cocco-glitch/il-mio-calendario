"""24/12/2026: la build con cui prestazioni.py confronta i tempi, e il verdetto. La base è origin/main; su main stesso, il commit precedente.
Serve perché i millisecondi dipendono dalla macchina: lo stesso codice ha dato mediane da 120 a 255 ms. I 200 ms di CONSTRAINTS.md non cambiano."""
import os, shutil, statistics, subprocess, tarfile

QUI = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(QUI); LIMITE, RAPPORTO, PAGINE = 200, 1.25, 10


def _git(*a):
    r = subprocess.run(['git', *a], cwd=REPO, capture_output=True, text=True); return r.stdout.strip() if r.returncode == 0 else ''


MOTIVI = []   # che cosa ha risposto git quando la base non si scarica: finisce nel messaggio del test


def _scarica(*a):
    r = subprocess.run(['git', 'fetch', '-q', *a], cwd=REPO, capture_output=True, text=True)
    if r.returncode: MOTIVI.append(r.stderr.strip()[-300:] or 'git fetch: uscita %d' % r.returncode)
    return not r.returncode


def riferimento():
    """Commit della base, o '' se non si trova. In CI l'ha già scaricata test/ci/scarica_base.sh: qui, nel passo dei test, la rete è chiusa."""
    testa = _git('rev-parse', 'HEAD'); main = _git('rev-parse', '-q', '--verify', 'refs/remotes/origin/main')
    if not main and _scarica('--depth=1', 'origin', 'main'): main = _git('rev-parse', 'FETCH_HEAD')
    if main and main != testa: return main
    if main and not _git('rev-parse', '-q', '--verify', 'HEAD^1'): _scarica('--depth=2', 'origin', testa)
    return _git('rev-parse', '-q', '--verify', 'HEAD^1') if main else ''


def base():
    """(cartella dist della base, commit) oppure (None, motivo). Si compila una volta per commit, in test/artifacts/base (fuori da git)."""
    if os.environ.get('IMC_BASE_DIST'): return os.environ['IMC_BASE_DIST'], 'IMC_BASE_DIST'
    c = riferimento()
    if not c: return None, ' · '.join(['commit di confronto non trovato', *MOTIVI])
    tutte = os.path.join(QUI, 'artifacts', 'base'); casa = os.path.join(tutte, c)
    if os.path.isfile(os.path.join(casa, 'dist', 'app.js')) and os.path.isfile(os.path.join(casa, 'pronta')): return os.path.join(casa, 'dist'), c[:8]
    shutil.rmtree(tutte, ignore_errors=True); os.makedirs(casa); tar = os.path.join(casa, 'base.tar')
    if not _git('rev-parse', c + '^{tree}') or subprocess.run(['git', 'archive', '-o', tar, c, 'src', 'public', 'studio', 'build.mjs', 'chunks.json', 'package.json', 'tsconfig.json'], cwd=REPO).returncode: return None, 'git archive non riuscito'
    with tarfile.open(tar) as t: t.extractall(casa, filter='data')
    os.remove(tar); amb = dict(os.environ, PATH=os.path.join(REPO, 'node_modules', '.bin') + os.pathsep + os.environ.get('PATH', ''))   # typescript ed esbuild: quelli del progetto, trovati risalendo le cartelle
    r = subprocess.run(['node', 'build.mjs'], cwd=casa, env=amb, capture_output=True, text=True)
    if r.returncode: return None, 'la build della base non parte: ' + (r.stderr or r.stdout)[-300:]
    open(os.path.join(casa, 'pronta'), 'w').close(); return os.path.join(casa, 'dist'), c[:8]


def verdetto(nuove, vecchie, limite=LIMITE, coppie=0):
    """(verde?, motivo). Mai verde da `limite` in su. Senza base vale solo il limite. Le liste sono a coppie: stesso giro, stessa posizione.
    Il rapporto è la mediana dei rapporti di ogni coppia, non il rapporto delle mediane: due pagine vicine nel tempo trovano la macchina nelle stesse condizioni.
    `coppie` (25/12, «Oggi»): il rallentamento è rosso solo se si ripete in almeno `coppie` coppie (8 su 10: test del segno); il limite vale comunque."""
    n = statistics.median(nuove)
    if not vecchie: return n < limite, 'solo il limite, senza base'
    b = statistics.median(vecchie); r = statistics.median(x / y for x, y in zip(nuove, vecchie, strict=True))
    if r > RAPPORTO and sum(x > y for x, y in zip(nuove, vecchie)) >= coppie: return False, 'RALLENTAMENTO: %.2f volte la base' % r
    if n < limite: return True, '%.2f volte la base' % r
    return False, 'macchina lenta, misura non valida (anche la base è oltre il limite)' if b >= limite else 'oltre il limite, con la base sotto%s: %.2f volte la base' % ('' if r > RAPPORTO else ' ma vicina', r)
