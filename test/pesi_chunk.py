"""25/12/2026: i pesi dei pezzi (gzip) contro i loro tetti, da soli e in circa un secondo, per il pre-push. `prestazioni` fa lo stesso controllo ma misura anche
i tempi (~45 s) e il pre-push la sceglie solo a punti: il 25/12 lezione-voce.js è salita su GitHub 11 byte oltre il tetto con il pre-push verde.
I tetti si leggono da test/prestazioni.py, l'unico posto dove stanno: se lì non si trovano, questo controllo fallisce. Legge dist/ (serve la build)."""
import ast, gzip, os, re, sys

QUI = os.path.dirname(os.path.abspath(__file__)); DIST = os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist')
testo = open(os.path.join(QUI, 'prestazioni.py'), encoding='utf-8').read()
tetti = next((ast.literal_eval(n.value) for n in ast.parse(testo).body if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'TETTI'), ())
app = re.search(r'^ok\(kb <= ([\d.]+),', testo, re.M)
if not app or len(tetti) < 20: print('FAIL tetti non trovati in prestazioni.py (%d, app.js %s): se lì è cambiata la forma, va adattato questo lettore' % (len(tetti), bool(app))); sys.exit(1)
liberi = {}
for nome, kb in (('app.js', float(app.group(1))), *tetti):
    try: liberi[nome] = int(kb * 1024) - len(gzip.compress(open(os.path.join(DIST, nome), 'rb').read(), 9))
    except FileNotFoundError: liberi[nome] = None
fuori = [n + (' manca in dist/' if v is None else ': %d byte oltre il tetto' % -v) for n, v in liberi.items() if v is None or v < 0]
stretti = sorted((v, n) for n, v in liberi.items() if v is not None and 0 <= v < 64)
print('%d pezzi · a meno di 64 byte dal tetto: %s' % (len(liberi), ', '.join('%s (%d)' % (n, v) for v, n in stretti) or 'nessuno'))
print('  misura  AVVISO, meno di 4 B dal tetto (la firma della build ne sposta 2-4, vedi prestazioni.py): ' + (', '.join('%s (%d)' % (n, v) for v, n in stretti if v < 4 and n != 'app.js') or 'nessuno'))
for x in fuori: print(' FAIL ' + x)
print('FALLITI: %d' % len(fuori) if fuori else 'TUTTO OK pesi_chunk'); sys.exit(1 if fuori else 0)
