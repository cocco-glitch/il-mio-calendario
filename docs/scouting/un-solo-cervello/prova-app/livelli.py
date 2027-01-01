"""Tutti i livelli del layout nuovo, coi dati della prova: si toccano rami, righe e materie come farebbe l'utente (Home, Studio, Calendario, che ha tre viste e il giorno aperto, Biblioteca, che ha i suoi livelli in BIB, e Wind, in WIND), e ogni livello che si apre si guarda a 360, 414, 820 e 1180 px, chiaro e scuro, testo normale, grande e molto grande.
Uso, dopo prepara.mjs, dalla radice del repo: python3 docs/scouting/un-solo-cervello/prova-app/livelli.py   (circa 25 minuti: quando cambiano i livelli, non a ogni pubblicazione)
Di ogni livello: niente di lato o tagliato, tasti di almeno 44 px, nessun tasto coperto (al suo centro c'è lui), l'ultima cosa sopra la barra, verde solo su ciò che è finito; il titolo di un libro aperto si legge intero, e due libri chiusi non sembrano uguali.
controlla.py usa le stesse regole (GUARDA) sulle schermate principali nei tre stati di oggi."""
import collections, os, re, sys
R = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..')); sys.path.insert(0, os.path.join(R, 'test'))
from playwright.sync_api import sync_playwright
from comune import servi
UTENTE = "Object.defineProperty(navigator, 'webdriver', { get: () => false });"
FERMI = "async () => { for (let i = 0; i < 12; i++) await new Promise(requestAnimationFrame); }"
# i titoli oltre 40 lettere accorciati apposta dopo due righe (line-clamp) si leggono interi al tocco, e così il riassunto di un giorno chiuso nella Settimana (.rm-se small); la pillola dei selettori si guarda da ferma
# «verde» finito: attività fatta, giorno chiuso, e i giorni passati oltre i due terzi (regola dell'anello), livello della scala con la spunta (31/12; che la spunta sia vera lo prova test/argomento_rami.py). «.solo-lettori» è nascosto apposta
GUARDA = r"""async () => { const o = [], m = document.querySelector('main'), T = document.querySelector('.tabbar').getBoundingClientRect(), sotto = T.width > T.height, scelti = m.querySelector('.rm-sl'), giu = scelti ? scelti.getBoundingClientRect().top : sotto ? T.top : innerHeight, nome = e => (e.getAttribute?.('aria-label') || e.innerText || e.className || '').toString().replace(/\s+/g, ' ').slice(0, 34);
  const vis = e => { const b = e.getBoundingClientRect(); return b.width && b.height && e.checkVisibility() ? b : null; }, okv = (() => { const s = document.createElement('i'); s.style.color = 'var(--ok)'; document.body.append(s); const c = getComputedStyle(s).color; s.remove(); return c; })();
  if (document.documentElement.scrollWidth > innerWidth) o.push('scorre di lato');
  // 44 px da toccare: conta la zona che risponde, anche più larga del disegno (::before), non la misura del disegno
  for (const e of m.querySelectorAll('.rm button')) { let b = vis(e); if (!b || b.width >= 43.5 && b.height >= 43.5) continue; e.scrollIntoView({ block: 'center', behavior: 'instant' }); b = e.getBoundingClientRect(); const x = b.left + b.width / 2, y = b.top + b.height / 2;
    if ([[0, -21], [0, 21], [-21, 0], [21, 0]].some(([p, q]) => !e.contains(document.elementFromPoint(x + p, y + q)))) o.push('piccolo ' + nome(e) + ' ' + Math.round(b.width) + 'x' + Math.round(b.height)); }
  for (const e of m.querySelectorAll('.rm *')) { const b = vis(e); if (!b || e.closest('.rm-str, .seg-pill')) continue; if (b.right > innerWidth + 1 || b.left < -1) o.push('fuori ' + nome(e));
    const s = getComputedStyle(e); if (!e.matches('.solo-lettori') && (s.webkitLineClamp === 'none' || e.textContent.length <= 40 && !e.closest('.rm-se small')) && /hidden|clip/.test(s.overflowX + s.overflowY) && !e.children.length && e.textContent && (e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 2)) o.push('tagliato ' + nome(e));
    if (/^(B|SMALL|H2|H3)$/.test(e.tagName) && s.display !== 'inline' && e.scrollWidth > e.clientWidth + 1) o.push('tagliato ' + nome(e));
    if ([s.backgroundColor, s.color, s.stroke, s.fill].includes(okv) && !e.closest('.fatto, .fatte, .rm-ok, .rm-pz .si, .an-chiuso, .an-verde, .rm-li.si > .rm-no, .rm-tk[aria-pressed=true]')) o.push('verde non finito: ' + nome(e)); }
  for (const e of m.querySelectorAll('.rm *')) { const b = e.getBoundingClientRect(), f = parseFloat(getComputedStyle(e).fontSize); if (!e.children.length && e.textContent.trim().length > 7 && b.width < f * 2 && b.height > f * 4) o.push('una lettera per riga: ' + nome(e)); }
  // Biblioteca: di un titolo accorciato si vede la parte di testo che sta nelle sue righe
  const lb = [...m.querySelectorAll('.rm-bi [data-ogg] b')].filter(vis).map(e => [e, e.textContent, Math.floor(e.textContent.length * Math.min(1, e.clientHeight / e.scrollHeight))]);
  for (const [e, x, n] of lb) { if (n < x.length && e.closest('.on')) o.push('titolo del libro aperto non intero: ' + nome(e)); if (n < x.length && lb.some(([f, y, k]) => f !== e && k < y.length && y.slice(0, Math.min(n, k)) === x.slice(0, Math.min(n, k)))) o.push('sembra uguale a un altro: ' + nome(e)); }
  // ogni tasto si può toccare: portato in vista, al suo centro c'è lui e non la barra
  for (const e of m.querySelectorAll('.rm button')) { if (!vis(e) || e.closest('.rm-str')) continue; e.scrollIntoView({ block: 'center', behavior: 'instant' }); const b = e.getBoundingClientRect();
    const c = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2); if (!c || !(e.contains(c) || c.contains(e) && !c.closest('.tabbar') || e.parentElement.contains(c))) o.push('coperto ' + nome(e) + ' da ' + (c ? nome(c) || c.tagName : 'niente')); }
  const giri = [m, ...m.querySelectorAll('.rm *')].filter(e => e === m || e.scrollHeight > e.clientHeight + 4 && /auto|scroll/.test(getComputedStyle(e).overflowY)); giri.forEach(e => { e.scrollTop = 1e6; }); const ult = Math.max(0, ...[...m.querySelectorAll('.rm button, .rm p, .rm b, .rm small, .rm h2')].filter(e => !e.closest('.rm-sl')).map(e => vis(e)?.bottom || 0)); if (ult > giu - 4) o.push('in fondo sotto la barra di ' + Math.round(ult - giu) + ' px'); giri.forEach(e => { e.scrollTop = 0; });
  return [...new Set(o)]; }"""
