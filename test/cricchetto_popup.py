"""O3 (20/12/2026, dopo la voce 2 «clic perso nel dialogo Importare il backup?»): nessun popup e nessuna richiesta di accesso Google
dentro un gestore della PRESSIONE (pointerdown, mousedown, touchstart). Il popup aperto alla pressione prende il rilascio del dito e
il tocco che lo fa partire va perso (Drive.tocca era su pointerdown: 2-3 rossi su 10 in ponte_dati F, e per l'utente il primo tocco
dopo la scadenza dell'accesso). Il gesto giusto è `click`: il tocco è già arrivato al suo pulsante e il browser concede il popup.
Statico, 0 token, nessun browser: per ogni addEventListener('<pressione>', gestore) e on<pressione>= in src/, il corpo del gestore
(la funzione inline o la funzione con quel nome nello stesso file) non deve contenere window.open, requestAccessToken, accedi(
né Drive.login(. Il rosso dice file:riga."""
import os, re, sys
QUI = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(QUI, '..', 'src')
PRESSIONE = r"(?:pointerdown|mousedown|touchstart)"
VIETATI = re.compile(r"\bwindow\.open\s*\(|\brequestAccessToken\s*\(|\baccedi\s*\(|\bDrive\.login\s*\(|(?<![\w.])open\s*\(\s*['\"]https?:")
REG = re.compile(r"addEventListener\(\s*'" + PRESSIONE + r"'\s*,\s*|\bon" + PRESSIONE + r"\s*[:=]\s*")


def blocco(s, i):
    """Dal punto i: il testo fino alla chiusura della parentesi o graffa aperta per prima (stringhe e commenti ignorati alla buona)."""
    apre = {'(': ')', '{': '}', '[': ']'}; pila = []; j = i; q = None
    while j < len(s):
        c = s[j]
        if q:
            if c == '\\': j += 2; continue
            if c == q: q = None
        elif c in '\'"`': q = c
        elif s.startswith('//', j): j = s.find('\n', j); j = len(s) if j < 0 else j; continue
        elif c in apre: pila.append(apre[c])
        elif c in ')}]':
            if not pila: return s[i:j]
            pila.pop()
            if not pila and c == '}' : return s[i:j + 1]
        elif c in ',;' and not pila: return s[i:j]
        j += 1
    return s[i:]


def corpo(s, i):
    """Il gestore registrato a partire da i: inline (freccia o function) o il corpo della funzione con quel nome nello stesso file."""
    m = re.match(r"([A-Za-z_$][\w$]*)\s*[,)]", s[i:])
    if m:
        d = re.search(r"function\s+" + re.escape(m.group(1)) + r"\s*\(|(?:const|let)\s+" + re.escape(m.group(1)) + r"\s*=", s)
        if not d: return ''
        k = s.index('{', d.end()) if 'function' in d.group(0) else d.end()
        return blocco(s, k)
    return blocco(s, i)


err, n = [], 0
for rad, _, files in os.walk(SRC):
    for f in sorted(files):
        if not f.endswith('.ts'): continue
        p = os.path.join(rad, f); s = open(p, encoding='utf-8').read()
        for m in REG.finditer(s):
            n += 1; c = corpo(s, m.end()); v = VIETATI.search(c)
            if v: err.append('%s:%d gestore della pressione con «%s»: spostalo su click' % (os.path.relpath(p, os.path.join(QUI, '..')), s.count('\n', 0, m.start()) + 1, v.group(0).strip()))
ok = n >= 20 and not err
print('  %s  %d gestori della pressione controllati in src/' % ('ok' if n >= 20 else 'FAIL', n))
for e in err: print(' FAIL ' + e)
print('TUTTO OK cricchetto popup' if ok else 'ERRORI: %d' % (len(err) + (n < 20))); sys.exit(0 if ok else 1)
