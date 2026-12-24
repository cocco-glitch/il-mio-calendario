"""Schizzo dell'anteprima di «Ricalcola» (passo 2, 23/12/2026): foglio e componenti veri dell'app, dati finti, niente funziona.
Uso: python3 design/ricalcola/schizzo.py   (scrive i PNG in questa cartella)"""
import os, sys
from playwright.sync_api import sync_playwright
QUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(QUI, '..', '..', 'test'))
from comune import servi, ruolo_url, chiudi_rete
srv, BASE = servi(os.path.join(QUI, '..', '..', 'dist'))

CSS = """
.ric { display: flex; flex-direction: column; gap: 16px; }
.ric .card { margin: 0; }
.ric-num { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }
.ric-num strong { display: block; font-family: var(--font-tit); font-size: 28px; line-height: 1.1; font-weight: 500; font-variant-numeric: tabular-nums; }
.ric-num span { color: var(--tenue); font-size: var(--t-1); }
.ric-quote { display: flex; gap: 2px; height: 12px; margin: 12px 0 8px; }
.ric-quote i { border-radius: var(--r-xs); background: var(--c); }
.ric-frase { margin: 0; } .ric-frase b { font-weight: 500; }
.ric-piano { display: grid; grid-template-columns: 12px 1fr auto; column-gap: 12px; align-items: center; min-height: 52px; border-top: 1px solid var(--linea); }
.ric-piano:first-of-type { border-top: 0; } .ric-piano > i { width: 12px; height: 12px; border-radius: 50%; background: var(--c); }
.ric-piano b { display: block; font-weight: 500; } .ric-piano small { color: var(--tenue); font-size: var(--t-1); } .ric-piano > span:last-child { font-variant-numeric: tabular-nums; }
.ric-arg { display: grid; grid-template-columns: 1fr auto; gap: 8px; align-items: center; padding: 8px 16px; border-top: 1px solid var(--linea); min-height: 60px; }
.ric-arg b { display: block; font-weight: 500; } .ric-arg small { color: var(--tenue); font-size: var(--t-1); }
.ric-gruppo { margin: 0; padding: 12px 16px 4px; color: var(--tenue); font-size: var(--t-1); }
.ric .og-piega > summary b { font-weight: 500; font-variant-numeric: tabular-nums; }
.ric .btn-testo { min-height: 44px; }
@media (min-width: 760px) { .ric { display: grid; grid-template-columns: 5fr 6fr; align-items: start; } }
"""
JS = """([stato, css]) => { const st = document.createElement('style'); st.textContent = css; document.head.append(st);
  const C = { bio: '#3f7d5a', chi: '#a5662a', eco: '#4a66a8' }, poco = stato === 3;
  const spunta = on => h('input', { type: 'checkbox', checked: on, role: 'switch', 'aria-label': 'Tutti i piani attivi' });
  const campi = h('div.gruppo', null, riga('Ore al giorno', h('input', { type: 'number', value: poco ? '4' : '12', 'aria-label': 'Ore al giorno' })), riga('Tutti i piani attivi', spunta(true)));
  const num = (n, t) => h('div', null, h('strong', null, String(n)), h('span', null, t));
  const conto = h('section.card', null, h('div.ric-num', null, num(45, 'già fatti'), num(poco ? 27 : 45, 'restano'), num(poco ? 18 : 0, 'fuori')),
    h('p.ric-frase', { style: { marginTop: '12px' } }, poco ? [h('b', null, 'Non ci sta tutto. '), 'Servono 84 h, ne hai 44.'] : [h('b', null, 'Ci sta tutto. '), 'Servono 84 h, ne hai 132.']),
    poco ? null : h('p.tenue.piccolo', { style: { margin: '8px 0 0' } }, 'Oltre 7 ore al giorno la resa per ora cala. Il piano usa comunque le tue ore.'));
  const quote = poco ? [['bio', 'Biologia', 'esame l’11 gennaio, restano 20', 2, '2 h'], ['chi', 'Chimica', 'esame il 25 gennaio, restano 15', 1.25, '1 h 15'], ['eco', 'Economics', 'esame il 9 febbraio, restano 10', .75, '45 min']]
    : [['bio', 'Biologia', 'esame l’11 gennaio, restano 20', 6, '6 h'], ['chi', 'Chimica', 'esame il 25 gennaio, restano 15', 3.75, '3 h 45'], ['eco', 'Economics', 'esame il 9 febbraio, restano 10', 2.25, '2 h 15']];
  const piani = h('section.card', null, h('h3.card-titolo', null, 'La giornata di domani'), h('div.ric-quote', { role: 'img', 'aria-label': 'Ore divise fra tre piani' }, quote.map(q => h('i', { style: { '--c': C[q[0]], flex: q[3] } }))),
    quote.map(q => h('div.ric-piano', { style: { '--c': C[q[0]] } }, h('i'), h('span', null, h('b', null, q[1]), h('small', null, q[2])), h('span', null, q[4]))));
  const piega = (t, n, aperta, ...x) => h('details.og-piega', { open: aperta }, h('summary', null, h('span', null, t + ' ', h('b', null, '· ' + n)), icona('dx', 18)), x);
  const arg = (t, perche, az) => h('div.ric-arg', null, h('span', null, h('b', null, t), h('small', null, perche)), az ? h('button.btn-testo', { type: 'button' }, az) : null);
  const fatti = piega('Già fatti', 45, stato === 2, h('p.ric-gruppo', null, 'Biologia, 25 argomenti'),
    arg('Membrana cellulare', 'Lezione finita, quiz 12 su 12', 'Rimetti'), arg('Trasporto attivo', 'Quiz 10 su 10, 14 carte viste', 'Rimetti'), arg('Mitocondri', 'Spuntato da te', 'Rimetti'), arg('Ciclo di Krebs', 'Lezione finita, timer 50 minuti', 'Rimetti'),
    h('p.ric-gruppo', null, 'Iniziati, contano per la parte fatta'), arg('Fotosintesi', 'Lezione a metà, 3 parti su 6', 'Rimetti'),
    h('button.btn-testo', { type: 'button', style: { margin: '4px 0 8px 4px' } }, 'Mostra gli altri 41'));
  const fuori = piega('Fuori', 18, true, h('p.ric-gruppo', null, 'Non entrano prima dell’esame'), arg('Regolazione genica', 'Biologia, circa 2 h'), arg('Equilibri acido-base', 'Chimica, circa 1 h 30'), arg('Market failure', 'Economics, circa 1 h 15'), h('button.btn-testo', { type: 'button', style: { margin: '4px 0 8px 4px' } }, 'Mostra gli altri 15'));
  const g = (n, nome, st, ore, q, cons, t) => h('li', null, h('button.pai-gradino' + (cons ? '.consigliato' : ''), { type: 'button', 'data-stato': st === 'Non ci sta' ? 'critico' : 'ottimale' }, h('span.pai-g-num', null, String(n)), h('span.pai-g-corpo', null, h('span.pai-g-testa', null, h('b', null, nome), h('span.pai-g-stato', null, (cons ? 'Consigliato · ' : '') + st)),
    h('span.pai-g-barra', null, h('i', { style: { transform: 'scaleX(' + q + ')' } })), h('span.pai-g-ore', null, ore), h('span.pai-g-tolto', null, t))));
  const scala = h('div.pai-scala', null, h('h3', null, 'Oppure togli qualcosa'), h('p.tenue', null, 'Ogni passo toglie un po’ di più.'), h('ol.pai-gradini', null, g(2, 'Solo lezione e quiz', 'Non ci sta', '66 h servono · 44 h ci sono', .67, false, 'Senza mappe e carte.'), g(3, 'Giornata intera', 'Ci sta', '66 h servono · 165 h ci sono', 1, true, 'Lezione e quiz, dalle 8 alle 23.'), g(6, 'Solo gli argomenti più importanti', 'Era la tua scelta', '43 h servono · 44 h ci sono', 1, false, 'Restano fuori 11 argomenti. Non si riapplica da solo.')));
  const avanzate = h('details.pai-indice', null, h('summary', null, 'Avanzate: giorni, orari, intensità'));
  const largo = innerWidth >= 760;
  const corpo = stato === 2 ? h('div.ric', null, conto, fatti) : stato === 3 ? h('div.ric', null, campi, conto, fuori, scala, avanzate)
    : largo ? h('div.ric', null, h('div', { style: { display: 'grid', gap: '16px' } }, campi, conto, avanzate), h('div', { style: { display: 'grid', gap: '16px' } }, piani, fatti)) : h('div.ric', null, campi, conto, piani, fatti, avanzate);
  foglio({ titolo: 'Ricalcola', corpo, salva: () => false, etichettaSalva: 'Conferma' }); document.activeElement?.blur(); return document.documentElement.scrollWidth; }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    for nome, stato, w, alt in (('1-ci-sta', 1, 360, 780), ('2-gia-fatti', 2, 360, 780), ('3-non-ci-sta', 3, 360, 1240), ('1-ci-sta-ipad', 1, 820, 1180)):
        ctx = b.new_context(viewport={'width': w, 'height': alt}, device_scale_factor=2, locale='it-IT', service_workers='block', color_scheme='light', reduced_motion='reduce'); chiudi_rete(ctx, forza=True); pg = ctx.new_page()
        pg.on('pageerror', lambda e: print('errore', e)); pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
        pg.evaluate("() => document.querySelectorAll('.aiuto').forEach(x => x.remove())"); x = pg.evaluate(JS, [stato, CSS]); pg.wait_for_function("() => document.getAnimations().every(a => a.playState !== 'running')")
        pg.screenshot(path=os.path.join(QUI, nome + '.png')); print(nome, x); ctx.close()
    b.close()
