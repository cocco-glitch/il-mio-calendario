"""L'app muore mentre copia una registrazione su Drive (25/12/2026, idea di D per la quarta uscita). La copia riparte da sola anche all'apertura: se è lei a far chiudere l'app
(memoria, su iPhone), riprovare ogni volta la chiuderebbe ogni volta. Qui il processo della pagina si uccide davvero, come fa iOS: non si ricarica.
- A una volta: riaprendo riprova da sola. B due di fila: aspetta 1 ora, lo dice sulla riga con «Riprova», intanto le altre passano, e l'audio resta qui. C tre: 24 ore. Mai bloccata per sempre.
- D orologio spostato indietro: l'attesa non si allunga. E rete caduta, F app in sottofondo o ricaricata, G un'altra finestra che sta copiando: non contano.
- H localStorage che non si può scrivere: si copia come prima. I «Esci e cancella» copia subito; il segno sparisce con i dati e al cambio di account. J dopo «Aggiungi» l'audio resta finché la copia non è confermata.
Drive finto di audio_interrotto.py."""
import os, signal
QUI = os.path.dirname(os.path.abspath(__file__)); exec(open(os.path.join(QUI, 'audio_interrotto.py'), encoding='utf-8').read().split('\nwith sync_playwright() as pw:')[0].split('"""', 2)[2].replace('__file__', 'QUI + "/x"'))
K = 'imc-audio-prova'; SEGNO = "() => JSON.parse(localStorage.getItem('%s') || '{}')" % K; TESTO = 'La copia su Drive si è interrotta più volte: l’audio resta qui.'
class Prova(Prova):
    def parte(s):   # la copia parte e resta appesa a metà
        n = s.d.appeso; s.d.dove, s.d.come = 'metà', -1; s.a.evaluate("() => { void Privacy.conProteggi().then(() => Proteggi.caricaAudio()); }"); s.arrivata(n)
    def arrivata(s, n):
        for _ in range(200):
            if s.d.appeso > n: return
            s.a.evaluate("() => new Promise(r => setTimeout(r, 50))")
        raise SystemExit('la copia non è partita')
    def muore(s):
        a = s.a; a.evaluate("() => new Promise(r => setTimeout(r, 200))")   # localStorage sta nel processo del browser: la scrittura ci arriva
        with a.expect_event('crash', timeout=10000): [os.kill(x['id'], signal.SIGKILL) for x in b.new_browser_cdp_session().send('SystemInfo.getProcessInfo')['processInfo'] if x['type'] == 'renderer']
        a.close()
    def torna(s, dove=''):   # si riapre l'app: la copia riparte da sola con la sincronizzazione
        s.d.dove, s.d.come = dove, -1 if dove else 0; n = s.d.appeso; s.a = s.apri(); s.entra('uno')
        if dove: s.arrivata(n)
        else: s.quieta()
    def due_volte(s): s.parte(); s.muore(); s.torna('metà'); s.muore(); s.torna()
    def indietro(s, ms): s.a.evaluate("([k, ms]) => { const s = JSON.parse(localStorage.getItem(k)); for (const x of Object.values(s)) x.t -= ms; localStorage.setItem(k, JSON.stringify(s)); }", [K, ms])
    def segno(s): return {k: v['v'] for k, v in s.a.evaluate(SEGNO).items()}
    def elenco(s, n): s.a.evaluate("() => caricaChunk('lezioni-audio.js', () => typeof Lezioni !== 'undefined').then(() => { void lezioneAudioUI({ titolo: '', step: '', testo: '' }, () => {}); })"); s.a.locator('.dialogo button', has_text='Registrazioni salvate (%d)' % n).click(); s.a.locator('.reg-riga').first.wait_for()
