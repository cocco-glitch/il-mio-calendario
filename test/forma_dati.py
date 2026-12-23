"""R1 (23/12/2026): una sola porta per i dati. Ogni record passa dallo stesso controllo di forma all'apertura, in ogni unione e a ogni salvataggio (FORMA_REC e riparaRec, 03-modello.ts).
- A: un record valido per ognuno dei tipi (forma_base.js, dati inventati); ogni campo, anche annidato, rovinato in 6 modi: nessuna schermata cade.
- B: un salvataggio con dati rotti non entra: resta la versione di prima, qui e sul disco, e lo si dice.
- C: ciò che va da parte non si perde (identico nel backup, anche dopo la riapertura senza Drive) e si dice una volta sola.
- D: i dati sani non cambiano di una virgola.
Uso: python3 test/forma_dati.py"""
import json, os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
QUI = os.path.dirname(os.path.abspath(__file__))
srv, base = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist')); URL = ruolo_url(base + 'index.html', 'ospite'); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
SPIA = """() => { const E = window.__E = [], r = Registro.errore, dove = e => String(e && e.stack || '').split('\\n').slice(1, 3).map(s => (s.match(/at (\\S+)/) || [])[1]).join('<');
  Registro.errore = (d, e, ...x) => { if (d !== 'dati') E.push(d + ': ' + ((e && e.message) || e) + ' ' + dove(e)); return r(d, e, ...x); };
  addEventListener('error', e => E.push('pagina: ' + e.message + ' ' + dove(e.error))); addEventListener('unhandledrejection', e => E.push('promessa: ' + (e.reason && e.reason.message || e.reason))); }"""
