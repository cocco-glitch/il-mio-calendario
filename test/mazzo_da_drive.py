"""24/12/2026 (notte, giro sulle flashcard): «⋯ › Aggiorna da Drive» su un mazzo nato da un file solo. Il file si rileggeva sempre come testo/CSV: con un Markdown o un JSON nascevano carte
spazzatura («}», «mazzo: Eco», mezza risposta come domanda), le correzioni non arrivavano, e una carta con un'immagine della cartella la perdeva.
Per ogni formato, due materie, IT ed EN: aggiornare senza modifiche non cambia niente; una risposta corretta e una riga nuova arrivano, i ripassi restano. Vale anche per i mazzi importati prima
(senza il formato scritto) e per chi ha già le carte spazzatura: non ne nascono altre. Menu vero a 360 px. Simulato: Drive."""
import json
from playwright.sync_api import sync_playwright
from comune import attesa, servi
from drive_finto import Drive, dispositivo, a_mano
srv, base = servi(); KO = []
def ok(c, t): print(('  ok  ' if c else ' FAIL ') + t); c or KO.append(t)
def md(l): return '\n'.join('%s :: %s' % x if x[1] else 'riga di appunti' for x in l)   # nello stile «::» ogni carta ha le due parti
def lati(l): return '\n===\n'.join('%s\n---\n%s' % x for x in l)
def js(l): return json.dumps({'mazzo': 'Prova', 'carte': [{'f': f, 'r': r} for f, r in l]}, ensure_ascii=False, indent=1)
def tab(l): return '\n'.join('%s\t%s' % x for x in l)
def csv(l): return '\n'.join('"%s";"%s"' % x for x in l)
UNO = [('Dove si trova il ribosoma?', 'Nel citoplasma, libero o sul reticolo'), ('What does a price ceiling cause?', 'A shortage, often'), ('Il {{nefrone}} filtra il sangue', '')]
DUE = [('Dove si trova il ribosoma?', 'Nel citoplasma, libero o sul reticolo ruvido'), UNO[1], UNO[2], ('What is demand?', 'Quantity, at each price')]
VED = "() => Carte.carte().map(c => { const m = Stato.prendi('mem-cr-' + c.id); return [c.f, c.r, m ? m.n : 0]; }).sort()"
def visto(l, n): return sorted([f, r, n if f in [x[0] for x in UNO] else 0] for f, r in l)
with sync_playwright() as p:
    b = p.chromium.launch()
    # un JSON valido di cui l'app non riconosce le chiavi: nessuna carta, e mai le sue righe («"enunciato": …») come carte; un mazzo già pieno non si svuota
    for piene in (False, True):
        pg = dispositivo(b, base, Drive()); a_mano(pg); n = pg.evaluate("""async ([t, piene, buono]) => { window.serveGoogle = () => false; await caricaChunk('studio-verifica.js', () => typeof ImportaCarte !== 'undefined'); let x = piene ? buono : t; Drive.scaricaTesto = async () => x;
          await ImportaCarte.importaFileDrive('fx', 'Prova.json'); const m = Carte.mazzi().find(m => m.fonte); m.fonte = { id: 'fx', tipo: 'file' }; Stato.salva(m, true); x = t; window.__n = await ImportaCarte.aggiornaDaDrive(m); return Carte.carte().length; }""", [json.dumps([{'enunciato': f, 'soluzione': r} for f, r in UNO], ensure_ascii=False, indent=2), piene, js(UNO)])
        ok(n == (3 if piene else 0), 'JSON con chiavi sconosciute, mazzo %s: %d carte' % ('di 3 carte' if piene else 'vuoto', n))
        pg.evaluate("() => opzioniMazzo(Carte.mazzi().find(m => m.fonte && m.fonte.tipo === 'file'))"); pg.locator('dialog[open]').get_by_role('button', name='Aggiorna da Drive').click(); ok(attesa(pg.wait_for_function, "() => [...document.querySelectorAll('.avviso')].some(x => /Nel file non trovo carte: il mazzo resta com’è/.test(x.textContent))", timeout=8000), 'e lo dice, non «Già aggiornato»'); pg.context.close()
    def aggiorna(pg):
        pg.evaluate("() => { document.querySelectorAll('.avviso').forEach(x => x.remove()); opzioniMazzo(Carte.mazzi().find(m => m.fonte && m.fonte.tipo === 'file')); }")
        pg.locator('dialog[open]').get_by_role('button', name='Aggiorna da Drive').click(); pg.wait_for_function("() => [...document.querySelectorAll('.avviso')].some(x => /Già aggiornato|nuove o modificate/.test(x.textContent))")
    # i nomi che uno studente scrive da solo, anche con la maiuscola
    pg = dispositivo(b, base, Drive()); pg.evaluate("async () => { await caricaChunk('studio-verifica.js', () => typeof ImportaCarte !== 'undefined'); }")
    for kf, kr in (('f', 'r'), ('fronte', 'retro'), ('front', 'back'), ('term', 'definition'), ('domanda', 'risposta'), ('question', 'answer'), ('Domanda', 'Risposta'), ('Question', 'Answer')):
        for busta in (None, 'carte', 'cards'):
            l = [{kf: f, kr: r} for f, r in UNO[:2]]; v = pg.evaluate("t => ImportaCarte.leggi('x.json', t).carte.map(c => [c.f, c.r])", json.dumps({busta: l} if busta else l, ensure_ascii=False)); ok(v == [list(x) for x in UNO[:2]], 'JSON con «%s»/«%s»%s: %d carte' % (kf, kr, ' dentro «%s»' % busta if busta else '', len(v)))
    pg.context.close()
    for est, fai in (('md', md), ('MD', lati), ('json', js), ('txt', tab), ('csv', csv)):
        for vecchio in (False, True):   # importato prima di oggi: il formato non è scritto
            pg = dispositivo(b, base, Drive()); a_mano(pg); pg.set_viewport_size({'width': 360, 'height': 780}); nome = '%s%s' % (est, ', mazzo di prima' if vecchio else '')
            pg.evaluate("""async ([n, t, v]) => { window.serveGoogle = () => false; await caricaChunk('studio-verifica.js', () => typeof ImportaCarte !== 'undefined'); window.__t = t; Drive.scaricaTesto = async () => __t; Drive.elencaCompleti = async () => [];
              await ImportaCarte.importaFileDrive('fx', n); if (v) { const m = Carte.mazzi().find(m => m.fonte); m.fonte = { id: 'fx', tipo: 'file' }; Stato.salva(m, true); }
              for (const c of Carte.carte()) for (let i = 0; i < 3; i++) Carte.valuta({ c, rev: false }, 3, 5 + i, 'gira'); }""", ['Prova.' + est, fai(UNO), vecchio])
            c1, c2 = [[x for x in l if x[1] or fai != md] for l in (UNO, DUE)]
            prima = pg.evaluate(VED); ok(prima == visto(c1, 3), '%s: importato, %d carte con 3 ripassi' % (nome, len(c1)))
            aggiorna(pg); v = pg.evaluate(VED); ok(v == prima, '%s: file uguale, non cambia niente %s' % (nome, '' if v == prima else json.dumps(v, ensure_ascii=False)[:260]))
            pg.evaluate("t => { window.__t = t; }", fai(DUE)); aggiorna(pg); v = pg.evaluate(VED); ok(v == visto(c2, 3), '%s: la correzione e la riga nuova arrivano, i ripassi restano %s' % (nome, '' if v == visto(c2, 3) else json.dumps(v, ensure_ascii=False)[:260]))
            ok(not pg.errori, '%s: nessun errore di pagina %s' % (nome, pg.errori[:1])); pg.context.close()
    # chi ha già le carte spazzatura di un aggiornamento di prima: non ne nascono altre
    pg = dispositivo(b, base, Drive()); a_mano(pg)
    pg.evaluate("""async t => { window.serveGoogle = () => false; await caricaChunk('studio-verifica.js', () => typeof ImportaCarte !== 'undefined'); window.__t = t; Drive.scaricaTesto = async () => __t; Drive.elencaCompleti = async () => [];
      await ImportaCarte.importaFileDrive('fx', 'Prova.json'); const m = Carte.mazzi().find(m => m.fonte); m.fonte = { id: 'fx', tipo: 'file' }; Stato.salva(m, true); Carte.riempi(m.id, ImportaCarte.leggi('x.txt', t).carte); }""", js(UNO))
    prima = pg.evaluate(VED); aggiorna(pg); ok(len(prima) > 3 and pg.evaluate(VED) == prima, 'con la spazzatura di prima (%d carte): nessuna carta in più' % len(prima)); pg.context.close()
    # un file di una cartella importata: l'immagine accanto resta collegata
    pg = dispositivo(b, base, Drive()); a_mano(pg)
    pg.evaluate("""async () => { window.serveGoogle = () => false; await caricaChunk('studio-verifica.js', () => typeof ImportaCarte !== 'undefined'); Drive.scaricaTesto = async () => 'Che cosa mostra il tracciato? :: ![ecg](ecg.png)';
      Drive.elencaCompleti = async () => [{ id: 'im1', name: 'ecg.png', mimeType: 'image/png' }, { id: 'fx', name: 'Cuore.md', mimeType: 'text/markdown' }]; await ImportaCarte.importaCartellaDrive('cart', 'Fisiologia'); }""")
    prima = pg.evaluate(VED); aggiorna(pg); v = pg.evaluate(VED); ok('drive:im1' in prima[0][1] and v == prima, 'file di una cartella: l’immagine resta collegata %s' % v); pg.context.close()
    b.close()
srv.shutdown()
print('TUTTO OK' if not KO else '%d ERRORI' % len(KO)); raise SystemExit(1 if KO else 0)
