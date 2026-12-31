"""31/12/2026 (N89.b): ciò che arriva da un altro dispositivo mentre qui si scrive nel richiamo di fine lezione o in una mappa. Due dispositivi a 360 px, IT e EN, due materie:
- R richiamo rifatto qui, o scritto intanto sull'altro: il testo di prima resta nell'appunto, con quello nuovo; lo stesso testo salvato due volte non si raddoppia;
- A l'avviso dice «aggiunto a quello di prima» solo se si è aggiunto davvero;
- C le flashcard del richiamo di prima restano, col loro ripasso, senza doppioni;
- F «Frase del legame» aperta mentre arriva un ramo: la frase si salva; M «Ricostruisci a memoria» aperto: il ramo arrivato non si perde;
- E mappa eliminata sull'altro mentre qui è aperta: chiuderla non la fa ricomparire, e lo dice; G se qui la si è cambiata, resta; V anche se è cambiata solo la revisione.
Simulati: Google e Drive (test/drive_finto.py). Il foglio del richiamo si apre con la sua funzione (il percorso dal piano è in richiamo_lezione); scrivere e salvare sono i pulsanti veri."""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo, sync, a_mano
srv, base = servi(); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → ' + str(d)[:400]))
    if not c: err.append(m)
CASI = {'it': ('Anatomia', 'Il cuore', 'Il cuore ha quattro cavità.', 'La valvola mitrale sta a sinistra.', 'atrio', 'ventricolo', 'pompa verso'),
        'en': ('Economics', 'Demand', 'Demand falls as price rises.', 'Elasticity measures the reaction.', 'price', 'income', 'depends on')}
