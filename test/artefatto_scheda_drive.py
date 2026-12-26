"""Voce 98 (15/12/2026): la scheda «Google Drive» di Altro › I miei dati e i punti allineati, provati nelle due build vere in Chromium a 360 px.
- A PWA (dist/): invariata. Senza account c'è «Accedi con Google» e il testo sulla cartella «Calendario personale»;
    nessuna parola del testo dell'artefatto.
- B artefatto (dist-artefatto/, rifatta qui con build-artefatto.mjs): niente «Accedi con Google» né accesso/login; il testo dice
    connettore, ritorno alla PWA (17/12), 10 MB e copia nell'area privata di Claude. «Copia ora» chiama Artefatto.sincronizza e «Prova Drive»
    Artefatto.provaDrive (non Drive.login); i due pulsanti stanno su una riga e dentro la scheda a 360 px («Aggiorna dalla PWA»,
    ponte parte 1, sta nella riga sotto: lo prova test/ponte_dati.py).
- C allineamento (A = PWA invariata, B = artefatto): «Cancella i dati da qui» (la copia di Claude li riporta), specchio di Google
    Calendar (GCal.attivo e interruttore), «Carica file» degli allegati, avviso di «Salva su Drive» degli appunti, «Collega Google
    Drive» nell'avviso del Piano vuoto di Studio e nel menu lungo di Altro.
- nessun errore JS nelle due build.
Servizi simulati: nessun runtime del visore (window.claude assente), quindi la copia risponde «non disponibile qui» e il connettore
risponde con un errore; Drive.login sostituito da un contatore per provare che non si apre l'accesso Google."""
import os, re, subprocess
from playwright.sync_api import sync_playwright
from comune import artefatto, servi, attesa

QUI = os.path.dirname(os.path.abspath(__file__))
RAD = os.path.join(QUI, '..')
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv1, base1 = servi(os.path.join(RAD, 'dist'))
srv2, base2 = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

SCHEDA = "() => [...document.querySelectorAll('section.card')].find(s => s.querySelector('h2')?.textContent === 'Google Drive')"
PAROLE_ARTEFATTO = ('connettore', 'torna alla PWA', '10 MB', 'area privata di Claude')   # 17/12: con create_file il ponte scrive (l'esito dell'invio: ponte_dati H)

