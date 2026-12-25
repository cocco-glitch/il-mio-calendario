"""Fase D0 (03/12): inventario automatico dei controlli. Percorre schede, viste del calendario, sotto-pagine di Altro,
menu «⋯» (tendine) e la sessione quiz; per ogni schermata elenca pulsanti, campi e link visibili con il nome accessibile.
  python3 test/inventario.py            → confronta con docs/inventario-controlli.json: nessuna azione sparita
  python3 test/inventario.py --aggiorna → riscrive il riferimento (solo dopo un cambio voluto e approvato)
I nomi passano per norm(): cifre → #, così date e contatori non rendono il confronto instabile."""
import json, os, re, sys
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attesa

QUI = os.path.dirname(os.path.abspath(__file__))
RADICE = os.path.join(QUI, '..', 'dist')
RIF = os.path.join(QUI, '..', 'docs', 'inventario-controlli.json')
MENU_CHIUSO = 'menu-chiuso'   # voce di un menu «⋯» che non si apre: resta nell'inventario, conta come sparita, non è un controllo piccolo

RACCOGLI = """(radice) => {
  const r = radice ? document.querySelector(radice) : document.body; if (!r) return [];
  const vis = e => { const b = e.getBoundingClientRect(); const s = getComputedStyle(e); return b.width > 0 && b.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  const nome = e => (e.getAttribute('aria-label') || (e.labels && e.labels[0] && e.labels[0].innerText) || e.getAttribute('placeholder') || e.getAttribute('title') || e.innerText || e.value || '').replace(/\\s+/g, ' ').trim().slice(0, 80);
  return [...r.querySelectorAll('button, a[href], input:not([type=hidden]), select, textarea, summary, [role=button], [role=tab], [role=switch], [contenteditable=true]')]
    .filter(vis).map(e => { const b = e.getBoundingClientRect();
      return { tipo: e.getAttribute('role') || (e.tagName === 'INPUT' ? 'input:' + (e.type || 'text') : e.tagName.toLowerCase()), nome: nome(e),
        cls: (e.className && e.className.baseVal === undefined ? String(e.className) : '').split(' ').filter(Boolean).slice(0, 2).join('.'),
        w: Math.round(b.width), h: Math.round(b.height), menu: e.classList.contains('tendina-btn') }; });
}"""

AFFOLLATI = """(radice) => {   // regola prioritaria (03/12): > 5 azioni sorelle o barra che scorre → menu a tendina + tutorial
  const r = radice ? document.querySelector(radice) : document.body; if (!r) return [];
  const vis = e => { const b = e.getBoundingClientRect(); return b.width > 0 && b.height > 0; };
  const fuori = []; const nomeDi = c => (c.className && typeof c.className === 'string' ? c.className.split(' ')[0] : c.tagName.toLowerCase());
  const esenti = ['mese', 'gr-testa', 'anteprima-tema'];   // griglie di dati (giorni del mese/settimana) e campioni di colore: valori, non azioni
  for (const c of r.querySelectorAll('*')) {
    if (esenti.some(k => c.classList.contains(k))) continue;
    const az = [...c.children].filter(x => x.matches('button, [role=button], [role=tab]') && vis(x) && !x.classList.contains('voce-lista') && !x.closest('.tabbar'));
    if (az.length > 5) fuori.push(nomeDi(c) + ': ' + az.length + ' azioni sorelle');
    else if (az.length >= 3 && c.scrollWidth > c.clientWidth + 4 && getComputedStyle(c).overflowX !== 'visible') fuori.push(nomeDi(c) + ': barra che scorre (' + az.length + ' azioni)');
  }
  return fuori; }"""

AVVISI = []

def norm(s):
    return re.sub(r'\d+', '#', s)

def pulisci(pg):
    pg.keyboard.press('Escape'); pg.keyboard.press('Escape')
    pg.evaluate("document.querySelectorAll('.visore, .foglio-sfondo, .tendina-menu').forEach(e => e.remove()); document.querySelectorAll('dialog[open]').forEach(d => d.close())")

