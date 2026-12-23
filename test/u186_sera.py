"""U-186 (R9, 08/12): chi studia la sera non riusciva a creare il piano AI.
Difetto 1: le finestre venivano tagliate alle 21:30 (`LIMITE_SERA`) senza dirlo: con «Dalle 19:00 Alle 23:30» il piano contava
2,5 h al giorno invece di 4 e diventava critico. Difetto 2: il rimedio «Aggiungi minuti» alzava solo le ore al giorno, non le
finestre: se il limite era la fascia, il piano restava critico a ogni «Crea» (ciclo senza uscita).
Controlli (360 px, owner, 0 token, nessuna rete):
1. con «Alle» dopo le 21:30, sotto «Alle» si legge che il piano si ferma alle 21:30, con la scelta di studiare fino all'ora scelta;
2. piano critico per il taglio: la scala dei gradini (156) nomina le 21:30 e c'è il rimedio «fino alle 23:30»;
3. toccato quel rimedio e di nuovo «Crea», il piano nasce, ha sessioni dopo le 21:30 e nessuna oltre le 23:30;
4. «⚙ Ore e livello» del piano creato mostra la stessa scelta, già accesa;
5. fascia corta (19:00–21:00) con le ore già sufficienti: il rimedio dei minuti allarga la fascia e il secondo «Crea» riesce;
6. nessuno scorrimento orizzontale del foglio a 360 px."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, scegli_materia, attesa

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, BASE = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

INDICE = lambda n: '\n'.join('%d Capitolo %d ..... %d' % (i + 1, i + 1, 1 + i * 12) for i in range(n))
ESITO = "() => { const e = document.querySelector('.foglio .pai-esito'); return e ? e.textContent : ''; }"
SCALA = "() => !!document.querySelector('.foglio .pai-scala')"   # 156: al posto di «Piano critico» la scala dei gradini

def apri(pg, n, da, a, ore):
    pg.evaluate("() => { Studio.pianiAttivi().filter(p => !PianiAI.eAI(p)).forEach(p => Studio.nascondiPiano(p.id, true));\n      document.querySelectorAll('dialog, .visore, .foglio-sfondo').forEach(x => x.remove()); PianiAI.apri(); }")
    pg.wait_for_selector('.pai-base .prof-riga')
    scegli_materia(pg, '.pai-base', 'Biochimica')   # U-035 M: niente materia scelta in silenzio
    pg.locator('.pai-base textarea[aria-label="Indice del libro"]').first.fill(INDICE(n))
    pg.locator('.pai-base input[aria-label="Ore al giorno"]').fill(str(ore))
    pg.locator('details.pai-avanzate > summary').click()
    pg.locator('details.pai-indice > summary').click()   # U-188: indice e AI in una riga piegata dentro «Avanzate»
    ai = pg.locator('details.pai-avanzate label:has-text("Mappa gli argomenti") input[type=checkbox]')
    if ai.count() and ai.is_enabled() and ai.is_checked(): ai.uncheck()
    t = pg.locator('details.pai-avanzate input[type=time]')
    t.nth(0).fill(da); t.nth(1).fill(a)

def crea(pg):
    pg.locator('.foglio-testa button.forte', has_text='Crea').last.click()

def creato(pg):
    try:
        pg.wait_for_function("() => !document.querySelector('.pai-base') && UI.studioPiano && Studio.pkPiani().some(p => p.id === UI.studioPiano)", timeout=15000)
        return True
    except Exception:
        return False

ORARI = """() => { const p = Studio.pkPiani().find(p => p.id === UI.studioPiano), f = v => +v.ora.slice(0, 2) * 60 + +v.ora.slice(3, 5) + (v.min || 0);
  const vo = p.giorni.flatMap(g => g.voci.filter(v => v.ora && v.min));
  return { n: vo.length, dopo: vo.filter(v => f(v) > 21 * 60 + 30).length, oltre: vo.filter(v => f(v) > 23 * 60 + 30).map(v => v.ora + '+' + v.min),
    limite: p.vincoliAI && p.vincoliAI.limiteSera || null, id: p.id }; }"""

import os
OROLOGIO = os.environ.get('U186_OROLOGIO', '2026-12-10T09:00:00+01:00')

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    # orologio fisso al mattino: alle 22 la giornata è quasi finita e le ore disponibili calano (CI su main 09/12 alle 22:20: 38,4 h invece di ~41)
    pg.clock.install(time=OROLOGIO)
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => localStorage.setItem('imc-profilo-bio', JSON.stringify({ cronotipo: 'serotino', oreSonnoMedie: '7-9', bloccoMin: 45 }))")
    # eventi e piani classici di prova del ruolo owner occupano ore (U-019, minutiAltriPiani: ~135 min/giorno da 3 giorni dopo
    # l'apertura) e cambiano con la data: tolti e messi in pausa, così i conti del test non dipendono dal giorno in cui gira
    # i piani arrivano coi pacchetti, dopo l'apertura: si aspettano (fino a 10 s) e si rimettono in pausa a ogni apertura del modulo
    attesa(lambda: pg.wait_for_function("() => Studio.pkPiani().length > 0", timeout=10000))
    pg.evaluate("() => Stato.tutti('evento').forEach(e => { e.deleted = true; Stato.salva(e); })")

    # 1. 18 capitoli, 19:00–23:30, 4 h: tagliato alle 21:30 è critico (servono ~35 h, ce ne sono 25,5); intero sta in 40,8 h
    apri(pg, 18, '19:00', '23:30', 4)
    sera = pg.locator('.foglio .pai-sera')
    ok(sera.count() == 1 and sera.is_visible() and '21:30' in sera.inner_text(), '1: sotto «Alle» si legge il limite delle 21:30 (%r)' % (sera.inner_text() if sera.count() else 'assente'))
    ok(sera.count() == 1 and sera.locator('input[type=checkbox]').count() == 1 and not sera.locator('input[type=checkbox]').is_checked(),
       '1: scelta «studia fino alle 23:30» presente e spenta (limite predefinito 21:30)')
    largo = pg.evaluate("() => { const f = document.querySelector('.foglio'); return [f.scrollWidth, f.clientWidth]; }")
    ok(largo[0] <= largo[1] + 1, '6: foglio senza scorrimento orizzontale a 360 px (%d su %d)' % tuple(largo))

    # 2. critico per il taglio: il messaggio lo dice e c'è il rimedio «fino alle 23:30»
    crea(pg); pg.wait_for_function(SCALA, timeout=15000)
    m2 = pg.evaluate("() => document.querySelector('.foglio .pai-scala > p').textContent")
    ok('21:30' in m2 and '23:30' in m2, '2: il messaggio della scala (non solo il rimedio) dice il taglio fra 21:30 e 23:30 (%r)' % m2[:220])
    ok(pg.evaluate("() => document.querySelector('.foglio details.pai-rimedi').open"), '2: con il taglio serale i rimedi sono già aperti')
    rim = pg.locator('.foglio button.btn.neutro', has_text='dopo le 21:30')
    ok(rim.count() == 1, '2: rimedio «fino alle 23:30» proposto (%d)' % rim.count())

    # 3. rimedio → «Crea» → piano con sessioni dopo le 21:30, nessuna oltre le 23:30
    if rim.count():
        rim.first.click()
        ok(sera.locator('input[type=checkbox]').is_checked(), '3: il rimedio accende la scelta sotto «Alle»')
        crea(pg)
    fatto = creato(pg)
    ok(fatto, '3: dopo il rimedio il piano nasce (%r)' % (pg.evaluate(ESITO)[:160] if not fatto else 'ok'))
    if fatto:
        o = pg.evaluate(ORARI)
        ok(o['dopo'] > 0 and not o['oltre'], '3: %d sessioni, %d finiscono dopo le 21:30, oltre le 23:30: %s' % (o['n'], o['dopo'], o['oltre'][:3]))
        ok(o['limite'] == '23:30', '3: il piano ricorda il limite serale scelto (%r)' % o['limite'])
        # 4. «⚙ Ore e livello» dello stesso piano: la scelta c'è ed è accesa
        pg.evaluate("""async id => { document.querySelectorAll('dialog, .visore, .foglio-sfondo').forEach(x => x.remove());
          await caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined'); AdattaPiano.modifica(Studio.pkPiani().find(p => p.id === id)); }""", o['id'])
        pg.wait_for_selector('.foglio .ric'); pg.locator('.ric details.pai-indice > summary').click(); pg.wait_for_selector('.foglio input[aria-label="Alle"]')
        s4 = pg.locator('.foglio .pai-sera input[type=checkbox]')
        ok(s4.count() == 1 and s4.is_checked(), '4: «Ricalcola» › Avanzate mostra «studia fino alle 23:30» acceso')

    # 5. fascia corta 19:00–21:00, 4 h al giorno: il tetto è la fascia (2 h), non le ore. Prima il rimedio alzava le ore → ciclo
    apri(pg, 14, '19:00', '21:00', 4)
    crea(pg); pg.wait_for_function(SCALA, timeout=15000)
    if not pg.evaluate("() => document.querySelector('.foglio details.pai-rimedi').open"): pg.locator('.foglio details.pai-rimedi > summary').click()
    m = pg.locator('.foglio button.btn.neutro', has_text='minuti')
    testo = m.first.inner_text() if m.count() else ''
    ok(m.count() == 1 and ('21:30' in testo or 'dalle' in testo), '5: il rimedio dei minuti dice la fascia nuova (%r)' % testo)
    if m.count():
        m.first.click(); fasce = pg.evaluate("() => [...document.querySelectorAll('details.pai-avanzate input[type=time]')].map(x => x.value)")
        ok(fasce != ['19:00', '21:00'], '5: il rimedio cambia la fascia (%s)' % fasce)
        crea(pg)
    fatto5 = creato(pg)
    ok(fatto5, '5: il secondo «Crea» riesce, niente ciclo (%r)' % (pg.evaluate(ESITO)[:200] if not fatto5 else 'ok'))
    ok(not pagina_err, 'nessun errore di pagina (%s)' % pagina_err[:2])
    b.close()
srv.shutdown()
if err:
    print('FALLITI: %d' % len(err)); raise SystemExit(1)
print('TUTTO OK u186_sera: chi studia la sera crea il piano (limite serale detto e sceglibile, rimedio che esce dal critico)')
