"""Foto e controlli del secondo catalogo della mascotte (mockup statico, 14/12/2026).

Uso: python3 design/notte-1314/mascotte-2/foto.py
Per ogni pagina, a 360 e a 1280 px: errori di console e di pagina, scorrimento laterale,
tocchi sotto i 44 px, pesi del carattere fuori da 400-600, animazioni (solo transform/opacity,
passi <= 300 ms) e movimento ridotto (nessuna animazione). Le foto vanno in foto/ (deviceScaleFactor 1),
più anteprima.png complessiva.
"""
import json
import pathlib
import sys

from PIL import Image
from playwright.sync_api import sync_playwright

QUI = pathlib.Path(__file__).resolve().parent
FOTO = QUI / 'foto'
FOTO.mkdir(exist_ok=True)
PAGINE = ['index.html', 'reazioni.html', 'schermate.html', 'centro.html', 'scelta.html']
# animazioni lunghe ammesse: cicli fatti di passi brevi (<= 300 ms) e pause ferme
LUNGHE = {'m2-zeta', 'm2-sguardo'}
# per le foto dei singoli elementi la testata non deve stare sopra
FERMA_TESTATA = '.testata{position:static!important}'

CONTROLLI_JS = r"""() => {
  const W = document.documentElement.clientWidth;
  const sw = Math.max(document.documentElement.scrollWidth, document.body.scrollWidth);
  const piccoli = [];
  document.querySelectorAll('button, a, summary, input:not([type=radio]), [role=button], [role=switch], [role=menuitem]').forEach(el => {
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) return;
    const s = getComputedStyle(el);
    if (s.visibility === 'hidden' || el.closest('[aria-hidden=true]')) return;
    if (el.closest('p, li, dd') && el.tagName === 'A' && !el.classList.contains('btn')) return;  // link nel testo
    if (r.width < 44 || r.height < 44) piccoli.push((el.className || el.tagName) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height) + ' «' + (el.textContent || el.getAttribute('aria-label') || '').trim().slice(0, 30) + '»');
  });
  const pesi = new Set();
  document.querySelectorAll('body *').forEach(el => { if (el.childNodes.length && [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) pesi.add(getComputedStyle(el).fontWeight); });
  const fuori = [];
  document.querySelectorAll('body *').forEach(el => { const r = el.getBoundingClientRect(); if (r.width && r.right > W + 1 && !el.closest('.m2')) { let p = el.parentElement, nascosto = false; while (p) { const o = getComputedStyle(p).overflowX; if (o === 'hidden' || o === 'auto' || o === 'clip') { const rp = p.getBoundingClientRect(); if (rp.right <= W + 1) { nascosto = true; break; } } p = p.parentElement; } if (!nascosto) fuori.push(el.tagName + '.' + el.className); } });
  return { W, sw, piccoli: [...new Set(piccoli)].slice(0, 12), nPiccoli: piccoli.length, pesi: [...pesi], fuori: fuori.slice(0, 8) };
}"""

ANIM_JS = r"""() => document.getAnimations().map(a => {
  const e = a.effect, t = e.getTiming();
  const props = new Set(); e.getKeyframes().forEach(k => Object.keys(k).forEach(p => { if (!['offset', 'easing', 'composite', 'computedOffset'].includes(p)) props.add(p); }));
  return { nome: a.animationName || ('transizione:' + a.transitionProperty), durata: t.duration, props: [...props] };
})"""


def controlla_animazioni(pg, dove, esito):
    anim = pg.evaluate(ANIM_JS)
    for a in anim:
        cattive = [p for p in a['props'] if p not in ('transform', 'opacity')]
        nome = a['nome']
        if nome.startswith('transizione:'):
            if nome.split(':')[1] not in ('transform', 'opacity'):
                esito['problemi'].append(f'{dove}: transizione su {nome}')
            continue
        if cattive:
            esito['problemi'].append(f'{dove}: {nome} anima {cattive}')
        if a['durata'] > 300 and nome not in LUNGHE:
            esito['problemi'].append(f'{dove}: {nome} dura {a["durata"]} ms')
    return len(anim)