def schermata(pg, chiave, inv, tendine=True):
    # 24/12 (rosso in CI 51686654779): a freddo la Biblioteca si apre in 240-290 ms, quanto l'attesa fissa: si aspetta che lo scheletro («Carico») lasci il posto alla pagina
    pg.wait_for_function("() => !document.querySelector('main .scheletro')", timeout=15000); pg.wait_for_timeout(250)
    for a in pg.evaluate(AFFOLLATI, '.visore' if chiave.endswith(('quiz domanda', 'quiz dopo scelta')) else 'main'):
        AVVISI.append(chiave + ' · ' + a)
    inv[chiave] = pg.evaluate(RACCOGLI, 'main') + [dict(c, zona='testata') for c in pg.evaluate(RACCOGLI, 'header')]
    if not tendine: return
    n = pg.locator('main button.tendina-btn, header button.tendina-btn').count()
    for i in range(n):
        b = pg.locator('main button.tendina-btn, header button.tendina-btn').nth(i)
        if not b.is_visible(): continue
        etichetta = b.get_attribute('aria-label') or 'menu %d' % i
        # 19/12 (audit n. 13): un menu che non si apre resta nell'inventario come tale (prima spariva in silenzio)
        if attesa(lambda: b.click(timeout=3000)) and attesa(lambda: pg.wait_for_selector('.tendina-menu', timeout=2000)):
            inv[chiave + ' › ⋯ ' + norm(etichetta)] = pg.evaluate(RACCOGLI, '.tendina-menu')
        else:
            inv[chiave + ' › ⋯ ' + norm(etichetta)] = [{'tipo': MENU_CHIUSO, 'nome': '(il menu non si apre: %s)' % attesa.errore[:80], 'w': 0, 'h': 0}]
        pulisci(pg)

def raccogli():
    srv, _ = servi(RADICE)
    URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')  # K-12: proprietario locale esplicito
    inv = {}
    with sync_playwright() as p:
        br = p.chromium.launch()
        for misura, vp in [('360', {'width': 360, 'height': 780}), ('1280', {'width': 1280, 'height': 800})]:
            ctx = br.new_context(viewport=vp, locale='it-IT', service_workers='block', bypass_csp=True)
            pg = ctx.new_page(); pg.clock.set_fixed_time('2026-12-03T09:00:00'); pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_timeout(600); pulisci(pg)
            if misura == '360':
                inv['barra schede'] = pg.evaluate(RACCOGLI, '.tabbar')
            for s in ['oggi', 'studio', 'biblioteca', 'appunti', 'altro', 'task', 'note', 'cerca']:
                pg.evaluate("s => { UI.altroSez = null; UI.studioSub = null; vai(s); }", s); pulisci(pg)
                schermata(pg, misura + ' · ' + s, inv, misura == '360')
            for v in ['giorno', 'settimana', 'mese', 'agenda']:
                pg.evaluate("v => { UI.vista = v; vai('cal'); }", v); pulisci(pg)
                if v == 'agenda':   # U-020 (08/12): il primo disegno ha 14 giorni; un tocco su «Mostra i giorni successivi» ne aggiunge 60 (⊇ i 60 di prima)
                    pg.evaluate("() => { const b = document.querySelector('.agenda-altro button'); if (b) b.click(); }")
                schermata(pg, misura + ' · cal ' + v, inv, misura == '360')
            if misura == '360':
                for sez in ['aspetto', 'studio', 'calendario', 'dati']:
                    pg.evaluate("s => { UI.altroSez = s; vai('altro'); }", sez); pulisci(pg)
                    # 25/12: «Studio e AI» e «Calendario» si piegano con un chunk a parte. Aperto prima della piega, il blocco restava chiuso e i nomi vuoti («stem_calcolo» per «Fisica»): rosso a caso
                    if sez in ('studio', 'calendario'): pg.wait_for_selector('main .pagina.set-pilota', timeout=15000)
                    pg.evaluate("document.querySelectorAll('main details').forEach(d => d.open = true)")
                    schermata(pg, misura + ' · altro › ' + sez, inv)
                # sessione quiz (la schermata pilota)
                pg.evaluate("UI.altroSez = null; vai('studio')")
                pg.wait_for_function("() => (!!trovaScheda('C-3.1.1-1'))", timeout=15000)
                pg.evaluate('''async () => { const t = trovaScheda('C-3.1.1-1');
                  const f = [{id:'inv-mcq',sk:t.s.id,t:'mcq',lv:'Sbarramento',q:'Quanta energia?',o:['10','20','30','40','50'],e:'Dieci.'},
                             {id:'inv-fill',sk:t.s.id,t:'fill',lv:'Completamento',q:'Il risultato è ……',a:['42'],show:'42',e:'Quarantadue.'}];
                  await QuizApp.apri(t.pk,t.m,t.micro,t.s,()=>f,{occh:'Inventario',titolo:'Quiz inventario',modo:'neuro',verifica:true}); }''')
                pg.wait_for_selector('.qz-domanda'); pg.wait_for_timeout(400)
                inv['360 · quiz domanda'] = pg.evaluate(RACCOGLI, '.visore')
                AVVISI.extend('360 · quiz domanda · ' + a for a in pg.evaluate(AFFOLLATI, '.visore'))
                opz = pg.locator('.visore button.qz-opz-b').first
                if opz.count():
                    opz.click(); pg.wait_for_timeout(300)
                    inv['360 · quiz dopo scelta'] = pg.evaluate(RACCOGLI, '.visore')
            ctx.close()
        br.close()
    srv.shutdown()
    return inv

