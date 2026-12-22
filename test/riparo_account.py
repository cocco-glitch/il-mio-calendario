"""22/12/2026, caccia ai difetti, C-2 e C-6: cambiare account o essere scollegati non butta le modifiche che Drive non ha ancora.
- C-2: con modifiche solo qui (fatte senza rete, dopo «Esci soltanto», o da un backup importato) l'altro account si ferma e lo dice; tutto spedito: entra;
- C-2: «Esci soltanto» senza rete avvisa che restano qui; rientrando con l'account di prima partono;
- C-6: un dispositivo scollegato da un altro manda su Drive ciò che è solo qui, poi si svuota; se l'invio fallisce non si svuota.
Simulati: Google e Drive (test/drive_finto.py). Dati inventati."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo, sync, tutto_su, a_mano, crea, vede
srv, base = servi('dist'); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
ALTRO = "() => Privacy.primaDiUnire('seconda@example.com').then(v => 'entra', e => e.message)"
with sync_playwright() as p:
    b = p.chromium.launch(); d = Drive(); a = dispositivo(b, base, d); a_mano(a)
    crea(a, 'e0', 'già su Drive'); ok(sync(a)[0] == 'ok' and 'e0' in d.record(), 'prima sync riuscita'); tutto_su(a)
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
    ok(a.evaluate(ALTRO) == 'entra' and vede(a, 'e0') is None, 'C-2 tutto su Drive: l\'altro account entra e qui si svuota'); ok(not a.errori, 'nessun errore di pagina %s' % a.errori[:2]); a.context.close()

    d = Drive(); a = dispositivo(b, base, d); c = dispositivo(b, base, d); a_mano(a); a_mano(c); sync(a); sync(c); sync(a)
    idc = c.evaluate('() => Privacy.idDispositivo()'); a.evaluate("async i => { const r = Stato.prendi(i); r.revocato = true; await Stato.salva(r); }", idc); sync(a)
    crea(c, 'solo', 'scritto prima di sapere'); d.prima = lambda m, u, x: (500, 'guasto') if u.startswith('/upload/') else None
    s = sync(c); ok(s[0] == 'errore' and vede(c, 'solo') == 'scritto prima di sapere', 'C-6 invio fallito: non si svuota (%s)' % s); d.prima = None
    sync(c); ok('solo' in d.record() and vede(c, 'solo') is None and c.evaluate('() => !Drive.collegato'), 'C-6 scollegato: la modifica è su Drive, qui è vuoto e si è usciti')
    sync(a); ok(vede(a, 'solo') == 'scritto prima di sapere', 'C-6 l\'altro dispositivo la riceve'); ok(not (a.errori + c.errori), 'nessun errore di pagina %s' % (a.errori + c.errori)[:2]); b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
