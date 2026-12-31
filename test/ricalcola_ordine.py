"""Voce 4c (20/12/2026, decisioni dell'utente via B): «↻ Ricalcola…» con la tendina «Ordine» su un piano già esistente.
Il menu ⋯ del piano ha una voce sola «↻ Ricalcola…» (prima «⚙ Ore e livello» e «↻ Ricalcola da oggi»), che apre il foglio con
l'«Ordine» in cima. Piano vecchio (creato senza AI: niente logica, niente etichette) → predefinita «Per argomento», sotto la stima
dei token → Ricalcola: una sola annotazione (etichette salvate), logica salvata, argomenti distinti per giorno (mediana) in calo;
secondo Ricalcola: 0 chiamate. Senza AI: solo «Ordine del corso», le altre spente col perché. 360 px, tutorial «ricalcola».
Due build: dist/ (PWA, IA.testo finto) e dist-artefatto/ (window.claude finto, come test/lezione_schermate.py).
Libro di prova a 6 capitoli × 4 argomenti che tornano in ogni capitolo (caso comune nei manuali), come test/piano_logiche.mjs."""
import os, subprocess
from playwright.sync_api import sync_playwright
from comune import conferma_ricalcolo, ricalcolo_pronto, servi, chiudi_rete, attesa, MASCOTTE_SPENTA, FERMO

RAD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
FOTO = os.path.join(RAD, 'test', 'artifacts'); os.makedirs(FOTO, exist_ok=True)
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

ARG, CAP = ['Membrana', 'Metabolismo', 'Genetica', 'Divisione'], ['Cellula', 'Energia', 'Ereditarietà', 'Regolazione', 'Tessuti', 'Evoluzione']
righe, pag = [], 1
for i, c in enumerate(CAP):
    righe.append('%d %s %d' % (i + 1, c, pag))
    for j, a in enumerate(ARG): righe.append('%d.%d %s: %s, parte %d %d' % (i + 1, j + 1, a, c.lower(), j + 1, pag)); pag += 3
INDICE = '\\n'.join(righe)

# risposta nel formato del prompt dell'annotazione: legenda «A1=nome», righe UID|densità|applicazioni|priorità|argomento|prerequisiti|concetti, FINE
ANNOTA = r"""window.__chiamate = 0; window.__annota = testo => { window.__chiamate++;
  const r = [...testo.matchAll(/^(U\d+) \| [^|]* \| (.+)$/gm)], nomi = [...new Set(r.map(x => x[2].split(':')[0].trim()))], ult = {};
  const out = nomi.map((n, i) => 'A' + (i + 1) + '=' + n);
  for (const x of r) { const a = x[2].split(':')[0].trim(); out.push(x[1] + '|3|0|0|A' + (nomi.indexOf(a) + 1) + '|' + (ult[a] || '-') + '|' + a.toLowerCase() + ' base'); ult[a] = x[1]; }
  return out.join('\n') + '\nFINE'; };"""
CLAUDE = ANNOTA + r"""
window.claude = { use: async c => c !== 'sample' ? null : async (turni, o) => ({ text: window.__annota(turni.map(t => typeof t.content === 'string' ? t.content : JSON.stringify(t.content)).join('\n')),
  modelTierApplied: o.modelTier, modelApplied: null }) };"""
PWA = "() => { Dominio.senzaAI = () => false; IA.testo = async (m) => ({ testo: window.__annota(m.map(x => x.content).join('\\n')) }); }"

