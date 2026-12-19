"""16/12 notte (richiesta dell'utente, scheda docs/scouting/2026-12-16-genera-giornata.md): «Prepara la giornata».
Un pulsante nel piano AI in Studio apre una schermata sola, come Gizmo: giornate del calendario con casella a tre stati,
argomenti singoli sotto, «Cosa preparo» (quiz, flashcard, quantità) e una barra con il riepilogo e «Genera».
Si può scegliere una giornata intera e metà di un'altra. «Genera» apre il caricatore a passi (anello, fasi con «Flashcard»)
senza il blocco tecnico che stava sotto (scelta di piano e libro, unità, quantità, «Genera nella coda», «Avanzate»).
A fine corsa il quiz di ogni argomento è pronto e le domande pronte che stanno in piedi da sole diventano flashcard
(0 token), un mazzo per argomento sotto il mazzo del piano. Tocco prolungato: Oggi, Domani, Tutto il piano.
Universalità: la regola «la domanda ha bisogno delle opzioni» si prova su fisiologia (IT) ed economia (EN).
Servizi simulati: IA.chiedi → mockCervello (scrittura, revisore cieco) con 150 ms di latenza; Drive.scaricaBlob e
CodaQuizRunner.creaPianoDaFileConId (il PDF non si legge: i lavori nascono da un testo, uno per argomento, 2 domande);
rete esterna bloccata."""
import os
from playwright.sync_api import sync_playwright
from comune import servi
from mock_cervello import MOCK_CERVELLO

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

INDICE = '\\n'.join('%d.%d Argomento %d.%d ..... %d' % (c, s, c, s, 1 + ((c - 1) * 4 + s - 1) * 10) for c in (1, 2, 3) for s in (1, 2, 3, 4))
CREA = """async () => {
  await caricaChunk('piano-mappa.js', () => typeof MappaPiano !== 'undefined'); await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
  await caricaStrumentiQuiz(); await CodaQuiz.svuotaTutto(); localStorage.removeItem('_mockCervello');
  const g = ymd(piuGiorni(oggi(), 40)), fin = [1,2,3,4,5,6,0].map(g => ({ giornoSettimana: g, oraInizio: '15:00', oraFine: '19:00' }));
  const v = { materiaCodice: 'B', archetipo: 'scienze_sperimentali', sorgentiDriveIds: ['pdf-bio'], dataTarget: g, livelloPartenza: 'da_zero', livelloObiettivo: 4, finestreSettimanali: fin, maxOreGiorno: 3 };
  const r = await Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: false, testoIndice: '%s', materia: 'Biologia', titolo: 'Piano esame' }));
  if (!r.piano) return { errore: JSON.stringify(r.fatt || r).slice(0, 300) };
  PianiAI.salvaPiano(r.piano);
  IA.impostaChiave('groq', 'gsk_' + 'x'.repeat(48));
  const buono = mockCervello({ modello: 'mock-ok' });
  // metà delle domande è diretta («Che cosa…?»): quelle diventano flashcard; «Quale affermazione… è corretta» ha bisogno delle opzioni
  IA.chiedi = async (m, fase, o) => { await new Promise(z => setTimeout(z, 150)); const x = await buono(m, { ...(o || {}), fase });
    (x.j && x.j.domande || []).forEach((d, i) => { if (i %% 2 === 0) d.q = 'Che cosa sposta il trasporto attivo nel caso ' + (d.q.match(/tok\\d+/) || ['x'])[0] + '?'; }); return x; };
  const T = s => 'Argomento ' + s + '. La membrana cellulare contiene un doppio strato di fosfolipidi con proteine di trasporto selettivo.\\n\\nIl trasporto attivo usa ATP per spostare ioni contro gradiente.';
  window.__spec = null; window.__ids = [];
  Drive.scaricaBlob = async () => new Blob(['%%PDF-1.4']);
  CodaQuizRunner.creaPianoDaFileConId = async (acc, voci, spec, piano) => { window.__spec = spec; const out = [];
    for (const q of piano.perMicrostep) { window.__ids.push(q.id); out.push(await CodaQuizRunner.creaDaTesto(acc, T(q.id), { ...spec, quantita: 2, microstep: q.id, argomento: q.argomento || q.id, maxPerBatch: 2 })); }
    return out; };
  return { id: r.piano.id, unita: r.piano.unita.length };
}""" % INDICE
APRI = "(id) => { document.querySelectorAll('.aiuto, .visore, .foglio-sfondo').forEach(x => x.remove()); UI.studioVista = 'piano'; UI.studioPiano = id; vai('studio'); }"
SEL = """() => { const f = document.querySelector('[data-giornata]'); if (!f) return null;
  return [...f.querySelectorAll('[data-giorno]')].map(g => { const c = g.querySelector('input[data-tutto]');
    return { d: g.dataset.giorno, tutto: c.checked, misto: c.indeterminate, figli: [...g.querySelectorAll('input[data-uid]')].map(x => [x.dataset.uid, x.checked]) }; }); }"""