def riassumi(inv):
    """Puro (test/inventario_casi.py): totale dei controlli, controlli sotto 24 px, firme per il confronto col riferimento."""
    tot = sum(len(v) for v in inv.values())
    piccoli = sorted({'%s · %s (%d×%d)' % (k, c['nome'] or c['tipo'], c['w'], c['h']) for k, v in inv.items() for c in v
                      if min(c['w'], c['h']) < 24 and c['tipo'] not in ('input:checkbox', 'input:radio', MENU_CHIUSO)})
    firme = {k: sorted({norm(c['tipo'] + ' | ' + c['nome']) for c in v if c['nome']}) for k, v in inv.items()}
    return tot, piccoli, firme

def spariti(rif, firme):
    return ['%s → %s' % (k, n) for k, v in rif.items() for n in v if n not in set(firme.get(k, []))]

def main():
    inv = raccogli()
    tot, piccoli, firme = riassumi(inv)
    os.makedirs(os.path.join(QUI, 'artifacts'), exist_ok=True)
    with open(os.path.join(QUI, 'artifacts', 'inventario-completo.json'), 'w', encoding='utf-8') as f:
        json.dump({'schermate': inv, 'sotto_24px': piccoli}, f, ensure_ascii=False, indent=1)
    print('schermate %d · controlli %d · sotto 24 px %d' % (len(inv), tot, len(piccoli)))
    avv = sorted(set(AVVISI))
    print('regola menu + tutorial: %d schermate da raccogliere in un menu (avviso, non blocca)' % len(avv))
    for a in avv: print('   ⚠ ' + a)
    if '--aggiorna' in sys.argv:
        with open(RIF, 'w', encoding='utf-8') as f: json.dump(firme, f, ensure_ascii=False, indent=1)
        print('riferimento scritto: docs/inventario-controlli.json\nTUTTO OK'); return
    rif = json.load(open(RIF, encoding='utf-8'))
    via = spariti(rif, firme)
    if via:
        print(' FAIL controlli spariti rispetto al riferimento (%d):' % len(via))
        for s in via[:25]: print('       ' + s)
        sys.exit(1)
    print('  ok  nessun controllo sparito (%d schermate di riferimento)\nTUTTO OK' % len(rif))

if __name__ == '__main__':
    main()