CREA = """async () => {
  await caricaChunk('piano-mappa.js', () => typeof MappaPiano !== 'undefined'); await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
  Studio.pkPiani().forEach(p => Studio.nascondiPiano(p.id, true));
  const g = ymd(piuGiorni(oggi(), 70)), fin = [1,2,3,4,5,6].map(g => ({ giornoSettimana: g, oraInizio: '15:00', oraFine: '19:00' }));
  const v = { materiaCodice: 'BIO', archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: g, livelloPartenza: 'da_zero', livelloObiettivo: 4, finestreSettimanali: fin, maxOreGiorno: 3 };
  const r = await Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: false, testoIndice: '%s', materia: 'Biologia', titolo: 'Piano vecchio' }));
  if (!r.piano) return { errore: JSON.stringify(r.fatt || r).slice(0, 300) };
  PianiAI.salvaPiano(r.piano); return { id: r.piano.id, unita: r.piano.unita.length, logica: r.piano.vincoliAI.logica || null, arg: r.piano.unita.filter(u => u.arg).length };
}""" % INDICE
APRI = "(id) => { document.querySelectorAll('.aiuto, .visore, .foglio-sfondo').forEach(x => x.remove()); UI.studioVista = 'piano'; UI.studioPiano = id; vai('studio'); }"
PIANO = "id => Studio.pkPiani().find(p => p.id === id)"
# argomenti distinti per giorno (mediana) sulle voci di studio L1–L4, con le etichette salvate dopo il primo Ricalcola
DISTINTI = """([id, prima]) => { const p = Studio.pkPiani().find(x => x.id === id), arg = new Map(p.unita.map(u => [u.uid, u.arg]));
  const giorni = (prima || p.giorni).map(g => new Set(g.voci.filter(v => v.uid && v.livelloCognitivo && !v.isRipassoFSRS).map(v => arg.get(v.uid))).size).filter(n => n);
  giorni.sort((a, b) => a - b); return giorni[(giorni.length - 1) >> 1]; }"""

VISIBILI = "() => [...document.querySelectorAll('.foglio label.riga')].filter(x => x.checkVisibility()).map(x => x.querySelector('.riga-eti').textContent)"
chiuse = []
def apri_ricalcola(pg, pid):
    pg.evaluate(APRI, pid); pg.wait_for_selector('[aria-label="Altre azioni del piano"]')
    pg.get_by_role('button', name='Altre azioni del piano').first.click(position={'x': 6, 'y': 10}); pg.wait_for_selector('.tendina-menu')
    voci = pg.locator('.tendina-menu button').all_inner_texts()
    pg.locator('.tendina-menu button', has_text='Ricalcola').first.click()
    ricalcolo_pronto(pg); global chiuse; chiuse = pg.evaluate(VISIBILI); pg.locator('.ric details.pai-indice > summary').click()   # 23/12: «Ordine» sta in Avanzate (schizzo approvato)
    pg.wait_for_selector('.foglio select[aria-label="Ordine dei materiali"]')
    return voci

def ricalcola(pg, pid):
    rev = pg.evaluate("id => Studio.pkPiani().find(p => p.id === id).rev || 0", pid)
    conferma_ricalcolo(pg)
    pg.wait_for_function("([id, r]) => (Studio.pkPiani().find(p => p.id === id).rev || 0) > r", arg=[pid, rev], timeout=30000)

