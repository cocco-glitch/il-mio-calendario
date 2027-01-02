"""R1 (23/12/2026): una sola porta per i dati. Ogni record passa dallo stesso controllo di forma all'apertura, in ogni unione e a ogni salvataggio (FORMA_REC e riparaRec, 03-modello.ts).
- A: un record valido per ognuno dei tipi (forma_base.js, dati inventati); ogni campo, anche annidato, rovinato in 7 modi: nessuna schermata cade.
- B: un salvataggio con dati rotti non entra: resta la versione di prima, qui e sul disco, e lo si dice.
- C: ciò che va da parte non si perde (identico nel backup, anche dopo la riapertura senza Drive) e si dice una volta sola.
- E: ciò che la versione di prima leggeva si legge ancora (numeri al posto del testo, una voce rotta in un piano), e su disco, Drive e backup resta l'originale.
- F: la versione da parte ha la sua chiave sul disco; due salvataggi insieme, uno buono e uno rotto; campi ignorati detti e mai persi; 350 record da parte.
- D: i dati sani non cambiano di una virgola.
- PARTE=2 (forma_rami.py): il punto A col layout nuovo acceso, dentro i suoi livelli. Lì una schermata che cade non dà errore in pagina: torna quella di prima sotto la barra nuova.
Uso: python3 test/forma_dati.py"""
import glob, json, os, re
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attendi_async
QUI = os.path.dirname(os.path.abspath(__file__))
srv, base = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist')); URL = ruolo_url(base + 'index.html', 'ospite'); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
SPIA = """() => { const E = window.__E = [], r = Registro.errore, dove = e => String(e && e.stack || '').split('\\n').slice(1, 3).map(s => (s.match(/at (\\S+)/) || [])[1]).join('<');
  Registro.errore = (d, e, ...x) => { if (d !== 'dati' && d !== 'materiali') E.push(d + ': ' + ((e && e.message) || e) + ' ' + dove(e)); return r(d, e, ...x); };
  addEventListener('error', e => E.push('pagina: ' + e.message + ' ' + dove(e.error))); addEventListener('unhandledrejection', e => E.push('promessa: ' + (e.reason && e.reason.message || e.reason))); }"""
# tutte le copie rovinate insieme ai dati sani: `modo` = come si rovina ogni campo, a ogni profondità
GIRO = """async ([base, modo]) => { const E = window.__E; E.length = 0; document.querySelectorAll('.foglio-sfondo,.aiuto').forEach(x => x.remove()); const cp = x => JSON.parse(JSON.stringify(x)), VAL = { nullo: null, numero: 7, testo: 'zz', lista: [null, 7], vuota: [], oggetto: { x: 1 } }, l = cp(base); let n = 0;
  const strade = (o, via, d) => { if (!o || typeof o !== 'object') return []; const out = []; for (const k of Array.isArray(o) ? (o.length ? [0] : []) : Object.keys(o)) { if (!d && ['id', 'type', 'updatedAt'].includes(k)) continue; out.push([...via, k]); if (d < 5) out.push(...strade(o[k], [...via, k], d + 1)); } return out; };
  if (modo) for (const r of base) if (r.type !== 'impostazioni') for (const via of strade(r, [], 0)) { const c = cp(r), u = via[via.length - 1], o = via.slice(0, -1).reduce((x, k) => x[k], c); c.id = r.id + '-' + n++; if (c.contenuto && c.contenuto.id) c.contenuto.id += '-' + n; if (modo !== 'manca') o[u] = cp(VAL[modo]); else if (Array.isArray(o)) o.splice(u, 1); else delete o[u]; l.push(c); }
  Stato.rec.clear(); Stato.unisci(l); const viste = [['oggi'], ['cal', 'mese'], ['cal', 'settimana'], ['cal', 'giorno'], ['cal', 'agenda'], ['studio', 'piano'], ['studio', 'carte'], ['studio', 'errori'], ['studio', 'esami'], ['studio', 'schede'], ['studio', 'materiali'], ['progressi', 'ora'], ['progressi', 'esami'], ['biblioteca'], ['appunti'], ['task'], ['altro'], ['altro', 'aspetto'], ['altro', 'dati'], ['altro', 'studio'], ['altro', 'calendario'], ['cerca']];
  for (const [s, v] of viste) { const i = E.length; try { if (s === 'cal') vai('cal', v); else if (s === 'studio') vaiStudio(v); else { if (s === 'altro') UI.altroSez = v || null; if (s === 'progressi') UI.progVista = v; vai(s); } } catch (e) { E.push('getta: ' + e.message + ' ' + String(e.stack).split('\\n')[1]); }
    for (let k = 0; k < 2; k++) await new Promise(r => requestAnimationFrame(() => setTimeout(r))); for (let j = i; j < E.length; j++) E[j] = s + '/' + (v || '') + ' ' + E[j]; }
  return [n, [...new Set(E)]]; }"""
