"""M4 (23/12/2026): la taratura del ricordo nell'app. Conti e soglie: test/taratura.mjs. Qui: non si accende da sola, «Usa i miei tempi» cambia i giorni
dal prossimo ripasso senza toccare la memoria salvata né le scadenze, «Torna ai tempi medi» rimette tutto com'era, «Non ora» non insiste.
Uso: python3 test/taratura_ricordo.py [cartella foto]"""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete, FERMO
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
# studente inventato che dimentica 2 volte più in fretta della media; l'ultimo ripasso è di ieri o prima
METTI = """([n, q]) => { let a = 11; const rnd = () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const carte = []; let g = 0, utili = 0; while (utili < n) { g++; if (rnd() < .35) continue; for (let j = 0; j < 8; j++) carte.push({ st: null, u: 0, due: g, log: [] });
    for (const c of carte) { if (c.due > g || utili >= n) continue; const t = c.st ? g - c.u : 0, v = rnd() < (c.st ? Fsrs.recuperabilita(t, c.st.s * q) : .8) ? 3 : 1; if (c.st && t > 0) utili++; c.log.push([g, v]); c.st = Fsrs.passo(c.st, v, t); c.u = g; c.due = g + (v === 1 ? 1 : Fsrs.intervallo(c.st.s, .9)); } }
  const giorno = x => { const d = new Date(); d.setHours(12); d.setDate(d.getDate() - 1 - g + x); return ymd(d); }; Stato.salva({ id: 'mz-t', type: 'mazzo', updatedAt: 0, nome: 'Prova' }, true);
  carte.filter(c => c.st).forEach((c, k) => { Stato.salva({ id: 'cr-t' + k, type: 'carta', updatedAt: 0, mazzo: 'mz-t', tipo: 'base', f: 'Domanda ' + k, r: 'Risposta ' + k }, true);
    Stato.salva({ id: Carte.mem ? 'mem-cr-cr-t' + k : '', type: 'memoria', updatedAt: 0, er: 'carta:cr-t' + k, d: c.st.d, s: c.st.s, due: giorno(c.due), ultimo: giorno(c.u), n: c.log.length, lapsi: 0, log: c.log.map(x => [giorno(x[0]), x[1]]) }, true); });
  document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); vaiStudio('carte'); return Carte.voci().filter(v => Carte.mem(v)).length; }"""
