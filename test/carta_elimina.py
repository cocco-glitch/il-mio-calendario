"""24/12/2026 (notte, giro sulle flashcard): «Elimina» nella scheda di una carta. Prima la carta spariva subito, ma il foglio restava aperto come se nulla fosse e non c'era modo di tornare indietro
(mazzi e appunti hanno «Annulla» dal 05/12, U-011). Percorso vero a 360 px: mazzo → carta → Elimina → avviso → Annulla. Due materie, due lingue. Nessun servizio esterno.
- A il foglio si chiude, la carta sparisce dall'elenco, l'avviso lo dice; B «Annulla» rimette carta e ripassi, anche dopo una ricarica; C senza «Annulla» resta eliminata, le altre non si toccano."""
import json
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo, a_mano
srv, base = servi(); KO = []
def ok(c, t): print(('  ok  ' if c else ' FAIL ') + t); c or KO.append(t)
CARTE = [['Che cosa trasporta l’aorta?', 'Sangue ossigenato'], ['What does a price ceiling cause?', 'A shortage']]
STATO = "() => Carte.carte().map(c => { const m = Stato.prendi('mem-cr-' + c.id); return [c.f, m ? m.n : 0, m ? m.due : '']; }).sort()"
with sync_playwright() as p:
    b = p.chromium.launch(); pg = dispositivo(b, base, Drive()); a_mano(pg); pg.set_viewport_size({'width': 360, 'height': 780})
    pg.evaluate("""async l => { Carte.nuovoMazzo('Prova', undefined, { id: 'mz-p' }); Carte.riempi('mz-p', l.map(([f, r]) => ({ f, r })));
      for (const c of Carte.carte()) for (let i = 0; i < 3; i++) Carte.valuta({ c, rev: false }, 3, 5 + i, 'gira'); await Stato.scritto(); }""", CARTE)
    prima = pg.evaluate(STATO); ok([x[1] for x in prima] == [3, 3], 'due carte con 3 ripassi a testa')
    for f, _ in CARTE:
        for annulla in (True, False):
            pg.evaluate("f => { document.querySelectorAll('.avviso').forEach(x => x.remove()); const c = Carte.carte().find(c => c.f === f); editorCarta(c.mazzo, c); }", f)
            pg.locator('.foglio-piede .pericolo').click(position={'x': 10, 'y': 10})
            try: pg.wait_for_function("() => !document.querySelector('.foglio')", timeout=4000); chiuso = True
            except Exception: chiuso = False
            ok(chiuso, 'A il foglio si chiude («%s»)' % f)
            ok(f not in [x[0] for x in pg.evaluate(STATO)] and pg.locator('.avviso', has_text='Carta eliminata').count() == 1, 'A eliminata, e l’avviso lo dice')
            bt = pg.locator('.avviso button', has_text='Annulla'); ok(bt.count() == 1, 'B c’è «Annulla»')
            if not chiuso: pg.evaluate("() => document.querySelectorAll('.foglio-sfondo').forEach(x => x.close?.() || x.remove())")
            if annulla:
                bt.click(); pg.wait_for_function("f => Carte.carte().some(c => c.f === f)", arg=f); pg.evaluate("() => Stato.scritto()"); ok(pg.evaluate(STATO) == prima, 'B rimessa con i suoi ripassi')
        pg.evaluate("() => Stato.scritto()"); pg.reload(); pg.wait_for_function("() => typeof Stato !== 'undefined' && Stato.rec.size > 0")
        atteso = [x for x in prima if x[0] != f]; ok(pg.evaluate(STATO) == atteso, 'C dopo la ricarica resta eliminata, l’altra è intatta: %s' % json.dumps(pg.evaluate(STATO), ensure_ascii=False)); prima = atteso
    ok(not pg.errori, 'nessun errore di pagina %s' % pg.errori[:2]); b.close()
srv.shutdown()
print('TUTTO OK' if not KO else '%d ERRORI' % len(KO)); raise SystemExit(1 if KO else 0)
