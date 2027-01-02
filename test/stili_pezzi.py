"""N147 (02/01/2027, foto dell'utente dall'iPad): gli stili di un pezzo a richiesta restano nella pagina fino al ricaricamento, quindi una schermata deve apparire uguale
qualunque altra si sia aperta prima. Non lo era: la scala L1–L4 dopo le Impostazioni, le Impostazioni dopo la scala, la Biblioteca dopo il Calendario, i tasti toccati dopo Wind,
le icone dei tasti aperti dopo «Scegli argomenti». A 360 e a 1180 px:
- T1 le stesse schermate aperte davvero una dopo l'altra, nei due versi: stili calcolati identici, elemento per elemento, ::before e ::after compresi;
- T2 undici schermate, con gli stili di TUTTI gli altri pezzi aggiunti dopo o prima dei loro: identiche; e gli stili comuni stanno sempre prima di quelli del pezzo (a parità di peso vince l'ultimo);
- T3 gli stati, che una foto ferma non vede: riga a fuoco (il tocco la lascia così) e tasto aperto, con e senza gli altri stili.
Gli stili degli altri pezzi si leggono dai sorgenti, come in cricchetto_stili.py. Rete chiusa, dati finti."""
from playwright.sync_api import sync_playwright
import glob, os
from comune import servi, ruolo_url, chiudi_rete
from comune_ricalcola import CREA
from cricchetto_stili import stili
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'); srv, BASE = servi(); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
    if not c: err.append(m)
FOGLI = [x for x in ([os.path.basename(f), stili(open(f, encoding='utf-8').read())[0].replace('\\\\', '\\')] for f in sorted(glob.glob(SRC + '/**/*.ts', recursive=True))) if x[1]]
FIRMA = r"""q => { const s = (e, p) => { const c = getComputedStyle(e, p); if (p && (c.content === 'none' || c.content === 'normal')) return {}; const o = {}; for (const k of PROP) o[k] = c[k];
    if (!p) { delete o.margin; o.x = e.offsetLeft; o.y = e.offsetTop; } return o; };   // un margine «auto» Chromium lo dice 0 o 55 px a parità di posto: conta dove sta l'elemento
  return [...document.querySelectorAll(q)].flatMap(r => [r, ...r.querySelectorAll('*')]).filter(e => e.getClientRects().length).map(e => [e.tagName.toLowerCase() + '.' + (e.getAttribute('class') || '').replaceAll(' ', '.') + ' «' + (e.textContent || '').slice(0, 20) + '»', s(e), s(e, '::before'), s(e, '::after')]); }"""
AVVIO = """() => { window.PROP = ['display', 'position', 'padding', 'margin', 'overflow', 'border', 'borderRadius', 'backgroundColor', 'boxShadow', 'color', 'font', 'gap', 'minHeight', 'minWidth', 'maxWidth', 'width', 'height', 'left', 'top', 'bottom', 'textAlign', 'alignItems', 'justifyContent', 'flex', 'flexWrap', 'gridTemplateColumns', 'zIndex', 'opacity', 'content', 'transform', 'outline', 'stroke', 'fill', 'overflowWrap', 'hyphens', 'fontVariantNumeric'];
  localStorage.setItem('imc-rami', '1'); Stato.salva({ id: 'mat-BIO', type: 'materia', codice: 'BIO', nome: 'Biologia', updatedAt: 0 }); Stato.salva({ id: 'l-1', type: 'libro', updatedAt: 0, nome: 'Biologia generale', materia: 'Biologia', fonte: 'auto', mappa: null, pdf: [{ id: 'd-1', nome: 'B.pdf', pagine: 200 }] });
  Stato.salva({ id: 'ev-1', type: 'evento', updatedAt: 0, titolo: 'Visita', inizio: ymd(oggi()) + 'T10:00', fine: ymd(oggi()) + 'T11:00', tuttoIlGiorno: false, categoriaId: '' }); }"""
