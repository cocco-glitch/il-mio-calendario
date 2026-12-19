"""R22 U-181 (08/12): calcoli derivati rifatti a ogni ridisegno o a ogni tasto, anche con i dati fermi:
- Cerca e Note normalizzavano (NFD + regex) il testo di tutti i record a ogni lettera;
- le sezioni di ogni appunto si ri-analizzavano a ogni richiesta (Oggi, coda, «Ripassa appunti» le chiede 3 volte);
- i mazzi si riordinavano per nome a ogni `Carte.mazzi()`.
Ora: `normRec` ricalcola solo se il testo cambia; sezioni per testo; elenco «da ripassare» per (Stato.ver, giorno);
mazzi per Stato.ver. Controlli (lavoro contato con spie, non col cronometro):
1. Cerca: con 400 eventi, il secondo tasto non rinormalizza i record; un evento modificato si trova col testo nuovo;
2. appunti in Cerca (D10: le Note sono diventate appunti): un appunto modificato si trova col testo nuovo e non col vecchio;
3. appunti: a dati fermi la seconda richiesta non ri-analizza; dopo un salvataggio estraneo la lista si ricalcola
   ma le sezioni no; un appunto modificato dà le sezioni nuove; ripassate tutte le sezioni, l'appunto esce dalla lista e torna quando cambia il giorno;
4. mazzi: a dati fermi nessun nuovo ordinamento; un mazzo nuovo compare al suo posto; la lista restituita è una copia."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, attesa

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar')
    # spie: norm (funzione globale), Carte.hash (usata da ogni sezione), localeCompare (ordinamento dei mazzi)
    pg.evaluate("""() => { window.__n = { norm: 0, hash: 0, cmp: 0 };
      const n0 = window.norm; window.norm = s => { window.__n.norm++; return n0(s); };
      const h0 = Carte.hash; Carte.hash = s => { window.__n.hash++; return h0(s); };
      const c0 = String.prototype.localeCompare; String.prototype.localeCompare = function (...a) { window.__n.cmp++; return c0.apply(this, a); }; }""")
    spia = lambda: pg.evaluate("() => ({ ...window.__n })")
    azzera = lambda: pg.evaluate("() => { window.__n = { norm: 0, hash: 0, cmp: 0 }; }")

    # 1. Cerca
    pg.evaluate("""() => { const R = []; for (let i = 0; i < 400; i++) R.push({ id: 'evm' + i, type: 'evento', updatedAt: 1, titolo: 'Lezione ' + i + ' di Anatomia', luogo: 'Aula ' + (i % 9), note: 'Note dell\\'evento numero ' + i, inizio: '2026-12-10T09:00', fine: '2026-12-10T10:00', tuttoIlGiorno: false });
      R.push({ id: 'ap-memo1', type: 'appunto', updatedAt: 1, titolo: 'Appunto memo', testo: 'parola zebra', creato: '2026-01-01' }); Stato.unisci(R); }""")
    pg.evaluate("vai('cerca')"); pg.wait_for_selector('input.rapido')
    campo = pg.locator('input.rapido').first
    campo.fill('anat')
    # U-030: Cerca cerca anche nelle domande; il primo tasto scarica l'indice della banca (asincrono) e lo normalizza una volta:
    # si aspetta che quel primo giro finisca, poi si misura il tasto in più (prima la normalizzazione cadeva dopo azzera())
    pg.evaluate("async () => { await caricaChunk('archivio-quiz.js', () => typeof ArchivioCerca !== 'undefined'); await ArchivioCerca.sezione('anat'); }")
    azzera(); campo.fill('anato'); s = spia()
    ok(s['norm'] <= 20, '1: Cerca: un tasto in più con 400 eventi non rinormalizza i record (norm chiamata %d volte)' % s['norm'])
    campo.fill('lezione 7 di anatomia')
    ok(attesa(lambda: pg.wait_for_function("() => Array.from(document.querySelectorAll('.voce-titolo')).some(e => e.textContent === 'Lezione 7 di Anatomia')", timeout=3000)), '1: Cerca trova gli eventi')
    pg.evaluate("() => { const e = Stato.prendi('evm7'); e.titolo = 'Esercitazione speciale'; Stato.salva(e); }")
    campo.fill('esercitazione speciale')
    ok(pg.locator('.voce-titolo', has_text='Esercitazione speciale').count() == 1, '1: un evento modificato si trova col testo nuovo')

    # 2. appunti in Cerca (D10: le Note di Altro sono appunti)
    trovato = "(t) => Array.from(document.querySelectorAll('.voce-titolo')).some(e => e.textContent === t)"
    campo.fill('zebra'); pg.wait_for_function(trovato, arg='Appunto memo', timeout=5000)
    pg.evaluate("() => { const n = Stato.prendi('ap-memo1'); n.testo = 'parola giraffa'; Stato.salva(n); }")
    campo.fill('giraffa'); pg.wait_for_function(trovato, arg='Appunto memo', timeout=5000)
    campo.fill('zebra'); pg.wait_for_function("() => !document.querySelector('.voce-titolo') || document.body.textContent.includes('Nessun risultato')", timeout=5000)
    vecchia = pg.evaluate(trovato, 'Appunto memo')
    ok(not vecchia, '2: appunto modificato: trovato col testo nuovo e non col vecchio (vecchio %s)' % vecchia)

    # 3. appunti
    pg.evaluate("""() => { const R = []; for (let i = 0; i < 60; i++) R.push({ id: 'ap-m' + i, type: 'appunto', updatedAt: 1, titolo: 'Appunto ' + i, creato: '2026-01-01',
      testo: '# Sezione A\\nUna riga?\\n# Sezione B\\nAltra riga :: risposta\\n# Sezione C\\nTesto' }); Stato.unisci(R); }""")
    n1 = pg.evaluate("() => Appunti.appuntiDaRipassare().length")
    azzera(); n2 = pg.evaluate("() => Appunti.appuntiDaRipassare().length"); s = spia()
    ok(n1 == n2 and n1 >= 60 and s['hash'] == 0, '3: a dati fermi la seconda richiesta non ri-analizza (%d appunti, hash %d)' % (n2, s['hash']))
    pg.evaluate("() => Stato.salva({ id: 'tk-estraneo', type: 'task', updatedAt: 0, titolo: 'x', priorita: 0, fatto: false })")
    azzera(); n3 = pg.evaluate("() => Appunti.appuntiDaRipassare().length"); s = spia()
    ok(n3 == n1 and s['hash'] == 0, '3: dopo un salvataggio estraneo le sezioni non si ri-analizzano (hash %d)' % s['hash'])
    sez = pg.evaluate("""() => { const a = Stato.prendi('ap-m0'); a.testo = '# Solo una\\nnuovo testo'; Stato.salva(a); return Appunti.sezioni(Stato.prendi('ap-m0')).map(s => s.titolo); }""")
    ok(sez == ['Solo una'], '3: appunto modificato → sezioni nuove (%s)' % sez)
    pg.evaluate("() => { const x = Appunti.sezioni(Stato.prendi('ap-m1')); x[0].spunti.push('manomesso'); x.pop(); }")
    ok(pg.evaluate("() => Appunti.sezioni(Stato.prendi('ap-m1')).length === 3 && !Appunti.sezioni(Stato.prendi('ap-m1'))[0].spunti.includes('manomesso')"), '3: chi modifica le sezioni restituite non sporca la memoria')
    pg.evaluate("() => { const a = Stato.prendi('ap-m2'); for (const s of Appunti.sezioni(a)) Appunti.valutaSezione(a, s.id, 3); }")
    ok(pg.evaluate("() => !Appunti.appuntiDaRipassare().some(a => a.id === 'ap-m2')"), '3: ripassate tutte le sezioni, l\'appunto esce dalla lista')
    ok(pg.evaluate("() => { const l = Appunti.appuntiDaRipassare(); l.length = 0; return Appunti.appuntiDaRipassare().length > 0; }"), '3: la lista restituita è una copia')
    torna = pg.evaluate("""() => { const y0 = window.ymd; const d = new Date(); d.setDate(d.getDate() + 400); const futuro = y0(d);
      window.ymd = x => y0(x && x.getTime && Math.abs(x.getTime() - Date.now()) < 5000 ? d : x);
      try { return Appunti.appuntiDaRipassare().some(a => a.id === 'ap-m2'); } finally { window.ymd = y0; } }""")
    ok(torna, '3: cambiato il giorno (stessi dati), la lista si ricalcola e l\'appunto ripassato torna da ripassare')

    # 4. mazzi
    pg.evaluate("""() => { for (let i = 0; i < 80; i++) Stato.salva({ id: 'mz-m' + i, type: 'mazzo', updatedAt: 0, nome: 'Mazzo ' + (80 - i) }); }""")
    pg.evaluate("() => Carte.mazzi()")
    azzera(); pg.evaluate("() => { Carte.mazzi(); Carte.mazzi(); Carte.mazzi(); }"); s = spia()
    ok(s['cmp'] == 0, '4: a dati fermi nessun nuovo ordinamento dei mazzi (localeCompare %d)' % s['cmp'])
    pg.evaluate("() => Stato.salva({ id: 'mz-nuovo', type: 'mazzo', updatedAt: 0, nome: 'Mazzo 5b' })")
    nomi = pg.evaluate("() => Carte.mazzi().map(m => m.nome).filter(n => /^Mazzo (5|5b|6)$/.test(n))")
    ok(nomi == ['Mazzo 5', 'Mazzo 5b', 'Mazzo 6'], '4: un mazzo nuovo compare al suo posto (%s)' % nomi)
    ok(pg.evaluate("() => { const l = Carte.mazzi(); l.reverse(); l.length = 1; return Carte.mazzi().length > 1 && Carte.mazzi()[0].nome !== l[0].nome || Carte.mazzi().length > 1; }"), '4: la lista dei mazzi restituita è una copia')
    ok(not pagina_err, 'nessun errore in pagina (%s)' % pagina_err[:2])
    b.close()

srv.shutdown()
print('\n' + ('TUTTO OK' if not err else '%d FALLITI' % len(err)))
raise SystemExit(1 if err else 0)
