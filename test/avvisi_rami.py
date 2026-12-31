"""N59, 27/12/2026 (regola di B, soglie AV1-AV6 di D): ciò che l'app mostra da sola perché qualcosa chiede attenzione si vede anche nel layout nuovo.
La pagina intera del piano era finita in fondo a «Gestisci», e i suoi avvisi con lei. Tabella: docs/scouting/un-solo-cervello/26-avvisi.md.
- V1 stessi dati, due layout: ogni avviso della pagina «Piano» di oggi c'è, parola per parola e con gli stessi pulsanti, nel livello «Il piano» (due piani in corso, uno passato, uno in pausa);
- V2 in Studio, appena aperto e senza scorrere: il PDF cambiato intero, il resto in una riga a parole che porta al piano; 360x780, testo 1 e 1,3; niente fuori schermo, niente sotto i 44 px;
- V3 i pulsanti fanno la stessa cosa: «Controlla» apre «Libro e pagine», «Tieni così» toglie l'avviso ovunque; V4 risolto il motivo, sparisce; dati a posto, nessun avviso;
- V5 senza piani e senza accesso: «i dati restano solo su questo dispositivo» a vista in Studio; V6 Ripassa: carte sostituite e mazzi di piani eliminati;
- V7 Biblioteca: il libro il cui PDF sta su un altro dispositivo lo dice nell'elenco; V8 Materiali: le domande dell'AI da approvare;
- V9 gli avvisi a comparsa non finiscono sotto la barra nuova né sul campo dove si scrive a Wind (D, 27/12);
- V10 la prima volta di una persona, col suggerimento aperto (B, 27/12): non copre gli avvisi, il comando principale né un avviso a comparsa, e si chiude con un tocco; 360x780, testo 1 e 1,3, e iPad;
- V11 lo stesso dentro i livelli (B, 27/12): Ripassa, «Il piano», un libro aperto. Se coprirebbe un avviso o «Leggi» il suggerimento aspetta, anche quando è l’avviso ad arrivare dopo; tolto il motivo torna; «?» lo apre comunque;
- V12 nessun avviso dimenticato (B, 27/12): la tabella di 26-avvisi.md e LIBERI dicono la stessa cosa, e un testo nuovo col segno di attenzione è rosso finché non si decide che cos'è;
- V13 suggerimento, timer e pillole insieme (B, N59.17): nessun loro pulsante resta coperto, a testo 1, 1,3 e su iPad; a testo 1 il suggerimento esce lo stesso; timer, pillola e avviso non si coprono fra loro."""
import json, os, re, subprocess, sys
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete
from comune_ricalcola import CREA
srv, BASE = servi(); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
    if not c: err.append(m)
ACCENDI = "async si => { await caricaChunk('rami.js', () => typeof Rami !== 'undefined'); if (si) localStorage.setItem('imc-rami', '1'); else localStorage.removeItem('imc-rami'); vai('oggi'); disegna(); }"
# V12, senza browser: tabella, LIBERI e codice
QUI = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); leggi = lambda p: open(os.path.join(QUI, p), encoding='utf-8').read()
def pezzi(s):   # i selettori di «:is(a, b)», senza spezzare dentro le parentesi quadre
    return {x.strip() for x in re.split(r',(?![^\[]*\])', s)}
def confronta(doc, codice):
    """Ciò che non torna: avvisi AV1 senza riga, selettori che stanno da una parte sola."""
    av1 = set(re.findall(r'^\| (\d+) \|[^|]*\| AV1 \|', doc, re.M)); righe = dict(re.findall(r'^\| (\d+|comando|sopra) \| (.*) \|$', doc.split('### Chi è protetto')[1], re.M)); m = re.search(r"const LIBERI = 'main :is\((.*)\)((?:, #[^']*)?)';", codice); mie = pezzi(m[1] + m[2]); tab = {x for v in righe.values() if not v.startswith('motivo: ') for x in re.findall(r'`([^`]+)`', v)}
    return sorted(['senza riga: n. ' + n for n in av1 - set(righe)] + ['solo in tabella: ' + x for x in tab - mie] + ['solo in LIBERI: ' + x for x in mie - tab] + ['riga vuota: n. ' + n for n, v in righe.items() if not v.startswith('motivo: ') and '`' not in v])
