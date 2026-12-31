"""23/12/2026 (segnalazione dell'utente: su iPad la lezione vocale non parla). Tasto audio dell'app Claude come da contratto tts 0.2.111:
c'è solo dopo soundButton(el), a suono spento speak() è rifiutata («stopped»), onSound dice lo stato all'inizio SOLO se è noto.
- A in ogni ordine di avvio (stato detto prima o dopo il tasto, tasto lento, nessun evento), acceso l'audio la lezione parla, anche riaperta;
    finché è spento la barra dice «Accendi l'audio». Rosso prima: con lo stato detto PRIMA del tasto restava muta per sempre.
- A bis la voce di Claude arriva dopo 4 s (rosso prima: dopo 2 s le righe passavano mute e l'icona non faceva niente): la barra dice «Preparo la voce…».
- D 🔊 spento e riacceso, o lezione riaperta, mentre mute() è in corso: il tasto audio resta. E un altro visore che si chiude non toglie il tasto e non dice «Accendi l'audio» se è acceso.
- F senza voce niente è segnato come letto; se quella di Claude arriva oltre l'attesa, la lezione la prende da sé.
- B voce rifiutata per un guasto (limite, non disponibile, serve un tocco): l'avviso dice il motivo e il tasto è «Riprendi»; tolto il guasto, «Riprendi» parla.
- C app andata in secondo piano (stopped/hidden): nessun avviso, «Riprendi» pronto, e un tocco riprende.
Servizi simulati: window.claude (sample, tts). Chromium 820×1180 su dist-artefatto. Nessuna attesa fissa."""
import json, os, subprocess
from playwright.sync_api import sync_playwright
from comune import servi, MASCOTTE_SPENTA, provate

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

BIO = ['Il potenziale di membrana a riposo dipende dalla diversa concentrazione degli ioni ai due lati della membrana della cellula nervosa.',
       'I canali del potassio aperti a riposo lasciano uscire il potassio e rendono negativo l\'interno della cellula rispetto all\'esterno.',
       'La pompa sodio potassio usa ATP per portare fuori tre ioni sodio e dentro due ioni potassio, mantenendo i gradienti nel tempo.']
D1 = {'domande': [{'q': 'Da cosa dipende il potenziale di membrana a riposo?', 'opts': ['Dalla concentrazione degli ioni', 'Dal colore', 'Dalla temperatura', 'Dai nuclei'],
                   'giusta': 'Dalla concentrazione degli ioni', 'spieg': 'Dipende dai gradienti [p. 1].'}]}
D2 = {'domande': [{'q': 'Che cosa succede alla pompa senza ATP?', 'opts': ['Si ferma', 'Accelera', 'Si inverte', 'Niente'], 'giusta': 'Si ferma', 'spieg': 'Senza ATP non lavora [p. 3].'}]}
SAMPLE = """window.claude = { use: async c => c === 'tts' ? new Promise(r => setTimeout(() => r(window.__tts), window.__modo.use || 0)) : c !== 'sample' ? null : async (turni, o) => {
  const p = turni.map(t => typeof t.content === 'string' ? t.content : JSON.stringify(t.content)).join('\\n'); let t;
  if (p.includes('domande di verifica')) t = JSON.stringify(p.includes('«potenziale di membrana»') ? %s : %s);
  else if (p.includes('«potenziale di membrana»')) t = 'Il potenziale a riposo nasce dai gradienti degli ioni [p. 1].\\n\\nI canali del potassio lo rendono negativo [p. 2].';
  else t = 'La pompa usa ATP per tenere Δ di x² costante [p. 3].\\n\\nLa pompa lavora senza sosta [p. 3].\\n\\nSenza ATP la pompa si ferma [p. 3].';
  return { text: t, modelTierApplied: o.modelTier, modelApplied: null }; } };""" % (json.dumps(provate(D1, 'Il potenziale a riposo nasce dai gradienti degli ioni [p. 1].')), json.dumps(provate(D2, 'Senza ATP la pompa si ferma')))

