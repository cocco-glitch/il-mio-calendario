"""Mazzi dei piani (21/12/2026, ruolo C; brief approvato dall'utente il 20/12, via B). I mazzi di «Prepara la giornata» (mazzoPiano:
radice mz-pg-<piano> e un figlio per argomento) restavano senza piano quando il piano veniva eliminato.
1. «Elimina il piano» di un piano AI: due scelte. «Elimina il piano» lascia i mazzi; «Elimina piano e N mazzi (M carte)» li mette
   nel cestino come lapidi, con «Annulla» che rimette anche il piano (21/12, scout D: prima il piano restava eliminato). Il testo dice che si perde lo storico dei ripassi.
2. In Carte, i mazzi radice dei piani che non esistono più: una riga con «Tieni» ed «Elimina» (con conferma). «Tieni» si ricorda nel
   mazzo stesso: dopo la ricarica non si richiede, e un altro dispositivo, unendo i dati, non lo richiede (né lo fa ricomparire).
Due materie e due lingue (biologia IT, statistics EN). Chromium 360 px, rete chiusa, nessuna chiave AI."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, MASCOTTE_SPENTA, attesa, FERMO

QUI = os.path.dirname(os.path.abspath(__file__))
srv, BASE = servi(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist')))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# un piano AI (pacchetto) e i suoi mazzi come li crea «Prepara la giornata»: radice col titolo del piano, un figlio per argomento
PIANO = """([pid, titolo, args]) => { Stato.salva({ id: 'pk-' + pid, type: 'pacchetto', contenuto: { id: pid, tipo: 'piano', titolo, origine: 'ai_neuro', giorni: [], unita: [] } }, true);
  const r = mazzoPiano(pid); Stato.salva({ id: r, type: 'mazzo', nome: titolo }, true);
  args.forEach(([uid, nome, fronti], i) => { const f = mazzoPiano(pid, uid); Stato.salva({ id: f, type: 'mazzo', nome, padre: r }, true);
    fronti.forEach((x, j) => Stato.salva({ id: 'c-' + pid + '-' + i + '-' + j, type: 'carta', mazzo: f, f: x, r: 'risposta', tipo: 'base' }, true)); });
  return r; }"""
BIO = ['ai-bio', '🧠 Biologia entro 11 gen', [['1-1', 'Membrana', ['Che cosa sposta il trasporto attivo?', 'Di cosa è fatta la membrana?']], ['1-2', 'Mitosi', ['Quali sono le fasi della mitosi?']]]]
STAT = ['ai-stat', '🧠 Statistics by 20 Jan', [['2-1', 'Sampling', ['What is a sampling distribution?', 'What does the standard error measure?']]]]
VIVI = "(ids) => ids.map(id => { const r = Stato.rec.get(id); return r ? (r.deleted ? 'lapide' : 'vivo') : 'assente'; })"
ALBERO = "(pid) => { const r = mazzoPiano(pid); const ids = Carte.albero(r); return [r, ...ids.slice(1), ...[...Stato.rec.values()].filter(c => c.type === 'carta' && ids.includes(c.mazzo)).map(c => c.id)]; }"
ELIMINA = "async (pid) => { await caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined'); const p = Stato.prendi('pk-' + pid).contenuto; void AdattaPiano.elimina(p); }"
IN_VISTA = "(si) => document.querySelector('main').innerText.includes('Statistics by 20 Jan') === si"   # vista del piano, non Carte (lì c'è il mazzo con lo stesso nome)
CARTE = "() => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); UI.studioVista = 'carte'; vai('studio'); }"

with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    chiudi_rete(ctx, forza=True); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
    pg.evaluate(PIANO, BIO); pg.evaluate(PIANO, STAT)
    bio, stat = pg.evaluate(ALBERO, 'ai-bio'), pg.evaluate(ALBERO, 'ai-stat')
    ok(len(bio) == 6 and len(stat) == 4, 'due piani con i loro mazzi e carte (%d, %d record)' % (len(bio), len(stat)))
    pg.evaluate(CARTE); pg.wait_for_selector('.mazzo-riga')
    ok(pg.locator('[data-mazzi-orfani]').count() == 0, 'con i piani vivi nessuna riga di mazzi orfani')

    # ---- 1a. Elimina il piano (Biologia): le due scelte; «Elimina il piano» lascia i mazzi ----
    pg.evaluate(ELIMINA, 'ai-bio'); pg.wait_for_selector('dialog[open] .dialogo-titolo:has-text("Biologia entro 11 gen")')   # l'emoji 🧠 diventa un'icona
    voci = [x.strip() for x in pg.locator('dialog[open] button').all_inner_texts()]
    testo = pg.inner_text('dialog[open]')
    ok('Elimina il piano' in voci and 'Elimina piano e 3 mazzi (3 carte)' in voci, '1 due scelte, con quanti mazzi e carte (%s)' % voci)
    ok('storico dei ripassi' in testo and 'restano' in testo, '1 il testo dice che le carte restano e che eliminandole si perde lo storico dei ripassi')
    pg.locator('dialog[open] button', has_text='Elimina il piano').click(); pg.wait_for_selector('dialog[open]', state='detached')
    st = pg.evaluate(VIVI, bio)
    ok(st[0] == 'vivo' and all(x == 'vivo' for x in st) and pg.evaluate("() => Stato.rec.get('pk-ai-bio').deleted") is True, '1 «Elimina il piano»: piano nel cestino, mazzi e carte restano (%s)' % st)

    # ---- 1b. Elimina piano e mazzi (Statistics): lapidi, «Annulla» li rimette, poi di nuovo ----
    pg.evaluate("() => { UI.studioPiano = 'ai-stat'; UI.studioVista = 'piano'; vai('studio'); }"); pg.wait_for_function(IN_VISTA, arg=True)
    pg.evaluate(ELIMINA, 'ai-stat'); pg.wait_for_selector('dialog[open] .dialogo-titolo:has-text("Statistics")')
    pg.locator('dialog[open] button', has_text='Elimina piano e 2 mazzi (2 carte)').click(); pg.wait_for_selector('dialog[open]', state='detached')
    st = pg.evaluate(VIVI, stat)
    ok(all(x == 'lapide' for x in st) and pg.evaluate("() => Stato.rec.get('pk-ai-stat').deleted") is True, '1 «Elimina piano e mazzi»: piano, mazzi e carte diventano lapidi (%s)' % st)
    ok(attesa(lambda: pg.wait_for_function(IN_VISTA, arg=False, timeout=5000)), '1 il piano eliminato sparisce dalla vista')
    pg.locator('#avvisi button', has_text='Annulla').click()
    ok(attesa(lambda: pg.wait_for_function("(ids) => ids.every(id => Stato.rec.get(id) && !Stato.rec.get(id).deleted)", arg=['pk-ai-stat'] + stat, timeout=5000)), '1 «Annulla» rimette il piano, i mazzi e le carte')
    ok(attesa(lambda: pg.wait_for_function(IN_VISTA, arg=True, timeout=5000)), '1 dopo «Annulla» il piano ricompare nella vista, senza ricaricare')
    pg.evaluate(CARTE); pg.wait_for_selector('[data-mazzi-orfani]')
    ok('Statistics' not in pg.locator('[data-mazzi-orfani]').inner_text(), '1 dopo «Annulla» i suoi mazzi non sono orfani')
    # per il punto 2: elimina solo il piano, i suoi mazzi restano orfani (come quelli che l'utente ha già)
    pg.evaluate(ELIMINA, 'ai-stat'); pg.wait_for_selector('dialog[open] .dialogo-titolo:has-text("Statistics")')
    pg.locator('dialog[open] button', has_text='Elimina il piano').click(); pg.wait_for_selector('dialog[open]', state='detached')
    ok(pg.evaluate("() => Stato.rec.get('pk-ai-stat').deleted") is True and pg.evaluate(VIVI, stat) == ['vivo'] * 4, '1 «Elimina il piano» da solo: il piano va via, i mazzi restano')

    # ---- 2. Carte: riga dei mazzi orfani, «Tieni» ricordato, «Elimina» con conferma ----
    pg.evaluate(CARTE); pg.wait_for_selector('[data-mazzi-orfani]')
    riga = pg.locator('[data-mazzi-orfani]')
    t = riga.inner_text()
    ok('Biologia entro 11 gen' in t and 'Statistics by 20 Jan' in t and 'il piano non c’è più' in t and '3 carte' in t, '2 una riga per ogni mazzo orfano, con le carte (%s)' % t.replace('\n', ' | ')[:200])
    ok(riga.get_by_role('button', name='Tieni 🧠 Biologia entro 11 gen').count() == 1 and riga.get_by_role('button', name='Elimina 🧠 Biologia entro 11 gen').count() == 1, '2 «Tieni» ed «Elimina» per ogni mazzo')
    ok(not pg.evaluate("() => document.documentElement.scrollWidth > innerWidth + 1"), '2 a 360 px niente scorrimento laterale')
    pg.evaluate("() => document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove())")
    riga.scroll_into_view_if_needed(); pg.wait_for_function(FERMO); pg.screenshot(path=os.path.join(QUI, 'mazzi-orfani-360.png'))
    riga.get_by_role('button', name='Tieni 🧠 Biologia entro 11 gen').click()
    ok(attesa(lambda: pg.wait_for_function("() => !/Biologia/.test(document.querySelector('[data-mazzi-orfani]')?.innerText || '')", timeout=5000)), '2 «Tieni»: la riga del mazzo sparisce')
    ok(pg.evaluate(VIVI, bio) == ['vivo'] * 6 and pg.evaluate("(r) => Stato.rec.get(r).tenuto", bio[0]) is True, '2 «Tieni»: mazzo e carte intatti, scelta salvata nel mazzo')
    riga.get_by_role('button', name='Elimina 🧠 Statistics by 20 Jan').click()
    pg.wait_for_selector('dialog[open] .dialogo-titolo:has-text("Statistics")')
    ok('storico dei ripassi' in pg.inner_text('dialog[open]'), '2 «Elimina» chiede conferma e dice cosa si perde')
    pg.keyboard.press('Escape'); pg.wait_for_selector('dialog[open]', state='detached')
    ok(pg.evaluate(VIVI, stat) == ['vivo'] * 4, '2 Annulla della conferma: niente eliminato')
    riga.get_by_role('button', name='Elimina 🧠 Statistics by 20 Jan').click()
    pg.locator('dialog[open] button', has_text='Elimina mazzo e 2 carte').click(); pg.wait_for_selector('dialog[open]', state='detached')
    ok(pg.evaluate(VIVI, stat)[1:] == ['lapide'] * 3 and pg.evaluate(VIVI, stat)[0] == 'lapide', '2 «Elimina»: mazzi e carte diventano lapidi (%s)' % pg.evaluate(VIVI, stat))
    ok(attesa(lambda: pg.wait_for_selector('[data-mazzi-orfani]', state='detached', timeout=5000)), '2 niente più orfani: la sezione sparisce')
    # dopo la ricarica non si richiede
    dati = pg.evaluate("async () => { await Stato.scritto(); return Stato.esporta(); }")
    pg.reload(); pg.wait_for_selector('.tabbar'); pg.evaluate(CARTE); pg.wait_for_selector('.mazzo-riga')
    ok(pg.locator('[data-mazzi-orfani]').count() == 0, '2 dopo la ricarica nessuna richiesta per il mazzo tenuto')
    ok(not perr, 'nessun errore JS (%s)' % perr[:2])
    ctx.close()

    # ---- 3. Unione con un altro dispositivo: il mazzo tenuto non torna a chiedere, l'eliminato resta eliminato ----
    ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    chiudi_rete(ctx, forza=True); ctx.add_init_script(MASCOTTE_SPENTA)
    q = ctx.new_page(); qerr = []; q.on('pageerror', lambda e: qerr.append(str(e)))
    q.goto(ruolo_url(BASE + 'index.html', 'ospite')); q.wait_for_selector('.tabbar')
    # l'altro dispositivo ha i mazzi da prima (piani eliminati, nessuna scelta): li vede orfani
    q.evaluate(PIANO, BIO); q.evaluate(PIANO, STAT)
    q.evaluate("() => { for (const id of ['pk-ai-bio', 'pk-ai-stat']) Stato.elimina(id); for (const r of Stato.esporta()) if (r.type !== 'pacchetto') Stato.rec.get(r.id).updatedAt = 1; }")
    q.evaluate(CARTE); q.wait_for_selector('[data-mazzi-orfani]')
    ok(q.locator('[data-mazzi-orfani] .mazzo-orfano').count() == 2, '3 altro dispositivo prima dell\'unione: 2 mazzi orfani da decidere')
    q.evaluate("(d) => Stato.unisci(d)", dati); q.evaluate(CARTE); q.wait_for_selector('.mazzo-riga')
    ok(q.locator('[data-mazzi-orfani]').count() == 0, '3 dopo l\'unione: «Tieni» e «Elimina» del primo dispositivo valgono anche qui, nessuna richiesta')
    ok(q.evaluate(VIVI, bio) == ['vivo'] * 6 and q.evaluate(VIVI, stat) == ['lapide'] * 4, '3 mazzo tenuto vivo, mazzo eliminato in lapide (%s, %s)' % (q.evaluate(VIVI, bio), q.evaluate(VIVI, stat)))
    ok(not qerr, 'altro dispositivo: nessun errore JS (%s)' % qerr[:2])
    br.close()
srv.shutdown()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK')
raise SystemExit(1 if err else 0)
