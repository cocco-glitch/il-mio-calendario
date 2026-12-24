"""24/12/2026, sistema «piano» (N26, N28) sulla sincronizzazione vera (06-drive): due dispositivi con l'app e un Drive finto in comune. Dati inventati, niente rete.
- uno ricalcola mentre l'altro, senza rete, spunta gli argomenti (e il caso rovesciato): dopo le sincronizzazioni sono finiti su tutti e due, il file su Drive è uno;
- ricalcolano tutti e due con ore diverse: stesso piano, stesse spunte; una spunta tolta dopo il ricalcolo dell'altro non torna;
- un ripasso spostato a mano prima del ricalcolo dell'altro sta nel giorno del piano nuovo; nessun invio a vuoto quando non c'è più niente da dire.
Uso: python3 test/piano_sync_vera.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi
from comune_ricalcola import CREA
from drive_finto import ATTESA, Drive, a_mano, dispositivo, sync, tutto_su

QUI = os.path.dirname(os.path.abspath(__file__))
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist')); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
AIUTI = """async () => { await caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined'); window.P = () => Studio.pkPiani().find(p => p.id === 'ai-r1');
  window.L1 = u => P().giorni.flatMap(g => g.voci).filter(v => v.uid === u && v.livelloCognitivo === 1 && !v.isRipassoFSRS); }"""
FINITI = "() => [...new Set(P().giorni.flatMap(g => g.voci).filter(v => v.uid).map(v => v.uid))].filter(u => L1(u).length && L1(u).every(v => Studio.stepFatto(v.k, P()))).sort()"
SPUNTA = "async ([us, si]) => { for (const u of us) for (const v of L1(u)) if (Studio.stepFatto(v.k, P()) !== si) Studio.segnaStepAMano(v.k, P(), si); await Stato.scritto(); }"
RIC = "async ore => { const p = P(), x = await AdattaPiano.prepara(p, { ...p.vincoliAI, maxOreGiorno: ore }); PianiAI.salvaPiano(x.n); await Stato.scritto(); }"
STATO = "() => JSON.stringify([P().ric || 0, P().giorni.flatMap(g => g.voci.filter(v => v.uid).map(v => [v.k, Studio.dataVoce(v, g, 'ai-r1'), Studio.stepFatto(v.k, P())])).sort((a, b) => a[0] < b[0] ? -1 : 1)])"
FUORI = "() => { const p = P(); return p.giorni.flatMap(g => g.voci.filter(v => Studio.dataVoce(v, g, p.id) !== g.data)).length; }"

with sync_playwright() as pw:
    br = pw.chromium.launch(); drv = Drive(); a = dispositivo(br, BASE, drv); a_mano(a); a.evaluate(CREA, ['BIO', 'Biologia', 10, 24, {}, 'ai-r1']); a.evaluate(AIUTI); a.evaluate('() => Stato.scritto()'); a.evaluate("() => Drive.sincronizza(true)"); a.wait_for_function(ATTESA); tutto_su(a)
    b = dispositivo(br, BASE, drv); a_mano(b); b.evaluate("() => Drive.sincronizza(true)"); b.wait_for_function(ATTESA); tutto_su(b); b.evaluate(AIUTI)
    def giro():
        for x in (a, b, a, b): tutto_su(x)
        return a.evaluate(FINITI), b.evaluate(FINITI), a.evaluate(STATO) == b.evaluate(STATO)
    def pausa(): a.evaluate("() => new Promise(f => setTimeout(f, 5))")
    ok(a.evaluate(STATO) == b.evaluate(STATO), 'partono dallo stesso piano, arrivato da Drive')
    a.evaluate(RIC, 4); pausa(); b.evaluate(SPUNTA, [['U1', 'U2', 'U3'], True]); r = giro(); ok(r == (['U1', 'U2', 'U3'], ['U1', 'U2', 'U3'], True), 'uno ricalcola, l’altro finisce 3 argomenti: restano finiti su tutti e due (%s)' % (r,))
    b.evaluate(RIC, 6); pausa(); a.evaluate(SPUNTA, [['U4'], True]); r = giro(); ok(r == (['U1', 'U2', 'U3', 'U4'],) * 2 + (True,), 'rovesciato (%s)' % (r,))
    a.evaluate(RIC, 3); b.evaluate(RIC, 8); pausa(); a.evaluate(SPUNTA, [['U5'], True]); b.evaluate(SPUNTA, [['U6'], True]); r = giro(); ok(r == (['U1', 'U2', 'U3', 'U4', 'U5', 'U6'],) * 2 + (True,), 'ricalcolano tutti e due con ore diverse (%s)' % (r,))
    a.evaluate(RIC, 5); pausa(); b.evaluate(SPUNTA, [['U2'], False]); r = giro(); ok(r == (['U1', 'U3', 'U4', 'U5', 'U6'],) * 2 + (True,), 'spunta tolta dopo il ricalcolo dell’altro: non torna (%s)' % (r,))
    m = b.evaluate("async () => { const l = P().giorni.flatMap(g => g.voci).filter(v => v.isRipassoFSRS && !Studio.stepFatto(v.k, P())); for (const v of l.slice(3, 6)) Studio.sposta(v.k, ymd(piuGiorni(new Date(), 1)), 'ai-r1'); await Stato.scritto(); return l.length; }"); pausa(); a.evaluate(RIC, 4); r = giro(); f = [x.evaluate(FUORI) for x in (a, b)]; ok(m > 5 and f == [0, 0] and r[2], 'ripassi spostati prima del ricalcolo dell’altro: nel giorno del piano nuovo (%s)' % f)
    n = len([x for x in drv.log if 'upload' in x]); sync(a); sync(b); sync(a); ok(len([x for x in drv.log if 'upload' in x]) == n and len(drv.nomi('dati.json')) == 1, 'niente da dire: nessun invio a vuoto, un file solo su Drive'); ok(not a.errori and not b.errori, 'nessun errore di pagina %s' % (a.errori + b.errori)[:2])
    br.close()
srv.shutdown()
print('\n%s' % ('%d ERRORI' % len(err) if err else 'TUTTO OK')); raise SystemExit(1 if err else 0)