TASTI = "(() => { let n = 0; return [...document.querySelectorAll('main .rm :is(.rm-apri, .rm-rg, .rm-pn, .rm-radici button, .rm-nd)')].filter(e => e.getClientRects().length).map(e => (e.dataset.giro = n++, (e.getAttribute('aria-label') || e.innerText).replace(/\\s+/g, ' ').slice(0, 40))); })()"
TOCCA = "([i, t]) => { const l = " + TASTI + ", e = document.querySelector('[data-giro=\"' + i + '\"]'); if (!e || l[i] !== t) return false; e.click(); return true; }"
# il Calendario ha tre viste, che non sono livelli: «cal:Mese»
STATO = "() => [UI.scheda === 'cal' ? 'cal:' + ({ mese: 'Mese', settimana: 'Settimana', agenda: 'Da fare' }[UI.vista] || UI.vista) : UI.scheda, ...RamiPezzi.via()].join(' > ')"
# dalla barra, come l'utente (il Calendario porta davanti il numero dei promemoria: si guarda come finisce); i fotogrammi in mezzo lasciano finire l'«Indietro» del livello prima
VAI = "async ([n, v, vista]) => { [...document.querySelectorAll('.tabbar button')].find(b => b.innerText.trim().endsWith(n)).click(); for (let i = 0; i < 6; i++) await new Promise(requestAnimationFrame); if (vista) [...document.querySelectorAll('.segmenti.rm-un button')].find(b => b.innerText.trim() === vista).click(); RamiPezzi.metti(UI.scheda, v); disegna(); }"
# qualcosa sopra la pagina (foglio, quiz, sessione) o una schermata di prima: si riparte da capo
SPORCO = "() => [...document.body.children].some(e => getComputedStyle(e).position === 'fixed' && e.getClientRects().length && !e.matches('.tabbar, #avvisi')) || !document.querySelector('main .rm')"
nome = lambda sc, via: ' > '.join([sc] + via)
BARRA = {'oggi': 'Home', 'studio': 'Studio', 'cal': 'Calendario'}
tipo = lambda v: ' > '.join(re.sub(r'\|(ai-prova|v\|).*', '', x) for x in v)
def vai(P, sc, via=()):
    P.evaluate(VAI, [BARRA[sc.split(':')[0]], list(via), ':' in sc and sc.split(':')[1]]); P.evaluate(FERMI); return P.evaluate(STATO)