DOC, COD = leggi('docs/scouting/un-solo-cervello/26-avvisi.md'), leggi('src/su-richiesta/07-rami9testi.ts'); d = confronta(DOC, COD); ok(not d, 'V12 tabella degli avvisi e LIBERI dicono la stessa cosa', d)
ok(confronta(DOC.replace('| 24 | `.rm-pan > .bib-scheda` |\n', ''), COD) == ['senza riga: n. 24', 'solo in LIBERI: .rm-pan > .bib-scheda'] and confronta(DOC, COD.replace('.rm-avv, ', '')) == ['solo in tabella: .rm-avv'], 'V12 controprova: tolto un avviso dall’una o dall’altra parte, lo dice')
SEGNI = r"""const ts=require('typescript'),fs=require('fs'),o={};const giro=d=>fs.readdirSync(d,{withFileTypes:true}).flatMap(e=>e.isDirectory()?giro(d+'/'+e.name):e.name.endsWith('.ts')?[d+'/'+e.name]:[]);
for(const f of giro('src')){const s=ts.createSourceFile(f,fs.readFileSync(f,'utf8'),ts.ScriptTarget.Latest,true);const v=n=>{if((ts.isStringLiteralLike(n)||ts.isTemplateHead(n)||ts.isTemplateMiddle(n)||ts.isTemplateTail(n))&&(/⚠/.test(n.text)||n.text==='avvertenza'||n.text==='alert'))(o[f.slice(4)]??=[]).push(n.text.slice(0,60));ts.forEachChild(n,v)};v(s)}
for(const f in o)o[f].sort();console.log(JSON.stringify(o))"""
ORA = json.loads(subprocess.run(['node', '-e', SEGNI], capture_output=True, text=True, cwd=QUI, check=True).stdout)
if '--censisci' in sys.argv: open(os.path.join(QUI, 'test/avvisi_censiti.json'), 'w', encoding='utf-8').write(json.dumps(ORA, ensure_ascii=False, indent=1, sort_keys=True) + '\n'); print('censiti'); raise SystemExit(0)
NOTI = json.loads(leggi('test/avvisi_censiti.json')); nuovi = [(f, t) for f in ORA for t in sorted(set(ORA[f])) if ORA[f].count(t) > NOTI.get(f, []).count(t)]
ok(sum(map(len, ORA.values())) > 80 and not nuovi, 'V12 nessun testo nuovo col segno di attenzione. Se è rosso: decidi se è un avviso di una schermata (allora LIBERI e tabella in 26-avvisi.md), poi python3 test/avvisi_rami.py --censisci', nuovi)
# r1: PDF cambiato e tre giorni pesanti; r2: attività fuori calendario; r3: esame passato con lavoro rimasto; r4: in pausa
GUAI = """async () => { const P = id => JSON.parse(JSON.stringify(Studio.pkPiani().find(p => p.id === id))), g = n => ymd(piuGiorni(oggi(), n));
  await Stato.salva({ id: 'lib-z', type: 'libro', nome: 'Manuale di prova', materia: 'BIO', updatedAt: 0, pdf: [{ id: 'locale-bbb', nome: 'm.pdf', pagine: 312, versione: 'v2', precedenti: [{ id: 'locale-aaa', nome: 'm.pdf', pagine: 300, versione: 'v1', quando: Date.now() }] }] }, true);
  const a = P('ai-r1'); Object.assign(a.unita[0], { fileId: 'locale-aaa', pagine: [1, 20] }); let n = 0; for (const d of a.giorni) { const v = d.voci.find(x => x.livelloCognitivo === 1); if (v && d.data > g(0) && n < 3) { v.min = 400; n++; } } PianiAI.salvaPiano(a);
  const b = P('ai-r2'); b.nota = 'Piano parziale. Attività fuori calendario (2): Chimica 7, Chimica 8.'; PianiAI.salvaPiano(b);
  const c = P('ai-r3'); c.vincoliAI.dataTarget = g(-1); c.giorni = c.giorni.slice(0, 3).map((d, i) => ({ ...d, data: g(-4 + i) })); PianiAI.salvaPiano(c);
  Studio.nascondiPiano('ai-r4', true); await Stato.scritto(); return n; }"""
SANI = """async () => { const P = id => JSON.parse(JSON.stringify(Studio.pkPiani().find(p => p.id === id))); const a = P('ai-r1'); a.vincoliAI.viste = Date.now(); a.unita[0].fileId = 'locale-bbb'; PianiAI.salvaPiano(a);
  delete a.nota; PianiAI.salvaPiano(a); const b = P('ai-r2'); delete b.nota; PianiAI.salvaPiano(b); Stato.elimina('pk-ai-r3'); Studio.nascondiPiano('ai-r4', false); await Stato.scritto(); disegna(); }"""
