"""N59 (26/12/2026, sì dell'utente allo schizzo): Impostazioni a mappa (07-rami9zimpostazioni.ts), dietro l'interruttore. Dati e chiave finti. Tabella: docs/scouting/un-solo-cervello/23-impostazioni.md
- I1 ogni comando delle quattro pagine di oggi si raggiunge toccando i tasti nuovi, tranne i tre doppioni; I2 una riga che nessuno conosce si vede in fondo al suo ramo;
- I3 i comandi spostati salvano davvero, e ancora dopo un ridisegno e una sincronizzazione; I4 tema e colore; I5 AI: spesa, tetto, senza chiave;
- I6 Drive: salvato, da salvare, accesso perso; «Sincronizza ora» ed «Esci» sono quelli di oggi; I7 chi chiede una sezione da fuori arriva nel suo ramo; freccia, Indietro, ingranaggio, fuoco;
- I12 «Barra e vista iniziale»: ogni scelta ha un effetto che si vede; I14 «Tipo di materia» con materie proprie; I13 nascosto Calendario, i promemoria si contano e si aprono dall'ingranaggio;
- I11 gli stili nuovi non toccano le altre aree; I8 radici: guida, problemi, versione, layout di prima; I9 misure e al più 7 righe; I10 spento: il pezzo non si scarica."""
import sys
from collections import Counter
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete, attesa
from comune_rami import Raccolta, con_lato, di_lato
srv, BASE = servi(); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
    if not c: err.append(m)
DUE = "() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r())))"
# il nome di un comando, com'è detto a voce: etichetta, riga che lo contiene, testo
NOMI = """window.NOMI = q => [...document.querySelectorAll(q)].flatMap(r => [...r.querySelectorAll('button, input:not([type=file]), select, textarea, summary')]).filter(e => !e.hidden && !e.closest('.rm-tema ~ *:not(*)')).map(e =>
  (e.getAttribute('aria-label') || (e.matches('button, summary') ? '' : e.closest('.riga, .widget-riga')?.querySelector('.riga-eti, .nome')?.textContent) || (e.querySelector?.(':scope > span > b') || e).textContent || e.placeholder || e.className).replace(/\\s+/g, ' ').trim()).filter(Boolean);"""
TUTTO = """async () => { const k = ymd(oggi()), i = imp(); Object.assign(i, { ntfy: true, ntfyTopic: 'codice-finto', ntfyTitoli: true, gcal: true, gcalStudio: true }); Stato.salva(i, true); await Stato.scritto(); }"""
# nome di oggi → nome nel layout nuovo, solo dove cambia
CAMBIA = {'Barra e vista iniziale': 'Barra e vista iniziale', 'Tema': 'Automatico', 'Colore accento': 'Petrolio', 'Dimensione testo': 'Dimensione del testo: più', 'Scegli': 'Metodi di studio', 'Compila': 'Sonno, orari e pause', 'Importa .imcpack': 'Importa un pacchetto', 'Riapri configurazione iniziale': 'Riapri configurazione iniziale',
          'Mascotte assistente': 'Mascotte assistente', 'Avviso dalla': 'Avviso se ripeti un errore', 'Importa .ics': 'Importa un calendario', 'Esporta .ics': 'Esporta il calendario', 'Tetto di spesa giornaliero in dollari': 'Tetto al giorno ($)',
          'Suoni e voce': 'Suoni e voce', 'Avanzate': 'Avanzate', 'Tipo di materia': 'Tipo di materia', 'Chiavi gratuite': 'Chiavi gratuite', 'Problemi tecnici': 'Problemi tecnici'}
TITOLI = ('Spiegazioni AI', 'Claude (Anthropic)')   # i titoli delle parti che oggi si piegano: qui sono pagine
# il foglio di oggi si apre dopo il tocco: qui conta solo il suo pulsante, il contenuto lo prova I12
DOPPI = ('Il tuo Wind', 'Carattere di Wind', '＋ Crea piano')
MALE = con_lato("""() => { const o = [], v = e => { const b = e.getBoundingClientRect(); return b.width && b.height ? b : null; }, m = document.querySelector('main');
  for (const e of document.querySelectorAll('.rm-im :is(button, .riga, .widget-riga, summary, select, textarea, input:not([type=checkbox]), .interruttore input, label:not(.interruttore):has([type=checkbox])), .testata button')) { const b = v(e); if (b && (b.width < 43.5 || b.height < 43.5)) o.push('piccolo ' + (e.innerText || e.ariaLabel || e.className || e.type || "").slice(0, 24) + " " + Math.round(b.width) + 'x' + Math.round(b.height)); }
  for (const e of document.querySelectorAll('.rm-im *, .testata *')) { const b = v(e); if (b && (b.right > innerWidth + 1 || b.left < -1)) o.push('fuori ' + e.className + ' ' + e.textContent.slice(0, 20)); }
  for (const e of document.querySelectorAll('.rm-im :is(b, small, h2, output, .riga-eti, .nome, .rm-tema button, .rm-radici button)')) if (e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display !== 'inline') o.push('tagliato ' + e.textContent.slice(0, 24));
  for (const l of document.querySelectorAll('.rm-il')) { const f = [...l.children].filter(v); f.slice(1).forEach((e, i) => { if (v(e).top < v(f[i]).bottom - 1) o.push('sovrapposto ' + e.textContent.slice(0, 20)); }); }
  // dentro una riga l'etichetta e il suo comando non si toccano; nella mappa e in testata le parole non si spezzano
  const R = e => { const g = document.createRange(); g.selectNodeContents(e); return g; };
  for (const e of document.querySelectorAll('.rm-il :is(.riga-eti, .nome)')) { const t = R(e).getBoundingClientRect(), c = e.nextElementSibling && v(e.nextElementSibling); if (c && t.right > c.left + 1 && t.bottom > c.top + 1 && t.top < c.bottom - 1) o.push('coperto ' + e.textContent.slice(0, 24)); }
  for (const e of document.querySelectorAll('.rm-im :is(.rm-b b, .rm-b small, .rm-k), .testata h1')) for (const n of [...e.childNodes].filter(n => n.nodeType === 3)) for (const w of n.data.matchAll(/[^ ]+/g)) { const g = document.createRange(); g.setStart(n, w.index); g.setEnd(n, w.index + w[0].length); if (new Set([...g.getClientRects()].map(r => Math.round(r.top))).size > 1) o.push('spezzato ' + w[0]); }
  for (const e of document.querySelectorAll('.rm-tema button')) { const g = R(e.lastChild).getBoundingClientRect(), b = v(e); if (b && (g.left < b.left + 1 || g.right > b.right - 1)) o.push('al bordo ' + e.textContent); }
  return o; }""")
