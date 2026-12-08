"""Resto di U-020 (08/12): i blocchi dell'Agenda si fermano anche a un tetto di VOCI, non solo di giorni.
Con giornate piene (dataset di `prestazioni`, ~15 voci al giorno) 14 giorni erano 1.700 nodi: apertura 145–183 ms di mediana,
fino a 264 (CPU 4×); scorrendo, un blocco di 60 giorni pieni finiva in un compito solo. Controlli (20 impegni al giorno per 30 giorni):
1. il primo disegno, nel compito del tocco, ha al massimo 40 voci più un giorno (il giorno che supera il tetto entra intero);
2. «Mostra i giorni successivi» aggiunge al massimo 100 voci più un giorno;
3. rientrando nell'Agenda da un'altra vista si riparte dal primo blocco (prima si ridisegnavano tutti i giorni caricati);
4. un salvataggio con l'Agenda aperta non la accorcia;
5. scorrendo fino in fondo arrivano tutti i 30 giorni, in ordine e senza doppioni."""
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

PER_GIORNO, GIORNI = 20, 30
VOCI = "() => document.querySelectorAll('.agenda .agenda-voci > *').length"
NUMERI = "() => Array.from(document.querySelectorAll('.agenda .agenda-giorno .agenda-num'), x => +x.textContent)"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar')
    pg.evaluate("""([n, gg]) => { const R = [], o = new Date(); o.setHours(0, 0, 0, 0);
      for (let i = 0; i < gg; i++) { const d = new Date(o); d.setDate(d.getDate() + i); const k = ymd(d);
        for (let j = 0; j < n; j++) { const hh = String(6 + (j % 16)).padStart(2, '0');
          R.push({ id: 'av-' + i + '-' + j, type: 'evento', updatedAt: 1, titolo: 'Fitto ' + i + '.' + j, inizio: k + 'T' + hh + ':00', fine: k + 'T' + hh + ':30', tuttoIlGiorno: false }); } }
      Stato.unisci(R); }""", [PER_GIORNO, GIORNI])
    pg.evaluate("vai('oggi')")
    # 1. primo disegno, misurato nello stesso compito del tocco
    v0 = pg.evaluate("() => { vai('cal', 'agenda'); return document.querySelectorAll('.agenda .agenda-voci > *').length; }")
    ok(PER_GIORNO <= v0 <= 40 + PER_GIORNO, '1: primo disegno con giornate piene: %d voci (tetto 40 + un giorno da %d)' % (v0, PER_GIORNO))
    # 2. un blocco dal pulsante
    pg.wait_for_selector('.agenda-altro button')
    prima = pg.evaluate(VOCI)
    pg.evaluate("() => document.querySelector('.agenda-altro button').click()")
    dopo = pg.evaluate(VOCI)
    ok(0 < dopo - prima <= 100 + PER_GIORNO, '2: «Mostra i giorni successivi» aggiunge %d voci (tetto 100 + un giorno)' % (dopo - prima))
    # 4. un salvataggio con l'Agenda aperta non accorcia
    pg.evaluate("() => Stato.salva({ id: 'tk-av', type: 'task', updatedAt: 0, titolo: 'x', priorita: 0, fatto: false })")
    pg.wait_for_function("() => !!document.querySelector('.agenda')", timeout=3000)
    ok(pg.evaluate(VOCI) >= dopo, '4: dopo un salvataggio l\'Agenda non si accorcia (%d → %d voci)' % (dopo, pg.evaluate(VOCI)))
    # 3. rientro da un'altra vista: si riparte dal primo blocco
    pg.evaluate("vai('oggi')")
    v3 = pg.evaluate("() => { vai('cal', 'agenda'); return document.querySelectorAll('.agenda .agenda-voci > *').length; }")
    ok(v3 <= 40 + PER_GIORNO, '3: rientrando nell\'Agenda si riparte dal primo blocco (%d voci, prima del rientro %d)' % (v3, dopo))
    # 5. scorrendo fino in fondo: tutti i giorni, in ordine, senza doppioni (il conteggio si rilegge a ogni controllo)
    pg.wait_for_function("""g => { const s = document.querySelector('.agenda-altro');
      if (document.querySelectorAll('.agenda .agenda-giorno').length >= g || !s) return true;
      s.scrollIntoView(); return false; }""", arg=GIORNI, polling=100, timeout=15000)
    titoli = pg.evaluate("() => Array.from(document.querySelectorAll('.agenda .agenda-giorno'), g => g.querySelector('.agenda-num').textContent + '|' + g.querySelector('.agenda-sett').textContent)")
    ok(len(titoli) >= GIORNI and len(titoli) == len(set(titoli)), '5: arrivano tutti i %d giorni senza doppioni (%d, unici %d)' % (GIORNI, len(titoli), len(set(titoli))))
    primi = pg.evaluate("() => Array.from(document.querySelectorAll('.agenda .agenda-giorno'), g => { const t = Array.from(g.querySelectorAll('*')).find(e => !e.children.length && /^Fitto \\d+\\.\\d+$/.test(e.textContent)); return t ? +t.textContent.slice(6).split('.')[0] : -1; })")
    ok(primi[:GIORNI] == list(range(GIORNI)), '5: giorni in ordine (%s…)' % primi[:6])
    ok(not pagina_err, 'nessun errore in pagina (%s)' % pagina_err[:2])
    b.close()

srv.shutdown()
print('\n' + ('TUTTO OK' if not err else '%d FALLITI' % len(err)))
raise SystemExit(1 if err else 0)
