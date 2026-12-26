"""Appunto chiuso mentre l'app prepara una foto, un PDF o un file di testo scelti col 📎 (25/12/2026, trovato nella revisione 3.3.i).
Prima finivano nell'editor chiuso: se nel frattempo l'appunto era cambiato o riaperto ne nasceva una seconda copia «(altra versione…)», e se era stato eliminato tornava da solo.
Ora vanno nell'appunto com'è adesso, una volta sola: chiuso, in un'altra sezione, cambiato, riaperto (scritto, disegnato, parole non ancora salvate), nuovo e vuoto.
Le pagine vanno sotto a ciò che è scritto a penna. Eliminato: resta eliminato e lo dice; «Annulla» prima che il file sia pronto lo riporta, e il file entra. Due file scelti insieme: tutti e due.
Con l'appunto chiuso l'avviso dice in quale è finito il file (frase dell'utente, 25/12), che ce ne sia un altro aperto o no; se è a schermo, anche riaperto, invita a scriverci sopra: una o più pagine, file di testo, senza titolo, titolo lungo a 360 px, due appunti con lo stesso titolo.
Scrittura lenta (26/12): «8 pagine inserite» esce a scrittura finita, e chi ricarica subito le ritrova.
PDF di 22 pagine: mentre prepara dice «Inserisco le prime 20 pagine su 22», e «inserite» solo a scrittura finita (prima il primo avviso diceva già «Inserite»).
Eliminato mentre il disco scrive ancora l'eliminazione, o a memoria piena: «non è stato aggiunto» esce sempre (26/12: si perdeva 27 volte su 60).
Memoria piena: lo dice, e le pagine ci sono ancora appena si libera. Anche con un PDF vero da più di 20 MB. Dai pulsanti dell'app; lettura della foto finta, nessuna rete."""
import io, os, random
from playwright.sync_api import sync_playwright
from PIL import Image
from comune import servi, ruolo_url, attesa, attendi_async
QUI = os.path.dirname(os.path.abspath(__file__)); srv, BASE = servi(os.path.join(QUI, '..', 'dist')); URL = ruolo_url(BASE + 'index.html', 'owner'); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
def immagine(f):
    b = io.BytesIO(); Image.new('RGB', (400, 300), 'red').save(b, f); return b.getvalue()
FILE = {'foto': ('cellula.png', 'image/png', immagine('PNG')), 'pdf': ('cellula.pdf', 'application/pdf', immagine('PDF')), 'testo': ('cellula.txt', 'text/plain', b'Testo del file.')}
def pesante():   # 8 pagine di rumore a tutto foglio: più di 20 MB veri
    im = [Image.frombytes('RGB', (1240, 1754), random.Random(i).randbytes(1240 * 1754 * 3)) for i in range(8)]; b = io.BytesIO(); im[0].save(b, 'PDF', save_all=True, append_images=im[1:], quality=95); return b.getvalue()
FILE['pdf pesante'] = ('cellula.pdf', 'application/pdf', pesante())
# ogni file resta «in preparazione» finché la prova non dice __vai()
FERMI = """async () => { await editorMano(); await caricaChunk('lettore-file.js', () => typeof LettoreFile !== 'undefined'); const via = new Promise(r => { window.__vai = r; }); window.__chiesti = 0;
  for (const k of ['fotoInImmagine', 'pdfInImmagini']) { const f0 = window[k]; window[k] = async (...a) => { __chiesti++; await via; return f0(...a); }; }
  const t0 = LettoreFile.testo; LettoreFile.testo = async f => { if (/^image/.test(f.type)) return 'Testo letto dalla foto.'; __chiesti++; await via; return t0(f); }; }"""
