# 06/12 (segnalazione dell'utente: quiz da 14 fermo a 8). Quiz 8 multiple + 6 completamenti, generato a lotti dalla coda.
# A) i completamenti arrivano con lo spazio scritto «…» e la risposta come testo singolo: devono passare (prima: tutti scartati).
# B) i completamenti non superano mai i controlli: il quiz arriva comunque a 14 (multiple al loro posto), senza pausa a 8/14.
# C) 24/12: il revisore scrive la risposta giusta in un'altra forma («il fulcro», «fulcro.»): la giudica lo stesso giudice del quiz, nessuna domanda buona persa (prima: scartate).
# D) il revisore risponde un'altra cosa: i completamenti restano fuori.
import os, re, http.server, threading, functools
from playwright.sync_api import sync_playwright
from comune import servi
RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'
srv, _ = servi(RADICE)
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
FONTE = "Una leva è una macchina semplice costituita da un'asta rigida che può ruotare attorno a un punto fisso detto fulcro."
MCQ = '      const mcq = i => ({ lv: [\'Sbarramento\',\'Applicativo\',\'Trabocchetto\',\'Problema\'][i % 4], q: [\'Fulcro\',\'Bicipite\',\'Avambraccio\',\'Testa\',\'Colonna\',\'Braccio\',\'Resistenza\',\'Motrice\',\'Asta\',\'Guadagno\',\'Rotazione\',\'Equilibrio\',\'Momento\',\'Forbici\',\'Carriola\',\'Pinzette\',\'Piede\',\'Caviglia\',\'Gomito\',\'Ginocchio\',\'Mandibola\',\'Remo\',\'Altalena\',\'Martello\'][i % 24] + \' \' + [\'alfa\',\'beta\',\'gamma\',\'delta\',\'epsilon\',\'zeta\',\'eta\',\'theta\',\'iota\',\'kappa\',\'lambda\',\'mu\',\'nu\',\'xi\',\'omicron\',\'pi\',\'rho\',\'sigma\',\'tau\',\'upsilon\',\'phi\',\'chi\',\'psi\',\'omega\'][(i * 7) % 24] + \' \' + i + \' w\' + i + \'a w\' + i + \'b w\' + i + \'c w\' + i + \'d: quale affermazione è corretta?\', o: [\'Giusta \' + i, \'Sbagliata A\' + i + \' più lunga\', \'Sbagliata B\' + i + \' più lunga\', \'Sbagliata C\' + i + \' più lunga\', \'Sbagliata D\' + i + \' più lunga\'],\n        e: [\'Cosa chiede: x\', \'Il concetto: y\', \'Passaggio 1: z\', \'In sintesi: w\'], ew: [\'a\',\'b\',\'c\',\'d\'], r: \'Leve, p. 3\', cit: [{ t: "Una leva è una macchina semplice costituita da un\'asta rigida che può ruotare attorno a un punto fisso detto fulcro", f: \'Leve, p. 3\' }] });\n'
with sync_playwright() as p:
    browser = p.chromium.launch()
    pg = browser.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}, locale='it-IT').new_page()
    pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate("localStorage.setItem('imc-groq-chiave', 'gsk_test')")
    pg.evaluate("""() => {
      window._F = %r; window._chiamate = { genera: 0, revisione: 0 }; window._senzaSpazio = false; window._revisore = ['fulcro'];
%s      let k = 0;
      const fill = i => { const d = mcq(i); return { lv: 'Completamento', q: d.q.replace(': quale affermazione è corretta?', ': il punto fisso della leva si chiama …'), a: 'fulcro', show: 'fulcro', e: d.e, ew: ['confonde fulcro e resistenza'], r: d.r, cit: d.cit }; };
      window.fetch = async (u, o) => {
        const b = JSON.parse(o.body), sys = b.messages[0].content, us = b.messages[1].content;
        let out;
        if (sys.includes('revisore delle correzioni')) out = { correzioni: JSON.parse(us.split('\\n')[1]).map(d => ({ i: d.i, problema: '' })) };
        else if (sys.includes('revisore')) {
          _chiamate.revisione++;
          const blocchi = us.split('DOMANDE:')[1].split('FONTI:')[0].trim().split(/\\n\\n(?=\\d+\\))/);
          out = { esiti: blocchi.map(bl => { const i = +bl.match(/^(\\d+)\\)/)[1];
            const m = bl.match(/\\n\\s+([A-E])\\) Giusta/);
            return { i, applicazione_verificata: true, risposta: /\\[completamento\\]/.test(bl) ? _revisore[i %% _revisore.length] : m ? m[1] : 'A', ambigua: false, errori_contenuto: '', errori_italiano: '' }; }) };
        } else { _chiamate.genera++; const nm = +((us.match(/Scrivi (\\d+) domande a risposta multipla/) || [])[1] || 0), nf = +((us.match(/(\\d+) completamenti/) || [])[1] || 0);
          out = { domande: Array.from({ length: nm }, () => mcq(k++)).concat(Array.from({ length: nf }, () => { const d = fill(k++); if (_senzaSpazio) d.q = d.q.replace(' …', ' qualcosa'); return d; })) }; }
        return new Response(JSON.stringify({ choices: [{ message: { content: JSON.stringify(out) } }] }), { status: 200 });
      };
      Drive.scaricaTesto = async () => _F;
    }""" % (FONTE, MCQ))
    fonti = "[{ id: 'doc1', name: 'Leve.txt', mimeType: 'text/plain', modifiedTime: '', punti: 50, perche: [] }]"
    def prova(arg, senza):
        pg.evaluate("v => { window._senzaSpazio = v; document.querySelectorAll('.audio-fine, .audio-pillola').forEach(x => x.remove()); }", senza)
        pg.evaluate("CreaQuiz.avvia({ argomento: %r, materia: 'Fisica', cosa: 'mcq', extra: 'fulcro', nMcq: 8, nFill: 6, fonti: %s })" % (arg, fonti))
        try: pg.locator('.audio-fine').wait_for(timeout=90000); fine = pg.text_content('.audio-fine')
        except Exception: fine = 'NESSUNA FINE, pillola: ' + str(pg.text_content('.audio-pillola'))
        r = pg.evaluate("a => { const q = CreaQuiz.tutti().find(r => r.argomento === a); return q ? { n: q.domande.length, fill: q.domande.filter(d => d.t === 'fill').length, ripresa: !!q.ripresa, spazi: q.domande.filter(d => d.t === 'fill').every(d => d.q.includes('……')) } : null; }", arg)
        print('  ', arg, '->', r, '|', fine, '| chiamate', pg.evaluate('_chiamate'))
        return r, fine
    r, fine = prova('leva A', False)
    ok(r and r['n'] == 14 and r['fill'] == 6 and not r['ripresa'], 'A) 8+6 con spazio «…» e risposta testo: 14 pronte, 6 completamenti (%s)' % r)
    ok(r and r['spazi'], 'A) lo spazio dei completamenti è riportato a «……»')
    ok(fine.startswith('14/14 pronte'), 'A) pillola: «%s»' % fine)
    r, fine = prova('leva B', True)
    ok(r and r['n'] == 14 and not r['ripresa'], 'B) completamenti sempre scartati: il quiz arriva a 14, multiple al loro posto (%s)' % r)
    ok(fine.startswith('14/14 pronte'), 'B) nessuna pausa a 8/14: «%s»' % fine)
    pg.evaluate("_revisore = ['Il fulcro', 'fulcro.', '«fulcro»', 'un fulcro']"); g0 = pg.evaluate('_chiamate.genera'); r, fine = prova('leva C', False); g1 = pg.evaluate('_chiamate.genera') - g0
    ok(r and r['n'] == 14 and r['fill'] == 6 and g1 <= 5, 'C) il revisore scrive «Il fulcro», «fulcro.»: 6 completamenti su 6, senza rifarli (%s, %d scritture)' % (r, g1))
    pg.evaluate("_revisore = ['resistenza']"); r, fine = prova('leva D', False)
    ok(r and r['fill'] == 0, 'D) il revisore risponde un’altra cosa: nessun completamento entra (%s)' % r)
    browser.close()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
for e in err: print('  ' + e)
