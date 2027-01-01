"""N93 (01/01/2027, NO di D): la scelta a mano non si perde fra due dispositivi. Sta in un record suo (`sce-<piano>`): vince l'ultima scelta, qualunque calendario vinca.
- 1 A sceglie, B ricalcola senza averla ricevuta (dopo o prima): la scelta c'è su tutti e due, il calendario è quello di chi ha ricalcolato per ultimo, niente ricalcoli da soli;
- 2 argomenti tolti di nuovo in calendario: avviso col pulsante in Oggi, in Home e in Studio; «Chiudi» vale per oggi, anche dopo riavvio; il pulsante riapre le spunte; dopo «Conferma» sparisce ovunque;
- 3 due scelte: vince intera la più recente, anche se vince il calendario dell'altro; 4 «Annulla»: non torna, e non tocca una scelta più nuova arrivata intanto;
- 5 un «Ricalcola» normale non scrive scelte; piano eliminato: via anche la scelta; record senza piano: nessun errore; 6 backup: la scelta torna col piano."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, ricalcolo_pronto, conferma_ricalcolo
from comune_ricalcola import CREA, APRI
from drive_finto import Drive, dispositivo, sync, a_mano
srv, base = servi(); err = []
def ok(c, m, x=''):
    print(('  ok  ' if c else ' FAIL ') + m, '' if c else x)
    if not c: err.append(m)
SCELTE = "() => [...Stato.rec.values()].filter(r => r.type === 'sceltapiano' && !r.deleted).map(r => [r.id, r.fuori.slice().sort().join(), r.ore ?? null]).sort()"
CAL = "() => Studio.pkPiani().filter(p => PianiAI.eAI(p)).map(p => [p.id, p.rev || 0, JSON.stringify(p.giorni)]).sort()"
LETTE = "() => Studio.pkPiani().filter(p => PianiAI.eAI(p)).map(p => [p.id, p.vincoliAI.fuori ? p.vincoliAI.fuori.slice().sort().join() : null]).sort()"
CHIUDI = "() => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); document.querySelectorAll('.aiuto, .avviso').forEach(x => x.remove()); }"
SCEGLI = """async k => { await caricaChunk('scegli-argomenti.js', () => typeof SceltaUI !== 'undefined'); const o = await new Promise(si => { const f = SceltaUI.apri; SceltaUI.apri = x => { SceltaUI.apri = f; si(x); }; [...document.querySelectorAll('.ric-esito button')].find(b => /Scegli tu/.test(b.textContent)).click(); });
  const s = new Set(o.scelti); if (k) for (const x of [...s].sort().slice(k - 1, k + 1)) s.delete(x); await o.calcola(s, o.quote); return [o.salvata, [...o.scelti].length, await o.conferma()]; }"""
def nuovi(br, n=40):
    d = Drive(); a, b = dispositivo(br, base, d), dispositivo(br, base, d); [a_mano(x) for x in (a, b)]
    for cod, nome, pid in (('BIO', 'Cellula', 'ai-r1'), ('FIS', 'Momentum', 'ai-r2')):
        a.evaluate("c => Stato.salva({ id: 'mat-' + c[0], type: 'materia', updatedAt: 0, codice: c[0], nome: c[1] }, true)", [cod, nome]); a.evaluate(CREA, [cod, nome, n, 14, {'gradino': 1}, pid])
    sync(a); sync(b); return a, b
def apri(p): p.evaluate(CHIUDI); p.evaluate("() => caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined').then(() => undefined)"); p.evaluate(APRI, 'ai-r1'); ricalcolo_pronto(p)
def scegli(p, k=1): apri(p); r = p.evaluate(SCEGLI, k); p.evaluate("() => document.querySelectorAll('dialog[open]').forEach(d => d.close())"); return r
def ricalcola(p): apri(p); conferma_ricalcolo(p); p.evaluate(CHIUDI)
def dopo(p): p.evaluate('() => { window.t0 = Date.now(); }'); p.wait_for_function('() => Date.now() > t0 + 20')   # due ore diverse
def giri(a, b):
    for x in (a, b, a, b): sync(x)
def avviso(p, dove='oggi'): p.evaluate("d => { vai(d === 'oggi' ? 'cal' : 'oggi'); vai(d); }", dove); return p.locator('.avviso-tolti').count()
def fine(*l):
    ok(not any(x.errori for x in l), 'nessun errore di pagina', [x.errori[:2] for x in l]); [x.context.close() for x in l]
with sync_playwright() as pw:
    br = pw.chromium.launch()
    for prima in (False, True):
        a, b = nuovi(br); m = 'B ricalcola ' + ('prima' if prima else 'dopo')
        if prima: ricalcola(b)
        r = scegli(a); sc = a.evaluate(SCELTE); ok(r[2] and len(sc) == 2, '1 %s: la scelta di A è scritta, una per piano' % m, sc); ok(avviso(a) == 0, '2 %s: chi ha appena scelto non vede l’avviso' % m)
        if not prima: ricalcola(b); ok(b.evaluate(SCELTE) == [], '5 un «Ricalcola» normale non scrive scelte')
        cal = a.evaluate(CAL) if prima else b.evaluate(CAL); giri(a, b); ok(a.evaluate(SCELTE) == b.evaluate(SCELTE) == sc, '1 %s: la scelta c’è su tutti e due' % m, [a.evaluate(SCELTE), b.evaluate(SCELTE)])
        ok(a.evaluate(CAL) == b.evaluate(CAL) == cal, '1 %s: il calendario è quello dell’ultimo che ha ricalcolato, intatto' % m); ok([x[1] for x in a.evaluate(LETTE)] == [x[1] for x in sc], '1 %s: chi legge il piano trova la scelta' % m)
        if prima: ok(avviso(a) == avviso(b) == 0, '2 %s: nessun tolto in calendario, niente avviso' % m); fine(a, b); continue
        ok(avviso(a) == avviso(b) == 1, '2 %s: avviso su tutti e due' % m); a.evaluate("async () => { await caricaChunk('rami.js', () => typeof Rami !== 'undefined'); localStorage.setItem('imc-rami', '1'); }")
        for d in ('oggi', 'studio'): avviso(a, d); a.wait_for_selector('.rm .avviso-tolti', timeout=8000); ok(a.locator('.rm .avviso-tolti').count() == 1, '2 layout nuovo, %s: una volta' % d)
        a.evaluate("() => localStorage.removeItem('imc-rami')"); avviso(a); ok(a.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1"), '2 niente scorrimento laterale')
        b.locator('.avviso-tolti button', has_text='Chiudi').click(); ok(b.locator('.avviso-tolti').count() == 0, '2 «Chiudi» lo toglie'); b.reload(); b.wait_for_selector('.tabbar'); b.evaluate("() => Studio.pronto()"); ok(avviso(b) == 0, '2 chiuso: tace anche dopo riavvio'); b.evaluate("() => localStorage.setItem('imc-tolti', '2020-01-01')"); ok(avviso(b) == 1, '2 il giorno dopo torna')
        a.locator('.avviso-tolti button', has_text='Scegli tu').click(); a.locator('.sa h2').wait_for(timeout=20000); a.wait_for_function("() => /Una proposta|È la tua/.test(document.querySelector('.sa').innerText)"); ok('È la tua scelta di prima' in a.locator('.sa').inner_text(), '2 il pulsante riapre le spunte di prima'); a.evaluate(CHIUDI); a.evaluate("() => document.querySelectorAll('dialog').forEach(d => d.remove())")
        r = scegli(a, 0); ok(r[0] and r[2], '2 confermata'); giri(a, b); a_mano(b); ok(avviso(a) == avviso(b) == 0 and a.evaluate(SCELTE) == b.evaluate(SCELTE) == sc, '2 dopo «Conferma» l’avviso sparisce ovunque, la scelta è la stessa'); fine(a, b)
    a, b = nuovi(br); scegli(a, 1); dopo(a); scegli(b, 5); sb = b.evaluate(SCELTE); ok(sb != a.evaluate(SCELTE), '3 due scelte diverse'); dopo(a); ricalcola(a); cal = a.evaluate(CAL); giri(a, b)
    ok(a.evaluate(SCELTE) == b.evaluate(SCELTE) == sb and a.evaluate(CAL) == b.evaluate(CAL) == cal, '3 vince intera la scelta più recente (B) col calendario più recente (A)'); fine(a, b)
    a, b = nuovi(br); scegli(a, 1); sync(a); sync(b); a.locator('.avviso button', has_text='Annulla').last.click(); a.wait_for_selector('.avviso:has-text("rimess")'); ok(a.evaluate(SCELTE) == [] and [x[1] for x in a.evaluate(LETTE)] == [None, None], '4 «Annulla»: nessuna scelta'); ricalcola(b); giri(a, b); ok(a.evaluate(SCELTE) == b.evaluate(SCELTE) == [], '4 annullata: non torna, anche se l’altro l’aveva e ricalcola'); ok(avviso(a) == avviso(b) == 0, '4 annullata: niente avviso'); fine(a, b)
    a, b = nuovi(br); sync(a); scegli(a, 1); scegli(b, 5); sb = b.evaluate(SCELTE); sync(b); sync(a); ok(a.evaluate(SCELTE) == sb, '4 su A è arrivata la scelta più nuova di B'); a.locator('.avviso button', has_text='Annulla').last.click(); a.wait_for_selector('.avviso:has-text("rimess"), .avviso:has-text("Rimess"), .avviso:has-text("cambiat"), .avviso:has-text("Cambiat")'); ok(a.evaluate(SCELTE) == sb, '4 «Annulla» di A non tocca la scelta di B')
    bk = b.evaluate("() => JSON.parse(JSON.stringify(Stato.esporta()))"); b.evaluate("async () => { for (const k of ['pk-', 'sce-']) Stato.elimina(k + 'ai-r1'); await Stato.scritto(); }"); giri(b, a); ok([x[0] for x in a.evaluate(SCELTE)] == ['sce-ai-r2'] and len(a.evaluate(CAL)) == 1, '5 piano eliminato: via anche la scelta, ovunque')
    b.evaluate("r => { Stato.unisci(r, 'mancanti'); }", bk); ok(b.evaluate(SCELTE) == sb and [x[1] for x in b.evaluate(LETTE)] == [x[1] for x in sb], '6 backup «mancanti»: la scelta torna col piano')
    a.evaluate("() => { Stato.unisci([{ id: 'sce-ai-mai', type: 'sceltapiano', updatedAt: Date.now(), fuori: ['U1'] }]); vai('oggi'); }"); avviso(a, 'studio'); ok(len(a.evaluate(LETTE)) == 1, '5 scelta senza il suo piano: non ne nasce uno'); fine(a, b); br.close()
srv.shutdown(); print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