def allineamento(pg, art, sig):
    t = pg.evaluate("() => document.body.innerText")
    ok(('Cancella i dati da qui' in t) != art, sig + ' «Cancella i dati da qui» ' + ('assente' if art else 'presente'))
    pg.evaluate("Stato.salva({ ...imp(), gcal: true }); UI.altroSez = 'calendario'; vai('altro'); 0")
    pg.wait_for_selector('h2:text-is("Google Calendar e file .ics")')
    g = pg.evaluate("""() => { const s = [...document.querySelectorAll('section.card')].find(x => x.querySelector('h2')?.textContent === 'Google Calendar e file .ics');
      return { cb: !!s.querySelector('input[aria-label="Specchio su Google Calendar"]'), t: s.innerText, attivo: GCal.attivo(), ics: [...s.querySelectorAll('button')].map(b => b.textContent) }; }""")
    if art: ok(not g['cb'] and 'sola lettura' in g['t'] and not g['attivo'], sig + ' specchio Google Calendar: niente interruttore, frase di sola lettura, GCal spento anche con gcal acceso')
    else: ok(g['cb'] and 'sola lettura' not in g['t'] and g['attivo'], sig + ' specchio Google Calendar invariato')
    ok('Importa .ics' in g['ics'] and 'Esporta .ics' in g['ics'], sig + ' file .ics presenti')
    pg.evaluate("Stato.salva({ ...imp(), gcal: false }); 0")
    pg.evaluate("apriEvento(); 0"); pg.wait_for_selector('.allegati', state='attached')
    a = pg.evaluate("() => ({ t: document.querySelector('.allegati').textContent, b: [...document.querySelectorAll('button')].map(b => b.textContent) })")
    if art: ok(a['t'] == 'Nessun allegato.' and 'Carica file' not in a['b'], sig + ' allegati: niente «Carica file» né «Collega Google Drive da Altro» (%s)' % a['t'])
    else: ok('Collega Google Drive' in a['t'] and 'Carica file' in a['b'], sig + ' allegati invariati')
    pg.keyboard.press('Escape'); pg.wait_for_selector('.allegati', state='detached')
    pg.evaluate("chiediDrive({ id: 'a1', type: 'appunto', updatedAt: 1, titolo: 'x', testo: 'y' }, true); 0")
    pg.wait_for_function("(atteso) => [...document.querySelectorAll('.avviso, [role=status], .toast')].some(x => x.textContent.includes(atteso))", arg='sola lettura' if art else 'Collega Google Drive')
    av = pg.evaluate("() => [...document.querySelectorAll('.avviso, [role=status], .toast')].map(x => x.textContent).join(' | ')")
    ok(('sola lettura' in av) if art else ('Collega Google Drive' in av), sig + ' «Salva su Drive» di un appunto: %s' % av[:90])
    # 19/12 (Studio a 3 viste): i primi passi della vista Schede sono diventati l'avviso nello stato vuoto del Piano
    pp = pg.evaluate("() => { const e = avvisoDatiLocali(); if (e) document.body.appendChild(e); const s = e ? e.innerText : ''; if (e) e.remove(); return s; }")
    ok(('Collega Google Drive' not in pp) if art else ('Collega Google Drive' in pp), sig + ' avviso dei dati locali nel Piano vuoto ' + ('senza' if art else 'con') + ' «Collega Google Drive»')
    ml = pg.evaluate("() => MenuLungo.sezione('altro').map(v => v.t)")
    ok(('Sincronizza ora' in ml) if art else ('Collega Google Drive' in ml), sig + ' menu lungo di Altro: %s' % ml)

