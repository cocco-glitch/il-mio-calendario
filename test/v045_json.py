# Test v0.45: parseJsonSicuro (BP1 §4.6) — think, fence, testo intorno, LaTeX nelle stringhe, riprova unica in IA.chiedi.
import os, http.server, threading, functools, json
from playwright.sync_api import sync_playwright
from comune import servi
RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'   # Windows: con HTTP/1.0 a volte ERR_CONNECTION_RESET
srv, _ = servi(RADICE)
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# (nome, testo restituito dal modello, valore atteso di "e")
CASI = [
    ('frac', r'{"e":"\frac{1}{2}"}', r'\frac{1}{2}'),
    ('beta', r'{"e":"\beta"}', r'\beta'),
    ('text', r'{"e":"5 \text{mol}"}', r'5 \text{mol}'),
    ('times', r'{"e":"2 \times 3"}', r'2 \times 3'),
    ('theta', r'{"e":"\theta"}', r'\theta'),
    ('left/right', r'{"e":"\left( x \right)"}', r'\left( x \right)'),
    ('neq', r'{"e":"a \neq b"}', r'a \neq b'),
    ('già raddoppiato', r'{"e":"\\frac{1}{2}"}', r'\frac{1}{2}'),
    ('\\n vero + parola italiana', r'{"e":"riga1\nnuovo"}', 'riga1\nnuovo'),
    ('\\n vero + Maiuscola', r'{"e":"A\nB"}', 'A\nB'),
    ('think + fence + testo dopo', '<think>{bozza}</think>```json\n{"e":"ok"}\n```\nSpero vada bene {x}', 'ok'),
    ('graffa dentro stringa', r'{"e":"usa } e ] qui"} coda', 'usa } e ] qui'),
    ('think non chiuso (gpt-oss troncato)', 'ragiono...</think>{"e":"x"}', 'x'),
    # oltre ai 13 di BP1
    ('unicode \\u00e8 intatto', r'{"e":"perchè"}', 'perchè'),
    ('LaTeX inline \\( \\) e \\,', r'{"e":"\(x\,y\)"}', r'\(x\,y\)'),
    ('virgolette escapate', r'{"e":"detto \"ciao\""}', 'detto "ciao"'),
    ('\\ce chimica', r'{"e":"\ce{H2O}"}', r'\ce{H2O}'),
    # 22/12: forma un po' sbagliata riparata qui, senza chiedere di nuovo (solo dopo che la lettura normale non riesce)
    ('a capo vero nella stringa', '{"e":"uno\ndue"}', 'uno\ndue'), ('a capo di Windows', '{"e":"uno\r\ndue"}', 'uno\ndue'), ('tab vero', '{"e":"uno\tdue"}', 'uno\tdue'),
    ('virgole finali', '{"e":["a","b",],}', ['a', 'b']), ('a capo vero, virgola finale, LaTeX e virgolette', '{"e":"\\frac{1}{2}\ndetto \\"a, ]\\",",\n}', '\\frac{1}{2}\ndetto "a, ]",'),
    # 22/12: «\n» + parola «e» (o «e.g.») = a capo, non \ne; nel dubbio resta com'era
    ('a capo + e', r'{"e":"La cellula cresce\ne poi si divide"}', 'La cellula cresce\ne poi si divide'), ('punto, due a capo + e', r'{"e":"Fine.\n\ne quindi basta"}', 'Fine.\n\ne quindi basta'),
    ("a capo + e l'altro", r'{"e":"il primo termine\ne l’altro"}', 'il primo termine\ne l’altro'), ('a capo + e.g.', r'{"e":"Some organs,\ne.g. the liver"}', 'Some organs,\ne.g. the liver'),
]
# forme che sono (o possono essere) formule: identiche a prima
CONTRARI = [r'$a \ne b$', r'$alfa\ne beta$', r'a \ne b', r'a\ne b', r'x\ne 0', r'pH\ne pOH', r'\ne 0', r'\nu', r'\nu = c/\lambda', r'$\nu$', r'velocità\nu media', r'A \to B', r'glucosio\to piruvato', r'$A\to B$',
            r'\neq', r'\neq 0', r'$a \neq b$', r'massa\neq energia', r'\(massa\ne energia\)', r'massa\ne energia se E=0', r'Diverso: massa \ne energia', r'\frac{a}{b}\ne 1']


