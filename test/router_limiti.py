"""07/12 (intervento «Router · limiti reali di Groq, Cohere e Gemini», D3–D5). Servizi simulati: solo la rete dei fornitori (fetch finto),
router, contatori di quota e coda veri. Difetti misurati con le sonde vere del 07/12 (handoff, «QUIZ · FONTE PER LOTTO — DIAGNOSI»):
- D4: Groq gpt-oss-120b 429 «tokens per day (TPD): Limit 200000, Used 198765 … Please try again in 7m12.48s» (senza retry-after leggibile
  via CORS). Il router non conosceva il TPD, metteva il modello in pausa 65 s invece di 7 min e la coda riprovava ogni 65 s.
- D5: sola Gemini, 3 modelli su 3 in 503 «high demand» → «Nessun modello ha risposto» non era transitorio → coda in pausa con errore.
- D3: Cohere command-a a 43,7k caratteri annullata a 30.001 ms (risolta con lo streaming; Cohere e streaming ritirati il 13/12 notte): resta il primo byte.
  Qui i tempi del router sono ridotti (primo byte 500 ms) e la generazione finta dura 1,5 s: stessa proporzione, test breve."""
import os, time
from playwright.sync_api import sync_playwright
from comune import servi

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m, flush=True)
    if not c: err.append(m)

# window.RETE[fornitore][modello] = 'ok' | '503' | { s: 429, msg } | { lento: ms } | 'muto'. Ogni chiamata di chat finisce in window.LOG.
PREPARA = r"""
window.prepara = (chiavi, rete) => {
  Object.keys(localStorage).filter(k => /^imc-(ai-|groq-chiave|gemini-chiave|modelli-)/.test(k)).forEach(k => localStorage.removeItem(k));
  const K = { gemini: 'AIza' + 'x'.repeat(35), groq: 'gsk_' + 'x'.repeat(48), cohere: 'c'.repeat(40) };
  for (const p of IA.PROVS) IA.impostaChiave(p, chiavi.includes(p) ? K[p] : '');
  IA.azzera(); window.RETE = rete; window.LOG = [];
  const MODELLI = { gemini: ['gemini-3.5-flash-lite', 'gemini-3.1-flash-lite', 'gemini-3.8-flash'], groq: ['openai/gpt-oss-120b', 'openai/gpt-oss-20b'], cohere: ['command-a-03-2025'] };
  const prov = u => /generativelanguage/.test(u) ? 'gemini' : /groq\.com/.test(u) ? 'groq' : /cohere/.test(u) ? 'cohere' : '';
  const annullabile = (o, ms, fai) => new Promise((si, no) => { const t = setTimeout(() => si(fai()), ms);
    o.signal && o.signal.addEventListener('abort', () => { clearTimeout(t); no(new DOMException('annullata', 'AbortError')); }); });
  const RISPOSTA = { choices: [{ message: { content: '{"ok":1,"domande":[]}' } }], usage: { prompt_tokens: 100, completion_tokens: 20 } };
  window.fetch = async (u, o) => { u = String(u); const p = prov(u); if (!p) return new Response('{}', { status: 404 });
    if (/\/models/.test(u)) return new Response(JSON.stringify({ data: MODELLI[p].map(id => ({ id })) }));
    const b = JSON.parse(o.body), x = { p, modello: b.model, stream: !!b.stream, uso: !!(b.stream_options && b.stream_options.include_usage), t: Date.now() }; LOG.push(x);
    const c = (RETE[p] || {})[b.model] || 'ok'; x.esito = c.s || c;
    if (c === 'muto') return annullabile(o, 1e9, () => null);
    if (c === 'ritirato') return new Response(JSON.stringify({ error: { code: 404, message: 'This model models/' + b.model + ' is no longer available to new users. Please update your code to use a newer model.', status: 'NOT_FOUND' } }), { status: 404 });
    if (c === '503') return new Response(JSON.stringify({ error: { code: 503, message: 'The model is overloaded due to high demand. Please try again later.', status: 'UNAVAILABLE' } }), { status: 503 });
    if (c.s === 429) return new Response(JSON.stringify({ error: { message: c.msg, type: 'tokens', code: 'rate_limit_exceeded' } }), { status: 429 });
    if (c.lento && !b.stream) return annullabile(o, c.lento, () => new Response(JSON.stringify(RISPOSTA)));   // come Cohere vero: intestazioni a generazione finita
    if (c.lento) {   // streaming: intestazioni subito, i pezzi arrivano durante la generazione
      const enc = new TextEncoder(), pezzi = ['{"ok":1,', '"domande":[]}'];
      const corpo = new ReadableStream({ start(ctl) { let i = 0, chiuso = false;
        o.signal && o.signal.addEventListener('abort', () => { chiuso = true; try { ctl.error(new DOMException('annullata', 'AbortError')); } catch (_) {} });
        const passo = () => { if (chiuso) return;
          if (i < pezzi.length) { ctl.enqueue(enc.encode('data: ' + JSON.stringify({ choices: [{ delta: { content: pezzi[i++] } }] }) + '\n\n')); setTimeout(passo, c.lento / pezzi.length); }
          else { ctl.enqueue(enc.encode('data: ' + JSON.stringify({ choices: [{ delta: {}, finish_reason: 'stop' }], ...(b.stream_options && b.stream_options.include_usage ? { usage: { prompt_tokens: 100, completion_tokens: 20 } } : {}) }) + '\n\ndata: [DONE]\n\n')); ctl.close(); } };
        setTimeout(passo, 50); } });
      return new Response(corpo, { status: 200, headers: { 'content-type': 'text/event-stream' } });
    }
    return new Response(JSON.stringify(RISPOSTA), { status: 200 });
  };
};
window.chiedi = async (car) => { const t0 = Date.now();
  try { const r = await IA.chiedi([{ role: 'system', content: 'Rispondi in JSON.' }, { role: 'user', content: 'x'.repeat(car || 2000) }], 'genera', { tronca: false, prudente: true });
    return { ok: true, prov: r.prov, modello: r.modello, j: r.j, ms: Date.now() - t0 }; }
  catch (e) { return { ok: false, msg: String(e.message || e), transitorio: !!e.transitorio, riprovaIl: e.riprovaIl || 0, ms: Date.now() - t0 }; } };
"""
TPD = lambda m, usato, attesa: {'s': 429, 'msg': 'Rate limit reached for model `%s` in organization `org_x` service tier `on_demand` on tokens per day (TPD): Limit 200000, Used %d, Requested 6210. Please try again in %s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing' % (m, usato, attesa)}
G120, G20 = 'openai/gpt-oss-120b', 'openai/gpt-oss-20b'

