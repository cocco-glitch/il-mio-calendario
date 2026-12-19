"""Audit 17/12 n. 10 (19/12): salvataggi in ciclo raggruppati, occorrenzeTra senza copie, citatoDa in una passata.
Misura di partenza in Chromium (500 Stato.salva in un ciclo, CPU 4x): 24 ms sincroni ma 533 ms prima che IndexedDB confermi,
perché ogni salva apriva la sua transazione (500 transazioni da 1 record = 544 ms, 1 da 500 = 57 ms). In 84 punti dell'app
salva/elimina stanno dentro un ciclo (import, Biblioteca, fine quiz, annulla, notifiche…): ora si sistemano tutti in Stato.salva.
- A: N salva nello stesso giro = 1 transazione; dopo il ricaricamento ci sono tutti.
- B: lo stesso record salvato 3 volte nel giro: 1 sola scrittura, con l'ultima versione.
- C: la versione scritta è quella in memoria al momento della scrittura: un'unione o una rimozione nello stesso giro non viene scavalcata.
- D: un record non clonabile non trascina gli altri: solo lui resta «non salvato», gli altri arrivano su IndexedDB.
- E: spazio esaurito: tutti restano da ritentare (avviso e copia d'emergenza) e il nuovo tentativo li salva.
- F: occorrenzeTra con 3.000 eventi: stesso risultato di prima (ordine compreso).
- G: usiLibro su un libro con 20 PDF: ogni record si serializza una volta sola (prima una volta per PDF)."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# conta le transazioni readwrite e i put sullo store dei record
CONTA = """(() => {
  window.__tx = 0; window.__put = 0;
  const t = IDBDatabase.prototype.transaction;
  IDBDatabase.prototype.transaction = function (s, m, ...a) { if (m === 'readwrite' && [].concat(s).includes('records')) window.__tx++; return t.call(this, s, m, ...a); };
  const p = IDBObjectStore.prototype.put;
  IDBObjectStore.prototype.put = function (...a) {
    if (this.name === 'records') { window.__put++; if (window.__putRotto) throw new DOMException('spazio di prova esaurito', 'QuotaExceededError'); }
    return p.apply(this, a);
  };
})();"""
LEGGI = """(ids) => new Promise(ok => { const r = indexedDB.open('il-mio-calendario'); r.onsuccess = () => { const st = r.result.transaction('records').objectStore('records'), out = {}; let n = ids.length; if (!n) ok(out); ids.forEach(id => { const q = st.get(id); q.onsuccess = () => { out[id] = q.result || null; if (!--n) ok(out); }; }); }; })"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.add_init_script(CONTA)
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar'); pg.wait_for_function('() => (typeof Stato !== "undefined" && Stato.ver > 0)')
    pg.wait_for_timeout(800)

    # --- A: 500 salva nello stesso giro ---
    a = pg.evaluate("""async () => {
      await Stato.scritto(); const t0 = window.__tx;
      for (let i = 0; i < 500; i++) Stato.salva({ id: 'lotto-a-' + i, type: 'carta', f: 'f' + i, r: 'r' + i, updatedAt: 0 }, true);
      await Stato.scritto(); return { tx: window.__tx - t0, non: Stato.nonSalvati };
    }""")
    ok(a['tx'] == 1 and a['non'] == 0, 'A: 500 salva nello stesso giro = 1 transazione IndexedDB (erano 500): %d' % a['tx'])
    pg.reload(); pg.wait_for_selector('.tabbar'); pg.wait_for_function('() => (typeof Stato !== "undefined" && Stato.ver > 0)')
    n = pg.evaluate("() => Array.from(Stato.rec.keys()).filter(k => k.startsWith('lotto-a-')).length")
    ok(n == 500, 'A: dopo il ricaricamento ci sono tutti i 500 record (%d)' % n)

    # --- B: stesso record 3 volte; anche la promessa di ogni salva arriva solo a scrittura confermata ---
    bb = pg.evaluate("""async () => {
      await Stato.scritto(); const p0 = window.__put;
      const r = { id: 'lotto-b', type: 'carta', f: 'uno', r: 'x', updatedAt: 0 };
      const pr = Stato.salva(r, true); r.f = 'due'; Stato.salva(r, true); Stato.salva({ ...r, f: 'tre' }, true);
      await pr; return { put: window.__put - p0 };
    }""")
    db = pg.evaluate(LEGGI, ['lotto-b'])['lotto-b']
    ok(bb['put'] == 1 and db and db['f'] == 'tre', 'B: 3 salva dello stesso record = 1 scrittura con l’ultima versione (%d put, «%s»); la promessa arriva a scrittura fatta' % (bb['put'], db and db['f']))

    # --- C: unione e rimozione nello stesso giro non vengono scavalcate ---
    pg.evaluate("""async () => {
      Stato.salva({ id: 'lotto-c1', type: 'carta', f: 'vecchio', r: 'x', updatedAt: 0 }, true);
      Stato.unisci([{ id: 'lotto-c1', type: 'carta', f: 'unito', r: 'x', updatedAt: Date.now() + 60000 }]);
      Stato.salva({ id: 'lotto-c2', type: 'carta', f: 'via', r: 'x', updatedAt: 0 }, true);
      await Stato.togliLocale(['lotto-c2']);
      await Stato.scritto(); await new Promise(r => setTimeout(r, 50));
    }""")
    c = pg.evaluate(LEGGI, ['lotto-c1', 'lotto-c2'])
    ok(c['lotto-c1'] and c['lotto-c1']['f'] == 'unito', 'C: un’unione nello stesso giro non viene scavalcata dal salva accodato («%s»)' % (c['lotto-c1'] or {}).get('f'))
    ok(c['lotto-c2'] is None, 'C: un record tolto nello stesso giro non rinasce su IndexedDB')

    # --- D: un record non clonabile non trascina gli altri ---
    d = pg.evaluate("""async () => {
      await Stato.scritto();
      for (let i = 0; i < 5; i++) Stato.salva({ id: 'lotto-d-' + i, type: 'carta', f: 'f', r: 'r', updatedAt: 0 }, true);
      Stato.salva({ id: 'lotto-d-x', type: 'carta', f: 'f', r: 'r', updatedAt: 0, fn: () => 1 }, true);
      await Stato.scritto(); return { non: Stato.nonSalvati };
    }""")
    dd = pg.evaluate(LEGGI, ['lotto-d-%d' % i for i in range(5)] + ['lotto-d-x'])
    buoni = sum(1 for i in range(5) if dd['lotto-d-%d' % i])
    ok(buoni == 5 and dd['lotto-d-x'] is None and d['non'] == 1, 'D: un record non clonabile resta solo lui da ritentare (%d/5 scritti, %d non salvati)' % (buoni, d['non']))
    pg.evaluate("() => { Stato.togliLocale(['lotto-d-x']); }")

    # --- E: spazio esaurito, poi nuovo tentativo ---
    e = pg.evaluate("""async () => {
      await Stato.scritto(); window.__putRotto = true;
      for (let i = 0; i < 4; i++) Stato.salva({ id: 'lotto-e-' + i, type: 'carta', f: 'f', r: 'r', updatedAt: 0 }, true);
      await Stato.scritto();
      const non = Stato.nonSalvati, em = JSON.parse(localStorage.getItem('imc-non-salvati') || '[]').filter(r => r.id.startsWith('lotto-e-')).length;
      const avv = Array.from(document.querySelectorAll('#avvisi .avviso'), x => x.textContent).some(t => /non salvat/.test(t));
      window.__putRotto = false; const rit = await Stato.ritenta();
      return { non, em, avv, rit, dopo: Stato.nonSalvati };
    }""")
    ee = pg.evaluate(LEGGI, ['lotto-e-%d' % i for i in range(4)])
    ok(e['non'] == 4 and e['em'] == 4 and e['avv'], 'E: spazio esaurito → 4 da ritentare, copia d’emergenza e avviso (%d, %d, %s)' % (e['non'], e['em'], e['avv']))
    ok(e['rit'] and e['dopo'] == 0 and all(ee.values()), 'E: il nuovo tentativo li salva tutti')

    # --- F: occorrenzeTra con 3.000 eventi, stesso risultato del calcolo di riferimento ---
    # Si entra e si esce dalle API (unisci, togliLocale), non da Stato.rec: la cache per tipo segue Stato.ver, e scrivere in
    # Stato.rec non la cambia. Con unisci([]) dopo Stato.rec.set il caso era instabile: 0 occorrenze se un ridisegno aveva già
    # chiesto gli eventi alla stessa versione. Il tutti() qui sotto riproduce quel ridisegno e rende il caso deterministico.
    f = pg.evaluate("""async () => {
      const base = new Date(2027, 0, 4, 8, 0), ev = [];
      Stato.tutti('evento');   // come un ridisegno già avvenuto: cache per tipo calda alla versione corrente
      for (let i = 0; i < 3000; i++) { const d = new Date(base.getTime() + (i % 300) * 3600000), e = new Date(d.getTime() + 1800000);
        ev.push({ id: 'lotto-f-' + i, type: 'evento', titolo: 'E' + (i % 7), inizio: dtStr(d), fine: dtStr(e), updatedAt: 1 }); }
      Stato.unisci(ev); const da = new Date(2027, 0, 4), a = new Date(2027, 0, 20);
      const rif = Stato.tutti('evento').filter(ev => categoriaVisibile(ev.categoriaId)).flatMap(ev => occorrenze(ev, da, a))
        .sort((x, y) => x.inizio.getTime() - y.inizio.getTime() || (x.ev.titolo < y.ev.titolo ? -1 : 1));
      const t = performance.now(), o = occorrenzeTra(da, a), ms = performance.now() - t;
      const ug = o.length === rif.length && o.every((x, i) => x.ev.id === rif[i].ev.id && x.inizio.getTime() === rif[i].inizio.getTime());
      await Stato.scritto(); await Stato.togliLocale(ev.map(x => x.id));
      return { n: o.length, ug, ms: Math.round(ms), resto: Stato.tutti('evento').filter(x => x.id.startsWith('lotto-f-')).length };
    }""")
    ok(f['ug'] and f['n'] >= 3000, 'F: occorrenzeTra con 3.000 eventi = stesso elenco e stesso ordine del riferimento (%d occorrenze, %d ms)' % (f['n'], f['ms']))
    ok(f['resto'] == 0, 'F: tolti con togliLocale, nessun evento di prova resta nella cache per tipo (%d)' % f['resto'])

    # --- G: usiLibro serializza ogni record una volta sola ---
    g = pg.evaluate("""async () => {
      await caricaBibliotecaUI();
      const pdf = Array.from({ length: 20 }, (_, i) => ({ id: 'lotto-pdf-' + i, nome: 'cap' + i + '.pdf' }));
      const l = { id: 'lotto-libro', type: 'libro', titolo: 'Libro', pdf, updatedAt: 1 };
      Stato.rec.set(l.id, l);
      for (let i = 0; i < 300; i++) Stato.rec.set('lotto-g-' + i, { id: 'lotto-g-' + i, type: 'carta', f: 'f', r: i % 50 === 0 ? 'lotto-pdf-' + (i % 20) : 'r', fonte: i % 50 === 0 ? 'lotto-pdf-' + (i % 20) : undefined, updatedAt: 1 });
      const s = JSON.stringify; let n = 0; JSON.stringify = function (...a) { n++; return s.apply(this, a); };
      let u; try { u = BibliotecaUI.usiLibro(l); } finally { JSON.stringify = s; }
      const tot = Stato.rec.size;
      for (let i = 0; i < 300; i++) Stato.rec.delete('lotto-g-' + i); Stato.rec.delete(l.id);
      return { n, tot, el: u.elementi.length };
    }""")
    ok(g['el'] == 6, 'G: usiLibro trova i 6 elementi che citano i PDF del libro (%d)' % g['el'])
    ok(g['n'] <= g['tot'], 'G: ogni record serializzato al più una volta (%d serializzazioni per %d record; prima una per PDF)' % (g['n'], g['tot']))

    ok(not pagina_err, 'nessun errore di pagina %s' % pagina_err[:2])
    b.close()

srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err))
raise SystemExit(1 if err else 0)
