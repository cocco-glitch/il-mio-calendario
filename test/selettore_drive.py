"""24/12/2026 (N36, chiesto dall'utente: ~20 PDF di lezioni coi nomi strani; si trovavano solo cercando per nome): il selettore di Drive.
- S1 «Cartelle»: da Il mio Drive col percorso, prima le cartelle, numeri in ordine (2 prima di 10), solo il tipo chiesto; «Seleziona tutti (N)» prende solo i file della cartella aperta, anche oltre una pagina di risposte;
- S2 la scelta resta cambiando cartella, scheda, ricerca; il tasto conta i file e li restituisce tutti; S3 l'ultima cartella si ricorda; sparita, o di un altro account, si riparte da Il mio Drive;
- S4 «Recenti»: 40 alla volta con «Mostra altri», mai in silenzio; S5 rete caduta, accesso scaduto, guasto a metà: frase chiara, «Riprova» («Accedi»), scelta intatta;
- S6 una risposta in ritardo non copre la cartella aperta dopo; un collegamento vale il file a cui porta; S7 cartelle (mazzi, appunti): come prima, senza schede; S8 360, 390, 430 px e testo 1,25.
Dati inventati (due materie, italiano e inglese). Simulato: Google Drive. FOTO=cartella salva le schermate."""
import json, os, re, threading
from urllib.parse import urlparse, parse_qs
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo
srv, BASE = servi(); err = []
PDF, CART, COLL = 'application/pdf', 'application/vnd.google-apps.folder', 'application/vnd.google-apps.shortcut'
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
class Drv(Drive):
    """Elenchi a pagine come Google (al più `pagina` file a risposta, col segnalibro), 404 per una cartella che non c'è, guasti a comando."""
    def __init__(s): super().__init__(); s.pagina = 1000; s.guasto = None; s.elenchi = []
    def metti(s, i, nome, padre='root', mime=PDF, g=1, mb=2.5, **k): s.f[i] = {'id': i, 'name': nome, 'parents': [padre], 'mimeType': mime, 'modifiedTime': '2026-12-%02dT10:00:%02d.000Z' % (g, len(s.f) % 60), **({'size': str(int(mb * 1e6))} if mime == PDF else {}), **k}
    def chiama(s, metodo, url, corpo):
        u = urlparse(url); q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if metodo != 'GET' or not u.path.endswith('/files') or 'pageSize' not in q: return super().chiama(metodo, url, corpo)
        s.elenchi.append(q)
        if s.guasto and (r := s.guasto(q)): return r
        t = q['q']; par = re.search(r"'([^']+)' in parents", t); nome = re.search(r"name contains '([^']+)'", t); si = re.search(r"mimeType = '([^']+)'", t); no = re.search(r"mimeType != '([^']+)'", t)
        if par and par[1] != 'root' and par[1] not in s.f: return [404, '{"error":{"code":404,"message":"File not found: ."}}']
        l = [x for x in s.f.values() if not x.get('trashed') and (not par or par[1] in x['parents']) and (not nome or nome[1].lower() in x['name'].lower()) and (not si or x['mimeType'] == si[1]) and (not no or x['mimeType'] != no[1])]
        l.sort(key=lambda x: x['modifiedTime'], reverse=True); a = int(q.get('pageToken', 0)); n = min(int(q['pageSize']), s.pagina)
        return [200, json.dumps({'files': l[a:a + n], **({'nextPageToken': str(a + n)} if a + n < len(l) else {})})]
def drive():
    d = Drv(); d.metti('uni', 'Università', mime=CART); d.metti('lab', 'Lab reports', mime=CART); d.metti('fis', 'Fisiologia', 'uni', CART); d.metti('sto', 'Modern History', 'uni', CART); d.metti('vuota', 'Vuota', 'uni', CART)
    for i in range(1, 19): d.metti('lz%d' % i, ('Lezione %d' % i if i % 3 else 'scan_%04d (%d)' % (i * 37, i)) + '.pdf', 'fis', g=i, mb=i / 2)
    d.metti('nota', 'appunti.txt', 'fis', 'text/plain'); d.metti('sub', 'Vecchie', 'fis', CART); d.metti('sv', 'Vecchia.pdf', 'sub')
    for i in range(1, 4): d.metti('h%d' % i, 'Week %d - The Cold War.pdf' % i, 'sto')
    d.metti('radice', 'Dispensa.pdf'); d.metti('orig', 'Prof slides.pdf', 'altrui', g=2); d.metti('coll', 'Slide del prof', 'uni', COLL, shortcutDetails={'targetId': 'orig', 'targetMimeType': PDF})
    return d
