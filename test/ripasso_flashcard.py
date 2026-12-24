"""24/12/2026 (N32, scelta dell'utente): «Flashcard» di una voce di ripasso del piano apre le carte di QUELL'argomento, anche non in scadenza. Dati inventati, servizi spenti.
Prima portava alla coda di oggi, con le carte di altri argomenti, e c'era anche senza carte.
- solo le carte dell'argomento e dei sotto-mazzi: prima le scadute, poi le meno ricordate, in fondo le mai viste; minuti veri della voce nel sottotitolo;
- una carta non in scadenza prende un voto al giorno: riaprendo, o votata prima altrove o su un altro dispositivo, «Difficile», «Bene» e «Facile» non la spostano più, «Di nuovo» sì; dal giorno dopo conta di nuovo;
- senza carte, o col mazzo eliminato, il tasto non c'è; un'altra materia, in inglese, uguale;
- i voti contano («Di nuovo» riporta la carta, «Facile» la allontana) e non cambiano le voci del piano; finiti i minuti si può continuare.
Uso: python3 test/ripasso_flashcard.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url
from comune_ricalcola import CREA

QUI = os.path.dirname(os.path.abspath(__file__))
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist')); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
# carta: [id, unità, sotto-mazzo?, scadenza o null = mai vista, stabilità]
CARTE = """l => { for (const [id, u, sm, due, s] of l) { let mz = creaMazzoPiano('ai-r1', u, u); if (sm) { Stato.salva({ ...Stato.prendi(mz), id: 'mz-sm-' + u, updatedAt: 0, nome: 'sm', padre: mz }); mz = 'mz-sm-' + u; }
  Stato.salva({ id: 'ca-' + id, type: 'carta', updatedAt: 0, mazzo: mz, f: 'Fronte ' + id, r: 'Retro ' + id, tipo: 'base' }); if (due) Stato.salva({ id: 'mem-cr-ca-' + id, type: 'memoria', updatedAt: 0, er: 'carta:ca-' + id, d: 5, s, due, ultimo: '2026-12-20', n: 2, lapsi: 0, log: [] }); } }"""
VOCE = """u => { const p = Studio.pkPiani().find(p => p.id === 'ai-r1'); for (const g of p.giorni) for (const v of g.voci) if (v.uid === u && v.isRipassoFSRS && g.data >= '2026-12-24') { window.__a = () => MenuLungo.voce(v, p, g).find(x => x.t === 'Flashcard'); const a = __a(); return [v.min, a ? a.sotto : null, MenuLungo.voce(v, p, g).map(x => x.t)]; } return null; }"""
PIANO = "() => JSON.stringify(Studio.pkPiani().map(p => p.giorni))"
MEM = "id => { const m = Stato.prendi('mem-cr-ca-' + id); return m && [m.due, m.ultimo]; }"
with sync_playwright() as pw:
    br = pw.chromium.launch()
    for cod, nome, w, scala in (('BIO', 'Biologia', 360, 1), ('HIS', 'Modern History', 360, 1.25), ('BIO', 'Biologia', 1200, 1)):
        ctx = br.new_context(viewport={'width': w, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(ctx, forza=True); pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror ' + str(e)))
        pg.clock.install(time='2026-12-14T09:00:00+01:00'); pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar'); n = '%s %d %s: ' % (nome, w, scala)
        pg.evaluate("s => { Stato.salva({ ...imp(), scala: s, modoCarte: 'gira' }); applicaTema(); }", scala)
        pg.evaluate(CREA, [cod, nome, 16, 28, {'dataTarget': '2027-01-11', 'gradino': 1, 'maxOreGiorno': 4, 'livelloIntensita': 2, 'personalizzata': True}, 'ai-r1']); pg.clock.set_fixed_time('2026-12-24T09:00:00+01:00')
        pg.evaluate(CARTE, [['nuova', 'U1', 0, None, 0], ['forte', 'U1', 0, '2027-03-01', 90], ['debole', 'U1', 1, '2027-02-01', 30], ['scaduta', 'U1', 1, '2026-12-23', 60], ['altra', 'U2', 0, '2026-12-22', 3], ['via', 'U4', 0, '2027-03-01', 60]])
        pg.evaluate("() => { const m = creaMazzoPiano('ai-r1', 'U4', 'U4'); Stato.elimina(m); }")
        a = pg.evaluate(VOCE, 'U1'); ok(a and a[1] == 'le carte di questo argomento, %d min' % a[0] and len(a[2]) <= 6, n + 'sottotitolo coi minuti veri della voce (%s)' % a)
        b, c = pg.evaluate(VOCE, 'U3'), pg.evaluate(VOCE, 'U4'); ok(b and c and b[1] is None and c[1] is None and 'Flashcard' not in b[2] + c[2] and 'Quiz' in b[2], n + 'senza carte, o col mazzo eliminato, il tasto non c’è (%s, %s)' % (b and b[2], c and c[2]))
        pg.evaluate(VOCE, 'U1'); prima = pg.evaluate(PIANO); pg.evaluate("() => { const a = __a(); a && a.f(); }")
        try: pg.locator('.carta .fronte').wait_for(timeout=4000)
        except Exception: ok(False, n + 'si apre la sessione delle carte'); ctx.close(); continue
        ordine = []
        for voto in (4, 1):   # «Facile» alla scaduta, «Di nuovo» alla debole
            ordine.append(pg.locator('.carta .fronte').inner_text().strip()); pg.locator('.carte-mostra').click(); pg.locator('.voto-%d' % voto).click()
        ordine.append(pg.locator('.carta .fronte').inner_text().strip()); tot = pg.locator('.carte-contatore').inner_text()
        ok(ordine == ['Fronte scaduta', 'Fronte debole', 'Fronte forte'], n + 'solo le sue: la scaduta, poi la meno ricordata (sotto-mazzo), poi la più forte (%s, %s)' % (ordine, tot.replace('\n', '')))
        s, d = pg.evaluate(MEM, 'scaduta'), pg.evaluate(MEM, 'debole'); ok(s[0] > '2026-12-24' and s[1] == '2026-12-24' and d[1] == '2026-12-24' and d[0] <= '2026-12-26', n + 'i voti contano: «Facile» → %s, «Di nuovo» su una carta del 1/02 → %s' % (s[0], d[0]))
        pg.clock.set_fixed_time('2026-12-24T09:20:00+01:00'); pg.locator('.carte-mostra').click(); pg.locator('.voto-3').click()
        k = pg.locator('.carte-fine button', has_text='Continua'); ok(k.count() == 1 and pg.locator('.carte-fine').count() == 1, n + 'finiti i minuti: «%s»' % (k.first.inner_text() if k.count() else '—'))
        ok(pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth && [...document.querySelectorAll('.carte-fine button')].every(b => { const r = b.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth && b.scrollWidth <= b.clientWidth + 1; })"), n + 'i tasti stanno nello schermo')
        dopo = pg.evaluate(MEM, 'forte'); pg.locator('.carte-annulla').click(); m = pg.evaluate(MEM, 'forte')
        ok(dopo[1] == '2026-12-24' and m == ['2027-03-01', '2026-12-20'] and pg.locator('.carta.girata').count() == 1, n + '«Annulla» a minuti finiti: torna la carta, con la data di prima (%s → %s)' % (dopo, m)); pg.locator('.voto-3').click()
        if os.environ.get('FOTO'): pg.screenshot(path=os.path.join(os.environ['FOTO'], 'n32-%s-%d.png' % (cod, w)))
        k.click()
        ok(pg.locator('.carta .fronte').count() == 1 and pg.locator('.carte-modi').is_visible(), n + '«Continua» riprende dalla carta dopo'); viste = []
        while pg.locator('.carta .fronte').count(): viste.append(pg.locator('.carta .fronte').inner_text().strip()); pg.locator('.carte-mostra').click(); pg.locator('.voto-3').click()
        ok(sorted(viste) == ['Fronte debole', 'Fronte nuova'] and not pg.locator('.carte-fine button', has_text='Continua').count(), n + 'restano la mai vista e quella sbagliata, poi la sessione finisce (%s)' % viste)
        ok(pg.evaluate(PIANO) == prima, n + 'le voci del piano non cambiano'); ctx.close()
    # ---------- un voto al giorno sulle carte non in scadenza ----------
    def voto(pg, g, quando='2026-12-24T09:00:00+01:00'):
        pg.clock.set_fixed_time(quando); pg.evaluate("() => __a().f()"); pg.locator('.carta .fronte').wait_for(timeout=4000); pg.locator('.carte-mostra').click(); t = pg.locator('.voto-%d small' % g).inner_text(), pg.locator('.voto-%d' % g).get_attribute('aria-label'); pg.locator('.voto-%d' % g).click(); pg.locator('.carte-fine, .carta .fronte').first.wait_for()
        f = pg.locator('.carte-fine').inner_text() if pg.locator('.carte-fine').count() else ''; pg.evaluate("() => { const b = [...document.querySelectorAll('.visore button')].find(b => /Chiudi/.test(b.textContent + (b.getAttribute('aria-label') || ''))); b && b.click(); }"); pg.wait_for_function("() => !document.querySelector('.carte-area')"); return t, f
    for nome, g in (('Difficile', 2), ('Bene', 3), ('Facile', 4)):
        ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(ctx, forza=True); pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror ' + str(e)))
        pg.clock.install(time='2026-12-14T09:00:00+01:00'); pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar'); pg.evaluate("() => Stato.salva({ ...imp(), modoCarte: 'gira' })")
        pg.evaluate(CREA, ['BIO', 'Biologia', 16, 28, {'dataTarget': '2027-01-11', 'gradino': 1, 'maxOreGiorno': 4, 'livelloIntensita': 2, 'personalizzata': True}, 'ai-r1']); pg.clock.set_fixed_time('2026-12-24T09:00:00+01:00')
        pg.evaluate(CARTE, [['una', 'U1', 0, '2027-01-05', 12]]); pg.evaluate(VOCE, 'U1'); voto(pg, g); d1 = pg.evaluate(MEM, 'una')
        t, fine = voto(pg, g); d2 = pg.evaluate(MEM, 'una'); voto(pg, g); d3 = pg.evaluate(MEM, 'una')
        ok(d1 == d2 == d3 and d1[0] > '2026-12-24', '«%s» aperto tre volte lo stesso giorno: la data resta quella del primo voto (%s, %s, %s)' % (nome, d1[0], d2[0], d3[0]))
        ok('non hanno spostato' in fine and t == ('=', nome + ', non sposta la data'), '«%s» la seconda volta: il tasto dice «=» e la fine lo spiega (%s)' % (nome, t))
        voto(pg, 1); d4 = pg.evaluate(MEM, 'una'); ok(d4[0] <= '2026-12-25', '«Di nuovo» conta anche dopo «%s» (%s)' % (nome, d4[0]))
        voto(pg, 3); d5 = pg.evaluate(MEM, 'una'); ok(d5[0] > d4[0], 'dopo un errore la carta è in scadenza: «Bene» conta (%s)' % d5[0])
        voto(pg, 3, '2026-12-24T23:59:00+01:00'); d6 = pg.evaluate(MEM, 'una'); voto(pg, 3, '2026-12-25T00:01:00+01:00'); d7 = pg.evaluate(MEM, 'una'); ok(d6 == d5 and d7[1] == '2026-12-25' and d7[0] > d5[0], 'passata la mezzanotte conta di nuovo (%s, %s)' % (d6[0], d7)); ctx.close()
    # votata prima da un'altra parte: in Studio › Ripassa (Carte.valuta) o su un altro dispositivo (record arrivato dalla sincronizzazione)
    ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(ctx, forza=True); pg = ctx.new_page(); pg.clock.install(time='2026-12-14T09:00:00+01:00'); pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => Stato.salva({ ...imp(), modoCarte: 'gira' })"); pg.evaluate(CREA, ['HIS', 'Modern History', 16, 28, {'dataTarget': '2027-01-11', 'gradino': 1, 'maxOreGiorno': 4, 'livelloIntensita': 2, 'personalizzata': True}, 'ai-r1']); pg.clock.set_fixed_time('2026-12-24T09:00:00+01:00')
    pg.evaluate(CARTE, [['qui', 'U1', 0, '2026-12-23', 12]]); pg.evaluate("() => Carte.valuta(Carte.coda()[0], 3)"); pg.evaluate(VOCE, 'U1'); a = pg.evaluate(MEM, 'qui'); voto(pg, 4); b = pg.evaluate(MEM, 'qui'); ok(a == b, 'votata prima in Studio › Ripassa: «Facile» non la sposta (%s, %s)' % (a[0], b[0]))
    pg.evaluate("() => { const m = Stato.prendi('mem-cr-ca-qui'); Stato.unisci ? Stato.unisci([{ ...m, due: '2027-01-20', ultimo: '2026-12-24', updatedAt: Date.now() + 1 }]) : Stato.rec.set(m.id, { ...m, due: '2027-01-20', updatedAt: Date.now() + 1 }); }"); a = pg.evaluate(MEM, 'qui'); voto(pg, 4); b = pg.evaluate(MEM, 'qui'); ok(a == b, 'votata oggi su un altro dispositivo: «Facile» non la sposta (%s, %s)' % (a[0], b[0])); ctx.close()
    br.close()
srv.shutdown()
print('\n%s' % ('%d ERRORI' % len(err) if err else 'TUTTO OK')); [print(' -', e) for e in err]
raise SystemExit(1 if err else 0)
