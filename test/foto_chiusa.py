"""Una foto del telefono aggiunta a un appunto, e l'app che va dietro o si chiude subito dopo (26/12/2026, R29): alla riapertura la foto c'è, intera. Tre uscite (comune.py, USCITE).
La foto è un JPEG 3024×4032, come quelle dell'iPhone; dal pulsante 📎 dell'app. Finta solo la lettura del testo. Pensata per il job WebKit: niente CDP.
Stampa anche quanto testo tiene localStorage in questo browser: la copia d'emergenza sta lì, e il limite cambia da un motore all'altro."""
import base64, os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, USCITE, LENTA, apri_app, testimone, esci_e_riapri
srv, BASE = servi(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); URL = ruolo_url(BASE + 'index.html', 'owner'); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
# la foto la crea il browser: nel job WebKit non c'è Pillow
FOTO = """() => { let x = 7; const caso = () => (x = Math.imul(x, 48271) >>> 0) & 255, p = document.createElement('canvas'); p.width = 252; p.height = 336; const c = p.getContext('2d'), d = c.createImageData(252, 336);
  for (let i = 0; i < d.data.length; i++) d.data[i] = i % 4 === 3 ? 255 : caso(); c.putImageData(d, 0, 0); const g = document.createElement('canvas'); g.width = 3024; g.height = 4032; g.getContext('2d').drawImage(p, 0, 0, 3024, 4032); return g.toDataURL('image/jpeg', .85); }"""
# poco dopo l'app sposta la foto nell'archivio delle immagini e nell'appunto lascia un riferimento: si segue come fa lei
LEGGI = """async () => { const a = Stato.prendi('ap-1'), im = a?.mano?.im || []; let s = im[0]?.s || ''; const spostata = Allegati.eRif(s); if (spostata) s = await Allegati.risolvi(s).catch(() => ''); if (!s) return { n: im.length, testo: a?.testo || '', spostata, w: 0, h: 0 };
  const i = new Image(); await new Promise(r => { i.onload = i.onerror = r; i.src = s; }); return { n: im.length, testo: a.testo, spostata, w: i.naturalWidth, h: i.naturalHeight, kb: Math.round(s.length / 1024) }; }"""
SPAZIO = "() => { let a = 0, b = 16e6; const k = 'prova-spazio'; while (b - a > 1e5) { const m = Math.round((a + b) / 2); try { localStorage.setItem(k, 'x'.repeat(m)); a = m; } catch (_) { b = m; } } localStorage.removeItem(k); return a; }"
with sync_playwright() as p:
    b = p.chromium.launch()
    for uscita in USCITE:
        n = uscita + ': '; ctx = b.new_context(bypass_csp=True, viewport={'width': 414, 'height': 896}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); pg = apri_app(ctx, URL); testimone(pg)
        if uscita == USCITE[0]: print('  --  localStorage tiene circa %.1f milioni di caratteri' % (pg.evaluate(SPAZIO) / 1e6))
        pg.evaluate("async () => { await editorMano(); await caricaChunk('lettore-file.js', () => typeof LettoreFile !== 'undefined'); LettoreFile.testo = async () => 'Mitosi: profase, metafase.'; Appunti.salva({ id: 'ap-1', type: 'appunto', updatedAt: 0, titolo: 'Cellula', testo: 'Prima riga.', creato: '2026-12-25' }); await Stato.scritto(); apriAppunto(Stato.prendi('ap-1')); }")
        pg.locator('dialog.visore').wait_for()
        u = pg.evaluate(FOTO); foto = base64.b64decode(u.split(',')[1]); ok(u.startswith('data:image/jpeg') and len(foto) > 5e5, n + 'la foto di prova è un JPEG vero (%d KB)' % (len(foto) // 1024))
        if 'lento' in uscita: pg.evaluate(LENTA, 60000)
        pg.locator('.appunto input[type=file]').set_input_files([{'name': 'IMG_0001.jpg', 'mimeType': 'image/jpeg', 'buffer': foto}]); pg.wait_for_function("() => Stato.prendi('ap-1').mano?.im?.length === 1", timeout=30000)
        pg, c, er = esci_e_riapri(ctx, pg, uscita, URL); ok(c, n + 'ciò che era già salvato c’è ancora (se manca, è la prova a non funzionare in questo browser)')
        r = pg.evaluate(LEGGI); ok(r['n'] == 1 and (r['w'], r['h']) == (1200, 1600), n + 'la foto c’è, una volta sola e intera (%s)' % r)
        ok(r['testo'].count('Prima riga.') == 1 and r['testo'].count('Mitosi: profase, metafase.') == 1, n + 'il testo di prima e quello letto dalla foto ci sono, una volta (%r)' % r['testo'])
        pg.wait_for_function("() => Allegati.eRif(Stato.prendi('ap-1').mano?.im?.[0]?.s)", timeout=30000) if r['n'] else None; pg.evaluate('async () => { await Stato.scritto(); }'); er += pg.er; pg.close(); pg = apri_app(ctx, URL); r = pg.evaluate(LEGGI)
        ok(r['spostata'] and (r['n'], r['w'], r['h']) == (1, 1200, 1600), n + 'spostata nell’archivio delle immagini e riaperta ancora: c’è (%s)' % {k: r[k] for k in ('n', 'spostata', 'w', 'h')})
        ok(not er and not pg.er, n + 'nessun errore di pagina %s' % (er + pg.er)[:2]); ctx.close()
    b.close()
srv.shutdown(); print('TUTTO OK' if not err else 'FALLITI: %d' % len(err)); raise SystemExit(bool(err))
