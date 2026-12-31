"""N59 (27/12/2026, soglia di D): il layout nuovo dentro Claude. Build vera dell'artefatto, con archivio, utente e risposte di Claude finti (contratto 0.2.111).
- dieci gesti a layout spento e gli stessi dieci ad acceso: stessi record, tutti nella copia di Claude, e un secondo dispositivo li ritrova tutti;
- l'interruttore funziona nei due versi coi soli tasti, e la scelta regge la riapertura. Dati inventati."""
import json, sys
from playwright.sync_api import sync_playwright
from comune import RADICE, artefatto, attendi_async, attesa, chiudi_rete, ruolo_url, servi
from comune_finequiz import QUIZ, rispondi, via_avvisi
SCHEDA = None; srv, BASE = servi(artefatto()); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
    if not c: err.append(m)
FINTO = """window.__db = JSON.parse(%s); window.__chieste = 0; { const D = __db, p = () => new Promise(r => setTimeout(r, 5)), copia = x => x && JSON.parse(JSON.stringify(x));
  const unisci = (a, b) => { for (const k in b) if (b[k] && typeof b[k] === 'object' && !Array.isArray(b[k]) && a[k] && typeof a[k] === 'object') unisci(a[k], b[k]); else a[k] = b[k]; };
  const col = n => ({ get: async () => { await p(); return { docs: Object.keys(D[n] || {}).map(id => { const d = copia(D[n][id]); return { id, data: () => d }; }), metadata: { fromCache: false } }; },
    doc: id => ({ get: async () => { await p(); const d = copia((D[n] || {})[id]); return { exists: !!d, data: () => d }; }, set: async d => { await p(); (D[n] ||= {})[id] = copia(d); },
      update: async d => { await p(); if (!D[n]?.[id]) throw Object.assign(new Error('manca'), { code: 'invalid_argument' }); unisci(D[n][id], copia(d)); } }) });
  const chiedi = async (turni, o) => { __chieste++; return { text: JSON.stringify({ risposta: 'La mitosi divide una cellula in due.', azioni: [] }), modelTierApplied: o.modelTier, modelApplied: null }; };
  window.claude = { use: async n => n === 'db' ? { collection: col } : n === 'user' ? { id: async () => 'u1', isOwner: async () => true } : n === 'sample' ? chiedi : null }; }"""
NUVOLA = "() => typeof Artefatto !== 'undefined' && Artefatto.nuvola.stato === 'ok'"
SU = "() => { const D = Object.values(__db['data/users/u1'] || {}), r = new Set(D.flatMap(d => Object.keys(d.r || {})).concat(D.filter(d => d.z).map(d => d.z.id))); return [...Stato.rec.values()].filter(x => !x.deleted && !r.has(x.id)).map(x => x.id); }"
RECORD = "() => JSON.stringify([...Stato.rec.values()].filter(r => r.type !== 'impostazioni').map(r => [r.type, r.titolo || r.nome || '', r.fatto ?? null, !!r.deleted, r.esito ?? null]).sort())"
VOCI = "() => [...document.querySelectorAll('.tabbar .tab-eti')].map(e => e.textContent).join()"
def apri(b, acceso, db='{}'):
    c = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(c, forza=True); c.add_init_script(FINTO % json.dumps(db))
    g = c.new_page(); g.set_default_timeout(15000); g.on('pageerror', lambda e: ok(False, 'nessun errore di pagina', str(e)[:300])); g.goto(BASE + 'index.html'); g.wait_for_selector('.tabbar')
    if acceso: g.evaluate("() => localStorage.setItem('imc-rami', '1')"); g.reload(); g.wait_for_selector('.rm-ing')
    g.wait_for_function(NUVOLA, timeout=30000); return g