with sync_playwright() as p:
    b = p.chromium.launch()
    def apri(acceso=True, w=360, hh=780, chiave=True, ruolo='ospite'):
        c = b.new_context(bypass_csp=True, viewport={'width': w, 'height': hh}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(c, forza=True)
        c.add_init_script(NOMI + "localStorage.setItem('imc-mascotte', '1');" + ("localStorage.setItem('imc-rami', '1');" if acceso else '') + ("localStorage.setItem('imc-claude-chiave', 'sk-ant-finta');" if chiave else ''))
        g = c.new_page(); g.set_default_timeout(9000); g.chiesti = []; g.on('request', lambda r: g.chiesti.append(r.url.split('/')[-1].split('?')[0])); g.on('pageerror', lambda e: ok(False, 'nessun errore di pagina', str(e)))
        g.goto(ruolo_url(BASE + 'index.html', ruolo)); g.wait_for_selector('.rm-ing' if acceso else '.tabbar'); return g
    via = lambda g: g.evaluate('() => RamiPezzi.via().join("/")')
    def ing(g): g.click('.rm-ing'); g.wait_for_selector('.rm-im .rm-tema')
    def entra(g, *t):
        """Tocca una voce dopo l'altra, dalla mappa."""
        ing(g)
        for x in t: g.locator('.rm-im .rm-apri, .rm-im .rm-rg').filter(has=g.locator('.rm-k, :scope > span > b', has_text=x)).first.click(); g.wait_for_function("x => document.querySelector('.rm-it h2')?.textContent === x", arg=x)
        g.evaluate(DUE)
    # ogni livello raggiunto coi tocchi: dalla mappa si apre tutto ciò che cambia livello
    def gira(g):
        visti, coda = {}, [[]]; ing(g); visti[''] = g.evaluate("() => NOMI('.rm-im')")
        rami = g.evaluate("() => [...document.querySelectorAll('.rm-im .rm-b .rm-k')].map(e => e.textContent)"); coda = [[r] for r in rami]
        while coda:
            t = coda.pop(0); entra(g, *t); g.wait_for_function("() => !document.querySelector('.rm-im .scheletro')"); g.evaluate(DUE); visti['/'.join(t)] = g.evaluate("() => NOMI('.rm-im')")
            for n in g.evaluate("() => { const LIV = new Set(['Barra e vista iniziale','Profilo','Tipo di materia','Avanzate','Chiave Claude','Aggiungi una chiave Claude','Chiavi gratuite','Che cosa ha imparato','Avvisi sul telefono','Categorie','Google Calendar','Che cosa ricevere','Orari e silenzio','Categorie private','Collega il telefono','Categorie da copiare','Google Drive','Spazio sul dispositivo','Copie di sicurezza']); return [...document.querySelectorAll('.rm-il > .rm-rg b')].map(e => e.textContent).filter(x => LIV.has(x)); }"): coda.append([*t, n]) if n != 'Aggiungi una chiave Claude' else None
        return visti
    # ---------- I1, I10: chi è ospite e chi ha l'app per sé hanno comandi diversi ----------
    for ruolo in ('owner', 'ospite'):
        g = apri(False, ruolo=ruolo); g.evaluate(TUTTO); vecchi = []
        for s in ('aspetto', 'studio', 'calendario', 'dati'):
            g.evaluate("s => { UI.altroSez = s; vai('altro'); }", s); g.wait_for_selector({'aspetto': '[data-layout]', 'studio': '.chiave-claude', 'calendario': '.cat-voce', 'dati': '.spazio'}[s], state='attached'); g.evaluate(DUE); vecchi += g.evaluate("() => NOMI('main .pagina')")
        ok(not any('impostazioni-rami' in x for x in g.chiesti) and not g.locator('.rm-im').count(), 'I10 spento: il pezzo nuovo non si scarica e le pagine sono quelle di oggi', g.chiesti); g.context.close()
        g = apri(ruolo=ruolo); g.evaluate(TUTTO); visti = gira(g); nuovi = [x for l in visti.values() for x in l]
        # contati, non solo cercati: «Salva», «Prova» e «Studio di oggi» sono più d'uno
        nomi = Counter(next((v for k, v in CAMBIA.items() if n.startswith(k)), n) for n in vecchi if not n.startswith(DOPPI + TITOLI))
        persi = [(n, k, sum(x.startswith(n) for x in nuovi)) for n, k in nomi.items() if sum(x.startswith(n) for x in nuovi) < k]; ok(len(vecchi) > 60 and len(visti) >= 20 and not persi, 'I1 %s: i %d comandi di oggi sono tutti nei %d livelli nuovi, raggiunti coi tocchi' % (ruolo, len(vecchi), len(visti)), persi)
        ok(sum(n.startswith(DOPPI) for n in vecchi) == 3 and not [n for n in nuovi if n.startswith(DOPPI)], 'I1 i tre doppioni stanno solo dove si usano', [n for n in nuovi if n.startswith(DOPPI)])
    if '-v' in sys.argv: print(vecchi); print(visti)
    # ---------- I2 ----------
    g.evaluate("""() => { const a = window.sezioneStudio, c = window.sezioneCalendari; window.__a = a; window.__c = c;
      window.sezioneStudio = s => { const x = a(s); x.append(riga('Impostazione di domani', h('input', { type: 'checkbox' }))); return x; }; window.sezioneCalendari = s => { const x = c(s); x.append(rigaSi('Avviso di domani', false, () => { window.__toccato = 1; })); return x; }; }""")
    entra(g, 'Studio'); f1 = g.locator('.rm-im .rm-il').last.inner_text(); entra(g, 'Calendario e avvisi'); f2 = g.locator('.rm-im .rm-il').last; g.locator('[aria-label="Avviso di domani"]').click()
    ok('Impostazione di domani' in f1 and 'Avviso di domani' in f2.inner_text() and g.evaluate('() => window.__toccato') == 1, 'I2 una riga che nessuno conosce si vede in fondo al suo ramo, e funziona', [f1, f2.inner_text()]); g.evaluate("() => { sezioneStudio = __a; sezioneCalendari = __c; }")
    # ---------- I11: gli stili di un'area non toccano le altre (nella prima foto il Calendario era rotto dopo aver aperto le Impostazioni) ----------
    q = apri(); q.evaluate("async () => { const g = ymd(oggi()); Stato.salva({ id: 'ev-1', type: 'evento', updatedAt: 0, titolo: 'Visita', inizio: g + 'T10:00', fine: g + 'T11:00', tuttoIlGiorno: false, categoriaId: '' }, true); Stato.salva({ id: 'ta-1', type: 'task', updatedAt: 0, titolo: 'Pagare la rata', scadenza: g, priorita: 0, fatto: false }, true); await Stato.scritto(); }")
    AREE = "async () => { const o = {}; for (const s of ['oggi', 'cal', 'studio', 'biblioteca', 'wind']) { vai(s); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); o[s] = [...document.querySelectorAll('main *, .testata *')].map(e => { const b = e.getBoundingClientRect(); return e.className + ' ' + [b.left, b.top, b.width, b.height].map(Math.round); }); } return o; }"
    MIA = "async () => { vai('altro'); const o = []; for (const l of [[], ['asp'], ['studio'], ['cal', 'avv'], ['dati']]) { RamiPezzi.vaiA(l); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); o.push([...document.querySelectorAll('.rm-im *')].map(e => { const b = e.getBoundingClientRect(); return e.className + ' ' + [b.left, b.top, b.width].map(Math.round); })); } return o; }"
    ing(q); q.evaluate(MIA); a0 = q.evaluate(MIA)
    for s in ('oggi', 'cal', 'studio', 'biblioteca', 'wind'): q.evaluate("s => vai(s)", s); q.wait_for_function("() => !!document.querySelector('.rm') && !document.querySelector('main .scheletro')")
    q.evaluate(AREE); d0 = q.evaluate(AREE); ing(q); q.evaluate("() => RamiPezzi.vaiA(['asp'])"); q.evaluate(DUE); d1 = q.evaluate(AREE); m = {s: [x for x in zip(d0[s], d1[s]) if x[0] != x[1]][:2] for s in d0 if d0[s] != d1[s]}
    ok(all(len(v) > 15 for v in d0.values()) and not m, 'I11 aperte le Impostazioni, le altre cinque aree restano identiche al pixel', [m, {s: len(v) for s, v in d0.items()}])
    a1 = q.evaluate(MIA); ok(all(len(x) > 7 for x in a0) and a0 == a1, 'I11 e aperte tutte le aree, le Impostazioni restano identiche', [[y for y in zip(x, z) if y[0] != y[1]][:2] for x, z in zip(a0, a1)] + [len(x) for x in a0]); q.context.close()
    # ---------- I3 ----------
    imp = lambda k: g.evaluate('k => imp()[k]', k); piu = lambda t, v='più': g.locator('[aria-label="%s: %s"]' % (t, v)).click()
    entra(g, 'Studio'); r0 = imp('ripassoMinuti') or 30; piu('Ripassi al giorno'); a = imp('ripassoMinuti'); g.evaluate("() => disegna()"); piu('Ripassi al giorno'); b1 = imp('ripassoMinuti')
    g.evaluate("() => { Drive.stato.sync = 'incorso'; disegnaDaDati(); Drive.stato.sync = 'spento'; disegnaDaDati(); }"); piu('Ripassi al giorno', 'meno'); c1 = imp('ripassoMinuti')
    ok([a, b1, c1] == [r0 + 5, r0 + 10, r0 + 5] and g.input_value('[aria-label="Ripassi al giorno"]') == str(r0 + 5), 'I3 meno e più salvano, anche dopo un ridisegno e una sincronizzazione', [r0, a, b1, c1])
    ok(g.evaluate("() => document.activeElement.getAttribute('aria-label')") == 'Ripassi al giorno: meno', 'I3 il fuoco resta sul tasto toccato', g.evaluate("() => document.activeElement.outerHTML.slice(0, 90)"))
    g.fill('[aria-label="Soglia «da rifare»"]', '400'); g.keyboard.press('Tab'); ok(imp('sogliaErrori') == 100, 'I3 il numero scritto a mano passa dai limiti di oggi', imp('sogliaErrori'))
    g.locator('[aria-label="Modalità esame"]').click(); e = imp('modoEsame'); g.locator('[aria-label="Modalità esame"]').click(); ok([e, imp('modoEsame')] == ['no', 'auto'], 'I3 Modalità esame', [e, imp('modoEsame')])
    g.locator('.rm-rg', has_text='Metodi di studio').click(); ok(attesa(g.wait_for_selector, 'dialog[open]'), 'I3 Metodi apre il foglio di oggi'); g.keyboard.press('Escape'); g.wait_for_function("() => !document.querySelector('dialog[open]')")
    entra(g, 'Aspetto'); piu('Dimensione del testo'); s1 = imp('scala'); piu('Dimensione del testo', 'meno'); ok([s1, imp('scala')] == [1.1, 1], 'I3 Dimensione del testo', [s1, imp('scala')])
    g.locator('[aria-label="Animazioni"]').click(); ok(imp('animazioni') == 'no' and not g.locator('[aria-label="Animazioni"]').is_checked(), 'I3 Animazioni', imp('animazioni'))
    g.locator('.widget-riga', has_text='Wind nella barra').locator('input').click(); ok(attesa(g.wait_for_function, "() => localStorage.getItem('imc-mascotte') === '0' && !document.querySelector('.rm-wind')", timeout=5000), 'I3 Wind nella barra: spento, esce dalla barra')
    g.locator('.widget-riga', has_text='Wind nella barra').locator('input').click(); ok(attesa(g.wait_for_selector, '.rm-wind', timeout=5000), 'I3 e riacceso ci torna')
    for t, q in (('Suoni e voce', 'Velocità della voce'),):
        g.locator('.rm-rg', has_text=t).click(); ok(attesa(g.wait_for_selector, 'dialog[open] .riga:has-text("%s")' % q), 'I3 «%s» apre il foglio di oggi' % t); g.keyboard.press('Escape'); g.wait_for_function("() => !document.querySelector('dialog[open]')")
    entra(g, 'Calendario e avvisi', 'Avvisi sul telefono', 'Che cosa ricevere'); g.locator('[aria-label="Ripasso prima di dormire"]').click(); ok(g.evaluate("() => imp().ntfyTipi.sera === false && imp().ntfyTipi.studio !== false"), 'I3 un tipo di avviso si spegne da solo', g.evaluate('() => imp().ntfyTipi'))
    entra(g, 'Calendario e avvisi', 'Categorie'); g.locator('.cat-voce').first.click(); ok(attesa(g.wait_for_selector, 'dialog[open] .riga:has-text("Colore")'), 'I3 una categoria apre il suo foglio'); g.keyboard.press('Escape'); g.wait_for_function("() => !document.querySelector('dialog[open]')")
    entra(g, 'Calendario e avvisi'); 
    with g.expect_file_chooser() as fc: g.locator('.rm-rg', has_text='Importa un calendario').click()
    ok(fc.value.is_multiple(), 'I3 Importa un calendario apre la scelta dei file')
    entra(g, 'Dati e copie', 'Copie di sicurezza'); g.locator('.importa-btn').click(); g.wait_for_selector('.tendina-menu'); y = g.evaluate("() => { const m = document.querySelector('.tendina-menu').getBoundingClientRect(), b = document.querySelector('.importa-btn').getBoundingClientRect(); return [m.left >= 0 && m.right <= innerWidth, Math.min(Math.abs(m.top - b.bottom), Math.abs(b.top - m.bottom)), [...document.querySelectorAll('.tendina-menu [role=menuitem]')].map(e => e.textContent)]; }")
    ok(y[0] and y[1] < 24 and y[2] == ['Da un backup', 'Prendi da Claude'], 'I3 «Importa backup» apre il suo menu accanto al tasto', y); g.keyboard.press('Escape'); g.wait_for_function("() => !document.querySelector('.tendina-menu')")
    entra(g, 'Dati e copie'); g.wait_for_selector('.rm-il .interruttore [aria-label^="Carica le reg"]'); g.locator('[aria-label^="Carica le reg"]').click(); ok(g.evaluate('() => imp().audioSuDrive') is False, 'I3 Registrazioni su Drive'); ok('Usati' in g.locator('.rm-rg', has_text='Spazio sul dispositivo').inner_text(), 'I3 lo spazio dice quanto è usato')
    # ---------- I14: «Tipo di materia» con materie proprie (richiesta di D): c'è solo se ce ne sono, e fa lo stesso di oggi ----------
    CREA = "async () => { for (const [k, n] of [['RUSS', 'Letteratura russa'], ['LUNGA', 'Laboratorio di neuropsicofarmacologia clinica e sperimentale']]) await Stato.salva({ id: 'mat-' + k, type: 'materia', updatedAt: 1, codice: k, nome: n, colore: '#123456' }); }"
    TIPO = "() => [...document.querySelectorAll('.rm-im .riga, #sez-materie .riga')].filter(r => /russa|neuropsico/.test(r.textContent)).map(r => [r.querySelector('.riga-eti').textContent, r.querySelector('select').value, r.querySelector('select').options.length])"
    q = apri(); entra(q, 'Studio'); vuoto = q.locator('.rm-im .rm-rg', has_text='Tipo di materia').count(); q.evaluate(CREA); entra(q, 'Studio'); t = q.locator('.rm-im .rm-rg', has_text='Tipo di materia').inner_text(); entra(q, 'Studio', 'Tipo di materia'); a = q.evaluate(TIPO)
    o = apri(False); o.evaluate(CREA); o.evaluate("() => { UI.altroSez = 'studio'; vai('altro'); }"); o.wait_for_selector('.set-piega #sez-materie, #sez-materie .set-piega', state='attached'); a0 = o.evaluate(TIPO)   # 27/12: le pieghe arrivano con set-pilota.js; prima di loro la riga si vede, poi finisce in una piega chiusa
    ok(vuoto == 0 and '2 materie' in t and len(a) == 2 and a == a0, 'I14 senza materie la voce non c’è; con due, gli stessi nomi, valori e scelte di oggi', [vuoto, t, a, a0])
    for x in (q, o):
        x.evaluate("() => { const s = [...document.querySelectorAll('.riga')].find(r => /russa/.test(r.textContent)).querySelector('select'); s.closest('details')?.setAttribute('open', ''); s.id = 'prova14'; window.__v = [...s.options].map(x => x.value).find(x => x !== s.value); }"); x.select_option('#prova14', x.evaluate('() => __v'))
    f = [x.evaluate("() => { const r = Stato.prendi('mat-RUSS'); return [r.archetipo === __v, r.nome, Stato.prendi('mat-LUNGA').archetipo || '', Dominio.archetipoMateria('RUSS') === __v]; }") for x in (q, o)]; q.evaluate('() => Stato.scritto()'); q.reload(); q.wait_for_selector('.rm-ing'); entra(q, 'Studio', 'Tipo di materia'); d = q.evaluate(TIPO); male = []
    ok(f[0] == f[1] == [True, 'Letteratura russa', '', True] and sum(x != y for x, y in zip(a, d)) == 1, 'I14 cambiata una, resta cambiata dopo la riapertura, e l’altra no: come oggi', [f, a, d])
    for w, sc in ((320, 1.25), (360, 1), (360, 1.5), (820, 1)):
        q.set_viewport_size({'width': w, 'height': 780}); q.evaluate("s => { Stato.salva({ ...imp(), scala: s }); applicaTema(); vai('altro'); RamiPezzi.vaiA(['studio', 'mat']); }", sc); q.evaluate(DUE); male += ['%d x%s %s' % (w, sc, z) for z in q.evaluate(MALE)]
    ok(not male, 'I14 nomi lunghi: niente tagliato, coperto o piccolo a 320, 360 e 820 px', male[:6]); q.context.close(); o.context.close()
    # ---------- I12: la pagina «Barra e vista iniziale» dice la barra che c'è, e ogni scelta ha un effetto che si vede ----------
    BARRA = "() => [...document.querySelectorAll('.tabbar .tab-eti')].map(e => e.textContent)"; q = apri(); entra(q, 'Aspetto', 'Barra e vista iniziale'); t = q.inner_text('.rm-im'); v = {}
    for n in ('Calendario', 'Studio', 'Biblioteca'): q.locator('[aria-label="%s"][type=checkbox]' % n).click(); v[n] = q.evaluate(BARRA); q.locator('[aria-label="%s"][type=checkbox]' % n).click()
    ok(not any(x in t for x in ('Altro', 'Oggi', 'Agenda', 'Giorno')) and all(n not in x for n, x in v.items()) and q.evaluate(BARRA) == ['Home', 'Calendario', 'Studio', 'Biblioteca', 'Wind'], 'I12 tre voci della barra si tolgono e tornano; nessun nome della barra di prima', [t, v, q.evaluate(BARRA)])
    q.locator('[aria-label="Appunti"][type=checkbox]').click(); q.locator('.tabbar button', has_text='Studio').click(); q.locator('.rm .rm-apri, .rm-radici button', has_text='Materiali').first.click(); q.wait_for_function("() => document.querySelector('.testata h1').textContent === 'Materiali'"); ok(not q.locator('.rm-b', has_text='Appunti e mappe').count() and q.evaluate("() => imp().tabNascoste").count('appunti') == 1, 'I12 «Appunti» li toglie da Studio, dove stanno adesso')
    entra(q, 'Aspetto', 'Barra e vista iniziale'); q.set_viewport_size({'width': 1180, 'height': 820}); q.evaluate(DUE); LATO = "() => { const b = document.querySelector('.tabbar').getBoundingClientRect(); return b.height > b.width; }"; a = q.evaluate(LATO); q.locator('.riga', has_text='Barra su PC').locator('select').select_option('basso'); q.evaluate(DUE); ok(a and not q.evaluate(LATO), 'I12 barra su PC: laterale o in basso'); q.set_viewport_size({'width': 360, 'height': 780})
    q.evaluate("() => Stato.salva({ id: 'ev-1', type: 'evento', updatedAt: 0, titolo: 'Visita', inizio: ymd(oggi()) + 'T10:00', fine: ymd(oggi()) + 'T11:00', tuttoIlGiorno: false, categoriaId: '' })")   # senza dati Home è «Inizia in 3 passi»
    def parte(): q.evaluate("() => Stato.scritto()"); q.reload(); q.wait_for_selector('.rm-ing'); q.wait_for_function("() => !!document.querySelector('main .rm')"); return [q.inner_text('.testata h1'), q.evaluate("() => UI.scheda === 'cal' ? UI.vista : ''"), q.evaluate("() => imp().vistaIniziale")]
    v = []
    for x in ('settimana', 'mese', 'oggi'): entra(q, 'Aspetto', 'Barra e vista iniziale'); q.locator('.riga', has_text='si apre su').locator('select').select_option(x); v.append(parte())
    ok(v == [['Calendario', 'settimana', 'settimana'], ['Calendario', 'mese', 'mese'], ['Home', '', 'oggi']], 'I12 l’app si apre dove si sceglie', v); v = []
    for x in ('agenda', 'giorno'): q.evaluate("x => Stato.salva({ ...imp(), vistaIniziale: x })", x); y = parte(); entra(q, 'Aspetto', 'Barra e vista iniziale'); v.append(y + [q.locator('.riga', has_text='si apre su').locator('select').input_value(), q.evaluate("() => imp().vistaIniziale")])
    ok(v == [['Calendario', 'mese', x, 'mese', x] for x in ('agenda', 'giorno')], 'I12 chi aveva scelto Agenda o Giorno si apre sul Mese; la scelta salvata resta, per il layout di prima', v); q.context.close()
    q = apri(); a = q.evaluate(BARRA); q.evaluate("() => Stato.salva({ ...imp(), tabNascoste: ['cal', 'studio', 'biblioteca', 'appunti'] })"); entra(q, 'Aspetto'); q.locator('.widget-riga', has_text='Wind nella barra').locator('input').click(); r = attesa(q.wait_for_selector, 'text=Si riaccende da Impostazioni › Aspetto', timeout=5000); q.wait_for_function("() => !document.querySelector('.rm-wind')"); n = q.evaluate(BARRA); q.locator('.tabbar button', has_text='Home').click()
    entra(q, 'Aspetto', 'Barra e vista iniziale'); [q.locator('[aria-label="%s"][type=checkbox]' % x).click() for x in ('Calendario', 'Studio', 'Biblioteca', 'Appunti')]; entra(q, 'Aspetto'); q.locator('.widget-riga', has_text='Wind nella barra').locator('input').click(); ok(a == ['Home', 'Calendario', 'Studio', 'Biblioteca', 'Wind'] and r and n == ['Home'] and attesa(q.wait_for_selector, '.rm-wind', timeout=5000) and q.evaluate(BARRA) == a, 'I12 dispositivo nuovo: cinque voci; nascoste tutte restano Home e l’ingranaggio, e da lì tornano; spento Wind, l’app dice dove riaccenderlo', [a, r, n, q.evaluate(BARRA)]); q.context.close()
    # ---------- I13: nascosto Calendario, i promemoria si contano e si raggiungono dall'ingranaggio; rimesso, tutto torna com'era ----------
    q = apri(); q.evaluate("""() => { const g = n => ymd(new Date(oggi().getTime() + n * 864e5)); [['Bolletta scaduta', -3], ['Libretto di oggi', 0], ['Visita futura', 9]].forEach(([titolo, n], i) => Stato.salva({ id: 'tk-' + i, type: 'task', updatedAt: 0, titolo, priorita: 0, fatto: false, scadenza: g(n) })); }""")
    COM = "() => [document.querySelector('.tabbar .badge')?.textContent || '', document.querySelector('.rm-ing .badge')?.textContent || '', document.querySelector('.rm-ing').getAttribute('aria-label')]"
    def righe(): entra(q, 'Calendario e avvisi'); return [x for x in q.locator('.rm-im .rm-rg').all_inner_texts() if x.startswith('Promemoria')]
    def cal(): entra(q, 'Aspetto', 'Barra e vista iniziale'); q.locator('[aria-label="Calendario"][type=checkbox]').click(); q.evaluate(DUE); return q.evaluate(COM)
    q.evaluate(DUE); a = [q.evaluate(COM), righe()]; v = [cal()]; ing(q); v.append(q.locator('.rm-b', has_text='Calendario e avvisi').inner_text().split('\n')[-1]); v.append(righe())
    ok(a == [['2', '', 'Impostazioni'], []] and v == [['', '2', 'Impostazioni, 2 promemoria'], '2 da fare', ['Promemoria\n2 tra oggi e scaduti']], 'I13 nascosto Calendario il numero passa sull’ingranaggio, detto a voce, e la mappa dice dove sono', [a, v])
    m = []
    for z in (1.5, 1): q.evaluate("z => { Stato.salva({ ...imp(), scala: z }); applicaTema(); vai('altro'); RamiPezzi.vaiA([]); }", z); q.evaluate(DUE); m += q.evaluate(MALE); q.evaluate("() => RamiPezzi.vaiA(['cal'])"); q.evaluate(DUE); m += q.evaluate(MALE)
    ok(not m, 'I13 anche a testo 150% niente è spezzato, tagliato o fuori', m)
    q.locator('.rm-im .rm-rg', has_text='Promemoria').click(); q.wait_for_selector('.voce-lista.task'); t = q.inner_text('main'); q.locator('.voce-lista.task', has_text='Bolletta scaduta').locator('.spunta').click(); r = attesa(q.wait_for_function, "() => document.querySelector('.rm-ing .badge')?.textContent === '1'", timeout=5000)
    q.locator('.testata .indietro').click(); ok('Bolletta scaduta' in t and 'Libretto di oggi' in t and r and attesa(q.wait_for_selector, '.rm-im', timeout=5000), 'I13 da lì si apre l’elenco vero, la spunta fa calare il numero, Indietro torna alle Impostazioni', [t[:300], r])
    q.evaluate("() => Stato.salva({ ...Stato.tutti('task').find(t => t.id === 'tk-1'), fatto: true })"); q.evaluate(DUE); v = [q.evaluate(COM), righe()]; ok(v == [['', '', 'Impostazioni'], ['Promemoria\nNiente per oggi']], 'I13 a zero il numero sparisce, la riga resta', v)
    q.evaluate("() => Stato.salva({ ...Stato.tutti('task').find(t => t.id === 'tk-1'), fatto: false })"); v = [cal(), righe()]; ok(v == [['1', '', 'Impostazioni'], []], 'I13 rimesso Calendario il numero torna lì e la riga se ne va', v); q.context.close()
    # ---------- I4 ----------
    ing(g); T = "() => [imp().tema, document.documentElement.dataset.tema, document.querySelector('.rm-tema [aria-checked=true]').textContent]"
    v = []
    for t in ('Scuro', 'Chiaro', 'Automatico'): g.locator('.rm-tema button', has_text=t).click(); v.append(g.evaluate(T))
    ok(v == [['scuro', 'scuro', 'Scuro'], ['chiaro', 'chiaro', 'Chiaro'], ['auto', 'chiaro', 'Automatico']], 'I4 il tema in cima, tre tasti', v)
    entra(g, 'Aspetto'); g.locator('[aria-label="Lavanda"]').click(); ok(imp('accento') == '#a78bfa' and g.get_attribute('[aria-label="Lavanda"]', 'aria-checked') == 'true', 'I4 il colore si cambia sul posto', imp('accento')); ing(g); ok('Lavanda' in g.locator('.rm-b', has_text='Aspetto').inner_text(), 'I4 la mappa dice il colore di adesso'); entra(g, 'Aspetto'); g.locator('[aria-label="Petrolio"]').click()
    # ---------- I5 ----------
    g.evaluate("() => localStorage.setItem('imc-claude-uso', JSON.stringify({ giorno: ymd(new Date()), dollari: .5, chiamate: 3, tin: 1, tout: 1, pren: {}, lavori: { quiz: 3 } }))"); ing(g); m = g.locator('.rm-b').filter(has=g.locator('.rm-k', has_text='AI')).first.inner_text()
    entra(g, 'AI'); t = g.locator('.rm-ib').inner_text(); z = lambda: g.evaluate("() => new DOMMatrix(getComputedStyle(document.querySelector('.rm-ib .rm-barra i')).transform).a"); z0 = z(); piu('Tetto al giorno ($)'); ok('0,50 $ oggi' in m and 'Oggi hai speso 0,50 $' in t and abs(z0 - .25) < .01 and abs(z() - .5 / 2.1) < .01 and g.evaluate("() => localStorage.getItem('imc-claude-tetto')") == '2.1' and '2,10 $' in g.locator('.rm-ib').inner_text(), 'I5 la spesa di oggi in testa, il tetto si cambia lì e la barra lo segue', [m, t, z0, z()])
    g2 = apri(chiave=False); ing(g2); m = g2.locator('.rm-im').inner_text(); entra(g2, 'AI'); t = g2.locator('.rm-il').inner_text(); g2.locator('.rm-rg', has_text='Aggiungi una chiave Claude').click(); ok('Aggiungi una chiave' in m and 'Chiavi gratuite' in t and attesa(g2.wait_for_selector, '[aria-label="Chiave Claude"]') and g2.locator('[aria-label="Modello Claude"]').count() == 1, 'I5 senza chiave: si aggiunge da qui, col suo modello e il suo tetto', [m, t]); g2.context.close()
    # ---------- I6 ----------
    g.evaluate("() => { window.__n = 0; Drive.syncOra = async () => { __n++; }; Drive.login = async () => { __n += 100; }; Object.assign(Drive.stato, { email: 'finta@esempio.it', sync: 'ok', ultimoSync: Date.now() }); disegna(); }"); ing(g); a = g.locator('.rm-b.solo').inner_text(); entra(g, 'Dati e copie'); g.locator('button', has_text='Sincronizza ora').click()
    x = [a, g.evaluate('() => __n'), g.locator('.rm-ib').inner_text()]; ok('Salvato su Google Drive' in x[0] and x[1] == 1 and 'Sincronizzato' in x[2] and not g.locator('text=Cancella i dati da qui').count(), 'I6 salvato: lo dice la mappa, «Sincronizza ora» è quello di oggi', x)
    g.locator('.rm-rg', has_text='Esci da questo dispositivo').click(); ok(attesa(g.wait_for_selector, 'text=Esci e cancella i dati da qui') and g.locator('text=Esci soltanto').count() == 1, 'I6 «Esci» fa la domanda di oggi'); g.keyboard.press('Escape'); g.wait_for_function("() => !document.querySelector('dialog[open]')")
    entra(g, 'Dati e copie', 'Google Drive'); t = g.locator('.rm-im').inner_text(); ok('finta@esempio.it' in t and g.locator('[data-ponte]').count() == 1 and attesa(g.wait_for_selector, 'text=Dispositivi riconosciuti'), 'I6 account, ultimo scambio e dispositivi', t)
    g.evaluate("() => { Object.assign(Drive.stato, { sync: 'errore', messaggio: 'Accedi di nuovo' }); disegna(); }"); ing(g); a = g.locator('.rm-b.solo.tratteggio').inner_text(); entra(g, 'Dati e copie'); g.locator('.rm-ib button', has_text='Accedi').click(); ok('Accedi a Google Drive' in a and g.evaluate('() => __n') == 101, 'I6 accesso perso: la mappa lo dice a parole e il tasto fa accedere', [a, g.evaluate('() => __n')]); g.evaluate("() => { Object.assign(Drive.stato, { email: '', sync: 'spento', messaggio: '' }); disegna(); }")
    g.evaluate("() => { window.__d = Stato.daParte; window.__r = Stato.rimetti; Stato.daParte = () => [{ id: 'gu-1', type: 'evento', titolo: 'Visita guasta' }]; Stato.rimetti = async id => { window.__ri = id; }; }"); entra(g, 'Dati e copie'); g.locator('[data-da-parte] button').first.click()
    ok(g.evaluate("() => document.querySelector('.rm-it').nextElementSibling.innerText.includes('Messi da parte') && __ri === 'gu-1'"), 'I6 i dati messi da parte stanno in cima, e «Rimetti» funziona', g.inner_text('.rm-im')); g.evaluate("() => { Stato.daParte = __d; Stato.rimetti = __r; disegna(); }")
    # ---------- I7 ----------
    v = {}
    for s in ('aspetto', 'studio', 'calendario', 'dati', 'ai'): g.evaluate("s => { vai('oggi'); UI.altroSez = s; vai('altro'); }", s); v[s] = via(g)
    g.evaluate("() => { vai('cerca'); UI.altroSez = 'studio'; vai('altro'); }"); v['cerca'] = via(g); ok(v == {'aspetto': 'asp', 'studio': 'studio', 'calendario': 'cal', 'dati': 'dati', 'ai': 'ai', 'cerca': ''}, 'I7 chi chiede una sezione da fuori arriva nel suo ramo; «Studio e AI» dalla ricerca, sulla mappa', v)
    # N150: un ridisegno subito dopo l'arrivo sostituiva il titolo che aspettava il fuoco: VoiceOver diceva «Impostazioni» e non il nome del ramo
    f = [g.evaluate("async ([x, n]) => { vai('altro'); RamiPezzi.vaiA([]); RamiPezzi.vaiA([x]); for (let i = 0; i < n; i++) disegna(); await new Promise(r => setTimeout(r, 0)); return document.activeElement.tagName + ' ' + document.activeElement.textContent; }", [x, n]) for x in ('asp', 'dati') for n in (0, 1, 2)]; ok(f == ['H2 Aspetto'] * 3 + ['H2 Dati e copie'] * 3, 'I7 il fuoco va al nome del ramo anche se la schermata si ridisegna subito', f)
    entra(g, 'Calendario e avvisi', 'Avvisi sul telefono'); f = g.evaluate("() => document.activeElement.textContent"); et = g.get_attribute('.indietro', 'aria-label'); g.click('.indietro'); a = via(g); g.go_back(); g.wait_for_function("() => !RamiPezzi.via().length"); ok(f == 'Avvisi sul telefono' and et == 'Torna a Calendario e avvisi' and a == 'cal' and g.inner_text('.testata h1') == 'Impostazioni', 'I7 il fuoco va sul nome del ramo; la freccia e Indietro risalgono un livello alla volta', [f, et, a])
    entra(g, 'Studio', 'Profilo'); g.click('.rm-ing'); ok(via(g) == '' and g.locator('.rm-tema').count() == 1, 'I7 l’ingranaggio riporta alla mappa', via(g))
    # ---------- I8 ----------
    g.locator('.tabbar button', has_text='Calendario').click(); ing(g); et = g.get_attribute('.rm-radici button:has-text("Guida")', 'aria-label'); g.locator('.rm-radici button', has_text='Problemi').click(); a = attesa(g.wait_for_selector, 'dialog[open]'); g.keyboard.press('Escape'); g.wait_for_function("() => !document.querySelector('dialog[open]')")
    g.locator('.rm-radici button', has_text='Versione').click(); g.wait_for_selector('dialog[open]'); t = g.inner_text('dialog[open]'); g.keyboard.press('Escape'); g.wait_for_function("() => !document.querySelector('dialog[open]')"); ok(et == 'Guida: Calendario' and a and g.evaluate('() => VERSIONE') in t, 'I8 problemi e versione', [et, a, t])
    g.locator('.rm-radici button', has_text='Guida').click(); ok(attesa(g.wait_for_function, "() => UI.scheda === 'cal'"), 'I8 la guida torna alla schermata da cui si viene')
    # ---------- I9 ----------
    g.evaluate("() => { Stato.salva({ ...imp(), animazioni: 'si' }); }"); rac = Raccolta(MALE); LIV = ['', *g.evaluate("() => ['asp', 'asp/barra', 'studio', 'studio/prof', 'studio/mat', 'studio/reg', 'ai', 'ai/chiave', 'ai/grat', 'ai/mem', 'cal', 'cal/avv', 'cal/avv/cosa', 'cal/avv/ore', 'cal/avv/priv', 'cal/avv/tel', 'cal/cat', 'cal/goo', 'cal/goo/gcat', 'dati', 'dati/spa', 'dati/bak']")]; tante = {}
    for w, hh, tema, sc in ((320, 640, 'chiaro', 1.25), (360, 780, 'chiaro', 1), (360, 780, 'scuro', 1.5), (360, 780, 'chiaro', 1.3), (414, 896, 'chiaro', 1.3), (820, 1180, 'scuro', 1), (1180, 820, 'chiaro', 1.3)):
        g.set_viewport_size({'width': w, 'height': hh}); g.evaluate("([t, s]) => { Stato.salva({ ...imp(), tema: t, scala: s }); applicaTema(); vai('altro'); }", [tema, sc])
        for l in LIV:
            g.evaluate("l => RamiPezzi.vaiA(l ? l.split('/') : [])", l); g.evaluate(DUE); rac.guarda(g, '%d %s x%s %s' % (w, tema, sc, l))
            if w == 360 and sc == 1: tante[l] = g.evaluate("() => [...document.querySelectorAll('.rm-il')].reduce((a, l) => a + [...l.children].filter(e => e.getBoundingClientRect().height && !e.matches('.tenue')).length, 0)")
    e = rac.esito(g, 7 * len(LIV), '.rm-im button'); ok(e[0], 'I9 niente piccolo, fuori, tagliato o sovrapposto: 7 schermi per %d livelli' % len(LIV), e[1]); ok(max(tante.values()) <= 7 and max(tante.values()) > 3, 'I9 al più 7 righe per livello', tante)
    def apri_imp(l): g.evaluate("l => { vai('altro'); RamiPezzi.vaiA(l ? l.split('/') : []); }", l); g.evaluate(DUE)
    d = di_lato(g, [(l or 'mappa', lambda l=l: apri_imp(l)) for l in LIV]); ok(d[0], 'I9 la pagina non si sposta di lato; con un elemento di 2 o 20 px in più il controllo lo vede', d[1]); g.set_viewport_size({'width': 1180, 'height': 820})
    g.evaluate("() => RamiPezzi.vaiA([])"); y = g.evaluate("() => [document.querySelectorAll('.rm-du > div').length, document.querySelector('.rm-dx h2').textContent, !!document.querySelector('.indietro')]"); ok(y == [2, 'Aspetto', False], 'I9 su schermo largo mappa e ramo stanno insieme', y)
    g.locator('.rm-radici button', has_text='Layout').click(); ok(attesa(g.wait_for_function, "() => !document.querySelector('.rm-im') && !document.querySelector('.rm-ing') && localStorage.getItem('imc-rami') === null", timeout=5000), 'I8 «Layout» riporta a quello di prima')
    print('TUTTO OK' if not err else '%d FALLITI: %s' % (len(err), err)); b.close()
srv.shutdown(); sys.exit(1 if err else 0)