# host come da contratto 0.2.111: il tasto c'è solo dopo soundButton(el); speak a suono spento è rifiutata; onSound avvisa quando va acceso/spento, e una volta all'inizio se lo stato è noto
TTS = """(() => { const M = window.__modo, S = window.__s = { letture: [], rifiuti: [], suono: false, slot: null }; let L = null; const h = { line: [], pos: [], sound: [] };
  const fuori = (k, e) => h[k].slice().forEach(f => f(e)), stato = () => ({ drawn: !!S.slot, on: S.suono });
  const ferma = reason => { if (L) { const x = L; L = null; const no = () => x.no({ code: 'stopped', reason }); M.rifiuta ? setTimeout(no, M.rifiuta) : no(); } };
  S.dici = on => fuori('sound', { drawn: true, on }); S.spegni = () => { S.suono = false; ferma('viewer_stopped'); fuori('sound', { drawn: true, on: false }); }; S.accendiAltrove = () => { S.suono = true; fuori('sound', { drawn: false, on: true }); };
  window.__ferma = ferma; window.__accendi = () => { if (!S.slot) return; S.suono = true;   /* senza tasto non c'è niente da toccare */ fuori('sound', { drawn: true, on: true }); };
  window.__tts = { speak(r) { ferma('replaced'); if (M.errore) { S.rifiuti.push(M.errore); return Promise.reject({ code: M.errore, message: 'x', retryAfterMs: 90000 }); }
      if (!S.suono) { S.rifiuti.push('stopped'); return Promise.reject({ code: 'stopped', reason: 'viewer_stopped' }); }
      S.letture.push(r.map(x => x.id)); return new Promise((ok, no) => { const me = L = { ok, no }; setTimeout(() => { if (L === me) fuori('line', { line: 0, id: r[0].id }); }, 0); }); },
    stop: async () => ferma('stopped'), pause: async () => {}, resume: async () => {}, setRate: async () => {}, active: () => !!L, onState: () => () => {},
    onLine: f => (h.line.push(f), () => {}), onPosition: f => (h.pos.push(f), () => {}),
    onSound: f => { h.sound.push(f); if (M.iniziale) setTimeout(() => f(stato()), 0); return () => { h.sound = h.sound.filter(x => x !== f); }; },
    mute: async () => { await new Promise(r => setTimeout(r, M.muto || 0)); const era = S.suono; S.suono = false; ferma('viewer_stopped'); if (era) fuori('sound', { drawn: true, on: false }); },
    soundButton: async el => { await new Promise(r => setTimeout(r, M.lento || 5)); if (M.senzaTasto) { if (el) S.chiesto = 1; return false; } if (el || !S.suono) S.slot = el; if (el && M.evento) fuori('sound', stato()); return true; } }; })()"""
LIBRO = """([id, nome, mat, s]) => Promise.all([Stato.salva({ id, type: 'libro', updatedAt: 0, nome, materia: mat, fonte: 'auto', mappa: null,
    pdf: [{ nome: id + '.pdf', id: 'locale-' + id, versione: 'v1', pagine: 3 }] }), TestoPdf.inCache('bib:locale-' + id, 'eol', s)])"""

APRI = "() => { localStorage.setItem('imc-ascolta', '1'); Lezione.apri('lz-bio', [1, 2, 3], { titolo: 'Membrana', concetti: ['potenziale di membrana', 'pompa sodio potassio'] }); }"
BARRA = "() => [...document.querySelectorAll('.lz-voce-n, .lz-voce [data-az=pausa]')].map(x => x.textContent).join(' | ')"
aspetta = lambda pg, js, ms=6000: pg.wait_for_function(js, timeout=ms)
def prova(pg, js):
    try: aspetta(pg, js); return True
    except Exception: return False

def pagina(b, modo, extra=''):
    ctx = b.new_context(viewport={'width': 820, 'height': 1180}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script('window.__modo = ' + json.dumps(modo)); ctx.add_init_script(SAMPLE); ctx.add_init_script(TTS); ctx.add_init_script(MASCOTTE_SPENTA)
    if extra: ctx.add_init_script(extra)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('errore di pagina: ' + str(e))); pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate(LIBRO, ['lz-bio', 'Fisiologia', 'Fisiologia', BIO]); pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')")
    return ctx, pg

