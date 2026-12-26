"""Ponte: i dati ricevuti si segnano come letti solo quando sono sul disco (26/12/2026, dalla ricerca sui messaggi di successo che escono prima della scrittura).
Prima: dati grandi (oltre i 5 MB della copia d'emergenza), app chiusa mentre il disco scrive → persi, e la serie restava segnata come presa: non si rileggeva più.
Nelle due build e nei due versi: PWA che legge una serie di Claude, artefatto che legge i dati della PWA.
1. chiusa a metà scrittura → alla riapertura si rilegge: 0 persi, 0 doppi; 2. chiusa appena esce «Da Claude…» / «Dalla PWA…» → 0 persi; 3. riletta senza novità → 0 doppi e niente messaggio;
4. disco che rifiuta (memoria piena) → non segnata, il messaggio dice che non è salvata e non che è arrivata; liberata la memoria, si rilegge e arriva tutto.
Appunti di biologia (italiano) e di economia (inglese). Drive finto, niente rete."""
import os, re, subprocess
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attesa
QUI = os.path.dirname(os.path.abspath(__file__)); RAD = os.path.join(QUI, '..'); err = []
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
s1, PWA = servi(os.path.join(RAD, 'dist')); s2, ART = servi(os.path.join(RAD, 'dist-artefatto'))
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
N = 300   # da 20 KB: 6 MB
FINTO = """art => { const T = 1766700000000, recs = Array.from({ length: %d }, (_, i) => ({ id: 'pz-' + i, type: 'appunto', updatedAt: T + i, creato: '2026-12-25', titolo: (i %% 2 ? 'Cellula ' : 'Supply and demand ') + i, testo: (i %% 2 ? 'La membrana. ' : 'The market. ').repeat(1600).slice(0, 20000) }));
  const nome = art ? 'dati.p1.json' : 'claude.aaa-1.p1.json', f = { formato: art ? 'imc-ponte-1' : 'imc-ponte-claude-1', schemaVersion: 1, serie: 'aaa-1', salvatoIl: '2026-12-25T20:00:00.000Z', parte: 0, parti: 1, da: 0, records: recs, uniti: [] };
  const D = { ...Drive, sottocartella: async () => 'c1', elencaTutti: async () => [{ id: 'f1', name: nome }], idCartella: () => 'x' }; Drive.per = () => D; Drive.elencaTutti = async () => []; Drive.cerca = async q => nome.startsWith(q) ? [{ id: 'f1', name: nome, modifiedTime: 'm1', parents: ['c1'] }] : [];
  Drive.scaricaTesto = async () => JSON.stringify(f); }""" % N
# ogni scrittura resta aperta `ms`: ricaricando, il browser la butta davvero
LENTA = """ms => { const tx0 = IDBDatabase.prototype.transaction; IDBDatabase.prototype.transaction = function (st, modo, ...a) { const t = tx0.call(this, st, modo, ...a);
  if (modo === 'readwrite') { const s = t.objectStore([].concat(typeof st === 'string' ? st : [...st])[0]), z = Date.now(), gira = () => { if (Date.now() - z < ms) try { s.count().onsuccess = gira; } catch (_) {} }; gira(); } return t; }; }"""