FOTO_MEM = "() => JSON.stringify(Stato.tutti('memoria').map(m => [m.id, m.s, m.d, m.due, m.log.length]).sort())"
ANTE = "() => { const v = Carte.voci().filter(v => Carte.mem(v)).sort((a, b) => Carte.mem(b).s - Carte.mem(a).s)[0]; return Carte.anteprima(v); }"
with sync_playwright() as p:
    b = p.chromium.launch(); foto = sys.argv[1] if len(sys.argv) > 1 else ''
    def pagina(n, w=360, h=780, scala=1, tema='light', q=.5):
        c = b.new_context(viewport={'width': w, 'height': h}, color_scheme=tema, service_workers='block', locale='it-IT', timezone_id='Europe/Rome'); chiudi_rete(c, forza=True); g = c.new_page(); g.set_default_timeout(15000)
        g.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); g.goto(ruolo_url(BASE + 'index.html', 'owner')); g.wait_for_selector('.tabbar'); g.evaluate("s => document.documentElement.style.setProperty('--scala', String(s))", scala)
        ok(g.evaluate(METTI, [n, q]) > 20, '%d ripassi inventati' % n); g.wait_for_selector('.taratura'); return g
    def scatta(g, nome):
        if foto: g.locator('.taratura').scroll_into_view_if_needed(); g.wait_for_function(FERMO); g.screenshot(path='%s/tar_%s.png' % (foto, nome))
    g = pagina(130); t = g.inner_text('.taratura'); ok('130 risposte utili su 400' in t and g.locator('.taratura button').count() == 0, 'pochi ripassi: dice quanti mancano (%s)' % t); scatta(g, 'pochi'); g.context.close()
    g = pagina(1000, q=1); g.evaluate("() => { const i = imp(); i.taratura = { k: .6, n: 400 }; Stato.salva(i); disegna(); }"); g.wait_for_selector('.taratura h2'); t = g.inner_text('.taratura'); ok('Ora i tuoi ripassi sono nella media' in t and 'Torna ai tempi medi' in t, 'accesa ma non serve più: lo dice (%s)' % t[:60]); g.context.close()
    g = pagina(1000); r = g.evaluate("""() => { const i = imp(), v = i.taratura, l = [-1, {}, '2', 9, null].map(k => { i.taratura = { k, n: 400 }; try { return Taratura.riga(false).textContent; } catch (e) { return 'ERRORE ' + e.message; } }); i.taratura = v; return l; }"""); ok(not any('ERRORE' in x or 'volte quelli' in x for x in r), 'taratura salvata rovinata: vale come spenta'); g.context.close()
    g = pagina(1000); prima, mem = g.evaluate(ANTE), g.evaluate(FOTO_MEM)
    ok('Dimentichi un po’ prima' in g.inner_text('.taratura') and g.evaluate("imp().taratura === undefined"), 'propone, non accende'); scatta(g, 'proposta')
    ok(g.evaluate("document.documentElement.scrollWidth") <= 360, 'a 360 px niente fuori')
    g.locator('.taratura button', has_text='Usa i miei tempi').click(); g.wait_for_selector('.taratura:has-text("Ripassi con i tuoi tempi")'); k, dopo = g.evaluate("imp().taratura.k"), g.evaluate(ANTE)
    ok(.5 <= k < .8 and dopo[2] < prima[2] * .85, 'accesa: k %s, la carta più solida torna dopo %d giorni invece di %d' % (k, dopo[2], prima[2])); scatta(g, 'accesa')
    ok(g.evaluate(FOTO_MEM) == mem, 'memoria salvata e scadenze identiche')
    x = g.evaluate("""() => { const v = Carte.voci().filter(v => Carte.mem(v)).sort((a, b) => Carte.mem(b).s - Carte.mem(a).s)[0], m0 = { ...Carte.mem(v) }, att = Carte.anteprima(v)[2], t = Math.round((Date.parse(ymd(new Date())) - Date.parse(m0.ultimo)) / 864e5), s = Fsrs.passo({ d: m0.d, s: m0.s }, 3, t).s;
      Carte.valuta(v, 3); const m = Carte.mem(v); return [Math.abs(m.s - s) < 1e-9, Math.round((Date.parse(m.due) - Date.parse(m.ultimo)) / 864e5), att]; }""")
    ok(x[0] and x[1] == x[2], 'dopo un ripasso: stabilità salvata senza k, scadenza come sul tasto (%s)' % x)
    g.locator('.taratura button', has_text='Torna ai tempi medi').click(); g.wait_for_function("() => !imp().taratura.k"); g.wait_for_selector('.taratura:has-text("Li hai scelti tu")'); ok(g.locator('.taratura button').all_inner_texts() == ['Usa i miei tempi'], 'tornato indietro: non insiste, ma si può ripensarci'); g.context.close()
    g = pagina(1000, 360, 780, 1.25, 'dark'); scatta(g, 'grande'); ok(g.evaluate("document.documentElement.scrollWidth") <= 360, 'testo 1,25: niente fuori'); g.locator('.taratura button', has_text='Non ora').click(); g.wait_for_function("() => imp().taratura && imp().taratura.no"); g.wait_for_selector('.taratura')
    ok(g.locator('.taratura button').all_inner_texts() == ['Usa i miei tempi'] and 'Li hai scelti tu' in g.inner_text('.taratura') and g.evaluate("Carte.forza(10)") == 10, '«Non ora»: resta com’è, non insiste e non dice che il motivo non c’è')
    r = g.evaluate("""() => { const v = Taratura.riga(false).querySelectorAll('button').length, i = imp(), n = i.taratura.no; const con = no => { i.taratura = { no }; return Taratura.riga(false).querySelectorAll('button').length; }; const x = [v, con(Math.round(n / 1.4)), con(Math.round(n / 1.6))]; i.taratura = { no: n }; return x; }"""); ok(r == [1, 1, 2], 'dopo «Non ora» ripropone solo con metà ripassi in più (%s)' % r)
    ok(g.evaluate("() => { const i = imp(); return [null, 0, -1, 9, 'x', NaN].map(k => { i.taratura = { k }; return Carte.forza(10); }).every(x => x === 10); }"), 'un valore rovinato non cambia i giorni'); g.context.close(); b.close()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
