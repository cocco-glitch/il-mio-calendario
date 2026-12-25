"""Appunto chiuso mentre l'app prepara una foto, un PDF o un file di testo scelti col 📎 (25/12/2026, trovato nella revisione 3.3.i).
Prima finivano nell'editor chiuso: se nel frattempo l'appunto era cambiato o riaperto ne nasceva una seconda copia «(altra versione…)», e se era stato eliminato tornava da solo.
Ora vanno nell'appunto com'è adesso, una volta sola: chiuso, in un'altra sezione, cambiato, riaperto (scritto, disegnato, parole non ancora salvate), nuovo e vuoto.
Le pagine vanno sotto a ciò che è scritto a penna. Eliminato: resta eliminato e lo dice; «Annulla» prima che il file sia pronto lo riporta, e il file entra. Due file scelti insieme: tutti e due.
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
CASI = ('mai chiuso', 'chiuso', 'altra sezione', 'cambiato', 'riaperto e scritto', 'riaperto e disegnato', 'riaperto, parole non salvate', 'nuovo e vuoto', 'eliminato', 'eliminato e annullato', 'due file', 'memoria piena')
ok(len(FILE['pdf pesante'][2]) > 20e6, 'il PDF pesante lo è davvero (%d MB)' % (len(FILE['pdf pesante'][2]) / 1e6))
with sync_playwright() as p:
    b = p.chromium.launch()
    for tipo, caso in [(t, c) for t in FILE for c in CASI if (c in ('chiuso', 'cambiato', 'memoria piena') if t == 'pdf pesante' else t != 'pdf' or c in ('chiuso', 'cambiato', 'riaperto e disegnato', 'eliminato'))]:
        n = '%s, %s: ' % (tipo, caso); ctx = b.new_context(bypass_csp=True, viewport={'width': 820, 'height': 900}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); pg = ctx.new_page(); pg.er = []; pg.on('pageerror', lambda e: pg.er.append(str(e)))
        pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.evaluate(FERMI); nuovo = caso == 'nuovo e vuoto'
        def apri(): pg.evaluate("() => apriAppunto(Stato.prendi('ap-1'))"); pg.locator('dialog.visore').wait_for()
        def via(): pg.wait_for_function("() => !document.querySelector('dialog.visore')")
        def chiudi(): pg.locator('dialog.visore .visore-testa .btn-testo').click(); via()
        def avv(t): return attesa(lambda: pg.wait_for_function("t => document.querySelector('#avvisi').textContent.includes(t)", arg=t, timeout=15000))
        pg.evaluate("() => apriAppunto()") if nuovo else (pg.evaluate(PRIMA), apri())
        pg.wait_for_function("() => typeof AppuntoAperto !== 'undefined'"); nome, mime, dati = FILE[tipo]; f = [{'name': nome, 'mimeType': mime, 'buffer': dati}]
        pg.locator('.appunto input[type=file]').set_input_files(f + ([{'name': 'secondo.txt', 'mimeType': 'text/plain', 'buffer': b'Altro file.'}] if caso == 'due file' else [])); pg.wait_for_function('() => __chiesti > 0')
        if caso.startswith('eliminato'): pg.locator('.visore-strumenti button').last.click(); pg.get_by_text('Elimina appunto').click(); via()
        elif caso not in ('mai chiuso', 'memoria piena'): chiudi()
        if caso == 'altra sezione': pg.locator('.tabbar button').nth(1).click()
        if caso == 'cambiato': pg.evaluate("() => { const x = Stato.prendi('ap-1'); Appunti.salva({ ...x, testo: x.testo + '\\nRiga nuova.' }); }")
        if caso == 'eliminato e annullato': pg.locator('#avvisi').get_by_role('button', name='Annulla').click(); pg.wait_for_function("() => !!Stato.prendi('ap-1')")
        if caso.startswith('riaperto'):
            apri(); pg.wait_for_selector('canvas.mano-vivo')
            if 'disegnato' in caso:
                c = pg.locator('canvas.mano-vivo').bounding_box(); pg.mouse.move(c['x'] + 300, c['y'] + 100); pg.mouse.down(); [pg.mouse.move(c['x'] + 300 + i * 12, c['y'] + 100 + i * 5) for i in range(12)]; pg.mouse.up(); pg.wait_for_function("() => Stato.prendi('ap-1').mano.t.length === 2", timeout=8000)
            elif caso == 'riaperto e scritto': pg.evaluate(SCRIVI); pg.wait_for_function("() => Stato.prendi('ap-1').testo.includes('nuova')")
        if caso == 'memoria piena': pg.evaluate(PIENA)
        # parole appena scritte: il file è pronto nello stesso istante, prima del salvataggio di 1,5 s
        if 'non salvate' in caso: pg.evaluate(SCRIVI); ok('nuova' not in pg.evaluate("() => Stato.prendi('ap-1').testo"), n + 'il caso c’è stato')
        pg.evaluate('() => __vai()')
        if caso == 'eliminato':
            ok(avv('Appunto eliminato: «cellula» non è stato aggiunto.'), n + 'lo dice'); ok(pg.evaluate(STATO) == [], n + 'resta eliminato (%s)' % pg.evaluate(STATO)); ok(not pg.er, n + 'nessun errore di pagina %s' % pg.er[:2]); ctx.close(); continue
        if caso != 'memoria piena': ok(avv('Testo di «secondo» aggiunto' if caso == 'due file' else 'Testo di «cellula» aggiunto' if tipo == 'testo' else '8 pagine inserite' if tipo == 'pdf pesante' else '1 pagina inserita'), n + 'lo dice')
        if caso == 'memoria piena': ok(avv('Memoria del dispositivo piena'), n + 'dice che non è salvato, e non solo «aggiunto»'); pg.evaluate('() => { __piena = false; }'); chiudi(); pg.evaluate('() => Stato.ritenta()'); ok(attesa(lambda: attendi_async(pg, "() => Stato.scritto().then(() => !Stato.nonSalvati)", timeout=20000)), n + 'liberata, si salva')
        if caso == 'riaperto, parole non salvate': pg.wait_for_function("() => Stato.prendi('ap-1').testo.includes('nuova')")
        l = pg.evaluate(STATO); ok(len(l) == 1, n + 'un appunto solo (%s)' % [x['t'] for x in l]); x = l[0]; atteso = ([] if nuovo else ['Prima riga.']) + (['Riga nuova.'] if caso in ('cambiato', 'riaperto e scritto', 'riaperto, parole non salvate') else []) + (['Altro file.'] if caso == 'due file' else []) + {'foto': ['Testo letto dalla foto.'], 'pdf': [], 'pdf pesante': [], 'testo': ['Testo del file.']}[tipo]
        ok(all(x['testo'].count(t) == 1 for t in atteso), n + 'c’è tutto il testo, una volta (%r)' % x['testo']); ok(len(x['y']) == {'testo': 0, 'pdf pesante': 8}.get(tipo, 1) and x['tr'] == (0 if nuovo else 2 if 'disegnato' in caso else 1), n + 'pagine e tratti ci sono tutti (%d, %d)' % (len(x['y']), x['tr']))
        if tipo != 'testo' and caso in ('chiuso', 'altra sezione', 'cambiato', 'eliminato e annullato', 'due file'): ok(x['y'][0] >= 700, n + 'la pagina va sotto a ciò che è scritto a penna (y %d, tratto fino a 700)' % x['y'][0])
        pg.reload(); pg.wait_for_selector('.tabbar'); ok(pg.evaluate(STATO) == l, n + 'ricaricando l’app c’è ancora tutto')
        ok(not pg.er, n + 'nessun errore di pagina %s' % pg.er[:2]); ctx.close()
    b.close()
srv.shutdown(); print('TUTTO OK' if not err else 'FALLITI: %d' % len(err)); raise SystemExit(bool(err))
