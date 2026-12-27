"""26/12/2026 (6g.1.be): Drive che non risponde. Prima una richiesta senza limite restava appesa per sempre: la sincronizzazione restava su «Sincronizzo…» finché non si ricaricava, «Esci e cancella» non diceva niente.
Le prove G1-G19 e le soglie sono in docs/architettura/drive-muto.md, scritte prima del codice: 0 modifiche perse, 0 doppioni, 0 richieste vive interrotte. Drive finto, dati inventati.
I tempi sono accelerati 20 volte (VERI=1: coi limiti veri, solo G1 e G13, salvo la copia lenta; dura circa 8 minuti). I secondi scritti sono quelli per chi usa l'app. GIRI=30 per i casi a istanti casuali (qui 3).
G10 (cambio account), G12 (PDF del lettore) e G19 sono in fondo. Uso: python3 test/drive_muto.py [G1 G2 … | tutte]; senza niente il primo terzo, gli altri due in drive_muto_dati.py e drive_muto_uscita.py"""
import json, os, random, sys
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import MAIL, Drive, a_mano, crea, dispositivo, tutto_su, vede
import base64, hashlib, re, drive_finto
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'audio_interrotto.py'), encoding='utf-8') as x: q = x.read()
GIS = drive_finto.GIS; exec(q[q.index('GIS = GIS.replace('):q.index('N = 3; BYTE')]); drive_finto.GIS = GIS   # le registrazioni coi loro byte: il Drive finto di audio_interrotto.py
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
K = 1 if os.environ.get('VERI') else 20; GIRI = int(os.environ.get('GIRI') or 3); GRUPPI = {'drive_muto': ['G1', 'G2', 'G3', 'G4', 'G16', 'G17'], 'drive_muto_dati': ['G5', 'G6', 'G7', 'G8', 'G9', 'G10', 'G11', 'G18', 'G19'], 'drive_muto_uscita': ['G12', 'G13', 'G14', 'G15']}   # tre file, per la CI: le stesse prove in tre gruppi
SOLO = sys.argv[1:] or (['G1', 'G13'] if K == 1 else GRUPPI[globals().get('GRUPPO', 'drive_muto')]); SOLO = [] if SOLO == ['tutte'] else SOLO
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → ' + str(d)[:400]), flush=True)
    if not c: err.append(m)
