"""Prova di soglie.html su dati FINTI con verità nota (iPad simulato, 820×1180, tocco). Uso: python3 prova_soglie.py"""
import json, os, random, subprocess, sys, tempfile
from playwright.sync_api import sync_playwright
QUI = os.path.dirname(os.path.abspath(__file__)); T = tempfile.mkdtemp(); H = os.path.join(T, 'soglie.html'); err = []
subprocess.run(['node', os.path.join(QUI, 'crea_soglie.mjs'), H], check=True, capture_output=True)
def ok(c, m): print(('  ok  ' if c else ' FAIL ') + m); err.extend([] if c else [m])
def g(n): import datetime; return (datetime.date(2026, 9, 1) + datetime.timedelta(days=n)).isoformat()
def rec(i, ver, **k): return {'id': 'mem-con-%s' % i, 'type': 'memoria', 'er': 'con:s|%s' % i, 'updatedAt': 1, 'etichetta': 'SEGRETO concetto', 'sk': 's', 'ver': ver, 'n': 99, 's': 1, **k}
def finti(p, n, seme):   # tre verifiche tutte giuste (giorni 0, 2, 6), poi al giorno 14 ogni risposta è giusta con probabilità p
    r = random.Random(seme); return [rec(i, [[g(0), 4, 4, 0], [g(2), 4, 4, 0], [g(6), 4, 4, 0], [g(14), sum(r.random() < p for _ in range(4)), 4, 0]]) for i in range(n)]
with sync_playwright() as pw:
    b = pw.chromium.launch(); c = b.new_context(viewport={'width': 820, 'height': 1180}, has_touch=True); pg = c.new_page(); pe, rete = [], []
    pg.on('pageerror', lambda e: pe.append(str(e))); pg.on('request', lambda r: rete.append(r.url) if r.url.startswith('http') else None); pg.goto('file://' + H)
    def leggi(recs, grezzo=None):
        f = os.path.join(T, 'b.json'); open(f, 'w').write(grezzo if grezzo is not None else json.dumps({'formato': 'il-mio-calendario', 'versione': 2, 'records': recs})); pg.evaluate("() => { document.getElementById('o').textContent = ''; document.getElementById('f').value = ''; }")
        pg.set_input_files('#f', f); pg.wait_for_function("() => /Esito|Non riesco/.test(document.getElementById('o').textContent)"); return pg.inner_text('#o')
    t = leggi(finti(.95, 80, 1)); ok('Esito: PASSA' in t, 'chi sa davvero (95%): passa\n' + t)
    ok('SEGRETO' not in pg.content(), 'nella pagina nessun titolo di concetto')
    # lo stato «prima» è quello dell'app: a mano, giorno 2 = un solo giorno di verifica (da consolidare); giorni 6 e 14 = in consolidamento → 2 verifiche × 4 domande × 80
    ok('640 risposte, 80 concetti' in t.split('Forse lo sai')[1].split('\n')[0], 'conta giusta: 640 risposte «forse lo sai»')
    t = leggi([rec(i, [[g(0), 4, 4, 0], [g(2), 4, 4, 0], [g(9), 0 if i % 2 else 4, 4, 0]]) for i in range(80)]); ok('Esito: NON PASSA' in t and '50% giuste' in t, 'chi sbaglia metà: non passa')
    t = leggi(finti(.95, 3, 2)); ok('NON DECIDE: meno di 20' in t, 'tre concetti, anche tutti giusti, non bastano')
    t = leggi(finti(.82, 20, 5)); print('      20 concetti all’82%:', t.split('\n')[0], '|', t.split('Forse lo sai')[1].split('\n')[0])
    v = pg.evaluate("""() => { let m; for (const [d, n] of [['2026-09-01', 3], ['2026-09-05', 4], ['2026-09-20', 2]]) m = Concetti.aggiorna(m, { id: 'mem-con-v', chiave: 's|v', sk: 's', etichetta: 'v', ripiego: false }, Array.from({ length: 4 }, (_, i) => ({ ok: i < n })), d); return m; }""")
    t = leggi([{**v, 'updatedAt': 1}, {**v, 'id': 'mem-con-w', 'updatedAt': 1, 's': v['s'] * 2}]); ok('rifatta uguale all’app: 1 su 2' in t, 'riconosce la storia rifatta uguale e quella diversa')
    t = leggi([rec(1, [[g(0), 4, 4, 0], [g(2), 4, 4, 0], [g(6), 4, 4, 0]])]); ok('NON DECIDE' in t, 'un concetto con 4 risposte giuste non basta: ' + t.split('\n')[0])
    t = leggi([]); ok('NON DECIDE' in t and 'Concetti verificati: 0' in t, 'backup vuoto: lo dice')
    base = finti(.95, 40, 3); t1 = leggi(base); t2 = leggi(base + [{**r, 'updatedAt': 0, 'ver': [[g(0), 0, 4, 0], [g(3), 0, 4, 0]]} for r in base] + [{**r, 'id': r['id'] + 'x', 'deleted': True} for r in base] + [{**r, 'id': r['id'] + 'y', 'ripiego': True} for r in base]); ok(t1 == t2, 'versioni superate, record eliminati e ripieghi non contano')
    ok('Non riesco a leggere' in leggi([], '{rotto') and 'non è un backup' in leggi([], '{"a":1}'), 'file sbagliato: lo dice')
    ok(not rete and not pe, 'nessuna richiesta di rete, nessun errore %s %s' % (rete, pe)); ok(pg.evaluate("() => fetch('https://example.com').then(() => 'passa', () => 'bloccata')") == 'bloccata', 'la rete è bloccata dalla pagina stessa')
    b.close()
print('TUTTO OK' if not err else '%d FALLITI' % len(err)); sys.exit(1 if err else 0)