def giro(pw, build):
    srv, base = servi(os.path.join(RAD, 'dist-artefatto' if build == 'artefatto' else 'dist'))
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, device_scale_factor=2, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(CLAUDE if build == 'artefatto' else ANNOTA); ctx.add_init_script(MASCOTTE_SPENTA)
    if build == 'pwa': chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_function("() => typeof Stato !== 'undefined' && !!document.querySelector('.tabbar')")
    pg.evaluate("() => { document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); localStorage.setItem('imc-profilo-bio', JSON.stringify({ cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 45 })); }")
    if build == 'pwa': pg.evaluate(PWA)
    ok(not pg.evaluate("Dominio.senzaAI()"), build + ': AI disponibile (finta)')
    r = pg.evaluate(CREA)
    ok(r.get('unita') == 24 and r.get('logica') is None and r.get('arg') == 0, build + ': piano vecchio, 24 unità, senza logica né etichette (%s)' % r)
    pid = r['id']; prima = pg.evaluate("id => Studio.pkPiani().find(p => p.id === id).giorni", pid)

    # 1. menu ⋯: una voce sola di ricalcolo, il foglio con l'Ordine in cima
    voci = apri_ricalcola(pg, pid)
    ok(sum('Ricalcola' in v for v in voci) == 1 and not any('Ore e livello' in v for v in voci), build + ': menu ⋯ con la sola «↻ Ricalcola…» (%s)' % voci)
    sel = pg.locator('.foglio select[aria-label="Ordine dei materiali"]')
    ok(sel.input_value() == 'argomento', build + ': piano senza logica → predefinita «Per argomento» (%s)' % sel.input_value())
    pg.wait_for_function("() => /token/.test(document.querySelector('.pai-ordine').textContent)", timeout=10000)
    st = pg.evaluate("id => MappaPiano.stima(Studio.pkPiani().find(p => p.id === id).unita).toLocaleString('it')", pid)
    nota = pg.locator('.pai-ordine .tenue').inner_text()
    ok(('circa ' + st + ' token') in nota, build + ': stima dei token sotto la tendina (%s): %r' % (st, nota))
    vis = pg.evaluate(VISIBILI)
    ok(chiuse == ['Ore al giorno'] and len(vis) <= 7 and vis[1] == 'Ordine' and 'Intensità' in vis, build + ': in vista solo le ore; aperte le Avanzate ≤ 7 impostazioni, Ordine in cima (%s, %s)' % (chiuse, vis))
    # 21/12 (proposta 7): «Misto» dice quando aiuta (esercizi, casi da distinguere) e quando no (capitoli di sola teoria); le altre voci no
    ok(pg.locator('.foglio .nota-misto').count() == 0, build + ': con «Per argomento» nessuna nota sul Misto')
    sel.select_option('misto')
    nm = pg.locator('.foglio .nota-misto')
    ok(attesa(lambda: nm.wait_for(timeout=3000)) and 'Per argomento' in nm.inner_text() and 'esercizi' in nm.inner_text(), build + ': con «Misto» la riga dice dove aiuta e dove no')
    lm = pg.evaluate("() => { const f = document.querySelector('.foglio'), n = f.querySelector('.nota-misto'); return [f.scrollWidth, f.clientWidth, n.scrollWidth, n.clientWidth]; }")
    ok(lm[0] <= lm[1] + 1 and lm[2] <= lm[3] + 1, build + ': con la nota del Misto, 360 px senza scorrimento né testo tagliato (%s)' % lm)
    pg.wait_for_function(FERMO); pg.screenshot(path=os.path.join(FOTO, 'ricalcola-misto-%s.png' % build))
    sel.select_option('argomento')
    ok(attesa(lambda: nm.wait_for(state='detached', timeout=3000)), build + ': tornando a «Per argomento» la nota sparisce')
    larg = pg.evaluate("() => { const f = document.querySelector('.foglio'); return [f.scrollWidth, f.clientWidth]; }")
    ok(larg[0] <= larg[1] + 1, build + ': 360 px senza scorrimento orizzontale (%d su %d)' % tuple(larg))
    # tutorial della voce: l'ancora è nel foglio; si apre al primo uso (Aiuti.uno), qui chiesto anche a mano per la foto
    pg.evaluate("() => conAiuti(() => Aiuti.uno('ricalcola', true))"); pg.wait_for_selector('.aiuto', timeout=8000)
    ok('etichetta una volta' in pg.locator('.aiuto').inner_text(), build + ': tutorial «ricalcola» nel foglio')
    pg.wait_for_function(FERMO); pg.screenshot(path=os.path.join(FOTO, 'ricalcola-ordine-%s.png' % build))
    pg.evaluate("() => document.querySelectorAll('.aiuto').forEach(x => x.remove())")

    # 1b (27/12, D): le etichette dell'AI arrivano, ma il conto che le usa cade: non si salva quello di prima. Riuscito il conto dopo, si salva
    # Prima del tocco si aspetta il conto: finché non è a schermo «Conferma» non fa niente, apposta (R46), e su una macchina lenta il messaggio non arrivava mai (CI 52057702328)
    if build == 'pwa':
        rev = pg.evaluate("id => Studio.pkPiani().find(p => p.id === id).rev || 0", pid)
        pg.evaluate("() => { const o = AdattaPiano.prepara, a = window.__annota; window.cade = false; window.__annota = t => { cade = true; return a(t); }; AdattaPiano.prepara = async (...x) => { if (cade) throw Error('di prova'); return o(...x); }; }")
        T = "document.querySelector('.foglio-testa button.forte')?.click()"; ricalcolo_pronto(pg); pg.evaluate(T); caduto = attesa(lambda: pg.locator('.ric', has_text='Non riesco a calcolare').wait_for(timeout=15000))
        for _ in range(2): pg.wait_for_function("() => !document.querySelector('.ric-attesa, .ric-fermo')"); pg.evaluate(T)
        pg.wait_for_function("() => !document.querySelector('.ric-fermo')"); r = pg.evaluate("id => Studio.pkPiani().find(p => p.id === id).rev || 0", pid); n = pg.locator('.ric').count(); ok(caduto and r == rev and n == 1, build + ': etichette arrivate e conto caduto: niente salvato (messaggio visto %s, rev %s → %s, fogli aperti %d)' % (caduto, rev, r, n))
        pg.evaluate('() => { cade = false; window.__annota = t => { throw Error("chiesto due volte"); }; }'); pg.get_by_label('Ore al giorno').fill('3,5'); ricalcolo_pronto(pg)
    # 2. Ricalcola: una chiamata, etichette e logica salvate, argomenti per giorno in calo
    ricalcola(pg, pid)
    p = pg.evaluate(PIANO, pid)
    ok(pg.evaluate("window.__chiamate") == 1, build + ': una sola annotazione (%d chiamate)' % pg.evaluate("window.__chiamate"))
    ok(p['vincoliAI'].get('logica') == 'argomento' and all(u.get('arg') in ARG for u in p['unita']), build + ': logica «argomento» e 24 etichette salvate nel piano')
    dp, dd = pg.evaluate(DISTINTI, [pid, prima]), pg.evaluate(DISTINTI, [pid, None])
    ok(dd < dp, build + ': argomenti distinti per giorno (mediana) %s → %s' % (dp, dd))

    # 3. secondo Ricalcola: etichette riusate, 0 token
    apri_ricalcola(pg, pid)
    ok(pg.locator('.foglio select[aria-label="Ordine dei materiali"]').input_value() == 'argomento', build + ': predefinita la logica salvata')
    pg.wait_for_function("() => /0 token/.test(document.querySelector('.pai-ordine').textContent)", timeout=5000)
    ricalcola(pg, pid)
    ok(pg.evaluate("window.__chiamate") == 1, build + ': secondo Ricalcola senza chiamate AI')

    # 4. senza AI: solo «Ordine del corso», le altre spente col perché
    if build == 'pwa':
        pg.evaluate("() => { Dominio.senzaAI = () => true; }")
        apri_ricalcola(pg, pid)
        o = pg.evaluate("() => [...document.querySelector('.foglio select[aria-label=\"Ordine dei materiali\"]').options].map(x => [x.value, x.disabled, x.textContent])")
        v = pg.locator('.foglio select[aria-label="Ordine dei materiali"]').input_value()
        ok(v == 'corso' and all(d == (k != 'corso') for k, d, _ in o) and all('serve l’AI' in t for k, _, t in o if k != 'corso'), build + ': senza AI solo «Ordine del corso» (%s)' % o)
    ok(not perr, build + ': nessun errore di pagina (%s)' % perr[:2])
    b.close(); srv.shutdown()

# proposta 7: l'alternanza delle bande di difficoltà non si presenta come interleaving (Brunmair & Richter 2019 [A]: ≈ 0 sui testi)
_dq = open(os.path.join(RAD, 'src', 'su-richiesta', '07-diagnosiquiz.ts'), encoding='utf-8').read()
ok('interleaving per livello di Bloom' not in _dq and 'progressione di difficoltà' in _dq, 'validatore: «progressione di difficoltà», non «interleaving per livello di Bloom»')

with sync_playwright() as pw:
    for build in ('pwa', 'artefatto'): giro(pw, build)
print('\nRicalcola con l\'Ordine: %s' % ('TUTTO OK' if not err else 'ERRORI: %d' % len(err)))
raise SystemExit(1 if err else 0)
