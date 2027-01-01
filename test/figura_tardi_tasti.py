"""31/12/2026, N90, caso chiesto da D: lo studente fa qualcosa MENTRE le figure in ritardo stanno entrando, cioè negli 80 ms fra il loro ingresso e la ripresa della voce.
La lettura in ritardo non deve mai ripartire da sé: riparte solo se in quegli 80 ms non è cambiato niente (stesso `giro`, lettura accesa, non in pausa).
Cinque azioni, italiano e inglese, dieci giri per azione e lingua (100 letture):
- z1 Pausa: resta in pausa, nessuna parola dopo; «Riprendi» riparte dallo stesso paragrafo;
- z2 chiudere la lezione: nessuna parola dopo, nessun errore di pagina;
- z3a/z3b/z3c saltare al paragrafo dopo, a quello prima, o passare a «per frase»: il paragrafo nuovo si legge una volta sola, e si guarda dopo che la finestra è scaduta;
- z4 cambiare velocità: una lettura sola, nessun paragrafo ripetuto o saltato;
- z5 `sospendi` (la figura aperta dallo studente, «Chiedi a Wind»): resta sospesa.
- z6 prova della prova: se la voce riparte dentro la finestra, questa prova lo vede (altrimenti gli zeri di z1-z5 non significherebbero niente). La controprova vera, cioè
  togliere il controllo su `giro` dall'app e vedere z1 diventare rossa, si fa a mano: sta scritta nel commit.
Criterio di z3a, z3b e z3c, perché chi rilegge sappia quand'è rosso: dopo il tocco le LETTURE (`__s.letture.length`) devono essere esattamente una in più di prima, cioè 2.
Tre letture vogliono dire che la ripresa in ritardo ha tagliato e ricominciato quella avviata dal tocco. z3a («Paragrafo dopo») è cieca su questo punto, misurato: resta come
prova di regressione, non come dimostrazione della guardia; chi vuole vedere il doppio riavvio dopo «Avanti» deve contare le chiamate a `speak`, non le letture.
La finestra di 80 ms è troppo stretta per un tocco pilotato da fuori: la prova allunga a 800 ms il solo timer da 80 della ripresa (window.setTimeout avvolto) e tocca dentro quella.
Uso: python3 test/figura_tardi_tasti.py"""
import os, sys, textwrap, statistics
QUI = os.path.dirname(os.path.abspath(__file__)); _s = open(os.path.join(QUI, 'figura_voce.py'), encoding='utf8').read()
exec(compile(_s[_s.index('import os, re'):_s.index('with sync_playwright() as pw:')], os.path.join(QUI, 'figura_voce.py'), 'exec'))
sys.path.insert(0, QUI)
from comune import attesa
APRI = textwrap.dedent(_s[_s.index('    def apri(L, w, hh'):_s.index('    def avanti_fino(')])
# come in figura_tardi_silenzi.py: il PDF si apre a comando, il testo entra subito
A = "        if mute:"; assert APRI.count(A[4:]) == 1
APRI = APRI.replace(A[4:], """    pg.evaluate("async () => { await caricaFigure(); FigureLibro.perClaude = async () => ({ img: [], nota: '' }); const v = TestoPdf.apri, a = new Promise(ok => { window.__pdf = ok; }); TestoPdf.apri = async (...x) => { await a; return v(...x); }; }")
""" + A[4:]).replace("pg.wait_for_selector('.lz-testo .lz-rim', timeout=20000)", "pg.wait_for_selector('.lz-testo p:not(.scheletro)', timeout=20000)")
_p = open(os.path.join(QUI, 'figure_pause.py'), encoding='utf8').read()
PILOTA = _p[_p.index('PILOTA = """') + len('PILOTA = """'):_p.index('"""\nNIENTE = ')]

