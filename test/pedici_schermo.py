"""N82 (31/12/2026): pedici e apici veri a schermo, nella lezione, nei quiz e nelle flashcard (07-pedici.ts). Fisica in italiano, chimica in inglese.
- A lezione: «V_A», «E_m», «V con pedice A», «x^2» si vedono con pedici e apici; il testo dei paragrafi (textContent) è uguale a quello salvato, il record non cambia.
- B voce: le righe mandate a tts.speak() vengono dal testo salvato («V con A», non «V_A» né «VA»); C a fine riga l'evidenziazione arriva all'ultima parola.
- D domande della verifica: domanda, opzioni e «Sbagliata: la risposta è…»; contano per la padronanza come prima (la frase di prova si cerca nel testo salvato).
- E «C'è un errore?»: a Wind arriva il testo salvato, con «V_A». - F lettore di schermo: il segno nascosto non si legge, la lettera in basso sì.
- G quiz: pedici nella domanda e nelle opzioni; un'evidenziazione salvata per posizione resta sulla stessa parola. - H flashcard e appunti: anche se il file delle
  formule arriva dopo; codice, indirizzi e «file_1.pdf» restano com'erano. - I 360 px, testo 1 e 1,25: niente esce, le righe restano alla loro interlinea (±1,5 px).
Le scritte una per una: test/pedici.mjs. Servizi simulati: window.claude (sample, tts). Chromium su dist-artefatto, rete chiusa."""
import re
import json, os, subprocess, time
from playwright.sync_api import sync_playwright
from comune import servi, MASCOTTE_SPENTA, chiudi_rete, provate

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto')); FOTO = os.environ.get('IMC_FOTO', ''); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

P1 = 'La tensione ai capi della pila è V_A − V_B = f − r·i, dove V_A è il potenziale del polo positivo [p. 1].'
P2 = 'Si può anche dire V con pedice A meno V con pedice B, e la potenza dissipata cresce con i^2 [p. 2].'
P3 = "L'energia E_m resta costante: il file dati_1.pdf non c'entra [p. 3]."
D1 = {'domande': [{'q': 'Quanto vale V_A − V_B ai capi della pila?', 'opts': ['f − r·i', 'E_m + V_B', 'i^2', 'zero'], 'giusta': 'f − r·i', 'spieg': 'La tensione V_A − V_B è f − r·i [p. 1].'}]}
CH = ['Sulfuric acid H_2SO_4 gives the ion SO_4^2- in water [p. 1].', 'The rate depends on K_m and v_max [p. 2].']
PAG = [P1, P2, P3]
SAMPLE = """window.__p = []; window.claude = { use: async c => c === 'tts' ? window.__tts : c !== 'sample' ? null : async (turni, o) => {
  const p = turni.map(t => typeof t.content === 'string' ? t.content : JSON.stringify(t.content)).join('\\n'); __p.push(p); let t;
  if (p.includes('domande di verifica')) t = JSON.stringify(%s); else if (/controll|prova/.test(p) && p.includes('non torna qui')) t = '{"esito":"giusto","prova":"","pagina":"p. 1","perche":"ok"}';
  else t = %s;
  return { text: t, modelTierApplied: o.modelTier, modelApplied: null }; } };""" % (json.dumps(provate(D1, P1)), json.dumps('\n\n'.join([P1, P2, P3])))
