"""Collaudo a corpus: scarica i libri di test/corpus/libri.json e ne verifica l'impronta SHA-256.

I PDF stanno in IMC_CORPUS (predefinita ~/.cache/imc-corpus) con nome <sha256>.pdf, mai nel repo.
Un'impronta diversa (OpenStax ripubblica i PDF) è un errore: il corpus non cambia di nascosto,
si aggiorna libri.json con una nuova «versione» e se ne prende nota in DECISIONI.

Uso: python3 test/corpus/scarica.py [id ...]   → stampa «id percorso» per ogni libro pronto.
     da Python: from scarica import libri, percorso
"""
import hashlib, json, os, shutil, sys, tempfile, urllib.request

QUI = os.path.dirname(os.path.abspath(__file__))
CARTELLA = os.environ.get('IMC_CORPUS') or os.path.join(os.path.expanduser('~'), '.cache', 'imc-corpus')


def libri():
    """Libri del corpus fisso; IMC_LIBRI_EXTRA (file JSON fuori dal repo, stesso formato) aggiunge fonti locali del collaudo:
    lì una voce può avere «file» (PDF sul disco, per esempio scaricato da Drive) al posto di «url». Mai testo nel repo."""
    with open(os.path.join(QUI, 'libri.json'), encoding='utf-8') as f:
        ls = json.load(f)['libri']
    extra = os.environ.get('IMC_LIBRI_EXTRA')
    if extra and os.path.exists(extra):
        with open(extra, encoding='utf-8') as f:
            ls = ls + json.load(f)['libri']
    return ls


def _impronta(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for blocco in iter(lambda: f.read(1 << 20), b''):
            h.update(blocco)
    return h.hexdigest()


def percorso(libro):
    """Percorso del PDF verificato; lo scarica se manca. Solleva RuntimeError se l'impronta non torna."""
    if isinstance(libro, str):
        libro = next(l for l in libri() if l['id'] == libro)
    dest = os.path.join(CARTELLA, libro['sha256'] + '.pdf')
    if os.path.exists(dest) and os.path.getsize(dest) == libro['byte']:
        return dest
    os.makedirs(CARTELLA, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=CARTELLA, suffix='.part'); os.close(fd)
    try:
        if libro.get('file'):
            shutil.copyfile(libro['file'], tmp)
        else:
            urllib.request.urlretrieve(libro['url'], tmp)
        h = _impronta(tmp)
        if h != libro['sha256']:
            raise RuntimeError('%s: impronta %s… invece di %s… (PDF ripubblicato? aggiorna libri.json di proposito)'
                               % (libro['id'], h[:16], libro['sha256'][:16]))
        os.replace(tmp, dest)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return dest


if __name__ == '__main__':
    scelti = sys.argv[1:]
    errori = 0
    for l in libri():
        if scelti and l['id'] not in scelti:
            continue
        try:
            print(l['id'], percorso(l))
        except Exception as e:   # un libro mancante non ferma gli altri, ma l'uscita è rossa
            print(l['id'], 'ERRORE', e); errori += 1
    sys.exit(1 if errori else 0)
