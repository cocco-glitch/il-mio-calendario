"""16/12 notte (richiesta dell'utente): automazione «mascotte aggiornata» (regola in AGENTS.md).
Wind conosce l'app dalla guida (Aiuti.guida = voci di ELENCO + NOVITA di src/su-richiesta/07-aiuti.ts), che entra nel suo
prompt di sistema; senza chiave risponde a «cosa c'è di nuovo?» con Aiuti.novita(). Questo cricchetto (statico, 0 s) fa sì
che a ogni intervento la mascotte sappia cosa è cambiato:
  1. ogni voce di ELENCO che non era in BASE (le voci al 16/12) deve comparire in una riga di NOVITA;
  2. ogni riga di NOVITA ha data AAAA-MM-GG, testo di 40–200 caratteri e voci che esistono in ELENCO;
  3. le righe vanno dalla più nuova alla più vecchia, e la più nuova non è nel futuro.
19/12 (scelta dell'utente): in NOVITA restano al più 12 righe (le sole che l'app usa, `NOVITA.slice(0, 12)`); la più vecchia passa in
test/novita_archivio.json, fuori dall'app. I controlli 1–3 valgono su NOVITA + archivio, letti come un'unica lista.
Una funzione cambiata senza voce nuova si annuncia lo stesso: riga in NOVITA con l'id della voce aggiornata (es. 'pianoazioni').
Uso: python3 test/mascotte_novita.py"""
import datetime, json, os, re, sys
QUI = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(QUI, '..', 'src', 'su-richiesta', '07-aiuti.ts'), encoding='utf-8').read()
# voci di ELENCO al 16/12/2026, prima della regola: non chiedono una riga (si annunciano solo quando cambiano)
BASE = set('''mascotte lezione adesso oggipiega pianoazioni progpiega bibleggi bibestrai bibargomenti bibripara mappalibro mappapagina
mapparevisione mapparicostruisci mappe apcomandi mappelista mappasposta mappamano ascolta bibviste apstrumenti manobarra manopenna
persgruppi setpiega setcat barra claude-legge modoesame ripianifica ritorno step quizstrumenti perche pianoaltro crea studioaltro
codarivedere chiaviai evaltri restringi paiavanzate apmodello altreopzioni lungoevento lungotask lungopiu lungomese lungoindice
lungolibro lungoappunto lungoquiz lungoquizvoce lungoschedaquiz lungocerca lungodomanda motoreclaude profilo cqlaltre lungoleggi
lungoesame'''.split())
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

elenco = s[s.index('const ELENCO'):s.index('const NOVITA')] if 'const NOVITA' in s else ''
ids = re.findall(r"\{ id: '([a-z0-9_-]+)'", elenco)
ok(len(ids) >= len(BASE), 'ELENCO letto: %d voci' % len(ids))
blocco = s[s.index('const NOVITA'):s.index('];', s.index('const NOVITA'))] if 'const NOVITA' in s else ''
righe = re.findall(r"\['(\d{4}-\d{2}-\d{2})', '((?:[^'\\]|\\.)*)', \[([^\]]*)\]\]", blocco)
ok(len(righe) >= 1, 'NOVITA letta: %d righe' % len(righe))
ok(len(righe) <= 12, 'NOVITA: al più 12 righe (%d); le più vecchie vanno in test/novita_archivio.json' % len(righe))
archivio = json.load(open(os.path.join(QUI, 'novita_archivio.json'), encoding='utf-8'))
ok(all(isinstance(r, list) and len(r) == 3 for r in archivio), 'archivio letto: %d righe [data, testo, [voci]]' % len(archivio))
righe += [(d, t, ', '.join("'%s'" % x for x in v)) for d, t, v in archivio]
annunciate = set()
for d, t, v in righe:
    voci = re.findall(r"'([a-z0-9_-]+)'", v); annunciate |= set(voci)
    ok(40 <= len(t) <= 200, 'riga del %s: testo di %d caratteri (40–200)' % (d, len(t)))
    ok(voci and all(x in ids for x in voci), 'riga del %s: voci %s esistono in ELENCO' % (d, voci))
date = [d for d, _, _ in righe]
ok(date == sorted(date, reverse=True), 'righe dalla più nuova alla più vecchia (NOVITA, poi archivio)')
ok(not date or date[0] <= (datetime.date.today() + datetime.timedelta(days=1)).isoformat(), 'la più nuova non è nel futuro (%s)' % (date[:1]))
nuove = [x for x in ids if x not in BASE]
senza = [x for x in nuove if x not in annunciate]
ok(not senza, 'ogni voce nuova di ELENCO ha la sua riga in NOVITA (nuove: %s; senza riga: %s)' % (nuove, senza))
ok('novita()' in s and 'NOVITÀ' in s, 'la guida di Wind (Aiuti.guida) contiene le novità')
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err)); sys.exit(1 if err else 0)
