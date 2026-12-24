"""U-057 (R9): voci del piano AI a 360 px. Prima: in Oggi e nell'Agenda il sottotitolo ripeteva ora e durata
(«09:00 · 48 min · 09:00–09:48 · 48 min»: prefisso di `rigaStudio` + `testoAvanzamento0`); il titolo portava codici
(«Chi C1 L1 · Legami chimici 1 · L1 Comprensione»: uid dell'unità e livello due volte); `Studio.etichetta` dava la data
compatta («Chi FIN 20261222») o la chiave grezza («C~chi~RIPOSO»); il titolo del piano nasceva con la data ISO
(«🧠 Chimica entro 2026-12-29»); nel Piano il Buffer non aveva orario.
Controlli (360 px, owner, rete chiusa, 0 token, orologio 08/12 07:00):
A) Piano: titoli senza codici né date ISO, «L1» una volta; sottotitolo con ora e durata una volta; Buffer con orario.
B) righe di studio di oggi (dal 19/12 nel Calendario › Agenda, non più in Oggi) e C) Agenda: ora e durata una volta, titolo senza codici.
D) `Studio.etichetta` di ogni chiave del piano AI: niente «~», niente date compatte o ISO; FIN con «22 dic».
E) foglio «Sposta» dal ⋯ e griglia del giorno: niente codici; F) piano classico invariato («Chi 3.2 · …»).
G) titolo del piano: nuovo senza data ISO; uno salvato con la data ISO viene migrato all'avvio."""
import os, re, sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

CODICE = re.compile(r'\bC\d+ [LR]\d\b|~|\b\d{8}\b|\d{4}-\d{2}-\d{2}')
def pulito(s): return not CODICE.search(s or '') and (s or '').count('Legami chimici') <= 1   # anche: nome dell'unità una volta
def una_volta(s):
    ore = re.findall(r'\b\d{2}:\d{2}\b', s or ''); mins = re.findall(r'\b\d+ min\b', s or '')
    return len(mins) == 1 and len(ore) <= 2 and len(set(ore)) == len(ore)

CREA = """async (titoloISO) => { await caricaChunk('motore-piano.js', () => typeof MotorePiano !== 'undefined');
  const oggi = new Date(); oggi.setHours(0, 0, 0, 0);
  const U = [1, 2, 3, 4].map(i => ({ uid: 'C' + i, titolo: 'Legami chimici e geometria molecolare ' + i, prereq: i > 1 ? ['C' + (i - 1)] : [], densita: 3, minutiBase: 120, concettiChiave: [] }));
  const v = { materiaCodice: 'C', archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: ymd(piuGiorni(oggi, 21)), livelloPartenza: 'da_zero', livelloObiettivo: 4,
    finestreSettimanali: [0, 1, 2, 3, 4, 5, 6].map(g => ({ giornoSettimana: g, oraInizio: '09:00', oraFine: '20:00' })), maxOreGiorno: 3 };
  const x = await Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: false, unita: U, pid: 'ai-chi', titolo: titoloISO }));
  if (!x.piano) return x.fatt.stato;
  x.piano.unita = U; x.piano.vincoliAI = v; PianiAI.salvaPiano(x.piano); return 'ok'; }"""
