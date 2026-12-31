"""31/12/2026 (dalla prova u188, instabile a macchina lenta: 14 su 48 e 13 su 48 su main): due casi in cui un suggerimento non nasceva.
A) Il suggerimento della schermata sotto (Oggi) è aperto quando si apre un foglio: resta coperto, non si può toccare, e bloccava quelli del foglio. Ora lascia il
   posto senza risultare visto, e torna un'altra volta. Vale per ogni foglio: la cura sta in Aiuti.uno, da cui passano tutti.
B) La riga «Avanzate» passa in vista ed esce prima che il suggerimento nasca: se torna in vista, il suggerimento compare.
Sempre: mai due suggerimenti insieme. Chromium, 360 px, zero rete, nessun servizio simulato."""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attesa, chiudi_rete, MASCOTTE_SPENTA
DIST = os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist'); srv, BASE = servi(DIST); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
    if not c: err.append(m)
# Quanti suggerimenti ci sono, quali, e se il pulsante del primo si può toccare davvero (niente sopra)
STATO = """() => { const a = [...document.querySelectorAll('.aiuto')], b = a[0]?.querySelector('button'), r = b?.getBoundingClientRect(), e = r && document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
  return { chi: a.map(x => x.dataset.aiuto), tocca: !!e && e.closest('.aiuto') === a[0], visti: imp().aiutiVisti }; }"""
VISTI = """no => new Promise(fatto => conAiuti(async () => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); document.querySelectorAll('.foglio-sfondo').forEach(d => d.remove()); vai('cal'); const i = imp(); i.aiutiVisti = Aiuti.ELENCO.map(a => a.id).filter(x => !no.includes(x)); await Stato.salva(i, true); vai('oggi'); fatto(); }))"""
RIGA = 'details.pai-avanzate > summary'
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome', reduced_motion='reduce'); chiudi_rete(c, forza=True)
    c.add_init_script('window.__aiutiAuto = true'); c.add_init_script(MASCOTTE_SPENTA); g = c.new_page(); g.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    g.goto(ruolo_url(BASE + 'index.html', 'owner')); g.wait_for_selector('.tabbar')
    esce = lambda i, t=6000: bool(attesa(g.wait_for_selector, '.aiuto[data-aiuto="%s"]' % i, timeout=t))

    # A, foglio vero: «Crea piano» aperto sopra il suggerimento di Oggi
    g.evaluate(VISTI, ['adesso', 'paiavanzate']); ok(esce('adesso'), 'A Oggi: il suo suggerimento è aperto')
    g.evaluate('() => PianiAI.apri()'); g.wait_for_selector('.pai-base .prof-riga'); g.locator(RIGA).scroll_into_view_if_needed(); si = esce('paiavanzate'); t = g.evaluate(STATO)
    ok(si and t['chi'] == ['paiavanzate'] and t['tocca'], 'A «Crea piano»: compare quello di «Avanzate», uno solo, e si può toccare', t); ok('adesso' not in t['visti'], 'A quello di Oggi non risulta visto')
    g.evaluate("() => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); document.querySelectorAll('.foglio-sfondo').forEach(d => d.remove()); vai('cal'); vai('oggi'); }"); ok(esce('adesso'), 'A tornando su Oggi il suo suggerimento ricompare')

    # A, un foglio qualsiasi: la regola è una, non riguarda solo «Crea piano»
    g.evaluate(VISTI, ['adesso', 'paiavanzate']); esce('adesso')
    g.evaluate("() => { foglio({ titolo: 'Prova', corpo: h('div', null, h('details.pai-avanzate', null, h('summary', null, 'Riga'))) }); Aiuti.uno('paiavanzate'); }"); si = esce('paiavanzate', 3000); t = g.evaluate(STATO)
    ok(si and t['chi'] == ['paiavanzate'] and t['tocca'], 'A un foglio qualsiasi: stesso comportamento', t)

    # Quello aperto DENTRO il foglio in cima non lo chiude nessuno: né un secondo dello stesso foglio, né uno della schermata sotto (chiesto da D)
    g.evaluate("() => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); document.querySelectorAll('.foglio-sfondo').forEach(d => d.remove()); }"); g.evaluate(VISTI, ['paiavanzate', 'paischede', 'adesso', 'oggipiega']); esce('adesso')
    g.evaluate("() => { foglio({ titolo: 'Prova', corpo: h('div', null, h('details.pai-avanzate', null, h('summary', null, 'Riga')), h('div', { style: { height: '60px' } }), h('div.pai-parti', null, 'Altra riga')) }); Aiuti.uno('paiavanzate'); }"); si = esce('paiavanzate', 3000)
    g.evaluate("() => { Aiuti.uno('paischede'); Aiuti.uno('oggipiega'); }"); t = g.evaluate(STATO); n = g.evaluate("() => !!document.querySelector('dialog[open] ' + Aiuti.ELENCO.find(a => a.id === 'paischede').sel)")
    ok(si and n and t['chi'] == ['paiavanzate'] and 'paiavanzate' not in t['visti'], 'dentro il foglio in cima: un secondo suggerimento non chiude quello aperto', [n, t])
    g.evaluate("() => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); document.querySelectorAll('.foglio-sfondo').forEach(d => d.remove()); }")

    # Nella stessa schermata resta la regola di prima: il secondo aspetta che il primo si chiuda
    g.evaluate(VISTI, ['adesso', 'oggipiega']); esce('adesso'); g.evaluate("() => Aiuti.uno('oggipiega')"); t = g.evaluate(STATO); ok(t['chi'] == ['adesso'], 'stessa schermata: quello aperto resta, il secondo aspetta', t)

    # B: la riga entra in vista ed esce prima che il suggerimento nasca, poi torna
    g.evaluate(VISTI, ['paiavanzate']); g.evaluate("() => { window.__uno = 0; const f = Aiuti.uno; Aiuti.uno = (...x) => { f(...x); if (x[0] === 'paiavanzate') window.__uno++; }; PianiAI.apri(); }"); g.wait_for_selector('.pai-base .prof-riga')
    g.evaluate("""async s => { const r = document.querySelector(s); let z = r; while (z && !(z.scrollHeight > z.clientHeight + 5 && /auto|scroll/.test(getComputedStyle(z).overflowY))) z = z.parentElement; window.__z = z;
      await new Promise(v => { const io = new IntersectionObserver(e => { if (e[0].intersectionRatio >= 1) { io.disconnect(); v(); } }, { threshold: 1 }); setTimeout(() => { io.observe(r); r.scrollIntoView({ block: 'center' }); }, 350); }); await new Promise(requestAnimationFrame); z.scrollTop = 0; }""", RIGA)
    g.wait_for_function('() => window.__uno > 0'); t = g.evaluate(STATO); ok(t['chi'] == [], 'B la riga è già uscita di vista: nessun suggerimento per aria', t)
    g.locator(RIGA).scroll_into_view_if_needed(); si = esce('paiavanzate', 4000); t = g.evaluate(STATO); ok(si and t['chi'] == ['paiavanzate'], 'B la riga torna in vista: il suggerimento compare', t)
    g.locator('.aiuto button', has_text='Ho capito').click() if si else None; n = g.evaluate('() => window.__uno'); ok('paiavanzate' in g.evaluate(STATO)['visti'], 'B chiuso con «Ho capito»: visto')
    b.close()
srv.shutdown(); print('TUTTO OK aiuti_coperti' if not err else 'FALLITI: %d' % len(err)); sys.exit(1 if err else 0)