# 27/12 (D, N59): lo stesso giro col layout nuovo. Ogni area, ogni suo livello, ogni giorno, ogni attività coi suoi materiali; e ogni volta dev'essere rimasto il layout nuovo
RAMI = os.environ.get('PARTE') == '2'
GIRO_RAMI = GIRO[:GIRO.index('const viste = [')] + """const cose = {}, due = async () => { for (let k = 0; k < 2; k++) await new Promise(r => requestAnimationFrame(() => setTimeout(r))); }, SU = () => { localStorage.setItem('imc-rami', '1'); localStorage.removeItem('imc-rami-su'); };
  // com'erano prima di aprire qualcosa, in memoria e sul disco: guardare non deve correggere né riscrivere niente
  const ID = new Set(l.map(r => r.id)), foto = async () => { await Stato.scritto(); return [Stato.esportaTutto(), await DB.apri()].map(x => JSON.stringify(x.filter(r => (ID.has(r.id) || r.type === 'parte') && r.type !== 'impostazioni').sort((a, b) => a.id < b.id ? -1 : 1))); }, era = await foto();
  const visto = async (nome, f, tipo = nome) => { SU(); const i = E.length; try { f(); } catch (e) { E.push('getta: ' + e.message + ' ' + String(e.stack).split('\\n')[1]); } await due(); cose[tipo] = (cose[tipo] || 0) + 1;
    if (!document.querySelector('.rm-ing') || !document.querySelector('main .rm, main .rm-bi')) E.push('è tornata la schermata di prima'); for (let j = i; j < E.length; j++) E[j] = nome + ' ' + E[j]; };
  const liv = (s, id, tipo) => visto(s + ' › ' + id, () => { UI.scheda = s; RamiPezzi.metti(s, id ? [id] : []); if (s === 'studio') { UI.studioVista = 'piano'; UI.pianoScorso = true; UI.studioSub = null; } disegna(); }, tipo);
  // senza disegnare la pagina intera: le attività sono centinaia. Un livello che non c'è è null, uno che cade è un errore
  const muto = (tipo, nome, f) => { cose[tipo] = (cose[tipo] || 0) + 1; try { const l = f(); if (l) RamiPezzi.pagina(l, ['Prova']); } catch (e) { E.push(nome + ' getta: ' + e.message + ' ' + String(e.stack).split('\\n').slice(1, 4).map(s => (s.match(/at (\\S+)/) || [])[1]).join('<')); } };
  for (const l of ['', 'adesso', 'oggi', 'esame', 'scaduti', 'indietro', 'ripassi']) await liv('oggi', l);
  for (const l of ['', 'piano', 'tutto', 'ricalcola', 'comevai', 'gestisci', 'materie', 'ripassa', 'materiali', 'crea', 't|lez', 't|']) await liv('studio', l);
  for (const v of ['mese', 'settimana']) await visto('cal › ' + v, () => { RamiPezzi.metti('cal', []); vai('cal', v); });
  await visto('cal › Da fare', () => [...document.querySelectorAll('main [role=tab]')].find(b => b.textContent === 'Da fare').click());
  for (const t of ['Scaduti', 'Oggi', 'Prossimi', 'Senza data', 'fatti']) await visto('cal › ' + t, () => document.querySelector('main [data-v="' + t + '"]')?.click());
  await visto('cal › giornata', () => { RamiPezzi.metti('cal', []); vai('cal', 'mese'); RamiGiorno.azzera(); RamiPezzi.apri('giornata')(); });
  await liv('wind', ''); for (const l of ['', 'asp', 'dati', 'cal', 'studio', 'ai']) await liv('altro', l);
  await visto('biblioteca', () => vai('biblioteca')); for (const v of ['libri', 'recenti', 'preferiti']) { await visto('biblioteca › ' + v, () => document.querySelector('main [data-v="v|' + v + '"]')?.click()); document.querySelector('.testata button')?.click(); await due(); }
  // 02/01 (B): la coda dei quiz e «Prepara la giornata». Si aspetta ciò che si deve leggere: una riga della coda, il riepilogo della giornata
  await caricaChunk('coda-rami.js', () => typeof CodaRami !== 'undefined'); await caricaChunk('giornata.js', () => typeof PreparaGiornata !== 'undefined'); const lav = await CodaQuizRunner.creaDaTesto(CodaQuiz.accountAttuale(), 'La membrana plasmatica separa la cellula dall’ambiente. '.repeat(40), { materia: 'Z', argomento: 'Argomento uno', sottoStep: 'u1', pianoId: 'ai-1', uid: 'u1', quantita: 6, livello: 3 });
  await new Promise(k => { const q = indexedDB.open(CodaQuiz.NOME_DB); q.onsuccess = () => { const t = q.result.transaction('lavori', 'readwrite'); t.objectStore('lavori').put({ ...lav, stato: 'in_pausa' }); t.oncomplete = () => { q.result.close(); k(); }; }; });
  for (const [nome, f, c] of [['coda dei quiz', () => CodaQuizUI.apri({ riapri: true }), () => document.querySelector('dialog[open] .cd [data-riga]')], ['prepara la giornata', () => void PreparaGiornata.apri('ai-1'), () => document.querySelector('[data-giornata] .gg-riep')?.textContent]]) { const via = () => document.querySelectorAll('dialog[open]').forEach(d => d.close()); via(); await visto(nome, f);
    for (const t0 = performance.now(); !c() && performance.now() - t0 < 5000;) await new Promise(r => setTimeout(r, 10)); if (!c()) E.push(nome + ' non si vede'); const m = /.{0,25}(\\[object|undefined|NaN)/.exec([...document.querySelectorAll('dialog[open]')].map(d => d.textContent).join(' ')); if (m) E.push(nome + ' testo guasto: ' + m[0]); via(); }
  SU(); UI.scheda = 'studio'; RamiPezzi.metti('studio', []); const giorni = new Set([-1, 0, 1, 2, 3, 7].map(n => ymd(piuGiorni(oggi(), n)))), viste = RamiVoci.tutte();
  for (const x of viste) { let d; try { d = RamiVoci.data(x); } catch (_) { continue; } if (giorni.size < 40) giorni.add(d); }
  for (const d of giorni) muto('giorni', 'giorno ' + d, () => { RamiGiorno.azzera(d); const g = RamiGiorno.giorno(d); for (const x of [...g.l, ...g.altre]) RamiPezzi.blocco(RamiVoci.bVoce(x)); return RamiGiorno.livello({ titolo: 'Studio', impegni: RamiGiorno.impegni }); });
  // 01/01 (B): la schermata di un argomento è la scala (argomento-rami.js). Si costruisce nelle due forme, si legge il suo menu ⋯ e il passo di «Inizia». Prima qui si chiamava il menu vecchio: tolto quello, la prova cadeva prima di arrivarci
  const T = window.tendina; let menu = []; window.tendina = (...a) => { menu.push(a[1]); return T(...a); };
  const scala = (id, nome = 'attività') => muto(nome, id, () => { const z = RamiVoci.dentro(id); if (!z) return null; for (const lato of [false, true]) { menu = []; const e = RamiArgomento.scala(id, lato), voci = menu.flatMap(f => f()); if (!voci.length || voci.some(v => !v.testo || typeof v.azione !== 'function')) throw new Error('menu ⋯ vuoto o con una voce rotta');
      if (e.querySelectorAll('.rm-li[data-l]').length === 4) cose.scale = (cose.scale || 0) + 1; else if (z.m) throw new Error('scala senza i suoi quattro livelli'); } if (RamiArgomento.passo(z)) cose.passi = (cose.passi || 0) + 1; return RamiVoci.livello(id); });
  for (const x of viste) scala(RamiVoci.chiave(x));
  // controprova: un errore messo apposta dentro la scala si deve vedere, se no il verde di qui sopra non dice niente
  if (!modo) { const i = E.length, L = Pianificatore.livelliDi; Pianificatore.livelliDi = () => { throw new Error('messo apposta'); }; try { for (const x of viste) scala(RamiVoci.chiave(x), 'controprova'); } finally { Pianificatore.livelliDi = L; } cose.visti = E.splice(i).filter(e => e.includes('messo apposta')).length; }
  window.tendina = T;
  for (const x of viste.filter(x => PianiAI.eAI(x.p)).slice(0, 60)) for (const t of ['lez', 'quiz', 'carte', 'app', 'map']) muto('materiali', t + ' ' + RamiVoci.chiave(x), () => RamiVoci.livello('m|' + t + '|' + RamiVoci.chiave(x)));
  for (const p of Studio.pkPiani()) muto('piani', 'gp ' + p.id, () => RamiStudio.livello('gp|' + p.id)); for (const m of materieStudiate()) for (const k of ['mt|', 'mf|']) muto('materie', k + m, () => RamiStudio.livello(k + m));
  RamiGiorno.azzera(); (await foto()).forEach((x, i) => { if (x !== era[i]) E.push((i ? 'sul disco' : 'in memoria') + ' un record è cambiato solo guardando'); }); if (era[1].length < 1000) E.push('sul disco non c’è niente da confrontare');
  return [n, [...new Set(E)], cose, era[1].length]; }"""
