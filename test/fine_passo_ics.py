"""Fusione F5c (interventi 13, 14; A11 e B21 dell'altro artefatto).
- Festa di fine passo: l'ultima prioritaria di un sotto-passo fa partire i coriandoli (solo con movimento consentito) e lo dice a
  parole; rifarla, o farne una qualsiasi prima dell'ultima, non festeggia.
- «Esporta .ics» apre una tendina: calendario intero, blocchi del piano da oggi («STUDIO · …» con avviso 5 minuti prima, giornata intera
  senza orario), solo le novità, pausa dai social («PAUSA STUDIO» senza avviso), guida a Comandi."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, classico

RADICE = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(RADICE)
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

PIANO = """() => Stato.salva({ id: 'pk-ai-ics', type: 'pacchetto', updatedAt: 0, contenuto: { formato: 'pacchetto-studio', versione: 1, tipo: 'piano', id: 'ai-ics', titolo: 'Piano ics',
  aggiornato: '2026-11-01', origine: 'ai_neuro', giorniTeoria: 1, giorni: [
    { data: '2026-11-10', voci: [{ k: 'C~ai-ics~u0~L1', t: 'Passato', uid: 'u0', livelloCognitivo: 1, ora: '09:00', min: 30 }] },
    { data: '2026-11-13', voci: [{ k: 'C~ai-ics~u1~L1', t: 'Gas ideali', uid: 'u1', livelloCognitivo: 1, ora: '15:00', min: 45 }] },
    { data: '2026-11-14', voci: [{ k: 'C~ai-ics~u2~L2', t: 'Soluzioni', uid: 'u2', livelloCognitivo: 2 }] }] } })"""

def scarica(pg, scelta):
    pg.evaluate("UI.altroSez = 'calendario'; vai('altro')"); pg.wait_for_selector('button:has-text("Esporta .ics")')
    pg.click('button:has-text("Esporta .ics")'); pg.wait_for_selector('.dialogo :text("Cosa esporto?")')
    with pg.expect_download() as d:
        pg.locator('.dialogo button', has_text=scelta).first.click()
    return open(d.value.path(), encoding='utf-8').read().replace('\r\n ', '')

def eventi(ics, tutti=False):   # solo il piano di prova (il piano classico predefinito è attivo anche lui)
    return [e for e in (b.split('END:VEVENT')[0] for b in ics.split('BEGIN:VEVENT')[1:]) if tutti or 'UID:piano-ai-ics-' in e]

with sync_playwright() as p:
    br = p.chromium.launch()
    for nome, moto in (('movimento', 'no-preference'), ('ridotto', 'reduce')):
        ctx = classico(br.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome', reduced_motion=moto))
        pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
        pg.clock.install(time='2026-11-12T10:00:00+01:00'); pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function("!!Studio.pkPiano()")
        pg.evaluate("() => { window.__tele = 0; new MutationObserver(m => m.forEach(x => x.addedNodes.forEach(n => { if (n.classList && n.classList.contains('festa')) window.__tele++; }))).observe(document.body, { childList: true, subtree: true }); }")
        ids = pg.evaluate("Studio.schedeDi(Studio.trovaSotto('B2.2').sub).filter(x => x.tipo === 'P').map(x => x.id)")
        ok(len(ids) >= 2, '%s: il sotto-passo di prova ha almeno 2 prioritarie (%d)' % (nome, len(ids)))
        pg.evaluate("(ids) => ids.slice(0, -1).forEach(id => Studio.segna(id, { fatta: true }))", ids)
        pg.wait_for_timeout(600)
        ok(pg.evaluate("window.__tele") == 0 and pg.locator('#avvisi :text("completo")').count() == 0, '%s: prima dell\'ultima prioritaria niente festa' % nome)
        pg.evaluate("(id) => Studio.segna(id, { fatta: true })", ids[-1])
        pg.wait_for_selector('#avvisi :text("completo: tutte le prioritarie fatte")')
        t = pg.inner_text('#avvisi')
        ok('Bio 2.2 completo' in t and 'ripassi' in t, '%s: il traguardo detto a parole con il passo dopo: «%s»' % (nome, t.strip()[:90]))
        tele = pg.evaluate("window.__tele")
        ok(tele == (1 if moto == 'no-preference' else 0), '%s: coriandoli %s (%d)' % (nome, 'una volta' if moto == 'no-preference' else 'mai con movimento ridotto', tele))
        pg.evaluate("(id) => { document.querySelector('#avvisi').textContent = ''; Studio.segna(id, { fatta: true, punteggio: 90 }); }", ids[-1]); pg.wait_for_timeout(600)
        ok(pg.evaluate("window.__tele") == tele and pg.locator('#avvisi :text("completo")').count() == 0, '%s: rifare una scheda già fatta non festeggia di nuovo' % nome)
        r = pg.evaluate("(() => { const x = Studio.schedeDi(Studio.trovaSotto('B2.2').sub).find(x => x.tipo !== 'P'); if (x) Studio.segna(x.id, { fatta: true }); return !!x; })()"); pg.wait_for_timeout(600)
        ok(r and pg.evaluate("window.__tele") == tele and pg.locator('#avvisi :text("completo")').count() == 0, '%s: una scheda di raffinamento dopo il traguardo non festeggia di nuovo' % nome)
        if moto == 'reduce':
            ctx.close(); continue

        # ---------- .ics ----------
        pg.evaluate(PIANO); pg.evaluate("Stato.salva({ id: 'ev-ics1', type: 'evento', updatedAt: 0, titolo: 'Lezione', inizio: '2026-11-16T09:00', fine: '2026-11-16T11:00', tuttoIlGiorno: false })")
        pg.evaluate("UI.altroSez = 'calendario'; vai('altro')"); pg.wait_for_selector('button:has-text("Esporta .ics")')
        pg.click('button:has-text("Esporta .ics")'); pg.wait_for_selector('.dialogo :text("Cosa esporto?")')
        voci = pg.locator('.dialogo').last.locator('button').all_inner_texts()
        ok(any('Tutto il calendario' in v for v in voci) and any('Blocchi del piano da oggi (' in v for v in voci) and not any('novità' in v for v in voci),
           'tendina: calendario intero, blocchi da oggi, niente «novità» al primo invio (%s)' % [v for v in voci if v.strip()])
        ok(pg.evaluate("document.documentElement.scrollWidth") <= 360, 'tendina senza scorrimento orizzontale a 360 px')
        pg.keyboard.press('Escape')
        ics = scarica(pg, 'Tutto il calendario')
        ok('SUMMARY:Lezione' in ics and 'STUDIO' not in ics, 'calendario intero: gli eventi di sempre, senza i blocchi del piano')
        ics = scarica(pg, 'Blocchi del piano')
        ev = eventi(ics)
        st = [e for e in ev if 'SUMMARY:STUDIO · ' in e]
        ok(len(ev) == 2 and 'Passato' not in ics, 'piano: 2 blocchi da oggi in poi, niente giorni passati (%d)' % len(ev))
        ok(len(st) == 1 and 'DTSTART;TZID=Europe/Rome:20261113T150000' in st[0] and 'DTEND;TZID=Europe/Rome:20261113T154500' in st[0] and 'TRIGGER:-PT5M' in st[0],
           'blocco con orario: «STUDIO · …» alle 15:00 per 45 minuti, avviso 5 minuti prima')
        gi = [e for e in ev if 'VALUE=DATE:20261114' in e]
        ok(len(gi) == 1 and 'VALARM' not in gi[0] and 'TRANSP:TRANSPARENT' in gi[0], 'voce senza orario: giornata intera, libera, senza avviso')
        ok('UID:piano-ai-ics-C-ai-ics-u1-L1@il-mio-calendario' in ics and 'BEGIN:VTIMEZONE' in ics, 'UID stabile per piano e passo, fuso definito')
        ok(pg.locator('#avvisi :text("Aggiungi tutti")').count() == 1, 'l\'avviso dice cosa fare sull\'iPhone')
        # una voce cambia: «solo le novità» manda solo quella
        pg.evaluate("""() => { const r = Stato.prendi('pk-ai-ics'); r.contenuto.giorni[1].voci[0].ora = '16:00'; Stato.salva(r); }""")
        ics = scarica(pg, 'Solo le novità del piano (1)')
        ev = eventi(ics)
        ok(len(eventi(ics, True)) == 1 and len(ev) == 1 and 'T160000' in ev[0], 'solo le novità: il solo blocco spostato alle 16:00 (%d)' % len(eventi(ics, True)))
        ok(pg.locator('#avvisi :text("Togli dal calendario il blocco vecchio cambiato")').count() == 1, 'dice di togliere il blocco vecchio')
        # pausa dai social
        pg.evaluate("UI.altroSez = 'calendario'; vai('altro')"); pg.click('button:has-text("Esporta .ics")'); pg.wait_for_selector('.dialogo :text("Cosa esporto?")')
        pg.locator('.dialogo button', has_text='Pausa dal blocco dei social').click(); pg.wait_for_selector('.dialogo :text("PAUSA STUDIO")')
        with pg.expect_download() as d:
            pg.locator('.dialogo button', has_text='30 minuti').click()
        ics = open(d.value.path(), encoding='utf-8').read().replace('\r\n ', '')
        ok('SUMMARY:PAUSA STUDIO' in ics and 'VALARM' not in ics and 'T103000' in ics, 'pausa: «PAUSA STUDIO» di 30 minuti da adesso, senza avviso')
        # guida
        pg.evaluate("UI.altroSez = 'calendario'; vai('altro')"); pg.click('button:has-text("Esporta .ics")'); pg.wait_for_selector('.dialogo :text("Cosa esporto?")')
        pg.locator('.dialogo button', has_text='Come bloccare i social').click(); pg.wait_for_selector('.foglio ol.guida')
        ok(pg.locator('.foglio ol.guida li').count() == 6 and 'STUDIO ·' in pg.locator('.foglio').last.inner_text(), 'guida a Comandi in 6 passi, legata ai titoli «STUDIO · …»')
        ok(pg.evaluate("document.documentElement.scrollWidth") <= 360, 'guida senza scorrimento orizzontale a 360 px')
        ctx.close()
    br.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