# gli stili dei pezzi che la schermata non ha già: dopo i suoi, prima dei suoi, o nessuno
METTI = """([fogli, dove]) => { document.querySelectorAll('style[data-altro]').forEach(x => x.remove()); if (!dove) return 0; const liscio = t => t.replace(/\\s+/g, ' ').trim(), ci = new Set([...document.querySelectorAll('style')].map(s => liscio(s.textContent))), primo = document.head.querySelector('style'); let n = 0;
  for (const [f, t] of fogli) if (!ci.has(liscio(t))) { const e = document.createElement('style'); e.dataset.altro = f; e.textContent = t; if (dove === 'dopo') document.head.append(e); else document.head.insertBefore(e, primo); n++; } return n; }"""
ORDINE = """fogli => { const liscio = t => t.replace(/\\s+/g, ' ').trim(); return [...document.querySelectorAll('style')].map(s => fogli.find(f => liscio(f[1]) === liscio(s.textContent))?.[0]).filter(Boolean); }"""
# in «Dati e copie» lo spazio si misura dopo il disegno: «Misuro…» è una riga (pagina alta 529 px), la misura due (546), e solo allora arriva l'interruttore «Registrazioni su Drive». Con la CI lenta
# la prima foto veniva prima e le altre dopo (02/01, run 53304558224): la misura è un dato finto fisso e FERMA aspetta che ogni riga abbia il suo comando
SPAZIO = "navigator.storage.estimate = async () => ({ usage: 2e5, quota: 10.7e9 });"
FERMA = """async () => { let u = '', f = 0; const t0 = performance.now(); while (f < 5) { if (performance.now() - t0 > 8000) throw new Error('la schermata non si ferma'); await new Promise(r => setTimeout(r, 50)); const x = location.hash + document.body.innerText.length + '|' + document.querySelectorAll('*').length; f = x === u && !document.querySelector('.scheletro') && [...document.querySelectorAll('.rm-im .widget-riga')].every(e => e.querySelector('input, button')) ? f + 1 : 0; u = x; } document.activeElement?.blur(); }"""
SCALA = """() => { const v = P().giorni.flatMap(g => g.voci).find(x => !x.isRipassoFSRS); RamiPezzi.metti('studio', ['v|' + P().id + '|' + v.k]); UI.scheda = 'studio'; UI.studioVista = 'piano'; UI.pianoScorso = true; disegna(); }"""
IMP = "() => { RamiPezzi.metti('altro', [%s]); vai('altro'); }"
VISTE = [('scala', SCALA, '.rm-sc'), *[('Impostazioni' + (' › ' + x if x else ''), IMP % ("'%s'" % x if x else ''), '.rm-im') for x in ('', 'asp', 'dati', 'cal', 'studio', 'ai')],
         ('Biblioteca', "() => vai('biblioteca')", '.rm-bi'), ('Calendario', "() => { RamiPezzi.metti('cal', []); vai('cal', 'settimana'); }", '.rm-ca'), ('Wind', "() => vai('wind')", '.rm-w'), ('Home', "() => { RamiPezzi.metti('oggi', ['oggi']); vai('oggi'); }", '.rm')]
TUTTO = 'main, .testata, .tabbar'
def diff(a, b):
    o = ['elementi %d → %d' % (len(a), len(b))] if len(a) != len(b) else []
    return o + ['%s%s %s' % (x[0], ('', '', '::before', '::after')[i], {k: (x[i].get(k), y[i].get(k)) for k in {**x[i], **y[i]} if x[i].get(k) != y[i].get(k)}) for x, y in zip(a, b) for i in (1, 2, 3) if x[i] != y[i]]
