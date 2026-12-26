"""24/12/2026 (N39, segnalazione dell'utente: 50 PDF scelti da Drive, l'app riparte da Oggi e in Biblioteca ce ne sono 37). Drive finto, dati inventati.
- N1 50 PDF, «Fatto» toccato a metà e versione nuova dell'app sul sito nello stesso momento: nessuna ricarica, 50 su 50, tutti nella cartella; si vede a che punto è e l'esito arriva a foglio chiuso;
- N2 modulo di un'altra versione prima della scelta: lo dice subito, non si sceglie niente e niente entra a metà;
- N3 guasto a metà: dice quanti sono entrati e i nomi di chi manca; riscelti tutti, entrano solo i mancanti;
- N5 app chiusa a metà: gli entrati restano, riscegliere tutto non fa doppioni;
- N4 nomi che cambiano solo per punteggiatura, accenti o alfabeto: un libro per file, mai due file diversi insieme in silenzio; «Trattato 1-20», «21-40» sono un libro solo, e si dice in quanti libri;
  un libro che c'era già, anche rinominato, tiene il suo id e riceve la versione nuova; accenti scritti in due modi (Mac e Windows) sono lo stesso nome.
- N6 rete assente e N7 accesso scaduto a metà aggiunta: entrano tutti, e poi arrivano sull'altro dispositivo una volta sola; N8 quasi omonimi aggiunti in ordine diverso su due dispositivi: nessuno perso (i doppioni sono 6g.1.m, aperta).
Uso: python3 test/aggiunta_drive.py"""
import json, os, re, shutil, tempfile
from urllib.parse import urlparse, parse_qs
from playwright.sync_api import sync_playwright
from comune import attesa, servi
from drive_finto import Drive, dispositivo, sync, tutto_su

dist = os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist'); tmp = tempfile.mkdtemp(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
def leggi(f): return open(f, encoding='utf-8').read()
ID = re.search(r"const CACHE = 'imc-([a-z0-9]+)'", leggi(os.path.join(dist, 'sw.js'))).group(1)
def esce(d):
    """Sul sito arriva una versione dopo: la stessa build con un altro id, in ogni file dove build.mjs lo scrive (come build_diverse.py)."""
    for f in os.listdir(d):
        if f.endswith('.js'):
            t = leggi(os.path.join(d, f)); t2 = t.replace(ID, 'bbbbb222').replace('IB="%s"' % ID[-4:], 'IB="b222"', 1)
            if t2 != t: open(os.path.join(d, f), 'w', encoding='utf-8').write(t2)
class Drv(Drive):
    """Gli elenchi del selettore: i file o le cartelle dentro una cartella."""
    def chiama(s, metodo, url, corpo):
        q = {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}
        if metodo != 'GET' or 'pageSize' not in q: return super().chiama(metodo, url, corpo)
        t = q['q']; par = re.search(r"'([^']+)' in parents", t); si = re.search(r"mimeType = '([^']+)'", t); no = re.search(r"mimeType != '([^']+)'", t)
        return [200, json.dumps({'files': [x for x in s.f.values() if (not par or par[1] in (x.get('parents') or [])) and (not si or x.get('mimeType') == si[1]) and (not no or x.get('mimeType') != no[1])]})]
def drive(nomi):
    d = Drv(); d.f['fis'] = {'id': 'fis', 'name': 'Lezioni', 'parents': ['root'], 'mimeType': 'application/vnd.google-apps.folder', 'modifiedTime': '2026-12-01T10:00:00Z'}
    for i, n in enumerate(nomi): d.f['p%d' % i] = {'id': 'p%d' % i, 'name': n + '.pdf', 'parents': ['fis'], 'mimeType': 'application/pdf', 'modifiedTime': '2026-12-02T10:00:00Z', 'size': '4000000'}
    return d