APRI = "o => { window.__r = null; void scegliFileDrive(o).then(r => { window.__r = r; }); }"
PDFM = {'mime': PDF, 'multi': True, 'titolo': 'PDF da Drive per la Biblioteca'}
fermo = "() => document.querySelector('.lista-file') && !/Cerco…/.test(document.querySelector('.lista-file').textContent)"
def pronto(p): p.wait_for_function(fermo)
def apri(p, o=PDFM): p.evaluate(APRI, o); pronto(p)
nomi = lambda p: p.locator('.lista-file .voce-titolo').all_inner_texts()
def scheda(p, n): p.get_by_role('tab', name=n).click(); pronto(p)
def entra(p, *n):
    for x in n: p.locator('.lista-file button.voce-lista', has_text=x).click(); pronto(p)
def su(p, n): p.locator('.bc-perc button', has_text=n).click(); pronto(p)
def cerca(p, t): p.locator('.foglio input[type=search]').fill(t)
piede = lambda p: p.locator('.foglio-piede .btn')
tutti = lambda p: p.locator('.foglio button', has_text='tutti (')
perc = lambda p: p.evaluate("() => { const n = document.querySelector('.bc-perc'); return n ? [...n.children].map(x => x.textContent).filter(Boolean).join('/') : ''; }")
risultato = lambda p: (p.wait_for_function('() => window.__r'), p.evaluate('() => window.__r.map(x => x.id)'))[1]
def chiudi(p): p.locator('.foglio-testa button', has_text='Chiudi').click(); return risultato(p)
def foto(p, n):
    if os.environ.get('FOTO'): p.wait_for_function("() => document.getAnimations().every(a => a.playState !== 'running')"); p.screenshot(path=os.path.join(os.environ['FOTO'], 'n36-%s.png' % n))
