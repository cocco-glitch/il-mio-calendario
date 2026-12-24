"""B2, data d'esame spostata (approvata dall'utente il 20/12, «approvo tutto»). La settimana finale si decide alla creazione del
piano (Pianificatore.giorniFinaleDi: 30 % dei giorni all'esame, tra 2 e 7) e restava quella anche spostando la data in
«⚙ Ore e livello»: piano creato a 9 giorni (finale di 3), esame spostato a 30 giorni → la finale restava 3 invece di 7.
Ora, se la data cambia, la finale si ricalcola dalla data nuova; se non cambia resta quella salvata, compresa la finale di
3 giorni scelta come piano d'emergenza (rimedio «finale_breve»). 360 px, owner, 0 token, rete chiusa.
R-8.1 (SCOUT 8, 20/12): con la data nuova la testata diceva ancora «… entro <data vecchia>» (titolo fisso, ricalcola passava
p.titolo). Ora il titolo automatico segue la data; uno scritto a mano resta com'è."""
import os
from playwright.sync_api import sync_playwright
from comune import conferma_ricalcolo, ricalcolo_pronto, servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# piano AI senza wizard (stesso pianificatore), finestre tutti i giorni, finale salvata come alla creazione (o scelta a mano)
CREA = """async ([pid, giorni, finale, tit]) => { await caricaChunk('motore-piano.js', () => typeof MotorePiano !== 'undefined');
  Studio.pkPiani().forEach(p => Studio.nascondiPiano(p.id, true));
  const oggi = new Date(); oggi.setHours(0, 0, 0, 0); const data = ymd(piuGiorni(oggi, giorni));
  const v = { materiaCodice: 'C', archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: data, livelloPartenza: 'da_zero', livelloObiettivo: 1,
    giorniFinale: finale == null ? Pianificatore.giorniFinaleDi(ymd(oggi), data) : finale, maxOreGiorno: 3, livelloIntensita: 2,
    finestreSettimanali: [0, 1, 2, 3, 4, 5, 6].map(g => ({ giornoSettimana: g, oraInizio: '09:00', oraFine: '13:00' })) };
  const U = Array.from({ length: 4 }, (_, i) => ({ uid: pid + i, titolo: 'Cap ' + (i + 1), prereq: [], densita: 3, minutiBase: 90, concettiChiave: [] }));
  const r = await Pianificatore.creaPiano(v, { ...PianiAI.dipendenze({ usaAI: false, unita: U, pid, titolo: tit === 'auto' ? PianiAI.titolo('C', data) : tit || pid }), unita: U, adesso: '00:00' });
  r.piano.unita = U; r.piano.vincoliAI = v; PianiAI.salvaPiano(r.piano); return v.giorniFinale; }"""
APRI = """async id => { document.querySelectorAll('dialog, .visore, .foglio-sfondo').forEach(x => x.remove());
  await caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined'); AdattaPiano.modifica(Studio.pkPiani().find(p => p.id === id)); }"""
FINALE = "id => Studio.pkPiani().find(p => p.id === id).vincoliAI.giorniFinale"
FRA = "g => ymd(piuGiorni(new Date(), g))"

