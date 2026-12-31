"""Il quiz di prova della fine del quiz a rami (N59, 27/12/2026), per finequiz_rami e finequiz_casi: domande inventate, risposte sempre le stesse."""
from comune import ruolo_url, chiudi_rete, attendi_async
QUIZ = """async ([n, modo, misto, sk]) => { const t = trovaScheda('C-3.1.1-1'); localStorage.setItem('imc-quiz-modo', modo); if (sk) t.s = { ...t.s, id: sk };
  const T = [['Quale delle seguenti è una trasformazione chimica?', 'La combustione del metano', 'La fusione del ghiaccio', 'Si formano sostanze nuove.'], ['Quanti atomi di ossigeno sono contenuti in 3 Ca(NO₃)₂?', '18', '9', 'Sei per ogni unità, tre unità.'], ['Quale grandezza resta costante in una trasformazione isoterma?', 'La temperatura', 'La pressione', 'Isoterma vuol dire a temperatura costante.']];
  const L = ['Sbarramento', 'Applicativo', 'Trabocchetto', 'Completamento'], d = Array.from({ length: n }, (_, i) => { const [q, a, b, e] = T[i % 3]; return { id: 'fq-' + i, sk: t.s.id, t: 'mcq', lv: L[i % 4], q: i < 3 ? q : q.replace('?', ' (' + i + ')?'), o: [a, b, 'Altro ' + i], e, bloom: 3 }; });
  if (misto) return void ComponiQuiz.apriMisto(d, {}, new Map(), { occh: 'Simulazione', titolo: 'Esame di prova', esame: true, minuti: misto === true ? 30 : misto, penalita: 0.25, formato: 'quiz', combinazione: { tipo: 'cumulativo', materie: [], n } });
  await QuizApp.apri(t.pk, t.m, t.micro, t.s, () => d, { occh: 'Creato in app', titolo: 'Reazioni chimiche', statiche: true, verifica: true }); }"""
# ciò che resta salvato: quanti record, e per ogni domanda esito, volte e intervallo
DATI = "() => { const n = {}; for (const t of ['statq', 'memoria', 'carta', 'progresso', 'quizesito', 'appunto']) n[t] = Stato.tutti(t).length; n.nota = Stato.tutti('statq').map(s => [s.id, s.esito, s.n, s.neuro?.iv]).sort(); return JSON.stringify(n); }"


def apri(b, base, ok, w=360, hh=780, acceso=True):
    c = b.new_context(bypass_csp=True, viewport={'width': w, 'height': hh}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(c, forza=True)
    if acceso: c.add_init_script("localStorage.setItem('imc-rami', '1')")
    g = c.new_page(); g.set_default_timeout(9000); g.chiesti = []; g.on('request', lambda r: g.chiesti.append(r.url.split('/')[-1].split('?')[0])); g.on('pageerror', lambda e: ok(False, 'nessun errore di pagina', str(e)))
    g.goto(ruolo_url(base + 'index.html', 'owner')); g.wait_for_selector('.tabbar')
    attendi_async(g, "async () => { const B = await Banca.carica(3); return Object.keys(B.schede).some(k => k[0] === 'C' && trovaScheda(k)); }", timeout=15000)
    g.evaluate("() => Stato.salva({ ...imp(), modoEsame: 'no' }, true)"); return g


def rispondi(g, sbaglia=(), cert=lambda i: 3):
    i = 0
    while g.locator('.qz-domanda').count():
        q = g.inner_text('.qz-domanda')
        if cert: g.click('[data-cert="%d"]' % cert(i))
        giusta = 'La combustione' if 'chimica' in q else '18' if 'atomi' in q else 'La temperatura'; testi = g.locator('.qz-opz [data-k]').all_inner_texts()
        # sbagliata: sempre la stessa, non la prima dell'ordine a caso
        g.locator('.qz-opz [data-k]').nth([j for j, t in enumerate(testi) if (giusta in t if i not in sbaglia else giusta not in t and 'Altro' not in t)][0]).click(); g.click('[data-az=avanti]'); i += 1
    return i


def fai(g, n=6, sbaglia=(0, 1), modo='neuro', misto=False, cert=lambda i: 3):
    g.evaluate(QUIZ, [n, modo, misto]); g.wait_for_selector('.qz-domanda'); rispondi(g, sbaglia, None if misto else cert); g.wait_for_selector('.qz-livelli', state='attached')


ramo = lambda g, k: g.locator('.rm-fq [data-v=%s]' % k)
rami = lambda g: [t.replace('\n', ' / ') for t in g.locator('.rm-fq .rm-apri').all_inner_texts()]
tit = lambda g: g.inner_text('.visore-titolo')
esi = lambda g: ' '.join(g.inner_text('.fq-esi').split())
via_avvisi = lambda g: g.evaluate("() => document.querySelectorAll('#avvisi > *').forEach(e => e.remove())")
