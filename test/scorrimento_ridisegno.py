"""v0.80.2 · Segnalazione dall'iPad (06/12/2026): «scorrendo in un piano va a scatti, su e giù».
Causa: `content-visibility: auto` sulle voci. Ogni ridisegno (un salvataggio in sottofondo: quiz in creazione, sync, timer)
ricrea le voci; quelle sopra lo schermo tornano alla stima di 88 px e il contenuto visibile salta di centinaia di px.
Safari non ha lo scroll anchoring che in parte lo compensa: qui lo si spegne per simularlo.
Controllo: a metà lista, dopo disegna() la voce sotto il dito resta dov'era (±2 px).
Uso: PYTHONPATH=test python3 test/scorrimento_ridisegno.py   (stampa «TUTTO OK» se verde)"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, attesa, FERMO

srv, BASE = servi()
# 25/12: giorno fissato (15/12). Con la data vera, dal 26/12 il piano rimasto era più corto delle 3 schermate che servono qui
GIORNO = "{const D=Date,k=D.parse('2026-12-15T10:00:00+01:00')-D.now();window.Date=class extends D{constructor(...a){a.length?super(...a):super(D.now()+k)}static now(){return D.now()+k}};}"
FAIL = []
def ok(cond, msg):
    print(('ok   ' if cond else 'FAIL ') + msg)
    if not cond: FAIL.append(msg)

SEME = """() => { const d = new Date();
  // tre al giorno (22/12): l'Agenda carica 14 giorni alla volta e dal 12/01/2027 i dati veri non hanno più impegni; con uno solo la lista era corta
  for (const o of ['08', '13', '18']) Stato.salva({ id: 'ev-sr' + o, type: 'evento', updatedAt: 0, titolo: 'Palestra ' + o, inizio: ymd(d) + 'T' + o + ':00', fine: ymd(d) + 'T' + o + ':30', rrule: { freq: 'D', interval: 1 } }); }"""
VISTE = {
    'piano dello Studio': "() => { UI.studioVista = 'piano'; UI.studioSub = null; vai('studio'); }",
    'agenda': "() => { UI.vista = 'agenda'; vai('cal'); }",
}
MISURA = """() => new Promise(fine => {
  const voci = () => Array.from(document.querySelectorAll('main .voce-lista'));   // ogni volta il main nuovo: disegna() lo sostituisce
  const v = voci().find(x => x.getBoundingClientRect().bottom > innerHeight / 2);   // la prima voce che arriva a metà schermo
  if (!v) { fine({ errore: 'nessuna voce a metà schermo' }); return; }
  const i = voci().indexOf(v), testo = v.textContent, t0 = v.getBoundingClientRect().top;
  disegna();
  requestAnimationFrame(() => requestAnimationFrame(() => {
    const n = voci()[i];
    fine(n && n.textContent === testo ? { salto: Math.round(n.getBoundingClientRect().top - t0), voce: i } : { errore: 'voce ' + i + ' cambiata dopo il ridisegno' });
  }));
})"""

with sync_playwright() as p:
    b = p.chromium.launch()
    for nome, js in VISTE.items():
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, locale='it-IT'); chiudi_rete(ctx); ctx.add_init_script(GIORNO)
        # come Safari: niente scroll anchoring
        ctx.add_init_script("addEventListener('DOMContentLoaded', () => { const s = document.createElement('style'); s.textContent = '* { overflow-anchor: none !important }'; document.head.appendChild(s); })")
        pg = ctx.new_page()
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); pg.evaluate(SEME)
        pg.evaluate(js); pg.wait_for_selector('main .voce-lista >> visible=true')   # redesign Piano 14/12: le prime voci possono stare nella riga chiusa dei giorni passati
        pg.wait_for_function("() => document.querySelector('main').scrollHeight > 3 * innerHeight")
        pg.evaluate("() => document.querySelector('main').scrollTo(0, 0)")
        for _ in range(12):   # scorre giù a passi, come col dito: le voci passano tutte sullo schermo
            pg.evaluate("() => new Promise(r => { document.querySelector('main').scrollBy(0, 300); requestAnimationFrame(() => requestAnimationFrame(r)); })")
        r = pg.evaluate(MISURA)
        ok('salto' in r and abs(r['salto']) <= 2, '%s: dopo un ridisegno a metà lista la voce sotto il dito resta ferma (%s)' % (nome, r))
        ctx.close()
    # 22/12: «Da rifare» impagina le righe fuori schermo dopo il primo fotogramma (.dr-prima). La stima non deve restare: qui si salta
    # subito in fondo, senza far passare le righe sullo schermo, e il ridisegno deve trovare le stesse altezze
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, locale='it-IT'); chiudi_rete(ctx); ctx.add_init_script(GIORNO)
    ctx.add_init_script("addEventListener('DOMContentLoaded', () => { const s = document.createElement('style'); s.textContent = '* { overflow-anchor: none !important }'; document.head.appendChild(s); })")
    pg = ctx.new_page(); pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_function("() => Studio.pkStep().length >= 3")
    n = pg.evaluate("""() => { const R = tutteLeSchede().map((x, i) => ({ id: 'prog-' + x.s.id, type: 'progresso', updatedAt: 1, fatta: true, data: '2026-11-10', punteggio: 40, nota: i % 3 ? '' : 'Nota di prova abbastanza lunga da andare a capo su due righe' }));
      Stato.unisci(R); return R.length; }""")
    prima = pg.evaluate("() => { vai('oggi'); UI.studioVista = 'errori'; vai('studio'); return document.querySelectorAll('.vista-errori .voce-lista').length + '|' + !!document.querySelector('.dr-prima'); }")
    ok(n > 60 and prima == '%d|true' % n, 'Da rifare: al primo disegno ci sono già tutte le %d righe, le lontane da impaginare dopo (%s)' % (n, prima))
    ok(attesa(lambda: pg.wait_for_function("() => document.querySelector('.vista-errori') && !document.querySelector('.dr-prima')", timeout=5000)), 'Da rifare: dopo il primo fotogramma nessuna altezza stimata'); pg.wait_for_function(FERMO)   # le schede entrano salendo di pochi px
    ALTO = "() => { const m = document.querySelector('main'); return [m.scrollHeight, [...document.querySelectorAll('.vista-errori .voce-lista')].filter(e => getComputedStyle(e).contentVisibility !== 'visible').length]; }"
    h1 = pg.evaluate(ALTO); pg.evaluate("() => { const m = document.querySelector('main'); m.scrollTo(0, m.scrollHeight * .7); }"); r = pg.evaluate(MISURA); h2 = pg.evaluate(ALTO)
    ok('salto' in r and abs(r['salto']) <= 2, 'Da rifare: saltati in fondo, dopo un ridisegno la voce resta ferma (%s)' % r)
    ok(h1 == h2 and h1[1] == 0, 'Da rifare: altezze vere, uguali dopo il ridisegno (%s, %s)' % (h1, h2))
    ok(pg.evaluate("() => { disegna(); return !document.querySelector('.dr-prima'); }"), 'Da rifare: un ridisegno non usa mai le altezze stimate')
    ctx.close()
    b.close()
srv.shutdown()
if FAIL: print('\n%d FALLITI' % len(FAIL)); sys.exit(1)
print('\nTUTTO OK')