RIGHE = """(sel) => [...document.querySelectorAll(sel)].filter(r => /Legami chimici|Buffer/.test(r.textContent)).map(r => ({
  t: r.querySelector('.voce-titolo')?.textContent || '', s: r.querySelector('.voce-sotto')?.textContent || '' }))"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); errori = []
    pg.on('pageerror', lambda e: errori.append(str(e)))
    pg.clock.install(time='2026-12-08T07:00:00+01:00')
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.wait_for_function("() => Studio.pkPiani().length >= 1", timeout=20000)
    ok(pg.evaluate(CREA, '🧠 Chimica entro 2026-12-29') == 'ok', 'piano AI di Chimica creato (0 token)')

    # A) Piano
    pg.evaluate("vaiStudio('piano', { piano: 'ai-chi' })"); pg.wait_for_selector('#piano-oggi')
    rp = pg.evaluate(RIGHE, '#piano-oggi .voce-lista.task')
    sess = [r for r in rp if 'Legami' in r['t']]; buf = [r for r in rp if 'Buffer' in r['t']]
    ok(len(sess) >= 3, 'A: righe di oggi nel Piano (%d)' % len(sess))
    ok(all(pulito(r['t']) for r in sess), 'A: titoli senza codici né date (%s)' % [r['t'] for r in sess if not pulito(r['t'])][:2])
    ok(all(r['t'].count('L1') + r['t'].count('L2') <= 1 for r in sess), 'A: il livello compare una volta (%s)' % sess[0]['t'])
    TIT = re.compile(r'^Chi · L\d \w+ · Legami chimici e geometria molecolare \d( \(\d/\d\))?$')
    ok(all(TIT.match(r['t']) for r in sess), 'A: titolo «Chi · L1 Comprensione · Legami chimici 1 (1/2)», livello davanti (%s)' % [r['t'] for r in sess if not TIT.match(r['t'])][:2])
    ok(all(una_volta(r['s']) and re.search(r'\d{2}:\d{2}–\d{2}:\d{2} · \d+ min', r['s']) for r in sess), 'A: ora e durata una volta (%s)' % [r['s'] for r in sess][:2])
    ok(len(buf) == 1 and re.search(r'\d{2}:\d{2}–\d{2}:\d{2} · 20 min', buf[0]['s']), 'A: il Buffer ha il suo orario (%s)' % buf)
    larg = pg.evaluate("[...document.querySelectorAll('#piano-oggi .voce-lista.task')].filter(r => /Legami/.test(r.textContent)).map(r => Math.round(r.querySelector('.voce-corpo').getBoundingClientRect().width))")
    ok(larg and min(larg) >= 140, 'A: testo delle righe ≥ 140 px a 360 px (%s)' % larg)
    if '--foto' in sys.argv: pg.screenshot(path=os.environ.get('FOTO', 'u057') + '-piano.png')

    # E) Sposta dal ⋯
    pg.locator('#piano-oggi .voce-lista.task', has_text='Legami').first.locator('.st-azioni').click()
    pg.locator('.tendina-menu').get_by_role('menuitem', name='Sposta').click(); pg.wait_for_selector('.foglio-sfondo .foglio')
    tf = pg.inner_text('.foglio-sfondo .foglio-titolo, .foglio-sfondo h2') if pg.locator('.foglio-sfondo .foglio-titolo, .foglio-sfondo h2').count() else pg.inner_text('.foglio-sfondo')
    ok(pulito(tf) and 'Sposta' in tf, 'E: titolo del foglio «Sposta» senza codici (%s)' % tf.split('\n')[0])
    pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('.foglio-sfondo')", timeout=3000)

    # B) le righe di studio di oggi: dal 19/12 nel Calendario › Agenda (giorno di oggi)
    pg.evaluate("vai('cal', 'agenda', oggi())"); card = pg.locator('main .agenda-giorno.oggi'); card.wait_for()
    ro = pg.evaluate(RIGHE, 'main .agenda-giorno.oggi .voce-lista')
    so = [r for r in ro if 'Legami' in r['t']]; bo = [r for r in ro if 'Buffer' in r['t']]
    ok(len(so) >= 3 and all(una_volta(r['s']) for r in so + bo), 'B: oggi ora e durata una volta (%s)' % [r['s'] for r in so + bo][:2])
    ok(all(pulito(r['t']) for r in so), 'B: oggi titoli senza codici (%s)' % [r['t'] for r in so][:1])
    # allineamento 1: il titolo in Oggi sta su una riga; il livello deve restare visibile prima dei puntini
    vis = pg.evaluate("""() => [...document.querySelectorAll('main .agenda-giorno.oggi .voce-lista .voce-titolo')].filter(e => /Legami/.test(e.textContent)).map(e => {
      const r = document.createRange(), n = [...e.childNodes].find(x => x.nodeType === 3 && /L\\d/.test(x.textContent)); if (!n) return false;
      const i = n.textContent.search(/L\\d/); r.setStart(n, i); r.setEnd(n, i + 2); return r.getBoundingClientRect().right <= e.getBoundingClientRect().right; })""")
    ok(vis and all(vis), 'B: oggi il livello (L1…) si vede prima dei puntini (%s)' % vis)
    if '--foto' in sys.argv:
        card.scroll_into_view_if_needed(); pg.screenshot(path=os.environ.get('FOTO', 'u057') + '-oggi.png')

    # C) Agenda
    pg.evaluate("vai('cal', 'agenda')"); pg.wait_for_selector('main .agenda-voci .voce-lista')
    ra = [r for r in pg.evaluate(RIGHE, 'main .agenda-voci .voce-lista')]
    ok(len(ra) >= 10 and all(una_volta(r['s']) for r in ra), 'C: nell\'Agenda ora e durata una volta (%d righe; %s)' % (len(ra), [r['s'] for r in ra if not una_volta(r['s'])][:2]))
    ok(all(pulito(r['t']) for r in ra), 'C: nell\'Agenda titoli senza codici (%s)' % [r['t'] for r in ra if not pulito(r['t'])][:2])

    # E) griglia del giorno
    pg.evaluate("vai('cal', 'giorno', new Date())"); pg.wait_for_selector('main .gr-ev')
    tg = pg.evaluate("[...document.querySelectorAll('main .gr-ev-tit')].map(e => e.textContent)")
    ok(any('Legami' in t for t in tg) and all(pulito(t) for t in tg), 'E: griglia del giorno senza codici (%s)' % tg[:2])

    # D) etichetta di ogni chiave del piano
    et = pg.evaluate("""() => { const P = Studio.pkPiani().find(p => p.id === 'ai-chi'), out = {};
      for (const g of P.giorni) for (const v of g.voci) out[v.k] = Studio.etichetta(v.k); return out; }""")
    sporche = {k: v for k, v in et.items() if not pulito(v)}
    ok(len(et) > 20 and not sporche, 'D: etichetta leggibile per tutte le %d chiavi (%s)' % (len(et), list(sporche.items())[:3]))
    fin = [v for k, v in et.items() if '~FIN~' in k]; rip = [v for k, v in et.items() if k.endswith('~RIPOSO')]
    ok(fin and all(v.startswith('Chi · ') and len(v) > 12 for v in fin), 'D: voci della settimana finale con materia e nome (%s)' % fin[:2])
    ok(rip and rip[0].startswith('Chi ·'), 'D: riposo con la materia, non la chiave (%s)' % rip)
    ses = [(k, v) for k, v in et.items() if re.search(r'~C1~L2$', k)]
    ok(ses and ses[0][1] == 'Chi · L2 Elaborazione · Legami chimici e geometria molecolare 1', 'D: etichetta da sola = materia + nome della voce (%s)' % ses[:1])
    ok(pg.evaluate("Studio.etichetta('C~zz~C9~L2')") == 'Chi · sessione' and pg.evaluate("Studio.etichetta('C~zz~FIN~20261222')") == 'Chi · settimana finale 22 dic',
       'D: chiavi di un piano assente → ripiego leggibile (%s, %s)' % (pg.evaluate("Studio.etichetta('C~zz~C9~L2')"), pg.evaluate("Studio.etichetta('C~zz~FIN~20261222')")))

    # F) piano classico invariato
    ok(pg.evaluate("Studio.etichetta('C3.2')") == 'Chi 3.2' and pg.evaluate("Studio.nomeVoce({ k: 'C3.2', t: 'Sali' })") == 'Chi 3.2 · Sali',
       'F: piano classico invariato («Chi 3.2 · Sali»)')

    # G) titolo del piano: migrazione del titolo salvato con la data ISO
    tit = pg.evaluate("Studio.pkPiani().find(p => p.id === 'ai-chi').titolo")
    ok(tit == '🧠 Chimica entro 2026-12-29', 'G: precondizione, titolo salvato con la data ISO (%s)' % tit)
    ok(not errori, 'nessun errore di pagina prima del riavvio (%s)' % errori[:2])
    pg.reload(); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => Studio.pkPiani().some(p => p.id === 'ai-chi')", timeout=20000)
    tit = pg.evaluate("Studio.pkPiani().find(p => p.id === 'ai-chi').titolo")
    ok(tit == '🧠 Chimica entro 29 dic', 'G: al riavvio il registro delle migrazioni lo sistema: «%s»' % tit)
    ok(pg.evaluate("PianiAI.migraTitoli()") == 0, 'G: la migrazione è idempotente')
    ok(pg.evaluate("PianiAI.titolo('C', '2027-01-15')") == '🧠 Chimica entro 15 gen', 'G: titolo dei piani nuovi (%s)' % pg.evaluate("PianiAI.titolo('C', '2027-01-15')"))

    ok(pg.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'niente scorrimento orizzontale a 360 px')
    ok(not errori, 'nessun errore di pagina (%s)' % errori[:2])
    ctx.close(); b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