FIS = [n + '.pdf' for n in ['Lezione %d' % i for i in range(1, 19) if i % 3] + ['scan_%04d (%d)' % (i * 37, i) for i in range(3, 19, 3)]]
with sync_playwright() as pw:
    b = pw.chromium.launch(); d = drive(); p = dispositivo(b, BASE, d); p.set_viewport_size({'width': 360, 'height': 740}); p.evaluate("async () => { await Drive.sincronizza(false); }")
    # S1
    apri(p); r0 = nomi(p); ok('Lezione 17.pdf' in r0 and 'appunti.txt' not in r0 and tutti(p).is_hidden() and piede(p).is_disabled(), 'S1 si apre su «Recenti», solo PDF, niente da aggiungere (%d righe)' % len(r0)); foto(p, 'recenti')
    scheda(p, 'Cartelle'); ok(nomi(p) == ['Calendario personale', 'Lab reports', 'Università', 'Dispensa.pdf'] and perc(p) == 'Il mio Drive', 'S1 Il mio Drive: prima le cartelle, poi i PDF (%s)' % nomi(p))
    entra(p, 'Università', 'Fisiologia'); n = nomi(p); ok(n == ['Vecchie'] + FIS and perc(p) == 'Il mio Drive/Università/Fisiologia', 'S1 Fisiologia: %d voci in ordine di numero, senza il file di testo; percorso %s' % (len(n), perc(p)))
    t = tutti(p).inner_text(); tutti(p).click(); ok(t == 'Seleziona tutti (18)' and piede(p).inner_text() == 'Aggiungi 18 file' and tutti(p).inner_text() == 'Togli tutti (18)' and p.locator('.lista-file input:checked').count() == 18, 'S1 «%s» → «%s», caselle tutte segnate' % (t, piede(p).inner_text())); foto(p, 'cartelle')
    s = p.locator('.lista-file label', has_text='Lezione 5.pdf').locator('.voce-sotto').inner_text(); ok(s == '5 dic 2026 · 2,5 MB', 'S1 data e grandezza: «%s»' % s)
    # S2
    p.locator('.lista-file label', has_text='Lezione 5.pdf').click(); ok(piede(p).inner_text() == 'Aggiungi 17 file' and tutti(p).inner_text() == 'Seleziona tutti (18)', 'S2 un tocco sulla riga toglie la casella')
    su(p, 'Università'); entra(p, 'Modern History'); cerca(p, 'week 2'); p.wait_for_function("() => document.querySelectorAll('.lista-file .voce-titolo').length === 1"); t = tutti(p).inner_text(); tutti(p).click()
    ok(t == 'Seleziona tutti (1)' and piede(p).inner_text() == 'Aggiungi 18 file', 'S2 dentro la cartella la ricerca filtra, «tutti» vale per ciò che si vede (%s)' % piede(p).inner_text())
    scheda(p, 'Recenti'); segnati = p.locator('.lista-file input:checked').count(); cerca(p, 'Week'); p.wait_for_function("() => document.querySelectorAll('.lista-file .voce-titolo').length === 3"); uno = p.locator('.lista-file input:checked').count()
    ok(segnati == 18 and uno == 1 and piede(p).inner_text() == 'Aggiungi 18 file', 'S2 la scelta resta in «Recenti» e con la ricerca in tutto Drive (%d, %d)' % (segnati, uno))
    piede(p).click(); r = risultato(p); ok(sorted(r) == sorted(['lz%d' % i for i in range(1, 19) if i != 5] + ['h2']) and p.evaluate("() => window.__r.every(x => x.name && x.mimeType === 'application/pdf' && x.url.startsWith('https://'))") and p.locator('.foglio').count() == 0, 'S2 restituiti %d file, coi campi di prima' % len(r))
    # S3
    apri(p); scheda(p, 'Cartelle'); ok(perc(p) == 'Il mio Drive/Università/Modern History' and piede(p).is_disabled(), 'S3 riparte dall’ultima cartella, con la scelta vuota'); ok(chiudi(p) == [], 'S3 «Chiudi» non aggiunge niente')
    del d.f['sto']; apri(p); scheda(p, 'Cartelle'); ok(perc(p) == 'Il mio Drive' and 'Università' in nomi(p), 'S3 cartella sparita: si riparte da Il mio Drive'); entra(p, 'Università'); chiudi(p)
    p.evaluate("() => { const m = JSON.parse(localStorage.getItem('imc-drive-cartella')); m.e = 'altro@example.org'; localStorage.setItem('imc-drive-cartella', JSON.stringify(m)); }"); apri(p); scheda(p, 'Cartelle'); ok(perc(p) == 'Il mio Drive', 'S3 la cartella di un altro account non si riapre'); chiudi(p)
    # S6 collegamento, cartella vuota
    apri(p); scheda(p, 'Cartelle'); entra(p, 'Università'); p.locator('.lista-file label', has_text='Slide del prof').click(); entra(p, 'Vuota'); v = p.locator('.lista-file').inner_text().strip(); piede(p).click(); ok(risultato(p) == ['orig'] and v == 'Nessun file trovato.', 'S6 un collegamento porta al file vero; cartella vuota: «%s»' % v)
    for i, n, mt in (('c1', 'Slide cancellate', PDF), ('c2', 'Cartella tolta', CART), ('c3', 'Slide nel cestino', PDF)): d.metti(i, n, 'vuota', COLL, shortcutDetails={'targetId': 'via-' + i, 'targetMimeType': mt})
    d.metti('via-c3', 'x.pdf', 'altrui', trashed=True); d.metti('c4', 'Slide buone', 'vuota', COLL, shortcutDetails={'targetId': 'orig', 'targetMimeType': PDF})
    apri(p); scheda(p, 'Cartelle'); q = perc(p); v = p.locator('.lista-file').inner_text(); t = tutti(p).inner_text() if tutti(p).is_visible() else ''; tutti(p).click(); c = p.locator('.lista-file input').count(), p.locator('.lista-file button.voce-lista').count()
    piede(p).click(); r = risultato(p); ok(q == 'Il mio Drive/Università/Vuota' and t == 'Seleziona tutti (1)' and v.count('originale non c’è più') == 3 and c == (1, 0) and r == ['orig'], 'S6 collegamento a un file o una cartella spariti, senza permesso o nel cestino: si vede, col motivo, e non si sceglie né si apre (%s, %s, %s)' % (t, c, r))
    d.metti('c5', 'Slide da Claude', 'vuota', COLL); apri(p); scheda(p, 'Cartelle'); r = p.locator('.lista-file div.voce-lista', has_text='Slide da Claude').all_inner_texts(); chiudi(p); ok(len(r) == 1 and 'Collegamento' in r[0], 'S6 collegamento senza originale nella risposta (connettore di Claude): si vede e lo dice, %s' % r)
    for i in ('c1', 'c2', 'c3', 'c4', 'c5', 'via-c3'): del d.f[i]
    apri(p); scheda(p, 'Cartelle'); su(p, 'Università'); fis = d.f.pop('fis'); entra(p, 'Fisiologia'); e = p.locator('.lista-file').inner_text(); ok(perc(p) == 'Il mio Drive/Università/Fisiologia' and 'non trovato' in e, 'S5 cartella sparita mentre si naviga: lo dice e resta lì (%s: %s)' % (perc(p), e.replace('\n', ' '))); d.f['fis'] = fis; chiudi(p)
    # S4
    for i in range(100): d.metti('m%d' % i, 'Paper %d.pdf' % i, 'lab', g=20)
    apri(p); a = len(nomi(p)); p.locator('.lista-file label').first.click(); altri = p.locator('.foglio button', has_text='Mostra altri'); altri.click(); pronto(p); c = len(nomi(p)); altri.click(); pronto(p); altri.click(); pronto(p); tot = len(nomi(p))
    ok((a, c) == (40, 80) and tot == sum(x['mimeType'] == PDF for x in d.f.values()) and altri.count() == 0 and piede(p).inner_text() == 'Aggiungi 1 file', 'S4 «Mostra altri»: %d → %d → %d, tutti; la scelta resta' % (a, c, tot))
    d.pagina = 30; scheda(p, 'Cartelle'); p.locator('.foglio .bc-perc button').first.click() if perc(p) != 'Il mio Drive' else None; pronto(p); entra(p, 'Lab reports'); t = tutti(p).inner_text(); d.pagina = 1000; ok(t == 'Seleziona tutti (100)', 'S1 cartella su 4 pagine di risposte: «%s»' % t); tutti(p).click()
    # S5
    d.guasto = lambda q: [401, 'no'] ; su(p, 'Il mio Drive'); e = p.locator('.lista-file').inner_text(); ok('ccedi a Google' in e and p.get_by_role('button', name='Accedi').count() == 1 and p.get_by_role('button', name='Riprova').count() == 1 and piede(p).inner_text() == 'Aggiungi 100 file', 'S5 accesso scaduto: «%s»' % e.replace('\n', ' ')); foto(p, 'accesso')
    d.guasto = None; p.get_by_role('button', name='Accedi').click()
    try: p.wait_for_function("() => [...document.querySelectorAll('.lista-file .voce-titolo')].some(x => x.textContent === 'Università')", timeout=6000); a = True
    except Exception: a = False; p.get_by_role('button', name='Riprova').click(); pronto(p)
    ok(a and piede(p).inner_text() == 'Aggiungi 100 file', 'S5 dopo «Accedi» l’elenco torna da solo, con la scelta')
    d.guasto = lambda q: [500, 'backendError']; entra(p, 'Università'); e = p.locator('.lista-file').inner_text(); ok('guasto momentaneo' in e and p.get_by_role('button', name='Accedi').count() == 0, 'S5 Drive guasto: «%s»' % e.replace('\n', ' '))
    p.evaluate("() => { window.__senzaRete = true; }"); p.get_by_role('button', name='Riprova').click(); pronto(p); e = p.locator('.lista-file').inner_text(); p.evaluate("() => { window.__senzaRete = false; }"); d.guasto = None; ok('Connessione assente' in e, 'S5 senza rete: «%s»' % e.replace('\n', ' '))
    p.get_by_role('button', name='Riprova').click(); pronto(p); ok('Fisiologia' in nomi(p) and piede(p).inner_text() == 'Aggiungi 100 file', 'S5 «Riprova» riapre la cartella, la scelta è ancora lì')
    d.pagina = 30; su(p, 'Il mio Drive'); d.guasto = lambda q: [500, 'backendError'] if q.get('pageToken') else None; entra(p, 'Lab reports'); ok(nomi(p) == [] and tutti(p).is_hidden(), 'S5 cartella letta a metà: niente elenco monco né «Seleziona tutti» parziale'); d.guasto = None; d.pagina = 1000
    scheda(p, 'Recenti'); d.guasto = lambda q: [500, 'backendError'] if q.get('pageToken') else None; p.locator('.foglio button', has_text='Mostra altri').click(); pronto(p); a = len(nomi(p)); d.guasto = None; p.get_by_role('button', name='Riprova').click(); pronto(p); ok(a == 40 and len(nomi(p)) == 80, 'S5 «Mostra altri» non riesce: le %d righe restano, «Riprova» continua (%d)' % (a, len(nomi(p)))); chiudi(p)
    # S6 ritardo: Il mio Drive risponde dopo la cartella aperta dopo
    apri(p); p.evaluate("() => { const vera = Drive.api; window.__lenta = null; Drive.api = (a, o) => /'root'/.test(o?.query?.q || '') ? new Promise(ok => { window.__lenta = () => ok(vera(a, o)); }) : vera(a, o); }")
    p.get_by_role('tab', name='Cartelle').click(); p.wait_for_function('() => window.__lenta'); scheda(p, 'Recenti'); prima = nomi(p); p.evaluate("async () => { window.__lenta(); await Drive.api('files', { query: { q: \"'uni' in parents\", pageSize: '5' } }); }"); ok(nomi(p) == prima and p.locator('.bc-perc').count() == 0, 'S6 una risposta in ritardo non copre l’elenco aperto dopo'); chiudi(p); p.context.close()
    # S7
    p = dispositivo(b, BASE, d); p.evaluate("async () => { await Drive.sincronizza(false); }"); apri(p, {'mime': CART, 'multi': True, 'titolo': 'Cartelle di appunti'})
    ok(p.get_by_role('tab').count() == 0 and 'Fisiologia' in nomi(p) and not any('.pdf' in x for x in nomi(p)), 'S7 cartelle: elenco di sole cartelle, senza schede'); cerca(p, 'Lab'); p.wait_for_function("() => document.querySelectorAll('.lista-file .voce-titolo').length === 1"); p.locator('.lista-file label').click(); t = piede(p).inner_text(); piede(p).click(); ok(t == 'Aggiungi 1 cartella' and risultato(p) == ['lab'], 'S7 si cerca e si sceglie come prima: «%s»' % t)
    apri(p, {'multi': True, 'titolo': 'File di appunti'}); scheda(p, 'Cartelle'); entra(p, 'Università', 'Fisiologia'); ok('appunti.txt' in nomi(p) and tutti(p).inner_text() == 'Seleziona tutti (19)', 'S7 senza un tipo chiesto si vedono tutti i file'); chiudi(p)
    apri(p, {'titolo': 'Un file'}); p.locator('.lista-file button.voce-lista').first.click(); ok(len(risultato(p)) == 1 and p.locator('.foglio').count() == 0, 'S7 scelta singola: un tocco e chiude'); p.context.close()
    # S8
    for larg, scala in ((360, 1), (390, 1), (430, 1), (360, 1.25)):
        p = dispositivo(b, BASE, d); p.set_viewport_size({'width': larg, 'height': 740}); p.evaluate("async s => { await Stato.salva({ ...imp(), scala: s }, true); applicaTema(); await Drive.sincronizza(false); }", scala); apri(p); scheda(p, 'Cartelle'); entra(p, 'Università', 'Fisiologia'); tutti(p).click()
        r = p.evaluate("""() => { const f = document.querySelector('.foglio'), v = [...f.querySelectorAll('button, label.voce-lista')].filter(x => x.offsetParent), k = f.querySelector('.foglio-piede .btn').getBoundingClientRect();
          return [v.filter(x => { const r = x.getBoundingClientRect(); return r.left < 0 || r.right > innerWidth + .5; }).length, Math.round(Math.min(...v.map(x => x.getBoundingClientRect().height))), k.bottom <= innerHeight && k.top > 0, f.scrollWidth <= f.clientWidth]; }""")
        ok(r[0] == 0 and r[1] >= 36 and r[2] and r[3], 'S8 %d px, testo %s: niente fuori, il più basso %d px, «Aggiungi» sempre in vista' % (larg, scala, r[1])); foto(p, '%d-%s' % (larg, scala)); ok(not p.errori, 'nessun errore JS %s' % p.errori); p.context.close()
    b.close()
print('\nTUTTO OK' if not err else '\nERRORI: %d' % len(err)); raise SystemExit(1 if err else 0)