def ricalcola(pg, pid, giorni=None):
    pg.evaluate(APRI, pid)
    ricalcolo_pronto(pg); campo = pg.locator('.ric-piano input[type=date]').first
    if giorni is not None: campo.fill(pg.evaluate(FRA, giorni)); campo.dispatch_event('change')
    rev = pg.evaluate("id => Studio.pkPiani().find(p => p.id === id).rev || 0", pid)
    if pg.get_by_label('Tutti i piani attivi').count(): pg.get_by_label('Tutti i piani attivi').uncheck()   # qui conta la data di un piano solo
    conferma_ricalcolo(pg)
    pg.wait_for_function("([id, r]) => (Studio.pkPiani().find(p => p.id === id).rev || 0) > r", arg=[pid, rev], timeout=20000)
    return pg.evaluate(FINALE, pid)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => localStorage.setItem('imc-profilo-bio', JSON.stringify({ cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 45 }))")

    # 1. creato a 9 giorni (finale 3), esame spostato a 30 giorni → finale 7
    ok(pg.evaluate(CREA, ['b2-sposta', 9, None]) == 3, '1: piano a 9 giorni, finale di 3 giorni alla creazione')
    f = ricalcola(pg, 'b2-sposta', 30)
    ok(f == 7, '1: esame spostato da 9 a 30 giorni → finale di 7 giorni (%r)' % f)
    # 2. stessa data, solo un altro ricalcolo: la finale resta quella salvata
    ok(pg.evaluate(CREA, ['b2-ferma', 9, None]) == 3, '2: piano a 9 giorni, finale di 3')
    f = ricalcola(pg, 'b2-ferma')
    ok(f == 3, '2: data invariata → la finale resta 3 (%r)' % f)
    # 3. esame a 30 giorni con la finale d'emergenza di 3 giorni (rimedio «finale_breve» confermato): data invariata → resta 3
    ok(pg.evaluate(CREA, ['b2-emergenza', 30, 3]) == 3, '3: piano a 30 giorni con la finale d’emergenza di 3')
    f = ricalcola(pg, 'b2-emergenza')
    ok(f == 3, '3: emergenza confermata e data invariata → la finale resta 3 (%r)' % f)
    # 4. la data si accorcia: 30 → 9 giorni, finale da 7 a 3
    ok(pg.evaluate(CREA, ['b2-accorcia', 30, None]) == 7, '4: piano a 30 giorni, finale di 7')
    f = ricalcola(pg, 'b2-accorcia', 9)
    ok(f == 3, '4: esame anticipato da 30 a 9 giorni → finale di 3 (%r)' % f)
    # 5. R-8.1: titolo automatico «🧠 <materia> entro <data>» → dopo lo spostamento dice la data nuova, anche nella testata del piano
    TIT = "id => Studio.pkPiani().find(p => p.id === id).titolo"
    pg.evaluate(CREA, ['r81-auto', 9, None, 'auto'])
    t0 = pg.evaluate(TIT, 'r81-auto'); ricalcola(pg, 'r81-auto', 30)
    t1, atteso = pg.evaluate(TIT, 'r81-auto'), pg.evaluate("g => PianiAI.titolo('C', ymd(piuGiorni(new Date(), g)))", 30)
    ok(t0 != atteso and t1 == atteso, '5: titolo automatico segue la data nuova (%r → %r)' % (t0, t1))
    pg.evaluate("id => { document.querySelectorAll('dialog, .visore, .foglio-sfondo').forEach(x => x.remove()); apriPianoDi(id); }", 'r81-auto')
    VIS = "t => [...document.querySelectorAll('main *')].some(e => e.offsetParent && !e.children.length && e.textContent.includes(t))"
    pg.wait_for_function(VIS, arg='entro ' + atteso.split(' entro ')[1], timeout=10000)   # se la testata non la mostra, il test si ferma qui (rosso)
    vis = pg.evaluate(VIS, 'entro ' + atteso.split(' entro ')[1])
    pg.screenshot(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'artifacts', 'r81_titolo.png'))
    ok(vis, '5: la testata del piano aperto mostra «entro %s»' % atteso.split(' entro ')[1])
    # 6. titolo scritto a mano: resta com'è anche spostando la data
    pg.evaluate(CREA, ['r81-mano', 9, None, 'Il mio esame di giugno'])
    ricalcola(pg, 'r81-mano', 30)
    ok(pg.evaluate(TIT, 'r81-mano') == 'Il mio esame di giugno', '6: titolo scritto a mano invariato')
    ok(not pagina_err, 'nessun errore di pagina (%s)' % pagina_err[:2])
    b.close()
srv.shutdown()
if err: print('\n'.join('FAIL ' + e for e in err)); raise SystemExit(1)
print('TUTTO OK')
