"""U-064: la notifica serale «Ripasso prima di dormire» invita a «chiudere la giornata nell'app»
solo se il riquadro «Chiusura» di Oggi è acceso. Di base è spento (widgetNascosti contiene 'chiusura'):
l'invito rimandava a un pulsante che l'utente non vede.
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# piano AI con studio ogni giorno 15–19 (stesso schema di u186_allinea)
CREA = """async (pid) => { await caricaChunk('motore-piano.js', () => typeof MotorePiano !== 'undefined');
  const oggi = new Date(); oggi.setHours(0, 0, 0, 0);
  const v = { materiaCodice: 'C', archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: ymd(piuGiorni(oggi, 20)), livelloPartenza: 'da_zero',
    livelloObiettivo: 1, giorniFinale: 0, maxOreGiorno: 4, livelloIntensita: 3,
    finestreSettimanali: [0, 1, 2, 3, 4, 5, 6].map(g => ({ giornoSettimana: g, oraInizio: '15:00', oraFine: '19:00' })) };
  const U = Array.from({ length: 12 }, (_, i) => ({ uid: pid + i, titolo: 'Cap ' + (i + 1), prereq: [], densita: 3, minutiBase: 240, concettiChiave: [] }));
  const r = await Pianificatore.creaPiano(v, { ...PianiAI.dipendenze({ usaAI: false, unita: U, pid, titolo: pid }), unita: U, adesso: '00:00' });
  if (!r.piano) return { errore: r.fatt && r.fatt.stato };
  r.piano.unita = U; r.piano.vincoliAI = v; PianiAI.salvaPiano(r.piano); return { ok: true }; }"""

SERA = "() => Notifiche.calcola().filter(n => n.chiave.startsWith('sera:')).map(n => n.testo)"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.clock.install(time='2026-12-09T00:05:00+01:00')
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => Studio.pkPiani().forEach(p => Studio.nascondiPiano(p.id, true))")
    r = pg.evaluate(CREA, 'ai-u064')
    ok(r.get('ok'), 'piano con studio ogni giorno creato (%s)' % r)

    nasc = pg.evaluate("() => imp().widgetNascosti || []")
    ok('chiusura' in nasc, 'di base il riquadro «Chiusura» è spento (%s)' % nasc)
    t = pg.evaluate(SERA)
    ok(len(t) >= 2, 'ci sono notifiche serali nei giorni di studio (%d)' % len(t))
    ok(t and all('richiama a memoria' in x for x in t), 'la notifica chiede il richiamo a memoria')
    ok(t and not any('chiudi la giornata' in x for x in t), 'con «Chiusura» spenta non invita a chiudere la giornata (%s)' % (t[:1],))
    # da richiamare a memoria solo gli argomenti: niente Riposo/Buffer, niente «(1/3)», ogni capitolo una volta
    ok(t and not any(('Riposo' in x or 'Buffer' in x) for x in t), 'niente Riposo o Buffer fra le cose da richiamare (%s)' % (t[:1],))
    ok(t and not any(__import__('re').search(r'\(\d+/\d+\)', x) for x in t), 'niente frazioni «(1/3)» nel richiamo')
    ok(t and all(x.count('Cap 1') <= 1 for x in t), 'ogni capitolo compare una volta sola')

    pg.evaluate("() => Stato.salva({ ...imp(), widgetNascosti: (imp().widgetNascosti || []).filter(w => w !== 'chiusura') })")
    t = pg.evaluate(SERA)
    ok(t and all('chiudi la giornata' in x for x in t), 'con «Chiusura» accesa invita a chiudere la giornata (%s)' % (t[:1],))
    ok(not pagina_err, 'nessun errore in pagina (%s)' % pagina_err[:2])
    b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