PRIMA = """() => { Appunti.salva({ id: 'ap-1', type: 'appunto', updatedAt: 0, titolo: 'Cellula', testo: 'Prima riga.', creato: '2026-12-25', mano: { t: [codTratto('#1f2a44', 2, 'b', [[60, 300, .5], [200, 700, .5]])], h: 1400, sf: 'righe' } }); }"""
STATO = "() => Stato.tutti('appunto').map(x => ({ id: x.id, t: x.titolo, testo: x.testo, y: (x.mano?.im || []).map(i => i.y), tr: (x.mano?.t || []).length }))"
SCRIVI = "() => { const t = [...document.querySelectorAll('.appunto-testo')].at(-1); t.value = 'Prima riga.\\nRiga nuova.'; t.dispatchEvent(new Event('input')); }"
PIENA = "() => { window.__piena = true; const pu = IDBObjectStore.prototype.put; IDBObjectStore.prototype.put = function (...a) { if (__piena) throw new DOMException('piena', 'QuotaExceededError'); return pu.apply(this, a); }; }"
# 26/12: la scrittura dell'appunto con le pagine resta aperta `ms`; ricaricando, il browser la butta davvero
LENTA = "ms => { const pu = IDBObjectStore.prototype.put; IDBObjectStore.prototype.put = function (v, ...a) { const r = pu.call(this, v, ...a); if (v?.id === 'ap-1' && v.mano?.im?.length) { const t = Date.now(), st = this, gira = () => { if (Date.now() - t < ms) st.get('x').onsuccess = gira; }; gira(); } return r; }; }"
ELIMINA_LENTA = "ms => { const pu = IDBObjectStore.prototype.put; IDBObjectStore.prototype.put = function (v, ...a) { const r = pu.call(this, v, ...a); if (v?.id === 'ap-1' && v.deleted) { const t = Date.now(), st = this, gira = () => { if (Date.now() - t < ms) st.get('x').onsuccess = gira; }; gira(); } return r; }; }"
CASI = ('mai chiuso', 'chiuso', 'altra sezione', 'cambiato', 'riaperto e scritto', 'riaperto e disegnato', 'riaperto, parole non salvate', 'nuovo e vuoto', 'eliminato', 'eliminato, disco lento', 'eliminato, memoria piena', 'eliminato e annullato', 'due file', 'memoria piena', 'scrittura lenta', 'scrittura lenta, aperto')
ok(len(FILE['pdf pesante'][2]) > 20e6, 'il PDF pesante lo è davvero (%d MB)' % (len(FILE['pdf pesante'][2]) / 1e6))
with sync_playwright() as p:
    b = p.chromium.launch()
    for tipo, caso in [(t, c) for t in FILE for c in CASI if (c in ('chiuso', 'cambiato', 'memoria piena', 'scrittura lenta', 'scrittura lenta, aperto') if t == 'pdf pesante' else 'lenta' not in c and (t != 'pdf' or c in ('chiuso', 'cambiato', 'riaperto e disegnato', 'eliminato', 'eliminato, disco lento', 'eliminato, memoria piena')))]:
        n = '%s, %s: ' % (tipo, caso); ctx = b.new_context(bypass_csp=True, viewport={'width': 820, 'height': 900}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); pg = ctx.new_page(); pg.er = []; pg.on('pageerror', lambda e: pg.er.append(str(e)))
        pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.evaluate(FERMI); nuovo = caso == 'nuovo e vuoto'
        def apri(): pg.evaluate("() => apriAppunto(Stato.prendi('ap-1'))"); pg.locator('dialog.visore').wait_for()
        def via(): pg.wait_for_function("() => !document.querySelector('dialog.visore')")
        def chiudi(): pg.locator('dialog.visore .visore-testa .btn-testo').click(); via()
        def avv(t): return attesa(lambda: pg.wait_for_function("t => document.querySelector('#avvisi').textContent.includes(t)", arg=t, timeout=15000))
        pg.evaluate("() => apriAppunto()") if nuovo else (pg.evaluate(PRIMA), apri())
        pg.wait_for_function("() => typeof AppuntoAperto !== 'undefined'"); nome, mime, dati = FILE[tipo]; f = [{'name': nome, 'mimeType': mime, 'buffer': dati}]
        pg.locator('.appunto input[type=file]').set_input_files(f + ([{'name': 'secondo.txt', 'mimeType': 'text/plain', 'buffer': b'Altro file.'}] if caso == 'due file' else [])); pg.wait_for_function('() => __chiesti > 0')
        if caso == 'eliminato, disco lento': pg.evaluate(ELIMINA_LENTA, 3000)   # l'avviso si perdeva se il disco stava ancora scrivendo l'eliminazione (27 volte su 60)
        if caso == 'eliminato, memoria piena': pg.evaluate(PIENA)
        if caso.startswith('eliminato'): pg.locator('.visore-strumenti button').last.click(); pg.get_by_text('Elimina appunto').click(); via()
        elif caso not in ('mai chiuso', 'memoria piena', 'scrittura lenta, aperto'): chiudi()
        if caso == 'altra sezione': pg.locator('.tabbar button').nth(1).click()
        if caso == 'cambiato': pg.evaluate("() => { const x = Stato.prendi('ap-1'); Appunti.salva({ ...x, testo: x.testo + '\\nRiga nuova.' }); }")
        if caso == 'eliminato e annullato': pg.locator('#avvisi').get_by_role('button', name='Annulla').click(); pg.wait_for_function("() => !!Stato.prendi('ap-1')")
        if caso.startswith('riaperto'):
            apri(); pg.wait_for_selector('canvas.mano-vivo')
            if 'disegnato' in caso:
                c = pg.locator('canvas.mano-vivo').bounding_box(); pg.mouse.move(c['x'] + 300, c['y'] + 100); pg.mouse.down(); [pg.mouse.move(c['x'] + 300 + i * 12, c['y'] + 100 + i * 5) for i in range(12)]; pg.mouse.up(); pg.wait_for_function("() => Stato.prendi('ap-1').mano.t.length === 2", timeout=8000)
            elif caso == 'riaperto e scritto': pg.evaluate(SCRIVI); pg.wait_for_function("() => Stato.prendi('ap-1').testo.includes('nuova')")
        if caso == 'memoria piena': pg.evaluate("() => { window.__detti = []; const a = avviso; window.avviso = (m, ...r) => { __detti.push(String(m)); return a(m, ...r); }; }"); pg.evaluate(PIENA)
        if 'lenta' in caso: pg.evaluate(LENTA, 3000)   # «8 pagine inserite» usciva prima della scrittura: 6 MB non stanno nella copia d'emergenza, ricaricando sparivano
        # parole appena scritte: il file è pronto nello stesso istante, prima del salvataggio di 1,5 s
        if 'non salvate' in caso: pg.evaluate(SCRIVI); ok('nuova' not in pg.evaluate("() => Stato.prendi('ap-1').testo"), n + 'il caso c’è stato')
        pg.evaluate('() => __vai()')
        if caso in ('eliminato', 'eliminato, disco lento', 'eliminato, memoria piena'):
            ok(avv('Appunto eliminato: «cellula» non è stato aggiunto.'), n + 'lo dice'); ok(pg.evaluate(STATO) == [], n + 'resta eliminato (%s)' % pg.evaluate(STATO))
            if ',' in caso: pg.evaluate('() => { window.__piena = false; }'); pg.evaluate('() => Stato.ritenta()'); ok(attesa(lambda: attendi_async(pg, "() => Stato.scritto().then(() => !Stato.nonSalvati)", timeout=20000)), n + 'l’eliminazione si scrive'); pg.reload(); pg.wait_for_selector('.tabbar'); ok(pg.evaluate(STATO) == [], n + 'ricaricando resta eliminato')
            ok(not pg.er, n + 'nessun errore di pagina %s' % pg.er[:2]); ctx.close(); continue
        if caso != 'memoria piena': ok(avv('Testo di «secondo» aggiunto' if caso == 'due file' else 'Testo di «cellula» aggiunto' if tipo == 'testo' else '8 pagine inserite' if tipo == 'pdf pesante' else '1 pagina inserita'), n + 'lo dice')
        if caso == 'memoria piena': ok(avv('Memoria del dispositivo piena'), n + 'dice che non è salvato, e non solo «aggiunto»'); pg.evaluate('async () => { await Stato.scritto(); await new Promise(r => requestAnimationFrame(r)); }'); d = pg.evaluate('() => __detti'); ok(not any('Appunto eliminato' in x or 'inserit' in x or 'aggiunto a' in x for x in d), n + 'l’appunto c’è: non dice «eliminato» né «inserito» (%s)' % d); pg.evaluate('() => { __piena = false; }'); chiudi(); pg.evaluate('() => Stato.ritenta()'); ok(attesa(lambda: attendi_async(pg, "() => Stato.scritto().then(() => !Stato.nonSalvati)", timeout=20000)), n + 'liberata, si salva')
        if caso == 'riaperto, parole non salvate': pg.wait_for_function("() => Stato.prendi('ap-1').testo.includes('nuova')")
        l = pg.evaluate(STATO); ok(len(l) == 1, n + 'un appunto solo (%s)' % [x['t'] for x in l]); x = l[0]; atteso = ([] if nuovo else ['Prima riga.']) + (['Riga nuova.'] if caso in ('cambiato', 'riaperto e scritto', 'riaperto, parole non salvate') else []) + (['Altro file.'] if caso == 'due file' else []) + {'foto': ['Testo letto dalla foto.'], 'pdf': [], 'pdf pesante': [], 'testo': ['Testo del file.']}[tipo]
        ok(all(x['testo'].count(t) == 1 for t in atteso), n + 'c’è tutto il testo, una volta (%r)' % x['testo']); ok(len(x['y']) == {'testo': 0, 'pdf pesante': 8}.get(tipo, 1) and x['tr'] == (0 if nuovo else 2 if 'disegnato' in caso else 1), n + 'pagine e tratti ci sono tutti (%d, %d)' % (len(x['y']), x['tr']))
        if tipo != 'testo' and caso in ('chiuso', 'altra sezione', 'cambiato', 'eliminato e annullato', 'due file'): ok(x['y'][0] >= 700, n + 'la pagina va sotto a ciò che è scritto a penna (y %d, tratto fino a 700)' % x['y'][0])
        pg.reload(); pg.wait_for_selector('.tabbar'); ok(pg.evaluate(STATO) == l, n + 'ricaricando l’app c’è ancora tutto')
        ok(not pg.er, n + 'nessun errore di pagina %s' % pg.er[:2]); ctx.close()
    # PDF oltre le 20 pagine: il primo avviso esce prima della scrittura e non dice «inserite»
    ven = io.BytesIO(); im = [Image.new('RGB', (400, 300), (i * 10, 90, 160)) for i in range(22)]; im[0].save(ven, 'PDF', save_all=True, append_images=im[1:])
    n = '22 pagine: '; ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); pg = ctx.new_page(); pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { window.__detti = []; const a = avviso; window.avviso = (m, ...r) => { __detti.push([String(m), Date.now()]); return a(m, ...r); }; }"); pg.evaluate('() => editorMano()'); pg.evaluate(PRIMA); pg.evaluate(LENTA, 3000); pg.evaluate("() => apriAppunto(Stato.prendi('ap-1'))"); pg.locator('dialog.visore').wait_for()
    pg.locator('.appunto input[type=file]').set_input_files([{'name': 'cellula.pdf', 'mimeType': 'application/pdf', 'buffer': ven.getvalue()}]); fatto = attesa(lambda: pg.wait_for_function("() => __detti.some(d => d[0].includes('20 pagine inserite'))", timeout=60000)); d = [x for x in pg.evaluate('() => __detti') if 'Preparo' not in x[0]]
    ok(fatto and d[0][0] == "Inserisco le prime 20 pagine su 22 (per non appesantire l'appunto).", n + 'mentre prepara dice «Inserisco le prime 20 pagine su 22» (%s)' % [x[0] for x in d]); ok(fatto and d[-1][1] - d[0][1] >= 2500, n + '«20 pagine inserite» arriva a scrittura finita (%d ms dopo)' % (d[-1][1] - d[0][1]))
    pg.reload(); pg.wait_for_selector('.tabbar'); ok(len(pg.evaluate(STATO)[0]['y']) == 20, n + 'ricaricando subito le 20 pagine ci sono'); ctx.close()
    # appunto chiuso: l'avviso dice dove è finito il file
    tre = io.BytesIO(); im = [Image.new('RGB', (400, 300), c) for c in ('red', 'green', 'blue')]; im[0].save(tre, 'PDF', save_all=True, append_images=im[1:])
    FILE['tre pagine'] = ('cellula.pdf', 'application/pdf', tre.getvalue()); L1 = 'Il ciclo cellulare e i suoi punti di controllo nelle cellule eucariotiche animali e vegetali ' * 2; L2 = 'Supply' * 40; L3 = 'E' * 58 + '🧠🧠 and the rest of a long title'
    for nome, tipo, tit, tit2, dopo, atteso in [
            ('una pagina', 'pdf', 'Cellula', 'Supply and demand', 'altro', '📎 1 pagina inserita in «Cellula».'), ('titolo inglese', 'pdf', 'Supply and demand', 'Cellula', 'altro', '📎 1 pagina inserita in «Supply and demand».'),
            ('tre pagine', 'tre pagine', 'Cellula', 'Altro', 'altro', '📎 3 pagine inserite in «Cellula».'), ('foto con testo', 'foto', 'Cellula', 'Altro', 'altro', '📎 1 pagina inserita in «Cellula» · testo copiato sotto.'),
            ('file di testo', 'testo', 'Cellula', 'Altro', 'altro', "✓ Testo di «cellula» aggiunto all'appunto «Cellula»"), ('senza titolo', 'pdf', '', 'Altro', 'altro', '📎 1 pagina inserita in «Riga.».'), ('senza titolo, solo a penna', 'pdf', None, 'Altro', 'altro', '📎 1 pagina inserita in «Appunto».'),
            ('stesso titolo', 'pdf', 'Cellula', 'Cellula', 'altro', '📎 1 pagina inserita in «Cellula».'), ('titolo lungo', 'pdf', L1, 'Altro', 'altro', '📎 1 pagina inserita in «' + L1[:59].rstrip() + '…».'),
            ('titolo lungo di una parola', 'testo', L2, 'Altro', 'altro', "✓ Testo di «cellula» aggiunto all'appunto «" + L2[:59] + '…»'), ('titolo lungo con emoji al taglio', 'pdf', L3, 'Altro', 'altro', '📎 1 pagina inserita in «' + 'E' * 58 + '🧠…».'),
            ('chiuso, nessun altro aperto', 'pdf', 'Cellula', 'Altro', 'niente', '📎 1 pagina inserita in «Cellula».'), ('chiuso, foto con testo', 'foto', 'Supply and demand', 'Altro', 'niente', '📎 1 pagina inserita in «Supply and demand» · testo copiato sotto.'),
            ('chiuso, file di testo', 'testo', 'Cellula', 'Altro', 'niente', "✓ Testo di «cellula» aggiunto all'appunto «Cellula»"), ('altra scheda dell’app', 'tre pagine', 'Cellula', 'Altro', 'scheda', '📎 3 pagine inserite in «Cellula».'),
            ('mai chiuso', 'pdf', 'Cellula', 'Altro', 'aperto', '📎 1 pagina inserita. Scrivici sopra con la penna.'), ('mai chiuso, file di testo', 'testo', 'Cellula', 'Altro', 'aperto', "✓ Testo di «cellula» aggiunto all'appunto"),
            ('riaperto lo stesso', 'pdf', 'Cellula', 'Altro', 'stesso', '📎 1 pagina inserita. Scrivici sopra con la penna.'), ('riaperto lo stesso, file di testo', 'testo', 'Supply and demand', 'Altro', 'stesso', "✓ Testo di «cellula» aggiunto all'appunto")]:
        n = 'dove, %s: ' % nome; ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); pg = ctx.new_page(); er = []; pg.on('pageerror', lambda e: er.append(str(e)))
        pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.evaluate(FERMI); pg.evaluate("t => t.forEach((titolo, i) => Appunti.salva({ id: 'ap-' + (i + 1), type: 'appunto', updatedAt: 0, titolo: titolo || '', testo: titolo === null ? '' : 'Riga.', creato: '2026-12-25', ...(titolo === null && { mano: { t: [codTratto('#1f2a44', 2, 'b', [[60, 300, .5], [200, 700, .5]])], h: 1400, sf: 'righe' } }) }))", [tit, tit2])
        pg.evaluate("() => apriAppunto(Stato.prendi('ap-1'))"); pg.locator('dialog.visore').wait_for(); f, mime, dati = FILE[tipo]
        pg.locator('.appunto input[type=file]').set_input_files([{'name': f, 'mimeType': mime, 'buffer': dati}]); pg.wait_for_function('() => __chiesti > 0')
        if dopo != 'aperto': pg.locator('dialog.visore .visore-testa .btn-testo').click(); pg.wait_for_function("() => !document.querySelector('dialog.visore')")
        if dopo == 'scheda': pg.locator('.tabbar button').nth(1).click()
        if dopo in ('altro', 'stesso'): pg.evaluate("id => apriAppunto(Stato.prendi(id))", 'ap-2' if dopo == 'altro' else 'ap-1'); pg.locator('dialog.visore').wait_for()
        pg.evaluate('() => __vai()'); attesa(lambda: pg.wait_for_function("() => [...document.querySelectorAll('.avviso')].some(a => /inserit|aggiunto/.test(a.dataset.testo))", timeout=15000))
        r = pg.evaluate("() => { const a = [...document.querySelectorAll('.avviso')].find(a => /inserit|aggiunto/.test(a.dataset.testo)); if (!a) return {}; const q = a.getBoundingClientRect(); return { t: a.dataset.testo, dentro: q.left >= 0 && q.right <= innerWidth && q.top >= 0 && q.bottom <= innerHeight && a.scrollWidth <= a.clientWidth, alto: Math.round(q.height) }; }")
        ok(r.get('t') == atteso, n + 'l’avviso è quello atteso (%r)' % r.get('t')); ok(r.get('dentro') and r['alto'] <= 160, n + 'a 360 px sta tutto nello schermo (%s px)' % r.get('alto'))
        l = {x['id']: x for x in pg.evaluate(STATO)}; ok(len(l) == 2 and l['ap-2']['testo'] == 'Riga.' and not l['ap-2']['y'] and (l['ap-1']['y'] or 'Testo del file.' in l['ap-1']['testo']), n + 'il file è nell’appunto che lo aveva chiesto, non nell’altro'); ok(not er, n + 'nessun errore di pagina %s' % er[:2]); ctx.close()
    b.close()
srv.shutdown(); print('TUTTO OK' if not err else 'FALLITI: %d' % len(err)); raise SystemExit(bool(err))
