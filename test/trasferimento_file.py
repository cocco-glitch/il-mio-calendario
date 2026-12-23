"""Trasferimento sicuro (21/12/2026, ruolo C; progetto approvato dall'utente, via B). Il percorso che l'utente ha fatto a mano
(artefatto › Esporta backup → file → PWA › Importa) in due tasti certi:
1. artefatto › Altro › Dati e backup › «Porta nella PWA»: scarica «calendario-per-la-PWA-<data>.json» (stesso formato del backup) e la riga
   dello scambio dice «mandati N»;
2. PWA › Altro › Dati e backup › «Prendi da Claude»: scelta del file → «Prendere i dati da Claude?» con i 4 numeri PRIMA, un solo tasto
   «Unisci» (mai «Ripristina»): vince la versione più recente, ciò che è stato modificato nella PWA dopo resta; Annulla non tocca nulla;
3. la riga «Ultimo scambio con …» è la stessa per ponte e file, nelle due app.
Due materie e due lingue nei dati (anatomia IT, statistics EN). Chromium 360 px, rete chiusa, nessuna chiave AI."""
import os, re, subprocess, tempfile, time
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, MASCOTTE_SPENTA, attesa

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, BASE = servi()
srvA, BASE_A = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

T = int(time.time() * 1000)
# in Claude: un appunto nuovo (IT), un appunto modificato dopo (EN) e un promemoria che nella PWA è stato modificato ancora dopo
CLAUDE = """(T) => { Stato.salva({ id: 'tr-app', type: 'appunto', titolo: 'Plesso brachiale', testo: 'Radici da C5 a T1.' }, true);
  Stato.salva({ id: 'tr-ev', type: 'appunto', titolo: 'Statistics lecture: sampling distributions', testo: 'The standard error shrinks with n.', vt: { titolo: { h: '-', v: { pwa: 1 } }, testo: { h: '-', v: { pwa: 1 } } } }, true);   // nato nella PWA, cambiato qui
  Stato.rec.get('tr-ev').updatedAt = T;
  Stato.salva({ id: 'tr-task', type: 'task', titolo: 'Ripasso (versione di Claude)', priorita: 0, fatto: false }, true); Stato.rec.get('tr-task').updatedAt = T - 60000;
  return Stato.scritto(); }"""
PWA = """(T) => { Stato.salva({ id: 'tr-ev', type: 'appunto', titolo: 'Statistics lecture', testo: 'Notes.' }, true); for (const k of ['titolo', 'testo']) Stato.rec.get('tr-ev').vt[k].v = { pwa: 1 }; Stato.rec.get('tr-ev').updatedAt = T - 3600000;
  Stato.salva({ id: 'tr-task', type: 'task', titolo: 'Ripasso (modificato nella PWA dopo)', priorita: 0, fatto: false }, true); Stato.rec.get('tr-task').updatedAt = T;
  return Stato.scritto(); }"""
DATI = "() => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); UI.altroSez = 'dati'; vai('altro'); }"
AVVISI = "() => [...document.querySelectorAll('#avvisi .avviso')].map(a => a.dataset.testo).join(' | ')"

