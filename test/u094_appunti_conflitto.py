"""U-094 (09/12): reimportare da Drive un appunto modificato nell'app sovrascriveva le modifiche senza dirlo. Ora la versione
dell'app si salva prima come appunto a sé («… (modifiche nell'app, data)») e l'originale prende il testo di Drive; l'avviso lo
dice. Senza modifiche nell'app il reimport aggiorna e basta (invariato); lo stesso testo non fa nulla. Vale anche per gli
appunti importati prima di questa versione (senza impronta): conta la data dell'ultimo import."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

IMPORTA = """async (testo) => { window.__testo = testo; Drive.scaricaTesto = async () => __testo;
  const k = [0], n = await Appunti.importaDrive([{ id: 'drv-u094', name: 'Reni.md', mimeType: 'text/markdown' }], '', k); return [n, k[0]]; }"""
ORIG = "() => { const a = Appunti.tutti().find(x => x.fonte && x.fonte.id === 'drv-u094'); return a && [a.titolo, a.testo]; }"
COPIE = "() => Appunti.tutti().filter(x => x.titolo.includes('modifiche nell’app')).map(x => [x.titolo, x.testo, !!x.fonte])"

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 360, 'height': 800}); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    r = pg.evaluate(IMPORTA, '# Reni\n\nIl nefrone filtra.')
    ok(r == [1, 0] and pg.evaluate(ORIG) == ['Reni', 'Il nefrone filtra.'], 'primo import (%s)' % r)
    r = pg.evaluate(IMPORTA, '# Reni\n\nIl nefrone filtra il plasma.')
    ok(r == [1, 0] and pg.evaluate(ORIG)[1] == 'Il nefrone filtra il plasma.' and not pg.evaluate(COPIE), 'senza modifiche nell’app: aggiorna, nessuna copia (invariato) (%s)' % r)
    pg.evaluate("() => { const a = Appunti.tutti().find(x => x.fonte && x.fonte.id === 'drv-u094'); a.testo += '\\nMIA NOTA: ansa di Henle'; Stato.salva(a); }")
    r = pg.evaluate(IMPORTA, '# Reni\n\nIl nefrone filtra il plasma (versione Drive).')
    c = pg.evaluate(COPIE)
    ok(r == [1, 1], 'modificato nell’app e su Drive: 1 importato, 1 copia (%s)' % r)
    ok(len(c) == 1 and 'MIA NOTA: ansa di Henle' in c[0][1] and not c[0][2], 'la versione dell’app resta in un appunto a sé, senza legame con Drive (%s)' % c)
    ok(pg.evaluate(ORIG)[1] == 'Il nefrone filtra il plasma (versione Drive).', 'l’originale prende il testo di Drive')
    r = pg.evaluate(IMPORTA, '# Reni\n\nIl nefrone filtra il plasma (versione Drive).')
    ok(r == [0, 0] and len(pg.evaluate(COPIE)) == 1, 'stesso testo reimportato: niente, nessuna nuova copia (%s)' % r)
    # appunto importato con la versione di prima (senza impronta): conta la data dell'ultimo import
    pg.evaluate("""() => { const a = Appunti.tutti().find(x => x.fonte && x.fonte.id === 'drv-u094'); delete a.fonte.h; a.fonte.agg = ymd(piuGiorni(oggi(), -5));
      a.testo += '\\nMODIFICA VECCHIA'; Stato.salva(a); }""")
    r = pg.evaluate(IMPORTA, '# Reni\n\nTerzo testo da Drive.')
    ok(r == [1, 1] and any('MODIFICA VECCHIA' in x[1] for x in pg.evaluate(COPIE)), 'appunto senza impronta, modificato dopo l’import: copia salvata (%s)' % r)
    # avviso dell'interfaccia
    pg.evaluate("""() => { window.__avvisi = []; const v = window.avviso; window.avviso = (t, ...r) => { __avvisi.push(t); return v(t, ...r); };
      window.chiedi = async () => 'file'; window.serveGoogle = () => false; window.scegliFileDrive = async () => [{ id: 'drv-u094', name: 'Reni.md', mimeType: 'text/markdown' }];
      const a = Appunti.tutti().find(x => x.fonte && x.fonte.id === 'drv-u094'); a.testo += '\\nALTRA'; Stato.salva(a); __testo = '# Reni\\n\\nQuarto testo.'; }""")
    pg.evaluate("() => importaAppunti()")
    pg.wait_for_function("() => __avvisi.some(a => a.includes('importato'))")
    a = [x for x in pg.evaluate("__avvisi") if 'importato' in x][-1]
    ok('1 appunto importato o aggiornato' in a and 'salvato a parte' in a, 'l’avviso dice della copia salvata a parte (%s)' % a)
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()

print('U-094: %d controlli falliti' % len(err) if err else 'TUTTO OK U-094')
raise SystemExit(1 if err else 0)