# La rete: ogni regola dice quali richieste tocca (m, u), quante volte (n) e come: muto = mai una risposta; persa = Drive la riceve, la risposta no; tardi = Drive la riceve dopo `ms`;
# lenta = la risposta arriva dopo `ms`, viva; goccia = a pezzi, uno ogni `ogni` ms; meta = come goccia, ma a metà si ferma. __sosp = telefono in tasca (timer fermi), __lento = pagina nascosta (un battito ogni 6)
RETE = """k => { const K0 = k, st = window.setTimeout, si = window.setInterval, coda = [], poi = f => (...a) => { if (window.__sosp) { if (!coda.includes(f)) coda.push(f); } else f(...a); };
 window.setTimeout = (f, ms, ...a) => typeof f === 'function' && ms > 1500 ? st(poi(f), ms / k, ...a) : st(f, ms, ...a);
 window.setInterval = (f, ms, ...a) => { if (ms <= 1500) return si(f, ms, ...a); let j = 0; const g = poi(f); return si(() => { if (!window.__lento || !(++j % 6)) g(); }, ms / k); };
 window.__riprende = () => { window.__sosp = 0; coda.splice(0).forEach(f => f()); };
 AbortSignal.timeout = ms => { const c = new AbortController(); st(() => c.abort(new DOMException('', 'TimeoutError')), ms / k); return c.signal; };
 const t0 = performance.now(), T = window.__T = () => Math.round((performance.now() - t0) * k / 100) / 10; window.__regole = []; window.__log = []; window.__avvisi = [];
 new MutationObserver(l => l.forEach(m => m.addedNodes.forEach(n => n.dataset?.testo && __avvisi.push([T(), n.dataset.testo])))).observe(document.body, { childList: true, subtree: true });
 const v = window.fetch; window.fetch = async (u, o = {}) => { const s = String(u), m = o.method || 'GET'; if (!s.includes('googleapis')) return v(u, o);
  // caricamenti a riprese (PDF): come Drive vero, un indirizzo per caricamento; finito, risponde sempre lo stesso file, e la ricerca per impronta e l'elenco di «Biblioteca app» (R49) lo trovano
  const P = JSON.parse(sessionStorage.pdfs || '{}'), salvaP = () => { sessionStorage.pdfs = JSON.stringify(P); sessionStorage.pdf = Object.values(P).filter(x => x.id).length; }, J = x => new Response(JSON.stringify(x), { headers: { 'content-type': 'application/json' } }), up = /upload_id=(\w+)/.exec(s)?.[1], cerca = /imcHash' and value='(\w+)'/.exec(decodeURIComponent(s.replace(/\+/g, ' ')))?.[1];
  const ripresa = s.includes('incompleteSearch') ? async () => J({ files: Object.values(P).filter(x => x.id).map(x => ({ id: x.id, sha256Checksum: x.h })) }) : cerca ? async () => J({ files: Object.values(P).filter(x => x.id && x.h === cerca).map(x => ({ id: x.id, sha256Checksum: x.h })) }) : s.includes('uploadType=resumable') && (async () => { if (!up) { const n = 'u' + (Object.keys(P).length + 1); P[n] = { h: JSON.parse(o.body).appProperties.imcHash }; salvaP(); return new Response('', { headers: { Location: s + '&upload_id=' + n } }); } if (!P[up].id) { if (/\*\//.test(o.headers['Content-Range'])) return new Response('', { status: 308 }); P[up].id = 'pdf-' + up; salvaP(); } return J({ id: P[up].id }); });
  const r = __regole.find(x => (!x.m || x.m === m) && (!x.u || s.includes(x.u)) && !(x.salta-- > 0) && (x.n === undefined || x.n-- > 0)), l = { m, u: decodeURIComponent(s.slice(26, 190)), da: T() }, g = o.signal, solo = { ...o, signal: undefined }; __log.push(l);
  const appesa = () => new Promise((_, ko) => { const f = () => { l.scade = T(); ko(g.reason); }; if (g?.aborted) f(); else g?.addEventListener('abort', f); });
  if (!r) { const x = await (ripresa ? ripresa() : v(u, solo)); l.fine = T(); return x; }
  if (r.come === 'muto') return appesa(); if (r.come === 'persa') { await (ripresa ? ripresa() : v(u, solo)); l.arriva = T(); return appesa(); } if (r.come === 'tardi') { st(() => (ripresa ? ripresa() : v(u, solo)).then(() => { l.arriva = T(); }), r.ms / k); return appesa(); }
  if (r.come === 'lenta') { await new Promise((k, ko) => { st(k, r.ms / K0); g?.addEventListener('abort', () => { l.scade = T(); ko(g.reason); }); }); const x = await (ripresa ? ripresa() : v(u, solo)); l.fine = T(); return x; }
  if (r.come === '401') return new Response('{}', { status: 401 });
  const x = await v(u, solo), b = new Uint8Array(await x.arrayBuffer()), Z = Math.ceil(b.length / r.pezzi); let i = 0;
  return new Response(new ReadableStream({ start(c) { const via = () => { if (g?.aborted || r.come === 'meta' && i >= r.pezzi / 2) return; if (i >= r.pezzi) { c.close(); l.fine = T(); return; } c.enqueue(b.slice(i * Z, ++i * Z)); st(poi(via), r.ogni / k); }; via();
   g?.addEventListener('abort', () => { l.scade = T(); try { c.error(g.reason); } catch (_) {} }); } }), { status: x.status, headers: x.headers }); }; }"""
PDF = """async q => { for (let n = 0; n < q; n++) { const x = new Uint8Array(3000).fill(7 + n), h = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', x)), y => y.toString(16).padStart(2, '0')).join('');
 await PdfCache.conserva('locale-' + h, x, h); await Stato.salva({ id: 'l' + n, type: 'libro', updatedAt: 0, nome: 'L' + n, pdf: [{ nome: 'L' + n + '.pdf', id: 'locale-' + h, versione: h }] }); } }"""
AUDIO = """(id = 'reg-1') => dbAudio().then(d => new Promise(ok => { const t = d.transaction(['reg', 'pezzi'], 'readwrite'); for (let k = 0; k < 3; k++) t.objectStore('pezzi').put(new Blob([new Uint8Array(5000).map((_, j) => (k * 7 + j * 13) % 256)], { type: 'audio/mp4' }), id + '|' + String(k).padStart(6, '0'));
  t.objectStore('reg').put({ id: id, nome: 'Lezione', tipo: 'audio/mp4', n: 3, quando: '2026-12-25T08:00:00Z' }, id); t.oncomplete = () => { d.close(); ok(); }; }))"""