TTS = """(() => { const S = window.__s = { letture: [], ev: [], slot: [], suono: false, disegna: true, sb: 0 }; let L = null; const h = { line: [], pos: [], sound: [] };
  const fuori = (k, e) => h[k].forEach(f => f(e));
  const inizia = () => { const r = L.r[L.k]; fuori('line', { line: L.k, id: r.id }); fuori('pos', { ms: 0, line: L.k, id: r.id }); };
  window.__passo = () => { if (!L) return false; L.k++; if (L.k < L.r.length) inizia(); else { const x = L; L = null; x.ok({ playedMs: 1 }); } return true; };
  window.__pos = ms => L && fuori('pos', { ms, line: L.k, id: L.r[L.k].id });
  window.__accendi = () => { S.suono = true; fuori('sound', { drawn: true, on: true }); };
  const ferma = reason => { if (L) { const x = L; L = null; x.no({ code: 'stopped', reason }); } };
  window.__tts = { speak(r, o) { ferma('replaced'); S.letture.push({ r: r.map(l => ({ ...l })), rate: o && o.rate });
      if (S.disegna && !S.suono) return Promise.reject({ code: 'stopped', reason: 'viewer_stopped' });
      return new Promise((ok, no) => { const me = L = { r, k: 0, ok, no }; setTimeout(() => L === me && inizia(), 0); }); },
    add(r, o) { return this.speak(r, o); }, stop: async () => { S.ev.push('stop'); ferma('stopped'); },
    pause: async () => { S.ev.push('pause'); }, resume: async () => { S.ev.push('resume'); }, setRate: async r => { S.ev.push('rate:' + r); },
    onLine: f => (h.line.push(f), () => {}), onPosition: f => (h.pos.push(f), () => {}), active: () => !!L,
    onSound: f => { h.sound.push(f); setTimeout(() => f({ drawn: S.disegna, on: S.suono }), 0); return () => {}; },
    soundButton: async el => { S.slot.push(!!el); S.sb++; return S.disegna; }, onState: () => () => {} }; })()"""
LIBRO = """([id, nome, mat, s]) => Promise.all([Stato.salva({ id, type: 'libro', updatedAt: 0, nome, materia: mat, fonte: 'auto', mappa: null,
    pdf: [{ nome: id + '.pdf', id: 'locale-' + id, versione: 'v1', pagine: 3 }] }), TestoPdf.inCache('bib:locale-' + id, 'eol', s)])"""

APRI_M = """(id) => { const s = { id: 'fis-0', titolo: 'Pila', k: 1, n: 1 };
  void QuizApp.apri({ step: 1, materie: [{ m: 'F', nome: 'Fisica', sottostep: [] }] }, 'F', '1.1', s, () => [{ id: id, sk: 'fis-0', t: 'mcq', lv: 'Base',
    q: 'Quanto vale V_A meno V_B?', o: ['E_m', 'i^2', 'H_2SO_4', 'zero'], e: 'Vale V_A.' }], { occh: 'Prova', titolo: 'Pila', modo: 'studio' }); }"""

