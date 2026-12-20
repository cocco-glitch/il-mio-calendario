"""Rilievo 1 della revisione di b6f90df (19/12): un menu «⋯» che non si apre era salvato come lista di stringhe e main()
cadeva su c['nome'] con un TypeError, invece di dire quale menu non si apre. Casi sulla parte pura di inventario.py:
la voce del menu chiuso non è un controllo piccolo, non rompe il conteggio e fa fallire il confronto (le voci del menu spariscono)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inventario as I

err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

bottone = {'tipo': 'button', 'nome': 'Duplica 2 voci', 'w': 120, 'h': 40}
piccolo = {'tipo': 'button', 'nome': 'Chiudi', 'w': 20, 'h': 20}
chiuso = {'tipo': I.MENU_CHIUSO, 'nome': '(il menu non si apre: Timeout 3000ms exceeded)', 'w': 0, 'h': 0}
inv = {'360 · oggi': [bottone, piccolo], '360 · oggi › ⋯ Altre azioni': [chiuso]}
tot, piccoli, firme = I.riassumi(inv)   # prima: TypeError «string indices must be integers»
ok(tot == 3, 'totale dei controlli = 3 (%d)' % tot)
ok(piccoli == ['360 · oggi · Chiudi (20×20)'], 'sotto 24 px solo il vero controllo piccolo, non il menu chiuso (%s)' % piccoli)
rif = {'360 · oggi': ['button | Duplica # voci'], '360 · oggi › ⋯ Altre azioni': ['button | Elimina']}
via = I.spariti(rif, firme)
ok(via == ['360 · oggi › ⋯ Altre azioni → button | Elimina'], 'il menu che non si apre fa sparire le sue voci: il confronto fallisce (%s)' % via)
ok(I.spariti({'360 · oggi': ['button | Duplica # voci']}, firme) == [], 'senza menu nel riferimento nessuna voce sparita')
if err: print('\n'.join('FAIL ' + e for e in err)); raise SystemExit(1)
print('TUTTO OK')