STATO = "() => { const l = Stato.tutti('libro').filter(l => l.pdf.some(p => /^p\\d/.test(p.id || ''))); return { libri: l.length, pdf: l.flatMap(l => l.pdf).length, posto: l.filter(l => Cartelle.nome(Cartelle.di(l.id)) === 'Fisica').length }; }"
# ogni libro ci mette 25 ms a trovare la cartella: c'è il tempo di toccare «Fatto»; `rompi` = il numero del libro che fallisce
LENTO = "rompi => { const v = Cartelle.sposta; window.__k = 0; Cartelle.sposta = async (...a) => { await new Promise(r => setTimeout(r, 25)); if (++__k === rompi) throw new Error('guasto finto'); return v(...a); }; }"
with sync_playwright() as pw:
    br = pw.chromium.launch(); n = 0
    def app(d):
        global n
        n += 1; sito = os.path.join(tmp, 's%d' % n); shutil.copytree(dist, sito); srv, base = servi(sito); pg = dispositivo(br, base, d); pg.set_viewport_size({'width': 360, 'height': 780})
        pg.evaluate("async () => { await Drive.sincronizza(false); await Stato.salva({ id: 'mat-FIS', type: 'materia', updatedAt: 0, codice: 'FIS', nome: 'Fisica' }); await caricaBibliotecaUI(); window.__c = await Cartelle.crea('Fisica'); await Stato.scritto(); window.prima = 1; vai('biblioteca'); }")
        pg.locator('.bc-cart', has_text='Fisica').first.click(); return sito, srv, pg
    def scegli(pg, quanti):
        """Aggiungi › materia › Da Drive › cartella › «Seleziona tutti»; resta da toccare il tasto col numero."""
        pg.locator('button', has_text='Aggiungi').first.click(); m = pg.locator('.foglio select').first; m.wait_for(); m.select_option(label='Fisica'); pg.locator('.foglio .btn', has_text='Da Drive').click()
        pg.get_by_role('tab', name='Cartelle').click(); riga, tutti = pg.locator('.lista-file button.voce-lista', has_text='Lezioni'), pg.locator('.foglio button', has_text='tutti (%d)' % quanti); riga.or_(tutti).first.wait_for()
        while not tutti.is_visible(): riga.click(); tutti.wait_for()   # la seconda volta il selettore riparte da lì
        tutti.click(); return pg.locator('.foglio-piede .btn').last

    # N1
    d = drive(['Lezione %d' % i for i in range(1, 51)]); sito, srv, pg = app(d); pg.evaluate(LENTO, 0); t = scegli(pg, 50); esce(sito); t.click()
    pg.wait_for_function("() => window.__k >= 5 || !window.prima || /^Errore/.test(document.querySelector('.foglio [aria-live=polite]')?.textContent)"); s = pg.locator('.foglio [aria-live=polite]').first.inner_text() if pg.locator('.foglio').count() else 'app ricaricata'; ok(re.match(r'Aggiungo \d+ di 50… Tieni l’app aperta\.$', s), 'N1 nel foglio si vede a che punto è (%s)' % s)
    if os.environ.get('FOTO'): pg.screenshot(path=os.path.join(os.environ['FOTO'], 'n39-foglio.png'))
    ok(pg.evaluate("() => Schermo.occupato()"), 'N1 mentre aggiunge l’app è occupata'); pg.locator('.foglio button', has_text='Fatto').click(timeout=3000) if s != 'app ricaricata' else None
    detto = lambda t, ms: attesa(lambda: pg.locator('#avvisi .avviso', has_text=re.compile(t)).first.wait_for(timeout=ms)); ok(detto(r'Aggiungo ancora i PDF, \d+ di 50\. Ti avviso quando ho finito', 4000), 'N1 chiuso il foglio: dice che continua')
    if os.environ.get('FOTO'): pg.screenshot(path=os.path.join(os.environ['FOTO'], 'n39-chiuso.png'))
    ok(detto(r'^50 PDF aggiunti da Drive\.', 15000), 'N1 finito a foglio chiuso: lo dice un avviso')
    pg.wait_for_function("() => typeof Stato !== 'undefined' && typeof caricaBibliotecaUI === 'function' && document.querySelector('.tabbar')"); viva = pg.evaluate('() => window.prima === 1'); s = pg.evaluate("async () => { try { await caricaBibliotecaUI(); } catch (_) { return null; } return (%s)(); }" % STATO)
    ok(viva and s == {'libri': 50, 'pdf': 50, 'posto': 50}, 'N1 versione nuova e «Fatto» a metà: nessuna ricarica, 50 su 50 nella cartella (viva %s, %s)' % (viva, s)); ok(not pg.errori, 'N1 nessun errore di pagina %s' % pg.errori[:2]); pg.context.close(); srv.shutdown()

    # N2
    sito, srv, pg = app(drive(['A', 'B'])); esce(sito); pg.locator('button', has_text='Aggiungi').first.click(); m = pg.locator('.foglio select').first; m.wait_for(); m.select_option(label='Fisica'); gia = pg.evaluate("() => typeof MappaPagine !== 'undefined'"); pg.locator('.foglio .btn', has_text='Da Drive').click()
    pg.locator('#avvisi .avviso', has_text='L’app si è aggiornata').wait_for(timeout=9000); s = pg.evaluate(STATO); ok(not gia and s['libri'] == 0 and not pg.locator('.lista-file').count() and 'aggiornata' in pg.locator('.foglio [aria-live=polite]').first.inner_text(), 'N2 moduli di un’altra versione: lo dice prima di far scegliere, niente entra (%s)' % s); pg.context.close(); srv.shutdown()

    # N3
    sito, srv, pg = app(drive(['Week %02d' % i for i in range(1, 21)])); pg.evaluate(LENTO, 13); scegli(pg, 20).click(); pg.locator('.foglio [aria-live=polite]', has_text='Non aggiunti').wait_for(timeout=15000); t = pg.locator('.foglio [aria-live=polite]').first.inner_text(); s = pg.evaluate(STATO)
    ok(re.search(r'^13 PDF aggiunti da Drive\. Non aggiunti \(7\): «Week 14.pdf», «[^»]+», «[^»]+» e altri 4\.$', t) and s['libri'] == 13, 'N3 guasto a metà: quanti e quali (%s)' % t)
    pg.evaluate("() => document.querySelectorAll('dialog[open], .foglio-sfondo').forEach(x => x.remove())"); pg.evaluate("() => vai('biblioteca')"); scegli(pg, 20).click(); pg.locator('.foglio [aria-live=polite]', has_text='aggiunti da Drive').wait_for(timeout=15000); s2 = pg.evaluate(STATO); ok(s2['libri'] == s2['pdf'] == 20, 'N3 riscelti tutti e 20: nessun doppione, nessuno manca (prima %s, poi %s)' % (s, s2)); pg.context.close(); srv.shutdown()
    # N5
    sito, srv, pg = app(drive(['Lab %d' % i for i in range(1, 31)])); pg.evaluate(LENTO, 0); scegli(pg, 30).click(); pg.wait_for_function('() => __k >= 10'); pg.reload(); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => Stato.tutti('libro').length > 0"); pg.evaluate("async () => { await caricaBibliotecaUI(); await Drive.sincronizza(false); vai('biblioteca'); }"); s = pg.evaluate(STATO)
    pg.locator('.bc-cart', has_text='Fisica').first.click(); scegli(pg, 30).click(); pg.locator('.foglio [aria-live=polite]', has_text='aggiunti da Drive').wait_for(timeout=15000); s2 = pg.evaluate(STATO); ok(9 <= s['libri'] < 30 and s2 == {'libri': 30, 'pdf': 30, 'posto': 30}, 'N5 app chiusa a metà: gli entrati restano (%s); riscelti tutti e 30, nessun doppione (%s)' % (s, s2)); pg.context.close(); srv.shutdown()

    # N4
    NOMI = ['Lez 1.2', 'Lez 1-2', 'Lez 1_2', 'Società 1', 'societa 1', 'Εισαγωγή', 'Βιολογία', '生物学', '化学', 'Q&A week 1', 'Q A (week 1)', 'Trattato 1-20', 'Trattato 21-40', 'Trattato 41-60']
    sito, srv, pg = app(drive(NOMI)); scegli(pg, 14).click(); pg.locator('.foglio [aria-live=polite]', has_text='aggiunti da Drive').wait_for(timeout=15000); t = pg.locator('.foglio [aria-live=polite]').first.inner_text(); libri = pg.evaluate("() => Stato.tutti('libro').filter(l => l.pdf.some(p => /^p\\d/.test(p.id || ''))).map(l => [l.nome, l.pdf.length, l.id])")
    ok(sorted(x[0] for x in libri) == sorted(NOMI[:11] + ['Trattato']) and all(x[1] == (3 if x[0] == 'Trattato' else 1) for x in libri) and len({x[2] for x in libri}) == 12, 'N4 14 PDF con nomi simili: 12 libri, solo le parti stanno insieme (%s)' % [x[:2] for x in libri]); ok(t == '14 PDF aggiunti da Drive, in 12 libri.', 'N4 dice in quanti libri (%s)' % t)
    pg.context.close(); srv.shutdown()
    sito, srv, pg = app(drive(['Fisica generale', 'Societa\u0300 2']))   # «à» scritta come lettera più accento
    pg.evaluate("""async () => { const s = r => Stato.salva({ type: 'libro', updatedAt: 0, materia: 'F', fonte: 'auto', mappa: null, ...r }, true); await s({ id: Biblioteca.idLibro('F', 'Fisica generale'), nome: 'Il mio Fisica', pdf: [{ nome: 'Fisica generale.pdf', id: 'vecchio', pagine: 9 }] }); await s({ id: Biblioteca.idLibro('F', 'Società 2'), nome: 'Società 2', pdf: [] }); }""")
    scegli(pg, 2).click(); pg.locator('dialog button', has_text='È una nuova versione').click(); pg.locator('.foglio [aria-live=polite]', has_text='aggiunti da Drive').wait_for(timeout=15000); r = pg.evaluate("() => Stato.tutti('libro').filter(l => l.pdf.some(p => /^p\\d/.test(p.id || ''))).map(l => [l.id, l.pdf.map(p => p.id), (l.pdf[0].precedenti || []).map(v => v.id)]).sort()")
    ok(r == [['lib-f-fisica-generale', ['p0'], ['vecchio']], ['lib-f-societa-2', ['p1'], []]], 'N4 libri di prima: stesso id, la versione vecchia resta fra le precedenti (%s)' % r); pg.context.close(); srv.shutdown()
    # N6 rete assente a metà, N7 accesso scaduto a metà (6g.1.e, il caso dell'utente): entrano tutti, si dice, e quando la rete o l'accesso tornano arrivano sull'altro dispositivo una volta sola
    for nome, giu, su in (('N6 rete caduta', lambda pg, d: pg.evaluate("() => { window.__senzaRete = true; }"), lambda pg, d: pg.evaluate("() => { window.__senzaRete = false; }")),
                          ('N7 accesso scaduto', lambda pg, d: setattr(d, 'prima', lambda m, u, c: (401, 'Invalid Credentials')), lambda pg, d: setattr(d, 'prima', None))):
        d = drive(['Unit %d' % i for i in range(1, 21)]); sito, srv, pg = app(d); pg.evaluate(LENTO, 0); t = scegli(pg, 20); t.click(); pg.wait_for_function("() => window.__k >= 5"); giu(pg, d)
        fine = attesa(lambda: pg.locator('.foglio [aria-live=polite]', has_text='20 PDF aggiunti da Drive').first.wait_for(timeout=15000)); s = pg.evaluate(STATO); e = sync(pg)
        ok(fine and s == {'libri': 20, 'pdf': 20, 'posto': 20} and e[0] != 'ok', '%s a metà: entrano tutti e 20, nella cartella; la sincronizzazione dice che non va (%s: %s)' % (nome, e[0], str(e[1])[:70]))
        pg.locator('.foglio button', has_text='Fatto').click(); su(pg, d); tutto_su(pg); q = dispositivo(br, pg.url.split('index.html')[0], d); q.evaluate("() => Drive.sincronizza(false)"); q.evaluate("() => caricaBibliotecaUI()"); ricevuti = attesa(lambda: q.wait_for_function("() => Stato.tutti('libro').filter(l => l.pdf.some(p => /^p\\d/.test(p.id || ''))).length >= 20", timeout=15000))
        s2 = q.evaluate(STATO); ok(ricevuti and s2 == s, '%s, poi torna: sull’altro dispositivo 20 libri, una volta sola, nella stessa cartella (%s)' % (nome, s2)); ok(not pg.errori and not q.errori, '%s: nessun errore di pagina' % nome); q.context.close(); pg.context.close(); srv.shutdown()

    # N8 (6g.1.m) due dispositivi aggiungono gli stessi file quasi omonimi in ordine diverso, senza vedersi: dopo la sincronizzazione nessuno si perde
    d = drive(['Week 1', 'Week 1!', 'Week-1', 'Settimana à', 'Settimana a']); sito, srv, x = app(d); y = dispositivo(br, x.url.split('index.html')[0], d); y.evaluate("async () => { await Drive.sincronizza(false); await caricaBibliotecaUI(); }")
    AGG = "async ord => { const v = ord.map(([id, name]) => ({ id, name: name + '.pdf', mimeType: 'application/pdf' })); scegliFileDrive = async () => v; await BibliotecaUI.daDrive('FIS', ''); }"; F = [['p%d' % i, n] for i, n in enumerate(['Week 1', 'Week 1!', 'Week-1', 'Settimana à', 'Settimana a'])]
    for pg in (x, y): pg.evaluate("() => { Drive.programma = () => {}; }")
    x.evaluate(AGG, F); y.evaluate(AGG, F[::-1])
    for _ in range(3): tutto_su(x); tutto_su(y)
    TUTTI = "() => Stato.tutti('libro').flatMap(l => l.pdf.filter(p => /^p\\d/.test(p.id || '')).map(p => [p.id, l.id])).sort()"; a, b = x.evaluate(TUTTI), y.evaluate(TUTTI); ok(a == b and {z[0] for z in a} == {'p0', 'p1', 'p2', 'p3', 'p4'}, 'N8 quasi omonimi in ordine diverso su due dispositivi: nessun PDF perso, uguale dalle due parti (LIMITE NOTO 6g.1.m: %d PDF stanno in due libri)' % (len(a) - 5)); x.context.close(); y.context.close(); srv.shutdown()
    br.close()
shutil.rmtree(tmp, ignore_errors=True)
print('\n%s' % ('%d ERRORI' % len(err) if err else 'TUTTO OK')); [print(' -', e) for e in err]
raise SystemExit(1 if err else 0)