with sync_playwright() as p:
    pg = p.chromium.launch().new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    for nome, raw, att in CASI:
        r = pg.evaluate("r => { try { return IA.parseJsonSicuro(r).e; } catch (e) { return 'ERRORE ' + e.message; } }", raw)
        ok(r == att, 'parse %s%s' % (nome, '' if r == att else ' → %r (atteso %r)' % (r, att)))
    for x in CONTRARI:
        r = pg.evaluate("r => IA.parseJsonSicuro(r).e", '{"e":"' + x + '"}'); ok(r == x, 'formula intatta: %s%s' % (x, '' if r == x else ' → %r' % r))
    for nome, x in (('troncata nella stringa', '{"e":"uno\ndue'), ('troncata dopo una virgola', '{"e":["a","b",'), ('troncata con virgola finale dentro', '{"q":[{"e":"a",},'), ('virgolette non chiuse bene', '{"e":"il "quanto"\nx"}'), ('valore mancante', '{"e":,}')):
        r = pg.evaluate("r => { try { return JSON.stringify(IA.parseJsonSicuro(r)); } catch (e) { return 'ERRORE'; } }", x); ok(r == 'ERRORE', 'non si ripara, si chiede di nuovo: %s (%s)' % (nome, r))
    r = pg.evaluate("r => IA.parseJsonSicuro(r)", '[{"a":1},{"a":2}] fine')
    ok(r == [{'a': 1}, {'a': 2}], 'array al primo livello')
    r = pg.evaluate("r => { try { IA.parseJsonSicuro(r); return 'nessun errore'; } catch (e) { return e.message; } }", 'non ho JSON da darti')
    ok('JSON' in r, 'testo senza JSON → errore chiaro: ' + r)

    # 22/12: forma riparabile → una richiesta sola; troncata → la seconda parte ancora
    r = pg.evaluate("""async () => { localStorage.setItem('imc-groq-chiave', 'gsk_finta'); const vero = window.fetch, out = [];
      for (const primo of ['{"e":"uno\\ndue",}', '{"e":"uno\\ndue']) { let n = 0;
        window.fetch = async u => String(u).endsWith('/models') ? new Response(JSON.stringify({ data: [{ id: 'openai/gpt-oss-120b' }] }), { status: 200 }) : new Response(JSON.stringify({ choices: [{ message: { content: n++ ? '{"e":"seconda"}' : primo } }] }), { status: 200 });
        const x = await IA.chiedi([{ role: 'user', content: 'dammi JSON ' + out.length }], 'genera'); out.push([x.j.e, n]); }
      window.fetch = vero; return out; }""")
    ok(r == [['uno\ndue', 1], ['seconda', 2]], 'forma riparabile: una richiesta sola; risposta troncata: si chiede di nuovo (%s)' % r)
    # IA.chiedi: prima risposta illeggibile → una sola riprova con richiesta di JSON valido
    r = pg.evaluate("""async () => {
      localStorage.setItem('imc-groq-chiave', 'gsk_finta'); const chiamate = []; let n = 0;
      window.fetch = async (url, op) => {
        if (String(url).endsWith('/models')) return new Response(JSON.stringify({ data: [{ id: 'openai/gpt-oss-120b' }] }), { status: 200 });
        const b = JSON.parse(op.body); chiamate.push(b.messages.length); n++;
        const testo = n === 1 ? 'Ecco: {"e": "non chiuso' : '{"e":"\\\\frac{1}{2}"}';
        return new Response(JSON.stringify({ choices: [{ message: { content: testo } }] }), { status: 200 });
      };
      const out = await IA.chiedi([{ role: 'user', content: 'dammi JSON' }], 'genera');
      return { e: out.j.e, chiamate, ultimo: '' };
    }""")
    ok(r['e'] == r'\frac{1}{2}' and len(r['chiamate']) == 2 and r['chiamate'][1] == 3, 'riprova unica dopo JSON illeggibile: %s' % r)

print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