with sync_playwright() as p:
    br = p.chromium.launch()
    def apri(base):
        pg = br.new_context(viewport={'width': 360, 'height': 780}).new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
        pg.evaluate("UI.altroSez = 'dati'; vai('altro'); 0")
        pg.wait_for_function("() => !!(" + SCHEDA + ")()")
        return pg, errs

    # ---------- A. PWA ----------
    pg, errs = apri(base1)
    t = pg.evaluate("() => (" + SCHEDA + ")().textContent")
    ok('Accedi con Google' in t and 'Calendario personale' in t, 'A PWA: accesso Google e cartella «Calendario personale» come prima')
    ok(not any(x in t for x in PAROLE_ARTEFATTO) and 'Prova Drive' not in t, 'A PWA: nessun testo dell\'artefatto')
    ok(pg.evaluate("() => typeof Artefatto === 'undefined'"), 'A PWA: il chunk artefatto.js non si carica')
    allineamento(pg, False, 'C/A')
    ok(not errs, 'A nessun errore JS: %s' % errs[:3])

    # ---------- B. artefatto ----------
    pg, errs = apri(base2)
    pg.wait_for_function("() => (" + SCHEDA + ")().querySelector('button')?.textContent === 'Copia ora'", timeout=10000)
    t = pg.evaluate("() => (" + SCHEDA + ")().textContent")
    ok('Accedi con Google' not in t and 'accesso' not in t.lower() and 'login' not in t.lower(), 'B artefatto: niente accesso Google né login')
    ok(all(x in t for x in PAROLE_ARTEFATTO), 'B artefatto: connettore, ritorno alla PWA, 10 MB, area privata di Claude')
    ok('Calendario personale' not in t and 'Collega il tuo Google Drive' not in t, 'B artefatto: niente testo della sync della PWA')
    # i pulsanti chiamano le funzioni interne del chunk: si prova l'effetto vero senza runtime del visore (copia «non disponibile qui»)
    pg.evaluate("() => { window.__c = { login: 0 }; Drive.login = () => { __c.login++; }; }")
    pos = pg.evaluate("""() => { const s = (""" + SCHEDA + """)(), b = [...s.querySelector('.bottoni').children], r = s.getBoundingClientRect();
      return { nomi: b.map(x => x.textContent), top: b.map(x => Math.round(x.getBoundingClientRect().top)),
               dentro: b.every(x => x.getBoundingClientRect().right <= r.right + 0.5), largo: document.documentElement.scrollWidth }; }""")
    ok(pos['nomi'] == ['Copia ora', 'Prova Drive'], 'B pulsanti: %s' % pos['nomi'])
    ok(len(set(pos['top'])) == 1 and pos['dentro'] and pos['largo'] <= 360, 'B a 360 px: pulsanti su una riga, dentro la scheda, niente scorrimento (%s)' % pos)
    ok(pg.evaluate("() => Drive.stato.sync") != 'attesa', 'B prima del tocco la copia non è partita (fuori da Claude non parte da sola)')
    pg.click('section.card:has(h2:text-is("Google Drive")) button:text-is("Copia ora")')
    ok(attesa(lambda: pg.wait_for_function("() => Drive.stato.sync === 'attesa' && /area di Claude/.test(Drive.stato.messaggio)", timeout=10000)), 'B «Copia ora» avvia la copia di Claude (qui senza runtime: «non disponibile qui»)')
    pg.click('section.card:has(h2:text-is("Google Drive")) button:text-is("Prova Drive")')
    pg.wait_for_selector('text=/connettore|Claude/', timeout=10000)
    ok(pg.evaluate("() => __c.login") == 0, 'B «Prova Drive» non apre l\'accesso Google')
    allineamento(pg, True, 'C/B')
    ok(not errs, 'B nessun errore JS: %s' % errs[:3])

    # ---------- D. avvio sicuro (R2, 23/12) nell'artefatto: stesso guasto, stesso rimedio ----------
    app = open(os.path.join(artefatto(), 'app.js'), encoding='utf-8').read()
    rotta, n = re.subn(r'(function vistaOggi\([^{]*\)\s*\{)', r"\1 for (const r of Stato.rec.values()) if (!r.deleted && r.titolo === 'BOMBA') throw new Error('bomba');", app, count=1); ok(n == 1, 'D guasto messo nella prima schermata')
    for giro, ids in (('certo', ['buono', 'rotto']), ('incerto', ['rotto'])):
        pg = br.new_context(viewport={'width': 360, 'height': 780}).new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(base2 + 'index.html'); pg.wait_for_selector('.tabbar')
        pg.evaluate("async ids => { for (const id of ids) await Stato.salva({ id, type: 'appunto', updatedAt: 0, titolo: id === 'rotto' ? 'BOMBA' : 'Lezione', testo: 'testo' }); await Stato.scritto(); }", ids)
        pg.route('**/app.js*', lambda r: r.fulfill(status=200, content_type='application/javascript', body=rotta)); pg.reload(); pg.wait_for_selector('.tabbar')
        z = pg.evaluate("() => ({ parte: Stato.daParte().map(r => r.id), guasta: !!document.querySelector('.vista-guasta'), buono: !!Stato.prendi('buono'), copia: Stato.esportaTutto().some(r => r.id === 'rotto') })")
        ok(z == ({'parte': ['rotto'], 'guasta': False, 'buono': True, 'copia': True} if giro == 'certo' else {'parte': [], 'guasta': True, 'buono': False, 'copia': True}), 'D artefatto, colpevole %s: %s' % (giro, 'da parte da solo, resta nella copia' if giro == 'certo' else 'chiede, non nasconde'))
        ok(not errs, 'D nessun errore JS: %s' % errs[:3]); pg.context.close()
    br.close()

srv1.shutdown(); srv2.shutdown()
print('\n' + ('TUTTO OK' if not err else '%d FALLITI' % len(err)))
raise SystemExit(1 if err else 0)
