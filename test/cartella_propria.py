"""25/12/2026: ogni test ha la SUA build dell'artefatto. Prima tutti cancellavano e riscrivevano dist-artefatto/ mentre gli altri la leggevano: con più test insieme ne cadevano
quattro a caso (build uscita con 1, pagina che non si apre), verdi al secondo tentativo. Ora la cartella è una per processo (comune.py) e si cancella alla fine.
- C1 due build insieme, da due test diversi: nessuna fallisce; C2 un altro test ricompila mentre questo legge: ogni file arriva intero;
- C3 la cartella sparisce anche se il test cade o esce con errore; quella di un test ucciso la toglie il primo che passa dopo 6 ore, mai una recente;
- C4 dist-artefatto/, quella che si pubblica, non viene toccata; la build vera ignora la variabile dei test. Nessun browser. Uso: python3 test/cartella_propria.py"""
import glob, os, shutil, subprocess, sys, tempfile, time, urllib.request
QUI = os.path.dirname(os.path.abspath(__file__)); RAD = os.path.join(QUI, '..'); sys.path.insert(0, QUI); err = []
from comune import servi, artefatto
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
AMB = {k: v for k, v in os.environ.items() if k != 'IMC_ARTEFATTO_QUI'}; BUILD = ['node', 'build-artefatto.mjs']; cartelle = lambda: set(glob.glob(os.path.join(tempfile.gettempdir(), 'imc-artefatto-*')))
def altro(codice): return subprocess.Popen([sys.executable, '-c', 'import sys; sys.path.insert(0, %r)\nimport subprocess\nfrom comune import servi, artefatto\n%s' % (QUI, codice)], cwd=RAD, env=AMB, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
RIFA = "ko = sum(subprocess.run(['node', 'build-artefatto.mjs'], capture_output=True).returncode != 0 for _ in range(%d)); print(ko)"
prima = cartelle(); os.makedirs(os.path.join(RAD, 'dist-artefatto'), exist_ok=True); segno = os.path.join(RAD, 'dist-artefatto', 'segno-cartella-propria.txt'); open(segno, 'w').close()
try:
    pp = [altro(RIFA % 15) for _ in range(2)]; ko = [int(p.communicate()[0] or 15) for p in pp]; ok(ko == [0, 0], 'C1 due test che ricompilano insieme, 15 volte ciascuno: build fallite %s' % ko)
    subprocess.run(BUILD, cwd=RAD, check=True, capture_output=True); srv, base = servi(os.path.join(RAD, 'dist-artefatto')); leggi = lambda n: urllib.request.urlopen(base + n, timeout=5).read()
    nomi = ('index.html', 'app.js', 'lezione.js', 'style.css'); veri = {n: leggi(n) for n in nomi}; p = altro(RIFA % 25); letti = rotti = 0
    while p.poll() is None:
        for n in nomi:
            letti += 1
            try: rotti += leggi(n) != veri[n]
            except Exception: rotti += 1
    ok(letti > 40 and rotti == 0, 'C2 letti %d file mentre un altro test ricompila: rotti o mancanti %d' % (letti, rotti)); srv.shutdown()
    for nome, fine in (('finito bene', ''), ('caduto', "raise ValueError('prova')"), ('uscito con errore', 'raise SystemExit(1)')):
        p = altro("subprocess.run(['node', 'build-artefatto.mjs'], check=True, capture_output=True); import os; print(os.path.exists(os.path.join(artefatto(), 'index.html')), artefatto())\n" + fine); si, dove = p.communicate()[0].split(None, 1); ok(si == 'True' and not os.path.exists(dove.strip()), 'C3 test %s: la sua cartella c’era e non c’è più' % nome)
    vecchia, nuova = [tempfile.mkdtemp(prefix='imc-artefatto-') for _ in range(2)]; os.utime(vecchia, (time.time() - 7 * 3600,) * 2); altro('').communicate(); ok(not os.path.exists(vecchia) and os.path.exists(nuova), 'C3 cartella di un test ucciso: tolta dopo 6 ore, una recente resta'); os.path.exists(nuova) and os.rmdir(nuova)
    ok(os.path.exists(segno), 'C4 dist-artefatto/ non è stata riscritta')
    # la build vera (npm, CI, chi pubblica): una variabile rimasta da un test finito, o con un altro nome, non sposta il pacchetto e non cancella niente. In una copia, per non toccare dist-artefatto/
    casa = tempfile.mkdtemp(prefix='non-mia-'); shutil.copytree(os.path.join(RAD, 'dist'), os.path.join(casa, 'dist')); morto = subprocess.Popen([sys.executable, '-c', '']); morto.wait()
    for nome, dove in (('senza variabile', None), ('variabile di un test finito', os.path.join(casa, 'imc-artefatto-%d-abc' % morto.pid)), ('variabile con un altro nome', os.path.join(casa, 'mia'))):
        if dove: os.makedirs(dove); open(os.path.join(dove, 'tieni'), 'w').close()
        shutil.rmtree(os.path.join(casa, 'dist-artefatto'), ignore_errors=True); r = subprocess.run(['node', os.path.join(RAD, 'build-artefatto.mjs')], cwd=casa, env=dict(AMB, **({'IMC_ARTEFATTO_QUI': dove} if dove else {})), capture_output=True)
        ok(r.returncode == 0 and os.path.exists(os.path.join(casa, 'dist-artefatto', 'index.html')) and (not dove or os.listdir(dove) == ['tieni']), 'C4 build da pubblicare, %s: esce in dist-artefatto/' % nome)
    shutil.rmtree(casa)
finally:
    if os.path.exists(segno): os.remove(segno)
ok(cartelle() - prima <= {artefatto()}, 'C3 nessuna cartella dimenticata %s' % sorted(cartelle() - prima)); print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); raise SystemExit(1 if err else 0)
