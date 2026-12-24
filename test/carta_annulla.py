"""24/12/2026: «Annulla» sull'ultimo voto di una flashcard. Prima un voto dato per sbaglio non si poteva correggere.
- A1 nei quattro modi (Auto, Gira, Scelta, Scrivi): il pulsante porta il nome del voto appena dato; al tocco torna la stessa carta, girata, coi quattro voti; registro, stato e data tornano quelli di prima;
- A2 «Di nuovo» aveva rimesso la carta in coda: annullato, la coda e il conto finale tornano giusti; A3 sull'ultima carta, dalla schermata finale, e la «Serie migliore» non conta i voti annullati; A4 ripasso libero: nessuna data toccata; A5 vale solo per l'ultimo voto;
- A6 due dispositivi: annullato e rivotato dopo l'invio, il voto sbagliato non rientra; A7 360, 390, 430 px e testo 1,25: pulsante da 44 px, staccato dai voti, niente fuori;
- A8 a tempo scaduto torna la carta, non la schermata finale; il pulsante resta dopo «Continua» e cambiando modo; annullare con la carta dopo già risposta non falsa la «Serie migliore»;
- A9 un voto che non contava (carta già votata oggi, N32) si annulla senza toccare le date, e la frase «non hanno spostato le date» va via con lui.
Dati inventati. Simulati: Google Drive e accesso."""
import datetime
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo, sync, a_mano
srv, BASE = servi(); err = []; T = [0]
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
def ora(pg, g=0): T[0] += 60; pg.clock.set_fixed_time(datetime.datetime(2026, 12, 24, 10, tzinfo=datetime.timezone.utc) + datetime.timedelta(days=g, seconds=T[0]))
CARTE = [('Che cosa innerva il nervo %s?' % n, r) for n, r in (('IV', 'Obliquo superiore'), ('VI', 'Retto laterale'), ('VII', 'Muscoli mimici'), ('XI', 'Trapezio'), ('XII', 'Lingua'))]
DATI = "l => { Stato.salva({ id: 'mz-n', type: 'mazzo', nome: 'Nervi', updatedAt: 0 }, true); l.forEach(([f, r], i) => Stato.salva({ id: 'cr-' + i, type: 'carta', mazzo: 'mz-n', tipo: 'base', f, r, updatedAt: 0 }, true)); }"
MEM = "() => [0, 1, 2, 3, 4].map(i => { const m = Stato.prendi('mem-cr-cr-' + i); return m ? [m.log.map(x => x[1]).join(''), m.n, m.lapsi, m.due, +m.s.toFixed(4), +m.d.toFixed(4)] : null; })"
def nuovo(b, d=None, dati=True):
    pg = dispositivo(b, BASE, d or Drive()); a_mano(pg); ora(pg)
    if dati: pg.evaluate(DATI, CARTE)
    return pg
def apri(pg, modo='gira', opz=''): pg.evaluate("m => { const i = imp(); i.modoCarte = m; Stato.salva(i, true); document.querySelectorAll('.visore, dialog').forEach(x => x.remove()); avviaCarte(undefined, 'Prova', { coda: Carte.voci(['mz-n']) %s }); }" % opz, modo); pg.wait_for_selector('.carta')
fronte = lambda pg: pg.locator('.carta .fronte').inner_text().strip()
conta = lambda pg: pg.evaluate("() => document.querySelector('.carte-contatore').textContent.replace(/\\s/g, '')")
an = lambda pg: pg.locator('.carte-annulla')
def vota(pg, g):
    pg.locator('.carte-mostra').click()
    pg.locator('.voto-%d' % g).click()