HUD = """() => { const s = document.querySelector('[data-avanzamento]'); if (!s || s.hidden) return null;
  const f = [...s.querySelectorAll('.fasi li')];
  return { anello: (s.querySelector('svg.anello') || { getAttribute: () => '' }).getAttribute('aria-label'), msg: s.querySelector('.msg').textContent,
    fasi: f.map(x => x.textContent), stati: f.map(x => x.className), ora: (f.find(x => x.getAttribute('aria-current')) || {}).textContent || '',
    bottoni: [...s.querySelectorAll('button')].map(b => b.textContent), unita: [...s.querySelectorAll('.unita li .t')].map(x => x.textContent), fatto: s.classList.contains('fatto') }; }"""
FUORI = "() => document.documentElement.scrollWidth > innerWidth + 1"
# universalità: domande pronte di due materie e due lingue; true = diventa flashcard
CASI = [
    ('mcq', 'Quale ione entra nella cellula durante la fase di depolarizzazione del potenziale d’azione?', ['Il sodio', 'Il potassio', 'Il cloro'], True),
    ('mcq', 'Quale delle seguenti affermazioni sulla pompa sodio-potassio è corretta?', ['Scambia 3 Na+ con 2 K+', 'È passiva', 'Usa GTP'], False),
    ('mcq', 'Tutte le seguenti sono funzioni del rene tranne una: quale?', ['La sintesi di insulina', 'La filtrazione', 'La secrezione di renina'], False),
    ('mcq', 'Quale affermazione sul surfattante risulta corretta nel brano?', ['Riduce la tensione superficiale', 'La aumenta', 'Non cambia nulla'], False),
    ('mcq', 'What happens to the equilibrium price when demand rises and supply is fixed?', ['It rises', 'It falls', 'It stays the same'], True),
    ('mcq', 'Which of the following is a determinant of supply?', ['Input prices', 'Consumer tastes', 'The price of a substitute good'], False),
    ('mcq', 'All of the following shift the demand curve EXCEPT:', ['A change in the good’s own price', 'Income', 'Tastes'], False),
    ('mcq', 'Which statement about price elasticity is correct?', ['It is unit-free', 'It is in euros', 'It is always 1'], False),
    ('mcq', 'What does a price ceiling below the equilibrium price create?', ['None of the above', 'A surplus', 'Higher prices'], False),
    ('fill', 'Completa: «Il trasporto attivo usa …… per spostare ioni contro gradiente»', None, True),
    ('fill', 'Complete: «A tax on buyers shifts the …… curve downward»', None, True),
]
DAPRONTE = """(casi) => { const d = casi.map(([t, q, o], i) => t === 'mcq' ? { id: 'u' + i, sk: 'x', t: 'mcq', lv: '', q, o, e: 'Spiegazione breve dal libro.' }
    : { id: 'u' + i, sk: 'x', t: 'fill', lv: '', q, a: [i === 9 ? 'ATP' : 'demand'], show: i === 9 ? 'ATP' : 'demand', e: 'Dal libro.' });
  const c = FineQuiz.daPronte(d); return { ids: c.map(x => x.qid), prima: c[0] }; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.add_init_script(MOCK_CERVELLO)
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_function("() => (typeof Stato !== 'undefined' && !!document.querySelector('.tabbar'))")
    r = pg.evaluate(CREA)
    ok('id' in r and r['unita'] == 12, 'piano AI di prova con 12 argomenti (%s)' % r)
    pid = r['id']
    pg.evaluate(APRI, pid); pg.wait_for_selector('.piano-testa', timeout=20000)

    # --- ingresso: pulsante nel piano, accanto a «Prepara i quiz dell'esame» ---
    gio = pg.get_by_role('button', name='Prepara la giornata')
    ok(gio.count() == 1 and gio.is_visible(), '«Prepara la giornata» in vista nel piano AI di Studio')
    ok(pg.get_by_role('button', name='Prepara i quiz dell’esame').count() == 0, 'G-1: un solo pulsante principale (i quiz di tutto il piano sono in «Tutto il piano»)')
    ok(not pg.evaluate(FUORI), 'piano a 360 px senza scorrimento laterale')
    ok(gio.evaluate("b => b.scrollWidth <= b.clientWidth + 1 && getComputedStyle(b).whiteSpace !== 'normal' || b.getClientRects().length === 1 && b.getBoundingClientRect().height < 56"), 'il pulsante sta su una riga')
    if os.environ.get('FOTO0'): gio.scroll_into_view_if_needed(); pg.wait_for_function("() => document.getAnimations().every(a => a.playState !== 'running')"); pg.screenshot(path=os.environ['FOTO0'])
    # tocco prolungato (tasto destro = stesso menu di lungo())
    gio.click(button='right'); pg.wait_for_selector('.lungo-menu .lungo-t', timeout=5000)
    voci = pg.evaluate("() => [...document.querySelectorAll('.lungo-menu .lungo-t')].map(b => b.textContent.trim())")
    ok(any(v.startswith('Oggi') for v in voci) and any(v.startswith('Domani') for v in voci) and any('Tutto il piano' in v for v in voci) and len(voci) <= 6, 'tieni premuto: Oggi, Domani, Tutto il piano (%s)' % voci)
    pg.keyboard.press('Escape'); pg.wait_for_selector('.lungo-sfondo', state='detached', timeout=5000)
    pg.evaluate("document.querySelectorAll('.lungo-sfondo, .aiuto').forEach(x => x.remove())")
    pg.wait_for_function("() => performance.now() - lungoAppena > 650")   # lungo() ignora il clic che segue di poco il menu (08-lungo.ts)

    # --- schermata unica: giornate a tre stati, argomenti, riepilogo, Genera ---
    gio.click(); pg.wait_for_function("() => !!(document.querySelector('[data-giornata-piede] .gg-riep') || {}).textContent", timeout=20000)
    pg.wait_for_function("() => document.getAnimations().every(a => a.playState !== 'running')")   # il foglio sale (animazione «su»)
    s = pg.evaluate(SEL)
    ok(s and len(s) >= 3, 'almeno 3 giornate (%d)' % (len(s) if s else 0))
    ok(s and s[0]['tutto'] and all(c for _, c in s[0]['figli']) and not any(c for g in s[1:] for _, c in g['figli']), 'preselezione: la prima giornata da preparare, intera')
    ok(pg.locator('.foglio [data-unita-piano], .foglio [data-avanzate]').count() == 0 and pg.get_by_role('button', name='Genera nella coda').count() == 0, 'niente blocco tecnico della coda')
    ok(not pg.evaluate(FUORI), 'schermata a 360 px senza scorrimento laterale')
    piede = pg.locator('[data-giornata-piede]')
    ok(piede.count() == 1 and 'argoment' in piede.text_content() and piede.locator('button', has_text='Genera').count() == 1, 'barra in fondo con riepilogo e «Genera» (%s)' % (piede.text_content() if piede.count() else ''))
    ok(piede.evaluate("e => { const r = e.getBoundingClientRect(); return r.bottom <= innerHeight + 1 && r.top < innerHeight; }"), 'la barra è in vista senza scorrere')
    n1 = len(s[0]['figli'])
    # metà della seconda giornata: un argomento → casella della giornata «mista»
    g2 = pg.locator('[data-giorno="%s"]' % s[1]['d'])
    if g2.locator('[data-apri]').get_attribute('aria-expanded') != 'true': g2.locator('[data-apri]').click()
    g2.locator('input[data-uid]').first.check()   # sinc() gira nel «change»: il conteggio è subito aggiornato
    s = pg.evaluate(SEL)
    ok(s[1]['misto'] and not s[1]['tutto'] and len(s[1]['figli']) >= 2, 'seconda giornata a metà: casella mista (%s)' % s[1])
    ok(('%d argoment' % (n1 + 1)) in piede.text_content(), 'riepilogo: %d argomenti (%s)' % (n1 + 1, piede.text_content()))
    # tocco sulla mista = tutta la giornata; di nuovo = nessuno; poi di nuovo un solo argomento
    g2.locator('input[data-tutto]').click(); s = pg.evaluate(SEL)
    ok(s[1]['tutto'] and all(c for _, c in s[1]['figli']), 'tocco sulla casella mista: tutta la giornata')
    g2.locator('input[data-tutto]').click(); s = pg.evaluate(SEL)
    ok(not s[1]['tutto'] and not s[1]['misto'] and not any(c for _, c in s[1]['figli']), 'di nuovo: nessun argomento della giornata')
    g2.locator('input[data-uid]').first.check(); s = pg.evaluate(SEL)
    scelti = [u for g in s for u, c in g['figli'] if c]
    ok(len(scelti) == n1 + 1, 'scelta finale: una giornata e metà di un’altra (%d argomenti)' % len(scelti))
    fl = pg.locator('[data-giornata] input[data-carte]')
    ok(fl.count() == 1 and fl.is_checked(), '«Flashcard» acceso di base')
    if os.environ.get('FOTO'): pg.wait_for_function("() => document.getAnimations().every(a => a.playState !== 'running')"); pg.screenshot(path=os.environ['FOTO'])

    # --- Genera: solo il caricatore a passi ---
    piede.locator('button', has_text='Genera').click()
    pg.wait_for_selector('[data-avanzamento]:not([hidden]) .fasi li', timeout=30000)
    h0 = pg.evaluate(HUD)
    ok(h0 and h0['fasi'] == ['Leggo il libro', 'Scrivo', 'Controllo', 'Flashcard', 'Pronti'], 'fasi del caricatore con «Flashcard» (%s)' % (h0 and h0['fasi']))
    ok(pg.locator('.foglio [data-unita-piano]:visible, .foglio [data-avanzate], .foglio .cq-senza').count() == 0 and pg.get_by_role('button', name='Genera nella coda').count() == 0, 'sotto il caricatore niente blocco tecnico')
    ok(pg.locator('.foglio-testa').filter(has_text='Prepara la giornata').count() == 1, 'titolo «Prepara la giornata»')
    ok(not pg.evaluate(FUORI), 'caricatore a 360 px senza scorrimento laterale')
    # le fasi accese durante la corsa, registrate nella pagina a ogni cambio dell'HUD (niente attese a tempo)
    pg.evaluate("""() => { window.__fasi = new Set(); const s = document.querySelector('[data-avanzamento]');
      const leggi = () => { const o = s.querySelector('.fasi [aria-current]'); if (o) window.__fasi.add(o.textContent); };
      leggi(); new MutationObserver(leggi).observe(s, { childList: true, subtree: true }); }""")
    pg.wait_for_function("() => document.querySelector('[data-avanzamento]').classList.contains('fatto')", timeout=120000)
    h, visti = pg.evaluate(HUD), set(pg.evaluate("() => [...window.__fasi]"))
    spec, ids = pg.evaluate("() => [window.__spec, window.__ids]")
    ok(spec and spec.get('carte') is True and spec.get('pianoId') == pid, 'la coda riceve «flashcard» e il piano (%s)' % (spec and {k: spec.get(k) for k in ('carte', 'pianoId')}))
    ok(sorted(ids) == sorted(scelti), 'la coda genera esattamente gli argomenti scelti (%d)' % len(ids))
    ok('Scrivo' in visti and 'Controllo' in visti, 'durante la corsa si accendono Scrivo e Controllo (%s)' % sorted(visti))
    ok(h and h['fatto'] and h['stati'][-1] == 'ora' and len(h['unita']) == min(5, len(scelti)), 'fine: fase Pronti, argomenti scelti nell’elenco (%s)' % h)
    ok(h and 'flashcard' in h['msg'] and ('%d argoment' % len(scelti)) in h['msg'], 'messaggio finale con domande e flashcard (%s)' % (h and h['msg']))
    m = pg.evaluate("""(pid) => { const ms = Carte.mazzi().filter(m => m.id.startsWith('mz-pg-') && !m.deleted), cs = Carte.carte().filter(c => !c.deleted);
      const figli = ms.filter(m => m.padre), padre = ms.find(m => !m.padre);
      return { padre: padre && padre.nome, figli: figli.length, carte: figli.map(m => cs.filter(c => c.mazzo === m.id).length), fronti: cs.filter(c => figli.some(m => m.id === c.mazzo)).map(c => c.f) }; }""", pid)
    ok(m['padre'] == 'Piano esame' and m['figli'] == len(scelti), 'un mazzo per argomento sotto il mazzo del piano (%s)' % {k: m[k] for k in ('padre', 'figli')})
    ok(m['carte'] and all(n >= 1 for n in m['carte']), 'ogni mazzo ha le sue flashcard (%s)' % m['carte'])
    ok(m['fronti'] and all(f.startswith('Che cosa') for f in m['fronti']), 'solo le domande che stanno in piedi da sole diventano carte')
    if os.environ.get('FOTO2'): pg.wait_for_function("() => document.getAnimations().every(a => a.playState !== 'running')"); pg.screenshot(path=os.environ['FOTO2'])
    # rigenerare non duplica: le carte restano quelle
    n0 = len(m['fronti'])
    pg.evaluate("""async () => { const acc = CodaQuiz.accountAttuale(); for (const l of await CodaQuiz.lista(acc)) if (l.specifica.carte) await CodaQuizQualita.innestaUnita(l); }""")
    ok(pg.evaluate("() => Carte.carte().filter(c => !c.deleted && Carte.mazzi().some(m => m.id === c.mazzo && m.id.startsWith('mz-pg-'))).length") == n0, 'innesto ripetuto: nessuna carta doppia')

    # --- G-5 (16/12): Fine quiz non duplica nel mazzo degli errori la carta che c'è già nel mazzo del piano (l'illusione comparativa sì) ---
    g5 = pg.evaluate("""(f) => { const e = FineQuizUI.esiste('qc-prova'); return [e(f), e('Una domanda che non ha nessuna carta?'), e(f, { tipo: 'illusione' }), e(f, { tipo: 'errore' })]; }""", m['fronti'][0])
    ok(g5 == [True, False, False, True], 'G-5: errore su una domanda con la carta nel piano = già tra le carte; illusione = carta comparativa nuova (%s)' % g5)

    # --- G-4 (16/12, scelta dell'utente): «🃏 Dip» del piano apre le flashcard degli argomenti di quel giorno ---
    g4 = pg.evaluate("""(pid) => { const p = Studio.pkPiani().find(x => x.id === pid), u = new Set(Carte.mazzi().filter(m => m.padre && m.id.startsWith('mz-pg-')).map(m => m.id));
      const g = p.giorni.find(g => g.voci.some(v => v.uid && u.has(mazzoPiano(pid, v.uid)))); if (!g) return null;
      const k = g.voci[0].k.split('~').slice(0, 2).join('~') + '~DIP~' + g.data.replace(/-/g, '');
      g.voci.push({ k, t: '🃏 Dip post-prandiale: flashcard a bassa frizione + cue Cornell', speciale: true, isOffloading: true }); PianiAI.salvaPiano(p);
      const n = [...new Set(g.voci.filter(v => v.uid).map(v => mazzoPiano(pid, v.uid)))].reduce((t, id) => t + Carte.carteDi(id).filter(c => !c.deleted).length, 0);
      return { k, n }; }""", pid)
    ok(g4 and g4['n'] >= 1, 'G-4: giorno del piano con argomenti che hanno flashcard e una voce «Dip» (%s)' % g4)
    pg.evaluate(APRI, pid); pg.wait_for_selector('.piano-testa', timeout=20000)
    dip = pg.locator('.voce-corpo', has_text='Dip post-prandiale').first
    dip.scroll_into_view_if_needed(); dip.click()
    pg.wait_for_selector('.visore', timeout=10000)
    if os.environ.get('FOTO3'): pg.wait_for_function("() => document.getAnimations().every(a => a.playState !== 'running')"); pg.screenshot(path=os.environ['FOTO3'])
    tv = pg.evaluate("() => document.querySelector('.visore').innerText")
    ok('Argomenti del giorno' in tv, 'G-4: il tocco su «Dip» apre le flashcard degli argomenti del giorno (%r)' % tv[:80])
    pg.keyboard.press('Escape'); pg.wait_for_selector('.visore', state='detached', timeout=5000)

    # --- G-3 (16/12, scelta dell'utente): Crea › Quiz › il piano passa per «Prepara la giornata» ---
    pg.evaluate("async () => { await caricaChunk('crea.js', () => typeof Crea !== 'undefined'); Crea.apri('quiz'); }")
    vp = pg.locator('.foglio .voce-lista', has_text='Piano esame').first
    ok('Scegli giornate o argomenti' in vp.inner_text(), 'G-3: in Crea › Quiz il piano dice che si scelgono giornate o argomenti (%r)' % vp.inner_text())
    vp.click(); pg.wait_for_selector('[data-giornata]', timeout=10000)
    ok(pg.locator('.cq-hud, [data-avanzamento]').count() == 0, 'G-3: si apre la scelta di giornate e argomenti, non la coda')
    pg.keyboard.press('Escape'); pg.wait_for_selector('[data-giornata]', state='detached', timeout=5000)

    # --- universalità della regola sulle carte (IT fisiologia, EN economia) ---
    u = pg.evaluate(DAPRONTE, [list(c) for c in CASI])
    attesi = ['u%d' % i for i, c in enumerate(CASI) if c[3]]
    ok(u['ids'] == attesi, 'carte solo dalle domande che stanno in piedi senza opzioni, IT ed EN (%s)' % u['ids'])
    ok(u['prima'] and u['prima']['f'] == CASI[0][1] and u['prima']['r'].startswith('Il sodio') and 'Spiegazione' in u['prima']['r'], 'carta: domanda → risposta giusta e spiegazione breve')

    # --- tutorial ---
    t = pg.evaluate("async () => { await caricaChunk('aiuti.js', () => typeof Aiuti !== 'undefined'); return (Aiuti.ELENCO || []).find(x => x.id === 'giornata') || null; }")
    ok(t and 'Tieni premuto' in t['testo'] and t['sel'] == '[aria-label="Prepara la giornata"]', 'tutorial «giornata» con «Tieni premuto» (%s)' % (t and t['testo']))
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