# Lavoro «qcreato» della coda vera; il lotto chiama il router vero (stesse opzioni dei lotti di Crea quiz)
LAVORO = """async () => { await caricaStrumentiQuiz(); const acc = CodaQuiz.accountAttuale();
  const r = { id: 'qc-rl-' + Date.now(), type: 'qcreato', updatedAt: 0, titolo: 'rl', argomento: 'rl', materia: 'M', cosa: '', fonti: [], domande: [], creato: '', modelli: [], scartate: 0,
    ripresa: { argomento: 'rl', materia: 'M', cosa: '', extra: '', fonti: [], nMcq: 6, nFill: 0, testoIncollato: 'x' } };
  await Stato.salva(r); const l = await CodaQuiz.aggiungi(acc, { tipo: 'qcreato', id: r.id, versione: 'v1' }, { quantita: 6 });
  CreaQuiz.lotto = async () => { await IA.chiedi([{ role: 'user', content: 'x'.repeat(2000) }], 'genera', { tronca: false, prudente: true }); throw new Error('non atteso: il router ha risposto'); };
  const t0 = Date.now(), e = await CodaQuizRunner.avanza(acc, undefined, { soloLavori: [l.id] }), x = (await CodaQuiz.lista(acc)).find(y => y.id === l.id);
  return { esito: e.esito, transitorio: !!e.transitorio, stato: x.stato, attesa: (x.prossimoTentativoIl || 0) - t0, errore: x.ultimoErrore || e.errore || '' }; }"""

# A5: bordi della pillola registrati appena entra nel DOM (animazione d'apertura al primo fotogramma) e a ogni cambio di testo
BORDI = """() => { window.BORDI = []; const misura = () => document.querySelectorAll('.audio-pillola').forEach(p => { const r = p.getBoundingClientRect(); BORDI.push([r.left, r.right]); });
  new MutationObserver(misura).observe(document.body, { childList: true, subtree: true, characterData: true }); }"""