def entra(P, base, quale):
    P.goto(base); P.wait_for_function("() => document.querySelector('.foglio-prova button')?.textContent === 'Comincia'", timeout=60000); P.locator('.foglio-prova button').nth(quale).click()
    P.wait_for_selector('.rm-min'); P.locator('.tabbar button', has_text='Studio').click(); P.wait_for_selector('.rm-str'); P.locator('.tabbar button', has_text='Calendario').click(); P.wait_for_selector('.segmenti.rm-un')   # i pezzi delle tre aree sono arrivati
def trova(P, base, quale=1):
    """I livelli che si raggiungono toccando, al più due dello stesso tipo, e ciò che è andato storto toccando. Da Studio si passa anche alla Biblioteca: i suoi livelli stanno in BIB."""
    entra(P, base, quale); liv, male, gia, conta = [], [], set(), collections.Counter(); radici = ['oggi', 'studio', 'cal:Mese', 'cal:Settimana', 'cal:Da fare']; coda = [(r, []) for r in radici]; visti = set(radici)
    while coda:
        sc, via = coda.pop(0); k = nome(sc, via); liv.append((sc, via))
        if vai(P, sc, via) != k: male.append('non si apre: ' + k); continue
        for i, t in enumerate(P.evaluate(TASTI)):
            g = (tipo([sc] + via), re.sub(r'\d+', '', t)[:14])
            if g in gia: continue
            gia.add(g); vai(P, sc, via); n = len(P.err)
            if not P.evaluate(TOCCA, [i, t]): male.append('«%s» sparisce da %s' % (t, k)); continue
            P.evaluate(FERMI); st = P.evaluate(STATO); v = st.split(' > ')
            if len(P.err) > n: male.append('errore toccando «%s» in %s: %s' % (t, k, P.err[-1]))
            if P.evaluate(SPORCO) or v[-1] == 'vista': entra(P, base, quale)
            elif v[0].split(':')[0] in BARRA and st not in visti and conta[tipo(v)] < 2: visti.add(st); conta[tipo(v)] += 1; coda.append((v[0], v[1:]))
    return liv, male
# ciò che nel Calendario si apre sul posto: un giorno (finito, saltato, di oggi, col titolo lungo, d'esame, vuoto), un gruppo di promemoria, i fatti
APERTI = [('cal:Mese', n) for n in (-10, -1, 0, 3, 13, 30)] + [('cal:Settimana', n) for n in range(-6, 7)] + [('cal:Da fare', x) for x in ('Scaduti', 'Oggi', 'Prossimi', 'Senza data', 'fatti')]
APRI = """async x => { const k = typeof x === 'number' ? ymd(piuGiorni(oggi(), x)) : x, c = () => document.querySelector('main .rm-q[data-g="' + k + '"]:not(.fuori), main [data-v="' + k + '"]'), f = async () => { for (let i = 0; i < 6; i++) await new Promise(requestAnimationFrame); };
  for (let i = 0; i < 8 && !c(); i++) { const p = [...document.querySelectorAll('.rm-tes .btn-ico')]; if (!p.length) return false; p[k < document.querySelector('main .rm-q:not(.fuori), main .rm-se [data-v]').dataset[document.querySelector('.rm-se') ? 'v' : 'g'] ? 0 : 1].click(); await f(); }
  let b = c(); if (!b) return false; b = b.matches('button') ? b : b.querySelector('button'); if (![b.getAttribute('aria-expanded'), b.getAttribute('aria-pressed')].includes('true')) { b.click(); await f(); }
  b = c(); b = b.matches('button') ? b : b.querySelector('button'); return [b.getAttribute('aria-expanded'), b.getAttribute('aria-pressed')].includes('true'); }"""