def main():
    esito = {'pagine': {}, 'problemi': []}
    with sync_playwright() as p:
        b = p.chromium.launch()

        def nuova(w, h=740, ridotto=False):
            ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=1, reduced_motion='reduce' if ridotto else 'no-preference')
            pg = ctx.new_page()
            err = []
            pg.on('console', lambda m: m.type == 'error' and err.append(m.text))
            pg.on('pageerror', lambda e: err.append(str(e)))
            return ctx, pg, err

        # 1. ogni pagina a 360 e 1280, chiaro; 360 anche in scuro
        for nome in PAGINE:
            base = nome.replace('.html', '')
            for w, q in ((360, ''), (360, '?tema=scuro'), (1280, '')):
                ctx, pg, err = nuova(w)
                pg.goto((QUI / nome).as_uri() + q)
                pg.wait_for_timeout(700)
                c = pg.evaluate(CONTROLLI_JS)
                chiave = f'{base}-{w}' + ('-scuro' if q else '')
                esito['pagine'][chiave] = {'errori': err, 'scrollWidth': c['sw'], 'larghezza': c['W'], 'tocchi_piccoli': c['nPiccoli'], 'esempi_piccoli': c['piccoli'], 'pesi': c['pesi'], 'fuori': c['fuori']}
                if err:
                    esito['problemi'].append(f'{chiave}: errori {err}')
                if c['sw'] > c['W']:
                    esito['problemi'].append(f'{chiave}: scorrimento laterale {c["sw"]} > {c["W"]}')
                if c['nPiccoli']:
                    esito['problemi'].append(f'{chiave}: {c["nPiccoli"]} tocchi < 44 px, es. {c["piccoli"][:3]}')
                bad = [x for x in c['pesi'] if int(x) not in (400, 500, 600)]
                if bad:
                    esito['problemi'].append(f'{chiave}: pesi {bad}')
                # schermate e scelta mostrano già chiaro e scuro insieme: la foto intera in scuro sarebbe un doppione
                if not (q and nome in ('schermate.html', 'scelta.html')):
                    pg.screenshot(path=str(FOTO / f'{chiave}.png'), full_page=(w == 360 or nome in ('index.html', 'centro.html')))
                ctx.close()

        # 2. reazioni: riproduci tutto, controlla le animazioni; poi movimento ridotto = zero animazioni
        ctx, pg, err = nuova(1280)
        pg.goto((QUI / 'reazioni.html').as_uri())
        pg.wait_for_timeout(300)
        for btn in pg.query_selector_all('.stato .btn'):
            btn.click()
        pg.wait_for_timeout(150)
        n = controlla_animazioni(pg, 'reazioni', esito)
        esito['animazioni_reazioni'] = n
        pg.add_style_tag(content=FERMA_TESTATA)
        pg.query_selector('#s-traguardo').scroll_into_view_if_needed()
        pg.query_selector('#s-traguardo .btn').click()
        pg.wait_for_timeout(260)
        pg.query_selector('#s-traguardo').screenshot(path=str(FOTO / 'reazioni-traguardo-in-volo.png'))
        ctx.close()
        for modo in ('sistema', 'interruttore'):
            ctx, pg, err = nuova(1280, ridotto=(modo == 'sistema'))
            pg.goto((QUI / 'reazioni.html').as_uri() + ('?moto=ridotto' if modo == 'interruttore' else ''))
            pg.wait_for_timeout(300)
            for btn in pg.query_selector_all('.stato .btn'):
                btn.click()
            pg.wait_for_timeout(150)
            n = len(pg.evaluate(ANIM_JS))
            esito[f'ridotto_{modo}_animazioni'] = n
            if n:
                esito['problemi'].append(f'movimento ridotto ({modo}): {n} animazioni attive')
            if err:
                esito['problemi'].append(f'ridotto {modo}: errori {err}')
            ctx.close()

        # 3. schermate: una foto per telefono
        ctx, pg, err = nuova(1280)
        pg.goto((QUI / 'schermate.html').as_uri())
        pg.add_style_tag(content=FERMA_TESTATA)
        pg.wait_for_timeout(600)
        for box in pg.query_selector_all('.tel-box'):
            tel = box.query_selector('.tel')
            et = tel.get_attribute('aria-label') or 'menu'
            slug = et.lower().replace(', tema ', '-').replace(' ', '-').replace("'", '')
            tel.screenshot(path=str(FOTO / f'schermate-{slug}.png'))
        # tenuto premuto vero sul tasto di Studio (tasto destro = contextmenu)
        pg.query_selector('#studio .masc-tasto').click(button='right')
        pg.wait_for_timeout(250)
        aperto = pg.query_selector('#studio .menu-lungo')
        esito['menu_lungo_voci_studio'] = len(aperto.query_selector_all('button')) if aperto else 0
        pg.keyboard.press('Escape')
        controlla_animazioni(pg, 'schermate', esito)
        if err:
            esito['problemi'].append(f'schermate (interazioni): errori {err}')
        ctx.close()

        # 4. centro: ogni scenario, più le interazioni principali
        nomi = ['conversazione', 'microfono', 'azioni', 'lezione', 'guida', 'voce', 'senza-chiave']
        for tema in ('chiaro', 'scuro'):
            ctx, pg, err = nuova(1280, 900)
            for i, n in enumerate(nomi, 1):
                pg.goto((QUI / 'centro.html').as_uri() + f'?s={i}' + ('&tema=scuro' if tema == 'scuro' else ''))
                pg.add_style_tag(content=FERMA_TESTATA)
                pg.wait_for_timeout(2900 if n == 'microfono' else 600)
                pg.query_selector('#tel').screenshot(path=str(FOTO / (f'centro-{i}-{n}' + ('-scuro' if tema == 'scuro' else '') + '.png')))
                if tema == 'scuro':
                    continue
                if n == 'conversazione':
                    pg.fill('#campo', 'Sposta il ripasso a giovedì'); pg.keyboard.press('Enter'); pg.wait_for_timeout(1300)
                    pg.query_selector('.azione [data-f=avvia]').click(); pg.wait_for_timeout(300)
                    pg.query_selector('#tel').screenshot(path=str(FOTO / f'centro-{i}b-dopo-invio.png'))
                if n == 'microfono':
                    pg.query_selector('.ascolto [data-f=ok]').click(); pg.wait_for_timeout(1300)
                    pg.query_selector('#tel').screenshot(path=str(FOTO / f'centro-{i}b-inviato.png'))
                if n == 'azioni':
                    pg.query_selector('.azione [data-f=avvia]').click(); pg.wait_for_timeout(300)
                    controlla_animazioni(pg, 'centro attesa', esito)
                    pg.wait_for_timeout(1400)
                    pg.query_selector_all('.azione [data-f=annulla]')[0].click(); pg.wait_for_timeout(200)
                    pg.query_selector('#tel').screenshot(path=str(FOTO / f'centro-{i}b-esiti.png'))
                if n == 'lezione':
                    pg.query_selector('.lezione [data-f=avanti]').click(); pg.wait_for_timeout(400)
                    pg.query_selector('#tel').screenshot(path=str(FOTO / f'centro-{i}b-passo-2.png'))
                    pg.query_selector('.lezione [data-f=avanti]').click(); pg.wait_for_timeout(400)
                    pg.query_selector('.lezione [data-f=avanti]').click(); pg.wait_for_timeout(400)
                if n == 'guida':
                    pg.query_selector('[data-f=vedi]').click(); pg.wait_for_timeout(500)
                    pg.query_selector('#tel').screenshot(path=str(FOTO / f'centro-{i}b-fammelo-vedere.png'))
                    pg.query_selector('.mostra [data-f=ok]').click(); pg.wait_for_timeout(300)
                if n == 'voce':
                    pg.query_selector('[data-ascolta=Luca]').click(); pg.wait_for_timeout(700)
                    pg.query_selector('#tel').screenshot(path=str(FOTO / f'centro-{i}b-ascolta.png'))
                if n == 'senza-chiave':
                    pg.query_selector_all('.chip')[3].click(); pg.wait_for_timeout(400)
                    pg.query_selector('#tel').screenshot(path=str(FOTO / f'centro-{i}b-rete.png'))
                controlla_animazioni(pg, f'centro {n}', esito)
            if err:
                esito['problemi'].append(f'centro {tema} (interazioni): errori {err}')
            ctx.close()

        # 5. scelta: clic su tutte le celle di A
        ctx, pg, err = nuova(1280)
        pg.goto((QUI / 'scelta.html').as_uri())
        pg.add_style_tag(content=FERMA_TESTATA)
        pg.wait_for_timeout(300)
        pg.query_selector('[data-tutte=A]').click(); pg.wait_for_timeout(150)
        controlla_animazioni(pg, 'scelta', esito)
        pg.wait_for_timeout(1800)
        pg.query_selector('#cand-A .pannelli').screenshot(path=str(FOTO / 'scelta-A-griglia.png'))
        pg.query_selector('#tre').screenshot(path=str(FOTO / 'scelta-tre.png'))
        if err:
            esito['problemi'].append(f'scelta (interazioni): errori {err}')
        ctx.close()
        b.close()

    anteprima()
    comprimi()
    (FOTO / 'esito.json').write_text(json.dumps(esito, ensure_ascii=False, indent=1))
    print(json.dumps({k: v for k, v in esito.items() if k != 'pagine'}, ensure_ascii=False, indent=1))
    print('pagine:', {k: (v['scrollWidth'], len(v['errori']), v['tocchi_piccoli']) for k, v in esito['pagine'].items()})
    return 1 if esito['problemi'] else 0