# tutte le copie rovinate insieme ai dati sani: `modo` = come si rovina ogni campo, a ogni profondità
GIRO = """async ([base, modo]) => { const E = window.__E; E.length = 0; document.querySelectorAll('.foglio-sfondo,.aiuto').forEach(x => x.remove()); const cp = x => JSON.parse(JSON.stringify(x)), VAL = { nullo: null, numero: 7, testo: 'zz', lista: [null, 7], oggetto: { x: 1 } }, l = cp(base); let n = 0;
  const strade = (o, via, d) => { if (!o || typeof o !== 'object') return []; const out = []; for (const k of Array.isArray(o) ? (o.length ? [0] : []) : Object.keys(o)) { if (!d && ['id', 'type', 'updatedAt'].includes(k)) continue; out.push([...via, k]); if (d < 5) out.push(...strade(o[k], [...via, k], d + 1)); } return out; };
  if (modo) for (const r of base) if (r.type !== 'impostazioni') for (const via of strade(r, [], 0)) { const c = cp(r), u = via[via.length - 1], o = via.slice(0, -1).reduce((x, k) => x[k], c); c.id = r.id + '-' + n++; if (c.contenuto && c.contenuto.id) c.contenuto.id += '-' + n; if (modo !== 'manca') o[u] = cp(VAL[modo]); else if (Array.isArray(o)) o.splice(u, 1); else delete o[u]; l.push(c); }
  Stato.rec.clear(); Stato.unisci(l); const viste = [['oggi'], ['cal', 'mese'], ['cal', 'settimana'], ['cal', 'giorno'], ['cal', 'agenda'], ['studio', 'piano'], ['studio', 'carte'], ['studio', 'errori'], ['studio', 'esami'], ['studio', 'schede'], ['studio', 'materiali'], ['progressi', 'ora'], ['progressi', 'esami'], ['biblioteca'], ['appunti'], ['task'], ['altro'], ['altro', 'aspetto'], ['altro', 'dati'], ['altro', 'studio'], ['altro', 'calendario'], ['cerca']];
  for (const [s, v] of viste) { const i = E.length; try { if (s === 'cal') vai('cal', v); else if (s === 'studio') vaiStudio(v); else { if (s === 'altro') UI.altroSez = v || null; if (s === 'progressi') UI.progVista = v; vai(s); } } catch (e) { E.push('getta: ' + e.message + ' ' + String(e.stack).split('\\n')[1]); }
    for (let k = 0; k < 2; k++) await new Promise(r => requestAnimationFrame(() => setTimeout(r))); for (let j = i; j < E.length; j++) E[j] = s + '/' + (v || '') + ' ' + E[j]; }
  return [n, [...new Set(E)]]; }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    def apri(ctx=None):
        c = ctx or b.new_context(viewport={'width': 390, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', accept_downloads=True); c.route('https://**/*', lambda r: r.abort()); g = c.new_page(); g.set_default_timeout(20000); g.goto(URL); g.wait_for_selector('.tabbar'); return g
    print('A · ogni campo rovinato'); tot = 0
    for modo in ('', 'manca', 'nullo', 'numero', 'testo', 'lista', 'oggetto'):
        g = apri(); g.evaluate("async () => { await caricaMotoreStudio(); await caricaStrumentiQuiz(); }"); g.evaluate(SPIA); recs = g.evaluate(open(os.path.join(QUI, 'forma_base.js'), encoding='utf8').read())
        if not modo: print('     ', len(recs), 'tipi e record sani')
        n, e = g.evaluate(GIRO, [recs, modo]); tot += n; ok(not e, '%s: %d copie, nessuna schermata cade %s' % (modo or 'dati sani', n, e[:4])); g.context.close()
    print('     ', tot, 'record rovinati')
    print('B · salvataggi rotti'); g = apri(); g.evaluate("async () => { await Stato.salva({ id: 'e', type: 'esame', updatedAt: 0, nome: 'Fisica', data: '2027-01-11' }); }")
    g.evaluate("async () => { const r = Stato.prendi('e'); r.data = undefined; await Stato.salva(r); }")   # lo stesso oggetto della memoria, come fa l'app
    ok(g.evaluate("() => Stato.prendi('e')?.data") == '2027-01-11' and g.evaluate("async () => (await DB.apri()).find(r => r.id === 'e').data") == '2027-01-11', 'esame salvato senza data: resta la versione di prima, qui e sul disco')
    ok('Modifica non salvata' in g.inner_text('body'), 'e si dice'); g.context.close()
    print('C · da parte, non persi'); g = apri(); ROTTI = [{'id': 'm-r', 'type': 'mappa', 'updatedAt': 5, 'titolo': 7, 'nodi': 'zz', 'extra': [1, None]}, {'id': 'e-r', 'type': 'evento', 'updatedAt': 5, 'titolo': 'Visita', 'inizio': 3}]
    g.evaluate('l => { Stato.unisci(l); }', ROTTI); g.get_by_text('Ho messo da parte 2 dati illeggibili').first.wait_for(); g.evaluate('() => Stato.scritto()'); UGUALI = "() => Stato.esportaTutto().filter(r => /-r$/.test(r.id)).sort((a, b) => a.id < b.id ? 1 : -1)"
    ok(g.evaluate(UGUALI) == ROTTI, 'nel backup sono identici a come erano arrivati'); ok(g.evaluate("() => Registro.errori().filter(x => /messo da parte/.test(JSON.stringify(x))).length") == 2, 'in Problemi tecnici c\'è quale campo non va')
    h = apri(g.context); ok(h.evaluate(UGUALI) == ROTTI, 'ci sono ancora dopo la riapertura, senza Drive'); h.evaluate("() => new Promise(r => { const t = setInterval(() => { if (performance.now() > 3500) { clearInterval(t); r(); } }, 50); })")
    ok('messo da parte' not in h.inner_text('body'), 'alla riapertura non si ripete l\'avviso'); g.context.close()
    print('D · dati sani'); g = apri(); d = g.evaluate("b => b.map(r => { const x = JSON.stringify(r), y = JSON.stringify(riparaRec(JSON.parse(x))); return x === y ? '' : r.type; }).filter(Boolean)", recs); ok(not d, 'nessun record sano cambia %s' % d); g.context.close(); b.close()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
