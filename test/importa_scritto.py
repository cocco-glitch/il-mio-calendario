"""28/12/2026 (trovato da E: 300 record persi su 300): «Importato», «Ripristinato» e «Da Claude» uscivano prima che i dati fossero sul dispositivo; un backup oltre i 5 MB non sta nella copia d'emergenza, e chi chiudeva subito perdeva tutto.
- il messaggio esce solo a scrittura finita: chiudendo in quell'istante i record ci sono tutti; se la scrittura non riesce non si dice «Importato», lo dice l'avviso delle modifiche non salvate.
Tre strade: Unisci, Ripristina tutto, Prendi da Claude. Dati inventati. Uso: python3 test/importa_scritto.py"""
import os, sys
from playwright.sync_api import sync_playwright
from comune import chiudi_rete, servi
srv, BASE = servi(os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → ' + str(d)[:300]), flush=True)
    if not c: err.append(m)
# 300 appunti da 20 KB: 6 MB. La scrittura vera resta, con 1,5 s in più prima; o fallisce sempre
VIA = """async ([strada, guasto]) => { await caricaChunk('unione.js', () => typeof Riepilogo !== 'undefined'); await caricaChunk('backup.js', () => typeof Backup !== 'undefined');
  const recs = Array.from({ length: 300 }, (_, i) => ({ id: 'ap-' + i, type: 'appunto', updatedAt: Date.now() - 1000, titolo: 'Appunto ' + i, testo: 'parole '.repeat(2900) + i })), f = new File([JSON.stringify({ esportatoIl: '2026-12-20T10:00:00Z', records: recs })], 'b.json');
  const v = DB.salva; window.__scritti = 0; DB.salva = async function (l) { if (!l.some(r => /^ap-/.test(r.id))) return v.call(DB, l); await new Promise(k => setTimeout(k, 1500)); if (guasto) throw new DOMException('piena', 'QuotaExceededError'); const r = await v.call(DB, l); __scritti += l.length; return r; };
  window.__detto = null; new MutationObserver(l => l.forEach(m => m.addedNodes.forEach(n => { const t = n.textContent || ''; if (/^(Importato|Ripristinato|Da Claude): /.test(t)) __detto ??= [t.slice(0, 60), __scritti]; }))).observe(document.body, { childList: true, subtree: true });
  window.__fine = 0; void (strada === 'claude' ? Backup.prendi([f]) : Backup.importa([f])).finally(() => { __fine = 1; }); }"""
QUANTI = "() => new Promise(ok => { const q = Stato.tutti('appunto').filter(a => /^ap-/.test(a.id)).length; ok(q); })"
with sync_playwright() as p:
    b = p.chromium.launch()
    def app():
        c = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(c, forza=True); g = c.new_page(); g.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); g.goto(BASE + 'index.html'); g.wait_for_selector('.tabbar'); return g
    for strada, tasto in (('unisci', 'Unisci'), ('ripristina', 'Ripristina tutto'), ('claude', 'Unisci')):
        g = app(); g.evaluate(VIA, [strada, False]); g.locator('.dialogo button', has_text=tasto).click(); g.wait_for_function('() => window.__detto', timeout=30000); d = g.evaluate('() => __detto')
        ok(d[1] >= 300, '%s: il messaggio esce a scrittura finita (%s)' % (tasto if strada != 'claude' else 'Prendi da Claude', d)); g.reload(); g.wait_for_selector('.tabbar'); n = g.evaluate(QUANTI); ok(n == 300, '%s: chiusa in quell’istante, i 300 appunti ci sono' % strada, n); g.context.close()
        g = app(); g.evaluate(VIA, [strada, True]); g.locator('.dialogo button', has_text=tasto).click(); g.wait_for_function('() => __fine', timeout=30000); t = g.evaluate("() => [__detto, document.body.innerText.includes('non salvat')]"); ok(t == [None, True], '%s: scrittura non riuscita, non dice che è fatto e avvisa' % strada, t); g.context.close()
    # un elemento appena importato si modifica o si elimina mentre l'app sta ancora scrivendo: non è un guasto, il messaggio esce lo stesso
    for gesto in ("void Stato.atomico(() => Stato.salva({ ...Stato.prendi('ap-7'), titolo: 'Cambiato' }))", "void Stato.atomico(() => { Stato.elimina('ap-7'); })"):   # a blocco, come dal menu dell'appunto: solo così risulta in attesa mentre si scrive
        g = app(); g.evaluate(VIA, ['unisci', False]); g.locator('.dialogo button', has_text='Unisci').click(); g.wait_for_function("() => !!Stato.prendi('ap-7')"); g.evaluate("async () => { await new Promise(k => setTimeout(k, 1000)); %s; }" % gesto)
        g.wait_for_function('() => __fine', timeout=30000); d = g.evaluate('() => __detto'); g.reload(); g.wait_for_selector('.tabbar'); n = g.evaluate("() => [Stato.tutti('appunto').filter(a => /^ap-/.test(a.id)).length, Stato.prendi('ap-7')?.titolo || null]")
        ok(bool(d) and n in ([300, 'Cambiato'], [299, None]), 'elemento %s mentre si scrive: «Importato» esce, e la modifica resta' % ('eliminato' if 'elimina' in gesto else 'cambiato'), [d, n]); g.context.close()
    b.close()
srv.shutdown(); print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK'); sys.exit(1 if err else 0)
