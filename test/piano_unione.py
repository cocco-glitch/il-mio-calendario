"""24/12/2026 (N17): due dispositivi senza rete ricalcolano insiemi diversi di piani (uno tutti e due, l'altro uno solo). Dopo l'unione le voci si accavallano:
si dice una volta, con «Ricalcola…» a un tocco. Mai con un foglio, un quiz o una lezione aperti né mentre la voce legge; niente se si accavallavano già prima
dell'unione o se non c'è conflitto; se nel frattempo si è sistemato, niente. 360 px, servizi spenti, dati inventati (IT e EN).
Uso: python3 test/piano_unione.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, conferma_ricalcolo, ricalcolo_pronto
from comune_ricalcola import GIORNI, TRE, strumenti

QUI = os.path.dirname(os.path.abspath(__file__))
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist'))
err = []; DUE = [TRE[0], TRE[2]]
REC = "() => [...Stato.rec.values()].filter(r => /^(pk-ai|mat-)/.test(r.id))"
UNISCI = "async d => { Stato.unisci(structuredClone(d)); await new Promise(f => PianiAI.adatta(f)); }"   # adatta: il controllo è già passato quando ritorna
RIMETTI = "d => { d.forEach(r => Stato.rec.set(r.id, r)); Stato.salva({ id: 'mat-ZZ', type: 'materia', updatedAt: 0, codice: 'ZZ', nome: 'x' }); }"   # com'erano, senza passare dall'unione; la scrittura in più rinfresca le viste
DETTI = "() => [...document.querySelectorAll('#avvisi .avviso')].filter(x => /accavallano/.test(x.textContent)).length"

with sync_playwright() as pw:
    br = pw.chromium.launch(); ok, pagina, piani, apri, num, cambia, fascia, foto = strumenti(br, BASE, err)
    # A ricalcola tutti e due i piani, B uno solo e dopo: due insiemi diversi
    ctx, pg = pagina(); piani(pg, DUE); base = pg.evaluate(REC); apri(pg); cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill('6')); conferma_ricalcolo(pg); di_a = pg.evaluate(REC); ctx.close()
    ctx, pg = pagina(); piani(pg, DUE); pg.evaluate("d => d.forEach(r => Stato.salva(r, true))", base); pg.clock.fast_forward(60000); apri(pg); cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill('6')); cambia(pg, lambda: pg.get_by_label('Tutti i piani attivi').uncheck()); conferma_ricalcolo(pg); di_b = pg.evaluate(REC); ctx.close()
    def con_a():
        ctx, pg = pagina(); piani(pg, DUE); pg.evaluate(RIMETTI, di_a); return ctx, pg

    ctx, pg = con_a(); ok(pg.evaluate(GIORNI)['sopra'] == 0, 'prima dell’unione: nessuna voce accavallata'); pg.evaluate("() => { const d = document.createElement('dialog'); d.id = 'prova'; document.body.append(d); d.showModal(); }")
    pg.evaluate(UNISCI, di_b); x = pg.evaluate(GIORNI)['sopra']; pg.clock.run_for(9500); ok(x > 0 and pg.evaluate(DETTI) == 0, 'dopo l’unione %d accavallate: con un foglio o un quiz aperto non si dice' % x)
    pg.evaluate("() => { document.getElementById('prova').remove(); Object.defineProperty(window.speechSynthesis, 'speaking', { configurable: true, get: () => window.__legge }); window.__legge = true; }"); pg.clock.run_for(9500); ok(pg.evaluate(DETTI) == 0, 'e nemmeno mentre la voce legge')
    pg.evaluate("() => { window.__legge = false; }"); pg.clock.run_for(3500); ok(pg.evaluate(DETTI) == 1, 'finito, si dice una volta'); foto(pg, 'unione')
    pg.locator('#avvisi .avviso-azione', has_text='Ricalcola').click(); ricalcolo_pronto(pg); conferma_ricalcolo(pg); ok(pg.evaluate(GIORNI)['sopra'] == 0, '«Ricalcola…» apre l’anteprima e toglie tutte le sovrapposizioni'); ctx.close()

    ctx, pg = con_a(); pg.evaluate(UNISCI, di_b); pg.clock.run_for(3500); pg.evaluate("() => document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove())")
    pg.evaluate("async d => { const r = structuredClone(d).filter(r => r.id === 'pk-ai-r1'); r.forEach(x => { x.updatedAt += 5000; x.contenuto.titolo += ' '; }); Stato.unisci(r); await new Promise(f => PianiAI.adatta(f)); }", di_b); pg.clock.run_for(9500); x = pg.evaluate(GIORNI)['sopra']; y = pg.evaluate(DETTI); ok(x > 0 and y == 0, 'un’altra unione con lo stesso conflitto: già detto, non si ripete (%d accavallate, %d avvisi)' % (x, y)); ctx.close()
    ctx, pg = pagina(); piani(pg, DUE); pg.evaluate(UNISCI, di_a); pg.clock.run_for(9500); ok(pg.evaluate(GIORNI)['sopra'] == 0 and pg.evaluate(DETTI) == 0, 'unione senza conflitti: nessun avviso'); ctx.close()
    ctx, pg = con_a(); pg.evaluate(UNISCI, di_b); pg.evaluate(RIMETTI, di_a); pg.clock.run_for(9500); ok(pg.evaluate(DETTI) == 0, 'sistemato prima dell’avviso: nessun avviso'); ctx.close()
    br.close()
srv.shutdown()
print('\n%s' % ('%d ERRORI' % len(err) if err else 'TUTTO OK')); [print(' -', e) for e in err]
raise SystemExit(1 if err else 0)
