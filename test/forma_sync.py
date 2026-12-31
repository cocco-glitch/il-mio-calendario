"""R1, seconda verifica di D (23/12/2026): dati che qui non si leggono e una sincronizzazione VERA (Drive finto, due dispositivi), non solo Stato.unisci.
- A: la versione da parte resta anche dopo aver modificato quella sana e fatto più giri di sync; e reimportando un backup che la contiene per prima.
- B: Elimina e «Annulla»: il campo illeggibile torna, qui, sul disco, su Drive e sull'altro dispositivo.
- C: toccando un elemento di una lista, quelli illeggibili restano al loro posto (piano, checklist); anche spostando, aggiungendo, togliendo.
- G: un record da parte di un altro account non finisce nel Drive di chi entra dopo.
- E: ciò che si è scritto in un salvataggio rifiutato resta nel cestino locale; un gruppo con un rifiuto non dice «salvato», ma gli altri si salvano. WEEKLY non è segnalato come illeggibile.
Uso: python3 test/forma_sync.py"""
import http.server, json, os, socketserver, sys, threading
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drive_finto import Drive, MAIL, dispositivo, a_mano, sync, tutto_su
from comune import attendi_async
DIST = os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist'); err = []
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s, *a, **k): super().__init__(*a, directory=DIST, **k)
    def log_message(s, *a): pass
srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), H); srv.daemon_threads = True; threading.Thread(target=srv.serve_forever, daemon=True).start(); base = 'http://127.0.0.1:%d/' % srv.server_address[1]
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
SU = "id => Stato.esportaTutto().find(r => r.id === id)"; DISCO = "async id => { await Stato.scritto(); return (await DB.apri()).find(r => r.id === id); }"; UN = 'l => { Stato.unisci(l); }'
CESTINO = "() => (async () => { const c = (await CopieLocali.elenco()).find(c => c.tipo === 'cestino'); return c ? JSON.stringify(await CopieLocali.leggi(c.k)) : ''; })()"
with sync_playwright() as p:
    b = p.chromium.launch()
    def nuovo(d):
        x = dispositivo(b, base, d); a_mano(x); sync(x); tutto_su(x); return x
    d = Drive(); a = nuovo(d); c = nuovo(d); T = a.evaluate('() => Date.now()'); oggi = a.evaluate('() => ymd(new Date())')
    # A: su Drive la 9000 (T) che qui non si legge, qui la sana più vecchia
    a.evaluate(UN, [{'id': 'z', 'type': 'esame', 'updatedAt': T - 9000, 'nome': 'sana', 'data': '2027-01-11'}, {'id': 'z', 'type': 'esame', 'updatedAt': T - 1000, 'nome': 'nuova forma', 'quando': {'giorno': 11}}]); tutto_su(a)
    ok(d.record()['z']['nome'] == 'nuova forma', 'A su Drive va la più nuova, anche se qui non si legge'); a.evaluate("async () => { const r = Stato.prendi('z'); r.nome = 'mia'; await Stato.salva(r); }")
    for _ in range(3): sync(a); sync(c)
    a.reload(); a.wait_for_selector('.tabbar'); a_mano(a); sync(a); sync(a)
    ok(d.record()['z']['nome'] == 'mia' and a.evaluate("() => Stato.superate().map(r => r.da.nome)") == ['nuova forma'] and a.evaluate(DISCO, 'parte:z'), 'A modificata qui, tre giri di sync e riapertura: la versione da parte c\'è ancora')
    f = a.evaluate("() => Stato.superate().concat(Stato.esportaTutto().filter(r => r.id === 'z'))"); k = nuovo(Drive()); k.evaluate(UN, f); sync(k); sync(k); ok(k.evaluate("() => [Stato.prendi('z').nome, Stato.superate().map(r => r.da.nome)]") == ['mia', ['nuova forma']], 'A backup con la versione da parte per prima: tornano tutte e due e restano'); k.context.close()
    # B e C
    voci = [{'k': 'Z1.1', 't': 'Uno', 'min': 30}, {'t': 'Riposo'}, {'k': 'Z1.2', 't': 'Due', 'min': 30}]; lista = [{'id': '1', 'testo': 'uova', 'fatto': False}, 'pane', {'id': '2', 'testo': 'latte', 'fatto': False}]
    a.evaluate(UN, [{'id': 'ev', 'type': 'evento', 'updatedAt': T, 'titolo': 'Corsa', 'inizio': oggi + 'T09:00', 'fine': oggi + 'T10:00', 'rrule': {'freq': 'H', 'interval': 2}, 'checklist': lista}, {'id': 'ew', 'type': 'evento', 'updatedAt': T, 'titolo': 'Nuoto', 'inizio': oggi + 'T09:00', 'fine': oggi + 'T10:00', 'rrule': {'freq': 'WEEKLY', 'interval': 1}},
        {'id': 'pk-pp', 'type': 'pacchetto', 'updatedAt': T, 'contenuto': {'formato': 'pacchetto-studio', 'tipo': 'piano', 'id': 'pp', 'titolo': 'P', 'aggiornato': oggi, 'proprio': True, 'giorniTeoria': 1, 'giorni': [{'data': oggi, 'voci': voci}, {'voci': []}, {'data': '2030-01-02', 'voci': []}]}}]); tutto_su(a); sync(c)
    ok(a.evaluate("() => { const l = JSON.stringify(Registro.errori()); return /Corsa/.test(l) && !/Nuoto/.test(l); }"), 'E WEEKLY si legge e non è segnalato')
    a.evaluate("async () => { const e = Stato.prendi('ev'), copia = JSON.parse(JSON.stringify(e)); Stato.elimina('ev'); await Stato.scritto(); delete copia.deleted; await Stato.salva(copia, true); }"); tutto_su(a); sync(c)
    ok(all(r and r['rrule'] == {'freq': 'H', 'interval': 2} and r['checklist'] == lista and not r.get('deleted') for r in (a.evaluate(SU, 'ev'), a.evaluate(DISCO, 'ev'), d.record()['ev'], c.evaluate(SU, 'ev'))), 'B Elimina e «Annulla»: ripetizione e lista tornano intere, qui, sul disco, su Drive e di là')
    a.evaluate("async () => { const e = Stato.prendi('ev'); e.checklist[1].fatto = true; await Stato.salva(e); const r = Stato.prendi('pk-pp'); r.contenuto.giorni[0].voci[1].min = 45; await Stato.salva(r); }"); tutto_su(a); sync(c)
    ok(d.record()['ev']['checklist'] == [lista[0], 'pane', {**lista[2], 'fatto': True}] and c.evaluate(SU, 'ev')['checklist'][1] == 'pane', 'C spuntato «latte»: «pane» resta al suo posto')
    g = d.record()['pk-pp']['contenuto']['giorni']; ok(g[0]['voci'] == [voci[0], voci[1], {**voci[2], 'min': 45}] and len(g) == 3 and g[1] == {'voci': []}, 'C cambiata una voce del piano: «Riposo» e il giorno senza data restano dov\'erano')
    a.evaluate("async () => { const e = Stato.prendi('ev'); e.checklist = [{ id: '3', testo: 'sale', fatto: false }, e.checklist[1], e.checklist[0]]; await Stato.salva(e); }"); ok([x if isinstance(x, str) else x['testo'] for x in a.evaluate(SU, 'ev')['checklist']] == ['sale', 'latte', 'uova', 'pane'], 'C aggiunto e spostato: l\'elemento illeggibile segue il suo vicino')
    a.evaluate("async () => { const e = Stato.prendi('ev'); e.checklist = []; await Stato.salva(e); }"); ok(a.evaluate(SU, 'ev')['checklist'] == ['pane'], 'C tolti tutti quelli visibili: resta quello che non si vedeva')
    ok('uova' not in a.evaluate(CESTINO), 'C niente finisce nel cestino se niente di illeggibile si perde'); a.evaluate("async () => { const e = Stato.prendi('ev'); e.rrule = { freq: 'D', interval: 1 }; await Stato.salva(e); }"); attendi_async(a, "async () => await (" + CESTINO + ")().then(t => t.includes('\"H\"'))", timeout=6000); ok(a.evaluate(SU, 'ev')['rrule']['freq'] == 'D', 'C messa una ripetizione nuova: vale quella, la vecchia è nel cestino locale')
    # E
    r = a.evaluate("async () => { await Stato.salva({ id: 'e1', type: 'esame', updatedAt: 0, nome: 'Fisica', data: '2027-01-11' }); return Stato.atomico(() => { Stato.salva({ id: 'n1', type: 'appunto', updatedAt: 0, titolo: 'buono', testo: 'x' }); const e = Stato.prendi('e1'); void Stato.salva({ ...e, nome: 'Fisica scritta a mano', data: undefined }).catch(() => 0); }).then(() => 'salvato', e => e.message); }")
    ok('manca «data»' in r and a.evaluate(DISCO, 'n1') and a.evaluate("() => Stato.prendi('e1').nome") == 'Fisica', 'E un gruppo con un rifiuto non dice «salvato», gli altri si salvano (%s)' % r); attendi_async(a, "async () => await (" + CESTINO + ")().then(t => t.includes('Fisica scritta a mano'))", timeout=6000); ok(not (a.errori + c.errori), 'nessun errore di pagina %s' % (a.errori + c.errori)[:2]); a.context.close(); c.context.close()
    # terza verifica di D: il cestino locale tiene più versioni dello stesso record
    x = nuovo(Drive()); LEGGI = "async id => { const c = (await CopieLocali.elenco()).find(c => c.tipo === 'cestino'); return c ? (await CopieLocali.leggi(c.k)).filter(r => r.id === id) : []; }"
    x.evaluate(UN, [{'id': 'q', 'type': 'esame', 'updatedAt': T - 1000, 'nome': 'da parte', 'quando': 1}, {'id': 'q', 'type': 'esame', 'updatedAt': T - 500, 'nome': 'sana', 'data': '2027-01-11'}])
    x.evaluate("async () => { const r = Stato.prendi('q'); await Stato.salva({ ...r, nome: 'rifiutata', data: undefined }).catch(() => 0); const w = (await DB.apri()).find(r => r.id === 'parte:q'); w.dal = Date.now() - 31 * 864e5; await DB.salva([w]); }"); attendi_async(x, "async () => await (" + LEGGI + ")('q').then(l => l.length === 1)")
    x.reload(); x.wait_for_selector('.tabbar'); a_mano(x); attendi_async(x, "async () => await (async () => !(await DB.apri()).some(r => r.id === 'parte:q'))()", timeout=8000); l = x.evaluate(LEGGI, 'q'); ok(sorted(r['nome'] for r in l) == ['da parte', 'rifiutata'] and all(r['entrato'] > T - 1000 for r in l), '2a alla scadenza la versione da parte è davvero nel cestino, accanto a quella rifiutata, con la data d\'ingresso (%s)' % [r['nome'] for r in l])
    x.evaluate(UN, [{'id': 'eh', 'type': 'evento', 'updatedAt': T, 'titolo': 'Corsa', 'inizio': oggi + 'T09:00', 'fine': oggi + 'T10:00', 'rrule': {'freq': 'H'}}]); x.evaluate("async () => { const r = Stato.prendi('eh'); await Stato.salva({ ...r, inizio: undefined }).catch(() => 0); const e = Stato.prendi('eh'); e.rrule = { freq: 'D', interval: 1 }; await Stato.salva(e); }")
    attendi_async(x, "async () => await (" + LEGGI + ")('eh').then(l => l.length === 2)", timeout=6000); ok('H' in [r.get('rrule', {}).get('freq') for r in x.evaluate(LEGGI, 'eh')], '2b modifica rifiutata, poi ripetizione nuova: l\'originale è ancora nel cestino')
    x.evaluate("async () => { await Promise.all([1, 2, 3, 4, 5].map(n => CopieLocali.cestino([{ id: 'v', type: 'appunto', updatedAt: n, titolo: 'v' + n }], true))); }"); ok([r['titolo'] for r in sorted(x.evaluate(LEGGI, 'v'), key=lambda r: r['updatedAt'])] == ['v3', 'v4', 'v5'] and len(x.evaluate(LEGGI, 'eh')) == 2, '2 cinque scritture insieme: restano le ultime 3 di quel record, gli altri non si perdono')
    # 27/12: su una macchina veloce due scritture cadono nello stesso millisecondo, e usciva la versione sbagliata. Orologio fermo, poi un giorno avanti (data futura già salvata), poi di nuovo adesso: conta l'ordine d'arrivo
    si = x.evaluate("async () => { const vero = Date.now, t = vero(), r = []; try { for (const [o, l] of [[t, [1, 2, 3, 4, 5]], [t + 864e5, [6]], [t - 36e5, [7, 8]]]) { Date.now = () => o; r.push(...await Promise.all(l.map(n => CopieLocali.cestino([{ id: 'vf', type: 'appunto', updatedAt: n, titolo: 'f' + n }], true)))); } r.push(await CopieLocali.cestino([1, 2, 3].map(n => ({ id: 'vg', type: 'appunto', updatedAt: n, titolo: 'g' + n })), true), await CopieLocali.cestino([{ id: 'vg', type: 'appunto', updatedAt: 4, titolo: 'g4' }], true)); } finally { Date.now = vero; } return r; }")
    l = [[r['titolo'] for r in sorted(x.evaluate(LEGGI, i), key=lambda r: r['updatedAt'])] for i in ('vf', 'vg')]; ok(l == [['f6', 'f7', 'f8'], ['g2', 'g3', 'g4']] and si == [True] * 10, '2 stesso millisecondo, orologio avanti e poi indietro: restano le ultime 3 arrivate (%s, %s)' % (l, si))
    ok(max(r['entrato'] for r in x.evaluate(LEGGI, 'vg')) < T + 36e5, '2 la data futura di un record non passa agli altri')
    y = x.evaluate("async () => { const c = (await CopieLocali.elenco()).find(c => c.tipo === 'cestino'); return (await CopieLocali.daRipristinare(c))[0].filter(r => r.id === 'v'); }"); ok(y == [{'id': 'v', 'type': 'appunto', 'updatedAt': 5, 'titolo': 'v5', 'deleted': False}], '2 dal cestino si rimette la più recente, senza campi del cestino')
    x.evaluate(UN, [{'id': 'pk-s', 'type': 'pacchetto', 'updatedAt': T, 'contenuto': {'formato': 'pacchetto-studio', 'tipo': 'piano', 'id': 's', 'titolo': 'P', 'aggiornato': oggi, 'proprio': True, 'giorniTeoria': 1, 'giorni': [{'data': oggi, 'voci': [{'k': 'A', 't': 7}, {'k': 'B', 't': 'b'}]}]}}, {'id': 'in', 'type': 'innesto', 'updatedAt': T, 'k': 'Z1.2', 'cod': 'Z', 'data': oggi, 'nome': 'Z', 'titolo': 'I', 'sub': {'n': '1', 'k': 'Z1.2', 'titolo': 'S', 'microstep': [{'n': 'M', 'schede': [{'id': 'A', 'titolo': 'a', 'pagine': {'x': 1}}]}]}, 'ripassi': []}])
    x.evaluate("async () => { const r = Stato.prendi('in'); r.sub.microstep[0].schede = [{ id: 'NUOVO', titolo: 'n' }]; await Stato.salva(r); }"); s = x.evaluate(SU, 'in')['sub']['microstep'][0]['schede']; ok(s == [{'id': 'NUOVO', 'titolo': 'n'}], '3 un elemento sostituito da un altro non eredita i campi illeggibili del vecchio (%s)' % s); x.context.close()
    # G: dispositivo senza account riconosciuto con un record da parte di un altro
    d = Drive(); x = dispositivo(b, base, d); a_mano(x); x.evaluate(UN, [{'id': 'segreto', 'type': 'esame', 'updatedAt': T, 'nome': 'di un altro', 'acc': 'altro@example.com'}, {'id': 'mio', 'type': 'esame', 'updatedAt': T, 'nome': 'mio', 'acc': MAIL}]); sync(x); tutto_su(x)
    ok('segreto' not in d.record() and 'mio' in d.record() and not x.evaluate(DISCO, 'parte:segreto'), 'G il record da parte di un altro account non va su questo Drive e non resta qui; il mio sì'); x.context.close(); b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