APRI = "t => caricaChunk('richiamo.js', () => typeof RichiamoFinale !== 'undefined').then(() => RichiamoFinale.lezione({ unita: [] }, { k: 'pk~x~L1', t, uid: 'u' }))"
TESTI = "() => Stato.tutti('appunto').filter(a => !a.deleted).map(a => a.testo)"
MAPPA = "async ([t, a]) => { await Stato.salva({ id: 'mp', type: 'mappa', updatedAt: 0, titolo: t, nodi: [{ id: 'n1', t, padre: null }, { id: 'n2', t: a, padre: 'n1' }, { id: 'n3', t: 'Omega', padre: 'n1' }], legami: [] }); }"
RAMO = "async t => { await caricaChunk('mappe.js', () => typeof MappaModello !== 'undefined'); const m = JSON.parse(JSON.stringify(Stato.prendi('mp'))); MappaModello.aggiungi(m, 'n1').t = t; await Stato.salva(m); }"
CARTE = "() => Stato.tutti('carta').filter(c => !c.deleted && String(c.mazzo).startsWith('mz-ap-rich')).map(c => [c.f, c.r, (Stato.prendi('mem-cr-' + c.id) || {}).s || 0]).sort()"
NODI = "() => { const m = Stato.prendi('mp'); return m && !m.deleted ? m.nodi.map(n => [n.t, n.rel || '']).sort() : null; }"
with sync_playwright() as p:
    b = p.chromium.launch()
    def coppia():
        d = Drive(); a, c = dispositivo(b, base, d), dispositivo(b, base, d)
        for x in (a, c): x.set_viewport_size({'width': 360, 'height': 780}); a_mano(x)
        return a, c
    def fine(l, t): e = sum((x.errori for x in l), []); ok(not e, t + ': nessun errore di pagina', e); [x.context.close() for x in l]
    def richiamo(x, tit, testo=None):
        x.evaluate(APRI, tit); x.wait_for_selector('textarea[aria-label="Testo del richiamo"]')
        if testo: x.fill('textarea[aria-label="Testo del richiamo"]', testo)
    def salva(x): x.locator('button', has_text='Salva negli Appunti').click(position={'x': 10, 'y': 10}); x.wait_for_selector('textarea[aria-label="Testo del richiamo"]', state='detached')
    PIU, SALVATO = 'Richiamo aggiunto a quello di prima, negli Appunti.', 'Richiamo salvato negli Appunti.'
    def detto(x, giusto, m):   # l'avviso di quest'ultimo salvataggio, poi si puliscono
        r = x.evaluate("() => { const l = [...document.querySelectorAll('.avviso')], t = l.map(y => y.textContent).join('|'); l.forEach(y => y.remove()); return t; }"); ok(giusto in r and (PIU if giusto == SALVATO else SALVATO) not in r, m, r)
    def mappa(x): x.evaluate("() => { apriMappa('mp'); }"); x.wait_for_selector('.mp-tela .mp-t')
    for lin, (mat, tit, t1, t2, n2, n3, rel) in CASI.items():
        a, c = coppia(); richiamo(a, tit, t1); salva(a); detto(a, SALVATO, 'A %s: primo richiamo: «salvato»' % lin); richiamo(a, tit, t2); salva(a); detto(a, PIU, 'A %s: rifatto: «aggiunto a quello di prima»' % lin); r = a.evaluate(TESTI); ok(len(r) == 1 and t1 in r[0] and t2 in r[0], 'R %s: rifatto qui: restano i due testi' % lin, r)
        richiamo(a, tit, t2); salva(a); detto(a, SALVATO, 'A %s: testo uguale, non ripetuto: «salvato»' % lin); r = a.evaluate(TESTI); ok(len(r) == 1 and r[0].count(t2) == 1, 'R %s: lo stesso testo non si raddoppia' % lin, r); fine([a, c], 'R ' + lin)
        # C le flashcard nate dal richiamo: quella di prima resta, con il suo ripasso; la stessa riga riscritta non fa una seconda carta
        a, c = coppia(); q1, q2 = t1[:-1] + '? :: ' + n2, t2[:-1] + '? :: ' + n3; richiamo(a, tit, t1 + '\n' + q1); salva(a)
        a.evaluate("async () => { const c = Stato.tutti('carta').find(c => String(c.mazzo).startsWith('mz-ap-rich')); await Stato.salva({ id: 'mem-cr-' + c.id, type: 'memoria', updatedAt: 0, er: 'cr:' + c.id, d: 5, s: 7, due: '2027-01-09', ultimo: '2027-01-02', n: 1, lapsi: 0, log: [] }); }")
        richiamo(a, tit, t2 + '\n' + q2 + '\n' + q1); salva(a); sync(a); sync(c); att = sorted([[t1[:-1] + '?', n2, 7], [t2[:-1] + '?', n3, 0]]); r = [x.evaluate(CARTE) for x in (a, c)]; ok(r == [att, att], 'C %s: richiamo rifatto: la flashcard di prima resta col suo ripasso, nessun doppione' % lin, r)
        richiamo(a, tit, t2 + ' bis'); salva(a); r = a.evaluate(CARTE); ok(r == att, 'C %s: rifatto senza righe carta: le due carte restano' % lin, r); fine([a, c], 'C ' + lin)
        a, c = coppia(); richiamo(a, tit, t1); richiamo(c, tit, t2); salva(c); sync(c); sync(a); r = a.locator('textarea[aria-label="Testo del richiamo"]').input_value(); ok(r == t1, 'R %s: l’arrivo non tocca ciò che si sta scrivendo' % lin, r)
        salva(a); sync(a); sync(c); r = [x.evaluate(TESTI) for x in (a, c)]; ok(r[0] == r[1] and all(t in ' '.join(r[0]) for t in (t1, t2)), 'R %s: arrivato mentre si scrive: restano i due, uguali ovunque' % lin, r); fine([a, c], 'R2 ' + lin)
        a, c = coppia(); a.evaluate(MAPPA, [tit, n2]); sync(a); sync(c); mappa(a); a.locator('.mp-nodo', has_text=n2).click(button='right'); a.wait_for_function("() => { if (document.querySelector('dialog.dialogo-sfondo input')) return true; [...document.querySelectorAll('.lungo-voce')].find(x => /Frase del legame/.test(x.textContent))?.click(); return false; }", polling=300)   # il menu appena nato ignora il tocco che lo ha aperto
        c.evaluate(RAMO, n3); sync(c); sync(a); a.locator('dialog.dialogo-sfondo').locator('input, textarea').first.fill(rel); a.locator('dialog.dialogo-sfondo input').press('Enter'); a.locator('dialog.dialogo-sfondo').wait_for(state='detached'); a.locator('.mp button', has_text='Chiudi').first.click(); a.wait_for_selector('.mp-tela', state='detached')
        sync(a); sync(c); r = [x.evaluate(NODI) for x in (a, c)]; ok(r[0] == r[1] == sorted([[tit, ''], ['Omega', ''], [n2, rel], [n3, '']]), 'F %s: la frase scritta mentre arriva un ramo si salva' % lin, r); fine([a, c], 'F ' + lin)
        a, c = coppia(); a.evaluate(MAPPA, [tit, n2]); sync(a); sync(c); mappa(a); a.locator('[aria-label="Altro della mappa"]').click(); a.locator('button', has_text='Ricostruisci a memoria').click()
        a.locator('button', has_text='Controlla').wait_for(); c.evaluate(RAMO, n3); sync(c); sync(a); a.locator('.mp-rc-barra button', has_text='Esci').click(); a.locator('.mp button', has_text='Chiudi').first.click(); a.wait_for_selector('.mp-tela', state='detached')
        sync(a); sync(c); r = [x.evaluate(NODI) for x in (a, c)]; ok(r[0] == r[1] == sorted([[tit, ''], ['Omega', ''], [n2, ''], [n3, '']]), 'M %s: ramo arrivato durante «Ricostruisci a memoria»: resta' % lin, r); fine([a, c], 'M ' + lin)
        a, c = coppia(); a.evaluate(MAPPA, [tit, n2]); sync(a); sync(c); mappa(a); c.evaluate("async () => { Stato.elimina('mp'); await Stato.scritto(); }"); sync(c); sync(a)
        a.locator('.mp button', has_text='Chiudi').first.click(); a.wait_for_selector('.mp-tela', state='detached'); sync(a); sync(c); r = [x.evaluate(NODI) for x in (a, c)]; ok(r == [None, None], 'E %s: mappa eliminata altrove: non ricompare' % lin, r)
        ok("Questa mappa non c'è più: è stata eliminata da un altro dispositivo." in a.evaluate("() => [...document.querySelectorAll('.avviso')].map(x => x.textContent).join('|')"), 'E %s: e lo dice' % lin); fine([a, c], 'E ' + lin)
        # H (trovato da D) aperta e chiusa qui senza cambiare niente, prima di ricevere l'eliminazione: chiudere non la riscrive. Anche dopo un ramo arrivato, o uno scritto qui, già sincronizzati
        for caso in ('intatta', 'ramo arrivato', 'ramo scritto qui'):
            a, c = coppia(); a.evaluate(MAPPA, [tit, n2]); sync(a); sync(c); a.evaluate(RAMO, 'Alfa'); sync(a); sync(c); mappa(a)
            if caso == 'ramo arrivato': c.evaluate(RAMO, n3); sync(c); sync(a); a.wait_for_function("t => document.querySelector('.mp-tela').textContent.includes(t)", arg=n3)
            if caso == 'ramo scritto qui':
                a.locator('.mp-tela .mp-t', has_text=n2).first.click(); a.keyboard.press('Tab'); a.wait_for_function("() => document.activeElement && document.activeElement.isContentEditable"); a.keyboard.type(n3); a.keyboard.press('Enter')
                a.wait_for_function("t => Stato.prendi('mp').nodi.some(n => n.t === t)", arg=n3); sync(a); sync(c)
            c.evaluate("async () => { Stato.elimina('mp'); await Stato.scritto(); }"); sync(c); v = a.evaluate("() => Stato.prendi('mp').updatedAt")
            a.locator('.mp button', has_text='Chiudi').first.click(); a.wait_for_selector('.mp-tela', state='detached'); w = a.evaluate("() => Stato.prendi('mp').updatedAt"); sync(a); sync(c); r = [x.evaluate(NODI) for x in (a, c)]
            ok(v == w and r == [None, None], 'H %s, %s: aperta e chiusa senza cambiare: non riscritta, resta eliminata' % (lin, caso), [v == w, r]); fine([a, c], 'H ' + lin)
        # V l'eliminazione arriva mentre la mascotte sta correggendo: la revisione, già pagata, resta con la sua mappa. Finta la mascotte (MappaRevisione.apri): scrive il voto come fa lei, nodi e legami uguali
        a, c = coppia(); a.evaluate(MAPPA, [tit, n2]); sync(a); sync(c); mappa(a); a.evaluate("() => caricaChunk('mappe-revisione.js', () => typeof MappaRevisione !== 'undefined').then(() => { MappaRevisione.apri = async (m, o) => { window.__fine = () => o.cambia(() => { m.revisione = { voto: 26, note: [] }; }); }; })")
        a.locator('[aria-label="Altro della mappa"]').click(); a.locator('button', has_text='Revisione della mascotte').click(); a.wait_for_function("() => window.__fine"); c.evaluate("async () => { Stato.elimina('mp'); await Stato.scritto(); }"); sync(c); sync(a)
        a.evaluate("() => window.__fine()"); a.locator('.mp button', has_text='Chiudi').first.click(); a.wait_for_selector('.mp-tela', state='detached'); sync(a); sync(c)
        r = [x.evaluate("() => { const m = Stato.prendi('mp'); return m && m.revisione && m.revisione.voto; }") for x in (a, c)]; ok(r == [26, 26], 'V %s: eliminata altrove durante la revisione: mappa e voto restano' % lin, r); fine([a, c], 'V ' + lin)
        # G eliminata altrove ma cambiata qui: ciò che si è scritto qui resta, su tutti e due
        a, c = coppia(); a.evaluate(MAPPA, [tit, n2]); sync(a); sync(c); mappa(a); a.locator('.mp-tela .mp-t', has_text=n2).first.click(); a.keyboard.press('Tab'); a.wait_for_function("() => document.activeElement && document.activeElement.isContentEditable"); a.keyboard.type(n3)
        c.evaluate("async () => { Stato.elimina('mp'); await Stato.scritto(); }"); sync(c); sync(a); a.keyboard.type(' x'); a.keyboard.press('Enter'); a.locator('.mp button', has_text='Chiudi').first.click(); a.wait_for_selector('.mp-tela', state='detached')
        sync(a); sync(c); r = [x.evaluate(NODI) for x in (a, c)]; ok(r[0] == r[1] and r[0] and [n3 + ' x', ''] in r[0], 'G %s: eliminata altrove e cambiata qui: resta, con ciò che si è scritto' % lin, r); fine([a, c], 'G ' + lin)
    b.close()
srv.shutdown(); print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