with sync_playwright() as pw:
    b = pw.chromium.launch()
    for nome, modo in (('stato detto dopo il tasto', {'evento': 1}), ('nessuno stato', {}), ('stato detto PRIMA del tasto', {'iniziale': 1}), ('stato prima, tasto lento', {'iniziale': 1, 'lento': 400})):
        ctx, pg = pagina(b, modo)
        for volta in ('prima apertura', 'riaperta'):
            n = pg.evaluate("() => __s.letture.length"); pg.evaluate(APRI)
            ok(prova(pg, "() => __s.slot && document.querySelector('.lz-voce-n')?.textContent === 'Accendi l’audio'"), 'A %s, %s: a suono spento la barra dice «Accendi l’audio» (%s)' % (nome, volta, pg.evaluate(BARRA)))
            pg.evaluate("() => __accendi()")
            ok(prova(pg, "() => __s.letture.length === %d && document.querySelector('.lz-voce-n').textContent.startsWith('Paragrafo')" % (n + 1)), 'A %s, %s: acceso l\'audio, la lezione parla (%s)' % (nome, volta, pg.evaluate(BARRA)))
            pg.evaluate("() => history.back()"); aspetta(pg, "() => !document.querySelector('.lz-voce') && __s.slot === null")
        ctx.close()
    ctx, pg = pagina(b, {'evento': 1, 'iniziale': 1, 'use': 4000}); pg.evaluate(APRI)
    ok(prova(pg, "() => document.querySelector('.lz-voce-n')?.textContent === 'Preparo la voce…'"), 'A bis voce in ritardo: la barra lo dice (%s)' % pg.evaluate(BARRA))
    ok(prova(pg, "() => __s.slot && document.querySelector('.lz-voce-n')?.textContent === 'Accendi l’audio'"), 'A bis arrivata la voce: «Accendi l’audio» (%s)' % pg.evaluate(BARRA))
    pg.evaluate("() => __accendi()"); ok(prova(pg, "() => __s.letture.length === 1 && __s.letture[0][0] === 't'") and not pg.evaluate("() => __s.rifiuti.length"), 'A bis acceso l\'audio, parla dal titolo, nessuna lettura persa prima'); ctx.close()
    ACCESA = "() => __s.letture.length === %d && document.querySelector('.lz-voce-n').textContent.startsWith('Paragrafo')"
    def parla(modo):
        ctx, pg = pagina(b, {'evento': 1, **modo}); pg.evaluate(APRI); aspetta(pg, "() => !!__s.slot"); pg.evaluate("() => __accendi()"); aspetta(pg, ACCESA % 1); return ctx, pg
    # D chi aveva chiuso toglieva il tasto a chi aveva appena riaperto (mute() lento)
    for nome in ('🔊 spento e riacceso', 'lezione chiusa e riaperta'):
        ctx, pg = parla({'muto': 300})
        if nome[0] == '🔊': pg.evaluate("() => { const t = document.querySelector('[data-az=ascolta]'); t.click(); t.click(); }")
        else: pg.evaluate("() => history.back()"); aspetta(pg, "() => !document.querySelector('.lz-voce')"); pg.evaluate(APRI)
        prova(pg, "() => !__s.suono"); pg.evaluate("() => new Promise(r => setTimeout(r, 50))")
        ok(pg.evaluate("() => !!__s.slot?.closest('.lz-voce')"), 'D %s subito: il tasto audio resta nella barra' % nome); n = pg.evaluate("() => __s.letture.length"); pg.evaluate("() => __accendi()")
        ok(prova(pg, ACCESA % (n + 1)), 'D %s: e toccandolo la lezione parla (%s)' % (nome, pg.evaluate(BARRA))); ctx.close()
    # E un quiz o un mazzo che si chiude non toglie il tasto alla lezione; la lettura fermata si riprende
    ctx, pg = parla({}); pg.evaluate("() => Ascolta.ferma()"); prova(pg, "() => document.querySelector('.lz-voce [data-az=pausa]').textContent === 'Riprendi'")
    ok(pg.evaluate("() => !!__s.slot && __s.suono") and 'Accendi' not in pg.evaluate(BARRA) and 'Riprendi' in pg.evaluate(BARRA), 'E Ascolta.ferma() con la lezione aperta: tasto al suo posto, audio acceso, «Riprendi» (%s)' % pg.evaluate(BARRA))
    pg.locator('.lz-voce [data-az="pausa"]').click(); ok(prova(pg, ACCESA % 2), 'E «Riprendi» parla')
    pg.evaluate("() => { __s.suono = false; __ferma('viewer_stopped'); setTimeout(() => __s.dici(false), 50); }"); ok(prova(pg, "() => document.querySelector('.lz-voce-n').textContent === 'Accendi l’audio'"), 'E audio spento dallo studente, detto prima dell\'evento: «Accendi l’audio»'); pg.evaluate("() => __accendi()"); ok(prova(pg, ACCESA % 3), 'E e riaccendendolo riparte'); ctx.close()
    # G (D) spento e riacceso prima che arrivi il rifiuto di speak: l'evento «acceso» è già passato
    ctx, pg = parla({}); pg.evaluate("""() => { const M = window.__modo; M.rifiuta = 300; __s.spegni(); setTimeout(() => __accendi(), 100); }"""); ok(prova(pg, ACCESA % 2), 'G audio spento e riacceso in 100 ms, rifiuto dopo 300: la lezione riparte (%s)' % pg.evaluate(BARRA)); ctx.close()
    # G bis: tasto non disegnato e audio spento
    ctx, pg = pagina(b, {'senzaTasto': 1}); pg.evaluate(APRI); ok(prova(pg, "() => __s.rifiuti.length > 0 && document.querySelector('.lz-voce-n').textContent === 'Accendi l’audio'"), 'G senza tasto nella barra e audio spento: lo dice (%s)' % pg.evaluate(BARRA))
    pg.evaluate("() => __s.accendiAltrove()"); ok(prova(pg, ACCESA % 1), 'G acceso dal tasto dell\'app: parla (%s)' % pg.evaluate(BARRA)); ctx.close()
    # H (D su d77fce6b) mai ripartire contro lo studente
    PAUSA = "() => document.querySelector('.lz-voce [data-az=pausa]')"; T = "() => document.querySelector('.lz-voce [data-az=pausa]').textContent"; calma = lambda: pg.evaluate("() => new Promise(r => setTimeout(r, 900))")   # più dei 500 ms del vecchio timer: qui si prova che NON succede niente
    ctx, pg = parla({}); pg.evaluate("() => { __modo.rifiuta = 300; __s.spegni(); setTimeout(() => __accendi(), 100); setTimeout(%s, 200); }" % ("() => (%s)().click()" % PAUSA)); calma()
    ok(pg.evaluate("() => __s.letture.length") == 1 and pg.evaluate(T) == 'Riprendi', 'H Pausa toccata prima del rifiuto: resta in pausa (%s)' % pg.evaluate(BARRA)); pg.evaluate("() => { __modo.rifiuta = 0; }"); pg.locator('.lz-voce [data-az=pausa]').click(); ok(prova(pg, ACCESA % 2), 'H e «Riprendi» parla'); ctx.close()
    ctx, pg = parla({}); pg.locator('.lz-voce [data-az=pausa]').click(); pg.evaluate("() => __ferma('viewer_stopped')"); calma()
    ok(pg.evaluate("() => __s.letture.length") == 1 and pg.evaluate(T) == 'Riprendi', 'H in pausa, Esc o Stop ad audio acceso: non riparte da sola (%s)' % pg.evaluate(BARRA)); ctx.close()
    ctx, pg = parla({}); pg.evaluate("() => { const t = window.__tts, s = t.speak; t.speak = r => { const p = s(r); setTimeout(() => __ferma('viewer_stopped'), 60); return p; }; __ferma('viewer_stopped'); }"); calma()
    ok(pg.evaluate("() => __s.letture.length") == 1 and pg.evaluate(T) == 'Riprendi' and 'Accendi' not in pg.evaluate(BARRA), 'H fermata ad audio acceso: nessuna ripartenza, «Riprendi» (%d letture, %s)' % (pg.evaluate("() => __s.letture.length"), pg.evaluate(BARRA))); ctx.close()
    ctx, pg = parla({}); pg.evaluate("() => { __modo.rifiuta = 200; __modo.errore = 'no_gesture'; __s.spegni(); setTimeout(() => __accendi(), 100); }"); prova(pg, "() => __s.rifiuti.includes('no_gesture')"); calma()
    ok(pg.evaluate(T) == 'Riprendi' and not pg.evaluate("() => document.body.textContent.includes('no_gesture')"), 'H riprova rifiutata perché serve un tocco: «Riprendi», senza avviso (%s)' % pg.evaluate(BARRA)); ctx.close()
    # I la voce di Claude arriva mentre legge quella del sistema: la frase non si tronca, si passa a Claude quando lo studente accende l'audio
    SIS = "window.__sis = []; window.__tronche = 0; Object.defineProperty(window, 'speechSynthesis', { configurable: true, value: { speak(u) { __sis.push(u.text); const c = this; c.u = u; setTimeout(() => { if (c.u === u) { c.u = null; u.onend && u.onend(); } }, 700); }, cancel() { if (this.u) { __tronche++; const u = this.u; this.u = null; u.onerror && u.onerror({ error: 'interrupted' }); } }, getVoices: () => [] } });"
    ctx, pg = pagina(b, {'evento': 1, 'use': 1500}, "{ const v = window.setTimeout; window.setTimeout = (f, ms, ...x) => v(f, ms === 15000 ? 300 : ms, ...x); }" + SIS); pg.evaluate(APRI); prova(pg, "() => __sis.length >= 1")
    ok(prova(pg, "() => !!__s.slot"), 'I arrivata la voce di Claude, il tasto audio compare'); n = pg.evaluate("() => __sis.length"); ok(prova(pg, "() => __sis.length > %d" % n) and pg.evaluate("() => __tronche === 0 && !__s.letture.length") and 'Accendi' not in pg.evaluate(BARRA), 'I e la voce del sistema continua, nessuna frase troncata (%s)' % pg.evaluate(BARRA))
    pg.evaluate("() => __accendi()"); ok(prova(pg, "() => __s.letture.length === 1"), 'I acceso l\'audio, continua Claude (%s, dal paragrafo %s)' % (pg.evaluate(BARRA), pg.evaluate("() => __s.letture[0]?.[0]"))); ctx.close()
    # M (D) voce del sistema in pausa per mano dello studente, poi accende l'audio di Claude: la pausa resta, e «Riprendi» continua con Claude
    ctx, pg = pagina(b, {'evento': 1, 'use': 1500}, "{ const v = window.setTimeout; window.setTimeout = (f, ms, ...x) => v(f, ms === 15000 ? 300 : ms, ...x); }" + SIS); pg.evaluate(APRI); prova(pg, "() => __sis.length >= 1"); prova(pg, "() => !!__s.slot")
    pg.evaluate("() => (%s)().click()" % PAUSA); n = pg.evaluate("() => __sis.length"); pg.evaluate("() => __accendi()"); calma()
    ok(pg.evaluate(T) == 'Riprendi' and pg.evaluate("() => __sis.length === %d && !__s.letture.length" % n), 'M in pausa, acceso l\'audio: non riparte da sola (%s)' % pg.evaluate(BARRA))
    pg.evaluate("() => (%s)().click()" % PAUSA); ok(prova(pg, "() => __s.letture.length === 1") and pg.evaluate("() => __sis.length === %d" % n), 'M «Riprendi»: continua con la voce di Claude'); ctx.close()
    # L un'eccezione nella lettura non conta come letto
    ctx, pg = pagina(b, {'evento': 1, 'use': 9e6}, "{ const v = window.setTimeout; window.setTimeout = (f, ms, ...x) => v(f, ms === 15000 ? 300 : ms, ...x); } Object.defineProperty(window, 'speechSynthesis', { configurable: true, value: { speak() { throw Error('rotta'); }, cancel() {}, getVoices: () => [] } });"); pg.evaluate(APRI); prova(pg, "() => (%s)()?.textContent === 'Riprendi'" % PAUSA)
    ok(pg.evaluate(T) == 'Riprendi' and pg.evaluate("() => [...document.querySelectorAll('.lz-traccia i')].every(x => x.style.transform === 'scaleX(0)')"), 'L la voce del sistema si rompe: niente è segnato come letto (%s)' % pg.evaluate(BARRA)); ctx.close()
    # F nessuna voce: niente è segnato come letto; se quella di Claude arriva tardi, l'ascolto la prende da sé (i 15 s sono accorciati)
    CORTI = "{ const v = window.setTimeout; window.setTimeout = (f, ms, ...x) => v(f, ms === 15000 ? 300 : ms, ...x); }"
    for nome, sint in (('senza voce del sistema', "Object.defineProperty(window, 'speechSynthesis', { configurable: true, value: undefined })"), ('voce del sistema rifiutata dal browser', "Object.defineProperty(window, 'speechSynthesis', { configurable: true, value: { speak(u) { setTimeout(() => u.onerror && u.onerror({ error: 'not-allowed' }), 5); }, cancel() {}, getVoices: () => [] } })")):
        ctx, pg = pagina(b, {'evento': 1, 'use': 5000}, CORTI + sint); pg.evaluate(APRI); prova(pg, "() => document.querySelector('.lz-voce [data-az=pausa]')?.textContent === 'Riprendi'")
        ok('Preparo la voce' in pg.evaluate(BARRA) and pg.evaluate("() => [...document.querySelectorAll('.lz-traccia i')].every(x => x.style.transform === 'scaleX(0)')"), 'F %s: nessun paragrafo segnato come letto, la barra lo dice (%s)' % (nome, pg.evaluate(BARRA)))
        ok(prova(pg, "() => __s.slot && document.querySelector('.lz-voce-n').textContent === 'Accendi l’audio'"), 'F %s: arrivata la voce di Claude, il tasto compare da solo (%s)' % (nome, pg.evaluate(BARRA))); pg.evaluate("() => __accendi()")
        ok(prova(pg, "() => __s.letture.length === 1 && __s.letture[0][0] === 't'"), 'F %s: e la lezione parte dal titolo' % nome); ctx.close()
    ctx, pg = pagina(b, {'evento': 1, 'use': 9e6}, CORTI + "Object.defineProperty(window, 'speechSynthesis', { configurable: true, value: undefined })"); pg.evaluate(APRI); prova(pg, "() => document.querySelector('.lz-voce [data-az=pausa]')?.textContent === 'Riprendi'"); pg.evaluate("() => __ferma('x')")
    ok('Riprendi' in pg.evaluate(BARRA) and pg.evaluate("() => [...document.querySelectorAll('.lz-traccia i')].every(x => x.style.transform === 'scaleX(0)')"), 'F nessuna voce mai: resta da leggere (%s)' % pg.evaluate(BARRA)); ctx.close()
    for codice, testo in (('rate_limited', 'è al limite'), ('unavailable', 'non risponde (unavailable)'), ('no_gesture', 'non risponde (no_gesture)')):
        ctx, pg = pagina(b, {'errore': codice, 'evento': 1}); pg.evaluate(APRI); aspetta(pg, "() => !!__s.slot"); pg.evaluate("() => __accendi()")
        ok(prova(pg, "() => document.body.textContent.includes(%s) && document.querySelector('.lz-voce [data-az=pausa]').textContent === 'Riprendi'" % json.dumps('La voce di Claude ' + testo)), 'B %s: motivo detto e «Riprendi» pronto (%s)' % (codice, pg.evaluate(BARRA)))
        pg.evaluate("() => { delete __modo.errore; }"); pg.locator('.lz-voce [data-az="pausa"]').click()
        ok(prova(pg, "() => __s.letture.length === 1"), 'B %s: tolto il guasto, «Riprendi» parla' % codice)
        if codice == 'no_gesture':
            pg.evaluate("() => __ferma('hidden')")
            ok(prova(pg, "() => document.querySelector('.lz-voce [data-az=pausa]').textContent === 'Riprendi'") and not pg.evaluate("() => document.body.textContent.includes('(stopped)')"), 'C secondo piano: «Riprendi» pronto, nessun avviso (%s)' % pg.evaluate(BARRA))
            pg.locator('.lz-voce [data-az="pausa"]').click()
            ok(prova(pg, "() => __s.letture.length === 2"), 'C un tocco su «Riprendi» riprende')
        ctx.close()
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err)); raise SystemExit(1 if err else 0)