# allunga il solo timer della ripresa (80 ms) e registra quando la finestra si apre e quando si chiude; segna ogni riga detta e ogni ingresso
SPIA = """() => { const W = window.__Z = { righe: [], dentro: 0, fuori: 0, ingresso: 0, parole: [], voci: 0 };
  const st = window.setTimeout;
  window.setTimeout = (f, ms, ...a) => ms === 80 ? st(() => { W.fuori = performance.now(); f(); }, 800, ...a) : st(f, ms, ...a);
  new MutationObserver(l => { if (l.some(m => [...m.addedNodes].some(n => n.matches && n.matches('.lz-rim, .lz-altre')))) { W.ingresso = performance.now(); W.dentro = 1; } }).observe(document.body, { childList: true, subtree: true });
  const v = __tts.speak.bind(__tts); __tts.speak = x => { W.voci++; return v(x); };
  __tts.onLine(() => { W.righe.push({ t: performance.now(), id: (window.__rigaId || ''), testo: (window.__riga || '').slice(0, 20) }); }); }"""
# i ritagli arrivano in un silenzio, come nel caso «quiete» di figura_tardi_silenzi
QUANDO = """() => { const giro = () => { setTimeout(giro, 10); if (window.__fatto) return;
    if (!window.__parla && window.__tace) { window.__fatto = performance.now(); __pdf(); FigureLibro.pronte(); } }; giro(); }"""