def tornata(pg, q): return fronte_txt(pg) == q and pg.locator('.carta.girata').count() == 1 and pg.locator('.voto').count() == 4 and an(pg).count() == 0
fronte_txt = lambda pg: pg.evaluate("() => (document.querySelector('.carta .fronte')?.textContent || '').trim()")
with sync_playwright() as p:
    b = p.chromium.launch(); pg = nuovo(b)
    for g in (-12, -5):
        ora(pg, g); pg.evaluate("g => [0, 1, 2].forEach(i => Carte.valuta({ c: Stato.prendi('cr-' + i), rev: false }, 3, 4 + g * 0, 'gira'))", g)
    ora(pg)
    for modo in ('auto', 'gira', 'scelta', 'scrivi'):
        prima = pg.evaluate(MEM); apri(pg, modo); q = fronte_txt(pg); nessuno = an(pg).count()
        qui = pg.evaluate("() => document.querySelector('.carte-opzioni') ? 'scelta' : document.querySelector('.carte-campo') ? 'scrivi' : 'gira'"); ok(qui == modo or modo == 'auto', 'A1 %s: la carta è in modo %s' % (modo, qui))
        if qui == 'scelta': pg.locator('.opzione').first.click(); pg.locator('.carte-area .bottoni .btn').first.click()
        elif qui == 'scrivi': pg.locator('.carte-campo').fill('non so'); pg.get_by_role('button', name='Verifica').click(); pg.locator('.carte-area .bottoni .btn').first.click()
        else: vota(pg, 1)
        t = an(pg).inner_text().strip(); dopo = pg.evaluate(MEM); an(pg).click(); r = pg.evaluate(MEM)
        ok(nessuno == 0 and t in ('Annulla «Di nuovo»', 'Annulla «Bene»') and dopo != prima and r == prima and tornata(pg, q), 'A1 %s: %s, la carta torna girata coi quattro voti e i ripassi com’erano' % (modo, t))
        pg.locator('.voto-4').click(); ok(an(pg).inner_text().strip() == 'Annulla «Facile»' and pg.evaluate(MEM)[0][0] == (prima[0][0] + '4'), 'A1 %s: rivotata «Facile» %s' % (modo, pg.evaluate(MEM)[0][0])); an(pg).click()
    apri(pg); vota(pg, 1); c1 = conta(pg); an(pg).click(); c2 = conta(pg); pg.locator('.voto-3').click(); vota(pg, 3); q = fronte_txt(pg); r = pg.evaluate(MEM)
    ok(c1 == '2/6' and c2 == '1/5' and an(pg).count() == 1, 'A2 «Di nuovo» aggiunge la carta in coda (%s), annullato la toglie (%s); A5 un pulsante solo, per l’ultimo voto' % (c1, c2))
    for _ in range(3): vota(pg, 3)
    fine = pg.locator('.carte-fine-num').inner_text(); t = an(pg).inner_text().strip(); an(pg).click(); tor = conta(pg), pg.locator('.voto').count(); pg.locator('.voto-1').click()
    ok(fine == '5/5' and t == 'Annulla «Bene»' and tor == ('5/5', 4) and conta(pg) == '6/6', 'A3 dalla schermata finale (%s) si torna all’ultima carta; ora «Di nuovo» la rimette in coda' % fine)
    vota(pg, 3); ok(pg.locator('.carte-fine-num').inner_text() == '5/6', 'A3 conto finale giusto: %s' % pg.locator('.carte-fine-num').inner_text())
    apri(pg)
    for _ in range(3): vota(pg, 3)
    for _ in range(6): an(pg).click(); pg.locator('.voto-3').click()
    for _ in range(2): vota(pg, 3)
    t = pg.locator('.cp-traguardo').all_inner_texts(); ok(t[0].split('\n')[0] == '5' and pg.locator('.carte-fine-num').inner_text() == '5/5', 'A3 sei voti annullati non gonfiano e non azzerano la «Serie migliore»: %s, attesa 5' % t)
    prima = pg.evaluate(MEM); pg.evaluate("() => { document.querySelectorAll('.visore, dialog').forEach(x => x.remove()); const l = Carte.voci(['mz-n']); avviaCarte(undefined, 'Libero', { coda: l, libere: new Set(l) }); }"); q = fronte_txt(pg); vota(pg, 1); an(pg).click()
    ok(pg.evaluate(MEM) == prima and tornata(pg, q) and conta(pg) == '1/5', 'A4 ripasso libero: si torna alla carta, nessuna data cambiata')
    prima = pg.evaluate(MEM); apri(pg, opz=", fine: Date.now() + 1000, continua: true"); q = fronte_txt(pg); ora(pg); vota(pg, 1); f1 = pg.locator('.carte-fine').count(); an(pg).click()
    ok(f1 == 1 and pg.evaluate(MEM) == prima and tornata(pg, q), 'A8 tempo scaduto: «Annulla» riporta la carta, non la schermata finale')
    if pg.locator('.voto-4').count() == 1: pg.locator('.voto-4').click()
    pg.get_by_role('button', name='Continua').click(); c1 = conta(pg); t = an(pg).all_inner_texts(); ok(c1 == '2/5' and t == ['Annulla «Facile»'], 'A8 dopo «Continua» il ripasso è ancora aperto e il pulsante resta: %s %s' % (c1, t))
    if t: an(pg).click(); ok(tornata(pg, q) and conta(pg) == '1/5' and pg.evaluate(MEM) == prima, 'A8 dopo «Continua» torna la carta giusta, con tutta la coda')
    apri(pg); vota(pg, 3); pg.locator('.carte-modi button', has_text='Scelta').click(); t = an(pg).all_inner_texts(); ok(t == ['Annulla «Bene»'], 'A8 cambiando modo il pulsante resta: %s' % t)
    giusta = lambda: pg.evaluate("() => { const f = document.querySelector('.carta .fronte').textContent.trim(), c = Stato.tutti('carta').find(c => c.f === f); [...document.querySelectorAll('.opzione')].find(o => o.textContent.includes(c.r)).click(); }")
    apri(pg, 'scelta'); giusta(); pg.locator('.carte-area .bottoni .btn').first.click(); giusta(); an(pg).click(); pg.locator('.voto-3').click()
    for _ in range(4): giusta(); pg.locator('.carte-area .bottoni .btn').first.click()
    t = pg.locator('.cp-traguardo').all_inner_texts(); ok(t[0].split('\n')[0] == '5' and pg.locator('.carte-fine-num').inner_text() == '5/5', 'A8 annullato con la carta dopo già risposta, la «Serie migliore» è giusta: %s, attesa 5' % t)
    ora(pg); pg.evaluate("() => { document.querySelectorAll('.visore, dialog').forEach(x => x.remove()); const i = imp(); i.modoCarte = 'gira'; Stato.salva(i, true); const c = { c: Stato.prendi('cr-0'), rev: false }; Carte.valuta(c, 4, 5, 'gira'); avviaCarte(undefined, 'Una', { coda: [c] }); }"); prima = pg.evaluate(MEM); LIB = 'non hanno spostato le date'
    vota(pg, 3); f1 = LIB in pg.locator('.carte-fine').inner_text(); an(pg).click(); tor = pg.evaluate(MEM) == prima and pg.locator('.voto-3 small').inner_text() == '='; pg.locator('.voto-1').click(); vota(pg, 3); f2 = LIB in pg.locator('.carte-fine').inner_text()
    ok(f1 and tor and not f2 and pg.evaluate(MEM)[0][0] == prima[0][0] + '13', 'A9 carta già votata oggi: annullato un voto che non contava, le date restano e la frase finale sparisce; «Di nuovo» conta'); pg.context.close()
    d = Drive(); a, c = nuovo(b, d), nuovo(b, d, False); pari = lambda: [(ora(x), sync(x)) for _ in range(2) for x in (a, c)]
    pari(); ora(a); apri(a); vota(a, 1); pari(); visto = c.evaluate(MEM)[0][0]; ora(a); an(a).click(); ora(a); a.locator('.voto-4').click(); pari(); r = a.evaluate(MEM)[0], c.evaluate(MEM)[0]
    ok(visto == '1' and r[0] == r[1] and r[0][:3] == ['4', 1, 0], 'A6 «Di nuovo» era già sull’altro dispositivo: annullato e votato «Facile», resta solo quello su tutti e due %s' % (r,)); a.context.close(); c.context.close()
    for larg, scala in ((360, 1), (390, 1), (430, 1), (360, 1.25)):
        q = nuovo(b); q.set_viewport_size({'width': larg, 'height': 740}); q.evaluate("s => { Stato.salva({ ...imp(), scala: s }, true); applicaTema(); }", scala); apri(q); vota(q, 2); q.locator('.carte-mostra').click(); q.wait_for_function("() => document.getAnimations().every(a => a.playState !== 'running')")
        r = q.evaluate("() => { const a = document.querySelector('.carte-annulla').getBoundingClientRect(), v = document.querySelector('.carte-voti').getBoundingClientRect(); return [Math.round(a.height), Math.round(a.top - v.bottom), a.left >= 0 && a.right <= innerWidth, a.bottom <= innerHeight]; }")
        ok(r[0] >= 44 and r[1] >= 12 and r[2] and r[3], 'A7 %d px, testo %s: alto %d, a %d px dai voti, dentro lo schermo' % (larg, scala, r[0], r[1])); q.context.close()
    b.close()
print('\nTUTTO OK' if not err else '\nERRORI: %d' % len(err)); raise SystemExit(1 if err else 0)
