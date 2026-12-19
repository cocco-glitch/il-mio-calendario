"""144 (18/12/2026): movimento che dà un'informazione, dal video delle transizioni (audit docs/audit/2026-12-17-solidita.md).
- Toggle squash: mentre premi un `.interruttore` il pallino si allunga verso dove andrà (scaleX 1,25, solo transform);
  acceso, si allunga verso sinistra restando dentro la pista.
- Segmenti a 0,97: la voce di un `.segmenti` premuta resta stretta a 0,97 come gli altri pulsanti (punto 3 confermato
  dall'utente; c'era già con `button:active`, qui si controlla che lo scivolo non la perda).
- Pill glide: dopo il tocco su un'altra voce di un `.segmenti` l'evidenza parte dalla voce di prima e scivola sulla nuova
  (dice da dove vieni e dove sei), anche se il clic ridisegna la pagina e anche nei segmenti che scorrono (Studio).
  Solo transform, al massimo 300 ms; niente scivolo con «riduci movimento» o Animazioni: Ridotte.
Prima del 144: l'interruttore scorreva senza schiacciarsi, i segmenti non reagivano alla pressione, l'evidenza saltava."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
def aspetta(pg, cond, ms=3000):
    """Attesa di una condizione che, se non arriva, diventa un FAIL contato invece di fermare il test."""
    try: pg.wait_for_function(cond, timeout=ms); return True
    except Exception: return False

# il pallino (::after) dell'interruttore: matrice di trasformazione → (scaleX, translateX)
PALLINO = """() => { const m = new DOMMatrix(getComputedStyle(document.querySelector('#p144 span'), '::after').transform);
  return [m.a, m.e]; }"""
INTERRUTTORE = """acceso => { document.getElementById('p144')?.remove();
  const l = h('label.interruttore', { id: 'p144' }, h('input', { type: 'checkbox', checked: acceso, 'aria-label': 'prova' }), h('span'));
  l.style.cssText = 'position:fixed;left:40px;top:300px;z-index:99'; document.body.append(l); }"""
# clic su un'altra voce del gruppo `sel`; appena dopo il ridisegno: pillola, sua posizione e sua animazione
SCIVOLA = """async ([sel, testo]) => {
  const s = document.querySelector(sel), da = s.querySelector('button.attivo'), q0 = da.getBoundingClientRect(), s0 = s.getBoundingClientRect();
  const r0 = { left: q0.left - s0.left, width: q0.width };   // rispetto al gruppo: il gruppo può spostarsi (foglio che cresce)
  const b = [...s.querySelectorAll('button')].find(x => x.textContent.trim() === testo);
  b.click(); await Promise.resolve();
  // la pillola nasce prima del disegno; se un secondo ridisegno la sposta in un gruppo nuovo, si legge quella finale (≤ 300 ms)
  const pill = () => [...document.querySelectorAll(sel)].pop().querySelector('.seg-pill');
  if (!pill()) for (let i = 0; i < 20 && !pill(); i++) await new Promise(r => requestAnimationFrame(r));
  const g = [...document.querySelectorAll(sel)].pop(), p = g.querySelector('.seg-pill'), nuova = g.querySelector('button.attivo');
  if (!p) return { pillola: false, nuova: nuova && nuova.textContent.trim() };
  const a = p.getAnimations()[0], kf = a ? a.effect.getKeyframes() : [], rg = g.getBoundingClientRect(), rp = p.getBoundingClientRect(), qn = nuova.getBoundingClientRect();
  const r = { left: rp.left - rg.left, width: rp.width }, rn = { left: qn.left - rg.left };
  return { pillola: true, nuova: nuova.textContent.trim(), dentro: p.parentElement === g,
    partenza: Math.abs(r.left - r0.left), larghezza: Math.abs(r.width - r0.width), arrivo: Math.abs(rn.left - r0.left),
    durata: a ? a.effect.getTiming().duration : -1,
    proprieta: [...new Set(kf.flatMap(k => Object.keys(k).filter(x => !['offset', 'computedOffset', 'easing', 'composite'].includes(x))))],
    sfondo: getComputedStyle(nuova).backgroundColor };
}"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')

    # --- A. toggle squash ---
    for acceso in (False, True):
        pg.evaluate(INTERRUTTORE, acceso)
        riposo = pg.evaluate(PALLINO)
        box = pg.locator('#p144 input').bounding_box()
        pg.mouse.move(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2); pg.mouse.down()
        aspetta(pg, "() => new DOMMatrix(getComputedStyle(document.querySelector('#p144 span'), '::after').transform).a > 1.249")
        premuto = pg.evaluate(PALLINO)
        # bordi del pallino (22 px a left 3) dentro la pista di 48 px, dalla parte giusta
        sx, dx = 3 + premuto[1], 3 + premuto[1] + 22 * premuto[0]
        ok(abs(premuto[0] - 1.25) < 0.01, 'A %s: premendo il pallino si allunga (scaleX %.2f, a riposo %.2f)' % ('acceso' if acceso else 'spento', premuto[0], riposo[0]))
        ok(sx >= 2.9 and dx <= 45.1, 'A %s: il pallino allungato resta nella pista (%.1f–%.1f px su 48)' % ('acceso' if acceso else 'spento', sx, dx))
        ok((abs(sx - 3) < 0.2) if not acceso else (abs(dx - 45) < 0.2), 'A %s: si allunga verso dove andrà (bordo fermo: %.1f–%.1f)' % ('acceso' if acceso else 'spento', sx, dx))
        pg.mouse.up()
    tr = pg.evaluate("() => getComputedStyle(document.querySelector('#p144 span'), '::after').transitionProperty")
    ok(tr == 'transform', 'A: il pallino anima solo transform (%s)' % tr)
    pg.evaluate("() => document.getElementById('p144').remove()")

    # --- B. segmenti a 0,97 ---
    pg.evaluate("() => vai('cal', 'giorno', oggi())"); pg.wait_for_selector('.cal-barra .segmenti button.attivo')
    seg = pg.locator('.cal-barra .segmenti button:not(.attivo)').first
    box = seg.bounding_box(); pg.mouse.move(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2); pg.mouse.down()
    aspetta(pg, "() => { const b = document.querySelector('.cal-barra .segmenti button:active'); return b && new DOMMatrix(getComputedStyle(b).transform).a < 0.9705; }")
    sc = pg.evaluate("() => { const b = document.querySelector('.cal-barra .segmenti button:active'); return b ? new DOMMatrix(getComputedStyle(b).transform).a : -1; }")
    ok(abs(sc - 0.97) < 0.002, 'B: la voce premuta di un segmento si stringe a 0,97 (%.3f)' % sc)
    pg.mouse.move(5, 5); pg.mouse.up()   # rilascio fuori: niente clic
    tr = pg.evaluate("() => getComputedStyle(document.querySelector('.cal-barra .segmenti button')).transitionProperty")
    ok(tr == 'transform', 'B: le voci dei segmenti animano solo transform, lo sfondo cambia insieme alla pillola (%s)' % tr)

    # --- C. pill glide nel Calendario (il clic ridisegna tutta la pagina) ---
    pg.evaluate("() => vai('cal', 'giorno', oggi())"); pg.wait_for_selector('.cal-barra .segmenti button.attivo')
    r = pg.evaluate(SCIVOLA, ['.cal-barra .segmenti', 'Mese'])
    ok(r['pillola'] and r.get('dentro'), 'C: dopo il ridisegno c\'è la pillola dentro il gruppo nuovo (%s)' % r)
    if r['pillola']:
        ok(r['nuova'] == 'Mese', 'C: la voce scelta è Mese (%s)' % r['nuova'])
        ok(r['partenza'] < 1.5 and r['larghezza'] < 1.5, 'C: la pillola parte dalla voce di prima (scarto %.1f px, larghezza %.1f px)' % (r['partenza'], r['larghezza']))
        ok(r['arrivo'] > 40, 'C: la voce nuova è lontana dalla vecchia, lo scivolo si vede (%.0f px)' % r['arrivo'])
        ok(0 < r['durata'] <= 300, 'C: durata ≤ 300 ms (%s)' % r['durata'])
        ok(r['proprieta'] == ['transform'], 'C: solo transform (%s)' % r['proprieta'])
        ok(r['sfondo'] in ('rgba(0, 0, 0, 0)', 'transparent'), 'C: durante lo scivolo la voce nuova non ha il suo sfondo (niente doppia evidenza: %s)' % r['sfondo'])
        aspetta(pg, "() => { const a = document.querySelector('.seg-pill')?.getAnimations()[0]; return !a || a.currentTime > 100; }"); pg.screenshot(path='test/artifacts/p144-scivolo-360.png')
    aspetta(pg, "() => !document.querySelector('.seg-pill') && !document.querySelector('.segmenti.scivola')")
    fondo = pg.evaluate("() => getComputedStyle(document.querySelector('.cal-barra .segmenti button.attivo')).backgroundColor")
    ok(fondo not in ('rgba(0, 0, 0, 0)', 'transparent'), 'C: a fine scivolo la pillola sparisce e la voce ha di nuovo il suo sfondo (%s)' % fondo)
    pg.screenshot(path='test/artifacts/p144-segmenti-360.png')

    # --- D. tocco sulla voce già scelta: nessuno scivolo ---
    r = pg.evaluate(SCIVOLA, ['.cal-barra .segmenti', 'Mese'])
    ok(not r['pillola'], 'D: toccare la voce già scelta non fa scivolare nulla')

    # --- E. Studio (Ripassa · Piano · Progressi) e un gruppo che scorre e cambia la voce senza ridisegno ---
    pg.evaluate("() => { UI.studioSub = null; UI.studioVista = 'carte'; vai('studio'); }"); pg.wait_for_selector('.pagina [aria-label="Sezioni di Studio"] button.attivo')
    r = pg.evaluate(SCIVOLA, ['.pagina [aria-label="Sezioni di Studio"]', 'Progressi'])
    ok(r['pillola'] and r.get('dentro') and r['partenza'] < 1.5 and r['nuova'] == 'Progressi', 'E: Studio › Progressi: la pillola parte da Ripassa (%s)' % r)
    aspetta(pg, "() => !document.querySelector('.seg-pill')")
    pg.evaluate("""() => { const g = h('div.segmenti.scorre#p144s', null, ['Uno', 'Due', 'Tre', 'Quattro', 'Cinque', 'Sei', 'Sette', 'Otto'].map((t, i) =>
      h('button' + (i === 0 ? '.attivo' : ''), { type: 'button', onclick: e => { g.querySelector('.attivo').classList.remove('attivo'); e.currentTarget.classList.add('attivo'); } }, t)));
      g.id = 'p144s'; g.style.cssText = 'position:fixed;left:10px;right:10px;top:200px;z-index:99'; document.body.append(g); g.scrollLeft = 120; }""")
    r = pg.evaluate(SCIVOLA, ['#p144s', 'Sette'])
    ok(r['pillola'] and r.get('dentro') and r['partenza'] < 1.5 and r['larghezza'] < 1.5, 'E: segmenti che scorrono (scrollLeft 120), voce cambiata senza ridisegno: la pillola parte dalla voce di prima (%s)' % r)
    aspetta(pg, "() => !document.querySelector('.seg-pill')")
    pg.evaluate("() => document.getElementById('p144s').remove()")
    larga = pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth")
    ok(larga, 'E: niente scorrimento orizzontale della pagina a 360 px')

    # --- G. ridisegno a metà scivolo: la pillola passa al gruppo nuovo e riprende da dove era (niente salto indietro) ---
    pg.evaluate("() => vai('cal', 'giorno', oggi())"); pg.wait_for_selector('.cal-barra .segmenti button.attivo')
    r = pg.evaluate("""async () => {
      const s = document.querySelector('.cal-barra .segmenti'), r0 = s.querySelector('.attivo').getBoundingClientRect();
      [...s.querySelectorAll('button')].find(x => x.textContent.trim() === 'Mese').click(); await Promise.resolve();
      const a0 = s.isConnected ? null : document.querySelector('.cal-barra .seg-pill')?.getAnimations()[0];
      if (!a0) return { prima: false };
      while (a0.currentTime < 90 && a0.playState === 'running') await new Promise(r => requestAnimationFrame(r));
      const meta = document.querySelector('.cal-barra .seg-pill').getBoundingClientRect().left;
      disegna(); await Promise.resolve();
      const p = document.querySelector('.cal-barra .seg-pill'), a = p && p.getAnimations()[0];
      if (!a) return { prima: true, dopo: false };
      a.pause(); a.currentTime = 0; const x = p.getBoundingClientRect().left; a.play();
      const fine = document.querySelector('.cal-barra .segmenti .attivo').getBoundingClientRect().left;
      return { prima: true, dopo: true, r0: r0.left, meta, x, fine, durata: a.effect.getTiming().duration };
    }""")
    ok(r.get('dopo'), 'G: dopo un ridisegno a metà scivolo la pillola c\'è nel gruppo nuovo (%s)' % r)
    if r.get('dopo'):
        ok(abs(r['x'] - r['meta']) < 3, 'G: riprende da dove era (%.0f px, era a %.0f; partenza %.0f, arrivo %.0f)' % (r['x'], r['meta'], r['r0'], r['fine']))
        ok(r['durata'] < 280, 'G: solo per il tempo che restava (%.0f ms)' % r['durata'])
    aspetta(pg, "() => !document.querySelector('.seg-pill') && !document.querySelector('.segmenti.scivola')")

    # --- I. (allineamento 2) Studio a 3 viste (19/12): le sotto-viste (Statistiche · Errori) non esistono più; resta un solo gruppo, e la scelta scivola anche all'indietro col ridisegno ---
    pg.evaluate("() => { UI.studioSub = null; vaiStudio('statistiche'); }"); pg.wait_for_selector('.pagina [aria-label="Sezioni di Studio"] button.attivo')
    gruppi = pg.evaluate("() => [...document.querySelectorAll('.pagina .segmenti')].map(g => g.getAttribute('aria-label'))")
    ok(gruppi == ['Sezioni di Studio'] and not pg.evaluate("() => !!document.querySelector('.sotto-viste')"), 'I: in Progressi un solo gruppo di schede, nessuna seconda fila (%s)' % gruppi)
    r = pg.evaluate(SCIVOLA, ['.pagina [aria-label="Sezioni di Studio"]', 'Ripassa'])
    ok(r['pillola'] and r.get('dentro') and r['partenza'] < 1.5 and r['larghezza'] < 1.5 and r['nuova'] == 'Ripassa' and r['proprieta'] == ['transform'] and 0 < r['durata'] <= 300,
       'I: Progressi › Ripassa: la pillola parte da Progressi e scivola nel gruppo ridisegnato (%s)' % r)
    aspetta(pg, "() => !document.querySelector('.seg-pill')")
    pg.evaluate("() => vaiStudio('statistiche')"); pg.wait_for_selector('.pagina [aria-label="Sezioni di Studio"] button.attivo')
    sez = pg.evaluate("() => document.querySelector('.pagina [aria-label=\"Sezioni di Studio\"] button.attivo').textContent.trim()")
    ok(sez == 'Progressi', 'I: la sezione resta Progressi (%s)' % sez)
    ok(pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth"), 'I: niente scorrimento orizzontale a 360 px')
    pg.screenshot(path='test/artifacts/p144-sotto-viste-360.png')

    # --- H. (allineamento 1) schede del quiz Tastiera/Penna: sono `.segmenti`, la scelta scivola come altrove ---
    pg.wait_for_function("() => !!trovaScheda('C-3.1.1-1')")
    pg.evaluate("""async () => { localStorage.setItem('imc-quiz-strumenti', '1'); localStorage.removeItem('imc-nota-modo');
      const t = trovaScheda('C-3.1.1-1');
      await QuizApp.apri(t.pk, t.m, t.micro, t.s, () => [{ id: 'p144-mcq', sk: t.s.id, t: 'mcq', lv: 'Sbarramento', q: 'Quanta energia?', o: ['10', '20', '30', '40', '50'], e: 'Dieci.' }],
        { occh: 'Prova', titolo: 'Quiz p144', modo: 'neuro', verifica: true }); }""")
    pg.wait_for_selector('.qz-domanda'); pg.get_by_role('button', name='Note rapide', exact=True).click()
    pg.wait_for_selector('.segmenti.qz-schede button.attivo')
    vecchie = pg.evaluate("() => document.querySelectorAll('.qz-schede:not(.segmenti)').length")
    ok(vecchie == 0, 'H: le schede del quiz non hanno più un controllo a pillola proprio (%d)' % vecchie)
    r = pg.evaluate(SCIVOLA, ['.segmenti.qz-schede', 'Penna'])
    ok(r['pillola'] and r.get('dentro') and r['partenza'] < 1.5 and r['nuova'] == 'Penna' and r['proprieta'] == ['transform'] and 0 < r['durata'] <= 300,
       'H: Note rapide › Penna: la pillola parte da Tastiera e scivola (%s)' % r)
    # il foglio cresce passando a Penna (il gruppo sale di ~300 px): la pillola resta nella riga del gruppo, non attraversa lo schermo
    pg.get_by_role('tab', name='Tastiera').click(); aspetta(pg, "() => !document.querySelector('.seg-pill')")
    salto = pg.evaluate("""async () => { const g = document.querySelector('.segmenti.qz-schede'), y0 = g.getBoundingClientRect().top; let fuori = 0, mosso = 0, visti = 0;
      [...g.querySelectorAll('button')][1].click();
      for (let i = 0; i < 25; i++) { await new Promise(r => requestAnimationFrame(r)); const p = g.querySelector('.seg-pill'); if (!p) break; visti++;
        const rg = g.getBoundingClientRect(); mosso = Math.max(mosso, Math.abs(rg.top - y0)); fuori = Math.max(fuori, Math.abs(p.getBoundingClientRect().top - rg.top - 3)); }
      return { fuori: Math.round(fuori), mosso: Math.round(mosso), visti }; }""")
    ok(salto['visti'] > 3 and salto['fuori'] <= 2, 'H: il foglio si sposta (%d px) ma la pillola resta nella riga del gruppo (scarto massimo %d px, %d fotogrammi)' % (salto['mosso'], salto['fuori'], salto['visti']))
    sel = pg.evaluate("() => [...document.querySelectorAll('.qz-schede button')].map(b => b.getAttribute('aria-selected') + (b.classList.contains('attivo') ? '*' : '')).join(',')")
    ok(sel == 'false,true*', 'H: aria-selected e voce attiva coincidono (%s)' % sel)
    aspetta(pg, "() => !document.querySelector('.seg-pill')")
    pg.keyboard.press('Escape'); pg.evaluate("() => { localStorage.removeItem('imc-nota-modo'); document.querySelectorAll('dialog[open]').forEach(d => d.close()); vai('oggi'); }")

    # --- J. (allineamento 3) bolla della barra delle sezioni (Vetro, telefono): scivola con la View Transition del cambio di sezione ---
    pg.evaluate("() => vai('oggi')"); pg.wait_for_selector('.tabbar button.attivo')
    vetro = pg.evaluate("() => document.documentElement.dataset.vetro")
    r = pg.evaluate("""async () => {
      const b = [...document.querySelectorAll('.tabbar button')].find(x => x.textContent.trim() === 'Calendario'); b.click();
      let a = null;
      for (let i = 0; i < 30 && !a; i++) { await new Promise(r => requestAnimationFrame(r)); a = document.documentElement.getAnimations({ subtree: true }).find(x => x.effect && x.effect.pseudoElement === '::view-transition-group(tab-bolla)'); }
      if (!a) return { gruppo: false };
      await new Promise(r => requestAnimationFrame(r));   // i fotogrammi si riscrivono quando la transizione è pronta
      const kf = a.effect.getKeyframes(), props = [...new Set(kf.flatMap(k => Object.keys(k).filter(x => !['offset', 'computedOffset', 'easing', 'composite'].includes(x))))];
      a.pause(); a.currentTime = a.effect.getTiming().duration / 2; window.__p144 = a;   // a metà, per la foto
      return { gruppo: true, durata: a.effect.getTiming().duration, cambia: props.filter(p => new Set(kf.map(k => k[p])).size > 1),
        doppia: [...document.querySelectorAll('.tabbar .tab-bolla')].reduce((n, x) => n + x.getAnimations().length, 0) };
    }""")
    ok(vetro == 'si', 'J: la prova gira con Vetro attivo (%s)' % vetro)
    ok(r['gruppo'], 'J: Oggi → Calendario: la bolla ha il suo gruppo nella View Transition (%s)' % r)
    if r['gruppo']:
        ok(0 < r['durata'] <= 300, 'J: durata ≤ 300 ms (%s)' % r['durata'])
        ok(r['cambia'] == ['transform'], 'J: cambia solo transform: la larghezza diversa delle voci diventa scaleX (%s)' % r['cambia'])
        ok(r['doppia'] == 0, 'J: durante lo scivolo la bolla nuova non rifà anche la vecchia comparsa «pillola» (%d)' % r['doppia'])
        pg.screenshot(path='test/artifacts/p144-tabbar-scivolo-360.png')
        pg.evaluate("async () => { const a = window.__p144; a.play(); await a.finished.catch(() => 0); for (let i = 0; i < 3; i++) await new Promise(r => requestAnimationFrame(r)); }")
    aspetta(pg, "() => !document.documentElement.dataset.vt")
    fine = pg.evaluate("() => ({ n: document.querySelectorAll('.tabbar .tab-bolla').length, dentro: !!document.querySelector('.tabbar button.attivo .tab-bolla'), att: document.querySelector('.tabbar button.attivo').textContent.trim() })")
    ok(fine['n'] == 1 and fine['dentro'] and fine['att'] == 'Calendario', 'J: a fine scivolo una sola bolla, dentro Calendario (%s)' % fine)
    pg.screenshot(path='test/artifacts/p144-tabbar-360.png')

    # --- F. movimento spento: nessuno scivolo ---
    pg.evaluate("() => { document.documentElement.dataset.animazioni = 'no'; vai('cal', 'giorno', oggi()); }")
    pg.wait_for_selector('.cal-barra .segmenti button.attivo')
    r = pg.evaluate(SCIVOLA, ['.cal-barra .segmenti', 'Settimana'])
    ok(not r['pillola'] and r['nuova'] == 'Settimana', 'F: con Animazioni: Ridotte la voce cambia senza scivolo (%s)' % r)
    r = pg.evaluate("""async () => { [...document.querySelectorAll('.tabbar button')].find(x => x.textContent.trim() === 'Studio').click(); await new Promise(r => requestAnimationFrame(r));
      return { vt: document.documentElement.getAnimations({ subtree: true }).some(x => x.effect && x.effect.pseudoElement === '::view-transition-group(tab-bolla)'),
        dentro: !!document.querySelector('.tabbar button.attivo .tab-bolla'), att: document.querySelector('.tabbar button.attivo').textContent.trim() }; }""")
    ok(not r['vt'] and r['dentro'] and r['att'] == 'Studio', 'F: con Animazioni: Ridotte la bolla passa a Studio senza scivolo (%s)' % r)
    pg.evaluate("() => vai('cal', 'settimana', oggi())"); pg.wait_for_selector('.cal-barra .segmenti button.attivo')
    pg.evaluate("() => { document.documentElement.dataset.animazioni = 'si'; }")
    pg.emulate_media(reduced_motion='reduce')
    r = pg.evaluate(SCIVOLA, ['.cal-barra .segmenti', 'Giorno'])
    ok(not r['pillola'] and r['nuova'] == 'Giorno', 'F: con «riduci movimento» la voce cambia senza scivolo (%s)' % r)
    pg.evaluate(INTERRUTTORE, False)
    box = pg.locator('#p144 input').bounding_box()
    pg.mouse.move(box['x'] + 10, box['y'] + 10); pg.mouse.down()
    ok(abs(pg.evaluate(PALLINO)[0] - 1) < 0.01, 'F: con «riduci movimento» il pallino premuto non si allunga')
    pg.mouse.up()

    ok(not pagina_err, 'nessun errore in pagina (%s)' % pagina_err[:2])
    ctx.close(); b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
