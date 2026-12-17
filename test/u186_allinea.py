"""Allineamento di U-186 (08/12, confermato dall'utente): due strumenti vecchi non sapevano del limite serale scelto.
1. Notifica «🌙 Ripasso prima di dormire» (src/06-notifiche.ts): restava alle 21:30 anche con sessioni del piano fino alle 23:30.
   Ora arriva dopo l'ultima sessione del giorno (mai prima dell'ora scelta per il ripasso serale), ma mai dentro il silenzio:
   se lo studio finisce oltre l'inizio del silenzio (predef. 23:00) arriva un minuto prima (22:59), non alle 7:30 del giorno dopo.
2. Avviso del «Ricalcola» critico (src/su-richiesta/07-adattapiano.ts): elencava i rimedi come testo senza poterli applicare.
   Ora ha il pulsante «⚙ Ore e livello», che apre il foglio dove si applicano; non quando l'avviso nasce da quel foglio stesso.
Controlli (360 px, owner, 0 token, rete chiusa):
A) piano 19:00–23:30 con limite 23:30: nei giorni con studio oltre le 23:00 il ripasso serale è alle 22:59;
B) piano 19:00–22:30 con limite 22:30: il ripasso serale è alla fine dell'ultima sessione (tra 21:30 e 22:30);
C) piano 15:00–19:00: il ripasso serale resta alle 21:30 (controllo: niente cambia per chi studia di giorno);
D) «Ricalcola da oggi» critico → scala dei gradini con «Cambia ore e livello» → apre il foglio; dal foglio stesso, critico → la scala
   sopra il foglio (156 A, 17/12: prima solo l'avviso con i rimedi), senza «Cambia ore e livello»; scelto il gradino si chiudono entrambi."""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# crea e salva un piano AI senza wizard (stesso pianificatore), finestre tutti i giorni
CREA = """async ([pid, da, a, lim, ore, capitoli, giorni]) => {
  const oggi = new Date(); oggi.setHours(0, 0, 0, 0);
  const v = { materiaCodice: 'C', archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: ymd(piuGiorni(oggi, giorni)), livelloPartenza: 'da_zero',
    livelloObiettivo: 1, giorniFinale: 0, maxOreGiorno: ore, livelloIntensita: 3, ...(lim ? { limiteSera: lim } : {}),
    finestreSettimanali: [0, 1, 2, 3, 4, 5, 6].map(g => ({ giornoSettimana: g, oraInizio: da, oraFine: a })) };
  const U = Array.from({ length: capitoli }, (_, i) => ({ uid: pid + i, titolo: 'Cap ' + (i + 1), prereq: [], densita: 3, minutiBase: 240, concettiChiave: [] }));
  const r = await Pianificatore.creaPiano(v, { ...PianiAI.dipendenze({ usaAI: false, unita: U, pid, titolo: pid }), unita: U, adesso: '00:00' });
  if (!r.piano) return { errore: r.fatt && r.fatt.stato };
  r.piano.unita = U; r.piano.vincoliAI = v; PianiAI.salvaPiano(r.piano); return { ok: true }; }"""

# per ogni giorno dei prossimi 3 con sessioni del piano: fine dell'ultima sessione e ora della notifica serale (minuti dalla mezzanotte)
SERA = """(pid) => { const p = Studio.pkPiani().find(x => x.id === pid), fine = {}, out = [];
  for (const g of p.giorni) for (const v of g.voci) if (v.ora && v.min) { const d = Studio.dataVoce(v, g, p.id), f = +v.ora.slice(0, 2) * 60 + +v.ora.slice(3, 5) + v.min; fine[d] = Math.max(fine[d] || 0, f); }
  for (const n of Notifiche.calcola()) if (n.chiave.startsWith('sera:')) { const d = n.chiave.slice(5), t = new Date(n.at);
    if (fine[d] !== undefined && ymd(t) === d) out.push([d, fine[d], t.getHours() * 60 + t.getMinutes()]); else if (fine[d] !== undefined) out.push([d, fine[d], 'giorno ' + ymd(t)]); }
  return out; }"""

