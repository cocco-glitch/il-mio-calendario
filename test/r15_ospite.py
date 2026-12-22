"""R15 (K-12): gruppo di prove come UTENTE QUALUNQUE. Fino alla v0.83.0 su 127.0.0.1/localhost l'app senza account si credeva
del proprietario (Drive.eProprietario, src/06-drive.ts) e ogni E2E girava in un ramo che in produzione nessuno vede. Dal 07/12
(K-12 con le fixture, approvato dall'utente) il default è rovesciato: senza flag si è ospiti ovunque, il proprietario locale
va chiesto con ?ruolo=owner (fixture ruolo_url in test/comune.py). Qui:
A) 127.0.0.1?ruolo=ospite → ospite: niente programma del sito (U-065), «Inizia in 3 passi», profilo «superiori», materie solo sue.
B) 127.0.0.1 senza flag → ospite (default); 127.0.0.1?ruolo=owner → proprietario locale (controllo: la sola differenza è il flag).
C) prova.localhost (contesto sicuro come https, «host di produzione» di G2B-15) → ospite anche con ?ruolo=owner: il flag
   non dà mai il ruolo di proprietario, e fuori da 127.0.0.1/localhost non conta proprio.
0 rete esterna: la rete è sempre chiusa (chiudi_rete forzato), e il blocco stesso è provato."""
import sys, json
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
PORTA = srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

MATERIE = """() => new Promise(async fine => { await CreaQuiz.leggero(); requestAnimationFrame(() => setTimeout(() => {
  const c = document.querySelector('.campo-materia-nuova');   // il campo «materia» di campoMateria (07-extra.ts): select + testo
  fine(c ? Array.from(c.parentElement.querySelectorAll('select option'), o => o.textContent) : null); }, 0)); })"""

