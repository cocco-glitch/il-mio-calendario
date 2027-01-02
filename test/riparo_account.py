"""22/12/2026, caccia ai difetti, C-2 e C-6: cambiare account o essere scollegati non butta le modifiche che Drive non ha ancora.
- C-2: con modifiche solo qui (fatte senza rete, dopo «Esci soltanto», o da un backup importato) l'altro account si ferma e lo dice; tutto spedito: entra;
- C-2: «Esci soltanto» senza rete avvisa che restano qui; rientrando con l'account di prima partono;
- C-6: un dispositivo scollegato da un altro manda su Drive ciò che è solo qui, poi si svuota; se l'invio fallisce non si svuota;
- D-12: lo stesso per un'immagine che Drive rifiuta; l'audio con il caricamento spento non blocca per sempre: si chiede sul dispositivo.
Simulati: Google e Drive (test/drive_finto.py). Dati inventati."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo, sync, tutto_su, a_mano, crea, vede
srv, base = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
ALTRO = "() => Privacy.primaDiUnire('seconda@example.com').then(v => 'entra', e => e.message)"
with sync_playwright() as p:
    b = p.chromium.launch(); d = Drive(); a = dispositivo(b, base, d); a_mano(a)
    crea(a, 'e0', 'già su Drive'); ok(sync(a)[0] == 'ok' and 'e0' in d.record(), 'prima sync riuscita')
    a.wait_for_function("() => Stato.prendi('pk-piano-raffinamento') && Stato.prendi('esame-appello-2')", timeout=15000)   # i pacchetti del sito arrivano da soli dopo la prima sync (Studio.leggiSito): se dopo l'uscita, contavano anche loro
    tutto_su(a)
    ok(a.evaluate('() => Drive.nonSpediti(Drive.stato.email)') == 0, 'C-2 tutto spedito: niente è solo qui')
    crea(a, 'e1', 'fatto senza rete'); a.evaluate('() => { window.__senzaRete = true; return Privacy.esci(false); }')
    avv = a.evaluate("() => [...document.querySelectorAll('.avviso')].map(x => x.textContent).join(' | ')")
    ok('Solo su questo dispositivo: 1 modifica.' in avv, 'C-2 «Esci soltanto» senza rete lo dice (%s)' % avv[-120:])
    m = a.evaluate(ALTRO); ok('1 modifica' in m and 'Rientra con' in m and vede(a, 'e1') == 'fatto senza rete', 'C-2 un altro account si ferma, niente cancellato (%s)' % m[:120])
    a.evaluate('() => { window.__senzaRete = false; Drive.login(); }'); a.wait_for_function("() => Drive.stato.sync === 'ok'", timeout=15000)
    tutto_su(a); ok('e1' in d.record(), 'C-2 rientrando con l\'account di prima la modifica parte')
    a.evaluate("() => { Stato.unisci([{ id: 'vecchio', type: 'appunto', updatedAt: 1000, titolo: 'da un backup', testo: '' }]); }")
    m = a.evaluate(ALTRO); ok('modific' in m and 'Rientra con' in m and vede(a, 'vecchio') == 'da un backup', 'C-2 anche un backup importato con date vecchie conta (%s)' % m[:90]); tutto_su(a)
    crea(a, 'e2', 'poi eliminato'); a.evaluate("() => Stato.elimina('e2')"); m = a.evaluate(ALTRO); ok('modific' in m, 'C-2 anche un\'eliminazione non spedita'); tutto_su(a)
    m = a.evaluate("""async () => { const P = IDBObjectStore.prototype, vera = P.clear; P.clear = () => { throw new DOMException('Failed to execute', 'QuotaExceededError'); };
      const e = await Privacy.primaDiUnire('seconda@example.com').then(() => 'entra', x => x.message); P.clear = vera; return [e, Privacy.accLocale(), [...document.querySelectorAll('.avviso')].some(x => /NON sono stati cancellati/.test(x.textContent))]; }""")
    ok('NON sono stati cancellati' in m[0] and m[1].startswith('proprietario') and m[2] and vede(a, 'e0') == 'già su Drive', 'S-1 svuotamento non riuscito: l\'altro account non entra, i dati restano e lo si dice (%s)' % m)
    ok(a.evaluate(ALTRO) == 'entra' and vede(a, 'e0') is None, 'C-2 tutto su Drive: l\'altro account entra e qui si svuota'); ok(not a.errori, 'nessun errore di pagina %s' % a.errori[:2]); a.context.close()

    d = Drive(); a = dispositivo(b, base, d); c = dispositivo(b, base, d); a_mano(a); a_mano(c); sync(a); sync(c); sync(a)
    idc = c.evaluate('() => Privacy.idDispositivo()'); a.evaluate("async i => { const r = Stato.prendi(i); r.revocato = true; await Stato.salva(r); }", idc); sync(a)
    crea(c, 'solo', 'scritto prima di sapere'); d.prima = lambda m, u, x: (500, 'guasto') if u.startswith('/upload/') else None
    s = sync(c); ok(s[0] == 'errore' and vede(c, 'solo') == 'scritto prima di sapere', 'C-6 invio fallito: non si svuota (%s)' % s); d.prima = None
    sync(c); ok('solo' in d.record() and vede(c, 'solo') is None and c.evaluate('() => !Drive.collegato'), 'C-6 scollegato: la modifica è su Drive, qui è vuoto e si è usciti')
    # C-7: chi rientra di proposito resta dentro, come dispositivo nuovo; quello scollegato resta scollegato nell'elenco
    c.evaluate('() => { Drive.login(); }'); c.wait_for_function("() => Drive.collegato && Drive.stato.sync === 'ok' && !!Stato.rec.get('solo')", timeout=20000); sync(c); sync(c); nuovo = c.evaluate('() => Privacy.idDispositivo()')
    ok(c.evaluate('() => Drive.collegato') and vede(c, 'solo') is not None and nuovo != idc, 'C-7 dopo un nuovo accesso voluto resta collegato e rivede i suoi dati')
    ok(d.record()[idc].get('revocato') is True and not d.record()[nuovo].get('revocato'), 'C-7 nell\'elenco: il vecchio resta scollegato, il nuovo no')
    sync(a); ok(vede(a, 'solo') == 'scritto prima di sapere', 'C-6 l\'altro dispositivo la riceve'); ok(not (a.errori + c.errori), 'nessun errore di pagina %s' % (a.errori + c.errori)[:2]); a.context.close(); c.context.close()

    def scollegato():
        d = Drive(); a = dispositivo(b, base, d); c = dispositivo(b, base, d); a_mano(a); a_mano(c); sync(a); tutto_su(c); sync(a)
        a.evaluate("async i => { const r = Stato.prendi(i); r.revocato = true; await Stato.salva(r); }", c.evaluate('() => Privacy.idDispositivo()')); sync(a); return d, a, c
    d, a, c = scollegato(); IMG = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII='
    c.evaluate("async s => { const rif = await Allegati.metti(s); await Stato.salva({ id: 'foto', type: 'appunto', updatedAt: 0, titolo: 'con foto', testo: '', mano: { v: 1, t: ['x'], im: [{ s: rif, x: 0, y: 0, w: 1, h: 1 }] } }); }", IMG)
    d.prima = lambda m, u, x: (500, 'guasto') if u.startswith('/upload/') and '.img"' in x[:300] else None
    s = sync(c); ok(s[0] == 'errore' and '1 immagine' in s[1] and vede(c, 'foto') == 'con foto', 'D-12 immagine rifiutata da Drive: non si svuota e si dice (%s)' % s[1][:110]); d.prima = None
    sync(c); ok(any(x['name'].endswith('.img') for x in d.f.values()) and vede(c, 'foto') is None, 'D-12 alla sync dopo l\'immagine è su Drive, poi si svuota'); ok(not (a.errori + c.errori), 'nessun errore di pagina %s' % (a.errori + c.errori)[:2]); a.context.close(); c.context.close()
    d, a, c = scollegato(); c.evaluate("async () => { await Stato.salva({ ...imp(), audioSuDrive: false }); await Privacy.conProteggi(); Proteggi.soloQui = async () => ({ audio: 1, img: 0, pdf: 0 }); }")
    c.evaluate("() => { void Drive.sincronizza(false); }"); c.get_by_role('button', name='Annulla', exact=True).click(); c.wait_for_function("() => Drive.stato.sync === 'errore'", timeout=8000); ok(c.evaluate("() => Drive.collegato"), 'D-12 audio con il caricamento spento: si chiede, Annulla non cancella')
    c.context.add_init_script('window.__senzaRete = true')   # la sync dell'avvio non deve finire prima che il test finga l'audio: non trovava niente da perdere e usciva
    c.reload(); c.wait_for_selector('.tabbar'); c.evaluate("async () => { await Privacy.conProteggi(); Proteggi.soloQui = async () => ({ audio: 1, img: 0, pdf: 0 }); window.__senzaRete = false; void Drive.sincronizza(false); }"); c.get_by_role('button', name='Cancella anche l’audio').click()
    c.wait_for_function("() => !Drive.collegato", timeout=8000); ok(c.evaluate("() => Privacy.accLocale()") == '', 'D-12 «Cancella anche l’audio»: si svuota e si esce'); b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
