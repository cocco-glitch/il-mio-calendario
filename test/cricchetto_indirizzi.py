"""N149 (02/01/2027): nessun indirizzo di posta vero nei file del repository, che è pubblico. Rosso se un file tracciato contiene un indirizzo
su Gmail, iCloud, Hotmail, Outlook, Libero o Yahoo. Nelle prove si usa PROPRIETARIO di comune.py (proprietario@example.com) o un nome su example.com.
Legge i byte di tutti i file, anche immagini e dati (non dentro i compressi). Il rosso dice file:riga e mai l'indirizzo. Nessuna eccezione.
Uso: python3 test/cricchetto_indirizzi.py"""
import os, re, subprocess, sys
RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
VERO = re.compile(rb'(?<=[a-z0-9])(?:@|%40)(?:gmail|googlemail|icloud|hotmail|outlook|libero|yahoo)\.(?:com|it|co\.uk|fr|de|es)\b', re.I)   # si parte dalla chiocciola: con il nome davanti la ricerca sui file in base64 durava minuti
git = lambda *a: subprocess.run(['git', *a], cwd=RADICE, capture_output=True, check=True).stdout
err, letti = [], 0
for f in git('ls-files', '-z').decode('utf-8').split('\0'):
    p = os.path.join(RADICE, f)
    if not f or not os.path.isfile(p): continue
    with open(p, 'rb') as x: s = x.read()
    letti += 1; err += ['%s:%d' % (f, s.count(b'\n', 0, m.start()) + 1) for m in VERO.finditer(s)]
finti = [b'nome.cognome' + c + b'gmail.com' for c in (b'@', b'%40')] + [b'A1@' + b'Libero.it']   # il controllo vede ciò che deve vedere
ok = letti > 1000 and all(map(VERO.search, finti)) and not VERO.search(b'prova@example.com')
print('  %s  %d file letti, indirizzi veri: %d' % ('ok' if ok else 'FAIL', letti, len(err)))
for e in err: print(' FAIL ' + e + ': indirizzo di posta vero, usa proprietario@example.com (comune.py)')
print('TUTTO OK cricchetto indirizzi' if ok and not err else 'ERRORI: %d' % (len(err) + (not ok))); sys.exit(0 if ok and not err else 1)