STATO = "() => [Drive.stato.sync, Drive.stato.messaggio]"; SCAR = 'alt=media'
with sync_playwright() as p:
    b = p.chromium.launch()
    def app(d=None, ctx=None, mano=True):
        d = d or Drive(); g = dispositivo(b, BASE, d, ctx=ctx); g.evaluate("() => Drive.sincronizza(true)"); g.wait_for_function("() => Drive.stato.sync === 'ok'"); a_mano(g); tutto_su(g); g.evaluate("async () => { await Privacy.conProteggi(); }")
        g.evaluate(RETE, K); return d, g
    regola = lambda g, *r: g.evaluate('r => { __regole = r; }', list(r)); parte = lambda g: g.evaluate("() => { window.__f = 0; void Drive.sincronizza(false).then(() => { window.__f = __T(); }); return __T(); }")
    def fine(g, s, js='() => window.__f'):   # aspetta al massimo s secondi per chi usa l'app
        try: g.wait_for_function(js, timeout=s * 1000 / K + 1500); return True
        except Exception: return False
    def altrove(d, i, **x):
        e = dispositivo(b, BASE, d); a_mano(e); e.evaluate("() => Drive.sincronizza(true)"); e.wait_for_function("() => Drive.stato.sync === 'ok'"); crea(e, i, i, 'task', **x); tutto_su(e); return e
    def passano(g, ms): g.wait_for_function('t => __T() >= t', arg=g.evaluate('() => __T()') + ms * K / 1000)   # ms di orologio vero, contati sull'orologio accelerato della pagina
    dati = lambda d: len(d.nomi('dati.json')); chiudi = lambda *l: [x.context.close() for x in l]
    casi = {}
    def caso(f): casi[f.__name__] = f; return f

    @caso
    def G1():
        d, g = app(); e = altrove(d, 'suo'); crea(g, 'mio', 'mio', 'task'); regola(g, {'u': SCAR, 'come': 'muto'}); t = parte(g); f = fine(g, 90); r = g.evaluate(STATO); q = g.evaluate('() => __f') - t
        ok(f and q <= 75 and r == ['offline', 'Rete assente o Google non raggiungibile.'], 'G1 scaricamento muto: lo dice entro 75 s (%.0f)' % q, [f, r]); regola(g); parte(g); fine(g, 60); ok({'suo', 'mio'} <= set(d.record()) and vede(g, 'suo') == 'suo' and dati(d) == 1, 'G1 rete tornata: la sincronizzazione dopo riparte e manda tutto', g.evaluate(STATO)); chiudi(g, e)
    def esci(g, s):
        g.evaluate("() => { clearInterval(window.__occhio); window.__buchi = 0; let visto = 0; window.__occhio = setInterval(() => { const c = [...document.querySelectorAll('#avvisi .avviso')].some(x => /Aspetto la copia/.test(x.textContent) && x.getClientRects().length); if (c) visto = 1; else if (visto && !window.__e && !document.querySelector('.dialogo')) __buchi++; }, 20); }")
        t = g.evaluate("() => { window.__e = 0; window.__avvisi = []; void Privacy.esci(true).then(() => { window.__e = 1; }); return __T(); }"); f = fine(g, s, "() => window.__e || document.querySelector('.dialogo')"); return f, g.evaluate('() => __T()') - t, [[round(x - t, 1), y] for x, y in g.evaluate('() => __avvisi')], g.evaluate("() => document.querySelector('.dialogo')?.innerText || ''")
    qui = lambda g: g.evaluate("() => Drive.collegato && Stato.rec.size > 0")
    def uscita(nome, audio, pdf, muto, entro, dopo=False, su=lambda d: d, annulla=True):
        d, g = app(su(Drive()))
        if audio: g.evaluate(AUDIO, 'reg-1')
        if pdf: g.evaluate(PDF, pdf)
        crea(g, 'mio', 'mio', 'task')
        if muto == 'inizio': regola(g, {'come': 'muto'})
        else: g.evaluate("() => { const f = () => { if (Drive.stato.sync === 'ok') __regole = [{ come: 'muto' }]; }; Drive.ascolta(f); }")
        if dopo: parte(g); g.wait_for_function('() => __log.some(x => !x.fine)')
        f, q, a, dlg = esci(g, entro + 60); primo = next((x for x, y in a if y.startswith('Aspetto la copia')), 999); appese = g.evaluate("() => __log.filter(x => !x.fine).map(x => x.m + ' ' + x.u.slice(0, 70) + (x.scade ? ' scade' : ' APPESA'))")
        ok(f and q <= entro and primo <= 3 and g.evaluate('() => __buchi') <= 1 and qui(g), '%s: risposta in %.0f s (entro %d), avviso a %.1f s e fino alla fine, niente cancellato' % (nome, q, entro, primo), [f, a, dlg, appese, g.evaluate('() => __buchi')])
        if muto == 'inizio': ok(any('Non cancello nulla' in y for _, y in a) and not dlg and not any('Biblioteca app' in x or 'Lezioni audio' in x for x in appese), nome + ': dice il motivo, senza provare audio e PDF', [a, appese])
        else: ok((not audio or '1 registrazione audio' in dlg) and (not pdf or '%d PDF' % pdf in dlg), nome + ': la domanda elenca tutto ciò che è solo qui', dlg)
        if dlg and annulla: g.locator('.dialogo button', has_text='Annulla').click(); g.wait_for_function("() => window.__e && !document.querySelector('.dialogo')"); passano(g, 200); ok(qui(g) and g.evaluate("() => !!Stato.prendi('mio')"), nome + ': «Annulla» non cancella e non esce')
        return d, g
    @caso
    def G2():
        for n in (1, 4): chiudi(uscita('G2 uscita, muto dopo la sincronizzazione, %d PDF' % n, 0, n, 'dopo', 120)[1])
    @caso
    def G3():
        d, g = app(); e = altrove(d, 'suo'); crea(g, 'mio', 'mio', 'task'); regola(g, {'u': SCAR, 'come': 'meta', 'pezzi': 8, 'ogni': 2000}); t = parte(g); f = fine(g, 120); ok(f and g.evaluate(STATO)[0] == 'offline' and vede(g, 'suo') is None and vede(g, 'mio') == 'mio', 'G3 muto a metà file: ci si ferma, niente unito a metà', g.evaluate(STATO))
        regola(g); parte(g); fine(g, 60); ok({'suo', 'mio'} <= set(d.record()) and vede(g, 'suo') == 'suo', 'G3 e la volta dopo c’è tutto'); chiudi(g, e)
    @caso
    def G4():
        for ogni in (50, 58, 65):
            d, g = app(); e = altrove(d, 'suo'); regola(g, {'u': SCAR, 'come': 'goccia', 'pezzi': 10, 'ogni': ogni * 1000, 'n': 1}); t = parte(g); f = fine(g, 800); q = g.evaluate('() => __f') - t; r = vede(g, 'suo') == 'suo' and g.evaluate(STATO)[0] == 'ok'
            if ogni == 65: print('       G4 un pezzo ogni 65 s: %s (MISURATO, NON È UNA PROVA: il confine è fra 60 e 70 s)' % ('finisce' if r else 'si ferma a %.0f s' % q))
            else: ok(f and r, 'G4 un pezzo ogni %d s: lenta ma viva, finisce in %.0f s' % (ogni, q), g.evaluate(STATO))
            chiudi(g, e)
    @caso
    def G5():
        male = []
        for i in range(GIRI):
            d, g = app(); crea(g, 'mio', 'prima', 'task'); regola(g, {'m': 'PATCH', 'u': '/upload/', 'come': 'persa', 'n': 1}); parte(g); g.wait_for_function("() => __log.some(x => x.u.includes('/upload/'))"); passano(g, random.randint(0, 5500)); g.evaluate("async () => { const r = Stato.prendi('mio'); await Stato.salva({ ...r, titolo: 'dopo' }); await Stato.salva({ id: 'nuovo', type: 'task', updatedAt: 0, titolo: 'nuovo' }); }")
            conta = g.evaluate('() => Drive.nonSpediti(Drive.stato.email)'); f = fine(g, 400); parte(g); fine(g, 60); r = d.record()
            if not (f and conta >= 2 and r['mio']['titolo'] == 'dopo' and 'nuovo' in r and dati(d) == 1 and vede(g, 'mio') == 'dopo' and g.evaluate("() => Stato.tutti('task').length") == 2): male.append([f, conta, r['mio']['titolo'], 'nuovo' in r, dati(d)])
            chiudi(g)
        ok(not male, 'G5 dati.json scritto ma risposta persa, modifica nel frattempo: 0 perse e 0 doppioni su %d' % GIRI, male[:3])
    @caso
    def G6():
        d, g = app(); g.evaluate(PDF, 1); regola(g, {'m': 'POST', 'u': '/drive/v3/files?', 'come': 'persa', 'n': 1}); g.evaluate("() => { window.__f = 0; conCopiaPdf().then(() => { window.__f = 1; }); }"); f = fine(g, 90); regola(g); g.evaluate("() => { window.__f = 0; conCopiaPdf().then(() => { window.__f = 1; }, () => { window.__f = 1; }); }"); fine(g, 60)
        ok(f and len(d.nomi('Biblioteca app')) == 1, 'G6 cartella creata ma risposta persa: una cartella sola', [f, len(d.nomi('Biblioteca app'))]); chiudi(g)
    CAL = """() => { window.__cal = {}; window.__creati = 0; const v = window.fetch; window.__calv = v; const w = async (u, o = {}) => { const s = String(u); if (!s.includes('/calendar/v3/')) return __vera(u, o); const m = o.method || 'GET', id = decodeURIComponent(s.split('/events/')[1] || ''), J = (x, st = 200) => new Response(JSON.stringify(x), { status: st, headers: { 'content-type': 'application/json' } });
      if (s.endsWith('/calendars')) { __creati++; return J({ id: 'c' + __creati }); } if (!s.includes('/events')) return J({ id: 'c1' }); const c = o.body && JSON.parse(o.body); if (m === 'PUT') { if (!__cal[id]) return J({}, 404); __cal[id] = [...__cal[id], c.summary]; return J(c); } if (m === 'POST') { if (__cal[c.id]) return J({}, 409); __cal[c.id] = [c.summary]; return J(c); } delete __cal[id]; return new Response(null, { status: 204 }); }; window.__vera = window.fetch; window.fetch = w; }"""
    @caso
    def G7():
        d = Drive(); g = dispositivo(b, BASE, d); g.evaluate("() => Drive.sincronizza(true)"); g.wait_for_function("() => Drive.stato.sync === 'ok'"); a_mano(g); tutto_su(g); g.evaluate(CAL); g.evaluate(RETE, K); g.evaluate("async () => { const i = imp(); i.gcal = true; await Stato.salva(i); for (let n = 0; n < 50; n++) await Stato.salva({ id: 'ev' + n, type: 'evento', updatedAt: 0, titolo: 'E' + n, inizio: '2026-12-28T09:00', fine: '2026-12-28T10:00', tuttoIlGiorno: false }); }")
        giro = "() => { window.__f = 0; GCal.allinea().then(() => { window.__f = 1; }, e => { window.__f = 2; }); }"; regola(g, {'m': 'POST', 'u': '/events', 'come': 'persa', 'n': 1}); g.evaluate(giro); f = fine(g, 120); regola(g); g.evaluate(giro); fine(g, 120); n = g.evaluate('() => Object.keys(__cal).length'); ok(f and n == 50, 'G7 evento creato ma risposta persa: uno solo per evento (%d su 50)' % n, f)
        g.evaluate("async () => { for (let n = 0; n < 50; n++) await Stato.salva({ ...Stato.prendi('ev' + n), titolo: 'F' + n }); __log = []; }"); regola(g, {'u': '/events/', 'come': 'muto'}); g.evaluate(giro); f = fine(g, 120); q = g.evaluate("() => __log.filter(x => x.scade).length"); regola(g); g.evaluate(giro); fine(g, 120)
        ok(f and q == 1 and g.evaluate("() => Object.values(__cal).filter(x => x.at(-1).startsWith('F')).length") == 50 and g.evaluate('() => __creati') <= 1, 'G7 muto a metà di 50 eventi: ci si ferma al primo (%d scaduta), il giro dopo li completa' % q, f); chiudi(g)
    @caso
    def G8():
        for nome, avanti in (('1 minuto', 60), ('1 ora', 3600)):
            for i in range(3):
                d, g = app(); e = altrove(d, 'suo'); regola(g, {'u': SCAR, 'come': 'goccia', 'pezzi': 6, 'ogni': 20000, 'n': 1}); parte(g); passano(g, 600 + 400 * i); g.evaluate('() => { window.__sosp = 1; }'); passano(g, 5000)
                g.evaluate("s => { const D = Date.now; Date.now = () => D() + s * 1000; __riprende(); }", avanti); f = fine(g, 300); r = [f, g.evaluate(STATO)[0], vede(g, 'suo'), g.evaluate('() => __log.filter(x => x.scade).length')]; chiudi(g, e)
                if r != [True, 'ok', 'suo', 0]: break
            ok(r == [True, 'ok', 'suo', 0], 'G8 telefono in tasca %s a metà scaricamento: finisce, 0 interruzioni' % nome, r)
    @caso
    def G9():
        male = []
        for i in range(GIRI):
            d, g = app(); e = altrove(d, 'suo'); crea(g, 'mio', 'mio', 'task'); regola(g, {'u': SCAR, 'come': 'muto'}); parte(g); passano(g, random.randint(0, 4000)); crea(e, 'suo2', 'suo2', 'task'); cambia = e.evaluate("async () => { await Stato.salva({ ...Stato.prendi('suo'), titolo: 'cambiato' }); }"); tutto_su(e); crea(g, 'mio2', 'mio2', 'task'); f = fine(g, 90); regola(g); parte(g); fine(g, 60); tutto_su(e); r = d.record()
            v = [[vede(x, k) for k in ('mio', 'mio2', 'suo', 'suo2')] for x in (g, e)]
            if not (f and v[0] == v[1] == ['mio', 'mio2', 'cambiato', 'suo2'] and dati(d) == 1): male.append([f, v, dati(d)])
            chiudi(g, e)
        ok(not male, 'G9 due dispositivi, uno muto: poi uguali, 0 perse su %d' % GIRI, male[:3])
    @caso
    def G11():
        d, g = app(); regola(g, {'u': '/drive/v3/files/x', 'come': 'muto'}); g.evaluate("() => { window.__r = {}; for (const k of [63, 65]) Drive.api('files/x' + k, { method: 'PATCH', body: 'a'.repeat(k * 1024) }).catch(e => { __r[k] = [e.name, __T()]; }); }"); passano(g, 100000 / K); r = g.evaluate('() => __r'); ok(list(r) == ['63'] and r['63'][0] == 'TimeoutError', 'G11 corpo di 63 KB: ha il limite; di 65 KB: no', r); chiudi(g)
    @caso
    def G13():
        for nome, a, q in (('senza altro', 0, 0), ('con registrazione e PDF', 1, 2)): chiudi(uscita('G13 muto dall’inizio, ' + nome, a, q, 'inizio', 90)[1])
        chiudi(uscita('G13 sincronizzazione già appesa quando si tocca', 1, 1, 'inizio', 90, dopo=True)[1])
        for nome, a, q in (('una registrazione', 1, 0), ('registrazione e 2 PDF', 1, 2)): chiudi(uscita('G13 muto dopo la sincronizzazione, ' + nome, a, q, 'dopo', 180)[1])
    @caso
    def G14():
        d, g = uscita('G14 prima volta', 1, 1, 'dopo', 180, su=Audio); g.evaluate("() => { __regole = []; Drive.ascolta(() => { __regole = []; }); window.__p = 1; void Privacy.esci(true); }")
        f = fine(g, 300, "() => !window.__p && !!document.querySelector('.tabbar')"); s = d.sotto; ok(f and 'mio' in s.record() and dati(s) == 1 and not g.evaluate("() => !!Stato.prendi('mio')") and len(d.vivi()) == 1 and len(d.vivi()[0]['by']) == 15000 and g.evaluate('() => sessionStorage.pdf') == '1' and [len(s.nomi(x)) for x in ('Lezioni audio', 'Biblioteca app')] == [1, 1],
           'G14 rete tornata, si riprova: esce, registrazione, PDF e modifiche su Drive, 0 doppioni', [f, len(d.f), 'mio' in s.record()] + ([] if f else [g.evaluate("() => [document.querySelector('.dialogo')?.innerText, __avvisi]")])); chiudi(g)
    @caso
    def G13b():
        """Si blocca una cosa sola, o la copia del file già cominciata."""
        def una(nome, audio, pdf, *r):   # `nome` = 'in attesa': due copie già fallite, la copia automatica la salta e solo l'uscita la manda (guasto 9 di D: se no parte da sé e la prova non vede chi rinuncia)
            d, g = app(Audio(Drive()))
            if audio and nome: g.evaluate("() => localStorage.setItem('imc-audio-prova', JSON.stringify({ 'reg-1': { v: 2, t: Date.now() } }))")
            if audio: g.evaluate(AUDIO, 'reg-1')
            if pdf: g.evaluate(PDF, pdf)
            crea(g, 'mio', 'mio', 'task'); regola(g, *r); return d, g, esci(g, 400)
        for nome in ('', 'in attesa'):
            d, g, (f, q, a, dlg) = una(nome, 1, 2, {'u': 'Biblioteca', 'come': 'muto'}); ok(f and q <= 180 and len(d.vivi()) == 1 and '2 PDF' in dlg and 'audio' not in dlg and qui(g), 'G13 muta solo la copia dei PDF' + (nome and ', registrazione ' + nome) + ': la registrazione va su Drive lo stesso (%.0f s)' % q, [f, len(d.vivi()), dlg]); chiudi(g)
        d, g, (f, q, a, dlg) = una('', 1, 1, {'u': 'Lezioni', 'come': 'muto'}); ok(f and q <= 180 and g.evaluate('() => sessionStorage.pdf') == '1' and '1 registrazione audio' in dlg and 'PDF' not in dlg and qui(g), 'G13 muta solo la cartella dell’audio: il PDF va su Drive lo stesso (%.0f s)' % q, [f, dlg]); chiudi(g)
        d, g, (f, q, a, dlg) = una('', 0, 3, {'u': 'upload_id', 'come': 'muto'}); n = g.evaluate("() => __log.filter(x => x.u.includes('upload_id') && x.scade).length"); ok(f and q <= 180 and '3 PDF' in dlg and n == 1 and qui(g), 'G13 muta la copia di un PDF già cominciata: una attesa sola, poi la domanda (%.0f s, %d scadute)' % (q, n), [f, dlg]); chiudi(g)
        d, g = app(Audio(Drive())); g.evaluate(PDF, 3); crea(g, 'mio', 'mio', 'task'); regola(g, {'u': 'upload_id', 'come': 'lenta', 'ms': 100000}); g.evaluate("() => { window.__p = 1; window.__d = 0; setInterval(() => { if (document.querySelector('.dialogo')) sessionStorage.dlg = 1; }, 20); void Privacy.esci(true); }")
        f = fine(g, 500, "() => !window.__p && !!document.querySelector('.tabbar')"); ok(f and g.evaluate('() => [sessionStorage.pdf, sessionStorage.dlg || 0]') == ['3', 0], 'G13 copia lenta ma viva, 3 PDF da 100 s: finisce oltre i 3 minuti, senza domande', [f, g.evaluate('() => [sessionStorage.pdf, sessionStorage.dlg]')]); chiudi(g)
    RESTA = """async () => { await Privacy.conProteggi(); const n = async s => (await Proteggi.negozio('readonly', (r, p) => s === 'reg' ? r.getAllKeys() : p.getAllKeys())) || []; const pdf = (await (await caches.open('imc-pdf')).keys()).filter(r => r.url.includes('locale-')).length;
      return { reg: (await n('reg')).sort(), pezzi: (await n('pezzi')).length, pdf, mio: !!Stato.prendi('mio'), dentro: Drive.collegato }; }"""
    @caso
    def G12b():
        """Guasto 12 di D: un tempo scaduto non vale mai come riuscito. Si guarda che cosa resta sul dispositivo, dopo la domanda e dopo «Annulla»."""
        def prepara(regs, pdf, *r):
            d, g = app(Audio(Drive())); [g.evaluate(AUDIO, x) for x in regs]
            if pdf: g.evaluate(PDF, pdf)
            crea(g, 'mio', 'mio', 'task'); regola(g, *r); return d, g
        def no(g):
            g.locator('.dialogo button', has_text='Annulla').click(timeout=5000); g.wait_for_function("() => window.__e && !document.querySelector('.dialogo')")
        def riprova(g):
            regola(g); g.evaluate("() => { window.__p = 1; void Privacy.esci(true); }"); return fine(g, 400, "() => !window.__p && !!document.querySelector('.tabbar')")
        tutto = {'reg': ['reg-1'], 'pezzi': 3, 'pdf': 1, 'mio': True, 'dentro': True}
        for nome, u in (('la cartella dell’audio', 'Lezioni'), ('la cartella dei PDF', 'Biblioteca'), ('tutte e due', None)):
            d, g = prepara(['reg-1'], 1, *([{'u': x, 'come': 'muto'} for x in ([u] if u else ['Lezioni', 'Biblioteca'])])); f, q, a, dlg = esci(g, 260); r1 = g.evaluate(RESTA); no(g); r2 = g.evaluate(RESTA)
            ok(f and '⚠' not in dlg and (u == 'Biblioteca' or '1 registrazione audio' in dlg) and (u == 'Lezioni' or '1 PDF' in dlg) and r1 == r2 == tutto, 'G12a scade la lettura (%s): non vale come «elenco vuoto», chiede, e qui resta tutto' % nome, [f, dlg, r1, r2]); chiudi(g)
        d, g = prepara(['reg-1', 'reg-2'], 0, {'m': 'POST', 'u': '/upload/', 'come': 'muto', 'salta': 1}); f, q, a, dlg = esci(g, 400); n = len(d.vivi()); r1 = g.evaluate(RESTA); no(g); r2 = g.evaluate(RESTA)
        ok(f and n == 1 and '1 registrazione audio' in dlg and r1 == r2 == {**tutto, 'reg': ['reg-1', 'reg-2'], 'pezzi': 6, 'pdf': 0}, 'G12b due registrazioni, la seconda muta: ne manca una, «Annulla» le lascia tutte e due (%.0f s)' % q, [f, n, dlg, r1, r2])
        f = riprova(g); ok(f and len(d.vivi()) == 2 and all(len(x['by']) == 15000 for x in d.vivi()) and g.evaluate(RESTA)['reg'] == [], 'G12b riprovando esce: due file interi su Drive, nessun doppione', [f, len(d.vivi())]); chiudi(g)
        d, g = prepara(['reg-1'], 1, {'m': 'POST', 'u': 'uploadType=multipart', 'come': 'persa', 'n': 1}, {'m': 'PUT', 'u': 'upload_id', 'come': 'persa', 'n': 1}); f, q, a, dlg = esci(g, 500); r1 = g.evaluate(RESTA); su = [len(d.vivi()), g.evaluate('() => sessionStorage.pdf')]; no(g)
        ok(f and su == [1, '1'] and '1 registrazione audio' in dlg and '1 PDF' in dlg and r1 == tutto, 'G12c file arrivati ma risposta persa: non lo sa, quindi chiede (%.0f s)' % q, [f, su, dlg, r1]); f = riprova(g); ok(f and [len(d.vivi()), g.evaluate('() => sessionStorage.pdf')] == [1, '1'], 'G12c riprovando esce: un file solo per ciascuno', [f, len(d.vivi()), g.evaluate('() => sessionStorage.pdfs')]); chiudi(g)
    @caso
    def G15b():
        """La richiesta scaduta arriva mentre la domanda è aperta: la domanda resta, e riprovando non nasce un doppione."""
        d, g = app(Audio(Drive())); g.evaluate(PDF, 1); crea(g, 'mio', 'mio', 'task'); regola(g, {'m': 'POST', 'u': '/drive/v3/files?', 'come': 'tardi', 'ms': 80000, 'n': 1}); f, q, a, dlg = esci(g, 200); g.wait_for_function("() => __log.some(x => x.arriva)", timeout=20000); passano(g, 500)
        resta = g.evaluate("() => !!document.querySelector('.dialogo')"); ok(f and '1 PDF' in dlg and resta and qui(g), 'G15 la cartella arriva dopo, a domanda aperta: la domanda resta e non si cancella niente', [f, dlg, resta])
        if resta: g.locator('.dialogo button', has_text='Annulla').click()
        g.wait_for_function("() => !document.querySelector('.dialogo')"); g.evaluate("() => { window.__p = 1; void Privacy.esci(true); }"); f = fine(g, 200, "() => !window.__p && !!document.querySelector('.tabbar')"); ok(f and len(d.sotto.nomi('Biblioteca app')) == 1 and g.evaluate('() => sessionStorage.pdf') == '1', 'G15 riprovando esce: una cartella e un PDF soli', [f, len(d.sotto.nomi('Biblioteca app'))]); chiudi(g)
    @caso
    def G15():
        male = []
        for i in range(GIRI):
            d, g = app(); crea(g, 'mio', 'prima', 'task'); crea(g, 'b', 'b', 'task'); regola(g, {'m': 'PATCH', 'u': '/upload/', 'come': 'tardi', 'ms': random.randint(1000, 220000), 'n': 1}); parte(g); g.wait_for_function("() => __log.some(x => x.u.includes('/upload/'))"); g.evaluate("async () => { await Stato.salva({ ...Stato.prendi('mio'), titolo: 'dopo' }); }")
            f = fine(g, 400); regola(g); parte(g); fine(g, 60); g.wait_for_function("() => __log.some(x => x.arriva)", timeout=15000); parte(g); fine(g, 60); r = d.record()
            if not (f and r['mio']['titolo'] == 'dopo' and vede(g, 'mio') == 'dopo' and dati(d) == 1): male.append([f, r['mio']['titolo'], vede(g, 'mio'), dati(d)])
            chiudi(g)
        ok(not male, 'G15 risposta arrivata dopo la scadenza: niente vecchio sopra il nuovo, 0 doppioni su %d' % GIRI, male[:3])
    @caso
    def G16():
        d, g = app(); e = altrove(d, 'suo'); regola(g, {'u': SCAR, 'come': 'goccia', 'pezzi': 6, 'ogni': 45000, 'n': 1}); g.evaluate('() => { window.__lento = 1; }'); parte(g); passano(g, 5000); g.evaluate('() => { window.__lento = 0; }'); f = fine(g, 400); r = [f, g.evaluate(STATO), vede(g, 'suo')]; ok(r == [True, ['ok', ''], 'suo'], 'G16 pagina nascosta, timer rallentati: finisce, mai «Rete assente» falsa', r); chiudi(g, e)
    @caso
    def G17():
        d, g = app(); e = altrove(d, 'suo', note='n' * 5_000_000); regola(g, {'u': SCAR, 'come': 'goccia', 'pezzi': 50, 'ogni': 5000, 'n': 1}); t = parte(g); f = fine(g, 500); ok(f and vede(g, 'suo') == 'suo' and g.evaluate(STATO)[0] == 'ok', 'G17 5 MB a 20 KB/s: finisce in %.0f s' % (g.evaluate('() => __f') - t), g.evaluate(STATO)); chiudi(g, e)
    @caso
    def G18():
        d, g = app(); e = altrove(d, 'suo'); regola(g, {'u': SCAR, 'come': '401', 'n': 1}, {'u': SCAR, 'come': 'muto'}); t = parte(g); f = fine(g, 120); q = g.evaluate('() => __f') - t; regola(g); parte(g); fine(g, 60); ok(f and q <= 90 and vede(g, 'suo') == 'suo', 'G18 accesso scaduto e poi muto: una attesa sola (%.0f s), poi tutto a posto' % q, g.evaluate(STATO)); chiudi(g, e)
    @caso
    def G19():
        d, g = app(); e = altrove(d, 'suo'); due = dispositivo(b, BASE, d, ctx=g.context); a_mano(due); regola(g, {'u': SCAR, 'come': 'muto'}); parte(g); crea(due, 'della-due', 'della-due', 'task'); due.evaluate("() => { void Drive.sincronizza(true); }"); f = fine(due, 200, "() => Drive.stato.sync === 'ok'"); f2 = fine(g, 90); ok(f and f2 and 'della-due' in d.record(), 'G19 due finestre, una appesa: l’altra lavora, e anche la prima si libera', [f, f2]); chiudi(g, e)
    @caso
    def G10():
        uno, due = Drive(), Drive(); class_ = type('D', (), {}); ora = class_(); ora.d = uno; ora.chi = MAIL
        ora.chiama = lambda m, u, c: [200, json.dumps({'email': ora.chi})] if '/userinfo' in u else ora.d.chiama(m, u, c)
        g = dispositivo(b, BASE, ora); g.evaluate("() => Drive.sincronizza(true)"); g.wait_for_function("() => Drive.stato.sync === 'ok'"); a_mano(g); tutto_su(g); crea(g, 'SEGRETO', 'SEGRETO di uno', 'task'); tutto_su(g); g.evaluate(RETE, K); crea(g, 'SEGRETO2', 'SEGRETO due', 'task'); regola(g, {'m': 'PATCH', 'u': '/upload/', 'come': 'muto', 'n': 1}); parte(g); g.wait_for_function("() => __log.some(x => x.u.includes('/upload/') && !x.fine)")
        g.evaluate('() => Drive.logout()'); ora.d = due; ora.chi = 'due@example.com'; g.evaluate("() => { void Drive.login(); }"); passano(g, 9000); ok('SEGRETO' not in json.dumps([x.get('body', '') for x in due.f.values()]), 'G10 cambio account con una richiesta di UNO appesa: niente di UNO nel Drive di DUE'); chiudi(g)
    for n, f in casi.items():
        if SOLO and n.rstrip('b') not in SOLO: continue
        try: f()
        except Exception as e: ok(False, n + ' si è fermata prima della fine', str(e).split('\n')[0])
    b.close()
srv.shutdown(); print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK'); raise SystemExit(1 if err else 0)
