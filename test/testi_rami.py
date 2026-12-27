"""N59, 27/12/2026 (scelte di B): le parole del layout nuovo. Tabella: docs/scouting/un-solo-cervello/25-testi-e-suggerimenti.md.
- T1 ogni scritta del codice che manda in «Altro › …» ha la sua strada nuova, ed è quella giusta: una scritta nuova senza riga in STRADE fa fallire la prova;
- T2 dal vivo: avviso e testo in pagina tradotti a layout nuovo, uguali a oggi a layout di prima; ciò che ha scritto l'utente non si tocca; le strade portano a rami che esistono;
- T3 «L2» e «De-load … (L2 → L3)» col nome dell'intensità; T4 «?» su ogni schermata: i suggerimenti nuovi ci sono tutti, ognuno col suo pulsante a schermo;
- T5 il fumetto del primo uso: uno solo per schermata, si chiude con un tocco, non torna; T6 guida di Wind e risposta senza chiave: niente strade vecchie; T7 ritorno al layout di prima: elenco originale;
- T8 il pezzo non arriva: testi di oggi, nessun errore; T9 con l’avviso di accesso a Drive in Home il suggerimento aspetta, e arriva quando l’avviso se ne va."""
import json, os, re, subprocess
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete
from comune_ricalcola import CREA
srv, BASE = servi(); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
    if not c: err.append(m)