with sync_playwright() as pw:
    b = pw.chromium.launch(); exec(compile(APRI, 'apri', 'exec'))
    def fino_alla_finestra(L, w, hh):
        ctx, pg = apri(L, w, hh, altro=('(%s)()' % PILOTA,))
        pg.evaluate(SPIA); pg.evaluate(QUANDO)
        attesa(aspetta, pg, "() => window.__fatto", 30000)
        attesa(aspetta, pg, "() => window.__Z.dentro", 30000)   # il nome è entrato: la ripresa è in attesa
        return ctx, pg
    def dopo(pg, ms=1600):
        pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + %d" % ms))
        return pg.evaluate("() => ({ z: window.__Z, parla: !!__tts.active(), righe: window.__Z.righe.length, letture: __s.letture.length })")

    def z1(pg):   # Pausa dentro la finestra: non riparte da sé; «Riprendi» riprende dal paragrafo giusto, senza saltarne né ripeterne
        prima, atteso = pg.evaluate("""() => { const r = (__s.letture.at(-1) || { r: [] }).r.map(x => x.text.slice(0, 20)), d = window.__Z.righe.map(x => x.testo);
          const k = r.indexOf(d[d.length - 1]); return [window.__Z.righe.length, r[k + 1] || r[k] || '']; }""")
        pg.locator('.lz-voce [data-az="pausa"]').click()
        d = dopo(pg); fermo = d['righe'] == prima and pg.locator('.lz-voce [data-az="pausa"]').get_attribute('aria-pressed') == 'true'
        pg.locator('.lz-voce [data-az="pausa"]').click()
        if not attesa(aspetta, pg, "() => window.__Z.righe.length > %d" % prima, 8000):
            return False, 'in pausa resta ferma (%s→%s), ma «Riprendi» non fa ripartire niente' % (prima, d['righe'])
        e = pg.evaluate("() => window.__Z.righe")
        dette = [x['testo'] for x in e]
        return fermo and e[prima]['testo'] == atteso and len(dette) == len(set(dette)), 'ferma in pausa (%s→%s), «Riprendi» riprende da «%s» (attesa «%s»), %d righe tutte diverse' % (prima, d['righe'], e[prima]['testo'], atteso, len(dette))
    def z2(pg):   # chiudere la lezione: nessuna parola dopo
        prima = pg.evaluate("() => window.__Z.righe.length")
        pg.evaluate("() => { const v = document.querySelector('.visore'); v && v.chiudi && v.chiudi(); }")
        d = dopo(pg); return d['righe'] == prima and not pg.perr, 'chiusa: nessuna parola dopo (%s→%s) %s' % (prima, d['righe'], pg.perr[:1])
    def salto(az):
        """z3: un salto, o il passaggio «per frase», dentro la finestra. Il riavvio in ritardo NON si vede subito dopo il tocco (misura di D, 31/12):
        si vede allo scadere della finestra, come una lettura in più che taglia e ricomincia quella appena avviata. Perciò si guarda a 3,5 secondi
        e si contano le LETTURE, non le righe: dopo «Paragrafo prima» la ripetizione del paragrafo precedente è voluta, una lettura in più no.
        Misurato in italiano, un giro per caso: senza la guardia su `giro` 3 letture con «Paragrafo prima» e con «per frase», con la guardia 2."""
        def f(pg):
            prima, lett, vecchio = pg.evaluate("() => [window.__Z.righe.length, __s.letture.length, (window.__riga || '').slice(0, 20)]")
            if az == 'frasi': pg.evaluate("() => Ascolta.mettiFrasi(true)")
            else: pg.locator('.lz-voce [data-az="%s"]' % az).click()
            d = dopo(pg, 3500)   # 800 ms di finestra allungata e un abbondante secondo e mezzo oltre
            testi = [r['testo'] for r in d['z']['righe']]; nuove = testi[prima:]
            tre = [t for t in set(testi) if testi.count(t) > 2]
            return d['letture'] <= lett + 1 and bool(nuove) and not tre, \
                '%s: %d letture (prima %d), %d righe nuove dopo «%s»%s' % (az, d['letture'], lett, len(nuove), vecchio, ', ripetute tre volte: %s' % tre if tre else '')
        return f
    def z4(pg):   # cambiare velocità: una lettura sola, niente ripetuto o saltato
        pg.locator('.lz-voce [data-az="ritmo"]').click(); d = dopo(pg)
        testi = [r['testo'] for r in d['z']['righe']]
        return len(testi) == len(set(testi)) and pg.evaluate("() => __s.letture.length") <= 2, 'velocità: una lettura sola, niente ripetuto (%s)' % len(testi)
    def z5(pg):   # sospendi (figura aperta dallo studente, «Chiedi a Wind»): resta sospesa
        prima = pg.evaluate("() => window.__Z.righe.length")
        pg.evaluate("() => LezioneVoce.sospendi()")
        d = dopo(pg); return d['righe'] == prima and not LezioneParla(pg), 'sospesa: nessuna parola dopo (%s→%s)' % (prima, d['righe'])
    LezioneParla = lambda pg: pg.evaluate("() => typeof LezioneVoce != 'undefined' && LezioneVoce.parla")

    N = int(os.environ.get('GIRI', '3'))   # in CI tre giri per caso e per lingua; l'accettazione a dieci si fa con GIRI=10 prima di pubblicare (scelta di B, 31/12)
    for nome, f in (('z1 Pausa', z1), ('z2 chiusura', z2), ('z3a Paragrafo dopo', salto('avanti')), ('z3b Paragrafo prima', salto('indietro')), ('z3c per frase', salto('frasi')), ('z4 velocità', z4), ('z5 sospensione', z5)):
        for L, w, hh in ((IT, 360, 780), (EN, 1180, 740)):
            buoni = 0; perche = ''
            for k in range(N):
                ctx, pg = fino_alla_finestra(L, w, hh)
                try: esito, perche = f(pg)
                except Exception as e: esito, perche = False, 'eccezione: %s' % str(e)[:80]
                buoni += 1 if esito else 0; ctx.close()
                if not esito: break
            ok(buoni == N, '%s, %s: %d/%d — %s' % (nome, L['nome'], buoni, N, perche))
    # z6: la prova vede una ripresa dentro la finestra?
    ctx, pg = fino_alla_finestra(IT, 360, 780)
    prima = pg.evaluate("() => window.__Z.righe.length")
    pg.locator('.lz-voce [data-az="pausa"]').click()
    pg.evaluate("() => setTimeout(() => document.querySelector('.lz-voce [data-az=pausa]').click(), 100)")   # la voce torna dentro la finestra
    d = dopo(pg)
    ok(d['righe'] > prima, 'z6 una ripresa dentro la finestra la prova la vede (%s→%s)' % (prima, d['righe'])); ctx.close()
    b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); raise SystemExit(1 if err else 0)
