# U-112 (R15, 06/12/2026): la suite controllava i token di colore (aspetto.py), non i colori che il browser disegna davvero.
# Qui lo script dell'audit X3 (test/a11y_audit.js) gira sulle schermate vere a 360 px, nei temi chiaro e scuro, e misura:
# contrasto del testo CALCOLATO (colore effettivo su sfondo effettivo, trasparenze comprese; WCAG 1.4.3), bersagli < 24 px
# non distanziati (2.5.8), pagina che scorre in orizzontale. I difetti già noti (U-024, R13) sono a cricchetto: il numero può
# solo scendere; quando scende, si abbassa il tetto qui sotto nello stesso commit. Il fuoco nei modali è in r2_modali.py.
import os, http.server, threading, functools
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
QUI = os.path.dirname(os.path.abspath(__file__))
RADICE = os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist')
AUDIT = open(os.path.join(QUI, 'a11y_audit.js'), encoding='utf-8').read()
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'
srv, _ = servi(RADICE)
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
URL = ruolo_url(URL, 'owner')  # K-12: proprietario locale esplicito (senza ?ruolo=owner la prova locale gira come utente qualunque)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# tetti a cricchetto (misurati il 06/12/2026 sulla v0.80.0): somma sulle schermate e sui due temi
TETTO_CONTRASTO = 0    # U-024: 92 il 06/12 (v0.80.0); P1-12 (19/12): 1 → 0 (chip attivo), più 3 schermate nuove. Resta 0
TETTO_BERSAGLI = 0     # WCAG 2.5.8: nessun bersaglio < 24 px senza spazio intorno
TAG = """(() => { const o = EventTarget.prototype.addEventListener; EventTarget.prototype.addEventListener = function (t, f, op) {
  if (this instanceof Element && /^(click|pointerdown|pointerup|touchstart|touchend|mousedown|mouseup)$/.test(t)) (this.__clic = this.__clic || new Set()).add(t);
  return o.call(this, t, f, op); }; })();"""
PULISCI = "document.querySelectorAll('.visore, .foglio-sfondo, .dialogo-sfondo').forEach(d => { try { d.close && d.close(); } catch (_) {} d.remove(); }); document.querySelectorAll('.tendina-menu, .aiuto, .lungo-sfondo').forEach(x => x.remove())"
SCHERMATE = [
    ('oggi', "vai('oggi')", None),
    ('calendario mese', "UI.vista = 'mese'; vai('cal')", None),
    ('calendario agenda', "UI.vista = 'agenda'; vai('cal')", None),
    ('studio', "UI.studioSub = null; vai('studio')", None),
    ('appunti', "vai('appunti')", None),
    ('biblioteca', "vai('biblioteca')", None),
    ('altro', "UI.altroSez = null; vai('altro')", None),
    ('foglio evento', "vai('oggi'); apriEvento(undefined, undefined, { inizio: oggi() })", '.foglio-sfondo'),
    ('visore appunto', "vai('appunti'); apriAppunto()", '.visore'),
    # P1-12 (19/12): le schermate dove la misura larga (24 schermate × 2 temi) ha trovato difetti fuori dalle 9 di prima
    ('studio esami', "vaiStudio('esami')", None),
    ('altro studio e AI', "UI.altroSez = 'studio'; vai('altro')", None),
    ('foglio studia ora', "vai('oggi'); apriStudiaOra()", '.foglio-sfondo'),
]
# ⭐ Regola della rifinitura (13/12), punto 11: ogni elemento raggiunto con Tab mostra un anello di focus (outline o ombra).
# Unico sostituto ammesso: il titolo dell'appunto, sottolineato di 2 px nel colore d'accento quando ha il fuoco (style.css:696).
# Misurato il 13/12: 239 elementi su 9 schermate, 0 senza anello. Tetto 0: un `outline: none` nuovo senza sostituto fa FAIL.
SOSTITUTI = {'input.appunto-titolo': "s.borderBottomStyle !== 'none' && parseFloat(s.borderBottomWidth) >= 2"}
SONDA_FUOCO = """() => { const e = document.activeElement; if (!e || e === document.body) return null; const s = getComputedStyle(e);
  const el = e.tagName.toLowerCase() + (typeof e.className === 'string' && e.className.trim() ? '.' + e.className.trim().split(/\\s+/).join('.') : '');
  const anello = (s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) >= 1) || (s.boxShadow && s.boxShadow !== 'none')
    || (el === 'input.appunto-titolo' && (%s));
  return { el, testo: (e.getAttribute('aria-label') || e.innerText || e.value || '').trim().slice(0, 30), anello: anello && e.matches(':focus-visible') }; }""" % SOSTITUTI['input.appunto-titolo']