LEGGI = r"""const ts=require('typescript'),fs=require('fs'),o=[];const giro=d=>fs.readdirSync(d,{withFileTypes:true}).flatMap(e=>e.isDirectory()?giro(d+'/'+e.name):e.name.endsWith('.ts')?[d+'/'+e.name]:[]);
for(const f of giro('src')){if(f.endsWith('07-rami9testi.ts'))continue;const s=ts.createSourceFile(f,fs.readFileSync(f,'utf8'),ts.ScriptTarget.Latest,true);const v=n=>{if((ts.isStringLiteralLike(n)||ts.isTemplateHead(n)||ts.isTemplateMiddle(n)||ts.isTemplateTail(n))&&/Altro\s*[›→>]|[Ii]n Altro\b|da Altro\b/.test(n.text))o.push([f.replace('src/',''),n.text]);ts.forEachChild(n,v)};v(s)}
console.log(JSON.stringify(o))"""
SCRITTE = json.loads(subprocess.run(['node', '-e', LEGGI], capture_output=True, text=True, cwd=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'), check=True).stdout)
# dove porta ogni scritta: file -> strade attese, nell'ordine in cui compaiono
AI, ST, PR, DA = 'Impostazioni › AI', 'Impostazioni › Studio', 'Impostazioni › Studio › Profilo', 'Impostazioni › Dati e copie'
ATTESE = {'05-editor.ts': [DA], '06-privacy.ts': [DA], '07-appunti.ts': [DA], '07-dominio.ts': [ST], '07-ia.ts': [AI] * 5 + [DA, AI], '07-locale.ts': [AI, DA], '03-modello.ts': [DA + ' › Copie di sicurezza › Copie automatiche'], '07-spiegazioni.ts': [AI], '08-sicuro.ts': [DA], '08-viste.ts': [ST, 'cerca'],
    '09-main.ts': [DA, 'resta', 'I promemoria sono in Calendario, «Da fare»'], 'su-richiesta/07-aiclaude.ts': [AI] * 4, 'su-richiesta/07-aiuti.ts': [ST, 'esce', 'Wind › Carattere', DA, 'resta'], 'su-richiesta/07-altrui.ts': [DA], 'su-richiesta/07-assistenteai.ts': [AI],
    'su-richiesta/07-backup.ts': ['Nell’app, in Dati e backup o Dati e copie: «Importa backup»'], 'su-richiesta/07-codaquizui.ts': [AI], 'su-richiesta/07-conservati.ts': [PR, ST], 'su-richiesta/07-copievere.ts': [DA], 'su-richiesta/07-manoeditor.ts': [AI], 'su-richiesta/07-mapperevisione.ts': [AI], 'su-richiesta/07-mascotte.ts': [AI], 'su-richiesta/07-pianocrea.ts': [DA],
    'su-richiesta/07-profilostudio.ts': [PR], 'su-richiesta/07-proteggi.ts': [DA], 'su-richiesta/07-rami9zimpostazioni.ts': ['resta']}
VECCHIA = re.compile(r'Altro\s*[›→]|[Ii]n Altro\b|da Altro\b')
RAMI = "async si => { await caricaChunk('rami.js', () => typeof Rami !== 'undefined'); if (si) localStorage.setItem('imc-rami', '1'); else localStorage.removeItem('imc-rami'); vai('oggi'); disegna(); }"
PRONTI = "() => typeof TestiRami !== 'undefined'"
with sync_playwright() as p:
    b = p.chromium.launch()
    def pagina(auto=False, senza=False):
        c = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(c, forza=True)
        if auto: c.add_init_script('window.__aiutiAuto = true')
        if senza: c.route(re.compile(r'testi-rami\.js'), lambda r: r.abort())
        g = c.new_page(); g.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); g.clock.install(time='2027-01-13T09:20:00+01:00'); g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar'); g.evaluate(CREA, ['BIO', 'Biologia', 10, 16, {'gradino': 1}, 'ai-r1']); return g
    g = pagina(); LUNGO = 'Manca la chiave AI: inseriscila in Altro › Studio e AI › Spiegazioni AI.'
    leggi = lambda t: g.evaluate("""async t => { avviso(t); document.body.append(h('div.prova-t', null, h('p.prova', null, t), h('p.testo-utente', null, t))); await null; await null;
      const x = [document.querySelector('#avvisi').innerText, document.querySelector('.prova').textContent, document.querySelector('.prova-t .testo-utente').textContent]; document.querySelector('.prova-t').remove(); return x; }""", t)
    ok(all(LUNGO in x for x in leggi(LUNGO)), 'T2 layout di oggi: il testo resta com’è'); g.evaluate(RAMI, True); g.wait_for_function(PRONTI)
    # T1
    per = {}
    for f, t in SCRITTE: per.setdefault(f, []).append(t)
    ok(set(per) == set(ATTESE), 'T1 i file con una strada «Altro › …» sono quelli della tabella (%d scritte in %d file)' % (len(SCRITTE), len(per)), set(per) ^ set(ATTESE)); no = []
    for f, l in per.items():
        a = ATTESE.get(f, []); n = [g.evaluate('t => TestiRami.testo(t)', t) for t in l]
        if len(a) != len(l): no.append((f, len(l), len(a))); continue
        for t, x, y in zip(l, n, a):
            if y == 'cerca': continue
            if y == 'esce': giusto = g.evaluate("t => !TestiRami.voci(Aiuti.ELENCO).some(a => a.testo === t)", t) if g.evaluate("async () => { await caricaChunk('aiuti.js', () => typeof Aiuti !== 'undefined'); return true; }") else False
            elif y == 'resta': giusto = x == t or f.endswith('zimpostazioni.ts')   # quelle due si leggono solo appena tornati al layout di prima (T7; rami_rotto)
            else: giusto = y in x and not VECCHIA.search(x) and not re.search(re.escape(y) + r' ?[›→]', x)
            if not giusto: no.append((f, t[:90], x[:120], y))
    ok(not no, 'T1 ogni scritta porta al posto giusto', no); ok(VECCHIA.search(g.evaluate("t => TestiRami.testo(t)", 'Una frase nuova: vedi Altro › Studio e AI.')) is not None, 'T1 controprova: una frase nuova senza riga in tabella resta com’è, e il controllo sopra la prenderebbe')
    # T2
    v, n, u = leggi(LUNGO); ok('Impostazioni › AI' in v and 'Impostazioni › AI' in n and 'Altro' not in v + n, 'T2 layout nuovo: avviso e testo in pagina tradotti', (v, n)); ok(u == LUNGO, 'T2 le parole dell’utente non si toccano', u)
    g.evaluate("() => { UI.q = 'drive'; vai('cerca'); }"); g.locator('.voce-sotto', has_text='Impostazioni › ').first.wait_for(); r = g.locator('.voce-sotto').all_inner_texts(); ok(not any('Altro ›' in x for x in r), 'T2 la ricerca dice «Impostazioni › …»', r)
    g.evaluate("() => { UI.q = ''; UI.altroSez = null; vai('altro'); }"); g.locator('main .rm-apri').first.wait_for(); t = g.locator('main .rm-apri').all_inner_texts(); ok(all(any(x.split('\n')[0] == n for x in t) for n in ('Studio', 'AI', 'Dati e copie', 'Aspetto', 'Calendario e avvisi')), 'T2 i rami nominati esistono', t)
    # T3
    N = g.evaluate("() => [1, 2, 3].map(n => Pianificatore.configLivello(n).nome)")
    g.evaluate("() => { vai('studio'); RamiPezzi.vaiA(['gestisci']); }"); g.locator('main .rm-apri, main .rm-rg', has_text='Vedi tutto il piano').first.click(); g.locator('main .righello-stato').first.wait_for(); m = g.locator('main span.tenue.piccolo').all_text_contents(); ok(' %s ' % N[2] in m and not any(re.fullmatch(r' L\d ', x) for x in m), 'T3 nella pagina del piano l’intensità ha un nome: «%s»' % N[2], m)
    r = g.evaluate("() => [' De-load fino al 14/01 (L2 → L3) ', 'De-load finito: torno al livello 3.', 'L2 Elaborazione', ' L2 · Elaborazione'].map(TestiRami.testo)"); ok(r == [' De-load fino al 14/01 (%s → %s) ' % (N[1], N[2]), 'De-load finito: torno a «%s».' % N[2], 'L2 Elaborazione', ' L2 · Elaborazione'], 'T3 De-load coi nomi; il livello di una lezione non cambia', r)
    # T4
    g.evaluate("async () => { Stato.salva({ id: 'lib-t', type: 'libro', nome: 'Manuale', materia: 'BIO', updatedAt: 0, pdf: [{ id: 'locale-1', nome: 'm.pdf', pagine: 20 }] }, true); await Stato.scritto(); }")
    VUOLE = {'oggi': ['rm-adesso', 'rm-oggi', 'rm-ing', 'barra'], 'studio': ['rm-giorni', 'rm-attivita', 'rm-prepara', 'rm-piano'], 'cal': ['rm-mese', 'rm-ore', 'rm-fare'], 'biblioteca': ['rm-cartella'], 'wind': ['rm-campo']}
    GIRO = """async () => { await new Promise(r => conAiuti(r)); Aiuti.mostra(); const l = []; for (let i = 0; i < 30; i++) { const f = document.querySelector('.aiuto'); if (!f) break; const r = f.getBoundingClientRect(); l.push([f.dataset.aiuto, r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight, f.querySelector('p').textContent]); f.querySelector('.btn').click(); } return l; }"""
    def giro(s):
        g.evaluate("s => { RamiPezzi.metti(s, []); vai(s); }", s); g.wait_for_selector('main .rm, main .rm-w')
        if s == 'studio': g.wait_for_selector('main .rm-rg.pre')   # arriva con studio-nuovo.js: con 1,5 s di ritardo il giro ne trovava tre su quattro (27/12)
        return g.evaluate(GIRO)
    for scala in (1, 1.3):
        g.evaluate("async s => { await Stato.salva({ ...imp(), scala: s }); applicaTema(); }", scala)
        for s, a in VUOLE.items():
            r = giro(s); i = [x[0] for x in r]; ok([x for x in i if x in a] == a and all(x[1] for x in r) and not any(VECCHIA.search(x[2]) for x in r), 'T4 testo %s, «?» in %s: %s' % (scala, s, i), r)
    g.evaluate("async () => { await Stato.salva({ ...imp(), scala: 1 }); applicaTema(); RamiPezzi.metti('biblioteca', []); vai('biblioteca'); }"); g.locator('main [data-v="v|libri"]').click(); g.locator('main [data-ogg="lib-t"]').wait_for(); r = g.evaluate(GIRO); ok(r and r[0][0] == 'rm-libro', 'T4 «?» nell’elenco dei libri: come si apre un libro', r)
    # T6
    r = g.evaluate("async () => { await caricaChunk('mascotte.js', () => typeof Mascotte !== 'undefined'); return Aiuti.guida().replace(Aiuti.NOVITA.find(x => x[2].includes('layout'))[1], ''); }")   # tranne la riga che dice dove si accende: serve sugli altri dispositivi, che hanno ancora «Altro»
    ok('nell’ordine del piano' in r and not VECCHIA.search(r) and 'Studio ha tre viste' not in r, 'T6 la guida di Wind racconta le schermate nuove', [m.group() for m in VECCHIA.finditer(r)])
    r = g.evaluate("() => Aiuti.NOVITA.filter(([, , id]) => !Aiuti.voci().some(x => [x.id, ...x.al || []].some(y => id.includes(y)))).map(x => x[1])"); ok(not r, 'T6 ogni novità ha ancora la sua spiegazione', r); r = g.evaluate("() => { const v = Aiuti.voci().map(a => a.id); return Aiuti.ELENCO.filter(a => !v.includes(a.id)).map(a => a.id).sort(); }"); ok(r == sorted(['adesso', 'oggipiega', 'agendaoggi', 'step', 'studiotre', 'studionuova', 'lungomese', 'bibviste']), 'T6 escono solo gli otto decisi', r)
    # T7
    g.evaluate(RAMI, False); r = g.evaluate("() => [Aiuti.voci() === Aiuti.ELENCO, /Studio ha tre viste/.test(Aiuti.guida()), TestiRami.testo('Altro › Studio e AI › Spiegazioni AI')]"); ok(r == [True, True, 'Altro › Studio e AI › Spiegazioni AI'] and all(LUNGO in x for x in leggi(LUNGO)), 'T7 tornati al layout di prima: elenco e testi di oggi', r)
    # T5
    g = pagina(auto=True); g.evaluate("() => { const i = imp(); return new Promise(r => conAiuti(r)).then(() => Stato.salva({ ...i, aiutiVisti: Aiuti.ELENCO.map(a => a.id) }, true)); }"); g.evaluate(RAMI, True); g.wait_for_function(PRONTI)
    for s, primo in (('oggi', 'rm-adesso'), ('studio', 'rm-giorni'), ('cal', 'rm-mese'), ('wind', 'rm-campo')):
        g.evaluate("s => { RamiPezzi.metti(s, []); vai(s); }", s); g.clock.run_for(900); g.locator('.aiuto').wait_for(); i = g.locator('.aiuto').get_attribute('data-aiuto'); g.locator('.aiuto .btn').click(); ok(i == primo and g.locator('.aiuto').count() == 0, 'T5 %s: al primo uso «%s», si chiude con un tocco' % (s, primo), i)
    for s in ('oggi', 'studio', 'cal', 'wind'): g.evaluate("s => vai(s)", s); g.clock.run_for(1500); ok(g.locator('.aiuto').count() == 0, 'T5 %s: alla seconda visita nessun fumetto' % s, g.locator('.aiuto').all_inner_texts())
    # T9 un avviso su dati o accesso resta a vista (AV1 di D): nella pagina di prova il suggerimento dell'ingranaggio lo copriva (27/12)
    g = pagina(auto=True); g.evaluate(RAMI, True); g.wait_for_function(PRONTI); DRIVE = "([s, m, via]) => { Object.assign(Drive.stato, { sync: s, messaggio: m }); RamiPezzi.metti('oggi', via); vai('oggi'); Rami.punto(); return !!document.querySelector('main .rm-drive'); }"
    for via in ([], ['oggi']):
        c = g.evaluate(DRIVE, ['attesa', 'Tocca per accedere di nuovo a Google.', via]); g.clock.run_for(3000); ok(c and g.locator('.aiuto').count() == 0, 'T9 %s: con l’avviso di Drive nessun suggerimento sopra' % (via or 'Home'), [c, g.locator('.aiuto').all_inner_texts()])
    c = g.evaluate(DRIVE, ['ok', '', []]); g.clock.run_for(900); g.locator('.aiuto').wait_for(); ok(not c and g.locator('.aiuto').get_attribute('data-aiuto') == 'rm-adesso', 'T9 rientrati in Drive, il suggerimento arriva')
    # T8
    g = pagina(senza=True); g.evaluate(RAMI, True); g.wait_for_selector('main .rm'); r = leggi(LUNGO); ok(all(LUNGO in x for x in r) and g.evaluate("async () => { await new Promise(r => conAiuti(r)); return Aiuti.voci() === Aiuti.ELENCO; }"), 'T8 senza il pezzo: i testi di oggi, mai un vuoto', r)
    b.close()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err), *err[-3:]); srv.shutdown(); raise SystemExit(1 if err else 0)