# la pagina di oggi, piano per piano: [testo, pulsanti] di ogni avviso
OGGI = """() => { const r = []; for (const p of Studio.pianiAttivi()) { vaiStudio('piano', { piano: p.id }); const m = document.querySelector('main');
    for (const e of m.querySelectorAll('.pai-carico')) r.push([e.querySelector('p').innerText.replace('⚠', '').trim(), [...e.querySelectorAll('button')].map(b => b.innerText.trim())]);
    for (const e of m.querySelectorAll('div.tenue.piccolo')) if (p.nota && e.textContent === p.nota) r.push([p.nota, []]);
    const s = m.querySelector('.righello-stato > span'); if (/^Esame passato,/.test(s.textContent)) r.push([s.textContent, []]); }
  return r; }"""
NUOVO = """() => { const m = document.querySelector('main'); return [...[...m.querySelectorAll('.pai-carico')].map(e => [e.querySelector('p').innerText.replace('⚠', '').trim(), [...e.querySelectorAll('button')].map(b => b.innerText.trim())]),
  ...[...m.querySelectorAll('.rm-tx b')].filter(e => /^Esame passato/.test(e.innerText)).map(e => [e.innerText.trim(), []])]; }"""
# dentro lo schermo, sopra la barra in basso
VISTI = """s => { const giu = document.querySelector('.tabbar').getBoundingClientRect().top; return [...document.querySelectorAll('main ' + s)].map(e => { const b = e.getBoundingClientRect(); return b.width > 0 && b.top >= 0 && b.bottom <= giu + 1 && b.left >= 0 && b.right <= innerWidth + 1; }); }"""
MALE = """() => [...document.querySelectorAll('main .rm-avv button, main .primi-passi button, main [data-sostituite] button')].filter(b => { const r = b.getBoundingClientRect(); return r.width < 43.5 || r.height < 43.5 || r.right > innerWidth + 1 || b.scrollWidth > b.clientWidth + 1; }).map(b => b.innerText)"""
with sync_playwright() as p:
    b = p.chromium.launch()
    def pagina(ruolo='ospite'):
        c = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(c, forza=True)
        g = c.new_page(); g.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); g.clock.install(time='2027-01-13T09:20:00+01:00'); g.goto(ruolo_url(BASE + 'index.html', ruolo)); g.wait_for_selector('.tabbar'); return g
    studio = lambda g, *via: (g.evaluate("v => { vai('studio'); RamiPezzi.vaiA(v); }", list(via)), g.wait_for_selector('main .rm'))
    g = pagina()
    # V5 nessun dato: Studio dice che i dati stanno solo qui
    LOC = 'Senza accesso i dati restano solo su questo dispositivo. Collega Drive per il backup.'
    g.evaluate(ACCENDI, False); g.evaluate("() => vaiStudio('piano')"); prima = g.locator('.primi-passi').inner_text(); g.evaluate(ACCENDI, True); studio(g)
    ok(LOC in prima and g.locator('main .primi-passi').inner_text() == prima, 'V5 senza piani: stesso avviso di oggi sui dati che restano qui', prima); ok(g.evaluate(VISTI, '.primi-passi') == [True], 'V5 a vista senza scorrere')
    for x in (['BIO', 'Biologia', 10, 16, {'gradino': 1}, 'ai-r1'], ['CHI', 'Chimica', 8, 16, {'gradino': 1}, 'ai-r2'], ['FIS', 'Physics', 6, 16, {'gradino': 1}, 'ai-r3'], ['ECO', 'Economics', 6, 30, {'gradino': 1}, 'ai-r4']): g.evaluate(CREA, x)
    studio(g); ok(g.locator('main .primi-passi').count() == 0, 'V5 col piano quell’avviso non c’è, come oggi')
    ok(g.evaluate(GUAI) == 3, 'dati di prova pronti'); pesanti = g.evaluate('() => PianiAI.carico().giorni.length')
    # V1 stesse parole, stessi pulsanti
    g.evaluate(ACCENDI, False); o = g.evaluate(OGGI); uniche = sorted({(t, tuple(q)) for t, q in o}); ok(len(uniche) == 4, 'V1 oggi gli avvisi del piano sono quattro', uniche)
    g.evaluate(ACCENDI, True); studio(g, 'piano'); n = sorted((t, tuple(q)) for t, q in g.evaluate(NUOVO)); ok(n == uniche, 'V1 «Il piano»: gli stessi, parola per parola, una volta sola', (n, uniche))
    ok(g.locator('main .rm-b', has_text='In pausa: ').count() == 1, 'V1 il piano in pausa si dice sul blocco «Gestisci»')
    g.locator('main .rm-apri', has_text='Esame passato').click(); g.wait_for_function("() => [...document.querySelectorAll('main .rm-tx b')].some(e => e.innerText === 'Vedi tutto il piano')"); ok(g.locator('main .btn.pericolo').count() == 1, 'V1 «Esame passato» apre le azioni di quel piano')
    # V2 Studio appena aperto
    for s in (1, 1.3):
        g.evaluate("async s => { await Stato.salva({ ...imp(), scala: s }); applicaTema(); }", s); studio(g); g.evaluate("() => { document.querySelector('main').scrollTop = 0; }")
        ok(g.locator('main .rm-avv .pai-carico p').evaluate_all('l => l.map(e => e.innerText.trim())') == ['Il PDF è cambiato: controlla le pagine.'], 'V2 testo %s: in Studio il PDF cambiato è intero' % s); r = g.locator('main .rm-avv .rm-rg').inner_text()
        ok('%s giorni pesanti' % pesanti in r and '2 attività fuori calendario' in r, 'V2 testo %s: il resto in una riga a parole' % s, r); ok(g.evaluate(VISTI, '.rm-avv > *') == [True, True], 'V2 testo %s: a vista senza scorrere' % s); m = g.evaluate(MALE); ok(not m, 'V2 testo %s: pulsanti da 44 px, niente tagliato' % s, m)
        g.locator('main .rm-avv .rm-rg').click(); g.wait_for_function("() => RamiPezzi.via().join() === 'piano'"); ok(all(g.evaluate(VISTI, '.rm-avv p:first-of-type')) and not g.evaluate(MALE), 'V2 testo %s: un tocco e si è nel piano, coi testi interi senza scorrere' % s, (g.evaluate(VISTI, '.rm-avv p:first-of-type'), g.evaluate(MALE)))
    g.evaluate("async () => { await Stato.salva({ ...imp(), scala: 1 }); applicaTema(); }")
    # V3 i pulsanti
    studio(g); g.locator('main .pai-carico button', has_text='Controlla').click(); g.locator('.lp-riga').first.wait_for(); ok(g.locator('dialog[open]').count() == 1, 'V3 «Controlla» apre «Libro e pagine»'); g.evaluate("() => document.querySelectorAll('dialog[open]').forEach(d => d.close())")
    studio(g, 'piano'); g.locator('main .pai-carico button', has_text='Tieni così').click(); studio(g); r = g.locator('main .rm-avv .rm-rg').inner_text(); ok('pesanti' not in r and 'fuori calendario' in r, 'V3 «Tieni così»: il carico sparisce anche da Studio, il resto rimane', r)
    # due piani con lo stesso guaio: un conto solo, col plurale (B, 27/12)
    for n1, n2, atteso in (('Attività fuori calendario (3): x.', 'Attività fuori calendario (2): y.', '5 attività fuori calendario'), ('Simulazione senza posto.', 'Simulazione senza posto.', '2 simulazioni senza posto'), ('Simulazione senza posto.', 'Attività fuori calendario (2): y.', '2 attività fuori calendario, simulazione senza posto')):
        g.evaluate("async n => { ['ai-r1', 'ai-r2'].forEach((id, i) => PianiAI.salvaPiano({ ...Studio.pkPiani().find(p => p.id === id), nota: n[i] })); await Stato.scritto(); }", [n1, n2]); studio(g); r = g.locator('main .rm-avv .rm-rg small').inner_text(); ok(r == atteso, 'V3 due piani: «%s»' % atteso, r)
    # V4 a posto
    g.evaluate(SANI)
    for v in ([], ['piano']): studio(g, *v); ok(g.locator('main .rm-avv').count() == 0 and g.locator('main .rm-b', has_text='In pausa').count() == 0, 'V4 tutto a posto, nessun avviso: ' + '/'.join(['studio'] + v), g.locator('main').inner_text()[:200])
    # V6 Ripassa
    studio(g, 'ripassa'); ok(g.locator('main [data-sostituite]').count() == 0, 'V6 niente di sostituito, nessuna riga')
    g.evaluate("""async () => { const s = r => Stato.salva({ updatedAt: 0, ...r }, true); s({ id: 'mz-pg-via', type: 'mazzo', nome: 'Mazzo di un piano che non c’è' }); s({ id: 'mz-t', type: 'mazzo', nome: 'Lingue' });
      s({ id: 'ca-t', type: 'carta', mazzo: 'mz-t', f: 'What is a noun?', r: 'A word', tipo: 'base', deleted: true, sost: Date.now() }); await Stato.scritto(); }""")
    studio(g, 'ripassa'); g.locator('main [data-sostituite]').wait_for(); t = g.locator('main [data-sostituite]').inner_text(); ok('1 carta sostituita per errore' in t and g.evaluate(VISTI, '[data-sostituite]') == [True], 'V6 la carta sostituita si dice in Ripassa, a vista', t)
    ok('1 mazzo di un piano eliminato' in g.locator('main .rm-b', has_text='Mazzi').inner_text(), 'V6 il mazzo orfano si dice sul blocco «Mazzi»'); ok(not g.evaluate(MALE), 'V6 44 px', g.evaluate(MALE))
    g.locator('main [data-sostituite] button').click(); g.locator('dialog[open]').wait_for(); ok('Carte sostituite' in g.locator('dialog[open]').inner_text(), 'V6 si apre l’elenco di sempre'); g.evaluate("() => document.querySelectorAll('dialog[open]').forEach(d => d.close())")
    studio(g, 'materiali'); ok(g.locator('main .rm-b', has_text='da approvare').count() == 0, 'V8 nessuna domanda in attesa, nessun blocco')
    g.evaluate("() => { for (const i of [1, 2]) Stato.salva({ id: 'pq-' + i, type: 'propq', updatedAt: 0, sk: 's', d: { q: 'q' + i, o: ['a', 'b'], a: 0 } }, true); }"); studio(g, 'materiali'); ok('2 domande da approvare' in g.locator('main').inner_text(), 'V8 le domande dell’AI da approvare si dicono in Materiali')
    # V7 Biblioteca
    g.evaluate("() => vai('biblioteca')"); g.locator('main [data-v="v|libri"]').click(); r = g.locator('main .rm-b, main .rm-rl').filter(has_text='Manuale di prova').first; r.filter(has_text='su un altro dispositivo').wait_for(); ok('312 pagine, su un altro dispositivo' in r.inner_text(), 'V7 il libro col PDF altrove lo dice nell’elenco', r.inner_text())
    # V9 gli avvisi a comparsa: mai sotto la barra nuova, mai sopra il campo di Wind, il loro pulsante si tocca
    COPRE = """() => { const a = document.querySelector('#avvisi .avviso').getBoundingClientRect(), su = q => [...document.querySelectorAll(q)].some(e => { const x = e.getBoundingClientRect(); return x.height && x.top < a.bottom - 1 && a.top < x.bottom - 1 && x.left < a.right - 1 && a.left < x.right - 1; }), t = document.querySelector('.avviso-azione'), c = t.getBoundingClientRect();
      return [su('.tabbar') && 'barra', su('.rm-cam') && 'campo', a.top < 0 && 'fuori', !t.contains(document.elementFromPoint(c.left + c.width / 2, c.top + c.height / 2)) && 'pulsante coperto'].filter(Boolean); }"""
    for s in (1, 1.3):
        g.evaluate("async s => { await Stato.salva({ ...imp(), scala: s }); applicaTema(); }", s); male = []
        for v, x in (('oggi', []), ('cal', []), ('studio', []), ('biblioteca', []), ('wind', []), ('wind', ['chat']), ('altro', [])):
            g.evaluate("([v, x]) => { RamiPezzi.metti(v, x); vai(v); document.querySelector('#avvisi')?.replaceChildren(); }", [v, x]); g.wait_for_selector('.rm-cam' if v == 'wind' else 'main .rm'); g.evaluate("() => avviso('Quiz pronto: 20 domande su Biologia 1, salvate nei tuoi quiz.', 60000, undefined, [{ testo: 'Apri', fn: () => {} }])"); m = g.evaluate(COPRE); male += [(v, x, m)] if m else []
        ok(not male, 'V9 testo %s: in sette schermate l’avviso non finisce sotto la barra né sul campo di Wind' % s, male)
    # V10 il suggerimento del primo uso, schermata per schermata, coi guai del piano in Studio. «Libero» = tutto il rettangolo, e al suo centro si tocca lui
    c = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(c, forza=True); c.add_init_script('window.__aiutiAuto = true')
    g = c.new_page(); g.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); g.clock.install(time='2027-01-13T09:20:00+01:00'); g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar')
    for x in (['BIO', 'Biologia', 10, 16, {'gradino': 1}, 'ai-r1'], ['CHI', 'Chimica', 8, 16, {'gradino': 1}, 'ai-r2'], ['FIS', 'Physics', 6, 16, {'gradino': 1}, 'ai-r3'], ['ECO', 'Economics', 6, 30, {'gradino': 1}, 'ai-r4']): g.evaluate(CREA, x)
    g.evaluate(GUAI); g.evaluate("() => new Promise(r => conAiuti(r))"); g.evaluate("() => { vai('altro'); }")
    LIBERO = """q => { const f = document.querySelector('.aiuto')?.getBoundingClientRect(), l = [...document.querySelectorAll(q)].filter(e => e.getBoundingClientRect().height); if (!f || !l.length) return ['manca ' + (f ? q : 'il suggerimento')];
      return l.filter(e => { const b = e.getBoundingClientRect(), x = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2); return b.left < f.right - 1 && f.left < b.right - 1 && b.top < f.bottom - 1 && f.top < b.bottom - 1 || !(e.contains(x) || x?.contains(e)); }).map(e => 'coperto ' + (e.getAttribute('aria-label') || e.innerText || e.className).slice(0, 40)); }"""
    CIMA = "() => { const t = document.querySelector('.avviso-azione'), a = document.querySelector('#avvisi .avviso'); return [[t, .5], [a, .1], [a, .9]].every(([e, k]) => { const b = e.getBoundingClientRect(); return a.contains(document.elementFromPoint(b.left + b.width * k, b.top + b.height / 2)); }); }"
    PRIMI = {'oggi': ('rm-adesso', ['main .rm-b.capo .btn', 'main .rm-min', '.testata button']), 'studio': ('rm-giorni', ['main .rm-avv > *', 'main .rm-avv button', 'main .rm-str', '.testata button']), 'cal': ('rm-mese', ['main .segmenti', '.testata button']), 'biblioteca': ('rm-cartella', ['main input', '.testata button']), 'wind': ('rm-campo', ['main .rm-cam', '.testata button'])}
    for s, largo in ((1, 0), (1.3, 0), (1, 1180)):   # l'iPad ha il pannello dell'attività a lato, col suo comando principale
        g.set_viewport_size({'width': largo or 360, 'height': 820 if largo else 780})
        g.evaluate("async s => { await Stato.salva({ ...imp(), scala: s, aiutiVisti: Aiuti.ELENCO.map(a => a.id) }); applicaTema(); }", s); g.evaluate(ACCENDI, True)
        for v, (primo, liberi) in PRIMI.items():
            if largo and v == 'studio': liberi = liberi + ['main .rm-lato .rm-pan > .btn']
            g.evaluate("v => { document.querySelector('#avvisi')?.replaceChildren(); RamiPezzi.metti(v, []); vai(v); }", v); g.wait_for_selector('main .rm, main .rm-w'); f = g.locator('.aiuto')
            giri = 0   # i pezzi arrivano in tempo vero, l'attesa di 400 ms è sull'orologio finto; se non arriva mai, qui sotto la prova cade
            while f.count() == 0 and giri < 40:
                giri += 1; g.clock.run_for(500); g.evaluate("() => new Promise(r => { const c = new MessageChannel(), t = performance.now(), q = () => performance.now() - t > 80 ? r() : c.port2.postMessage(0); c.port1.onmessage = q; q(); })")
            i = g.evaluate("() => document.querySelector('.aiuto')?.dataset.aiuto || 'nessun suggerimento'"); m = [x for q in liberi for x in g.evaluate(LIBERO, q)]; ok(i == primo and not m, 'V10 %s, testo %s, %s: «%s» lascia liberi avvisi e comando principale' % (largo or 360, s, v, primo), (i, m))
            g.evaluate("() => avviso('Quiz pronto: 20 domande su Biologia 1, salvate nei tuoi quiz.', 60000, undefined, [{ testo: 'Apri', fn: () => {} }])"); ok(g.evaluate(CIMA), 'V10 %s, testo %s, %s: un avviso a comparsa resta sopra il suggerimento, e si tocca' % (largo or 360, s, v)); g.evaluate("() => document.querySelector('#avvisi').replaceChildren()")
            if v == 'studio':   # controprova, col suggerimento come aperto da «?» (se no l'app lo toglie da sé, V11): spostato sull'avviso del PDF, o con l'avviso a comparsa messo sotto, i due controlli lo dicono
                g.evaluate("() => { const f = document.querySelector('.aiuto'), z = f.getBoundingClientRect().width / f.offsetWidth; delete f.dataset.solo; f.dataset.t = f.style.top; f.style.top = document.querySelector('main .rm-avv').getBoundingClientRect().top / z + 'px'; avviso('Prova', 60000, undefined, [{ testo: 'Apri', fn: () => {} }]); const a = document.querySelector('#avvisi'); a.style.zIndex = '-1'; }")
                m = g.evaluate(LIBERO, 'main .rm-avv > *'); ok(m and not g.evaluate(CIMA), 'V10 testo %s, controprova: un avviso coperto si vede' % s, m); g.evaluate("() => { const a = document.querySelector('#avvisi'), f = document.querySelector('.aiuto'); a.style.zIndex = ''; a.replaceChildren(); f.style.top = f.dataset.t; }")
            f.locator('.btn').click(); ok(f.count() == 0, 'V10 %s, testo %s, %s: chiuso con un tocco' % (largo or 360, s, v))
    g.set_viewport_size({'width': 360, 'height': 780})
    # V11 dentro i livelli. Il suggerimento c'è e non copre, o non c'è: mai sopra un avviso né sopra «Leggi»
    g.evaluate("""async () => { const s = r => Stato.salva({ updatedAt: 0, ...r }, true); s({ id: 'mz-t', type: 'mazzo', nome: 'Lingue' }); s({ id: 'ca-t', type: 'carta', mazzo: 'mz-t', f: 'What is a noun?', r: 'A word', tipo: 'base', deleted: true, sost: Date.now() }); await Stato.scritto(); }""")
    ATTESA = "() => new Promise(r => { const c = new MessageChannel(), t = performance.now(), q = () => performance.now() - t > 80 ? r() : c.port2.postMessage(0); c.port1.onmessage = q; q(); })"
    LIBRO = "() => { vai('biblioteca'); Object.assign(BibliotecaPagina.stato, { vista: 'tutti', qui: '', libro: 'lib-z', tab: 'panoramica' }); disegna(); }"; SOSP = "async si => { const l = JSON.parse(JSON.stringify(Stato.prendi('lib-z'))); l.indice = [{ capitolo: '1 Capitolo uno', pagina: 5 }, { capitolo: '1.1 Prima parte', pagina: 9 }, { capitolo: '1.2 Seconda parte', pagina: 3 }]; if (si) l.sospesa = { ancore: [{ i: 0, p: 5 }, { i: 1, p: 9 }], tolte: [] }; else delete l.sospesa; await Stato.salva(l, true); await Stato.scritto(); }"
    def giri(n):
        for _ in range(n): g.clock.run_for(500); g.evaluate(ATTESA)
    def livello(v, visti='[]'):
        g.evaluate("async v => { vai('altro'); document.querySelectorAll('.aiuto').forEach(x => x.remove()); await Stato.salva({ ...imp(), aiutiVisti: v }); }", json.loads(visti))
        g.evaluate(LIBRO.replace("'panoramica'", "'%s'" % ('indice' if v == 'indice' else 'panoramica'))) if v in ('libro', 'indice') else g.evaluate("v => { RamiPezzi.metti('studio', v); vai('studio'); }", [v])
    CASI = (('ripassa', 'main [data-sostituite]', 'Ripassa, carte sostituite'), ('piano', 'main .rm-avv > *', '«Il piano», avvisi'), ('libro', 'main .rm-pan > .bib-scheda:first-child, main .rm-pan > .btn', 'libro aperto, pagine sospese e «Leggi»'), ('indice', 'main .bib-lista > .bib-dubbio, main .bib-lista > [role=status]', 'indice del libro, versione precedente ed errori'))
    for s in (1, 1.3):
        g.evaluate("async s => { await Stato.salva({ ...imp(), scala: s }); applicaTema(); }", s); g.evaluate(SOSP, True)
        for v, q, t in CASI:
            livello(v); g.locator(q).first.wait_for(); giri(8); m = g.evaluate(LIBERO, q) if g.locator('.aiuto').count() else []; ok(not m, 'V11 testo %s, %s: liberi' % (s, t), m)
        g.evaluate(SOSP, False); livello('libro'); g.locator('main .rm-pan > .btn').wait_for(); giri(8); m = g.evaluate(LIBERO, 'main .rm-pan > .btn') if g.locator('.aiuto').count() else []; ok(not m, 'V11 testo %s, libro aperto senza avvisi: «Leggi» libero' % s, m)
    # l'avviso arriva dopo il suggerimento, che era già aperto; il suggerimento tolto non conta come visto
    g.evaluate("async () => { await Stato.salva({ ...imp(), scala: 1 }); applicaTema(); }"); livello('ripassa'); g.locator('main [data-sostituite]').wait_for()
    TARDI = "() => { const e = document.querySelector('main [data-sostituite]'), p = e.parentElement, n = e.nextSibling; e.remove(); window.__torna = () => p.insertBefore(e, n); }"
    g.evaluate(TARDI); giri(8); c0 = g.locator('.aiuto').count(); ok(c0 == 1, 'V11 senza l’avviso il suggerimento esce', c0); visto = g.locator('.aiuto').get_attribute('data-aiuto')
    g.evaluate("() => window.__torna()"); g.evaluate(ATTESA); m = g.evaluate(LIBERO, 'main [data-sostituite]') if g.locator('.aiuto').count() else []; ok(not m, 'V11 l’avviso che arriva dopo resta libero', m); ok(visto not in g.evaluate("() => imp().aiutiVisti || []"), 'V11 quel suggerimento non è segnato come letto', visto)
    g.evaluate("() => Aiuti.mostra()"); giri(1); ok(g.locator('.aiuto').count() == 1, 'V11 «?» lo apre comunque: l’ha chiesto la persona')
    # V13 a testo grande il suggerimento finiva su «Pausa» e «Ferma», o la pillola su «Ho capito»
    SOPRA = """k => { document.querySelectorAll('#pillole > *').forEach(x => x.remove()); if (Timer.attivo()) Timer.ferma(); if (k.includes('t')) Timer.avvia({ titolo: 'Biologia 1 (1/2)', durata: 32 });
      if (k.includes('p')) impila(h('div.audio-pillola.lavora', { role: 'status' }, h('span.audio-giro'), h('span.audio-stato', null, 'Preparo 12 domande su Biologia 1, lotto 2 di 3')));
      if (k.includes('r')) impila(h('div.audio-pillola.registra', { role: 'status' }, h('span.audio-orologio', null, '12:04'), h('button', null, 'Pausa'), h('button.audio-fine', null, 'Fine'))); document.querySelector('#avvisi')?.replaceChildren(); }"""
    TOCCA = "() => [...document.querySelectorAll('.aiuto button, #timer-barra button, #pillole button')].filter(e => { const b = e.getBoundingClientRect(), x = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2); return b.height && !(e.contains(x) || x?.contains(e)); }).map(e => e.getAttribute('aria-label') || e.innerText)"
    INSIEME = "() => { const q = ['.tabbar', '#timer-barra', '#pillole > *', '#avvisi .avviso', '.rm-cam'].map(s => [...document.querySelectorAll(s)].filter(e => e.getBoundingClientRect().height).map(e => [s, e.getBoundingClientRect()])).flat(), o = []; q.forEach(([s, a], i) => q.slice(i + 1).forEach(([t, b]) => { if (Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1 && Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1) o.push(s + ' e ' + t); })); return o; }"
    for s, largo in ((1, 0), (1.3, 0), (1, 1180)):
        g.set_viewport_size({'width': largo or 360, 'height': 820 if largo else 780}); g.evaluate("async s => { await Stato.salva({ ...imp(), scala: s, aiutiVisti: Aiuti.ELENCO.map(a => a.id) }); applicaTema(); }", s); male, usciti, sopra = [], 0, []
        for v in ('oggi', 'studio', 'cal', 'wind'):
            for k in ('r', 't', 'tpr'):
                g.evaluate("v => { vai('altro'); document.querySelectorAll('.aiuto').forEach(x => x.remove()); RamiPezzi.metti(v, []); vai(v); }", v); g.evaluate(SOPRA, k); giri(5); usciti += g.locator('.aiuto').count(); m = g.evaluate(TOCCA); male += [(v, k, m)] if m else []
            g.evaluate("() => avviso('Quiz pronto: 20 domande su Biologia 1, salvate nei tuoi quiz.', 60000, undefined, [{ testo: 'Apri', fn: () => {} }])"); giri(1); m = g.evaluate(INSIEME); sopra += [(v, m)] if m else []
        ok(not male, 'V13 %s, testo %s: suggerimento, timer e pillole, ogni pulsante si tocca' % (largo or 360, s), male); ok(not sopra, 'V13 %s, testo %s: timer, pillole e avviso non si coprono' % (largo or 360, s), sopra); ok(usciti == 12 if s == 1 and not largo else usciti > 0, 'V13 %s, testo %s: il suggerimento esce dove ci sta' % (largo or 360, s), usciti)
    g.evaluate(SOPRA, '')
    b.close()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err)); srv.shutdown(); raise SystemExit(1 if err else 0)