# La Biblioteca: ogni livello è la strada per arrivarci dalla barra. «c:» cartella, «l:» libro, «?» ricerca, il resto è il data-v del tasto
BIB = {'cima': [], 'cartella': ['c:Biologia'], 'dentro una cartella': ['c:Biologia', 'c:Laboratorio'], 'terzo livello': ['c:Biologia', 'c:Laboratorio', 'c:Sicurezza'], 'cartella vuota': ['c:Da riordinare'], 'altre cartelle': ['altre'], 'senza cartella': ['senza'],
    'riquadro aperto': ['c:Biologia', 'l:cel'], 'riquadro aperto, titolo lungo': ['c:Biologia', 'l:pri'], 'riquadro aperto, nome di file': ['c:Biologia', 'l:app'], 'libro solo aperto': ['senza', 'l:spa'],
    'lista': ['altre', 'c:Storia'], 'lista, primo aperto': ['altre', 'c:Storia', 'l:st0'], 'lista, titolo lungo aperto': ['altre', 'c:Storia', 'l:st5'], 'due volumi': ['c:English'], 'due volumi, uno aperto': ['c:English', 'l:en2'],
    'tutti': ['v|libri'], 'recenti': ['v|recenti'], 'preferiti': ['v|preferiti'], 'cestino': ['v|cestino'], 'lezioni': ['lezioni'], 'si sceglie, nessuno': ['c:Biologia', 'sel'], 'si sceglie, due': ['altre', 'c:Storia', 'sel', 'l:st0', 'l:st5'],
    'cerca un argomento': ['?membran'], 'cerca una cartella': ['?labor'], 'cerca e non trova': ['?zzz'], 'argomenti': ['c:Biologia', 'l:cel', 'r|indice'], 'argomenti da estrarre': ['c:Biologia', 'l:gen', 'r|indice'], 'file': ['c:Biologia', 'l:pri', 'r|file'], 'usato da': ['c:Biologia', 'l:cel', 'r|usato']}
VAI_BIB = """async passi => { const f = async () => { for (let i = 0; i < 6; i++) await new Promise(requestAnimationFrame); }; if (document.querySelector('.rm-sl')) { document.querySelector('.rm-bi [data-v=sel]').click(); await f(); }   // mentre si sceglie la barra non c'è: si esce con «Fine»
  [...document.querySelectorAll('.tabbar button')].find(b => b.innerText.trim() === 'Biblioteca').click();
  for (let i = 0; i < 300 && !document.querySelector('main .rm-bi .rm-bc'); i++) await f(); await f();
  for (const p of passi) { const s = p.slice(2), q = document.querySelector('.bib-cerca'); if (p[0] === '?') { q.value = p.slice(1); q.dispatchEvent(new Event('input', { bubbles: true })); await f(); continue; }
    const e = p.startsWith('c:') ? [...document.querySelectorAll('.rm-bi [data-dest]')].find(x => x.textContent.trim().startsWith(s)) : p.startsWith('l:') ? document.querySelector('.rm-bi [data-ogg="lb-prova-' + s + '"]') : document.querySelector('.rm-bi [data-v="' + p + '"]'); if (!e) return 'manca ' + p; e.click(); await f(); }
  for (let i = 0; i < 50 && !document.querySelector('main .rm-bc').innerText.trim(); i++) await f(); return UI.scheda === 'biblioteca' && document.querySelector('main .rm-bc').innerText.trim() ? '' : 'vuota'; }"""
# La pagina di Wind: il tasto da toccare in cima e, con «+», il primo consiglio aperto. «Aspetto» apre un foglio, che non è un livello
WIND = ['', 'Aggiungi', 'Guida', 'Guida+', 'Carattere', 'Novità', 'Novità+']
VAI_WIND = """async x => { const f = async () => { for (let i = 0; i < 6; i++) await new Promise(requestAnimationFrame); }, barra = n => [...document.querySelectorAll('.tabbar button')].find(b => b.innerText.trim().endsWith(n)).click(); barra('Home'); await f(); barra('Wind');
  for (let i = 0; i < 300 && !document.querySelector('main .rm-w .rm-radici'); i++) await f(); await f(); const t = x.replace('+', ''); if (!t) return ''; const b = [...document.querySelectorAll('.rm-w button')].find(e => e.innerText.trim().startsWith(t)); if (!b) return 'manca ' + t; b.click(); await f(); await f();
  if (t !== 'Aggiungi' && document.querySelector('.rm-w .rm-radici')) return 'non si apre ' + t; if (x !== t) { const d = document.querySelector('.rm-w details summary'); if (!d) return 'niente da aprire in ' + t; d.click(); await f(); if (!d.parentElement.open) return 'non si apre il primo di ' + t; } return UI.scheda === 'wind' ? '' : 'finito in ' + UI.scheda; }"""
