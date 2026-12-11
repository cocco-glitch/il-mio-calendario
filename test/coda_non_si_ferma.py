"""Intervento 1 «coda quiz che non si ferma» (11/12/2026), parte coda. Uso dell'utente su iPad (65 domande di Biologia): la coda chiedeva
«Continua» a mano. Cause trovate nel codice:
1) Nessun Wake Lock: a schermo spento iPadOS sospende la pagina (timer fermi, richieste rotte).
2) Al ritorno nell'app il foglio aspettava il suo timer; e se il lavoro non era ancora scaduto, il giro finiva in «vuoto» senza ripresa.
3) La coda in sottofondo (foglio chiuso), riaperta prima della scadenza del limite, cancellava il suo timer e non lo rimetteva.
Servizi simulati: IA.chiedi = mockCervello (nessuna rete, https bloccato), navigator.wakeLock finto che registra le richieste,
document.hidden/visibilityState finti con l'evento visibilitychange."""
import os, time
from playwright.sync_api import sync_playwright
from comune import servi, attendi_async
from mock_cervello import MOCK_CERVELLO

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

INIT = MOCK_CERVELLO + r"""
window.SVEGLIA = { richieste: 0, rilasci: 0, attive: 0 };
Object.defineProperty(navigator, 'wakeLock', { configurable: true, value: { request: async (t) => { SVEGLIA.richieste++; SVEGLIA.attive++; let fatto = false;
  return { type: t, get released() { return fatto; }, addEventListener() {}, removeEventListener() {}, release: async () => { if (!fatto) { fatto = true; SVEGLIA.rilasci++; SVEGLIA.attive--; } } }; } } });
window.vista = (nascosta) => { Object.defineProperty(document, 'hidden', { value: nascosta, configurable: true });
  Object.defineProperty(document, 'visibilityState', { value: nascosta ? 'hidden' : 'visible', configurable: true }); document.dispatchEvent(new Event('visibilitychange')); };
"""
PREP = """async (opz) => {
  await caricaStrumentiQuiz(); await CodaQuiz.svuotaTutto(); const acc = CodaQuiz.accountAttuale();
  IA.impostaChiave('groq', 'gsk_' + 'x'.repeat(48));
  const buono = mockCervello({ modello: 'mock-ok' }); window.LIMITE = opz.limite || 0; window.LOTTI = 0;
  // il primo lotto trova il limite gratuito (ripresa tra opz.limite ms), poi tutto bene; i lotti durano 400 ms (Wake Lock visibile)
  IA.chiedi = async (m, fase, o) => { if (LIMITE && !/revisore/.test(m[0].content)) { const ms = LIMITE; LIMITE = 0;
      throw Object.assign(new Error('Limite gratuito raggiunto su tutti i modelli: riprova verso le 17:00.'), { transitorio: true, riprovaIl: Date.now() + ms }); }
    if (!/revisore/.test(m[0].content)) LOTTI++; await new Promise(r => setTimeout(r, 400)); return buono(m, { ...(o || {}), fase }); };
  const T = 'La membrana cellulare contiene un doppio strato di fosfolipidi con proteine di trasporto selettivo.\\n\\nIl trasporto attivo usa ATP per spostare ioni contro gradiente.';
  const l = await CodaQuizRunner.creaDaTesto(acc, T, { quantita: 4, materia: 'Biologia', argomento: 'membrana', step: '3.1', maxPerBatch: 2 });
  return l.id;
}"""
STATO = "async (id) => { const l = (await CodaQuiz.lista(CodaQuiz.accountAttuale())).find(x => x.id === id); return [l.stato, (l.risultati || []).length, l.prossimoTentativoIl ? l.prossimoTentativoIl - Date.now() : null]; }"

def aspetta(pg, id, secondi, fine=('completato',)):
    t0 = time.time()
    try: attendi_async(pg, "async ([id, f]) => f.includes((await CodaQuiz.lista(CodaQuiz.accountAttuale())).find(x => x.id === id).stato)", [id, list(fine)], int(secondi * 1000))
    except Exception: pass   # scaduto: l'esito lo dice il controllo che segue
    return pg.evaluate(STATO, id), time.time() - t0

def senza_sveglia(pg):
    try: pg.wait_for_function("() => SVEGLIA.attive === 0", timeout=5000)
    except Exception: pass
    return pg.evaluate("() => ({ ...SVEGLIA })")

