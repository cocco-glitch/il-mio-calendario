"""24/12/2026: il verdetto della prova dei tempi (comune_base.verdetto, usato da prestazioni.py). Misure vere di «primo disegno mese» del 24/12, senza browser:
stesso codice su macchina libera, su macchina 1,75 volte più lenta (CPU 7x) e app rallentata apposta di 45 ms, che la prova di prima (solo < 200 ms) dava verde."""
from comune_base import verdetto, LIMITE, RAPPORTO
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
def caso(nome, nuove, vecchie, verde, parola):
    v, m = verdetto(nuove, vecchie); ok(v is verde and parola in m, '%s: %s, «%s»' % (nome, 'verde' if v else 'rosso', m))
ok((LIMITE, RAPPORTO) == (200, 1.25), 'limite 200 ms e rapporto 1,25: si cambiano solo con una decisione scritta in CONSTRAINTS.md')
caso('stesso codice, macchina libera', [146], [144], True, '1.01')
caso('app +45 ms, sotto i 200', [167], [120.5], False, 'RALLENTAMENTO')
caso('app +45 ms, il caso più piccolo misurato', [165], [129], False, 'RALLENTAMENTO')
caso('stesso codice, macchina lenta', [255], [240.5], False, 'macchina lenta, misura non valida')
caso('lenta la macchina e anche l’app', [330], [240], False, 'RALLENTAMENTO')
caso('la goccia: poco più della base, ma oltre il limite', [205], [190], False, 'oltre il limite')
caso('proprio 200', [200], [199], False, 'oltre il limite')
caso('rapporto proprio 1,25', [150], [120], True, '1.25')
caso('una pagina lentissima non decide', [140, 142, 900, 141, 139], [138, 141, 140, 142, 139], True, '1.01')
caso('senza base, sotto', [150], [], True, 'senza base'); caso('senza base, sopra', [227], [], False, 'senza base')
# esempio costruito (non misurato): stesso codice, la macchina rallenta a metà giro. Dividere le due mediane darebbe 1,65: un rallentamento che non c'è
A, B = [110, 112, 114, 190, 192, 194, 196], [109, 111, 113, 115, 191, 193, 195]
ok(sorted(A)[3] / sorted(B)[3] > RAPPORTO, 'l’esempio inganna davvero il rapporto fra le mediane (%.2f)' % (sorted(A)[3] / sorted(B)[3])); caso('macchina che rallenta a metà giro', A, B, True, '1.01')
ok(not any(verdetto([n], [b])[0] for n in range(200, 400, 5) for b in range(60, 400, 5)), 'mai verde da 200 ms in su, qualunque sia la base')
print('\nTUTTO OK' if not err else '\nERRORI: %d' % len(err)); raise SystemExit(1 if err else 0)