def vai_wind(P, quale): m = P.evaluate(VAI_WIND, quale); P.evaluate(FERMI); return m
def vai_bib(P, quale): m = P.evaluate(VAI_BIB, BIB[quale]); P.evaluate(FERMI); return m
# il suggerimento del primo uso sta apposta sopra la pagina e si chiude con un tocco: qui si guarda ciò che c'è sotto, come chi l'ha già letto. Che ne esca uno solo, giusto, lo prova controlla.py (G)
LETTI = "async () => { await new Promise(r => conAiuti(r)); Stato.salva({ ...imp(), aiutiVisti: Aiuti.voci().map(a => a.id) }, true); document.querySelectorAll('.aiuto').forEach(e => e.remove()); return imp().aiutiVisti.filter(x => x.startsWith('rm-')).length; }"
if __name__ == '__main__':
    srv, BASE = servi(os.path.join(R, 'dist-prova-layout')); BASE += 'index.html'
    with sync_playwright() as p:
        b = p.chromium.launch(); c = b.new_context(viewport={'width': 360, 'height': 740}, has_touch=True, locale='it-IT', timezone_id='Europe/Rome'); P = c.new_page(); P.err = []; P.on('pageerror', lambda e: P.err.append(str(e)[:160])); P.add_init_script(UTENTE)
        liv, male = trova(P, BASE); print('%d livelli, %d aperti sul posto nel Calendario, %d nella Biblioteca e %d di Wind, da %s' % (len(liv), len(APERTI), len(BIB), len(WIND), sorted({tipo([s] + v) for s, v in liv}))); entra(P, BASE, 1); visti = 0
        n = P.evaluate(LETTI)
        if n != 13: male.append('suggerimenti nuovi letti: %d su 13' % n)
        if len(liv) < 40: male.append('livelli trovati: %d, ne servono almeno 40' % len(liv))
        for tema in ('chiaro', 'scuro'):
            for scala in (1, 1.1, 1.25):
                P.evaluate("([t, s]) => { Stato.salva({ ...imp(), tema: t, scala: s }); applicaTema(); }", [tema, scala]); P.evaluate(FERMI)
                if abs(P.evaluate("() => parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--scala') || 1)") - scala) > .01: male.append('testo x%s non applicato' % scala)
                for w, h in ((360, 740), (414, 896), (820, 1180), (1180, 820)):
                    P.set_viewport_size({'width': w, 'height': h})
                    for sc, via in liv:
                        st = vai(P, sc, via); visti += 1; male += ['%s x%s %d px, %s: %s' % (tema, scala, w, tipo([sc] + via), x) for x in (P.evaluate(GUARDA) if st == nome(sc, via) else ['aperto ' + st])]
                    for sc, x in APERTI: vai(P, sc); visti += 1; male += ['%s x%s %d px, %s, aperto %s: %s' % (tema, scala, w, sc, x, y) for y in (P.evaluate(GUARDA) if P.evaluate(APRI, x) else ['non si apre'])]
                    for k in BIB: m = vai_bib(P, k); visti += 1; male += ['%s x%s %d px, Biblioteca, %s: %s' % (tema, scala, w, k, y) for y in ([m] if m else P.evaluate(GUARDA))]
                    for k in WIND: m = vai_wind(P, k); visti += 1; male += ['%s x%s %d px, Wind, %s: %s' % (tema, scala, w, k or 'cima', y) for y in ([m] if m else P.evaluate(GUARDA))]
        male += P.err; b.close()
    srv.shutdown(); print('%d schermate guardate' % visti); [print(' FAIL ' + x) for x in male]; print('ERRORI: %d' % len(male) if male else 'TUTTO OK'); raise SystemExit(1 if male else 0)