TETTO_FUOCO = 0
# P1-12 (audit 17/12): caselle di spunta e radio di almeno 24×24 px (WCAG 2.5.8; misurate 13×22 in Altro › Studio e AI, schiacciate dal flex)
CASELLE = """r => Array.from((r ? document.querySelector(r) : document.body).querySelectorAll('input[type=checkbox], input[type=radio]'))
  .filter(e => { const b = e.getBoundingClientRect(); return b.width > 0 && getComputedStyle(e).visibility !== 'hidden'; })
  .map(e => { const b = e.getBoundingClientRect(); return [Math.round(b.width), Math.round(b.height), (e.closest('label') || e.parentElement).innerText.trim().slice(0, 25)]; })
  .filter(([w, h]) => w < 24 || h < 24)"""
CASELLE_PICCOLE = []
# P1-12: il chip attivo con OGNI accento dell'app e nei due temi (la misura del 19/12: 7 casi su 16 sotto 4,5:1, peggiore 4,17)
CHIP = """() => { const m = document.querySelector('main'); const c = document.createElement('div'); c.id = 'a11y-chip';
  c.innerHTML = '<div class="chips"><button class="chip attivo">Automatico</button><button class="chip">50 min</button></div>'; m.prepend(c); }"""
CONOSCIUTI = {}   # schermata/tema → numero, stampato per aggiornare i tetti

