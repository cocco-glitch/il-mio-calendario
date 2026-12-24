"""24/12/2026 (N36, richiesta dell'utente): «Prepara tutti per Claude», 20 PDF con un tocco. Dati inventati, Drive finto con file e testi in memoria.
- la cartella dice quanti sono da preparare e quanti pronti (una ricerca sola su Drive); un PDF alla volta, mai due insieme in memoria; avanzamento, poi il conto finale;
- un PDF protetto e uno sparito non fermano gli altri: nome, motivo e «Riprova questi»; rete caduta, accesso scaduto e Drive pieno fermano la coda, senza segnare errori a tutti;
- app chiusa a metà: alla riapertura «Riprendi», niente rifatto e nessun doppione su Drive; «Ferma»; dai libri selezionati e dopo «Aggiungi»; cambiando pagina resta la pillola;
- PDF solo sul dispositivo: copiato una volta; 360 px, testo 1,25.
Uso: python3 test/prepara_tutti.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi
from comune_prepara import CARTELLA, LIBRI, RIQ, STRETTO, strumenti, testo
from drive_finto import Drive, dispositivo

QUI = os.path.dirname(os.path.abspath(__file__))
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist')); err = []

with sync_playwright() as pw:
    br = pw.chromium.launch(); ok, pagina, apri, aspetta, scorri = strumenti(br, BASE, err)
    # A. venti libri, due già pronti, uno protetto, uno sparito; italiano e inglese, testo 1 e 1,25
    for cod, mat, pre, scala in (('BIO', 'Biologia', 'Lezione', 1), ('HIS', 'Modern History', 'Lecture', 1.25)):
        n = mat + ': '; ctx, pg = pagina(cod=cod, mat=mat, pre=pre, scala=scala, ms=15, rompi={'drv07': 'pwd', 'drv13': 'HTTP 404: File not found'})
        pg.evaluate("() => { for (const k of ['01', '02']) { __d.testi['testo-drv' + k + '-' + sha256Hex('2026-12-01T10:00:00Z').slice(0, 8) + '.json'] = 1; const l = Stato.prendi(Stato.tutti('libro').find(l => l.pdf[0].id === 'drv' + k).id); Stato.salva({ ...l, pdf: [{ ...l.pdf[0], driveModificato: '2026-12-01T10:00:00Z' }] }, true); } }"); r0 = pg.evaluate("() => __d.ricerche"); apri(pg, mat)
        aspetta(pg, 'Prepara tutti'); t = testo(pg); ok('Prepara tutti per Claude (18)' in t and '2 sono già pronti' in t and pg.evaluate("() => __d.ricerche") == r0 + 1, n + '18 da preparare, 2 pronti, una ricerca sola (%s)' % t.replace('\n', ' ')[:70]); ok(pg.evaluate(STRETTO), n + 'il tasto sta nello schermo')
        if os.environ.get('FOTO'): pg.screenshot(path=os.path.join(os.environ['FOTO'], 'n36-tasto-%s.png' % cod))
        pg.locator(RIQ + ' .btn', has_text='Prepara tutti').click(); aspetta(pg, r'[3-6] di 18'); t = testo(pg); ok(pg.evaluate('() => Schermo.occupato() && !Aggiornamento.libero()'), n + 'mentre lavora l’app non si ricarica da sola (N34)'); ok('«' + pre in t and 'Ferma' in t and 'Tieni l’app aperta e lo schermo acceso' in t, n + 'avanzamento (%s)' % t.replace('\n', ' ')[:80]); ok(pg.evaluate(STRETTO), n + 'avanzamento nello schermo')
        if os.environ.get('FOTO'): pg.screenshot(path=os.path.join(os.environ['FOTO'], 'n36-corso-%s.png' % cod))
        pg.evaluate("() => vai('oggi')"); pg.locator('[data-prepara-pillola]').wait_for(timeout=5000); p1 = pg.locator('[data-prepara-pillola]').inner_text(); ok('di 18' in p1, n + 'in un’altra pagina resta la pillola (%s)' % p1.strip())
        pg.locator('[data-prepara-pillola]').click(); pg.locator(RIQ).wait_for() if pg.locator('.bib-riga').count() else apri(pg, mat); aspetta(pg, 'pronti per Claude, 2 no'); t = testo(pg)
        ok('16 pronti per Claude, 2 no' in t and pre + ' 07' in t and 'protetto da password' in t and pre + ' 13' in t and 'Non c’è più su Drive' in t and 'Riprova questi 2' in t, n + 'fine: quali no e perché (%s)' % t.replace('\n', ' ')[:150]); ok(pg.evaluate(STRETTO), n + 'conto finale nello schermo')
        if os.environ.get('FOTO'): pg.screenshot(path=os.path.join(os.environ['FOTO'], 'n36-fine-%s.png' % cod))
        d = pg.evaluate("() => ({ ...__d, max: __max })"); ok(d['max'] == 1 and len(d['testi']) == 18 and set(d['testi'].values()) == {1} and 'drv01' not in d['scarichi'], n + 'un PDF alla volta (%d insieme), 16 testi nuovi scritti una volta, i pronti non riscaricati' % d['max'])
        pg.evaluate("() => { window.__rompi = {}; }"); pg.locator(RIQ + ' .btn', has_text='Riprova').click(); pg.wait_for_function("() => Object.keys(__d.testi).length === 20 && !localStorage.getItem('imc-prepara-claude')", timeout=15000)
        ok(set(pg.evaluate("() => Object.values(__d.testi)")) == {1} and 'pronti per Claude' in pg.locator('#avvisi').inner_text(), n + '«Riprova questi» rifà solo i 2, poi la coda si svuota'); apri(pg, mat); aspetta(pg, 'Tutti pronti per Claude'); ok(not pg.locator(RIQ + ' button').count(), n + 'tutti pronti: niente tasto, lo dice'); ctx.close()

    # B. app chiusa a metà, anche durante un libro: si riprende, niente doppioni; il libro interrotto ricomincia
    ctx, pg = pagina(ms=60); apri(pg); aspetta(pg, 'Prepara tutti'); pg.locator(RIQ + ' .btn', has_text='Prepara tutti').click(); aspetta(pg, '6 di 20'); disco = pg.evaluate("() => __d"); pg.close(run_before_unload=False)
    c2, pg = pagina(n=0, disco=disco, ctx=ctx); pg.locator('[data-prepara-pillola]').wait_for(timeout=9000); t = pg.locator('[data-prepara-pillola]').inner_text(); ok('interrotta' in t and '15 rimasti' in t, 'riaperta l’app: «%s»' % t.strip()); ok(pg.evaluate('() => Aggiornamento.libero() && !Schermo.occupato()'), 'una coda interrotta, con la pillola a schermo, non trattiene gli aggiornamenti dell’app')
    pg.evaluate(LIBRI, [20, 'BIO', 'Biologia', 'Lezione', 0]) if not pg.evaluate("() => Stato.tutti('libro').length") else None; apri(pg); aspetta(pg, 'Riprendi'); t = testo(pg); ok('5 pronti, 15 rimasti' in t, 'nella cartella «Riprendi (15)» (%s)' % t.replace('\n', ' ')[:90])
    if os.environ.get('FOTO'): pg.screenshot(path=os.path.join(os.environ['FOTO'], 'n36-riprendi.png'))
    prima = dict(pg.evaluate("() => __d.scarichi")); pg.locator(RIQ + ' .btn', has_text='Riprendi').click(); pg.wait_for_function("() => !localStorage.getItem('imc-prepara-claude')", timeout=20000); d = pg.evaluate("() => __d")
    ok(len(d['testi']) == 20 and max(d['testi'].values()) == 1 and all(d['scarichi']['drv%02d' % i] == prima.get('drv%02d' % i) for i in range(1, 6)), 'ripresa: 20 testi, nessun doppione, i primi 5 non riscaricati'); ctx.close()

    # B2. coda ferma: la pillola torna dopo la ricarica, da ogni scheda, e uscendo dalla cartella; toccata apre la cartella con «Riprendi»
    ctx, pg = pagina(n=3, cod='HIS', mat='Modern History', pre='Lecture'); pg.evaluate("() => localStorage.setItem('imc-prepara-claude', JSON.stringify({ resta: ['lib-Lecture03'], tot: 3, err: [], ferma: 'La rete si è interrotta.' }))"); PIL = pg.locator('[data-prepara-pillola]'); viste = []
    for dove in ('oggi', 'biblioteca'):
        pg.evaluate('d => vai(d)', dove); pg.reload(); PIL.wait_for(timeout=9000); viste.append(PIL.inner_text())
    ok(viste == ['Preparazione interrotta · 1 rimasto'] * 2, 'coda ferma e app ricaricata: la pillola torna senza aprire la cartella (%s)' % viste)
    # 24/12: in pila con un'altra pillola: tutte e due dentro #pillole, intere nello schermo e toccabili ai quattro angoli, una sopra l'altra
    pg.evaluate("() => impila(h('div.audio-pillola.pronta', { role: 'status', id: 'altra' }, h('button.audio-fine', { type: 'button' }, '✓ 30/30 pronte — Apri')))"); r = pg.evaluate("""async () => { await Promise.all(document.getAnimations().filter(a => a.effect.getTiming().iterations !== Infinity).map(a => a.finished.catch(() => 0)));
      const l = [document.querySelector('[data-prepara-pillola]'), document.querySelector('#altra')], q = l.map(x => x.getBoundingClientRect()), m = 12; return { pila: l.every(x => x.parentElement.id === 'pillole'), dentro: q.every(r => r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight), stacco: Math.max(q[0].top - q[1].bottom, q[1].top - q[0].bottom),
        toccabili: l.every((x, i) => [[q[i].left + m, q[i].top + m], [q[i].right - m, q[i].top + m], [q[i].left + m, q[i].bottom - m], [q[i].right - m, q[i].bottom - m]].every(([a, b]) => x.contains(document.elementFromPoint(a, b)))) }; }""")
    ok(r['pila'] and r['dentro'] and r['toccabili'] and r['stacco'] >= 0, 'con una seconda pillola a 360 px: in pila, intere e toccabili tutte e due (%s)' % r); pg.evaluate("() => document.querySelector('#altra').remove()")
    PIL.click(); aspetta(pg, 'Riprendi'); ok(PIL.count() == 1 and not PIL.is_visible() and pg.locator('.bib-riga').count() == 3, 'toccata, apre la cartella del libro rimasto, con «Riprendi»; lì la pillola non serve')
    pg.evaluate("() => vai('oggi')"); ok(PIL.is_visible(), 'uscendo dalla cartella la pillola torna'); pg.evaluate("() => vai('biblioteca')"); aspetta(pg, 'Riprendi'); pg.locator(RIQ + ' .btn', has_text='Lascia stare').click(); pg.evaluate("() => vai('oggi')"); ok(PIL.count() == 0, '«Lascia stare»: niente pillola')
    pg.evaluate("() => localStorage.setItem('imc-prepara-claude', JSON.stringify({ resta: ['lib-Lecture02', 'lib-Lecture03'], tot: 3, err: [], ferma: 'La rete si è interrotta.' }))"); pg.reload(); PIL.wait_for(timeout=9000); pg.evaluate("() => Stato.elimina('lib-Lecture02')"); a = PIL.count(); pg.evaluate("async () => { await Stato.salva({ ...Stato.prendi('lib-Lecture03'), pdf: [] }); }"); PIL.wait_for(state='detached', timeout=3000); ok(a == 1 and not pg.evaluate("() => localStorage.getItem('imc-prepara-claude')"), 'eliminati tutti i libri rimasti (uno, poi nel cestino i PDF dell’altro): la pillola se ne va'); ctx.close()

    # C. la rete cade: riprova da sola; se resta giù la coda si ferma e nessun libro è segnato come sbagliato
    ctx, pg = pagina(n=5, rompi={'byte-drv03': {'t': 'Failed to fetch', 'volte': 1}}); pg.clock.install(); apri(pg); aspetta(pg, 'Prepara tutti'); pg.locator(RIQ + ' .btn', has_text='Prepara tutti').click(); aspetta(pg, 'riprovo'); pg.clock.run_for(2500); pg.wait_for_function("() => !localStorage.getItem('imc-prepara-claude')", timeout=9000); ok(len(pg.evaluate("() => __d.testi")) == 5, 'rete giù per un momento: riprova da sola e finisce'); ctx.close()
    ctx, pg = pagina(n=5, rompi={'byte-drv03': {'t': 'Load failed', 'volte': 99}}); pg.clock.install(); apri(pg); aspetta(pg, 'Prepara tutti'); pg.locator(RIQ + ' .btn', has_text='Prepara tutti').click()
    scorri(pg, 'interrotta'); t = testo(pg); ok('La rete si è interrotta' in t and '2 pronti, 3 rimasti' in t and ' no' not in t.replace('non', ''), 'rete giù a lungo: ferma, 3 rimasti, nessun errore segnato (%s)' % t.replace('\n', ' ')[:110])
    pg.locator(RIQ + ' .btn', has_text='Riprendi').click()
    scorri(pg, '1 no'); t = testo(pg); ok('4 pronti per Claude, 1 no' in t and 'Lezione 03' in t, 'se è sempre lo stesso libro, alla seconda passa oltre (%s)' % t.replace('\n', ' ')[:90]); ctx.close()
    for guasto, frase in (('NOLOGIN', 'Accedi di nuovo a Google'), ('Drive 403: {"error":{"message":"The user\'s Drive storage quota has been exceeded."}}', 'Drive è pieno')):
        ctx, pg = pagina(n=4, rompi={'drv02': guasto}); apri(pg); aspetta(pg, 'Prepara tutti'); pg.locator(RIQ + ' .btn', has_text='Prepara tutti').click(); aspetta(pg, 'interrotta'); t = testo(pg); ok(frase in t and '1 pronto, 3 rimasti' in t, '«%s»: ferma e lo dice (%s)' % (guasto[:20], t.replace('\n', ' ')[:110])); ctx.close()

    # D. «Ferma», poi «Lascia stare»
    ctx, pg = pagina(n=8, ms=60); apri(pg); aspetta(pg, 'Prepara tutti'); pg.locator(RIQ + ' .btn', has_text='Prepara tutti').click(); aspetta(pg, '2 di 8'); pg.locator(RIQ + ' .btn', has_text='Ferma').click(); aspetta(pg, 'interrotta'); t = testo(pg); ok('L’hai fermata tu' in t and '2 pronti, 6 rimasti' in t, '«Ferma» finisce il libro in corso e si ferma (%s)' % t.replace('\n', ' ')[:100])
    pg.locator(RIQ + ' .btn', has_text='Lascia stare').click(); aspetta(pg, r'Prepara tutti per Claude \(6\)'); ok('2 sono già pronti' in testo(pg) and not pg.evaluate("() => localStorage.getItem('imc-prepara-claude')"), '«Lascia stare»: torna il tasto, con 6'); ctx.close()

    # E. libri selezionati; PDF solo sul dispositivo (una copia ciascuno, uno alla volta); dopo «Aggiungi»
    ctx, pg = pagina(n=4, dev=1, ms=10); apri(pg); pg.get_by_role('button', name='Seleziona', exact=True).click()
    for i in (0, 2): pg.locator('.bib-riga input[type=checkbox]').nth(i).check()
    b = pg.locator('.bib-sel .btn', has_text='Prepara per Claude'); ok(b.count() == 1 and pg.evaluate("() => { const s = document.querySelector('.bib-sel'); return s.scrollWidth <= s.clientWidth + 1; }"), 'nella barra dei selezionati c’è «Prepara per Claude» e la barra sta a 360 px')
    if os.environ.get('FOTO'): pg.screenshot(path=os.path.join(os.environ['FOTO'], 'n36-selezione.png'))
    pg.evaluate("() => { let n = 0; __max = 0; const t = PdfPezzi.testo; PdfPezzi.testo = async (...a) => { __max = Math.max(__max, ++n); try { return await t(...a); } finally { n--; } }; }")   # N40: i byte vengono dalla cache, si conta chi legge il testo
    b.click(); pg.wait_for_function("() => !localStorage.getItem('imc-prepara-claude') && Object.keys(__d.copie).length === 2", timeout=15000); d = pg.evaluate("() => ({ ...__d, max: __max })"); ok(d['copie'] == {'h01': 1, 'h03': 1} and d['max'] == 1, 'solo i 2 scelti: una copia ciascuno su Drive, uno alla volta (%s, %d)' % (d['copie'], d['max'])); ctx.close()
    ctx, pg = pagina(n=3); pg.evaluate("() => { window.scegliFileDrive = async () => Array.from({ length: 20 }, (_, i) => ({ id: 'nuovo' + (i + 1), name: 'Nuova lezione ' + String.fromCharCode(65 + i) + '.pdf', mimeType: 'application/pdf' })); }"); apri(pg); pg.locator('button', has_text='Aggiungi').first.click(); pg.locator('dialog[open] .btn', has_text='Da Drive').click()
    b = pg.locator('dialog[open] .btn', has_text='Preparali per Claude'); b.wait_for(timeout=20000); ok('20 PDF aggiunti da Drive' in pg.locator('dialog[open]').inner_text(), 'venti PDF aggiunti da Drive in una volta')
    if os.environ.get('FOTO'): pg.screenshot(path=os.path.join(os.environ['FOTO'], 'n36-aggiunti.png'))
    b.click(); pg.wait_for_function("() => !localStorage.getItem('imc-prepara-claude') && Object.keys(__d.testi).length === 20", timeout=20000); ok(all('nuovo' in x for x in pg.evaluate("() => Object.keys(__d.testi)")) and not pg.locator('dialog[open]').count(), 'dopo «Da Drive»: «Preparali per Claude» prepara solo i 20 aggiunti'); ctx.close()
    # F. il giro intero con il selettore di Drive vero: cartella, «Seleziona tutti», «Aggiungi», «Preparali per Claude»; testi scritti davvero sul Drive finto. Simulata solo la lettura dei PDF
    d = Drive(); PDF, CART = 'application/pdf', 'application/vnd.google-apps.folder'
    for i, nome, padre in (('uni', 'Università', 'root'), ('bio', 'Biologia cellulare', 'uni')): d.f[i] = {'id': i, 'name': nome, 'parents': [padre], 'mimeType': CART, 'modifiedTime': '2026-12-01T10:00:00Z'}
    for i in range(1, 19): d.f['lz%d' % i] = {'id': 'lz%d' % i, 'name': ('Lezione %d.pdf' if i % 3 else 'scan_%04d (1).pdf') % i, 'parents': ['bio'], 'mimeType': PDF, 'modifiedTime': '2026-12-%02dT10:00:00Z' % i, 'size': '8000000'}
    pg = dispositivo(br, BASE, d); pg.set_viewport_size({'width': 360, 'height': 780}); pg.evaluate("async () => { Stato.salva({ id: 'mat-BIO', type: 'materia', updatedAt: 0, codice: 'BIO', nome: 'Biologia' }); await Drive.sincronizza(false); PdfCache.prendi = async () => new Uint8Array(1000); TestoPdf.tutte = async (f, k) => { await f(); return ['Pagina ' + k]; }; }")
    fermo = "() => document.querySelector('.lista-file') && !/Cerco…/.test(document.querySelector('.lista-file').textContent)"
    pg.evaluate(CARTELLA); pg.locator('button', has_text='Aggiungi').first.click(); pg.locator('dialog[open] select').select_option(label='Biologia'); pg.locator('dialog[open] .btn', has_text='Da Drive').click(); pg.get_by_role('tab', name='Cartelle').click(); pg.wait_for_function(fermo)
    for x in ('Università', 'Biologia cellulare'): pg.locator('.lista-file button.voce-lista', has_text=x).click(); pg.wait_for_function(fermo)
    pg.locator('.foglio button', has_text='Seleziona tutti (18)').click(); pg.locator('.foglio-piede .btn', has_text='Aggiungi 18 file').click(); b = pg.locator('dialog[open] .btn', has_text='Preparali per Claude'); b.wait_for(timeout=20000); ok('18 PDF aggiunti da Drive' in pg.locator('dialog[open]').last.inner_text(), 'giro intero: cartella di Drive, «Seleziona tutti», 18 PDF aggiunti')
    b.click(); pg.wait_for_function("() => !localStorage.getItem('imc-prepara-claude') && /18 libri pronti per Claude/.test(document.querySelector('#avvisi').textContent)", timeout=60000); t = [x['name'] for x in d.f.values() if x['name'].startswith('testo-')]
    ok(len(t) == 18 and len(set(t)) == 18, 'giro intero: 18 testi sul Drive, nessun doppione (%d)' % len(t)); apri(pg); aspetta(pg, 'Tutti pronti per Claude'); ok(pg.evaluate("() => Stato.tutti('libro').filter(l => l.pdf[0].driveModificato).length") == 18, 'giro intero: la cartella dice «Tutti pronti per Claude»')
    ok(not pg.errori, 'giro intero: nessun errore JS %s' % pg.errori); pg.context.close()
    br.close()
srv.shutdown()
print('\n%s' % ('%d ERRORI' % len(err) if err else 'TUTTO OK')); [print(' -', e) for e in err]
raise SystemExit(1 if err else 0)