def apri(b, url):
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    bloccati = chiudi_rete(ctx, forza=True)   # questo gruppo non deve mai uscire su Internet
    pg = ctx.new_page(); pg.studio = []; pg.errori = []; pg.bloccati = bloccati
    pg.on('request', lambda r: '/studio/' in r.url and pg.studio.append(r.url.split('/studio/')[1]))
    pg.on('pageerror', lambda e: pg.errori.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar')
    return pg

with sync_playwright() as p:
    b = p.chromium.launch()

    # B0) default rovesciato (K-12): 127.0.0.1 senza flag = utente qualunque
    p0 = apri(b, BASE + 'index.html')
    ok(p0.evaluate("[Drive.eProprietario(), Dominio.ruolo()]") == [False, 'ospite'], 'B0: 127.0.0.1 senza flag → ospite (K-12: il proprietario locale va chiesto)')
    p0.context.close()

    # B) controllo: 127.0.0.1?ruolo=owner = proprietario locale, programma del sito caricato
    pb = apri(b, ruolo_url(BASE + 'index.html', 'owner'))
    pb.wait_for_function("() => Studio.pkStep().length >= 3", timeout=20000)
    ok(pb.evaluate("[Drive.eProprietario(), Dominio.ruolo()]") == [True, 'owner'], 'B: 127.0.0.1?ruolo=owner → proprietario locale (il ramo degli altri E2E con la fixture)')
    mat_b = pb.evaluate(MATERIE)
    ok(mat_b is not None and {'Chimica', 'Biologia', 'Fisica'} <= set(mat_b), 'B: «Crea quiz» propone Chimica, Biologia, Fisica (%s)' % mat_b)
    pb.context.close()

    # A) 127.0.0.1?ruolo=ospite = utente qualunque
    pa = apri(b, ruolo_url(BASE + 'index.html', 'ospite'))
    ok(pa.evaluate("[Drive.eProprietario(), Dominio.ruolo(), Dominio.profilo().modalita]") == [False, 'ospite', 'superiori_maturita'], 'A: ?ruolo=ospite → ospite, profilo «superiori» (%s)' % pa.evaluate("[Drive.eProprietario(), Dominio.ruolo(), Dominio.profilo().modalita]"))
    pa.wait_for_selector('section[aria-label="Inizia in 3 passi"]')
    pa.evaluate("Stato.scritto()")
    ok(pa.evaluate("Stato.tutti('pacchetto').length") == 0 and pa.evaluate("Studio.pkStep().length") == 0, 'A: nessun pacchetto del sito tra i dati (U-065)')
    ok(not [u for u in pa.studio if u.startswith(('indice', 'step-', 'piano'))], 'A: nessuna richiesta al programma del sito (%s)' % pa.studio[:3])
    ok(pa.locator('section[aria-label="Inizia in 3 passi"]').count() == 1, 'A: la prima schermata è «Inizia in 3 passi», come per un profilo nuovo vero')
    pa.evaluate("UI.altroSez = 'studio'; vai('altro'); 0"); pa.wait_for_selector('text=Profilo e materie')
    t = pa.inner_text('main')
    ok('Account personale' in t and 'proprietario' not in t, 'A: Altro › Studio dice «Account personale», non «proprietario»')   # redesign 15/12: senza emoji
    pa.evaluate("vai('oggi'); 0")
    mat_a = pa.evaluate(MATERIE)
    ok(mat_a == [], 'A: «Crea quiz» non propone materie: solo il campo per scrivere la propria (%s)' % mat_a)
    pa.keyboard.press('Escape')
    pa.reload(); pa.wait_for_selector('.tabbar')
    ok(pa.evaluate("[Drive.eProprietario(), Stato.tutti('pacchetto').length]") == [False, 0], 'A: dopo la ricarica resta ospite e senza pacchetti')
    ok(not pa.errori, 'A: nessun errore di pagina (%s)' % pa.errori[:2])
    esito = pa.evaluate("fetch('https://www.googleapis.com/drive/v3/r15').then(() => 'passata', () => 'bloccata')")   # host ammesso dalla CSP: arriva alla rete
    ok(esito == 'bloccata' and 'https://www.googleapis.com/drive/v3/r15' in pa.bloccati, 'U-121: la rete chiusa blocca un host esterno e lo annota (%s, %s)' % (esito, pa.bloccati))
    pa.context.close()

    # C) host «di produzione»: *.localhost è contesto sicuro come https (navigator.locks c'è, U-203); il flag owner non vale
    pc = apri(b, 'http://prova.localhost:%d/index.html?ruolo=owner' % PORTA)
    ok(pc.evaluate("[isSecureContext, 'locks' in navigator, location.hostname]") == [True, True, 'prova.localhost'], 'C: prova.localhost è un contesto sicuro con navigator.locks')
    ok(pc.evaluate("[Drive.eProprietario(), Dominio.ruolo()]") == [False, 'ospite'], 'C: fuori da 127.0.0.1/localhost nessun flag dà il proprietario')
    pc.wait_for_selector('section[aria-label="Inizia in 3 passi"]')
    ok(pc.evaluate("Stato.tutti('pacchetto').length") == 0 and not [u for u in pc.studio if u.startswith(('indice', 'step-'))], 'C: nessun programma del sito')
    ok(not pc.errori, 'C: nessun errore di pagina (%s)' % pc.errori[:2])
    pc.context.close()
    b.close()
srv.shutdown()
print('\nTUTTO OK r15_ospite: ruolo di prova esplicito, utente qualunque su 127.0.0.1 e su host di produzione' if not err else '\n%d FALLITI: %s' % (len(err), err))
sys.exit(1 if err else 0)

# Mutazioni provate il 06/12/2026 (ognuna ROSSA, poi ripristinata):
#  06-drive.ts    flag ?ruolo=ospite ignorato                     → «A: ospite, profilo superiori»
#  06-drive.ts    default di prima (proprietario senza flag)       → «B0: 127.0.0.1 senza flag → ospite» (07/12, K-12)
#  06-drive.ts    proprietario senza account su ogni host         → «C: fuori da 127.0.0.1/localhost nessun flag dà il proprietario»
#  07-studio.ts   caricaDalSito senza il controllo del ruolo      → A non arriva a «Inizia in 3 passi» (attesa scaduta)
#  07-creaquiz.ts materie del proprietario a tutti               → «A: Crea quiz non propone materie»
#  comune.py      chiudi_rete che lascia passare tutto           → «U-121: la rete chiusa blocca un host esterno»