with sync_playwright() as p:
    b = p.chromium.launch()
    def pagina(w, hh):
        c = b.new_context(bypass_csp=True, viewport={'width': w, 'height': hh}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce', has_touch=True); chiudi_rete(c, forza=True); c.add_init_script(SPAZIO)
        g = c.new_page(); g.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); g.clock.set_fixed_time('2027-01-11T08:00:00+01:00'); g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar')
        g.evaluate(CREA, ['BIO', 'Biologia', 4, 30, {}, 'ai-r1']); g.evaluate(AVVIO); g.evaluate("() => caricaChunk('rami.js', () => typeof Rami !== 'undefined')"); return g
    def apri(g, v): g.evaluate(v[1]); g.wait_for_selector('main ' + v[2]); g.evaluate(FERMA); return g.evaluate(FIRMA, TUTTO)
    for w, hh in ((360, 780), (1180, 820)):
        sole = {}; male = {}; messi = []
        for v in VISTE:   # T2
            g = pagina(w, hh); a = sole[v[0]] = apri(g, v); messi.append(len(a)); ord_ = g.evaluate(ORDINE, FOGLI)
            if ord_[:2] != ['07-rami1pezzi.ts', '07-rami3giorno.ts']: male[v[0] + ', ordine'] = ord_
            for dove in ('dopo', 'prima'):
                n = g.evaluate(METTI, [FOGLI, dove]); d = diff(a, g.evaluate(FIRMA, TUTTO)); assert n >= 5, (v[0], n)
                if d: male['%s, stili messi %s' % (v[0], dove)] = [len(d), d[:2]]
            g.evaluate(METTI, [FOGLI, '']); assert not diff(a, g.evaluate(FIRMA, TUTTO)), 'la schermata si muove da sola: ' + v[0]; g.context.close()
        ok(min(messi) > 30 and not male, 'T2 %d px: %d schermate uguali con e senza gli stili degli altri pezzi' % (w, len(VISTE)), male or messi)
        male = {}   # T1: aperte davvero
        for giro in (VISTE + VISTE, VISTE[::-1] + VISTE[::-1]):
            g = pagina(w, hh)
            for i, v in enumerate(giro):
                d = diff(sole[v[0]], apri(g, v))
                if d: male['%s, %d aperte prima' % (v[0], i)] = [len(d), d[:2]]
            g.context.close()
        ok(not male, 'T1 %d px: tutte uguali aperte una dopo l’altra, nei due versi' % w, male)
        g = pagina(w, hh); male = {}   # T3
        for v, q in ((VISTE[7], 'main button.rm-rg'), (VISTE[8], 'main button.rm-rg'), (VISTE[10], '.testata button:has(.ico), .testata .btn-ico')):
            g.evaluate(METTI, [FOGLI, '']); apri(g, v); assert g.locator(q).count(), (v[0], q)
            g.evaluate("""q => { const e = [...document.querySelectorAll(q)].find(x => x.offsetParent); e.addEventListener('click', x => { x.stopImmediatePropagation(); x.preventDefault(); }, true); e.dataset.prova = '1'; if (!e.querySelector(':scope > .ico')) e.append(h('span.ico')); }""", q); g.locator('[data-prova]').tap()
            g.evaluate("() => { const e = document.querySelector('[data-prova]'); e.setAttribute('aria-expanded', 'true'); e.focus(); }"); a = g.evaluate(FIRMA, '[data-prova]')
            for dove in ('dopo', 'prima'):
                g.evaluate(METTI, [FOGLI, dove]); d = diff(a, g.evaluate(FIRMA, '[data-prova]'))
                if d: male['%s, stili messi %s' % (v[0], dove)] = d[:2]
            assert g.evaluate("() => document.activeElement === document.querySelector('[data-prova]')"), v[0]
        ok(not male, 'T3 %d px: tasto toccato e tasto aperto uguali con e senza gli altri stili' % w, male); g.context.close()
    b.close()
srv.shutdown(); print('\n%s' % ('ROSSO: %s' % err if err else 'TUTTO OK')); raise SystemExit(1 if err else 0)
