"""K-18: dati dell'account rimasti sul dispositivo a chi entra dopo.
I segnalibri del lettore («lettore-pagina») erano l'unica chiave di localStorage dell'account senza prefisso imc-: al cambio
account o con «Esci e cancella» Privacy non la toglieva. Ora la chiave è «imc-lettore-pagina» (la vecchia si migra al primo
uso del lettore e si cancella comunque al cambio account). Profilo biopsicologico e fonti escluse hanno già il prefisso:
qui si fissa che vanno via. Controllo statico: ogni chiave di localStorage nel codice ha il prefisso dell'account
o è una preferenza del dispositivo dichiarata.
Non fatto (M, sincronizzazione): portare questi dati sugli altri dispositivi dell'account.
"""
import os, re, sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# 0. controllo statico sulle chiavi
DISPOSITIVO = {'pref-mano'}           # preferenze del dispositivo (TIENI in 06-privacy.ts)
VECCHIE = {'lettore-pagina'}         # solo per migrarle e cancellarle
fuori = []
for cart, _, files in os.walk(os.path.join(RADICE, 'src')):
    for f in files:
        if not f.endswith('.ts'): continue
        t = open(os.path.join(cart, f), encoding='utf-8').read()
        chiavi = re.findall(r"localStorage\.(?:getItem|setItem|removeItem)\('([^']+)'", t)
        for nome in set(re.findall(r"localStorage\.(?:getItem|setItem|removeItem)\(([A-Z_][A-Z_0-9]*)\b", t)):
            chiavi += re.findall(r"\b" + nome + r"\s*=\s*'([^']+)'", t)
        fuori += [(f, k) for k in chiavi if not re.match(r'^(imc-|trova-)', k) and k not in DISPOSITIVO | VECCHIE]
ok(not fuori, 'ogni chiave di localStorage ha il prefisso dell\'account o è del dispositivo (%s)' % fuori)

srv, BASE = servi()
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')

    # 1. migrazione dei segnalibri salvati con la chiave vecchia
    pg.evaluate("localStorage.setItem('lettore-pagina', JSON.stringify({ 'pdf-k18': 7 }))")
    pg.evaluate("caricaChunk('lettore.js', () => typeof Lettore !== 'undefined')")
    pg.wait_for_function("() => typeof Lettore !== 'undefined'")
    r = pg.evaluate("[Lettore.ultima('pdf-k18'), localStorage.getItem('lettore-pagina'), localStorage.getItem('imc-lettore-pagina')]")
    ok(r[0] == 7 and r[1] is None and r[2] == '{"pdf-k18":7}', 'segnalibri migrati alla chiave con prefisso, la vecchia tolta (%s)' % r)

    # 2. cambio account: via segnalibri (anche con la chiave vecchia), profilo bio e fonti escluse; resta la preferenza della mano
    pg.evaluate("""() => { localStorage.setItem('lettore-pagina', '{"x":2}'); localStorage.setItem('imc-profilo-bio', '{"cronotipo":"serale"}');
      localStorage.setItem('imc-centro-esclusi', '["Fonte privata"]'); localStorage.setItem('pref-mano', 'sinistra'); localStorage.setItem('imc-rami', '1'); localStorage.setItem('imc-rami-su', '1'); Privacy.pulisciLocalStorage(true); }""")
    resto = pg.evaluate("['imc-lettore-pagina', 'lettore-pagina', 'imc-profilo-bio', 'imc-centro-esclusi', 'pref-mano'].map(k => localStorage.getItem(k))")
    ok(resto[:4] == [None, None, None, None], 'al cambio account via segnalibri, profilo biopsicologico e fonti escluse (%s)' % resto[:4])
    ok(resto[4] == 'sinistra', 'resta la preferenza del dispositivo (mano)')
    ok(pg.evaluate("['imc-rami', 'imc-rami-su'].map(k => localStorage.getItem(k))") == ['1', None], 'resta anche la scelta del layout (N59), è di chi usa questo dispositivo')
    tieni = open(os.path.join(cart, '..', '06-privacy.ts'), encoding='utf-8').read().split('const TIENI = new Set([')[1].split(']')[0]; ok(all("'%s'" % k in tieni for k in ('imc-rami', 'imc-non-salvati', 'pref-mano')), 'TIENI le nomina, tutte e tre: %s' % tieni); pg.evaluate("localStorage.removeItem('imc-rami')")

    # 3. «Esci soltanto» (tutto=false) non tocca i dati di studio dell'account
    pg.evaluate("() => { localStorage.setItem('imc-lettore-pagina', '{\"y\":3}'); Privacy.pulisciLocalStorage(false); }")
    ok(pg.evaluate("localStorage.getItem('imc-lettore-pagina')") == '{"y":3}', '«Esci soltanto» lascia i segnalibri (come gli altri dati non sensibili)')

    ok(not pagina_err, 'nessun errore di pagina %s' % pagina_err[:2])
    b.close()

srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
sys.exit(1 if err else 0)