# 01/01 (D): con tutti i campi rovinati insieme ne cade uno per primo e nasconde gli altri. Qui uno alla volta accanto ai dati sani, e poi al posto del record sano: la scala dell'argomento sano deve restare intera
GIRO_UNO = """async ([sani, modo]) => { const U = 'Z~1~u1', MZ = mazzoPiano('ai-1', 'u1'), SUOI = { qc: { pianoId: 'ai-1', uid: 'u1' }, le: { piano: U + '~L1' }, ap: { sub: U + '~L2' }, mp: { unita: U }, mz: { id: MZ }, ca: { mazzo: MZ }, pt: { k: U + '~L1' } }, base = JSON.parse(JSON.stringify(sani).replaceAll('Z~ai-1~', 'Z~1~')).map(r => ({ ...r, ...SUOI[r.id] }));   // i materiali diventano dell'argomento guardato: se no la scala mostra solo «Crea» e non li legge. Le chiavi come le scrive l'app, senza «ai-»
  const cp = x => JSON.parse(JSON.stringify(x)), T = window.tendina, R = Registro.errore, male = {}; let menu = [], casi = 0, scale = 0, passi = 0, visto = '', suoi = ''; window.tendina = (...a) => { menu.push(a[1]); return T(...a); };
  const VAL = { nullo: null, numero: 7, testo: 'zz', lista: [null, 7], vuota: [], oggetto: { x: 1 } }, strade = (o, via, d) => { if (!o || typeof o !== 'object') return []; const q = []; for (const k of Array.isArray(o) ? (o.length ? [0] : []) : Object.keys(o)) { if (!d && ['id', 'type', 'updatedAt'].includes(k)) continue; q.push([...via, k]); if (d < 5) q.push(...strade(o[k], [...via, k], d + 1)); } return q; };
  Registro.errore = (d, e) => { if (d !== 'dati') visto = ' (' + (e && e.message || e) + ')'; };
  const prova = (l, nome) => { casi++; visto = ''; try { Stato.rec.clear(); Stato.unisci(l); const x = RamiVoci.tutte().find(x => x.p.id === 'ai-1' && !x.v.isRipassoFSRS), id = RamiVoci.chiave(x), z = RamiVoci.dentro(id);
      for (const lato of [false, true]) { menu = []; const e = RamiArgomento.scala(id, lato), voci = menu.flatMap(f => f()); if (e.querySelectorAll('.rm-li[data-l]').length !== 4) throw new Error('senza i quattro livelli' + visto); if (!voci.length || voci.some(v => !v.testo || typeof v.azione !== 'function')) throw new Error('menu ⋯ rotto'); scale++; }
      if (RamiArgomento.passo(z)) passi++; if (visto) throw new Error('errore nascosto' + visto);
      // 02/01 (N138): «[object Object] min», «parte NaN di 3». Il testo della scala e dell'elenco delle lezioni
      if (modo === 'oggetto' || modo === 'testo') { const s = RamiArgomento.scala(id, false).textContent + RamiPezzi.pagina(RamiVoci.livello('m|lez|' + id), ['Prova']).textContent, m = /\\[object|undefined|NaN/.exec(s); if (m) throw new Error('testo guasto ' + m[0]); } if (!modo) suoi = [...new Set(z.m.l.map(m => m.mappa ? 'mappa' : m.t))].sort().join(); } catch (e) { (male[e.message] = male[e.message] || []).push(nome); } };
  for (const r of base) if (r.type !== 'impostazioni' && (modo || r.type === 'pretest')) for (const via of strade(r, [], 0)) for (const posto of r.type === 'pacchetto' ? ['accanto'] : ['accanto', 'al posto']) {
    const c = cp(r), u = via[via.length - 1], o = via.slice(0, -1).reduce((x, k) => x[k], c); if (posto === 'accanto') { c.id += '-x'; if (c.contenuto && c.contenuto.id) c.contenuto.id += '-x'; } if (modo) { if (modo !== 'manca') o[u] = cp(VAL[modo]); else if (Array.isArray(o)) o.splice(u, 1); else delete o[u]; }
    prova([...cp(base).filter(x => x.id !== c.id), c], r.type + '.' + via.join('.') + (posto === 'accanto' ? '' : ' (al posto)')); }
  window.tendina = T; Registro.errore = R; return [casi, scale, passi, suoi, Object.entries(male).map(([k, v]) => k + ': ' + v.length + ' casi, ' + v.slice(0, 8).join(', '))]; }"""
