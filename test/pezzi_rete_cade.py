"""26/12/2026 (B): tre funzioni uscite da app.js (la copia prima di «Ripristina tutto», l'appunto del richiamo, la data di «Crea piano») con la rete che cade proprio sul loro pezzo.
Sempre: l'errore si dice, niente cambia a metà, il secondo tocco riesce. «Ripristina tutto» non copre mai niente senza la copia di prima, né in silenzio. Dai tasti, 360 px, dati inventati. Uso: python3 test/pezzi_rete_cade.py"""
import json, sys
from playwright.sync_api import sync_playwright
from comune import servi, attesa, chiudi_rete, ruolo_url
srv, BASE = servi(); err = []; giu = set(); chiesti = []
def ok(c, m, r=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' ' + str(r)[:300])); c or err.append(m)
AVVISI = "() => [...document.querySelectorAll('#avvisi .avviso')].map(x => x.textContent).join(' | ')"
VIA = "() => document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove())"
COPIE = "() => CopieLocali.elenco().then(l => l.filter(c => c.tipo === 'ripristino').length)"
NO = 'Backup non disponibile|Questa funzione non si è caricata'
with sync_playwright() as p:
    b = p.chromium.launch()
    def nuova(ruolo='ospite'):
        c = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome', reduced_motion='reduce'); chiudi_rete(c, forza=True); pg = c.new_page(); pg.on('pageerror', lambda e: giu or err.append('pageerror ' + str(e))); giu.clear()
        def r(x):
            n = x.request.url.split('?')[0].rsplit('/', 1)[-1]; chiesti.append(n); x.abort() if n in giu else x.fallback()
        pg.route('**/*.js*', r); pg.goto(ruolo_url(BASE + 'index.html', ruolo)); pg.wait_for_selector('.tabbar'); return pg
    detto = lambda pg, t: attesa(lambda: pg.wait_for_function("t => [...document.querySelectorAll('#avvisi .avviso')].some(x => new RegExp(t).test(x.textContent))", arg=t, timeout=6000))
    # 1. «Ripristina tutto», dal pulsante di un file di backup e da «Copie automatiche»
    for pezzo in ('backup.js', 'unione.js'):
        pg = nuova(); pg.evaluate("() => Stato.salva({ id: 'a1', type: 'appunto', titolo: 'Krebs', testo: 'ADESSO', updatedAt: 0 })")
        file = json.dumps({'app': 'il-mio-calendario', 'formato': 2, 'esportato': '2026-12-01T10:00:00Z', 'records': [{'id': 'a1', 'type': 'appunto', 'titolo': 'Krebs', 'testo': 'PRIMA', 'updatedAt': 5}]})
        giu.add(pezzo); pg.evaluate("() => { UI.altroSez = 'dati'; vai('altro'); }"); campo = pg.locator('input[type=file][accept*=json]').first
        dai = lambda: campo.set_input_files({'name': 'b.json', 'mimeType': 'application/json', 'buffer': file.encode()})
        chiesti.clear(); dai(); ok(detto(pg, NO) and pezzo in chiesti, 'importa, cade %s: si dice' % pezzo, pg.evaluate(AVVISI)); ok(pg.evaluate("() => Stato.prendi('a1').testo") == 'ADESSO' and not pg.get_by_role('button', name='Ripristina tutto').count(), 'e non cambia niente')
        pg.evaluate(VIA); pg.locator('.copie-btn').click(); ok(detto(pg, NO), '«Copie automatiche», cade %s: si dice' % pezzo, pg.evaluate(AVVISI))
        giu.clear(); pg.evaluate(VIA); dai(); pg.get_by_role('button', name='Ripristina tutto').click(timeout=10000); pg.wait_for_function("() => Stato.prendi('a1').testo === 'PRIMA'"); ok(pg.evaluate(COPIE) == 1, 'tornata la rete: ripristina, e la copia di prima c’è (%s)' % pezzo, pg.evaluate(COPIE)); pg.context.close()
    # 2. l'appunto del richiamo
    pg = nuova('owner'); pg.evaluate("""async () => { await caricaMotoreStudio(); Stato.salva({ id: 'sor-rete', type: 'sessioneora', updatedAt: 0, inizio: Date.now(), minuti: 15, obiettivo: 'ordinaria', voci: [
      { tipo: 'scheda', scelta: 'studio', titolo: 'Studio preparatorio', sotto: 'Leggi', min: 10, fatto: true, k: 'B2.2' }, { tipo: 'richiamo', scelta: 'richiamo', titolo: 'Richiamo finale', sotto: 'Tre idee', min: 5, metodo: 'richiamo' }] }, true);
      Timer.avvia({ titolo: 'Studia ora', durata: 15, sessioneOra: 'sor-rete' }); StudiaOraUI.sessione(); }""")
    apri = lambda: pg.get_by_role('button', name='Richiamo finale', exact=True).click(); giu.add('richiamo.js'); pg.evaluate(VIA); apri(); ok(detto(pg, 'Richiamo non disponibile'), 'richiamo, cade richiamo.js: si dice', pg.evaluate(AVVISI))
    giu.clear(); pg.get_by_role('button', name='Sessione in corso').first.click(); apri(); pg.get_by_role('textbox', name='Testo del richiamo finale', exact=True).fill('ATP e gradiente'); pg.get_by_role('button', name='Concludi richiamo', exact=True).click()
    ok(attesa(lambda: pg.wait_for_function("() => Stato.tutti('appunto').some(a => a.testo.startsWith('ATP e gradiente'))", timeout=8000)), 'tornata la rete: il richiamo diventa un appunto'); pg.context.close()
    # 3. la data di «Crea piano»
    pg = nuova('owner'); pg.wait_for_function("() => materieScelta().length > 0")   # arrivano dopo la barra: senza, il campo Materia è solo testo e la tendina non c'è
    pg.evaluate("() => localStorage.setItem('imc-profilo-bio', JSON.stringify({ cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 45 }))"); pg.evaluate("() => PianiAI.apri()"); f = pg.locator('dialog[open]').last; f.locator('.pai-materia').first.wait_for(state='attached')
    pg.evaluate("""() => { const d = [...document.querySelectorAll('dialog[open]')].pop(), m = d.querySelector('.pai-materia'), s = m.matches('select') ? m : m.querySelector('select'), o = [...s.options].find(x => x.value && x.value !== '__altra' && x.value !== '+'); s.value = o.value; s.dispatchEvent(new Event('change', { bubbles: true }));
      const q = d.querySelector('input[type=date]'); q.value = ymd(piuGiorni(new Date(), -3)); q.dispatchEvent(new Event('input', { bubbles: true })); q.dispatchEvent(new Event('change', { bubbles: true })); }""")
    crea = lambda: pg.evaluate("() => [...document.querySelectorAll('dialog[open] button')].filter(x => /^(✨ )?Crea( il piano)?$/.test(x.textContent.trim())).pop().click()")
    n = pg.evaluate("() => Studio.pkPiani().length"); giu.add('piano-programma.js'); pg.evaluate(VIA); chiesti.clear(); crea(); ok(attesa(lambda: pg.wait_for_function("() => [...document.querySelectorAll('dialog[open]')].some(x => /Piano non creato: /.test(x.innerText))", timeout=8000)) and 'piano-programma.js' in chiesti, 'Crea piano, cade piano-programma.js: si dice', [chiesti, pg.evaluate(AVVISI), pg.locator('dialog[open]').last.inner_text()[-300:]])
    giu.clear(); pg.evaluate(VIA); crea(); ok(detto(pg, 'La data dell’esame è già passata'), 'tornata la rete: la data passata si dice', pg.evaluate(AVVISI)); ok(pg.evaluate("() => Studio.pkPiani().length") == n, 'e nessun piano nasce'); pg.context.close()
    b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
