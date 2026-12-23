"""22/12/2026, caccia ai difetti, C-9, C-10 e C-11: le copie di sicurezza.
- C-9: la copia del giorno su Drive che non riesce (spazio pieno) si dice con le parole giuste e non ferma la sincronizzazione;
- C-10: un dispositivo vuoto non scrive copie; dopo un archivio perso, 9 giorni di copie quasi vuote non buttano via quella piena;
- C-11: se la copia del cestino si annulla a fine transazione, le lapidi non si alleggeriscono e il contenuto resta; se riesce, come prima.
Simulati: Google e Drive (test/drive_finto.py), i giorni che passano, la transazione annullata. Dati inventati."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo, sync, tutto_su, a_mano, crea, cambia
srv, base = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
avvisi = lambda pg: pg.evaluate("() => [...document.querySelectorAll('.avviso')].map(x => x.textContent).join('|')")
with sync_playwright() as p:
    b = p.chromium.launch(); d = Drive(); a = dispositivo(b, base, d); a_mano(a); crea(a, 'm', 'uno'); tutto_su(a)
    prove = []
    pieno = lambda m, u, x: prove.append(1) or (403, '{"error":{"code":403,"message":"The user\'s Drive storage quota has been exceeded."}}') if u.startswith('/upload/') and '"name":"dati-2' in x.replace(' ', '')[:300] else None
    for k in [k for k, x in d.f.items() if x['name'].startswith('dati-2')]: del d.f[k]   # la copia di oggi è ancora da fare
    d.prima = pieno; a.evaluate("() => localStorage.setItem('imc-ultimoBackup', '\"2026-01-01\"')"); a.reload(); a.wait_for_selector('.tabbar'); a.wait_for_function("() => Drive.stato.sync === 'ok'", timeout=20000); a_mano(a)
    cambia(a, 'm', titolo='due'); s = sync(a); ok(s[0] == 'ok' and d.record()['m']['titolo'] == 'due', 'C-9 copia del giorno rifiutata: la modifica arriva lo stesso su Drive (%s)' % s)
    ok('spazio di Google Drive è pieno' in avvisi(a) and 'roppe richieste' not in avvisi(a), 'C-9 si dice, con il motivo vero (%s)' % avvisi(a)[:160]); cambia(a, 'm', titolo='tre'); sync(a)
    ok(len(prove) == 1 and d.record()['m']['titolo'] == 'tre', 'C-9 non si riprova a ogni sincronizzazione'); d.prima = None; ok(not a.errori, 'nessun errore di pagina %s' % a.errori[:2]); a.context.close()

    a = dispositivo(b, base, Drive()); r = a.evaluate("async () => [await CopieLocali.giornaliera(), (await CopieLocali.elenco()).length]"); ok(r == [False, 0], 'C-10 dispositivo vuoto: nessuna copia (%s)' % r)
    r = a.evaluate("""async () => { for (let i = 0; i < 30; i++) await Stato.salva({ id: 'e' + i, type: 'appunto', updatedAt: 0, titolo: 'a', testo: '' }); await CopieLocali.giornaliera(); await Stato.svuotaLocale(); await Stato.salva({ id: 'x', type: 'appunto', updatedAt: 0, titolo: 'nuovo', testo: '' });
      const V = Date, l = []; for (let g = 1; g <= 9; g++) { window.Date = class extends V { constructor(...a) { a.length ? super(...a) : super(V.now() + g * 864e5); } static now() { return V.now() + g * 864e5; } }; await CopieLocali.giornaliera(); } l.push((await CopieLocali.elenco()).map(c => c.n));
      const g = 70; window.Date = class extends V { constructor(...a) { a.length ? super(...a) : super(V.now() + g * 864e5); } static now() { return V.now() + g * 864e5; } }; await CopieLocali.giornaliera(); l.push((await CopieLocali.elenco()).map(c => c.n)); window.Date = V; return l; }""")
    ok(len(r[0]) == 8 and max(r[0]) >= 30, 'C-10 archivio perso, 9 giorni dopo la copia piena c\'è ancora (%s)' % r[0]); ok(len(r[1]) == 7 and max(r[1]) < 30, 'C-10 dopo 60 giorni esce (%s)' % r[1])

    LAPIDE = "id => Stato.rec.set(id, { id, type: 'appunto', updatedAt: Date.now() - 40 * 864e5, deleted: true, titolo: 't', testo: 'contenuto' })"
    a.evaluate(LAPIDE, 'l1'); r = a.evaluate("""async () => { const p = IDBObjectStore.prototype.put; IDBObjectStore.prototype.put = function (...x) { const q = p.apply(this, x); if (this.name === 'copie') q.addEventListener('success', () => this.transaction.abort()); return q; };
      const n = await Stato.snellisci(); IDBObjectStore.prototype.put = p; return [n, Stato.rec.get('l1').testo || null]; }""")
    ok(r == [0, 'contenuto'], 'C-11 copia del cestino annullata: la lapide resta intera (%s)' % r)
    r = a.evaluate("async () => { const n = await Stato.snellisci(), c = (await CopieLocali.elenco()).find(c => c.tipo === 'cestino'); return [n, Stato.rec.get('l1').testo || null, (await CopieLocali.leggi(c.k)).map(x => x.testo)]; }")
    ok(r == [1, None, ['contenuto']], 'C-11 copia riuscita: lapide leggera e contenuto nel cestino (%s)' % r); ok(not a.errori, 'nessun errore di pagina %s' % a.errori[:2])
    # (D, 23/12) copie che perdono a pari data: tre versioni diverse restano tre, la stessa due volte è una; 600 insieme sono UNA scrittura
    r = a.evaluate("""async () => { const T = Date.now() - 1e6, v = r => ({ id: 'pd', type: 'carta', mazzo: 'm', f: 'CO', r, updatedAt: T }); await CopieLocali.cestino([v('a')], true); await CopieLocali.cestino([v('b')], true); await CopieLocali.cestino([v('c')], true); await CopieLocali.cestino([v('c')], true);
      const c = (await CopieLocali.elenco()).find(c => c.tipo === 'cestino'), tre = (await CopieLocali.leggi(c.k)).filter(x => x.id === 'pd').map(x => x.r).sort(); let put = 0; const p = IDBObjectStore.prototype.put; IDBObjectStore.prototype.put = function (...x) { if (this.name === 'copie' && x[0].tipo === 'cestino') put++; return p.apply(this, x); };
      const L = Array.from({ length: 600 }, (_, i) => ({ id: 'pq' + i, type: 'carta', mazzo: 'm', f: 'f' + i, r: 'mia', updatedAt: T })); L.forEach(x => Stato.rec.set(x.id, { ...x })); const t = performance.now(); Stato.unisci(L.map(x => ({ ...x, r: 'altra' }))); await CopieLocali.cestino([], true); const ms = Math.round(performance.now() - t), fatte = put; IDBObjectStore.prototype.put = p;
      return [tre, fatte, (await CopieLocali.leggi(c.k)).filter(x => /^pq/.test(x.id)).length, ms]; }""")
    ok(r[0] == ['a', 'b', 'c'], 'pari data: tre versioni diverse dello stesso record restano tre (%s)' % r[0]); ok(r[1] == 2 and r[2] == 600, '600 copie coperte in un\'unione: una scrittura (più quella vuota del test), tutte ritrovate, in %d ms (%s)' % (r[3], r[1:3])); b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
