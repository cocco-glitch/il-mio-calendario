"""v0.80.2 · Segnalazioni dall'iPad (06/12/2026):
1. l'agenda mostrava una finestra fissa di 60 giorni: scorrendo non arrivava altro;
2. «Elimina» del foglio evento stava in fondo al corpo, fuori schermo su telefono e iPad orizzontale;
3. (rosso WebKit in CI) dopo Elimina › Solo questo evento, toccare un'altra voce dell'agenda deve riaprire il foglio.
Uso: PYTHONPATH=test python3 test/agenda_elimina.py   (stampa «TUTTO OK» se verde)"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete

srv, BASE = servi()
FAIL = []
def ok(cond, msg):
    print(('ok   ' if cond else 'FAIL ') + msg)
    if not cond: FAIL.append(msg)

SEME = """() => { const d = new Date();
  Stato.salva({ id: 'ev-palestra', type: 'evento', updatedAt: 0, titolo: 'Palestra', inizio: ymd(d) + 'T18:00', fine: ymd(d) + 'T19:00', rrule: { freq: 'W', interval: 1 } });
  for (const n of [10, 100, 200, 400]) { const g = piuGiorni(d, n); Stato.salva({ id: 'ev-l' + n, type: 'evento', updatedAt: 0, titolo: 'Lontano ' + n + ' giorni', inizio: ymd(g) + 'T09:00', fine: ymd(g) + 'T10:00' }); } }"""

# il giorno (data-data, AAAA-MM-GG) di ogni voce «Palestra» dell'agenda, in ordine
GIORNI_PALESTRA = "() => Array.from(document.querySelectorAll('.agenda .voce-lista')).filter(v => v.textContent.includes('Palestra')).map(v => v.closest('.agenda-giorno').dataset.data)"   # 14/12: il mese non è più in ogni giorno, la data intera sta in data-data

def presente(pg, t): return pg.locator('.agenda .voce-lista', has_text=t).count() > 0

def avanti(pg):
    """Porta in vista il fondo dell'agenda e aspetta che arrivi il blocco dopo (o il messaggio di fine)."""
    g0 = pg.evaluate("""() => { const g = agendaCaricata.giorni; document.querySelector('.agenda').lastElementChild.scrollIntoView({ block: 'end' });
      for (const m of [document.querySelector('main'), document.scrollingElement]) if (m) m.scrollTop = m.scrollHeight;   // in fondo, come col dito
      return g; }""")
    # si continua a scorrere in fondo finché arriva il blocco (in WebKit content-visibility cambia l'altezza durante lo scorrimento e Safari non ha lo scroll anchoring: un solo salto non basta)
    try: pg.wait_for_function("""g0 => { if (agendaCaricata.giorni > g0 || document.querySelector('.agenda-fine')) return true;
        const m = document.querySelector('main'); if (m) m.scrollTop = m.scrollHeight; return false; }""", arg=g0, timeout=5000, polling=100)
    except Exception:
        print('   diagnosi:', pg.evaluate("""() => { const s = document.querySelector('.agenda-altro'), m = document.querySelector('main');
          return { giorni: agendaCaricata.giorni, sentinella: s ? Math.round(s.getBoundingClientRect().top) : 'assente', alto: innerHeight,
            scorreMain: m ? [Math.round(m.scrollTop), m.scrollHeight, m.clientHeight, getComputedStyle(m).overflowY] : '-', scorreDoc: [Math.round(scrollY), document.documentElement.scrollHeight] }; }"""))
        raise

def scorri_fino(pg, testo, giri=20):
    """Scorre in fondo all'agenda come farebbe il dito, finché compare `testo` (o finiscono i giri)."""
    for _ in range(giri):
        if presente(pg, testo): return True
        avanti(pg)
    return presente(pg, testo)

def elimina_visibile(pg):
    return pg.evaluate("""() => { const b = Array.from(document.querySelectorAll('.foglio button')).find(x => x.textContent.trim() === 'Elimina');
      if (!b) return 'nessun pulsante Elimina'; const r = b.getBoundingClientRect();
      if (!(r.top >= 0 && r.bottom <= innerHeight && r.width > 0)) return 'fuori schermo: top ' + Math.round(r.top) + ' su ' + innerHeight;
      const sotto = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
      return sotto && b.contains(sotto) ? 'ok' : 'coperto da ' + (sotto ? sotto.className || sotto.tagName : 'nulla'); }""")