PULISCI = "() => { Studio.pkPiani().forEach(p => Studio.nascondiPiano(p.id, true)); document.querySelectorAll('dialog, .foglio-sfondo').forEach(x => x.remove()); document.querySelectorAll('.avviso').forEach(x => x.remove()); }"
hm = lambda m: '%02d:%02d' % (m // 60, m % 60) if isinstance(m, int) else m

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    # alle 00:05 i prossimi 3 giorni contano interi (la notifica di oggi alle 21:30 è ancora nel futuro)
    pg.clock.install(time='2026-12-09T00:05:00+01:00')
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    try: pg.wait_for_function("() => Studio.pkPiani().length > 0", timeout=10000)
    except Exception: pass
    pg.evaluate("() => Stato.tutti('evento').forEach(e => { e.deleted = true; Stato.salva(e); })")
    pg.evaluate("() => localStorage.setItem('imc-profilo-bio', JSON.stringify({ cronotipo: 'serotino', oreSonnoMedie: '7-9', bloccoMin: 45 }))")

    for caso, pid, da, a, lim, attesa in (('A', 'ai-sera-a', '19:00', '23:30', '23:30', 'clamp'), ('B', 'ai-sera-b', '19:00', '22:30', '22:30', 'fine'),
                                          ('C', 'ai-sera-c', '15:00', '19:00', None, 'fisso')):
        pg.evaluate(PULISCI)
        r = pg.evaluate(CREA, [pid, da, a, lim, 4, 12, 20])
        ok(r.get('ok'), '%s: piano %s–%s creato (%s)' % (caso, da, a, r))
        if not r.get('ok'): continue
        s = pg.evaluate(SERA, pid)
        ok(len(s) >= 2, '%s: ripasso serale nei giorni con sessioni (%d giorni)' % (caso, len(s)))
        sbagli = []
        for d, fine, at in s:
            atteso = 21 * 60 + 30 if fine <= 21 * 60 + 30 else min(fine, 22 * 60 + 59)
            if at != atteso: sbagli.append('%s fine %s notifica %s attesa %s' % (d, hm(fine), hm(at), hm(atteso)))
        ok(not sbagli, '%s: notifica = max(21:30, fine dell\'ultima sessione), mai oltre le 22:59 (%s)' % (caso, sbagli[:2] or [(d, hm(f), hm(t)) for d, f, t in s[:3]]))
        if attesa == 'clamp': ok(any(f > 23 * 60 for _, f, _ in s), 'A: c\'è almeno un giorno con studio oltre le 23:00 (il caso del silenzio è provato)')
        if attesa == 'fine': ok(any(21 * 60 + 30 < f <= 22 * 60 + 59 for _, f, _ in s), 'B: c\'è almeno un giorno che finisce fra 21:30 e 22:59 (notifica alla fine)')
        if attesa == 'fisso': ok(all(t == 21 * 60 + 30 for _, _, t in s), 'C: chi studia di giorno riceve il ripasso alle 21:30 come prima')

    # D) ricalcolo critico: 156, la scala dei gradini in un foglio, con «Cambia ore e livello» (prima l'avviso con «⚙ Ore e livello»)
    pg.evaluate(PULISCI)
    r = pg.evaluate(CREA, ['ai-crit', '15:00', '19:00', None, 4, 6, 20])
    ok(r.get('ok'), 'D: piano creato (%s)' % r)
    if r.get('ok'):
        # da oggi regge solo con 4 h: con 0,5 h al giorno il ricalcolo è critico
        pg.evaluate("""async () => { await caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined');
          const p = Studio.pkPiani().find(x => x.id === 'ai-crit'); p.vincoliAI = { ...p.vincoliAI, maxOreGiorno: 0.5 }; void AdattaPiano.ricalcola(p); }""")
        pg.wait_for_selector('.foglio .pai-scala', timeout=10000)
        ok(pg.locator('.foglio .pai-gradino').count() == 7, 'D: «Ricalcola da oggi» critico mostra la scala dei gradini (%d)' % pg.locator('.foglio .pai-gradino').count())
        bt = pg.locator('.foglio button', has_text='Cambia ore e livello')
        ok(bt.count() == 1, 'D: il foglio della scala ha «Cambia ore e livello»')
        if bt.count():
            if '--foto' in sys.argv:
                pg.wait_for_function("() => [...document.querySelectorAll('.avviso')].every(x => getComputedStyle(x).opacity === '1')")
                pg.screenshot(path=os.environ.get('FOTO', 'u186-allinea.png'))
            bt.click()
            pg.wait_for_selector('.foglio:has-text("Ore max/giorno")', timeout=5000)
            ok(pg.locator('.foglio').count() == 1, 'D: il pulsante apre «⚙ Ore e livello» del piano')
            # 156 A: dal foglio stesso, ore a 0,5 e «Ricalcola» → la scala sopra il foglio (prima: solo l'avviso con i rimedi)
            pg.locator('.foglio input[aria-label="Ore massime al giorno"]').fill('0.5')
            pg.locator('.foglio-testa button.forte', has_text='Ricalcola').click()
            pg.wait_for_selector('.foglio .pai-scala', timeout=10000)
            ok(pg.locator('.foglio').count() == 2 and pg.locator('.foglio .pai-gradino').count() == 7,
               'D: da «⚙ Ore e livello» il piano che non ci sta mostra la scala sopra il foglio (%d fogli)' % pg.locator('.foglio').count())
            ok(pg.locator('.foglio button', has_text='Cambia ore e livello').count() == 0, 'D: lì niente «Cambia ore e livello» (il foglio è sotto)')
            cons = pg.locator('.foglio .pai-gradino.consigliato'); g = int(cons.locator('.pai-g-num').inner_text()) if cons.count() else 0
            if cons.count(): cons.click()
            pg.wait_for_function("() => !document.querySelector('.foglio')", timeout=20000)
            pv = pg.evaluate("() => { const p = Studio.pkPiani().find(x => x.id === 'ai-crit'); return { ore: p.vincoliAI.maxOreGiorno, g: p.vincoliAI.gradino, pg: p.gradino && p.gradino.g }; }")
            ok(pv['ore'] == 0.5 and pv['g'] == g and pv['pg'] == g, 'D: scelto G%s il piano tiene 0,5 h e il gradino, e i due fogli si chiudono (%s)' % (g, pv))
            largo = pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth")
            ok(largo, 'D: niente scorrimento orizzontale a 360 px')
    ok(not pagina_err, 'nessun errore in pagina (%s)' % pagina_err[:2])
    b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