PEZZI = """async () => { const c = (f, si) => caricaChunk(f, si); await c('aiuti.js', () => typeof Aiuti !== 'undefined'); await c('mascotte.js', () => typeof Mascotte !== 'undefined'); await c('studio-nuovo.js', () => typeof StudioNuovo !== 'undefined'); await c('rami-voci.js', () => typeof RamiGiorno !== 'undefined');
  await caricaControlliSessione(); await c('home-nuova.js', () => typeof RamiHome !== 'undefined'); await c('studio-rami.js', () => typeof RamiStudio !== 'undefined'); await c('calendario-rami.js', () => typeof RamiCalendario !== 'undefined'); await c('wind-rami.js', () => typeof RamiWind !== 'undefined'); await c('impostazioni-rami.js', () => typeof RamiImpostazioni !== 'undefined');
  await RamiVoci.arriva(); if (typeof RamiArgomento === 'undefined' || typeof AdattaPiano === 'undefined' || typeof ContiRicalcolo === 'undefined') throw new Error('la scala o i conti di «Ricalcola» non sono arrivati: si guarderebbe solo lo scheletro'); vai('biblioteca'); }"""
def campi_mancanti():
    """24/12: ogni campo dichiarato in «interface … extends Rec» sta in almeno un record di forma_base.js. Un campo che non c'è non si può rovinare, e il difetto resta nascosto (il «piano» di una lezione, trovato da D)."""
    src = '\n'.join(open(f, encoding='utf8').read() for f in sorted(glob.glob(os.path.join(QUI, '..', 'src', '**', '*.ts'), recursive=True))); base = open(os.path.join(QUI, 'forma_base.js'), encoding='utf8').read(); fuori = []; tipi = 0
    for m in re.finditer(r'interface \w+ extends Rec(?:Acc)? \{', src):
        i, n = m.end(), 1
        while n: n += {'{': 1, '}': -1}.get(src[i], 0); i += 1
        corpo = re.sub(r'//.*', '', re.sub(r'/\*.*?\*/', '', src[m.end():i - 1], flags=re.S)); tipo = re.search(r"type: '(\w+)'", corpo)
        if not tipo or tipo[1] == 'impostazioni': continue   # le impostazioni hanno valori predefiniti e un giro loro
        tipi += 1; piatto, liv = '', 0
        for ch in corpo:
            if ch in '}])>': liv -= 1
            if not liv: piatto += ch
            if ch in '{[(<': liv += 1
        righe = ' '.join(re.findall(r"type: '%s'[^\n]*(?:\n  schermate[^\n]*)?" % tipo[1], base))
        fuori += [tipo[1] + '.' + k for k in re.findall(r'(?:^|[;\n])\s*(\w+)\??\s*:', piatto) if k != 'type' and not re.search(r'\b%s:' % k, righe)]
    # 24/12 (D, «unita»): anche ciò che sta dentro un piano intelligente, che non è un record
    ai = base[base.index("id: 'pk-ai'"):].split("\n {")[0]
    for nome in ('PkPianoAI', 'VincoliPianoAI', 'UnitaAI', 'VocePianoAI', 'StatoDeload', 'EsitoProgramma'):
        m = re.search(r'\ninterface %s\b[^{]*\{' % nome, src); i, n = m.end(), 1
        while n: n += {'{': 1, '}': -1}.get(src[i], 0); i += 1
        fuori += [nome + '.' + k for k in re.findall(r'(?:^|[;\n])\s*(\w+)\??\s*:', re.sub(r'\{[^{}]*\}', '', re.sub(r'//.*', '', re.sub(r'/\*.*?\*/', '', src[m.end():i - 1], flags=re.S)))) if not re.search(r'\b%s:' % k, ai)]
    return tipi, fuori