def dieci(g, acceso):
    n = 0; vai = lambda i: g.locator('.tabbar button').nth(i).click(); chiudi = lambda: g.evaluate("() => document.querySelectorAll('dialog[open]').forEach(d => d.close())")
    for t in ('Visita', 'Lezione'): g.evaluate('() => { apriEvento(); }'); g.locator('dialog[open] .modulo input[type=text], dialog[open] .modulo input:not([type])').first.fill(t); g.locator('dialog[open] button', has_text='Salva').first.click(); g.wait_for_function("t => Stato.tutti('evento').some(e => e.titolo === t)", arg=t); chiudi(); n += 1   # 1-2
    vai(1); g.evaluate("() => Stato.salva({ id: 'pr1', type: 'task', updatedAt: 0, titolo: 'Quaderno', scadenza: ymd(oggi()), priorita: 0, fatto: false })"); n += 1   # 3
    g.evaluate("() => Stato.salva({ ...Stato.prendi('pr1'), fatto: true })"); n += 1   # 4
    g.evaluate("() => Stato.elimina(Stato.tutti('evento').find(e => e.titolo === 'Visita').id)"); n += 1   # 5
    vai(3); g.evaluate("async () => { await caricaChunk('cartelle.js', () => typeof Cartelle !== 'undefined'); await Stato.salva({ id: 'l1', type: 'libro', updatedAt: 0, nome: 'Biologia', materia: 'BIO', pdf: [], fonte: 'auto', mappa: null }); await Cartelle.sposta(['l1'], await Cartelle.crea('Semestre')); }"); n += 1   # 6
    vai(2); g.evaluate("() => Stato.salva({ id: 'ap1', type: 'appunto', updatedAt: 0, titolo: 'Appunto', testo: 'Una riga.', materia: 'BIO' })"); n += 1   # 7
    g.evaluate("t => { trovaScheda = () => JSON.parse(t); }", SCHEDA); g.evaluate(QUIZ, [3, 'neuro', False]); g.wait_for_selector('.qz-domanda'); rispondi(g, sbaglia=(1,)); g.wait_for_selector('.qz-livelli', state='attached'); fine = g.locator('.rm-fq').count() > 0; via_avvisi(g); g.click('.visore-testa > .btn-testo'); g.locator('.visore').wait_for(state='detached'); n += fine == acceso   # 8
    if acceso: vai(4)
    else: g.evaluate("() => caricaChunk('mascotte.js', () => typeof Mascotte !== 'undefined').then(() => { Mascotte.apri(); })")
    q = g.locator('.rm-w input, .masc-corpo input').first; q.fill('Che cos’è la mitosi?'); q.press('Enter'); n += attesa(g.wait_for_function, "() => __chieste > 0 && /divide una cellula in due/.test(document.querySelector('.rm-w, .masc-corpo').innerText)", timeout=20000); chiudi()   # 9
    g.evaluate("() => Stato.salva({ ...imp(), tema: 'scuro' }).then(applicaTema)"); n += g.evaluate("() => imp().tema") == 'scuro'; return n   # 10
with sync_playwright() as p:
    b = p.chromium.launch(); srv2, casa = servi(RADICE); c = b.new_context(service_workers='block'); chiudi_rete(c, forza=True); g = c.new_page()
    g.goto(ruolo_url(casa + 'index.html', 'owner')); g.wait_for_selector('.tabbar'); attendi_async(g, "async () => { const B = await Banca.carica(3); return Object.keys(B.schede).some(k => k[0] === 'C' && trovaScheda(k)); }", timeout=15000)
    SCHEDA = g.evaluate("() => { const t = trovaScheda('C-3.1.1-1'); return JSON.stringify({ pk: t.pk, m: t.m, micro: t.micro, s: t.s }); }"); c.close(); srv2.shutdown(); rec = {}
    for acceso in (False, True):
        nome = 'acceso' if acceso else 'spento'; g = apri(b, acceso); n = dieci(g, acceso); ok(n == 10, '%s: dieci gesti su dieci' % nome, n); rec[acceso] = g.evaluate(RECORD)
        manca = None if attesa(g.wait_for_function, '() => !(%s)().length && (%s)()' % (SU, NUVOLA), timeout=30000) else g.evaluate(SU); ok(manca is None, '%s: ogni record è nella copia di Claude' % nome, manca)
        db = g.evaluate('() => JSON.stringify(__db)'); g.context.close(); z = apri(b, acceso, db); ok(attesa(z.wait_for_function, "a => (%s)() === a" % RECORD, arg=rec[acceso], timeout=20000), '%s: un altro dispositivo ritrova gli stessi %d record' % (nome, len(json.loads(rec[acceso]))), z.evaluate(RECORD)[:400]); z.context.close()
    ok(rec[False] == rec[True] and len(json.loads(rec[True])) > 8, 'acceso e spento lasciano gli stessi %d record' % len(json.loads(rec[True])), [x for x in zip(json.loads(rec[False]), json.loads(rec[True])) if x[0] != x[1]][:4])
    # l'interruttore, coi tasti
    g = apri(b, False); giri = 0
    for i in range(2):
        g.locator('.tabbar button', has_text='Altro').click(); g.locator('.riga-gruppo, .tessera-altro', has_text='Aspetto').first.click(); g.locator('[aria-label^="Barra e vista iniziale"][data-layout]').click(); s = g.locator('label, .riga, .campo', has_text='Nuovo layout (in prova)').locator('select').last; s.select_option('si'); g.locator('dialog[open] .foglio-testa button').first.click(); g.wait_for_selector('.rm-ing')
        g.reload(); g.wait_for_selector('.rm-ing'); su = g.evaluate(VOCI) == 'Home,Calendario,Studio,Biblioteca,Wind'; g.click('.rm-ing'); g.click('.rm-radici button:has-text("Layout")'); g.wait_for_selector('.tabbar >> text=Altro'); g.reload(); g.wait_for_selector('.tabbar >> text=Altro'); giri += su and g.locator('.rm-ing').count() == 0
    ok(giri == 2, 'l’interruttore accende e spegne, e la scelta regge la riapertura: %d giri su 2' % giri); b.close()
srv.shutdown(); print('TUTTO OK rami_claude' if not err else 'FALLITI: %d' % len(err)); sys.exit(1 if err else 0)
