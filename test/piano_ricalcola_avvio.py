"""Creazione → primo «Ricalcola» di un piano AI non era un'identità (annotato l'08/12: blocchi da 48' diventati da 30' a parti).
Causa trovata il 09/12: non è il pianificatore, è la stessa gara di «Studia ora». I piani del sito (proprietario) arrivano
con una fetch dopo l'avvio e i loro minuti contano come già occupati (`minutiAltriPiani`). Un piano creato o ricalcolato prima
che arrivino vede giornate più libere e blocchi più lunghi. Ora il wizard e AdattaPiano.ricalcola aspettano Studio.pronto().
Succede al primo avvio e al cambio di account (togliSito, poi caricaDalSito). Prova: piano creato a pacchetti caricati;
pacchetti del sito tolti e ricaricati con l'indice in ritardo di 1 s; «Ricalcola» subito → stesso piano."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

LENTO = """(() => { const f = window.fetch.bind(window);
  window.fetch = (u, o) => String(u).includes('studio/indice.json') ? new Promise(r => setTimeout(r, 1000)).then(() => f(u, o)) : f(u, o); })()"""
VOCI = "() => Studio.pkPiani().find(p => p.id === 'ai-chi').giorni.flatMap(g => g.voci.filter(v => !v.speciale && v.min).map(v => g.data + ' ' + (v.ora || '') + ' ' + v.min)).sort()"
CREA = """async () => { await caricaChunk('motore-piano.js', () => typeof MotorePiano !== 'undefined'); await Studio.pronto();
  const oggi = new Date(), k = d => ymd(d), mat = 'C'; oggi.setHours(0, 0, 0, 0);
  const U = [1, 2, 3, 4].map(i => ({ uid: mat + i, titolo: mat + ' ' + i, prereq: i > 1 ? [mat + (i - 1)] : [], densita: 3, minutiBase: 120, concettiChiave: [] }));
  const v = { materiaCodice: mat, archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: k(piuGiorni(oggi, 21)), livelloPartenza: 'da_zero', livelloObiettivo: 4,
    finestreSettimanali: [0, 1, 2, 3, 4, 5, 6].map(g => ({ giornoSettimana: g, oraInizio: '09:00', oraFine: '20:00' })), maxOreGiorno: 3 };
  const x = await Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: false, unita: U, pid: 'ai-chi', titolo: 'Piano C' }));
  x.piano.unita = U; x.piano.vincoliAI = v; PianiAI.salvaPiano(x.piano); return Studio.pkPiani().filter(p => p.origine !== 'ai_neuro').length; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.add_init_script(LENTO)
    pg.clock.install(time='2026-12-08T10:00:00+01:00')
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    sito = pg.evaluate(CREA)
    ok(sito > 0, 'piano creato con i piani del sito già caricati (%d)' % sito)
    prima = pg.evaluate(VOCI)
    # i piani del sito vanno via e tornano (come al cambio di account: togliSito, poi caricaDalSito), con l'indice in ritardo di 1 s
    pg.evaluate("() => { Studio.togliSito(); void Studio.caricaDalSito(); }")
    ok(pg.evaluate("() => Studio.pkPiani().filter(p => p.origine !== 'ai_neuro').length") == 0, 'piani del sito tolti e in arrivo (fetch in ritardo)')
    esito = pg.evaluate("""async () => { await caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined');
      return AdattaPiano.ricalcola(Studio.pkPiani().find(p => p.id === 'ai-chi')); }""")
    dopo = pg.evaluate(VOCI)
    ok(esito is True, '«Ricalcola» riuscito')
    durate = lambda l: sorted(set(x.split(' ')[-1] for x in l))
    ok(dopo == prima, 'creazione → primo «Ricalcola» con i pacchetti del sito in arrivo: stesso piano (%d voci, durate %s → %d voci, durate %s)' % (len(prima), durate(prima), len(dopo), durate(dopo)))
    ok(not pagina_err, 'nessun errore di pagina %s' % pagina_err[:2])
    b.close()

srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
sys.exit(1 if err else 0)