with sync_playwright() as p:
    br = p.chromium.launch()
    # ---- 1. artefatto: «Porta nella PWA» ----
    ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', accept_downloads=True)
    chiudi_rete(ctx, forza=True); ctx.add_init_script(MASCOTTE_SPENTA)
    a = ctx.new_page(); aerr = []; a.on('pageerror', lambda e: aerr.append(str(e)))
    a.goto(BASE_A + 'index.html'); a.wait_for_selector('.tabbar'); a.wait_for_function("() => IN_ARTEFATTO")
    a.evaluate(CLAUDE, T); a.evaluate(DATI)
    tasto = a.get_by_role('button', name='Porta nella PWA')
    tasto.wait_for()
    ok(a.get_by_role('button', name='Prendi da Claude').count() == 0, '1 nell\'artefatto c\'è «Porta nella PWA», non «Prendi da Claude»')
    with a.expect_download(timeout=15000) as dl:
        tasto.click()
    d = dl.value
    ok(re.match(r'calendario-per-la-PWA-\d{4}-\d\d-\d\d\.json$', d.suggested_filename), '1 il file ha un nome riconoscibile (%s)' % d.suggested_filename)
    FILE = os.path.join(tempfile.mkdtemp(), d.suggested_filename); d.save_as(FILE)   # il download sparisce alla chiusura del contesto
    ok(attesa(lambda: a.wait_for_function("() => /Altro › Dati e backup › I miei dati, «Importa backup», «Prendi da Claude»/.test((" + AVVISI + ")())", timeout=5000)), '1 l\'avviso dice dove aprirlo nella PWA, con il nome esatto della pagina (%s)' % a.evaluate(AVVISI)[:120])
    ok(re.match(r'Ultimo scambio con la PWA: mandati \d+ alle \d\d:\d\d\.$', a.evaluate("() => Scambio.riga()")), '1 riga dello scambio nell\'artefatto: «mandati N» (%s)' % a.evaluate("() => Scambio.riga()"))
    a.evaluate("() => document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove())")
    a.locator('.ponte-esito').scroll_into_view_if_needed()
    ok(re.match(r'Ultimo scambio con la PWA: mandati', a.locator('.ponte-esito').inner_text()), '1 la riga si vede nella scheda Google Drive di Claude (%s)' % a.locator('.ponte-esito').inner_text())
    ok(a.evaluate("() => document.documentElement.scrollWidth") <= 360, '1 a 360 px niente scorrimento orizzontale')
    a.get_by_role('button', name='Porta nella PWA').scroll_into_view_if_needed(); a.screenshot(path=os.path.join(RAD, 'test', 'trasferimento-artefatto-360.png'))
    ok(not aerr, 'artefatto: nessun errore JS (%s)' % aerr[:2])
    ctx.close()

    # ---- 2. PWA: «Prendi da Claude» ----
    ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    chiudi_rete(ctx, forza=True); ctx.add_init_script(MASCOTTE_SPENTA)
    q = ctx.new_page(); perr = []; q.on('pageerror', lambda e: perr.append(str(e)))
    # da ospite: nessun dato precaricato del proprietario che arrivi a metà prova (lo Stato cambia solo per ciò che fa il test)
    q.goto(ruolo_url(BASE + 'index.html', 'ospite')); q.wait_for_selector('.tabbar')
    q.evaluate(PWA, T); q.evaluate(DATI)
    menu = q.get_by_role('button', name='Importa backup'); menu.wait_for()
    class Prendi:   # 22/12: «Prendi da Claude» sta nel menu «Importa backup ▾»
        def click(self): menu.click(); q.get_by_role('menuitem', name='Prendi da Claude', exact=True).click()
    prendi = Prendi()
    ok(q.get_by_role('button', name='Porta nella PWA').count() == 0, '2 nella PWA c\'è «Prendi da Claude», non «Porta nella PWA»')
    n_az = q.evaluate("() => [...document.querySelectorAll('section.card')].find(s => /Esporta backup/.test(s.textContent)).querySelectorAll('.bottoni button').length")
    ok(n_az <= 5, '2 regola dei menu: al massimo 5 azioni nella scheda dei backup (%d)' % n_az)
    # B (21/12): un file che non è un backup, o un backup vuoto, lo dice PRIMA del riepilogo e non unisce niente
    cart = tempfile.mkdtemp(); falso = os.path.join(cart, 'appunti.json'); vuoto = os.path.join(cart, 'vuoto.json')
    open(falso, 'w').write('{"titolo": "non sono un backup"}'); open(vuoto, 'w').write('{"formato": "il-mio-calendario", "versione": 2, "records": []}')
    IMPRONTA = "() => JSON.stringify(Stato.esporta().map(r => [r.id, r.updatedAt]).sort())"
    for f, atteso in ((falso, 'File non valido: non è un backup'), (vuoto, 'Il backup è vuoto')):
        q.evaluate("() => document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove())")
        prima = q.evaluate(IMPRONTA)
        with q.expect_file_chooser() as fc: prendi.click()
        fc.value.set_files(f)
        detto = attesa(lambda: q.wait_for_function("(t) => (" + AVVISI + ")().includes(t)", arg=atteso, timeout=5000))
        st = [detto, q.locator('dialog[open]').count(), q.evaluate(IMPRONTA) == prima, q.evaluate("() => !Stato.prendi('tr-app')")]
        ok(all(st[i] for i in (0, 2, 3)) and st[1] == 0, '2 %s: lo dice, nessun riepilogo, niente unito (%s, %s)' % (os.path.basename(f), q.evaluate(AVVISI)[:80], st))
    # Annulla: niente cambia
    with q.expect_file_chooser() as fc: prendi.click()
    fc.value.set_files(FILE)
    q.wait_for_selector('dialog[open] .dialogo-titolo:has-text("Prendere i dati da Claude?")')
    testo = q.inner_text('dialog[open]')
    voci = [x.strip() for x in q.locator('dialog[open] button').all_inner_texts()]
    ok(re.search(r'\d+ nuov[oi] · 1 aggiornato · \d+ già presenti · 1 saltato perché modificato qui dopo', testo) is not None, '2 i 4 numeri PRIMA di unire (%s)' % re.sub(r'\s+', ' ', testo)[:200])
    ok('Unisci' in voci and not any('Ripristina' in v for v in voci), '2 un solo modo, «Unisci», mai «Ripristina» (%s)' % voci)
    q.keyboard.press('Escape'); q.wait_for_selector('dialog[open]', state='detached')
    ok(q.evaluate("() => !Stato.prendi('tr-app') && Stato.prendi('tr-ev').titolo === 'Statistics lecture'"), '2 Annulla non tocca nulla')
    # Unisci
    with q.expect_file_chooser() as fc: prendi.click()
    fc.value.set_files(FILE)
    q.wait_for_selector('dialog[open] .dialogo-titolo:has-text("Prendere i dati da Claude?")')
    q.locator('dialog[open] button', has_text='Unisci').click(); q.wait_for_selector('dialog[open]', state='detached')
    st = q.evaluate("() => [Stato.prendi('tr-app')?.testo, Stato.prendi('tr-ev')?.titolo, Stato.prendi('tr-task')?.titolo]")
    ok(st == ['Radici da C5 a T1.', 'Statistics lecture: sampling distributions', 'Ripasso (modificato nella PWA dopo)'],
       '2 Unisci: nuovo arrivato (IT), più recente di Claude vince (EN), modificato qui dopo resta (%s)' % st)
    ok(attesa(lambda: q.wait_for_function("() => /^Da Claude: \\d+ nuov[oi] · 1 aggiornato/.test((" + AVVISI + ")())", timeout=5000)), '2 l\'esito con gli stessi numeri (%s)' % q.evaluate(AVVISI)[:120])
    ok(re.match(r'Ultimo scambio con l’artefatto: ricevuti \d+ alle \d\d:\d\d\.$', q.evaluate("() => Scambio.riga()")), '3 riga dello scambio nella PWA: «ricevuti N», stessa forma dell\'artefatto (%s)' % q.evaluate("() => Scambio.riga()"))
    ok(q.evaluate("() => document.documentElement.scrollWidth") <= 360, '2 a 360 px niente scorrimento orizzontale')
    menu.scroll_into_view_if_needed(); q.screenshot(path=os.path.join(RAD, 'test', 'trasferimento-pwa-360.png'))
    ok(not perr, 'PWA: nessun errore JS (%s)' % perr[:2])
    br.close()

print('ERRORI: %d' % len(err) if err else 'TUTTO OK')
raise SystemExit(1 if err else 0)
