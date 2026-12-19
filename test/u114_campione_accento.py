"""U-114 (09/12): in Aspetto il campione blu #2f6bea non cambiava colore (all'avvio la migrazione lo riporta al
predefinito #0f6e78) e, con l'accento predefinito, nessun campione risultava attivo; il preset «Predefinito»
salvava il vecchio #6c8cff. Ora ogni campione cambia davvero l'accento e quello in uso è segnato.
19/12 (Fase 1 punto 6): i campioni stanno nel foglio «Colore accento», con il nome; i preset sono tolti."""
import os, re
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
err, js = [], []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
ACC = "() => getComputedStyle(document.documentElement).getPropertyValue('--accento').trim().toLowerCase()"
ATT = "() => [...document.querySelectorAll('.foglio [role=radio][aria-checked=true]')].map(b => b.textContent)"

def apri_colori(pg):
    """19/12 (Fase 1 punto 6): i campioni stanno nel foglio della riga «Colore accento», ognuno con il suo nome."""
    pg.evaluate("() => { UI.altroSez = 'aspetto'; vai('altro'); }")
    pg.get_by_role('button', name=re.compile('^Colore accento: ')).click(); pg.wait_for_selector('.foglio [role=radio]')

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={'width': 360, 'height': 800}).new_page()
    pg.on('pageerror', lambda e: js.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    apri_colori(pg)
    ok(pg.evaluate(ATT) == ['Petrolio'], 'con l\'accento predefinito il suo campione è attivo: %s' % pg.evaluate(ATT))
    nomi = pg.evaluate("ACCENTI.map(c => [c, NOMI_ACCENTO[c]])")
    fermi = []
    for c, nome in nomi:   # ogni campione cambia davvero l'accento, anche dopo il riavvio
        pg.get_by_role('radio', name=nome).click(); pg.wait_for_selector('.foglio-sfondo', state='detached')
        pg.reload(); pg.wait_for_selector('.tabbar')
        if pg.evaluate(ACC) != c: fermi.append('%s→%s' % (c, pg.evaluate(ACC)))
        apri_colori(pg)
        if pg.evaluate(ATT) != [nome]: fermi.append('%s non attivo (%s)' % (nome, pg.evaluate(ATT)))
    ok(not fermi, 'ogni campione resta come accento anche dopo il riavvio ed è segnato: %s' % fermi)
    ok(pg.evaluate("accentoInUso({ accento: '#2f6bea' })") == '#0f6e78', 'il vecchio blu #2f6bea vale il predefinito #0f6e78')
    ok(not js, 'nessun errore JS: %s' % js[:2])
    b.close()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
