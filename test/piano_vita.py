"""24/12/2026, sistema «piano» (1.4): la vita di un piano, righe dell'audit provate solo a mano. 360 px, servizi spenti, dati inventati (IT e EN).
- 39 «Ripianifica» con due piani: solo il piano scelto, il tocco sull'avviso rimette tutto. 1.4.f: cambiava il giorno ma non l'ora (12 voci sopra ad altre).
  1.4.g: le ore scritte valgono per la giornata, altri piani e simulazioni compresi (si arrivava a 569′ su 300);
- 43 esame passato: «Prepara la giornata» si apre senza errori; 44 gli avvisi di copertura si leggono dal menu e restano dopo «Ricalcola»;
- 47 rete spenta, col service worker vero: l'app si riapre, «Ricalcola» salva, «Crea piano» si apre; 50 due finestre: gli stessi piani;
- 52 tastiera: tutti i comandi di «Ricalcola» si raggiungono col Tab e hanno un nome;
- prerequisiti in cerchio; foglio aperto a mezzanotte; un piano vecchio arrivato dopo il ricalcolo; un libro e un argomento aggiunti dopo;
- la stessa voce dal calendario, da Oggi e dal Piano porta allo stesso piano, e la spunta conta uguale; «Tutti i piani attivi» spento: cambia solo il piano aperto.
Uso: python3 test/piano_vita.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attendi_async, ricalcolo_pronto, conferma_ricalcolo
from comune_ricalcola import APRI, CREA, strumenti

QUI = os.path.dirname(os.path.abspath(__file__))
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist'))
err = []
BIO, ECO = ('BIO', 'Biologia', 12, 25, 'ai-r1'), ('ECO', 'Economics', 10, 33, 'ai-r2')
# quello che il calendario mostra, giorno per giorno: conta anche le voci spostate, all'ora in cui si vedono
VERI = """() => { const m = {}, o = []; for (let i = 0; i < 40; i++) { const d = piuGiorni(oggi(), i), k = ymd(d); for (const { v, p } of Studio.vociDelGiorno(d)) { if (!v.ora || !v.min || v.isBuffer || Studio.stepFatto(v.k, p)) continue;
  m[k] = (m[k] || 0) + v.min; const a = daDt(k + 'T' + v.ora).getTime(); o.push([a, a + v.min * 6e4, v.k]); } } o.sort((a, b) => a[0] - b[0]); return { max: Math.max(...Object.values(m)), sopra: o.filter((x, i) => i && x[0] < o[i - 1][1]).length, fuori: o.filter(x => new Date(x[0]).getHours() < 8 || x[1] > new Date(x[0]).setHours(21, 0, 0, 0)).length }; }"""
DATE = "id => { const p = Studio.pkPiani().find(p => p.id === id); return p.giorni.flatMap(g => g.voci.map(v => v.k + '@' + Studio.dataVoce(v, g, p.id))).sort(); }"
UNITA = "id => { const p = Studio.pkPiani().find(p => p.id === id); return [...new Set(p.unita.concat(p.unitaFuori || []).map(u => u.uid))].sort(); }"

with sync_playwright() as pw:
    br = pw.chromium.launch(); ok, pagina, piani, apri, num, cambia, fascia, foto = strumenti(br, BASE, err)
    pulisci = "() => document.querySelectorAll('.aiuto').forEach(x => x.remove())"
    def orologio(pg, t): pg.clock.set_fixed_time(t); pg.clock.resume()
    def vista(pg, js, sel): pg.evaluate(pulisci); pg.evaluate(js); pg.locator(sel).first.wait_for()
    PIANO = "() => vaiStudio('piano', { piano: 'ai-r1' })"

    # 39
    ctx, pg = pagina(); piani(pg, [BIO, ECO], {'maxOreGiorno': 5}); apri(pg); conferma_ricalcolo(pg); orologio(pg, '2026-12-26T07:00:00+01:00'); prima = [pg.evaluate(DATE, i) for i in ('ai-r1', 'ai-r2')]; era = pg.evaluate(VERI)
    pg.evaluate("() => apriRipianifica(Studio.pkPiani().find(p => p.id === 'ai-r1'))"); r = pg.locator('dialog[open]').inner_text(); pg.locator('.foglio-testa button.forte').last.click(); pg.locator('#avvisi .avviso', has_text='Spostati').wait_for(); dopo = [pg.evaluate(DATE, i) for i in ('ai-r1', 'ai-r2')]; g = pg.evaluate(VERI)
    ok(dopo[0] != prima[0] and dopo[1] == prima[1], '39 «Ripianifica» su un piano di due: cambia solo il suo (%d voci spostate)' % len(set(dopo[0]) - set(prima[0])))
    ok(era['sopra'] == 0 and g['sopra'] == 0 and g['max'] <= 302 and g['fuori'] == 0, '39 dopo «Ripianifica»: al massimo %d′ su 300 (prima %d′), %d voci sovrapposte, %d fuori dagli orari' % (g['max'], era['max'], g['sopra'], g['fuori']))
    pg.locator('#avvisi .avviso', has_text='Spostati').locator('button.avviso-azione', has_text='Annulla').click(); pg.locator('#avvisi .avviso', has_text='Spostamenti annullati').wait_for(); ok([pg.evaluate(DATE, i) for i in ('ai-r1', 'ai-r2')] == prima, '39 «Annulla» nell’avviso rimette tutto')
    for i in ('ai-r1', 'ai-r2'): pg.evaluate("i => apriRipianifica(Studio.pkPiani().find(p => p.id === i))", i); pg.get_by_role('button', name='Prima possibile').click(); pg.locator('.foglio-testa button.forte').last.click(); pg.wait_for_function("() => !document.querySelector('dialog[open]')")
    g = pg.evaluate(VERI); ok(g['sopra'] == 0 and g['max'] <= 302, '39 «Prima possibile» su tutti e due: le ore scritte valgono per la giornata, al massimo %d′ su 300, %d sovrapposte' % (g['max'], g['sopra'])); ctx.close()
    ctx, pg = pagina(); piani(pg, [BIO, ECO]); apri(pg); cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill('3')); conferma_ricalcolo(pg); orologio(pg, '2026-12-26T07:00:00+01:00'); pg.evaluate("() => apriRipianifica(Studio.pkPiani().find(p => p.id === 'ai-r1'))"); pg.locator('.foglio-testa button.forte').last.click(); pg.locator('#avvisi .avviso', has_text='Spostati').wait_for()
    g = pg.evaluate(VERI); ok(g['sopra'] == 0 and g['max'] <= 182, '39 contano anche i minuti di simulazioni e revisioni: al massimo %d′ su 180' % g['max']); ctx.close()

    # 1.4.f: lo stesso spostamento lo fanno «Sposta» sulla voce e «Chiudi la giornata»
    ctx, pg = pagina(); piani(pg, [BIO, ECO]); apri(pg); conferma_ricalcolo(pg); era = pg.evaluate(DATE, 'ai-r1')
    r = pg.evaluate("""async () => { await caricaChunk('ics-piano.js', () => typeof IcsPiano !== 'undefined'); const p = Studio.pkPiani().find(p => p.id === 'ai-r1'), dom = ymd(piuGiorni(oggi(), 1)), v = p.giorni.find(g => g.data === ymd(oggi())).voci.find(v => v.uid && v.ora), vede = d => Studio.vociDelGiorno(d).find(x => x.v.k === v.k)?.v.ora;
      Studio.sposta(v.k, dom, p.id); const r = { era: v.ora, ora: vede(piuGiorni(oggi(), 1)), ics: IcsPiano.blocchi().find(b => b.chiave.endsWith(v.k)).inizio.slice(11) }; return r; }"""); g = pg.evaluate(VERI)
    vista(pg, PIANO, '.righello'); t = pg.locator('.agenda-giorno[data-data="2026-12-24"]').inner_text(); ok(r['ora'] in t and 'spostato dal 23 dic' in t, 'anche il Piano la mostra alle %s di domani' % r['ora'])
    ok(r['ora'] != r['era'] and r['ics'] == r['ora'] and g['sopra'] == 0 and g['fuori'] == 0, 'una voce delle %s spostata a domani, dove l’ora è occupata: va alle %s, anche nel file per il calendario; %d sovrapposte' % (r['era'], r['ora'], g['sopra']))
    ok(pg.evaluate("() => { const p = Studio.pkPiani().find(p => p.id === 'ai-r1'), v = p.giorni.find(g => g.data === ymd(oggi())).voci.find(v => v.uid && v.ora); Studio.sposta(v.k, null, p.id); return Studio.vociDelGiorno(oggi()).find(x => x.v.k === v.k).v.ora === v.ora; }") and pg.evaluate(DATE, 'ai-r1') == era, '«Rimetti al giorno del piano»: tornano giorno e ora di prima'); ctx.close()

    # rilievi di D: «Rimetti al giorno del piano» quando intanto l'ora l'ha presa un'altra voce, dal foglio vero
    ctx, pg = pagina(); piani(pg, [BIO, ECO]); apri(pg); conferma_ricalcolo(pg)
    r = pg.evaluate("""() => { const p = Studio.pkPiani().find(p => p.id === 'ai-r1'), ieri = ymd(oggi()), dom = ymd(piuGiorni(oggi(), 1)), con = d => p.giorni.find(g => g.data === d).voci.filter(v => v.uid && v.ora && v.min); const a = con(dom)[0], b = { ...con(dom)[1] };
      Studio.sposta(a.k, ymd(piuGiorni(oggi(), 2)), p.id); const c = con(ymd(piuGiorni(oggi(), 3)))[0]; Stato.salva({ id: 'sp-ai-r1-' + c.k, type: 'spostamento', updatedAt: 0, data: dom, ric: p.ric || 0, ora: a.ora }); window.__a = a.k; return { era: a.ora }; }"""); prima = pg.evaluate(VERI)['sopra']
    pg.evaluate("() => { const p = Studio.pkPiani().find(p => p.id === 'ai-r1'), g = p.giorni.find(g => g.voci.some(v => v.k === __a)); apriSposta(g.voci.find(v => v.k === __a), g, p); }"); pg.get_by_role('button', name='Rimetti al giorno del piano').click(); t = pg.locator('#avvisi .avviso', has_text='non è libera'); t.wait_for(); x = pg.evaluate("() => { const v = Studio.vociDelGiorno(piuGiorni(oggi(), 1)).find(x => x.v.k === __a); return v && v.v.ora; }")
    ok(x and x != r['era'] and x in t.inner_text() and pg.evaluate(VERI)['sopra'] <= prima, '«Rimetti al giorno del piano» con l’ora presa da un’altra voce: torna quel giorno alle %s, non alle %s, e lo dice (%s)' % (x, r['era'], t.inner_text())); foto(pg, 'rimetti'); ctx.close()
    # nessuno step trova posto: «Ricalcola il piano» al posto di un elenco senza uscita
    ctx, pg = pagina(); piani(pg, [BIO], {'maxOreGiorno': 3}); pg.evaluate("() => { const p = JSON.parse(JSON.stringify(P())); p.vincoliAI.maxOreGiorno = .5; for (const g of p.giorni) g.voci = g.voci.filter(v => !v.isBuffer); PianiAI.salvaPiano(p); }"); orologio(pg, '2026-12-28T07:00:00+01:00'); T = "() => JSON.stringify([P(), Stato.tutti('spostamento')])"; era = pg.evaluate(T); pg.evaluate("() => apriRipianifica(P())"); d = pg.locator('dialog[open]').last; n = d.get_by_text('nessun posto').count(); b = pg.get_by_role('button', name='Ricalcola il piano'); largo = pg.evaluate("() => { const b = [...document.querySelectorAll('.foglio-testa button')].pop().getBoundingClientRect(); return b.right <= innerWidth && b.height < 60; }"); foto(pg, 'nessun-posto')
    ok(n > 3 and largo and d.get_by_role('button', name='Conferma', exact=True).count() == 0, '%d step senza posto: il pulsante è «Ricalcola il piano», intero a 360 px' % n); b.click(); pg.locator('.ric').wait_for(); ricalcolo_pronto(pg); ok(pg.evaluate(T) == era, 'apre l’anteprima di «Ricalcola» e non scrive niente finché non si conferma'); conferma_ricalcolo(pg); ok(pg.evaluate("() => Studio.inRitardo().length") == 0, 'confermato: niente più in ritardo'); ctx.close()

    # chi ha già voci sovrapposte: gli spostamenti salvati prima del 24/12 non hanno l'ora. Restano dove sono; le rimette a posto «Ricalcola», non «Ripianifica»
    ctx, pg = pagina(); piani(pg, [BIO, ECO]); apri(pg); conferma_ricalcolo(pg); pg.evaluate("() => { const p = Studio.pkPiani().find(p => p.id === 'ai-r1'); for (const v of p.giorni.find(g => g.data === ymd(oggi())).voci.filter(v => v.uid && v.ora)) Stato.salva({ id: 'sp-ai-r1-' + v.k, type: 'spostamento', updatedAt: 0, data: ymd(piuGiorni(oggi(), 1)), ric: p.ric || 0 }); }")
    a = pg.evaluate(VERI)['sopra']; pg.reload(); pg.wait_for_selector('.tabbar'); b = pg.evaluate(VERI)['sopra']; n = pg.evaluate("() => Ripianifica.proponi('presto', ymd(oggi()), Studio.pkPiani().find(p => p.id === 'ai-r1')).length"); ok(a > 0 and b == a and n == 0, 'voci già sovrapposte (%d): riaprendo l’app restano, e «Ripianifica» non le tocca perché non sono in ritardo' % a)
    pg.evaluate("() => caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined').then(() => 1)"); apri(pg); conferma_ricalcolo(pg); g = pg.evaluate(VERI); ok(g['sopra'] == 0 and g['fuori'] == 0, '«Ricalcola» le rimette a posto: %d sovrapposte' % g['sopra']); ctx.close()

    # 43, 44, 52, «Tutti i piani attivi»
    ctx, pg = pagina(); piani(pg, [BIO, ECO]); pg.evaluate("() => { const p = JSON.parse(JSON.stringify(Studio.pkPiani().find(p => p.id === 'ai-r1'))); p.avvisiCopertura = ['«Meiosis» manca nella mappa', '«Mitosi» compare due volte']; PianiAI.salvaPiano(p); }")
    def avvisi():
        vista(pg, PIANO, '.righello'); pg.get_by_role('button', name='Altre azioni del piano').click(position={'x': 6, 'y': 10}); pg.get_by_text('2 avvisi di copertura').click(); t = pg.locator('dialog[open], .dialogo').last; t.get_by_text('Meiosis').wait_for(); r = t.inner_text(); t.get_by_role('button', name='Ho capito').click(); return r
    a = avvisi(); altro = pg.evaluate(DATE, 'ai-r2'); apri(pg)
    nomi = pg.evaluate("""() => [...document.querySelectorAll('dialog[open] button, dialog[open] input, dialog[open] select, dialog[open] summary')].filter(e => e.checkVisibility()).filter(e => !(e.getAttribute('aria-label') || e.innerText || (e.labels && [...e.labels].map(l => l.innerText).join('')) || '').trim()).map(e => e.outerHTML.slice(0, 120))"""); ok(nomi == [], '52 «Ricalcola»: ogni comando ha un nome (%s)' % nomi)
    pg.locator('.ric .pai-indice summary').click(); pg.evaluate("() => { const d = [...document.querySelectorAll('dialog[open]')].pop(); window.__att = [...d.querySelectorAll('button, input, select, summary')].filter(e => e.checkVisibility() && !e.disabled && e.tabIndex >= 0); window.__visti = new Set(); d.querySelector('button').focus(); }")
    for _ in range(pg.evaluate("() => __att.length") * 3 + 10): pg.evaluate("() => __visti.add(document.activeElement)"); pg.keyboard.press('Tab')
    m = pg.evaluate("() => __att.filter(e => !__visti.has(e)).map(e => e.outerHTML.slice(0, 120))"); ok(m == [] and pg.evaluate("() => __att.length") > 15, '52 col Tab si raggiungono tutti i %d comandi (mancano %s)' % (pg.evaluate("() => __att.length"), m))
    cambia(pg, lambda: pg.get_by_label('Tutti i piani attivi').uncheck()); cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill('3')); n = pg.locator('.ric-piano input').count(); conferma_ricalcolo(pg); v = pg.evaluate("() => ['ai-r1', 'ai-r2'].map(i => Studio.pkPiani().find(p => p.id === i).vincoliAI.maxOreGiorno)")
    ok(n == 1 and v == [3, 6] and pg.evaluate(DATE, 'ai-r2') == altro, '«Tutti i piani attivi» spento: una riga sola, cambia solo il piano aperto (ore %s)' % v); ok(avvisi() == a, '44 gli avvisi di copertura si leggono dal menu e restano dopo «Ricalcola»')
    orologio(pg, '2027-01-20T09:00:00+01:00'); vista(pg, PIANO, '.righello-stato'); ok('Esame passato' in pg.locator('main').inner_text(), '43 il Piano dice «Esame passato»')
    pg.get_by_role('button', name='Prepara la giornata').click(); pg.locator('[data-giornata]').wait_for(); t = pg.locator('[data-giornata]').inner_text(); ok('Oggi' not in t.split('\n') and pg.locator('[data-giornata] .gg-passate, [data-giornata] p.tenue').count() > 0, '43 «Prepara la giornata» a esame passato si apre, senza una giornata di oggi')
    ctx.close()

    # 47: il service worker vero
    ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', reduced_motion='reduce'); ctx.route('https://**/*', lambda r: r.abort()); pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); url = ruolo_url(BASE + 'index.html', 'ospite'); pg.goto(url); pg.wait_for_selector('.tabbar')
    pg.evaluate("async () => { await navigator.serviceWorker.register('sw.js'); await navigator.serviceWorker.ready; }"); pg.reload(); pg.wait_for_selector('.tabbar'); pg.wait_for_function('() => !!navigator.serviceWorker.controller'); pg.evaluate(CREA, ['BIO', 'Biologia', 12, 25, {'gradino': 1}, 'ai-r1']); attendi_async(pg, "async () => { await Stato.atomico(() => {}); return true; }")
    ctx.set_offline(True); pg.reload(); pg.wait_for_selector('.tabbar'); ok(pg.evaluate("() => !navigator.onLine && Studio.pkPiani().some(p => p.id === 'ai-r1')"), '47 rete spenta: l’app si riapre col suo piano')
    pg.evaluate("async () => { await caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined'); document.querySelectorAll('.aiuto').forEach(x => x.remove()); }"); pg.evaluate(APRI, 'ai-r1'); ricalcolo_pronto(pg); cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill('4')); conferma_ricalcolo(pg); pg.locator('#avvisi .avviso', has_text='Piano ricalcolato').wait_for(); pg.reload(); pg.wait_for_selector('.tabbar'); ok(pg.evaluate("() => Studio.pkPiani().find(p => p.id === 'ai-r1').vincoliAI.maxOreGiorno") == 4, '47 «Ricalcola» senza rete salva, e resta dopo la riapertura')
    pg.evaluate("() => PianiAI.apri()"); pg.wait_for_selector('.pai-base .prof-riga'); ok(pg.locator('.pai-base').is_visible(), '47 «Crea piano» si apre senza rete'); ctx.set_offline(False); ctx.close()

    # 50
    ctx, a = pagina(); b = ctx.new_page(); b.on('pageerror', lambda e: err.append('pageerror 2: ' + str(e))); b.clock.install(time='2026-12-23T07:00:00+01:00'); b.goto(ruolo_url(BASE + 'index.html', 'ospite')); b.wait_for_selector('.tabbar'); piani(a, [BIO]); T = "() => JSON.stringify(Studio.pkPiani().filter(p => PianiAI.eAI(p)))"
    def uguali(m): b.wait_for_function("() => Studio.pkPiani().some(p => p.id === 'ai-r1')"); t = a.evaluate(T); attendi_async(b, "async t => JSON.stringify(Studio.pkPiani().filter(p => PianiAI.eAI(p))) === t", t); ok(b.evaluate(T) == t, m)
    uguali('50 due finestre: il piano creato in una compare nell’altra'); apri(a); cambia(a, lambda: a.get_by_label('Ore al giorno').fill('4')); conferma_ricalcolo(a); uguali('50 e anche il ricalcolo')
    b.evaluate("async () => { await caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined'); }"); apri(b); apri(a); cambia(a, lambda: a.get_by_label('Ore al giorno').fill('5')); conferma_ricalcolo(a); uguali('50 ricalcolato con l’altra finestra sul foglio aperto'); b.locator('.foglio-testa button.forte').last.click(); b.locator('#avvisi .avviso', has_text='cambiato intanto').wait_for(); ok(b.locator('.ric').count() == 1 and b.evaluate(T) == a.evaluate(T), '50 la seconda finestra se ne accorge e rifà il conto invece di coprire'); ctx.close()

    # prerequisiti in cerchio, argomento aggiunto, libro aggiunto, piano vecchio arrivato dopo
    ctx, pg = pagina(); piani(pg, [BIO]); prima = pg.evaluate(UNITA, 'ai-r1')
    pg.evaluate("() => { const p = JSON.parse(JSON.stringify(P())); p.unita[0].prereq = ['U3']; p.unita[1].prereq = ['U1']; p.unita[2].prereq = ['U2']; p.unita[4].prereq = ['U5']; p.unita.push({ ...p.unita[5], uid: 'U99', titolo: 'Added later', prereq: [] }); PianiAI.salvaPiano(p); }"); apri(pg); conferma_ricalcolo(pg)
    ok(pg.evaluate(UNITA, 'ai-r1') == sorted(prima + ['U99']) and all(pg.evaluate("u => V(u, 1).length > 0", u) for u in ('U1', 'U2', 'U3', 'U5')), 'prerequisiti in cerchio e su sé stessi: «Ricalcola» finisce e nessun argomento sparisce'); ok(pg.evaluate("() => V('U99', 1).length") > 0, 'un argomento aggiunto al piano: «Ricalcola» lo mette in calendario')
    T = "() => JSON.stringify(P())"; t = pg.evaluate(T); pg.evaluate("() => Stato.salva({ id: 'lib-n', type: 'libro', updatedAt: 0, nome: 'Biology, 2nd ed.', materia: 'BIO', fonte: 'auto', indice: [{ capitolo: '1 Cells', pagina: 1 }], pdf: [] })"); pg.reload(); pg.wait_for_selector('.tabbar'); pg.evaluate("() => { window.P = () => Studio.pkPiani().find(p => p.id === 'ai-r1'); }"); ok(pg.evaluate(T) == t, 'un libro aggiunto dopo alla Biblioteca: il piano non cambia, nemmeno alla riapertura')
    r = pg.evaluate("""async () => { await caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined'); const v = JSON.parse(JSON.stringify(Stato.prendi('pk-ai-r1'))); await AdattaPiano.ricalcola(P()); const n = JSON.stringify(P()); await Stato.unisci([v]); return [n === JSON.stringify(P()), v.contenuto.rev || 0, P().rev]; }"""); ok(r[0] and r[2] > r[1], 'un piano vecchio arrivato dopo il ricalcolo non lo copre (versioni %s → %s)' % (r[1], r[2])); ctx.close()

    # mezzanotte
    ctx, pg = pagina(); orologio(pg, '2026-12-23T23:50:00+01:00'); piani(pg, [BIO]); apri(pg); orologio(pg, '2026-12-24T00:10:00+01:00'); cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill('5')); conferma_ricalcolo(pg)
    d = pg.evaluate("() => P().giorni.filter(g => g.voci.some(v => v.min && !Studio.stepFatto(v.k, P()))).map(g => g.data).sort()"); ok(d[0] == '2026-12-24' and pg.evaluate(VERI)['sopra'] == 0, 'foglio aperto prima di mezzanotte e confermato dopo: si parte dal giorno nuovo (%s)' % d[0]); ctx.close()

    # la stessa voce da più punti
    ctx, pg = pagina(); piani(pg, [ECO, BIO])
    for v in ('giorno', 'settimana'):
        pg.evaluate("v => { UI.studioPiano = 'ai-r2'; UI.vista = v; vai('cal'); }", v); pg.locator('.gr-ev', has_text='Biologia 1 (1/2)').first.click(); pg.locator('.righello').first.wait_for(); ok(pg.evaluate("() => [UI.scheda, UI.studioPiano]") == ['studio', 'ai-r1'], 'dal calendario (%s) il tocco apre il suo piano, non quello aperto prima' % v)
    pg.evaluate("() => { const p = Studio.pkPiani().find(p => p.id === 'ai-r1'), v = p.giorni.find(g => g.data === ymd(oggi())).voci.find(v => v.uid && !v.isRipassoFSRS); Studio.segna('step-' + v.k, { fatta: true }); }"); tot = pg.evaluate("() => { const l = Studio.vociDelGiorno(oggi()).filter(x => !x.v.speciale); return [l.filter(x => Studio.stepFatto(x.v.k, x.p)).length, l.length]; }")
    vista(pg, "() => vai('oggi')", '.og-tessera'); t = pg.locator('main').inner_text(); ok('%d/%d' % tuple(tot) in t.replace(' ', ''), 'dopo la spunta Oggi dice %d/%d' % tuple(tot)); pg.locator('.og-tessera', has_text='step di oggi').click(); pg.locator('.righello').first.wait_for(); ok(pg.evaluate("() => UI.scheda") == 'studio', 'la tessera «step di oggi» apre il Piano')
    s = pg.evaluate("async () => { await caricaMotoreStudio(); return StudiaOra.istantanea(new Date()).map(c => c.id).filter(i => /~/.test(i)).map(i => i.replace(/^[a-z]+:/, '')); }"); f = pg.evaluate("() => Studio.pkPiani().flatMap(p => p.giorni.flatMap(g => g.voci).filter(v => Studio.stepFatto(v.k, p)).map(v => v.k))"); ok(len(f) == 1 and not set(s) & set(f), '«Studia ora» non ripropone la voce spuntata (%d candidati)' % len(s)); ctx.close()
    br.close()
srv.shutdown()
print('\n%s' % ('%d ERRORI' % len(err) if err else 'TUTTO OK')); [print(' -', e) for e in err]
raise SystemExit(1 if err else 0)
