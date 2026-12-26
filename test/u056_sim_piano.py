"""U-056 allineamento 1 (08/12): nel Piano il tocco su una simulazione, una verifica o una revisione (voci speciali) non faceva
niente: `menu?.click()` con `menu` nullo per le speciali (src/07-studio.ts, vistaPiano) e tocco prolungato vuoto
(`MenuLungo.voce` restituisce [] per le speciali). In Oggi la stessa voce si avvia al tocco («▶ tocca per iniziare»).
Ora il Piano usa lo stesso criterio di Oggi (un solo predicato) e lo stesso avvio (`ComponiQuiz.daVoce`).
A) Piano, 360 px, proprietario, rete chiusa, orologio 22/11 (giorno della Simulazione 3 nel piano del sito):
   la riga dice «▶ tocca per iniziare», il tocco apre il foglio della simulazione, il tocco prolungato apre le azioni d'esame.
B) Ogni voce avviabile del piano (SIM, VERIFICA, REV-, ~FIN~; dal 26/12 anche il quiz cumulativo) ha «tocca per iniziare»; le altre speciali no.
C) Controllo: nel Calendario › Agenda (dove la riga di studio vive dal 19/12, Oggi a 3 elementi) la stessa voce apre lo stesso foglio."""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

FOGLIO = '.foglio >> text=Inizia la simulazione'
VOCI_LUNGO = "() => [...document.querySelectorAll('.lungo-menu .lungo-t')].map(b => b.textContent.trim())"
# oracolo indipendente dal codice: le voci che Oggi avvia al tocco (src/07-studio.ts, rigaStudio)
AVVIABILI = r"""() => { const p = Studio.pkPiani().find(x => x.id === UI.studioPiano) || Studio.pkPiano(); const out = [];
  for (const g of p.giorni) for (const v of g.voci) if (v.speciale && (/^(SIM|VERIFICA|REV-)/.test(v.k) || /~FIN~/.test(v.k))) out.push(v.t);
  return out; }"""

def chiudi(pg):
    pg.keyboard.press('Escape')
    pg.wait_for_function("() => !document.querySelector('.foglio:not(.esce)') && !document.querySelector('.lungo-sfondo:not(.esce)')", timeout=3000)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); errori = []
    pg.on('pageerror', lambda e: errori.append(str(e)))
    pg.clock.install(time='2026-11-22T09:00:00+01:00')
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.wait_for_function("() => Studio.pkStep().length >= 3 && Studio.pkPiani().length >= 1", timeout=20000)

    # A) Piano
    pg.evaluate("vaiStudio('piano')"); pg.wait_for_selector('#piano-oggi')
    riga = pg.locator('#piano-oggi .voce-lista.task', has_text='Simulazione 3')
    ok(riga.count() == 1, 'A: oggi nel Piano c\'è «Simulazione 3» (%d)' % riga.count())
    corpo = riga.first.locator('.voce-corpo')
    ok('tocca per iniziare' in corpo.inner_text(), 'A: la riga dice «▶ tocca per iniziare», come in Oggi (%s)' % corpo.inner_text().replace('\n', ' | ')[-80:])
    corpo.click()
    try: pg.wait_for_selector(FOGLIO, timeout=5000); aperto = True
    except Exception: aperto = False
    ok(aperto, 'A: il tocco sulla simulazione apre il foglio «Inizia la simulazione» (prima: niente)')
    if aperto: chiudi(pg)
    corpo.click(button='right')
    try: pg.wait_for_selector('.lungo-menu', timeout=3000); vl = pg.evaluate(VOCI_LUNGO); chiudi(pg)
    except Exception: vl = []
    pg.wait_for_function('() => typeof lungoAppena === "undefined" || performance.now() - lungoAppena > 520')   # lungo() ignora i clic nei 500 ms dopo l'apertura
    ok('Simulazione d\'esame' in vl and len(vl) <= 6, 'A: il tocco prolungato apre le azioni d\'esame, come in Oggi (%s)' % vl)

    # B) tutte le voci avviabili, e solo quelle, dicono «tocca per iniziare»
    attese = pg.evaluate(AVVIABILI)
    viste = pg.evaluate("() => [...document.querySelectorAll('main .agenda .voce-lista.task')].filter(r => r.textContent.includes('tocca per iniziare')).map(r => r.querySelector('.voce-titolo').textContent.trim())")
    ok(len(attese) >= 2 and sorted(viste) == sorted(attese), 'B: «tocca per iniziare» su tutte e sole le %d voci avviabili (viste %d: %s)' % (len(attese), len(viste), viste[:4]))
    esame = pg.locator('main .agenda .voce-lista.task', has_text='🎓')
    ok(esame.count() == 0 or 'tocca per iniziare' not in esame.first.inner_text(), 'B: l\'esame (non avviabile) non dice «tocca per iniziare»')

    # D) piano del Pianificatore (src/07-pianificatore.ts:539): voci ~FIN~ della settimana finale. si avviano tutte (📚 dal 26/12: test/simula_piano.py)
    FIN = [('📝 Simulazione d\'esame (D−6)', True), ('🔍 Revisione degli errori della simulazione', True), ('📚 Settimana finale: quiz cumulativo + ripassi', True)]
    ok(pg.evaluate("""(voci) => Studio.importa({ formato: 'pacchetto-studio', tipo: 'piano', id: 'pt-fin', titolo: 'Piano prova FIN', aggiornato: new Date().toISOString(),
        giorniTeoria: 1, proprio: true, giorni: [{ data: '2026-11-22', n: 1, voci: voci.map((t, i) => ({ k: 'CHI~pt~FIN~2026112' + i, t, speciale: true })) }] }, false, true)""",
        [t for t, _ in FIN]) is not False, 'D: piano di prova con 3 voci ~FIN~ importato')
    pg.evaluate("vaiStudio('piano', { piano: 'pt-fin' })"); pg.wait_for_function("() => UI.studioPiano === 'pt-fin' && !!document.getElementById('piano-oggi')")
    for t, avv in FIN:
        r = pg.locator('#piano-oggi .voce-lista.task', has_text=t[2:])
        ok(r.count() == 1 and ('tocca per iniziare' in r.first.inner_text()) == avv, 'D: «%s» %s «tocca per iniziare»' % (t[:24], 'dice' if avv else 'non dice'))
    pg.locator('#piano-oggi .voce-lista.task', has_text='Simulazione d\'esame (D−6)').locator('.voce-corpo').click()
    try: pg.wait_for_selector(FOGLIO, timeout=5000); f = True
    except Exception: f = False
    ok(f, 'D: il tocco su «📝 Simulazione d\'esame» apre il foglio della simulazione')
    if f: chiudi(pg)

    # C) controllo: la riga di studio di oggi nel Calendario › Agenda (Oggi dal 19/12 ha solo le tessere, «Adesso» e l'Agenda di oggi)
    pg.evaluate("vai('cal', 'agenda', oggi())"); pg.wait_for_selector('.agenda-giorno.oggi')
    v = pg.locator('.agenda-giorno.oggi .voce-lista', has_text='Simulazione 3').filter(has_text='tocca per iniziare')
    ok(v.count() >= 1, 'C: nel Calendario › Agenda, oggi «Simulazione 3 · tocca per iniziare»')
    if v.count():
        v.first.click()
        try: pg.wait_for_selector(FOGLIO, timeout=5000); c = True
        except Exception: c = False
        ok(c, 'C: nel Calendario il tocco apre lo stesso foglio')

    ok(pg.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'niente scorrimento orizzontale a 360 px')
    ok(not errori, 'nessun errore di pagina (%s)' % errori[:2])
    ctx.close(); b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