with sync_playwright() as p:
    n, f = campi_mancanti(); ok(n > 20 and not f, 'il campione ha tutti i campi dei %d tipi di record; mancano %s' % (n, f))
    b = p.chromium.launch()
    def apri(ctx=None):
        c = ctx or b.new_context(viewport={'width': 390, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', accept_downloads=True); c.route('https://**/*', lambda r: r.abort()); RAMI and c.add_init_script("localStorage.setItem('imc-rami', '1')"); g = c.new_page(); g.set_default_timeout(20000); g.goto(URL); g.wait_for_selector('.tabbar'); return g
    print('A · ogni campo rovinato'); tot = 0
    for modo in ('', 'manca', 'nullo', 'numero', 'testo', 'lista', 'vuota', 'oggetto'):
        g = apri(); g.evaluate("async () => { await caricaMotoreStudio(); await caricaStrumentiQuiz(); await caricaChunk('mappe.js', () => typeof MappaModello !== 'undefined'); }"); RAMI and g.evaluate(PEZZI); g.evaluate(SPIA); recs = g.evaluate(open(os.path.join(QUI, 'forma_base.js'), encoding='utf8').read())
        if not modo: print('     ', len(recs), 'tipi e record sani')
        n, e, *cose = g.evaluate(GIRO_RAMI if RAMI else GIRO, [recs, modo]); tot += n; ok(not e, '%s: %d copie, nessuna schermata cade%s %s' % (modo or 'dati sani', n, ', e sul disco %d KB identici' % (cose[1] // 1024) if RAMI else '', e[:4]))
        if RAMI and not modo: ok(all(cose[0].get(k, 0) > 1 for k in ('giorni', 'attività', 'materiali', 'piani', 'materie')), 'il giro è entrato davvero nei livelli: %s' % {k: v for k, v in cose[0].items() if v > 1})
        if RAMI: ok(cose[0].get('scale', 0) > 0 and cose[0].get('passi', 0) > 0, '%s: scale intere costruite %s, passi di «Inizia» %s, su %s attività' % (modo or 'dati sani', cose[0].get('scale', 0), cose[0].get('passi', 0), cose[0]['attività']))
        if RAMI and not modo: ok(cose[0].get('visti', 0) > 0, 'controprova: un errore messo apposta nella scala si vede (%s volte)' % cose[0].get('visti', 0))
        g.context.close()
    print('     ', tot, 'record rovinati')
    if RAMI:
        print('A2 · un campo rovinato alla volta, la scala dell’argomento sano')
        for modo in ('', 'manca', 'nullo', 'numero', 'testo', 'lista', 'vuota', 'oggetto'):
            g = apri(); g.evaluate("async () => { await caricaMotoreStudio(); await caricaStrumentiQuiz(); await caricaChunk('mappe.js', () => typeof MappaModello !== 'undefined'); }"); g.evaluate(PEZZI); g.evaluate("() => vai('studio')"); n, s, k, suoi, male = g.evaluate(GIRO_UNO, [recs, modo])
            ok(n > 0 and s == n * 2 and k > 0 and not male and (modo or suoi == 'app,carte,lez,mappa,quiz'), '%s: %d casi, %d scale intere, %d passi di «Inizia»%s %s' % (modo or 'dati sani', n, s, k, '' if modo else ', materiali suoi: ' + suoi, male)); g.context.close()
    if RAMI: print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err))); raise SystemExit(1 if err else 0)
    g = apri(); recs = g.evaluate(open(os.path.join(QUI, 'forma_base.js'), encoding='utf8').read()); ai = next(r for r in recs if r['id'] == 'pk-ai')
    def senza(*via):
        r = json.loads(json.dumps(ai)); o = r['contenuto']
        for k in via[:-1]: o = o[k]
        del o[via[-1]]; g.evaluate("r => { r.updatedAt = Date.now(); Stato.unisci([r], 'ripristina'); }", r); return g.evaluate("() => Studio.pkPiani().filter(p => p.id === 'ai-1').map(p => p.giorni[0].voci.length)[0]")
    v = [senza('vincoliAI'), senza('vincoliAI', 'dataTarget'), senza('vincoliAI', 'maxOreGiorno'), senza('unita'), senza('giorni', 0, 'voci', 0, 't')]; ok(v == [1] * 5, 'piano intelligente senza vincoli, data, ore, unità o il titolo di una voce: si vede ancora, con la sua voce %s' % v); g.context.close()
    print('B · salvataggi rotti'); g = apri(); g.evaluate("async () => { await Stato.salva({ id: 'e', type: 'esame', updatedAt: 0, nome: 'Fisica', data: '2027-01-11' }); }")
    g.evaluate("async () => { const r = Stato.prendi('e'); r.data = undefined; window.__esito = await Stato.salva(r).then(() => 'salvato', e => e.message); }")   # lo stesso oggetto della memoria, come fa l'app
    ok(g.evaluate("() => Stato.prendi('e')?.data") == '2027-01-11' and g.evaluate("async () => (await DB.apri()).find(r => r.id === 'e').data") == '2027-01-11', 'esame salvato senza data: resta la versione di prima, qui e sul disco')
    ok('Modifica non salvata' in g.inner_text('body') and 'manca «data»' in g.evaluate('() => window.__esito'), 'e si dice; chi aspettava il salvataggio sa che non è riuscito')
    d = g.evaluate("async () => { const r = Stato.prendi('e'); r.data = '2027-02-02'; void Stato.salva(r); await null; await null; await null; const x = Stato.prendi('e'); x.data = undefined; await Stato.salva(x).catch(() => 0); return [Stato.prendi('e')?.data, (await DB.apri()).find(r => r.id === 'e').data]; }")
    ok(d == ['2027-02-02'] * 2, 'con la modifica buona ancora in scrittura, resta quella e non una più vecchia: %s' % d); g.context.close()
    print('E · leggibile prima = leggibile adesso, e l\'originale non si perde'); g = apri(); oggi = g.evaluate('() => ymd(new Date())')
    schede = lambda: [{'id': 's%d' % i, 'k': i, 'n': 5, 'titolo': 'T', 'tipo': 'P', 'problemi': False, 'pagine': p, 'quizFile': ''} for i, p in ((1, 45), (2, [3, 5]))]
    SUBN = {'k': 'Z1.1', 'n': '1.1', 'titolo': 'S', 'posizione': '1', 'microstep': [{'n': 'M', 'schede': schede()}]}
    corso = lambda i, m='Z', **x: {'id': 'pk-' + i, 'type': 'pacchetto', 'updatedAt': 9, 'contenuto': {'formato': 'pacchetto-studio', 'tipo': 'step', 'id': i, 'step': 9, 'titolo': i, 'aggiornato': oggi, 'proprio': True, 'risorse': {'libri': {}, 'quiz': {}}, 'materie': [{'m': m, 'nome': 'N', 'libro': '', 'sottostep': [{**SUBN, **x}]}]}}
    piano = lambda i, gg: {'id': 'pk-' + i, 'type': 'pacchetto', 'updatedAt': 9, 'contenuto': {'formato': 'pacchetto-studio', 'tipo': 'piano', 'id': i, 'titolo': i, 'aggiornato': oggi, 'proprio': True, 'giorniTeoria': 1, 'giorni': gg}}
    ev = lambda i, f: {'id': i, 'type': 'evento', 'updatedAt': 9, 'titolo': i, 'inizio': oggi + 'T09:00', 'fine': oggi + 'T10:00', 'rrule': {'freq': f, 'interval': 1}}
    senza_n = corso('c-senza'); del senza_n['contenuto']['materie'][0]['sottostep'][0]['n']; buona = {'k': 'Z1.1', 't': 'Buona', 'min': 30}
    CASI = [corso('c-n', n=3), corso('c-m', m=1), senza_n, piano('p-voce', [{'data': oggi, 'voci': [buona, {'t': 'senza chiave'}]}]), piano('p-num', [{'data': oggi, 'voci': [{'k': 12, 't': 'Dodici'}]}]), piano('p-giorno', [{'data': oggi, 'voci': [buona]}, {'voci': [buona]}]),
        {'id': 'inn-n', 'type': 'innesto', 'updatedAt': 9, 'k': 'Z1.2', 'cod': 'Z', 'nome': 'Z', 'ud': '1', 'titolo': 'I', 'min': 30, 'sub': {**SUBN, 'k': 'Z1.2', 'n': 2}, 'corso': 'c-n', 'piano': 'p-voce', 'data': oggi, 'ripassi': [], 'banche': [], 'file': 'f', 'aggiornato': oggi},
        {'id': 'mp-n', 'type': 'mappa', 'updatedAt': 9, 'titolo': 'M', 'nodi': [{'id': 1, 't': 'c', 'padre': None}, {'id': 2, 't': 'f', 'padre': 1}, {'id': 3, 't': 'g', 'padre': 2}], 'legami': [{'da': 1, 'a': 3}]},
        {'id': 'ca-n', 'type': 'carta', 'updatedAt': 9, 'mazzo': 'z', 'f': 'f', 'r': 'r', 'tipo': 'base', 'origine': {'domande': ['q'], 'scheda': 7}}, ev('ev-W', 'WEEKLY'), ev('ev-w', 'weekly')]
    ID = [r['id'] for r in CASI]; g.evaluate('l => { Stato.unisci(l); }', CASI)
    v = g.evaluate("""ids => { const p = i => Stato.prendi(i), c = i => p('pk-' + i)?.contenuto, s = c('c-n')?.materie[0].sottostep[0], mp = p('mp-n'); return { mancano: ids.filter(i => !p(i)), n: s?.n, pag: s?.microstep[0].schede.map(x => [...Studio.pagineSet(x.pagine)].join()), m: c('c-m')?.materie[0].m, voci: c('p-voce')?.giorni[0].voci.length, k: c('p-num')?.giorni[0].voci[0].k,
      giorni: c('p-giorno')?.giorni.length, mappa: mp && [mp.nodi.map(n => [n.id, n.padre]), mp.legami], carta: p('ca-n')?.origine.scheda, freq: ['ev-W', 'ev-w'].map(i => p(i)?.rrule?.freq) }; }""", ID)
    ok(v == {'mancano': [], 'n': '3', 'pag': ['45', '3,5'], 'm': '1', 'voci': 1, 'k': '12', 'giorni': 1, 'mappa': [[['1', None], ['2', '1'], ['3', '2']], [{'da': '1', 'a': '3'}]], 'carta': '7', 'freq': ['W', 'W']}, 'tutti visibili, numeri letti come testo, via solo la voce o il giorno rotti: %s' % v)
    PRENDI = "l => { const m = new Map(Stato.esportaTutto().map(r => [r.id, r])); return l.map(i => m.get(i)); }"; DISCO = "async l => { await Stato.scritto(); const m = new Map((await DB.apri()).map(r => [r.id, r])); return l.map(i => m.get(i)); }"
    ok(g.evaluate(PRENDI, ID) == CASI and g.evaluate(DISCO, ID) == CASI, 'verso Drive, backup e disco vanno gli originali, identici')
    h = apri(g.context); ok(h.evaluate(PRENDI, ID) == CASI and h.evaluate("() => Stato.prendi('pk-p-voce').contenuto.giorni[0].voci.length") == 1, 'anche dopo la riapertura')
    h.evaluate("async () => { const r = Stato.prendi('pk-p-voce'); r.contenuto.titolo = 'Cambiato'; await Stato.salva(r); const e = Stato.prendi('ca-n'); e.f = 'fronte nuovo'; await Stato.salva({ ...e }); }"); x, y = h.evaluate(PRENDI, ['pk-p-voce', 'ca-n'])
    ok(x['contenuto']['titolo'] == 'Cambiato' and x['contenuto']['giorni'] == CASI[3]['contenuto']['giorni'] and y['f'] == 'fronte nuovo' and y['origine'] == CASI[8]['origine'], 'cambiato solo il titolo: il resto, letto o no, viaggia intatto')
    ok(h.evaluate(DISCO, ['pk-p-voce'])[0]['contenuto']['giorni'] == CASI[3]['contenuto']['giorni'], 'anche sul disco')
    h.evaluate("async () => { const r = Stato.prendi('pk-p-voce'); r.contenuto.giorni[0].voci.push({ k: 'Z1.1', t: 'Mia' }); await Stato.salva(r); }"); ok([v['t'] for v in h.evaluate(PRENDI, ['pk-p-voce'])[0]['contenuto']['giorni'][0]['voci']] == ['Buona', 'senza chiave', 'Mia'], 'cambiato proprio quel giorno: c\'è la tua voce e resta quella che qui non si legge')
    g.context.close()
    print('C · da parte, non persi'); g = apri(); ROTTI = [{'id': 'm-r', 'type': 'mappa', 'updatedAt': 5, 'titolo': 7, 'nodi': 'zz', 'extra': [1, None]}, {'id': 'e-r', 'type': 'evento', 'updatedAt': 5, 'titolo': 'Visita', 'inizio': 3}]
    g.evaluate('l => { Stato.unisci(l); }', ROTTI); g.get_by_text('Ho messo da parte 2 dati illeggibili').first.wait_for(); g.evaluate('() => Stato.scritto()'); UGUALI = "() => Stato.esportaTutto().filter(r => /-r$/.test(r.id)).sort((a, b) => a.id < b.id ? 1 : -1)"
    ok(g.evaluate(UGUALI) == ROTTI, 'nel backup sono identici a come erano arrivati'); ok(g.evaluate("() => Registro.errori().filter(x => /messo da parte/.test(JSON.stringify(x))).length") == 2, 'in Problemi tecnici c\'è quale campo non va')
    h = apri(g.context); ok(h.evaluate(UGUALI) == ROTTI, 'ci sono ancora dopo la riapertura, senza Drive'); h.evaluate("() => new Promise(r => { const t = setInterval(() => { if (performance.now() > 3500) { clearInterval(t); r(); } }, 50); })")
    ok('messo da parte' not in h.inner_text('body'), 'alla riapertura non si ripete l\'avviso'); g.context.close()
    print('F · rilievi di D'); g = apri(); E_ = lambda u, **x: {'id': 'z', 'type': 'esame', 'updatedAt': u, 'nome': 'v%d' % u, **x}; UN = 'l => { Stato.unisci(l); }'; NOMI = "() => [Stato.prendi('z')?.nome ?? null, Stato.esportaTutto().filter(r => r.id === 'z').map(r => r.nome), Stato.superate().map(r => r.da.nome)]"
    g.evaluate(UN, [E_(9000)]); g.evaluate(UN, [E_(5000, data='2027-01-11')]); g.evaluate('() => Stato.scritto()'); h = apri(g.context)
    ok(g.evaluate(NOMI) == ['v5000', ['v9000'], []] and h.evaluate(NOMI) == ['v5000', ['v9000'], []], 'da parte la 9000, arriva la 5000 sana: si vede la sana, su Drive resta la 9000, anche dopo la riapertura (%s)' % h.evaluate(NOMI))
    h.evaluate("async () => { const r = Stato.prendi('z'); r.nome = 'mia'; await Stato.salva(r); }"); ok(h.evaluate(NOMI) == ['mia', ['mia'], ['v9000']], 'modificata la sana: la 9000 resta nel file di backup (%s)' % h.evaluate(NOMI))
    f = h.evaluate("async () => { const c = URL.createObjectURL; let b; URL.createObjectURL = x => { b = x; return c.call(URL, x); }; await scaricaDati('prova'); URL.createObjectURL = c; return JSON.parse(await b.text()).records.filter(r => /z$/.test(r.id)); }"); ok(sorted(r['type'] for r in f) == ['esame', 'parte'], 'il file di backup ha tutte e due le versioni')
    k = apri(); k.evaluate(UN, f); ok(k.evaluate("() => [Stato.prendi('z').nome, Stato.superate().map(r => r.da.nome)]") == ['mia', ['v9000']], 'e importandolo altrove tornano tutte e due'); k.context.close()
    h.evaluate(UN, [E_(9e12, data='2027-01-12')]); h.evaluate('() => Stato.scritto()')
    ok(h.evaluate("async () => (await DB.apri()).some(r => r.id === 'parte:z')"), 'nemmeno una copia sana più nuova la toglie: le date non dicono se discende da quella')
    h.evaluate("async () => { const x = (await DB.apri()).find(r => r.id === 'parte:z'); x.dal = Date.now() - 31 * 864e5; await DB.salva([x]); }"); h.reload(); h.wait_for_selector('.tabbar')
    attendi_async(h, "async () => await (async () => { const c = (await CopieLocali.elenco()).find(c => c.tipo === 'cestino'); return !!c && JSON.stringify(await CopieLocali.leggi(c.k)).includes('v9000') && !(await DB.apri()).some(r => r.id === 'parte:z'); })()", timeout=8000); g.context.close()
    g = apri(); g.evaluate("async () => { await Stato.salva({ id: 'e2', type: 'esame', updatedAt: 0, nome: 'E', data: '2027-01-01' }); const r = Stato.prendi('e2'); r.data = '2027-03-03'; void Stato.salva(r); const x = Stato.prendi('e2'); x.data = undefined; void Stato.salva(x).catch(() => 0); window.__subito = Stato.prendi('e2')?.data; }")
    ok(g.evaluate("async () => { await Stato.scritto(); return [window.__subito, Stato.prendi('e2').data, (await DB.apri()).find(r => r.id === 'e2').data]; }") == ['2027-03-03'] * 3, 'un salvataggio buono e uno rotto nello stesso istante: il buono resta, senza vuoti')
    ok(g.evaluate("() => { const c = { formato: 'pacchetto-studio', tipo: 'piano', id: 'x-rotto', titolo: 'X', giorni: 'zz' }; return [Studio.importa(c, false, true), !!Stato.prendi('pk-x-rotto')]; }") == [False, False], 'un piano rotto importato: l\'app non dice di averlo preso')
    g.evaluate(UN, [{'id': 'ev-x', 'type': 'evento', 'updatedAt': 9, 'titolo': 'Corsa', 'inizio': oggi + 'T09:00', 'fine': oggi + 'T10:00', 'rrule': {'freq': 'BOH'}}, {'id': 'si-x', 'type': 'simulazione', 'updatedAt': 9, 'data': '10/01/2027', 'ora': '', 'fileId': 'f', 'nome': 'S', 'minuti': 1, 'limite': 1}])
    ok(g.evaluate("() => Registro.errori().some(x => /Corsa.*rrule.*non si legge/.test(JSON.stringify(x)))"), 'un campo ignorato è scritto in Problemi tecnici'); ok(g.evaluate("() => !!Stato.prendi('si-x')"), 'una simulazione con la data all\'italiana si vede ancora')
    g.evaluate("async () => { const r = Stato.prendi('ev-x'); r.titolo = 'Corsa lenta'; await Stato.salva(r); }"); ok(g.evaluate("() => { const r = Stato.esportaTutto().find(r => r.id === 'ev-x'); return [r.titolo, r.rrule.freq]; }") == ['Corsa lenta', 'BOH'], 'cambiato il titolo, la ripetizione che qui non si legge resta')
    g.evaluate("() => { Stato.unisci(Array.from({ length: 350 }, (_, i) => ({ id: 'tanti' + i, type: 'esame', updatedAt: 5, nome: 'n' }))); }"); g.get_by_text(re.compile('Ho messo da parte 35[01] dati')).first.wait_for(); g.evaluate('() => Stato.scritto()')
    h = apri(g.context); h.evaluate("() => new Promise(r => { const t = setInterval(() => { if (performance.now() > 3500) { clearInterval(t); r(); } }, 50); })"); ok('messo da parte' not in h.inner_text('body') and h.evaluate('() => Stato.opachi') in (350, 351), 'con 350 record l\'avviso non torna alla riapertura'); g.context.close()
    # 02/01 (N136): vecchi o importati, non rovinati: la porta non deve nasconderli
    g = apri(); v = g.evaluate("""() => { const B = { updatedAt: 9 }, v = r => riparaRec({ ...B, ...r }), l = { ...B, id: 'l', type: 'libro', nome: 'L', materia: 'Z', pdf: [{ nome: 'senza id.pdf' }], mappa: null, indice: [{ capitolo: 'I', pagina: 'iv' }] };
      return [v({ id: 'q', type: 'qcreato', titolo: 'T', domande: [{ q: 'a', o: ['1'] }] }).domande.length, v({ id: 'pk-i', type: 'pacchetto', contenuto: { formato: 'pacchetto-studio', tipo: 'piano', id: 'i', titolo: 'I', giorni: [{ data: '2027-01-02', voci: [{ k: 'A', min: '30' }, { k: 'B', min: 25 }, { k: 'C' }] }] } }).contenuto.giorni[0].voci.map(x => x.min ?? null), riparaRec(l) === l]; }""")
    ok(v == [1, [30, 25, None], True], 'una domanda senza id resta, i minuti scritti come testo si leggono, un libro coi PDF senza id non si tocca: %s' % v)
    # 02/01 (revisione di D): un testo è un numero solo se lo è tutto; «1 h 30» non deve diventare 1 minuto
    testi = {'30': 30, ' 20 ': 20, '1,5': 1.5, '1 h 30': None, '45-60': None, '3 ore': None, '2026-12-31': None, '': None, '   ': None}
    v = g.evaluate("""l => riparaRec({ id: 'pk-n', type: 'pacchetto', updatedAt: 9, contenuto: { formato: 'pacchetto-studio', tipo: 'piano', id: 'n', titolo: 'N', giorni: [{ data: '2027-01-02', voci: l.map((min, i) => ({ k: 'V' + i, min })) }] } }).contenuto.giorni[0].voci.map(x => x.min ?? null)""", list(testi))
    ok(v == list(testi.values()), 'minuti scritti come testo: il numero intero o niente, mai un pezzo: %s' % dict(zip(testi, v)))
    # Calendario › Giorno: una voce con l'ora e senza minuti ha un riquadro vero («undefined min», altezza NaN e colonne sbagliate prima della cura)
    v = g.evaluate("""async () => { const d = ymd(oggi()), voce = (k, ora, min) => ({ k, t: k, ora, min });
      Stato.unisci([{ id: 'pk-g', type: 'pacchetto', updatedAt: Date.now(), attivo: true, contenuto: { formato: 'pacchetto-studio', tipo: 'piano', id: 'g', titolo: 'G', giorni: [{ data: d, voci: [voce('Muta', '15:00'), voce('Lunga', '15:10', 60), voce('Dopo', '18:00', '1 h 30')] }] } }]);
      vai('cal', 'giorno', oggi()); await new Promise(r => setTimeout(r, 400));
      return [...document.querySelectorAll('.gr-ev')].filter(x => /Muta|Lunga|Dopo/.test(x.innerText)).map(x => [x.innerText.replace(/\\s+/g, ' ').trim(), parseFloat(x.style.height) || 0, x.style.left, x.style.width]); }""")
    ok(len(v) == 3 and not any(re.search('undefined|NaN', r[0]) for r in v) and all(r[1] >= 20 for r in v) and [r[2] for r in v] == ['0%', '50%', '0%'] and '100%' in v[2][3], 'Giorno: senza minuti il riquadro c\'è, affiancato e senza «undefined»: %s' % v); g.context.close()
    print('D · dati sani'); g = apri(); d = g.evaluate("b => b.map(r => { const x = JSON.stringify(r), y = JSON.stringify(riparaRec(JSON.parse(x))); return x === y ? '' : r.type; }).filter(Boolean)", recs); ok(not d, 'nessun record sano cambia %s' % d); g.context.close(); b.close()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