ore = lambda n: int(n * 3600e3)
with sync_playwright() as pw:
    b = pw.chromium.launch()
    def nuova(piu={}): s = Prova(b); s.a.evaluate(METTI, ['reg-1', N, piu]); return s
    salva = lambda s: [x['by'] == BYTE for x in s.d.vivi()]
    s = nuova(); s.parte(); ok(s.a.evaluate(SEGNO).get('reg-1', {}).get('via') == 1, 'A il segno c’è mentre copia'); s.muore(); s.torna(); ok(salva(s) == [True] and s.a.evaluate(SOLO_QUI) == 0 and s.segno() == {}, 'A morta una volta: riaprendo riprova da sola, e il segno sparisce (%s)' % s.segno()); s.chiudi('A')

    s = nuova(); s.due_volte(); s.a.evaluate(METTI, ['reg-2', N, {}]); s.manda(); r, by = s.qui(); ok(s.segno() == {'reg-1': 2} and by == BYTE and not r.get('mis'), 'B due di fila: aspetta, e l’audio è ancora qui (%s)' % s.segno()); ok(salva(s) == [True] and s.qui('reg-2')[0]['mis'] == len(BYTE), 'B intanto l’altra passa')
    s.manda(); ok(len(s.d.vivi()) == 1, 'B alla sincronizzazione dopo non riparte'); s.a.set_viewport_size({'width': 360, 'height': 780}); s.elenco(2); riga = s.a.locator('.reg-riga', has_text=TESTO); ok(riga.count() == 1, 'B la riga lo dice, solo per lei (%s)' % s.a.locator('.reg-riga').all_inner_texts())
    q = riga.get_by_role('button', name='Riprova'); x = q.bounding_box(); ok(x['height'] >= 44 and x['width'] >= 44 and x['x'] + x['width'] <= 360, 'B «Riprova» si tocca bene a 360 px (%d×%d)' % (x['width'], x['height'])); ok(s.a.evaluate("() => document.documentElement.scrollWidth <= innerWidth && [...document.querySelectorAll('.reg-riga')].every(x => x.scrollWidth <= x.clientWidth + 1)"), 'B niente fuori dallo schermo')
    # a ogni larghezza e anche col carattere di riserva (nella CI quello dell'app arrivava dopo): prima «Riprova» stava in coda al testo, e il bordo era giusto solo per caso
    BORDO = "f => { const b = document.querySelector('.reg-riga p button'), p = b.parentElement; p.style.fontFamily = b.style.fontFamily = f; const t = document.createRange(); t.selectNodeContents(p.firstChild); const r = b.getBoundingClientRect(), u = [...t.getClientRects()].at(-1); return [r.left + parseFloat(getComputedStyle(b).paddingLeft) - p.getBoundingClientRect().left, (r.top + r.bottom) / 2 > u.bottom]; }"; male = []
    for w in range(320, 441, 5):
        s.a.set_viewport_size({'width': w, 'height': 780}); male += [(w, f, round(d)) for f in ('', 'sans-serif', 'monospace') for d, sotto in [s.a.evaluate(BORDO, f)] if abs(d) >= 1 or not sotto]
    s.a.evaluate(BORDO, ''); s.a.set_viewport_size({'width': 360, 'height': 780}); ok(not male, 'B «Riprova» parte dallo stesso bordo del testo, sotto, da 320 a 440 px e con tre caratteri (sbagliate %d su 75: %s)' % (len(male), male[:4]))
    ok(s.a.evaluate("() => { const b = document.querySelector('.reg-riga p button'), r = b.getBoundingClientRect(); return [.08, .5, .92].every(k => document.elementFromPoint(r.left + r.width / 2, r.top + r.height * k) === b); }"), 'B e nessun altro tasto gli copre l’area di tocco')
    s.d.dove, s.d.come = 'metà', 0; q.click(); ok(attesa(lambda: s.a.wait_for_function("() => /Audio non salvato su Drive/.test(document.querySelector('#avvisi').textContent)", timeout=15000)) and s.segno() == {'reg-1': 2}, 'B «Riprova» senza rete: lo dice, e resta da riprovare'); s.d.dove = ''; s.a.locator('.reg-riga', has_text=TESTO).get_by_role('button', name='Riprova').click()
    ok(attesa(lambda: s.a.wait_for_function("t => ![...document.querySelectorAll('.reg-riga')].some(x => x.textContent.includes(t))", arg=TESTO, timeout=15000)) and salva(s) == [True, True] and s.segno() == {}, 'B «Riprova»: copiata subito, e la riga torna normale'); s.chiudi('B')

    # ogni copia fa morire l'app, con due registrazioni: due volte ciascuna, poi l'app resta aperta
    s = nuova(); s.a.evaluate(METTI, ['reg-2', N, {}]); s.parte(); [(s.muore(), s.torna('metà')) for _ in range(3)]; s.muore(); n = s.d.appeso; s.torna(); s.manda(); ok(n == 4 and s.d.appeso == 4 and s.segno() == {'reg-1': 2, 'reg-2': 2} and salva(s) == [], 'B muoiono tutte e due: quattro chiusure, poi si ferma (%d, %s)' % (n, s.segno())); s.chiudi('B due')

    s = nuova(); s.due_volte(); s.indietro(ore(.9)); s.manda(); ok(salva(s) == [], 'C due volte: dopo 54 minuti ancora no'); s.indietro(ore(.2)); s.parte(); ok(s.d.appeso == 3, 'C dopo un’ora riprova da sola'); s.muore(); s.torna(); ok(s.segno() == {'reg-1': 3} and salva(s) == [], 'C tre di fila (%s)' % s.segno()); s.indietro(ore(23)); s.manda(); ok(salva(s) == [], 'C dopo 23 ore ancora no'); s.indietro(ore(1.1)); s.manda(); ok(salva(s) == [True] and s.segno() == {}, 'C dopo 24 ore riprova da sola: mai bloccata per sempre'); s.chiudi('C')

    s = nuova(); s.due_volte(); s.indietro(-ore(72)); s.manda(); ok(salva(s) == [True], 'D orologio spostato indietro di tre giorni: non aspetta tre giorni in più'); s.chiudi('D')

    s = nuova(); s.d.dove, s.d.come = 'metà', 0; [s.manda() for _ in range(3)]; ok(s.d.appeso >= 3 and s.segno() == {}, 'E rete caduta tre volte: non conta (%s)' % s.segno()); s.d.dove = ''; s.manda(); ok(salva(s) == [True], 'E e appena torna si copia'); s.chiudi('E')

    s = nuova(); s.parte()
    for k in range(3): s.a.evaluate("() => { Object.defineProperty(document, 'hidden', { get: () => true, configurable: true }); document.dispatchEvent(new Event('visibilitychange')); }"); s.muore(); s.torna('metà' if k < 2 else '')
    ok(salva(s) == [True] and s.segno() == {}, 'F chiusa tre volte dal sottofondo: non conta, e si copia (%s)' % s.segno()); s.chiudi('F sottofondo')
    s = nuova(); s.parte()
    for k in range(3): s.d.dove = 'metà' if k < 2 else ''; s.d.come = -1 if k < 2 else 0; n = s.d.appeso; s.a.reload(); s.pronta(s.a); s.entra('uno'); s.arrivata(n) if k < 2 else s.quieta()
    ok(salva(s) == [True] and s.segno() == {}, 'F ricaricata tre volte a metà: non conta (%s)' % s.segno()); s.chiudi('F ricaricata')

    s = nuova(); s.parte(); q = s.apri(); [q.evaluate("() => Privacy.conProteggi().then(() => Proteggi.caricaAudio())") for _ in range(3)]; ok(q.evaluate(SEGNO)['reg-1'] == {'v': 0, 't': 0, 'via': 1}, 'G un’altra finestra sta copiando: non è morta (%s)' % q.evaluate(SEGNO)); s.chiudi('G')

    s = nuova(); s.a.evaluate("k => { const v = Storage.prototype.setItem; Storage.prototype.setItem = function (a, b) { if (a === k) { window.__no = 1; throw new DOMException('pieno', 'QuotaExceededError'); } return v.call(this, a, b); }; }", K); s.manda(); ok(s.a.evaluate('() => window.__no') == 1 and salva(s) == [True], 'H localStorage pieno: si copia lo stesso'); s.chiudi('H')

    s = nuova(); s.due_volte(); ok(s.segno() == {'reg-1': 2}, 'I in attesa'); s.a.evaluate("() => { void Privacy.esci(true); }"); ok(attesa(lambda: s.a.wait_for_function("k => typeof Drive !== 'undefined' && !Drive.stato.email && !localStorage.getItem(k)", arg=K, timeout=30000)), 'I «Esci e cancella»: esce, e il segno sparisce'); ok(salva(s) == [True], 'I e prima l’audio è andato su Drive, senza aspettare l’ora'); s.chiudi('I esci e cancella')
    # l'app muore durante la copia chiesta con «Riprova»: vale solo per quel tocco, poi si torna alle attese
    s = nuova(); s.due_volte(); n = s.d.appeso; s.d.dove, s.d.come = 'metà', -1; s.a.evaluate("() => { void Privacy.conProteggi().then(() => Proteggi.caricaAudio('reg-1')); }"); s.arrivata(n); s.muore(); s.torna(); ok(s.segno() == {'reg-1': 3} and salva(s) == [], 'K morta durante «Riprova»: riaprendo si torna ad aspettare (%s)' % s.segno())
    s.a.evaluate("() => { Stato.salva({ ...imp(), audioSuDrive: false }); }"); s.elenco(1); t = s.a.locator('.reg-riga').inner_text(); ok(TESTO not in t and 'Solo su questo dispositivo' in t, 'K caricamento spento: niente «interrotta» (%s)' % t.replace('\n', ' ')); s.chiudi('K')
    s = nuova(); s.due_volte(); s.d.dove, s.d.come = 'metà', 0; s.a.evaluate("() => Drive.logout()"); st = s.entra('due'); ok(st[0] == 'errore' and '1 registrazione audio' in st[1] and s.qui()[1] == BYTE and s.segno() == {'reg-1': 2}, 'I un altro account: fermato, l’audio di UNO resta qui, col suo segno (%s)' % st[1][:80])
    s.a.evaluate("() => Proteggi.togli('reg-1')"); ok(s.segno() == {'reg-1': 2}, 'I buttata, il segno è ancora lì'); st = s.entra('due'); z = s.a.evaluate("k => [Drive.stato.email, localStorage.getItem(k)]", K); ok(z == ['due@example.com', None], 'I l’altro account entra: il segno di UNO non c’è più (%s)' % z); s.chiudi('I cambio di account')
    s = nuova(); s.due_volte(); s.a.evaluate("() => { window.__qui = 1; void caricaChunk('backup.js', () => typeof Backup !== 'undefined').then(() => Backup.cancellaQui()); }"); s.a.locator('.dialogo button', has_text='Cancella i dati').click(); s.a.wait_for_function('() => !window.__qui && typeof Drive !== "undefined"', timeout=20000); z = s.a.evaluate('k => localStorage.getItem(k)', K); ok(z is None and s.a.evaluate(SOLO_QUI) == 0, 'I «Cancella i dati da qui»: via l’audio e il segno (%s)' % z); s.chiudi('I cancella i dati')

    s = nuova({'agg': True}); s.due_volte(); ok(s.qui()[1] == BYTE and s.segno() == {'reg-1': 2}, 'J dopo «Aggiungi»: in attesa, l’audio resta qui'); s.elenco(1); t = s.a.locator('.reg-riga').inner_text(); ok('Testo già nell’appunto. ' + TESTO in t and 'Trascrivi' not in t, 'J la riga (%s)' % t.replace('\n', ' '))
    s.a.get_by_role('button', name='Riprova').click(); s.a.wait_for_selector('.foglio-sfondo', state='detached'); ok(s.qui()[0] is None and salva(s) == [True], 'J «Riprova»: copia confermata, e solo allora si toglie'); s.chiudi('J')

    # «Butta» durante la copia: lo dice; a copia ferma dice che è solo qui
    PERSO, QUI_SOLO = 'La copia su Drive non è finita: se butti ora, l’audio può andare perso.', 'L’audio è solo su questo dispositivo: non si recupera.'
    def butta(s): s.a.locator('.reg-riga').get_by_role('button', name='Butta').click(); q = s.a.locator('.dialogo', has_text='Buttare'); q.wait_for(); t = q.inner_text(); q.get_by_role('button', name='Annulla').click(); q.wait_for(state='detached'); return t
    s = nuova({'agg': True}); s.parte(); s.elenco(1); t = butta(s); ok('Il testo è già nell’appunto. ' + PERSO in t and QUI_SOLO not in t, 'L «Butta» durante la copia (%s)' % t.replace('\n', ' ')); s.chiudi('L in corso')
    s = nuova({'agg': True}); s.due_volte(); s.elenco(1); t = butta(s); ok(QUI_SOLO in t and PERSO not in t, 'L «Butta» a copia ferma (%s)' % t.replace('\n', ' ')); s.chiudi('L ferma')
    b.close()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err)); raise SystemExit(bool(err))
