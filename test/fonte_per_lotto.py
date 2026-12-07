"""07/12 (intervento «Quiz · fonte per lotto adattata ai modelli disponibili»).
Caso vero della misura di scala: chiavi Gemini + Groq + Cohere, Gemini sovraccarico (503 «high demand»), fonte incollata da 117k
caratteri (Lombroso), 20 domande. Prima: `limiteTesto` dava 120k a ogni lotto perché c'era la chiave Gemini, il router poteva solo
accorciare la coda del testo (sempre la stessa testa della fonte) e la run restava in «Limite del provider: riprendo…».
Il router qui è quello vero: si finge solo la rete dei fornitori (fetch), con i contatori di quota reali.
Controlli (3 scenari: Gemini 503, Gemini muto, sola Groq): la run chiude; scrittura e revisione stanno nel budget del modello che le
riceve (niente «testo accorciato»); ogni lotto legge una finestra diversa e il revisore la stessa del generatore.
Misura prima della correzione (0ac93bc): 20/20, ma 4/4 scritture accorciate e 1 finestra su 4; sola Groq: 0 richieste, ripresa ogni 65 s."""
import os, re, time
from playwright.sync_api import sync_playwright
from comune import servi
from mock_cervello import MOCK_CERVELLO

RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
root = os.environ.get('IMC_TEST_DIST', os.path.join(RADICE, 'dist'))
TESTO = open(os.path.join(RADICE, 'test', 'fixture-ai', 'scala', 'lombroso-genio-vol2.txt'), encoding='utf-8').read()
N = int(os.environ.get('IMC_N', '20'))
TETTO_S = int(os.environ.get('IMC_TETTO_S', '120'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m, flush=True)
    if not c: err.append(m)

# Rete finta dei fornitori. Gemini: 503 «high demand» (sovraccarico dichiarato). Groq e Cohere: rispondono come i modelli veri
# (mockCervello) e dichiarano i token. Ogni chiamata di chat lascia una traccia: fornitore, fase, caratteri delle FONTI, inizio della finestra.
RETE = MOCK_CERVELLO + r"""
(() => {
  const MODELLI = { gemini: ['gemini-3.5-flash-lite', 'gemini-3.5-flash'], groq: ['openai/gpt-oss-120b', 'openai/gpt-oss-20b'], cohere: ['command-a-03-2025'] };
  const prov = u => /generativelanguage/.test(u) ? 'gemini' : /groq\.com/.test(u) ? 'groq' : /cohere/.test(u) ? 'cohere' : '';
  window._rete = []; const vero = window.fetch.bind(window);
  window.fetch = async (u, o) => {
    u = String(u); const p = prov(u); if (!p) return vero(u, o);
    if (/\/models/.test(u)) return new Response(JSON.stringify({ data: MODELLI[p].map(id => ({ id })) }), { status: 200 });
    const b = JSON.parse(o.body), m = b.messages, sys = m[0].content, us = m[m.length - 1].content;
    const fonti = (us.split('FONTI:\n')[1] || ''), corpo = fonti.replace(/^\[\[[^\]]+\]\]\s*/, '');
    const fase = /revisore delle correzioni/.test(sys) ? 'correzioni' : /revisore/.test(sys) ? 'revisiona' : 'genera';
    const x = { p, modello: b.model, fase, caratteri: m.reduce((t, y) => t + String(y.content).length, 0), fonti: corpo.length, inizio: corpo.slice(0, 60), accorciato: /testo accorciato/.test(us) };
    window._rete.push(x);
    if (p === 'gemini') { const modo = window._gemini || '503'; x.esito = modo;
      if (modo === 'muto') return new Promise((_, no) => o.signal && o.signal.addEventListener('abort', () => no(new DOMException('annullata', 'AbortError'))));   // come il fetch vero: il timeout del router lo annulla
      if (modo === '429') return new Response(JSON.stringify({ error: { code: 429, message: 'Quota exceeded', status: 'RESOURCE_EXHAUSTED' } }), { status: 429 });
      return new Response(JSON.stringify({ error: { code: 503, message: 'The model is overloaded due to high demand. Please try again later.', status: 'UNAVAILABLE' } }), { status: 503 }); }
    const r = await window.mockCervello({ prov: p, modello: b.model })(m.map(y => ({ role: y.role, content: String(y.content) })), {});
    x.esito = 200;
    return new Response(JSON.stringify({ choices: [{ message: { content: JSON.stringify(r.j) } }], usage: { prompt_tokens: Math.ceil(x.caratteri / 3.5), completion_tokens: 800 } }),
      // Groq dichiara un tetto di 6.000 token/minuto (il router lo legge): il budget più piccolo della catena scende sotto FONTE_LOTTO
      { status: 200, headers: p === 'groq' ? { 'x-ratelimit-limit-tokens': '6000' } : {} });
  };
})();
"""

SCENARI = [  # (nome, chiavi, comportamento di Gemini)
    ('Gemini sovraccarico (503)', 'gemini,groq,cohere', '503'),
    ('Gemini muto (timeout del router)', 'gemini,groq,cohere', 'muto'),
    ('sola Groq (prima: «supera il limite» ripetuto ogni 65 s, 0 richieste)', 'groq', '503'),
]
if os.environ.get('IMC_SCENARIO'): SCENARI = [x for x in SCENARI if os.environ['IMC_SCENARIO'] in x[0]]
CHIAVI_FINTE = "{ gemini: 'AIza' + 'x'.repeat(35), groq: 'gsk_' + 'x'.repeat(48), cohere: 'c'.repeat(40) }"
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for nome, chiavi, gemini in SCENARI:
        print('— ' + nome, flush=True)
        ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT')
        ctx.add_init_script(RETE)
        pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
        pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
        pg.evaluate("m => { window._gemini = m; }", gemini)
        pg.evaluate("async c => { await caricaStrumentiQuiz(); const k = %s; for (const p of c.split(',')) IA.impostaChiave(p, k[p]); }" % CHIAVI_FINTE, chiavi)
        t0 = time.time()
        pg.evaluate("t => { void CreaQuiz.avvia({ argomento: 'origine e natura del genio secondo Lombroso', materia: 'Psichiatria', cosa: 'mix di teoria, applicazioni, trabocchetti e problemi', extra: '', nMcq: %d, nFill: 0, fonti: [], testoIncollato: t }); }" % N, TESTO)
        try:   # fine: pillola «pronte» oppure pillola con errore (⚠️), entro TETTO_S
            pg.wait_for_function("() => !!(document.querySelector('.audio-fine') || /⚠️/.test(document.querySelector('.audio-pillola')?.innerText || ''))", timeout=TETTO_S * 1000); fine = True
        except Exception: fine = False
        r = pg.evaluate("() => { const q = Stato.tutti('qcreato').pop() || { domande: [] }; return { pillola: document.querySelector('.audio-pillola')?.innerText || '', pronte: q.domande.length, cursore: q.cursoreFonte, rete: _rete }; }")
        rete, s = r['rete'], round(time.time() - t0)
        gen = [x for x in rete if x['fase'] == 'genera' and x['esito'] == 200]
        rev = [x for x in rete if x['fase'] == 'revisiona' and x['esito'] == 200]
        print('  %d s · «%s» · chiamate %d (gemini %d, groq %d, cohere %d) · fonte per scrittura %s' % (s, r['pillola'].strip()[:60], len(rete),
              sum(x['p'] == 'gemini' for x in rete), sum(x['p'] == 'groq' for x in rete), sum(x['p'] == 'cohere' for x in rete), [x['fonti'] for x in gen]), flush=True)
        ok(fine and r['pronte'] >= N, 'la run chiude: %d/%d pronte in %d s' % (r['pronte'], N, s))
        ok(gen and not any(x['accorciato'] for x in gen + rev), 'nessuna scrittura né revisione accorciata dal router: la finestra sta nel budget (%d su %d)' % (sum(x['accorciato'] for x in gen + rev), len(gen + rev)))
        ok(len(gen) >= 2 and len(set(x['inizio'] for x in gen)) == len(gen), 'ogni lotto legge una finestra diversa: %d inizi diversi su %d scritture' % (len(set(x['inizio'] for x in gen)), len(gen)))
        ok(len(rev) == len(gen) and all(a['inizio'] == b2['inizio'] for a, b2 in zip(gen, rev)), 'il revisore vede la stessa finestra del generatore')
        ok(sum(x['fonti'] for x in gen) < len(TESTO) and (r['cursore'] or 0) > 0, 'finestre consecutive: %d caratteri letti su %d, cursore %s' % (sum(x['fonti'] for x in gen), len(TESTO), r['cursore']))
        ctx.close()
    # Allineamento 1+2 (07/12): dal modulo vero, sola Groq, 117k incollati. Prima: «Riduci il testo a 22000 caratteri» e stima ~276 mila token
    # (tutto il testo a ogni richiesta); ora il testo passa (TESTO_MAX = 120.000) e la stima conta la finestra (≤ FONTE_LOTTO per lotto)
    if not os.environ.get('IMC_SCENARIO') or 'modulo' in os.environ['IMC_SCENARIO']:
        print('— modulo Crea quiz, sola Groq', flush=True)
        ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT'); ctx.add_init_script(RETE)
        pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
        pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
        pg.evaluate("async () => { await caricaStrumentiQuiz(); IA.impostaChiave('groq', 'gsk_' + 'x'.repeat(48)); CreaQuiz.nuovo(); }")
        pg.get_by_label('Argomento').fill('origine e natura del genio secondo Lombroso')
        pg.get_by_label('Testo o appunti da usare come fonte').fill(TESTO)
        pg.get_by_label('Quante domande').fill('12')
        stima = pg.locator('[data-stima-ai]').inner_text()
        ok('9 richieste' in stima and '44 mila token' in stima, 'stima sulla finestra per lotto, non su tutto il testo: «%s»' % stima)
        pg.get_by_role('button', name='Crea', exact=True).click()
        pg.wait_for_function("() => _rete.some(x => x.fase === 'genera') || /Riduci il testo/.test(document.body.innerText)", timeout=20000)
        r = pg.evaluate("() => ({ riduci: /Riduci il testo/.test(document.body.innerText), gen: _rete.filter(x => x.fase === 'genera').map(x => x.fonti) })")
        ok(not r['riduci'] and r['gen'] and max(r['gen']) <= 12000, 'il modulo accetta 117k con la sola Groq e il primo lotto legge una finestra (%s)' % r)
        pg.screenshot(path=os.path.join(RADICE, 'test', 'fonte-per-lotto.png'))
        ctx.close()
    # D1: un errore che non passa aspettando («supera il limite») va in pausa col motivo vero; prima finiva in «rimandato» ogni 65 s per sempre
    ctx = b.new_context(service_workers='block', locale='it-IT'); ctx.add_init_script(RETE)
    pg = ctx.new_page(); pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    d1 = pg.evaluate("""async () => { await caricaStrumentiQuiz(); IA.impostaChiave('groq', 'gsk_' + 'x'.repeat(48)); const acc = CodaQuiz.accountAttuale();
      const r = { id: 'qc-d1', type: 'qcreato', updatedAt: 0, titolo: 'd1', argomento: 'd1', materia: 'M', cosa: '', fonti: [], domande: [], creato: '', modelli: [], scartate: 0,
        ripresa: { argomento: 'd1', materia: 'M', cosa: '', extra: '', fonti: [], nMcq: 6, nFill: 0, testoIncollato: 'x' } };
      await Stato.salva(r); const l = await CodaQuiz.aggiungi(acc, { tipo: 'qcreato', id: r.id, versione: 'v1' }, { quantita: 6 });
      CreaQuiz.lotto = async () => { throw new Error('Il testo supera il limite per queste fonti (22000 caratteri). Riduci il testo o togli una fonte.'); };
      const e = await CodaQuizRunner.avanza(acc, undefined, { soloLavori: [l.id] }); const x = (await CodaQuiz.lista(acc)).find(y => y.id === l.id);
      return { esito: e.esito, stato: x.stato, errore: x.ultimoErrore || '' }; }""")
    ok(d1['stato'] == 'in_pausa' and 'supera il limite' in d1['errore'], 'D1: «supera il limite» mette il lavoro in pausa col motivo, niente ripresa automatica (%s)' % d1)
    ctx.close()
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
raise SystemExit(1 if err else 0)