SCHEMA = "e => { const c = e.cloneNode(true); c.querySelectorAll('.segno,.solo-lettori').forEach(x => x.remove()); return c.innerHTML.replace(/<(?!\\/?su[bp]>)[^>]*>/g, ''); }"   # solo ciò che si vede
NUDO = "e => { const c = e.cloneNode(true); c.querySelectorAll('.linguetta').forEach(x => x.remove()); return c.textContent.replace(/\\s+/g, ' ').replace(/ ([.])/g, '$1').trim(); }"
senza = lambda t: t.replace(' [p. 1]', '').replace(' [p. 2]', '').replace(' [p. 3]', '')

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', device_scale_factor=2)
    chiudi_rete(ctx); ctx.add_init_script(SAMPLE); ctx.add_init_script(TTS); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")

    # H. flashcard e appunti prima che il file delle formule arrivi
    ok(pg.evaluate("() => typeof Pedici === 'undefined'"), 'H all’avvio il file delle formule non è caricato')
    r = pg.evaluate("""async () => { const t = 'Nel circuito V_A e H_2O, `V_A` e file_1.pdf, [qui](https://a.org/x_1)', d = document.createElement('div'); d.className = 'carta-faccia'; document.body.append(d); d.innerHTML = htmlCarta(t); const prima = d.querySelectorAll('sub').length;
      await caricaChunk('studio-verifica.js', () => typeof Pedici !== 'undefined'); await new Promise(f => setTimeout(f, 50)); const e = document.createElement('div'); e.innerHTML = htmlCarta(t);
      const z = [prima, d.querySelectorAll('sub').length, d.querySelector('code').textContent, d.querySelector('a').getAttribute('href'), d.textContent, e.textContent, e.querySelectorAll('sub').length]; d.remove(); return z; }""")
    ok(r[:4] == [0, 2, 'V_A', 'https://a.org/x_1'] and r[6] == 2, 'H carta già a schermo: i pedici arrivano da soli, codice e link restano (%s)' % r[:4])
    ok(r[4] == r[5] and 'file_1.pdf' in r[4] and 'V_A e H_2O' in r[4], 'H stesso testo nei due modi (%s)' % r[4])

    # A. lezione
    pg.evaluate(LIBRO, ['lz-fis', 'Fisica', 'Fisica', PAG]); pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')")
    pg.evaluate("() => { __s.suono = true; localStorage.setItem('imc-ascolta', '1'); Lezione.apri('lz-fis', [1, 2, 3], { titolo: 'Pila', concetti: ['tensione della pila'] }); }")
    pg.wait_for_selector('.lz-dom .lz-q', timeout=15000)
    ps = pg.locator('.lz-testo').first.locator('p'); vis = [ps.nth(i).evaluate(SCHEMA) for i in range(ps.count())]; nudi = [ps.nth(i).evaluate(NUDO) for i in range(ps.count())]
    ok('V<sub>A</sub> − V<sub>B</sub> = f − r·i' in vis[0], 'A «V_A − V_B» con i pedici (%s)' % vis[0][:70])
    ok('V<sub>A</sub> meno V<sub>B</sub>' in vis[1] and 'i<sup>2</sup>' in vis[1], 'A «V con pedice A» e «i^2» (%s)' % vis[1][:80])
    ok('E<sub>m</sub> resta' in vis[2] and 'dati_1.pdf' in vis[2], 'A «E_m» sì, «dati_1.pdf» no (%s)' % vis[2][:80])
    ok(nudi == [senza(P1), senza(P2), senza(P3)], 'A il testo nella pagina è quello salvato (%s)' % [x for x, y in zip(nudi, (P1, P2, P3)) if x != senza(y)])
    ok(pg.evaluate("() => Stato.tutti('lezione')[0].schermate[0].testo") == '\n\n'.join([P1, P2, P3]), 'A il record salvato non cambia')
    # B, C. voce
    pg.wait_for_function('() => __s.letture.length > 0'); righe = pg.evaluate("() => __s.letture[0].r.map(r => r.text)")
    ok(not any('_' in x or '^' in x for x in righe) and 'V A' in righe[1] and 'E m' in righe[3], 'B la voce legge dal testo salvato, coi pedici detti (%s)' % righe[1:4])
    pg.evaluate("() => __passo()"); pg.wait_for_function("() => document.querySelector('.lz-testo p.ora')?.textContent.startsWith('La tensione')"); pg.evaluate("() => __pos(1500)")
    hl = pg.evaluate("() => { __passo(); const h = CSS.highlights.get('lz-detto'); return h ? [...h].map(r => r.toString()).join('') : ''; }")
    ok(hl.startswith('La tensione') and 'polo positivo' in hl, 'C a fine riga l’evidenziazione arriva all’ultima parola (%r)' % hl[-32:])
    pg.evaluate("() => localStorage.setItem('imc-ascolta', '')")
    # D. domande
    q = pg.locator('.lz-q').first
    ok('V<sub>A</sub> − V<sub>B</sub>' in q.locator('.lz-qt').evaluate(SCHEMA), 'D la domanda ha i pedici')
    op = [q.locator('.qz-opz-b, button').nth(i).evaluate(SCHEMA) for i in range(4)]
    ok(any('E<sub>m</sub> + V<sub>B</sub>' in x for x in op) and any('i<sup>2</sup>' in x for x in op), 'D anche le opzioni (%s)' % op)
    i = next(k for k, x in enumerate(op) if 'E<sub>m</sub>' in x)
    # La proprieta che ci interessa senza N79 (richiesta di D, 1/1): la frase da cui nasce la domanda si ritrova tale e quale
    # nel testo salvato della schermata E nel testo a schermo, cioe i pedici non la spezzano ne la riscrivono. Con N79 si
    # aggiunge qui l'asserzione che la domanda conta per la padronanza:
    # ok(pg.evaluate("() => { const z = Stato.tutti('lezione')[0]; return DomandeLezione.conta(z, z.schermate[0].domande[0]); }"), 'D la domanda conta: la frase di prova si trova nel testo salvato')
    frase = D1['domande'][0]['prova']
    ok(pg.evaluate("f => Stato.tutti('lezione')[0].schermate[0].testo.includes(f)", frase), 'D la frase di prova sta nel testo salvato, intera')
    # textContent, non inner_text: il segno tolto resta nella pagina dentro <i class="segno">, perche voce, evidenziazioni salvate
    # per posizione e ricerche contino gli stessi caratteri del testo salvato. inner_text() salta il nascosto e la frase non torna.
    vivo = frase.split(' [')[0]   # il rimando «[p. 1]» a schermo diventa l'etichetta della pagina: non e compito dei pedici
    ok(vivo in pg.locator('.lz-testo').first.evaluate('el => el.textContent'), 'D e sta nella pagina con gli stessi caratteri, segni nascosti compresi')
    q.locator('.qz-opz-b, button').nth(i).click(); pg.wait_for_selector('.qz-verdetto.ko')
    ok('f − r·i' in pg.locator('.qz-verdetto.ko').first.inner_text() and pg.evaluate("() => Stato.tutti('lezione')[0].schermate[0].domande[0].scelta") == 'E_m + V_B', 'D si salva l’opzione com’era scritta')
    ok('V<sub>A</sub>' in pg.locator('.lz-q .qz-box .lz-testo').first.evaluate(SCHEMA), 'D anche la spiegazione della risposta')
    # F. albero di accessibilità
    ax = pg.locator('.lz-testo').first.locator('p').nth(0).aria_snapshot(), pg.locator('.lz-testo').first.locator('p').nth(1).aria_snapshot()
    ok('_' not in ax[0] and 'con pedice' in ax[1], 'F lettore di schermo: niente «_», «con pedice» si legge (%s)' % ' '.join(ax[1].split())[:120])
    # I. 360 px
    for scala in (1, 1.25):
        pg.evaluate("s => { document.documentElement.style.setProperty('--scala', s); }", str(scala))
        m = pg.evaluate("""s => [document.documentElement.scrollWidth, ...[...document.querySelectorAll('.lz-testo')][0].querySelectorAll('p')].map((p, i) => { if (!i) return p;
          const r = document.createRange(), w = document.createTreeWalker(p, 4), y = [], alta = parseFloat(getComputedStyle(p).lineHeight) * s;   // l'app ingrandisce con lo zoom
          for (let n; (n = w.nextNode());) if (!n.parentElement.closest('sub,sup,.linguetta,.segno,.solo-lettori')) { r.selectNodeContents(n); for (const c of r.getClientRects()) if (c.width > 3) y.push(c.top); }
          const u = y.sort((a, b) => a - b).reduce((a, v) => a.length && v - a[a.length - 1] < 6 ? a : [...a, v], []); return Math.max(...u.slice(1).map((v, k) => Math.abs(v - u[k] - alta))); })""", scala)
        ok(m[0] <= 360 and len(m) == 4 and max(m[1:]) <= 1.5, 'I 360 px, testo %s: niente esce, i pedici non allargano le righe (scarto in px per paragrafo: %s)' % (scala, [round(x, 1) for x in m[1:]]))
        if FOTO: pg.locator('.lz-testo').first.screenshot(path=os.path.join(FOTO, 'N82-dopo-%s.png' % scala))
    pg.evaluate("() => document.documentElement.style.setProperty('--scala', '1')")
    # E. «C'è un errore?»
    pg.evaluate("() => { __p.length = 0; }"); pg.locator('.lz-err').first.click(); pg.locator('.cor textarea').wait_for(); pg.locator('.cor textarea').fill('non torna qui'); pg.locator('.cor > .btn').click(); pg.wait_for_function('() => __p.length > 0')
    ok('V_A − V_B = f − r·i' in pg.evaluate("() => __p[0]"), 'E a Wind arriva il testo salvato')
    # A bis. chimica in inglese
    v = pg.evaluate("t => { const d = document.createElement('div'); t.forEach(x => { const p = document.createElement('p'); p.append(Pedici.nodi(x)); d.append(p); }); return [d.innerHTML, d.textContent]; }", CH)
    ok('H<i class="segno" aria-hidden="true">_</i><sub>2</sub>SO<i class="segno" aria-hidden="true">_</i><sub>4</sub>' in v[0] and '<sup>2-</sup>' in v[0] and '<sub>max</sub>' in v[0] and v[1] == ''.join(CH), 'A chimica in inglese: H₂SO₄, SO₄²⁻, v max; stesso testo')

    # G. quiz: evidenziazione salvata per posizione
    pg.evaluate("""async () => { document.querySelectorAll('.visore').forEach(x => x.remove()); 
      const s = { id: 'fis-1', titolo: 'Pila', k: 1, n: 1 }; await QuizApp.apri({ step: 1, materie: [{ m: 'F', nome: 'Fisica', sottostep: [] }] }, 'F', '1.1', s, () => [{ id: 'f82', sk: 'fis-1', t: 'mcq', lv: 'Base', q: 'Nel circuito V_A e V_B danno la corrente?', o: ['E_m', 'i^2', 'V_{max}', 'file_1.pdf'], e: 'Vale V_A.' }], { occh: 'Prova', titolo: 'Pila', modo: 'studio' }); }""")
    pg.wait_for_selector('.qz-domanda'); d = pg.locator('.qz-domanda')
    ok('V<sub>A</sub> e V<sub>B</sub>' in d.evaluate(SCHEMA) and d.evaluate('e => e.textContent').strip() == 'Nel circuito V_A e V_B danno la corrente?', 'G quiz: pedici nella domanda, stesso testo per chi conta le posizioni')
    op = pg.locator('.qz-opz-b').evaluate_all("els => els.map(e => e.innerHTML)"); ok(any('<sub>m</sub>' in x for x in op) and any('<sup>2</sup>' in x for x in op) and any('V<sub>max</sub>' in x for x in op) and any('file_1.pdf' in x for x in op), 'G quiz: anche le opzioni, «file_1.pdf» no')
    ev = pg.evaluate("""() => { const p = document.querySelector('.qz-domanda'), t = p.textContent, da = t.indexOf('corrente'), w = document.createTreeWalker(p, 4); let pos = 0; for (let n; (n = w.nextNode());) { if (da < pos + n.length) return n.data.slice(da - pos, da - pos + 8); pos += n.length; } }""")
    ok(ev == 'corrente', 'G la posizione salvata col testo di prima cade sulla stessa parola (%s)' % ev)
    # L. la copia. «hidden» è display:none e il browser non copia ciò che non disegna: «10^6» diventava «106», un numero
    # falso. Qui si seleziona davvero e si guarda che cosa finisce negli appunti. La selezione (getSelection) si legge su
    # tutti e due i motori; gli appunti veri, con Ctrl+C, solo dove il permesso esiste: su WebKit in CI può non esserci, e
    # allora la riga qui sotto lo dice invece di far passare la prova in silenzio.
    appunti = False
    try:
        ctx.grant_permissions(['clipboard-read', 'clipboard-write'], origin=base.rstrip('/'))
        appunti = pg.evaluate("() => !!(navigator.clipboard && navigator.clipboard.readText)")
    except Exception as e:
        print('  --  appunti del sistema non disponibili (%s): resta la selezione' % str(e).split('\n')[0][:60])
    print('  --  copia provata con %s' % ('la selezione e gli appunti del sistema' if appunti else 'la sola selezione'))
    def copiato(sel, k=0):
        pg.evaluate("""([s, k]) => { const e = document.querySelectorAll(s)[k], r = document.createRange();
          r.selectNodeContents(e); const g = getSelection(); g.removeAllRanges(); g.addRange(r); }""", [sel, k])
        v = [pg.evaluate("() => getSelection().toString()")]
        if appunti:
            pg.keyboard.press('Control+C')
            v.append(pg.evaluate("() => navigator.clipboard.readText()"))
        return v
    kopz = pg.evaluate("() => [...document.querySelectorAll('.qz-opz-b')].findIndex(e => /[_^]/.test(e.textContent))")
    ok(kopz >= 0, 'L fra le risposte del quiz ce n’è una con un segno da copiare (%s)' % kopz)
    for sel, k, nome in (('.qz-domanda', 0, 'la domanda del quiz'), ('.qz-opz-b', max(kopz, 0), 'la risposta del quiz')):
        t = pg.evaluate("([s, k]) => document.querySelectorAll(s)[k].textContent", [sel, k])
        # un pulsante manda a capo fra i suoi blocchi («A\nfile_1.pdf») dove textContent non lo fa: qui si guardano i
        # caratteri senza spazi, e nella stessa riga che i segni «_» e «^» ci siano tutti quanti.
        nudo = lambda x: re.sub(r'\s+', '', x)
        segni = lambda x: sorted(c for c in x if c in '_^')
        for c in copiato(sel, k):
            ok(nudo(c) == nudo(t) and segni(c) == segni(t), 'L copiando %s si prende il testo salvato, segni compresi (%r contro %r)'
               % (nome, c[:44], t[:44]))
    # il caso che rendeva falso un numero, in tutti i modi in cui l'app disegna una formula
    for x in ('10^6 particelle', 'V_A − V_B', 'H_2SO_4 e r^2', 'E_m = mc^2'):
        pg.evaluate("""x => { const d = document.createElement('p'); d.id = 'copiaprova';
          document.querySelector('.qz-domanda').after(d); d.append(Pedici.nodi(x)); }""", x)
        c = copiato('#copiaprova')
        pg.evaluate("() => document.getElementById('copiaprova').remove()")
        ok(all(y.strip() == x for y in c), 'L «%s» copiato torna uguale (%s)' % (x, ', '.join(repr(y) for y in c)))
    # M. il primo quiz dell'app, col file delle formule ancora da scaricare. Qui sta il difetto che cercava questa prova:
    # formule() chiede il file quando la domanda e gia disegnata, e Pedici.pagina() ripassa carte e appunti, non il quiz.
    # Percio la prima domanda restava «V_A» finche non si rispondeva, proprio mentre si deve rispondere. Si guarda due
    # volte, appena compare e quando il file è arrivato: la prima dice se nasce giusta, la seconda che il testo non cambia.
    # Contesto tutto suo, non una pagina in piu: serve l'app come la trova chi la apre la prima volta, senza i dati
    # che le prove di sopra hanno salvato (con quelli il quiz riprende la sessione di prima e non si vede nascere).
    ctx2 = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    chiudi_rete(ctx2); ctx2.add_init_script(SAMPLE); ctx2.add_init_script(TTS); ctx2.add_init_script(MASCOTTE_SPENTA)
    pg2 = ctx2.new_page(); pg2.on('pageerror', lambda e: perr.append('M: ' + str(e)))
    pg2.goto(base + 'index.html'); pg2.wait_for_selector('.tabbar')
    pg2.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    ok(pg2.evaluate("() => typeof Pedici === 'undefined'"), 'M prima del quiz il file delle formule non e caricato')
    pg2.evaluate(APRI_M, 'f82m')
    pg2.wait_for_selector('.qz-domanda')
    conta = lambda: pg2.evaluate("""() => { const d = document.querySelector('.qz-domanda'), o = [...document.querySelectorAll('.qz-opz-b')];
      const n = e => e ? e.querySelectorAll('sub,sup').length : -1; return [n(d), o.reduce((s, e) => s + n(e), 0), d ? d.textContent.trim() : '']; }""")
    subito = conta(); pg2.wait_for_function("() => typeof Pedici !== 'undefined'"); dopo = conta()
    ok(subito[0] >= 2, 'M la prima domanda nasce con i pedici, senza aspettare il file (%s nella domanda, testo %r)' % (subito[0], subito[2][:40]))
    ok(subito[1] >= 4, 'M anche le opzioni della prima domanda (%s segni in tutto)' % subito[1])
    ok(dopo[2] == subito[2], 'M il testo salvato resta quello, prima e dopo (%r)' % dopo[2][:40])
    pg2.close(); ctx2.close()
    # M2. lo stesso per i tipi che non hanno opzioni: lì le formule stanno solo nelle coppie o nella sequenza, non nella domanda.
    for tipo, campi, attesi in (('abbinamento', "coppieOk: [['V_A', 'potenziale in A'], ['i^2', 'corrente al quadrato'], ['H_2O', 'acqua']]", 3),
                                ('sequenza', "sequenzaOk: ['V_A', 'V_B', 'x^2']", 3)):
        ctx2 = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
        chiudi_rete(ctx2); ctx2.add_init_script(SAMPLE); ctx2.add_init_script(TTS); ctx2.add_init_script(MASCOTTE_SPENTA)
        pg2 = ctx2.new_page(); pg2.on('pageerror', lambda e: perr.append('M2: ' + str(e)))
        pg2.goto(base + 'index.html'); pg2.wait_for_selector('.tabbar')
        pg2.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
        pg2.evaluate(APRI_M.replace("t: 'mcq'", "t: '" + tipo + "'").replace("q: 'Quanto vale V_A meno V_B?', o: ['E_m', 'i^2', 'H_2SO_4', 'zero'], e: 'Vale V_A.'", "q: 'Metti insieme', e: 'Fatto.', " + campi), 'f82' + tipo[:3])
        pg2.wait_for_selector('.qz-domanda')
        n = pg2.evaluate("() => document.querySelectorAll('.qz-abb sub, .qz-abb sup, .qz-opz-b sub, .qz-opz-b sup').length")
        ok(n == attesi, 'M2 %s: la prima domanda nasce con i pedici (%s su %s)' % (tipo, n, attesi))
        pg2.close(); ctx2.close()

    # N. il rovescio della medaglia di M: caricaChunk non abbandona la richiesta (N60), quindi aspettare il pezzo senza un
    # limite di tempo avrebbe tenuto CHIUSO il quiz con la rete che accetta e non risponde. Qui il pezzo non arriva mai: il
    # quiz deve aprirsi lo stesso, entro pochi secondi, col testo grezzo. Senza il Promise.race restava chiuso per sempre.
    ctx3 = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    chiudi_rete(ctx3); ctx3.add_init_script(SAMPLE); ctx3.add_init_script(TTS); ctx3.add_init_script(MASCOTTE_SPENTA)
    ctx3.add_init_script("window.addEventListener('DOMContentLoaded', () => { const v = window.caricaChunk;"
                         " window.caricaChunk = (f, p) => f === 'studio-verifica.js' ? new Promise(() => {}) : v(f, p); })")
    pg3 = ctx3.new_page(); pg3.on('pageerror', lambda e: perr.append('N: ' + str(e)))
    pg3.goto(base + 'index.html'); pg3.wait_for_selector('.tabbar')
    t0 = time.time(); pg3.evaluate(APRI_M, 'f82n')
    try:
        pg3.wait_for_selector('.qz-domanda', timeout=9000); dt = time.time() - t0
        ok(dt < 6, 'N col pezzo che non arriva il quiz si apre lo stesso, in %.1f s' % dt)
        ok(pg3.evaluate("() => typeof Pedici === 'undefined'") and pg3.locator('.qz-domanda').text_content().strip() == 'Quanto vale V_A meno V_B?',
           'N e mostra il testo grezzo, come prima di N82: niente formule, ma si puo rispondere')
    except Exception:
        ok(False, 'N col pezzo che non arriva il quiz NON si apre: 9 s e niente')
    pg3.close(); ctx3.close()

    if FOTO: pg.wait_for_function("() => !document.getAnimations().some(a => a.playState === 'running' && a.effect.getTiming().iterations !== Infinity)"); pg.screenshot(path=os.path.join(FOTO, 'N82-quiz.png'))
    ok(not perr, 'nessun errore di pagina (%s)' % perr[:2]); b.close()
srv.shutdown(); print(('%d FALLITI' % len(err)) if err else 'TUTTO OK pedici_schermo'); raise SystemExit(1 if err else 0)
