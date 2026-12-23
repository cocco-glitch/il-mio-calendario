"""Audit 17/12 n. 8 (19/12): niente ridisegno della schermata nascosta sotto un visore.
Misura di partenza in Chromium (360 px, CPU 4x, 4.655 record): ogni risposta di un quiz passa da Stato.atomico, che avvisa gli
ascoltatori: 10 risposte = 10 ridisegni completi di Studio sotto il visore, 744 ms (~74 ms l'uno), invisibili. Le flashcard erano
già silenziose (0). Ora un salvataggio con un visore aperto segna la schermata «da ridisegnare» e la ridisegna una volta sola, alla
chiusura dell'ultimo visore.
- A: visore aperto, 5 salvataggi atomici = 0 ridisegni; alla chiusura 1 ridisegno e il dato nuovo è sulla schermata.
- B: visore aperto e chiuso senza salvataggi = 0 ridisegni (come prima).
- C: un visore che alla chiusura ridisegna già da sé non ne provoca un secondo.
- D: senza visore un salvataggio ridisegna subito (come prima).
- E: due visori uno sull'altro: chiuso quello sopra 0 ridisegni, chiuso l'ultimo 1.
- F: il fuoco torna sul pulsante che aveva aperto il visore anche dopo il ridisegno di chiusura."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

SPIA = """() => { if (window.__spia) return; window.__spia = 1; window.__n = 0; const d = window.disegna; window.disegna = function () { window.__n++; return d.apply(this, arguments); }; }"""
CONTA = "() => window.__n"
ZERO = "() => { window.__n = 0; }"
ATOMICI = """async (n) => { for (let i = 0; i < n; i++) await Stato.atomico(() => Stato.salva({ id: 'task-vis-' + i, type: 'task', updatedAt: 0, titolo: 'Compito sotto il visore ' + i, fatto: false }, true)); }"""
ATTESA = "() => new Promise(ok => requestAnimationFrame(() => setTimeout(ok, 50)))"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar'); pg.wait_for_function('() => (typeof Stato !== "undefined" && Stato.ver > 0)')
    pg.evaluate("() => { document.querySelectorAll('.foglio-sfondo, dialog').forEach(x => x.remove()); vai('task'); }")
    pg.evaluate(SPIA)

    # --- A ---
    pg.evaluate("() => { window.__v = visore('Prova A'); }"); pg.evaluate(ZERO)
    pg.evaluate(ATOMICI, 5); pg.evaluate(ATTESA)
    ok(pg.evaluate(CONTA) == 0, 'A: 5 salvataggi atomici con il visore aperto = 0 ridisegni (erano 5): %d' % pg.evaluate(CONTA))
    pg.evaluate("() => window.__v.chiudi()"); pg.evaluate(ATTESA)
    ok(pg.evaluate(CONTA) == 1, 'A: alla chiusura 1 ridisegno: %d' % pg.evaluate(CONTA))
    ok(pg.locator('main').get_by_text('Compito sotto il visore 4').count() >= 1, 'A: dopo la chiusura il dato nuovo è sulla schermata')

    # --- A2 (23/12): memoria piena, il nuovo tentativo trova sul disco la versione più nuova di un'altra scheda e la unisce: neanche questo ridisegna ---
    pg.evaluate("() => { window.__v = visore('Prova A2'); }"); pg.evaluate(ZERO)
    v = pg.evaluate("""async () => { const vera = DB.salva, ora = Date.now(); let pieno = true; DB.salva = l => pieno && l.some(r => r.id === 'z1') ? Promise.reject(new DOMException('piena', 'QuotaExceededError')) : vera(l);
      const a = { id: 'z1', type: 'appunto', updatedAt: 0, titolo: 'mia', testo: 'mia' }; void Stato.salva(a); await Stato.scritto(); await vera([{ ...Stato.rec.get('z1'), titolo: 'più nuova', testo: 'più nuova', updatedAt: ora + 5000 }]);
      pieno = false; const n = Stato.nonSalvati; await Stato.ritenta(); await Stato.scritto(); await new Promise(r => requestAnimationFrame(() => setTimeout(r, 50))); return [n, Stato.prendi('z1').titolo]; }""")
    ok(v == [1, 'più nuova'] and pg.evaluate(CONTA) == 0, 'A2: nuovo tentativo con unione a visore aperto = 0 ridisegni (%s, %s)' % (v, pg.evaluate(CONTA)))
    pg.evaluate("() => window.__v.chiudi()"); pg.evaluate(ATTESA); ok(pg.evaluate(CONTA) == 1, 'A2: alla chiusura 1 ridisegno: %d' % pg.evaluate(CONTA))

    # --- B ---
    pg.evaluate(ZERO); pg.evaluate("() => { visore('Prova B').chiudi(); }"); pg.evaluate(ATTESA)
    ok(pg.evaluate(CONTA) == 0, 'B: visore aperto e chiuso senza salvataggi = 0 ridisegni: %d' % pg.evaluate(CONTA))

    # --- C ---
    pg.evaluate("() => { window.__v = visore('Prova C', () => disegna()); }"); pg.evaluate(ZERO)
    pg.evaluate(ATOMICI, 2); pg.evaluate("() => window.__v.chiudi()"); pg.evaluate(ATTESA)
    ok(pg.evaluate(CONTA) == 1, 'C: il visore che ridisegna da sé alla chiusura non ne provoca un secondo: %d' % pg.evaluate(CONTA))

    # --- D ---
    pg.evaluate(ZERO); pg.evaluate(ATOMICI, 1); pg.evaluate(ATTESA)
    ok(pg.evaluate(CONTA) == 1, 'D: senza visore un salvataggio ridisegna subito: %d' % pg.evaluate(CONTA))

    # --- E ---
    pg.evaluate("() => { window.__v1 = visore('Sotto'); window.__v2 = visore('Sopra'); }"); pg.evaluate(ZERO)
    pg.evaluate(ATOMICI, 2); pg.evaluate("() => window.__v2.chiudi()"); pg.evaluate(ATTESA)
    ok(pg.evaluate(CONTA) == 0, 'E: chiuso il visore sopra, con l\'altro ancora aperto = 0 ridisegni: %d' % pg.evaluate(CONTA))
    pg.evaluate("() => window.__v1.chiudi()"); pg.evaluate(ATTESA)
    ok(pg.evaluate(CONTA) == 1, 'E: chiuso l\'ultimo visore = 1 ridisegno: %d' % pg.evaluate(CONTA))

    # --- F ---
    eti = pg.evaluate("""() => { const t = document.querySelector('.tabbar button'); t.focus(); window.__v = visore('Prova F'); return t.textContent.trim(); }""")
    pg.evaluate(ATOMICI, 1); pg.evaluate(ZERO); pg.evaluate("() => window.__v.chiudi()"); pg.evaluate(ATTESA)
    fuoco = pg.evaluate("() => document.activeElement && document.activeElement.closest('.tabbar') ? document.activeElement.textContent.trim() : String(document.activeElement && document.activeElement.tagName)")
    ok(pg.evaluate(CONTA) == 1 and fuoco == eti, 'F: dopo il ridisegno di chiusura il fuoco torna su «%s»: %s' % (eti, fuoco))

    ok(not pagina_err, 'nessun errore di pagina: %s' % pagina_err[:3])
    b.close()

print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