GEOMETRIA = """() => { const s = document.querySelector('.audio-pillola .audio-stato');
  return { min: Math.min(...BORDI.map(x => x[0])), max: Math.max(...BORDI.map(x => x[1])), n: BORDI.length,
    tagliato: !s || s.scrollWidth > s.clientWidth + 1 || s.scrollHeight > s.clientHeight + 1 }; }"""

with sync_playwright() as pw:
    b = pw.chromium.launch()
    def pagina():
        ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT')
        pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
        pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar'); pg.evaluate(PREPARA)
        return ctx, pg

    print('— D4 · Groq: quota giornaliera (TPD) e «try again in» del corpo', flush=True)
    ctx, pg = pagina(); E = pg.evaluate
    # D4a: il router conosce il TPD di gpt-oss: con 190.000 token già usati oggi sul 120b (oltre l'85% di 200.000) passa al 20b senza chiamare il 120b
    E("(r) => { prepara(['groq'], r); const g = new Date(), d = g.getFullYear() + '-' + (g.getMonth() + 1) + '-' + g.getDate();"
      " localStorage.setItem('imc-ai-uso', JSON.stringify({ 'groq:openai/gpt-oss-120b': { g: d, n: 40, w: [], t: 190000 } })); }", {'groq': {G120: TPD(G120, 198765, '7m12.48s')}})
    r = E("() => chiedi()"); log = E("() => LOG.map(x => x.modello)")
    ok(r['ok'] and r['modello'] == G20 and G120 not in log, 'D4a: 120b con 190k token oggi (TPD 200k) saltato senza richiesta, risponde il 20b (%s, chiamate %s)' % (r.get('modello') or r.get('msg'), log))
    # D4b: 429 TPD con «Please try again in 7m12.48s» nel corpo e nessuna intestazione: pausa del 120b ≥ 7 min (non 65 s), ripiego al 20b,
    # contatore del giorno allineato a «Used 198765»
    E("(r) => prepara(['groq'], r)", {'groq': {G120: TPD(G120, 198765, '7m12.48s')}})
    r = E("() => chiedi()"); log = E("() => LOG.map(x => x.modello)")
    pausa = E("() => { const s = IA._r.RM['groq:openai/gpt-oss-120b']; return s ? s.finoA - Date.now() : 0; }")
    usato = E("() => IA._r.contatori('groq:openai/gpt-oss-120b').tpdToday")
    ok(r['ok'] and r['modello'] == G20 and log == [G120, G20], 'D4b: dopo il 429 TPD del 120b la stessa richiesta scende al 20b (%s, chiamate %s)' % (r.get('modello') or r.get('msg'), log))
    ok(7 * 60e3 <= pausa <= 7 * 60e3 + 13e3, 'D4b: pausa del 120b dal corpo «try again in 7m12.48s»: %.0f s (prima 65 s)' % (pausa / 1000))
    ok(usato >= 198765, 'D4b: contatore TPD di oggi allineato a «Used 198765» del fornitore: %d' % usato)
    r2 = E("() => chiedi()"); log2 = E("() => LOG.map(x => x.modello)")
    ok(r2['ok'] and log2.count(G120) == 1, 'D4b: la richiesta seguente non ritenta il 120b in pausa (chiamate %s)' % log2)
    # D4c: entrambi i modelli Groq in 429 TPD → errore con l'ora vera di ripresa (il più vicino: 3m5s) e coda rimandata a quell'ora, non a 65 s
    E("(r) => prepara(['groq'], r)", {'groq': {G120: TPD(G120, 198765, '7m12.48s'), G20: TPD(G20, 199990, '3m5s')}})
    r = E("() => chiedi()")
    ok(not r['ok'] and r['transitorio'] and 3 * 60e3 <= r['riprovaIl'] - time.time() * 1000 <= 3 * 60e3 + 10e3 and 'riprova verso le' in r['msg'],
       'D4c: tutti i Groq in TPD → errore transitorio con ripresa tra ~3m5s (%s; riprovaIl tra %.0f s)' % (r['msg'][:90], (r['riprovaIl'] - time.time() * 1000) / 1000))
    E("(r) => prepara(['groq'], r)", {'groq': {G120: TPD(G120, 198765, '7m12.48s'), G20: TPD(G20, 199990, '3m5s')}})
    c = E(LAVORO)
    ok(c['esito'] == 'rimandato' and c['stato'] == 'in_coda' and 3 * 60e3 <= c['attesa'] <= 3 * 60e3 + 10e3,
       'D4c: la coda riprova all\'ora del fornitore, non ogni 65 s (attesa %.0f s, %s)' % (c['attesa'] / 1000, c))
    ctx.close()

    print('— D5 · Gemini: tutti i modelli sovraccarichi (503 «high demand»)', flush=True)
    ctx, pg = pagina(); E = pg.evaluate
    SOVRA = {'gemini': {'gemini-3.5-flash-lite': '503', 'gemini-3.1-flash-lite': '503', 'gemini-3.8-flash': '503'}}
    E("(r) => prepara(['gemini'], r)", SOVRA)
    r = E("() => chiedi()"); n = E("() => LOG.length")
    ok(not r['ok'] and r['transitorio'] and 50e3 <= r['riprovaIl'] - time.time() * 1000 <= 61e3,
       'D5: 3/3 modelli in 503 di sovraccarico → errore transitorio, ripresa alla fine della pausa di 60 s (%s; %d chiamate)' % (r['msg'][:90], n))
    E("(r) => prepara(['gemini'], r)", SOVRA)
    c = E(LAVORO)
    ok(c['esito'] == 'rimandato' and c['transitorio'] and c['stato'] == 'in_coda' and 50e3 <= c['attesa'] <= 61e3,
       'D5: la coda rimanda il lavoro come transitorio alla fine della pausa (%s)' % c)
    # dal percorso vero di Crea quiz (generaInCoda): prima pillola d'errore e lavoro in pausa con errore; ora resta in coda con la ripresa automatica
    ctx.close(); ctx, pg = pagina(); E = pg.evaluate   # contesto nuovo: nella coda c'è solo il lavoro di Crea quiz
    E("async (r) => { await caricaStrumentiQuiz(); prepara(['gemini'], r); }", SOVRA)
    E(BORDI)
    pg.evaluate("() => { void CreaQuiz.avvia({ argomento: 'sovraccarico', materia: 'Psichiatria', cosa: 'teoria', extra: '', nMcq: 6, nFill: 0, fonti: [], testoIncollato: 'Il genio secondo Lombroso. '.repeat(200) }); }")
    pg.wait_for_function("() => /riprendo da solo|Nessun modello/.test(document.querySelector('.audio-pillola')?.innerText || '')", timeout=30000)   # ripresa automatica o errore
    s = E("async () => { const l = (await CodaQuiz.lista(CodaQuiz.accountAttuale())).filter(x => x.sorgente.tipo === 'qcreato').pop(); return { pillola: document.querySelector('.audio-pillola')?.innerText || '', stato: l && l.stato }; }")
    ok('riprendo da solo' in s['pillola'] and 'Nessun modello' not in s['pillola'] and s['stato'] == 'in_coda', 'D5: Crea quiz resta in coda con la ripresa automatica (%s)' % s)
    # allineamento 3 (07/12): il sovraccarico non è un limite di quota, la pillola lo dice
    ok('sovraccaric' in s['pillola'].lower() and 'Limite del provider' not in s['pillola'], 'A3: con i modelli sovraccarichi la pillola non dice «Limite del provider» (%s)' % s['pillola'])
    # allineamento 5 (07/12): a 360 px la pillola resta dentro lo schermo anche mentre si apre e il testo non è tagliato
    g = E(GEOMETRIA)
    ok(g['min'] >= 0 and g['max'] <= 360, 'A5: la pillola resta tra 0 e 360 px anche durante l\'animazione d\'apertura (%s)' % g)
    ok(not g['tagliato'], 'A5: il testo della pillola non è tagliato a 360 px (%s)' % g)
    pg.screenshot(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'router-limiti-d5.png'))
    ctx.close()
    # A3, controprova: con un limite di quota vero (Groq in TPD) la pillola dice ancora «Limite del provider»
    ctx, pg = pagina(); E = pg.evaluate
    E("async (r) => { await caricaStrumentiQuiz(); prepara(['groq'], r); }", {'groq': {G120: TPD(G120, 198765, '7m12.48s'), G20: TPD(G20, 199990, '3m5s')}})
    pg.evaluate("() => { void CreaQuiz.avvia({ argomento: 'quota', materia: 'Psichiatria', cosa: 'teoria', extra: '', nMcq: 6, nFill: 0, fonti: [], testoIncollato: 'Il genio secondo Lombroso. '.repeat(200) }); }")
    pg.wait_for_function("() => /riprendo da solo|Limite gratuito/.test(document.querySelector('.audio-pillola')?.innerText || '')", timeout=30000)
    p = E("() => document.querySelector('.audio-pillola').innerText")
    ok('Limite del provider' in p and 'sovraccaric' not in p.lower(), 'A3: con la quota giornaliera finita la pillola dice «Limite del provider» (%s)' % p)
    ctx.close()

    print('— Allineamento 1 · revisore dei quiz con tutti i modelli sovraccarichi', flush=True)
    ctx, pg = pagina(); E = pg.evaluate
    E("async () => { await caricaStrumentiQuiz(); prepara(['gemini'], {}); }")
    # generazione vera dal router con domande valide (citazione verbatim, 5 opzioni); il revisore cieco trova 503 «high demand» su ogni modello
    E("""(fonte) => { const base = window.fetch; window.REV = 0;
      const mcq = i => ({ lv: 'Sbarramento', q: ['Fulcro', 'Asta', 'Leva', 'Perno', 'Braccio', 'Carico'][i % 6] + ' ' + i + ' w' + i + 'a w' + i + 'b: quale affermazione è corretta?',
        o: ['Giusta ' + i, 'Sbagliata A' + i + ' più lunga', 'Sbagliata B' + i + ' più lunga', 'Sbagliata C' + i + ' più lunga', 'Sbagliata D' + i + ' più lunga'],
        e: ['Cosa chiede: x', 'Il concetto: y', 'Passaggio 1: z', 'In sintesi: w'], ew: ['a', 'b', 'c', 'd'], r: 'Testo incollato', cit: [{ t: fonte, f: 'Testo incollato' }] });
      let k = 0;
      window.fetch = async (u, o) => { if (/\\/models/.test(String(u))) return base(u, o);
        const b = JSON.parse(o.body), sys = b.messages[0].content, us = b.messages[b.messages.length - 1].content;
        if (sys.includes('revisore') && !sys.includes('correzioni')) { REV++; return new Response(JSON.stringify({ error: { code: 503, message: 'The model is overloaded due to high demand. Please try again later.', status: 'UNAVAILABLE' } }), { status: 503 }); }
        if (sys.includes('revisore delle correzioni')) return new Response(JSON.stringify({ choices: [{ message: { content: JSON.stringify({ correzioni: [] }) } }] }));
        const n = +((us.match(/Scrivi (\\d+) domande a risposta multipla/) || [])[1] || 0);
        return new Response(JSON.stringify({ choices: [{ message: { content: JSON.stringify({ domande: Array.from({ length: n }, () => mcq(k++)) }) } }], usage: { prompt_tokens: 100, completion_tokens: 20 } })); }; }""",
      "Una leva è una macchina semplice costituita da un'asta rigida che può ruotare attorno a un punto fisso detto fulcro")
    pg.evaluate("() => { void CreaQuiz.avvia({ argomento: 'leva', materia: 'Fisica', cosa: 'teoria', extra: '', nMcq: 6, nFill: 0, fonti: [], testoIncollato: \"Una leva è una macchina semplice costituita da un'asta rigida che può ruotare attorno a un punto fisso detto fulcro. \".repeat(30) }); }")
    try: pg.wait_for_function("() => /revisore .*riprendo alle|Revisione interrotta|Revisore ancora|pronte/.test(document.querySelector('.audio-pillola')?.innerText || '')", timeout=40000)
    except Exception: print('DEBUG', E("() => [document.querySelector('.audio-pillola')?.innerText, REV, LOG.length]")); raise
    p = E("() => document.querySelector('.audio-pillola').innerText"); n = E("() => REV")
    E(BORDI); E("() => { const s = document.querySelector('.audio-pillola .audio-stato'); s.textContent = s.textContent + ' '; }")   # rimisura con il testo attuale
    g = E(GEOMETRIA)
    ok(g['min'] >= 0 and g['max'] <= 360 and not g['tagliato'], 'A5: pillola del revisore dentro 360 px, testo intero (%s)' % g)
    ok(n >= 1 and 'riprendo alle' in p and 'sovraccaric' in p.lower(), 'A1: revisore con i modelli sovraccarichi → aspetta la fine della pausa e riprova, non interrompe la revisione (%s; %d richieste al revisore)' % (p, n))
    ctx.close()

    print('— Allineamento 2 · trascrizione audio con Groq in 429', flush=True)
    ctx, pg = pagina(); E = pg.evaluate
    E("() => prepara(['groq'], {})")
    r = E("""async () => { window.fetch = async (u) => /\\/models/.test(String(u)) ? new Response(JSON.stringify({ data: [{ id: 'whisper-large-v3-turbo' }] }))
        : new Response(JSON.stringify({ error: { message: 'Rate limit reached for model `whisper-large-v3-turbo` in organization `org_x` on audio seconds per hour (ASH): Limit 7200, Used 7190, Requested 300. Please try again in 7m12.48s.', type: 'seconds', code: 'rate_limit_exceeded' } }), { status: 429 });
      try { await IA.trascrivi(new Blob([new Uint8Array(100)], { type: 'audio/webm' })); return { ok: true }; }
      catch (e) { return { ok: false, msg: String(e.message || e), transitorio: !!e.transitorio, riprovaIl: e.riprovaIl || 0 }; } }""")
    tra = (r.get('riprovaIl', 0) - time.time() * 1000) / 1000
    ok(not r['ok'] and 'riprova verso le' in r['msg'] and r['transitorio'] and 7 * 60 - 5 <= tra <= 7 * 60 + 15,
       'A2: audio in 429 → «riprova verso le HH:MM» con l\'ora del corpo (7m12s), errore transitorio (%s; tra %.0f s)' % (r.get('msg', '')[:100], tra))
    ctx.close()

    # 13/12 notte: Cohere ritirato e con lui lo streaming (serviva solo a lui). Resta il controllo del primo byte, qui su Groq
    print('— D3 · primo byte: fornitore muto annullato al tempo del primo byte; nessuna richiesta in streaming', flush=True)
    ctx, pg = pagina(); E = pg.evaluate
    E("(r) => { prepara(['groq'], r); IA.impostaTimeout('groq', { primoByte: 500, risposta: 5000, totale: 6000 }); }", {'groq': {'openai/gpt-oss-120b': 'muto', 'openai/gpt-oss-20b': 'muto'}})
    r = E("() => chiedi(2000)"); log = E("() => LOG")
    ok(not r['ok'] and 'timeout' in r['msg'] and r['ms'] < 1500 * max(1, len(log)), 'D3: Groq muto annullato al primo byte (%d ms su %d richieste, %s)' % (r['ms'], len(log), r['msg'][:60]))
    ok(log and not any(x['stream'] for x in log), 'D3: nessuna richiesta in streaming dopo il ritiro di Cohere (%s)' % [x['stream'] for x in log])
    # 21/12 (voce 4, scelta dell'utente: «si accorcia l'attesa»): Gemini muto si lascia dopo 20 s + 1 s ogni 160 token d'uscita chiesti, mai oltre 45 s.
    # La risposta non è in streaming: il primo byte arriva a generazione finita, un limite uguale per tutti taglierebbe le scritture lunghe e valide.
    print('— Voce 4 · attesa di Gemini in proporzione alla risposta chiesta', flush=True)
    r = E("""async () => { const vero = window.setTimeout, out = {};
      const limite = async (prov, ruolo, maxOut) => { prepara([prov], {}); const visti = [];
        window.setTimeout = (f, ms, ...a) => { if (ms >= 15000 && ms <= 60000) visti.push(Math.round(ms)); return vero(f, ms, ...a); };
        try { await IA.chiedi([{ role: 'user', content: 'x' }], ruolo, maxOut && maxOut.attese ? maxOut : maxOut ? { maxOut } : {}); } finally { window.setTimeout = vero; }
        return visti.pop(); };   // l'ultima richiesta è la chat (prima c'è l'elenco dei modelli)
      IA.impostaTimeout('groq', { primoByte: 30000, risposta: 90000, totale: 120000 });   // il controllo D3 qui sopra li aveva ridotti
      out.corta = await limite('gemini', 'genera', 160); out.media = await limite('gemini', 'genera', 1600); out.lunga = await limite('gemini', 'genera', 4096);
      out.ruolo = await limite('gemini', 'revisiona', 0); out.attese = await limite('gemini', 'genera', { attese: 6 * IA.TOK_DOMANDA }); out.groqCorta = await limite('groq', 'genera', 160); out.groqLunga = await limite('groq', 'genera', 4096); return out; }""")
    ok(r['corta'] == 21000 and r['media'] == 30000 and r['lunga'] == 45000, 'Gemini: 160 token → 21 s, 1.600 → 30 s, 4.096 → tetto di 45 s (%s)' % r)
    ok(r['ruolo'] == 26250, 'senza maxOut vale l\'uscita prevista del ruolo: revisiona 1.000 token → 26,25 s (%s)' % r['ruolo'])
    ok(r['attese'] == 44375, 'lotto da 6 domande senza tetto: vale la lunghezza attesa, 44,4 s; con la stima del ruolo sarebbero 29 s e una scrittura valida verrebbe tagliata (%s)' % r['attese'])
    ok(r['groqCorta'] == r['groqLunga'] == 30000, 'Groq non cambia: 30 s (%s, %s)' % (r['groqCorta'], r['groqLunga']))
    # comportamento, tempi veri / 20: base 1 s, tetto 2,25 s, generazione finta 1,7 s (= 34 s veri)
    G3 = ['gemini-3.5-flash-lite', 'gemini-3.1-flash-lite', 'gemini-3.8-flash']
    PROVA = """async ([rete, maxOut]) => { prepara(['gemini'], rete); IA.impostaTimeout('gemini', { base: 1000, perToken: 0.3125, primoByte: 2250 });
      const f0 = window.fetch, tagli = []; window.fetch = async (u, o) => { const t0 = performance.now(); try { return await f0(u, o); } catch (e) { tagli.push(Math.round(performance.now() - t0)); throw e; } };
      try { const r = await IA.chiedi([{ role: 'user', content: 'x' }], 'genera', { maxOut, tronca: false, prudente: true }); return { ok: true, modello: r.modello, tagli }; }
      catch (e) { return { ok: false, msg: String(e.message || e), tagli }; } }"""
    r = E(PROVA, [{'gemini': {m: 'muto' for m in G3}}, 100])
    ok(not r['ok'] and r['tagli'] and max(r['tagli']) < 1700, 'muto con uscita corta → annullato al limite breve, non al tetto (%s ms, atteso ~1.030)' % r['tagli'])
    r = E(PROVA, [{'gemini': {m: {'lento': 1700} for m in G3}}, 4096])
    ok(r['ok'] and not r['tagli'], 'scrittura lunga lenta ma valida → arriva, nessun taglio (%s)' % r)
    E("() => IA.impostaTimeout('gemini', { base: 20000, perToken: 6.25, primoByte: 45000 })")
    # 09/12 (collaudo della coda): modello ritirato (Gemini «no longer available to new users», 404) → in pausa 24 h solo quel modello, anche fuori da Requesty
    E("(r) => prepara(['gemini'], r)", {'gemini': {'gemini-3.5-flash-lite': 'ritirato'}})
    r1 = E("() => chiedi(2000)"); r2 = E("() => chiedi(2000)"); log = E("() => LOG")
    ritirato = [x for x in log if x['modello'] == 'gemini-3.5-flash-lite']
    ok(r1['ok'] and r2['ok'] and r1['modello'] != 'gemini-3.5-flash-lite' and len(ritirato) == 1,
       'modello ritirato: un solo tentativo, poi il router passa al seguente (%d chiamate al ritirato; %s, %s)' % (len(ritirato), r1.get('modello'), r2.get('modello')))
    ctx.close()
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
raise SystemExit(1 if err else 0)