def chiudi(pg):
    pg.keyboard.press('Escape'); pg.wait_for_selector('[data-coda-aperta]', state='detached')

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.add_init_script(INIT); ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')

    print('1) Wake Lock durante la generazione (foglio aperto)')
    id = pg.evaluate(PREP, {})
    pg.evaluate("() => CodaQuizUI.apri()"); pg.get_by_role('button', name='Continua').first.click()
    pg.wait_for_function("() => LOTTI >= 1", timeout=20000)
    w = pg.evaluate("() => ({ ...SVEGLIA })")
    ok(w['attive'] >= 1, 'schermo tenuto acceso mentre la coda genera (%s)' % w)
    s, _ = aspetta(pg, id, 40)
    w2 = senza_sveglia(pg)
    ok(s[0] == 'completato' and w2['attive'] == 0, 'coda finita: schermo rilasciato (%s, %s)' % (s, w2))
    chiudi(pg)

    print('2) Foglio aperto: ripresa appena si torna nell\'app')
    id = pg.evaluate(PREP, {'limite': 600000})   # limite gratuito: il foglio programma la ripresa tra 10 minuti
    pg.evaluate("() => CodaQuizUI.apri()"); pg.get_by_role('button', name='Continua').first.click()
    pg.wait_for_function("() => /Riprendo da solo|riprendo da solo/.test(document.querySelector('.foglio').innerText)", timeout=15000)
    s = pg.evaluate(STATO, id)
    ok(s[0] == 'in_coda' and s[2] and s[2] > 500000, 'limite: lavoro in coda con ripresa tra ~10 minuti (%s)' % s)
    w = pg.evaluate("() => ({ ...SVEGLIA })")
    ok(w['attive'] >= 1, 'in attesa del limite lo schermo resta acceso (la ripresa è automatica) %s' % w)
    # schermo spento a lungo: i timer di iPadOS sono fermi; al ritorno l'ora della ripresa è passata
    pg.evaluate("() => vista(true)")
    pg.evaluate("async (id) => { await CodaQuiz.riprendi(CodaQuiz.accountAttuale(), id, Date.now(), true); }", id)   # = l'ora della ripresa è passata
    pg.evaluate("() => vista(false)")
    s, dt = aspetta(pg, id, 12)
    ok(s[0] == 'completato', 'tornati nell\'app la coda riparte subito, senza toccare nulla (%s in %.1f s)' % (s, dt))
    chiudi(pg)

    print('3) Foglio aperto: un giro che trova il lavoro non ancora scaduto non ferma la coda')
    id = pg.evaluate(PREP, {'limite': 3000})
    pg.evaluate("() => CodaQuizUI.apri()"); pg.get_by_role('button', name='Continua').first.click()
    s, _ = aspetta(pg, id, 10, fine=('in_coda',))
    pg.evaluate("() => { vista(true); vista(false); }")   # ritorno nell'app prima della scadenza
    pg.get_by_role('button', name='Continua').first.click() if pg.get_by_role('button', name='Continua').count() else None   # anche un tocco in anticipo
    s, dt = aspetta(pg, id, 20)
    ok(s[0] == 'completato', 'la coda riparte da sola alla scadenza (%s in %.1f s)' % (s, dt))
    chiudi(pg)

    print('4) Coda in sottofondo (foglio chiuso): ritorno nell\'app prima della scadenza')
    id = pg.evaluate(PREP, {})
    pg.evaluate("""async (id) => { const acc = CodaQuiz.accountAttuale();
      await CodaQuizRunner.avanza(acc, undefined, { soloLavori: [id], chiama: async () => { throw Object.assign(new Error('Limite gratuito raggiunto'), { transitorio: true, riprovaIl: Date.now() + 3000 }); } }); }""", id)
    s = pg.evaluate(STATO, id)
    ok(s[0] == 'in_coda' and s[2] and s[2] > 1000, 'lavoro rimandato di 3 s (%s)' % s)
    pg.evaluate("() => { vista(true); vista(false); }")   # il ritorno chiama CreaQuiz.proseguiPiani
    s, dt = aspetta(pg, id, 25)
    ok(s[0] == 'completato', 'la coda in sottofondo riparte da sola alla scadenza (%s in %.1f s)' % (s, dt))
    w = senza_sveglia(pg)
    ok(w['attive'] == 0, 'finita la coda in sottofondo lo schermo è rilasciato (%s)' % w)
    pg.screenshot(path='test/artifacts/coda-non-si-ferma-360.png')
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
raise SystemExit(1 if err else 0)