with sync_playwright() as p:
    b = p.chromium.launch()
    for nome, vp in (('telefono 390x844', {'width': 390, 'height': 844}), ('iPad orizzontale 1180x820', {'width': 1180, 'height': 820}), ('iPad 820x1180', {'width': 820, 'height': 1180}),
                     # 08/12: iPad Pro 12,9" verticale. Dopo «Solo questo evento» la lista si accorcia e la sentinella entra nei 600 px:
                     # arriva un altro blocco di 60 giorni (in Chromium 120 → 180). È il rosso WebKit a 820x1180 (altezze di riga diverse)
                     ('iPad Pro 1024x1366', {'width': 1024, 'height': 1366})):
        ctx = b.new_context(viewport=vp, has_touch=True, is_mobile=True, locale='it-IT'); chiudi_rete(ctx)
        pg = ctx.new_page(); errori = []
        pg.on('pageerror', lambda e: errori.append(str(e)))
        pg.goto(BASE + 'index.html'); pg.wait_for_selector('.tabbar')
        pg.evaluate(SEME)
        pg.evaluate("() => { UI.vista = 'agenda'; vai('cal'); }"); pg.wait_for_selector('.agenda .voce-lista')
        print('—', nome)

        if nome.startswith('telefono'):
            ok(presente(pg, 'Lontano 10 giorni'), 'agenda: il primo blocco mostra l\'evento a +10 giorni')
            for n in (100, 200, 400):
                ok(scorri_fino(pg, 'Lontano %d giorni' % n), 'agenda: scorrendo arriva l\'evento a +%d giorni' % n)
            fine = pg.locator('.agenda-fine')
            for _ in range(20):
                if fine.count(): break
                avanti(pg)
            ok(fine.count() == 1, 'agenda: in fondo un messaggio dice fin dove arriva (.agenda-fine)')
            ok(pg.locator('.agenda-altro').count() == 0, 'agenda: al tetto la sentinella sparisce')
            # un salvataggio ridisegna: i giorni già caricati restano
            pg.evaluate("() => { const e = Stato.prendi('ev-l10'); e.titolo = 'Lontano 10 giorni bis'; Stato.salva(e); }")
            pg.wait_for_function("() => Array.from(document.querySelectorAll('.agenda .voce-lista')).some(v => v.textContent.includes('Lontano 10 giorni bis'))")
            ok(presente(pg, 'Lontano 400 giorni'), 'agenda: dopo un ridisegno i giorni caricati restano (+400 ancora lì)')
            # cambiando giorno di partenza si riparte da un blocco
            pg.evaluate("() => { UI.data = piuGiorni(oggi(), 1); disegna(); }"); pg.wait_for_selector('.agenda')
            ok(not presente(pg, 'Lontano 400 giorni'), 'agenda: cambiando data di partenza si riparte dal primo blocco')
            pg.evaluate("() => { UI.data = oggi(); disegna(); }"); pg.wait_for_selector('.agenda')
            pg.evaluate("() => (document.querySelector('main') || document.scrollingElement).scrollTo(0, 0)")

        pg.locator('.agenda .voce-lista', has_text='Palestra').first.tap(); pg.wait_for_selector('dialog.foglio-sfondo[open] .foglio')
        pg.wait_for_function("() => document.querySelector('.foglio').getAnimations().every(a => a.playState === 'finished')")
        ok(elimina_visibile(pg) == 'ok', 'foglio evento: «Elimina» visibile senza scorrere (%s)' % elimina_visibile(pg))

        prima = pg.evaluate(GIORNI_PALESTRA)
        pg.locator('.foglio button', has_text='Elimina').tap()
        pg.get_by_role('button', name='Solo questo evento').tap()
        pg.wait_for_function("() => !document.querySelector('dialog[open]')")
        # 08/12: non il conteggio n − 1 (dopo il ridisegno la lista più corta può caricare un altro blocco: rosso WebKit a 820x1180),
        # ma quale giorno sparisce: il primo (quello toccato) se ne va, gli altri restano uguali e in ordine; i giorni in più sono ammessi
        try: pg.wait_for_function("p => { const d = (" + GIORNI_PALESTRA + ")(); return d.length >= p.length - 1 && p.slice(1).every((g, i) => d[i] === g); }", arg=prima, timeout=10000); tolto = True
        except Exception: tolto = False
        dopo = pg.evaluate(GIORNI_PALESTRA)
        ok(tolto, 'Solo questo evento: sparisce solo il giorno toccato (%s), gli altri %d restano in ordine (prima %d, dopo %d, giorni caricati %d)'
           % (prima[0] if prima else '-', len(prima) - 1, len(prima), len(dopo), pg.evaluate('agendaCaricata.giorni')))
        ok(len(pg.evaluate("() => Stato.prendi('ev-palestra').exdate || []")) == 1, 'Solo questo evento: una sola eccezione nella serie')
        pg.locator('.agenda .voce-lista', has_text='Palestra').first.tap()
        try: pg.wait_for_selector('dialog.foglio-sfondo[open] .foglio', timeout=3000); aperto = True
        except Exception: aperto = False
        ok(aperto, 'dopo «Solo questo evento» un\'altra voce dell\'agenda riapre il foglio')
        ok(not errori, 'nessun errore JS (%s)' % '; '.join(errori)[:200])
        ctx.close()
    # senza IntersectionObserver (com'è sembrato in CI su WebKit): basta lo scorrimento
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, locale='it-IT'); chiudi_rete(ctx)
    ctx.add_init_script('delete window.IntersectionObserver')
    pg = ctx.new_page(); pg.goto(BASE + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate(SEME)
    pg.evaluate("() => { UI.vista = 'agenda'; vai('cal'); }"); pg.wait_for_selector('.agenda .voce-lista')
    print('— senza IntersectionObserver')
    ok(pg.evaluate("typeof IntersectionObserver") == 'undefined', 'observer davvero assente')
    ok(scorri_fino(pg, 'Lontano 200 giorni'), 'agenda: scorrendo arriva l\'evento a +200 giorni anche senza observer')
    ctx.close()
    b.close()
srv.shutdown()
if FAIL: print('\n%d FALLITI' % len(FAIL)); sys.exit(1)
print('\nTUTTO OK')
