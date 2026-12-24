"""24/12/2026 (N32, scelta dell'utente): «Flashcard» di una voce di ripasso del piano apre le carte di QUELL'argomento, anche non in scadenza. Dati inventati, servizi spenti.
Prima portava alla coda di oggi, con le carte di altri argomenti, e c'era anche senza carte.
- solo le carte dell'argomento e dei sotto-mazzi: prima le scadute, poi le meno ricordate, in fondo le mai viste; minuti veri della voce nel sottotitolo;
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
    br.close()
srv.shutdown()
print('\n%s' % ('%d ERRORI' % len(err) if err else 'TUTTO OK')); [print(' -', e) for e in err]
raise SystemExit(1 if err else 0)
