"""U-027 tappa C1: a fine sessione di «Studia ora» i minuti vanno a ciascuna voce secondo il tempo passato su di essa
(VoceSessione.sec di questa sessione), non tutti alla prima. Un blocco di timer = un record «sessione» per voce, col totale
del timer invariato; i blocchi dopo contano solo i secondi nuovi; i secondi ereditati da una sessione precedente
(secondiIniziali) non si contano due volte; le voci senza argomento vanno nella materia della sessione (ambito).
Rosso prima: un solo record da 30 min sulla prima voce."""
import os, json
from playwright.sync_api import sync_playwright
from comune import servi

srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

PREPARA = """([voci, ambito, minuti]) => { const ora = Date.now();
  Stato.salva({ id: 'sor-u027', type: 'sessioneora', updatedAt: 0, inizio: ora - minuti * 60000, minuti, obiettivo: 'auto', voci, ...(ambito ? { ambito } : {}) }, true);
  localStorage.setItem('imc-timer', JSON.stringify({ inizio: ora - minuti * 60000, durata: 50, fase: 'studio', m: 'BIO', k: voci[0].k, titolo: 'Studia ora', sessioneOra: 'sor-u027' }));
  const n = Stato.tutti('sessione').filter(s => !s.deleted).length; Timer.ferma(); return n; }"""
NUOVE = "n => Stato.tutti('sessione').filter(s => !s.deleted).length > n"   # i minuti per voce si scrivono dopo aver caricato il motore
def chiudi(pg, *a):
    pg.wait_for_function(NUOVE, arg=pg.evaluate(PREPARA, list(a)), timeout=10000)
SESSIONI = """() => Stato.tutti('sessione').filter(s => !s.deleted).map(s => [s.k || null, s.m || null, s.minuti]).sort((a, b) => String(a[0]).localeCompare(String(b[0])))"""
PULISCI = """() => { for (const s of Stato.tutti('sessione')) Stato.salva({ ...s, deleted: true, updatedAt: Date.now() }, true); return Stato.scritto(); }"""

V = lambda k, sec, **o: {'tipo': 'piano', 'titolo': 'Voce ' + str(k), 'sotto': '', 'min': 10, **({'k': k} if k else {}), 'sec': sec, **o}

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 360, 'height': 800}); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_function("() => typeof Timer !== 'undefined' && typeof Stato !== 'undefined'")

    # 1) tre voci con 10, 15 e 5 minuti, timer da 30: tre record 10/15/5, materia dalla chiave (anche quella del piano AI)
    chiudi(pg, [V('BIO1.1', 600), V('CHI~ai1~U3~L1', 900), V('BIO2.4', 300)], None, 30)
    s = pg.evaluate(SESSIONI)
    ok(s == [['BIO1.1', 'BIO', 10], ['BIO2.4', 'BIO', 5], ['CHI~ai1~U3~L1', 'CHI', 15]], 'un record per voce coi suoi minuti (%s)' % s)
    ok(sum(x[2] for x in s) == 30, 'totale uguale al timer (30)')
    pg.evaluate(PULISCI)

    # 2) secondo blocco della stessa sessione: contano solo i secondi nuovi (prima 10/15/5 accreditati, ora 10/25/15)
    chiudi(pg, [V('BIO1.1', 600), V('CHI~ai1~U3~L1', 900), V('BIO2.4', 300)], None, 30)
    chiudi(pg, [V('BIO1.1', 600), V('CHI~ai1~U3~L1', 1500), V('BIO2.4', 900)], None, 20)
    s = pg.evaluate(SESSIONI)
    tot = {}
    for k, m, n in s: tot[k] = tot.get(k, 0) + n
    ok(tot == {'BIO1.1': 10, 'CHI~ai1~U3~L1': 25, 'BIO2.4': 15}, 'secondo blocco: solo il tempo nuovo, per voce (%s)' % tot)
    pg.evaluate(PULISCI)

    # 3) voce ereditata da una sessione precedente (secondiIniziali 600 già contati là) + voce senza argomento → materia della sessione
    chiudi(pg, [V('BIO1.1', 1200, secondiIniziali=600), V(None, 600, tipo='carte')], {'materia': 'BIO'}, 20)
    s = pg.evaluate(SESSIONI)
    ok(s == [['BIO1.1', 'BIO', 10], [None, 'BIO', 10]], 'secondi ereditati non ricontati; voce senza argomento nella materia della sessione (%s)' % s)
    pg.evaluate(PULISCI)

    # 4) nessuna voce misurata (sessione appena aperta): come prima, tutto alla voce del timer
    chiudi(pg, [V('BIO1.1', 0), V('BIO2.4', 0)], None, 12)
    s = pg.evaluate(SESSIONI)
    ok(s == [['BIO1.1', 'BIO', 12]], 'senza secondi misurati: un record sulla voce del timer (%s)' % s)
    pg.evaluate(PULISCI)

    # 5) timer senza «Studia ora»: invariato
    pg.evaluate("""() => { localStorage.setItem('imc-timer', JSON.stringify({ inizio: Date.now() - 25 * 60000, durata: 50, fase: 'studio', m: 'FIS', k: 'FIS3.1', titolo: 'x' })); Timer.ferma(); return Stato.scritto(); }""")
    s = pg.evaluate(SESSIONI)
    ok(s == [['FIS3.1', 'FIS', 25]], 'timer normale invariato (%s)' % s)
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()

print('U-027 C1: %d controlli falliti' % len(err) if err else 'TUTTO OK U-027 C1')
raise SystemExit(1 if err else 0)