PIENA = "() => { window.__piena = true; const pu = IDBObjectStore.prototype.put; IDBObjectStore.prototype.put = function (...a) { if (__piena) throw new DOMException('piena', 'QuotaExceededError'); return pu.apply(this, a); }; }"
# gli avvisi si tolgono da soli: si tengono tutti
DETTI = "() => { window.__detti = []; const a = avviso; window.avviso = (m, ...r) => { __detti.push(String(m)); return a(m, ...r); }; }"
QUANTI = "() => Stato.esporta().filter(r => r.id.startsWith('pz-') && !r.deleted).length"
TITOLI = "() => { const t = Stato.tutti('appunto').map(a => a.titolo); return t.length - new Set(t).size; }"
with sync_playwright() as p:
    b = p.chromium.launch()
    for art in (False, True):
        chi = 'artefatto ← PWA' if art else 'PWA ← Claude'; LEGGI = '() => { window.__fine = 0; void Ponte.' + ('daPwa(false)' if art else 'forse()') + '.finally(() => { __fine = 1; }); }'; dice = 'Dalla PWA' if art else 'Da Claude'
        SEGNATA = "() => (localStorage.getItem('%s') || '').includes('%s')" % (('imc-ponte-letto', 'f1') if art else ('imc-ponte-c', 'aaa-1'))
        def nuova():
            ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); pg = ctx.new_page(); pg.er = []; pg.on('pageerror', lambda e: pg.er.append(str(e)))
            pg.goto(ruolo_url(ART + 'index.html', 'owner') if art else ruolo_url(PWA + 'index.html', 'owner')); return pronta(pg)
        def pronta(pg):
            pg.wait_for_selector('.tabbar'); pg.evaluate("async () => { await caricaFontiDrive(); await caricaChunk('unione.js', () => typeof Riepilogo !== 'undefined'); Object.defineProperty(Drive, 'collegato', { get: () => true, configurable: true }); Object.defineProperty(Drive, 'lettura', { get: () => true, configurable: true }); await Stato.scritto(); }")
            pg.evaluate(FINTO, art); pg.evaluate(DETTI); return pg
        def leggi(pg): pg.evaluate(LEGGI); pg.wait_for_function('() => __fine === 1', timeout=60000); return ' | '.join(pg.evaluate('() => __detti'))
        # 1. chiusa a metà scrittura
        pg = nuova(); pg.evaluate(LENTA, 5000); pg.evaluate(LEGGI); pg.wait_for_function('n => (%s)() === n' % QUANTI, arg=N, timeout=20000)
        ok(not pg.evaluate(SEGNATA) and dice not in ' | '.join(pg.evaluate('() => __detti')), chi + ', disco che sta scrivendo: non ancora segnata come letta, e non dice «%s»' % dice)
        pg.reload(); pronta(pg); resta = pg.evaluate(QUANTI); leggi(pg)
        ok(resta < N, chi + ': la chiusura ha davvero interrotto la scrittura (%d su %d)' % (resta, N))
        ok(pg.evaluate(QUANTI) == N and pg.evaluate(TITOLI) == 0 and pg.evaluate(SEGNATA), chi + ', riaperta: si rilegge, 0 persi e 0 doppi (%d su %d)' % (pg.evaluate(QUANTI), N))
        # 3. riletta senza novità, anche dimenticando che era già letta
        pg.evaluate("() => { __detti.length = 0; localStorage.removeItem('imc-ponte-c'); localStorage.removeItem('imc-ponte-letto'); }"); pg.reload(); pronta(pg); leggi(pg)
        ok(pg.evaluate(QUANTI) == N and pg.evaluate(TITOLI) == 0, chi + ', stessa serie letta due volte: 0 doppi'); ok(not pg.er, chi + ': nessun errore JS %s' % pg.er); pg.context.close()
        # 2. chiusa appena esce il messaggio
        pg = nuova(); pg.evaluate(LENTA, 3000); pg.evaluate(LEGGI); uscito = attesa(lambda: pg.wait_for_function('t => __detti.some(m => m.startsWith(t))', arg=dice, timeout=60000))
        pg.reload(); pronta(pg); ok(uscito and pg.evaluate(QUANTI) == N, chi + ', chiusa appena dice «%s…»: 0 persi (%d su %d)' % (dice, pg.evaluate(QUANTI), N)); pg.context.close()
        # 2b. qui si elimina un appunto appena arrivato mentre il disco scrive ancora: non è un guasto, e resta eliminato
        pg = nuova(); pg.evaluate(LENTA, 2500); pg.evaluate(LEGGI); pg.wait_for_function('n => (%s)() === n' % QUANTI, arg=N, timeout=20000); pg.wait_for_function("() => { window.__passi = (window.__passi || 0) + 1; return __passi > 30; }")
        pg.evaluate("() => eliminaConAnnulla(['pz-7'], 'Appunto eliminato.')"); pg.wait_for_function('() => __fine === 1', timeout=60000); d = ' | '.join(pg.evaluate('() => __detti'))
        ok(dice in d and 'non ancora salvati' not in d + str(pg.evaluate("() => (localStorage.getItem('imc-ponte-cq') || '') + (localStorage.getItem('imc-ponte-r') || '')")) and pg.evaluate(SEGNATA), chi + ', eliminato qui un appunto mentre arrivano: nessun falso allarme (%s)' % d[:150])
        pg.evaluate('async () => { await Stato.scritto(); }'); pg.reload(); pronta(pg); leggi(pg); ok(pg.evaluate(QUANTI) == N - 1 and not pg.er, chi + ', eliminato mentre arrivano: resta eliminato, gli altri ci sono (%d)' % pg.evaluate(QUANTI)); pg.context.close()
        # 4. memoria piena
        pg = nuova(); pg.evaluate(PIENA); d = leggi(pg) + ' | ' + str(pg.evaluate("() => (localStorage.getItem('imc-ponte-cq') || '') + (localStorage.getItem('imc-ponte-r') || '')"))
        ok(not pg.evaluate(SEGNATA), chi + ', memoria piena: non segnata come letta')
        ok(not re.search(dice + r'[ (:]*(\(|:|salvati)', d.replace('Dati da Claude non uniti', '')) and 'ma non ancora salvati' in d, chi + ', memoria piena: messaggio vero (%s)' % d[:170])
        pg.evaluate('() => { window.__piena = false; }'); pg.reload(); pronta(pg); leggi(pg)
        ok(pg.evaluate(QUANTI) == N and pg.evaluate(TITOLI) == 0 and pg.evaluate(SEGNATA), chi + ', memoria liberata: si rilegge e arriva tutto (%d su %d)' % (pg.evaluate(QUANTI), N)); ok(not pg.er, chi + ', memoria piena: nessun errore JS %s' % pg.er); pg.context.close()
    b.close()
s1.shutdown(); s2.shutdown()
print('\nTUTTO OK' if not err else '\n%d FALLITI' % len(err)); raise SystemExit(1 if err else 0)
