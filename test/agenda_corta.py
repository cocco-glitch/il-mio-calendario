"""R3 U-020 (08/12), parte «Agenda corta»: aprire l'Agenda disegnava 60 giorni nello stesso compito del tocco
(misurato 206–278 ms con CPU 4×, budget 230: il tocco aspettava tutto). Ora il primo disegno ha 14 giorni; il resto
arriva dopo il primo fotogramma, scorrendo o con «Mostra i giorni successivi». Controlli:
1. nel compito del tocco l'Agenda ha al massimo 14 giorni (con un evento al giorno per 120 giorni);
2. con un evento al giorno lo schermo è già pieno; con pochi impegni la lista si allunga da sola dopo i fotogrammi;
3. scorrendo in fondo arrivano altri giorni, in ordine e senza doppioni;
4. «Mostra i giorni successivi» funziona da tastiera (Tab + Invio);
5. un salvataggio non accorcia l'Agenda già allungata."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

GIORNI = "() => Array.from(document.querySelectorAll('.agenda .agenda-giorno'), g => g.querySelector('.agenda-num').textContent + '|' + g.querySelector('.agenda-sett').textContent)"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar')
    pg.evaluate("""() => { const R = [], o = new Date(); o.setHours(0, 0, 0, 0);
      for (let i = 0; i < 120; i++) { const d = new Date(o); d.setDate(d.getDate() + i); const k = ymd(d);
        R.push({ id: 'ag-' + i, type: 'evento', updatedAt: 1, titolo: 'Impegno ' + i, inizio: k + 'T10:00', fine: k + 'T11:00', tuttoIlGiorno: false }); }
      Stato.unisci(R); }""")
    pg.evaluate("vai('oggi')")
    # 1. quanti giorni ci sono alla fine del compito del tocco (prima di qualunque fotogramma)
    n0 = pg.evaluate("() => { vai('cal', 'agenda'); return document.querySelectorAll('.agenda .agenda-giorno').length; }")
    ok(1 <= n0 <= 14, '1: nel compito del tocco l\'Agenda ha al massimo 14 giorni (%d)' % n0)
    # 2. con un evento al giorno i 14 giorni riempiono già lo schermo
    alta = pg.evaluate("() => document.querySelector('.agenda').getBoundingClientRect().height > innerHeight")
    ok(alta, '2: con un evento al giorno lo schermo è già pieno dopo il primo disegno')
    # 3. scorrendo in fondo arrivano altri giorni
    # 08/12: prima il conteggio si leggeva DOPO lo scorrimento, in una chiamata a parte: se il blocco era già
    # arrivato, si aspettava un blocco in più che non veniva (rosso in CI 1 volta su 2). Ora a ogni controllo,
    # finché i giorni non bastano, la sentinella torna in vista: l'esito non dipende da quando si legge il conteggio.
    pg.wait_for_function("""() => { const s = document.querySelector('.agenda-altro');
      if (document.querySelectorAll('.agenda .agenda-giorno').length >= 120 || !s) return true;
      s.scrollIntoView(); return false; }""", polling=100, timeout=10000)
    g = pg.evaluate(GIORNI)
    ok(len(g) >= 120 and len(g) == len(set(g)), '3: scorrendo arrivano tutti i 120 giorni, senza doppioni (%d, unici %d)' % (len(g), len(set(g))))
    titoli = pg.evaluate("() => Array.from(document.querySelectorAll('.agenda .agenda-giorno *')).filter(e => !e.children.length && /^Impegno \\d+$/.test(e.textContent)).map(e => +e.textContent.slice(8))")
    ok(titoli == sorted(titoli) and titoli[:3] == [0, 1, 2], '3: giorni in ordine (%s…)' % titoli[:5])
    # 4. tastiera: Agenda di nuovo corta, il pulsante con Tab + Invio
    pg.evaluate('() => Stato.scritto()')
    pg.reload(); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => vai('cal', 'agenda')")
    pg.wait_for_function("() => !!document.querySelector('.agenda-altro button')", timeout=5000)
    prima = pg.evaluate("() => document.querySelectorAll('.agenda .agenda-giorno').length")
    pg.evaluate("() => document.querySelector('.agenda-altro button').focus()")
    ok(pg.evaluate("() => document.activeElement && document.activeElement.textContent") == 'Mostra i giorni successivi', '4: il pulsante prende il fuoco')
    pg.keyboard.press('Enter')
    dopo = pg.evaluate("() => document.querySelectorAll('.agenda .agenda-giorno').length")
    ok(dopo > prima, '4: Invio su «Mostra i giorni successivi» aggiunge giorni (%d → %d)' % (prima, dopo))
    # 5. un salvataggio non accorcia
    pg.evaluate("() => Stato.salva({ id: 'tk-ag', type: 'task', updatedAt: 0, titolo: 'x', priorita: 0, fatto: false })")
    pg.wait_for_function("() => document.querySelector('.agenda')", timeout=3000)
    dopo2 = pg.evaluate("() => document.querySelectorAll('.agenda .agenda-giorno').length")
    ok(dopo2 >= dopo, '5: dopo un salvataggio l\'Agenda non si accorcia (%d → %d)' % (dopo, dopo2))
    # 2b. pochi impegni (uno ogni 10 giorni): senza toccare niente la lista si allunga oltre i 14 giorni
    ctx2 = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx2.route('https://**/*', lambda r: r.abort())
    pg2 = ctx2.new_page(); pg2.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg2.goto(url); pg2.wait_for_selector('.tabbar')
    pg2.evaluate("""() => { const R = [], o = new Date(); o.setHours(0, 0, 0, 0);
      for (let i = 0; i < 120; i += 10) { const d = new Date(o); d.setDate(d.getDate() + i); const k = ymd(d);
        R.push({ id: 'rad-' + i, type: 'evento', updatedAt: 1, titolo: 'Raro ' + i, inizio: k + 'T10:00', fine: k + 'T11:00', tuttoIlGiorno: false }); }
      Stato.unisci(R); }""")
    pg2.evaluate("vai('oggi')")
    n0 = pg2.evaluate("() => { vai('cal', 'agenda'); return document.querySelectorAll('.agenda .agenda-giorno').length; }")
    try: pg2.wait_for_function("() => document.querySelectorAll('.agenda .agenda-giorno').length >= 7", timeout=5000); cresciuta = True
    except Exception: cresciuta = False
    n1 = pg2.evaluate("() => document.querySelectorAll('.agenda .agenda-giorno').length")
    ok(n0 <= 2 and cresciuta, '2b: pochi impegni: %d giorni al tocco, poi da soli %d (oltre i 14 giorni)' % (n0, n1))
    ctx2.close()
    ok(not pagina_err, 'nessun errore in pagina (%s)' % pagina_err[:2])
    b.close()

srv.shutdown()
print('\n' + ('TUTTO OK' if not err else '%d FALLITI' % len(err)))
raise SystemExit(1 if err else 0)