def comprimi():
    """Foto più leggere: 256 colori senza retinatura (bastano per schermate piatte), solo se il file cala."""
    for f in FOTO.glob('*.png'):
        im = Image.open(f).convert('RGB')
        tmp = f.with_suffix('.tmp.png')
        im.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(tmp, optimize=True)
        if tmp.stat().st_size < f.stat().st_size:
            tmp.replace(f)
        else:
            tmp.unlink()


def anteprima():
    """Montaggio: 5 telefoni in fila (Oggi, lettore, quiz, chat con le schede, lezione) e la griglia delle reazioni."""
    tel = ['schermate-oggi-chiaro.png', 'schermate-lettore-pdf-chiaro.png', 'schermate-quiz-scuro.png', 'centro-3-azioni.png', 'centro-4b-passo-2.png']
    imm = [Image.open(FOTO / n).convert('RGB') for n in tel]
    sotto = Image.open(FOTO / 'scelta-tre.png').convert('RGB')
    gap, h = 24, max(i.height for i in imm)
    larg = sum(i.width for i in imm) + gap * (len(imm) + 1)
    s = sotto if sotto.width <= larg - 2 * gap else sotto.resize((larg - 2 * gap, round(sotto.height * (larg - 2 * gap) / sotto.width)))
    tela = Image.new('RGB', (larg, h + s.height + gap * 3), '#e9e4da')
    x = gap
    for i in imm:
        tela.paste(i, (x, gap)); x += i.width + gap
    tela.paste(s, ((larg - s.width) // 2, h + gap * 2))
    tela.save(QUI / 'anteprima.png', optimize=True)


if __name__ == '__main__':
    sys.exit(main())