with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={'width': 360, 'height': 740}, bypass_csp=True); ctx.add_init_script(TAG)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => (Studio.pkPiani().length > 0)")
    pg.evaluate("""() => { const g = ymd(oggi());
      Stato.salva({ id: 'a11y-e1', type: 'evento', updatedAt: 0, titolo: 'Lezione di psicologia', inizio: g + 'T10:00', fine: g + 'T12:00', tuttoIlGiorno: false, luogo: 'Aula 3' }, true);
      Stato.salva({ id: 'a11y-t1', type: 'task', updatedAt: 0, titolo: 'Comprare il libro', fatto: false, scadenza: g }, true);
      Stato.salva({ id: 'a11y-x1', type: 'esame', updatedAt: 0, nome: 'Appello passato', data: ymd(new Date(Date.now() - 9 * 864e5)) }, true);
      Appunti.salva({ id: 'a11y-a1', type: 'appunto', updatedAt: 0, titolo: 'Neurotrasmettitori', testo: 'Dopamina, serotonina', creato: g }); }""")
    tot_c = tot_b = 0
    for tema in ('chiaro', 'scuro'):
        pg.evaluate("t => { const i = imp(); i.tema = t; applicaTema(); }", tema)
        for nome, js, radice in SCHERMATE:
            pg.evaluate(PULISCI); pg.evaluate(js)
            pg.wait_for_function("() => (document.querySelector('main') && document.querySelector('main').innerText.trim().length > 20 && document.getAnimations().every(a => a.playState !== 'running'))", timeout=10000)
            if radice: pg.wait_for_selector(radice, timeout=8000)
            r = pg.evaluate(AUDIT, radice)
            if r.get('errore'): ok(False, '%s/%s: %s' % (tema, nome, r['errore'])); continue
            c = len(r['contrasto']); b = len([x for x in r['bersagli'] if not x['spaziato'] and not x['inline']])
            tot_c += c; tot_b += b; CONOSCIUTI['%s/%s' % (tema, nome)] = (c, b)
            cb = pg.evaluate(CASELLE, radice); CASELLE_PICCOLE.extend('%s/%s: %s' % (tema, nome, x) for x in cb)
            ok(not r['overflowX'], '%s/%s: niente scorrimento orizzontale a 360 px (largo %d)' % (tema, nome, r['scrollW']))
            if c: print('        contrasto %s/%s: %s' % (tema, nome, '; '.join('%s «%s» %.2f<%.1f' % (x['el'], x['testo'], x['r'], x['soglia']) for x in r['contrasto'][:3])))
    ok(not CASELLE_PICCOLE, 'caselle di spunta e radio < 24 px: %d %s' % (len(CASELLE_PICCOLE), '; '.join(CASELLE_PICCOLE[:4])))
    chip_bassi = []
    pg.evaluate(PULISCI); pg.evaluate("vai('oggi')")
    for tema in ('chiaro', 'scuro'):
        for acc in pg.evaluate('ACCENTI'):
            pg.evaluate("([t, a]) => { const i = imp(); i.tema = t; i.accento = a; applicaTema(); document.getElementById('a11y-chip')?.remove(); }", [tema, acc])
            pg.evaluate(CHIP); r = pg.evaluate(AUDIT, '#a11y-chip')
            chip_bassi += ['%s %s «%s» %.2f' % (tema, acc, x['testo'], x['r']) for x in r['contrasto']]
    pg.evaluate("() => { document.getElementById('a11y-chip')?.remove(); const i = imp(); delete i.accento; i.tema = 'chiaro'; applicaTema(); }")
    ok(not chip_bassi, 'chip attivo e non attivo ≥ 4,5:1 con gli 8 accenti nei due temi: %d sotto %s' % (len(chip_bassi), '; '.join(chip_bassi[:4])))
    raggiunti, senza = 0, []
    for nome, js, radice in SCHERMATE:
        pg.evaluate(PULISCI); pg.evaluate(js)
        pg.wait_for_function("() => (document.querySelector('main') && document.getAnimations().every(a => a.playState !== 'running'))", timeout=10000)
        if radice: pg.wait_for_selector(radice, timeout=8000)
        pg.evaluate("document.activeElement && document.activeElement.blur && document.activeElement.blur()")
        visti = set()
        for _ in range(70):
            pg.keyboard.press('Tab'); r = pg.evaluate(SONDA_FUOCO)
            if not r or (r['el'] + r['testo']) in visti: continue
            visti.add(r['el'] + r['testo']); raggiunti += 1
            if not r['anello']: senza.append('%s: %s «%s»' % (nome, r['el'], r['testo']))
    ok(raggiunti >= 200, 'Tab raggiunge gli elementi delle 9 schermate (%d, misurati 239 il 13/12)' % raggiunti)
    ok(len(senza) <= TETTO_FUOCO, 'elementi raggiunti con Tab senza anello di focus: %d, tetto %d %s' % (len(senza), TETTO_FUOCO, '; '.join(senza[:5])))
    pg.evaluate(PULISCI)
    print('        totale: contrasto %d, bersagli piccoli e vicini %d' % (tot_c, tot_b))
    if TETTO_CONTRASTO >= 0: ok(tot_c <= TETTO_CONTRASTO, 'testo sotto il contrasto AA (colori calcolati): %d, tetto %d (cricchetto U-024)' % (tot_c, TETTO_CONTRASTO))
    if TETTO_BERSAGLI >= 0: ok(tot_b <= TETTO_BERSAGLI, 'bersagli < 24 px non distanziati: %d, tetto %d' % (tot_b, TETTO_BERSAGLI))
    br.close()

print('TUTTO OK' if not err else '%d FAIL' % len(err))
