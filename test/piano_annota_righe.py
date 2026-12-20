"""Voce 4a (20/12/2026, B con l'ok dell'utente): annotazione AI dell'indice a righe compatte, nella build artefatto (Chromium 360×780).
Prima: JSON da ~50 token a unità e 1.800 token a chiamata → in un libro da 150 sezioni solo ~31% annotate (densità e concetti), il resto
a valori fissi. Ora: righe «UID|densità|applicazioni|priorità|concetti», ≤ 100 unità e uscita proporzionale a chiamata, «FINE» in coda.
Nota: nell'artefatto Artefatto.invia non passa maxOut a sample (07-artefatto.ts:160), quindi il taglio a 1.800 token colpiva la PWA con le chiavi;
il rosso → verde della copertura è nella suite Node («Voce 4a…», AI finta che rispetta maxOut). Qui si prova il formato sul trasporto vero.
- A creaPiano con l'AI di Claude (sample del visore, trasporto vero di Artefatto.invia): 150 sezioni di fisiologia (IT), 3 chiamate al massimo,
    fonte 'ai', 100% delle unità con 3 concetti e densità dall'AI; il prompt chiede righe, non JSON.
- B 300 sezioni di economics (EN): 100% annotate in 3 chiamate.
- C un modello che risponde ancora in JSON resta valido (ripiego di leggiRighe).
- D 0 errori di pagina.
- E (voce 4b) argomento e prerequisiti salvati nelle unità con la logica «Per argomento»; menu «Ordine» nel wizard a 360 px.
Servizi simulati: window.claude.sample (risponde nel formato chiesto dal prompt, a tutte le unità), nessuna rete."""
import os, sys, subprocess
RAD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, os.path.join(RAD, 'test'))
from playwright.sync_api import sync_playwright
from comune import servi, MASCOTTE_SPENTA
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
# sample finto: annota tutte le unità nel formato chiesto dal prompt (righe o JSON); window.__json forza il JSON
SAMPLE = """(() => { window.__chiamate = []; window.__json = false;
  const C = ['canali voltaggio-dipendenti del sodio', 'periodo refrattario assoluto', 'conduzione saltatoria'];
  window.claude = { use: async c => c !== 'sample' ? null : async (turni, o) => {
    const t = turni.map(x => typeof x.content === 'string' ? x.content : JSON.stringify(x.content)).join('\\n');
    const uids = [...t.matchAll(/^(U\\d+) \\|/gm)].map(m => m[1]); window.__chiamate.push({ n: uids.length, righe: /UID\\|densità/.test(t), json: /"unita"/.test(t) });
    const text = window.__json || /"unita"/.test(t) ? JSON.stringify({ unita: uids.map(u => ({ uid: u, densita: 4, concettiChiave: C })) })
      : /A1=/.test(t) ? (() => { const tit = [...t.matchAll(/^U\\d+ \\| [^|]* \\| (.+)$/gm)].map(m => m[1]), arg = [...new Set(tit)];   // voce 4b: legenda, argomento, prerequisiti
          return arg.map((a, i) => 'A' + (i + 1) + '=' + a.split(' ').slice(0, 3).join(' ')).join('\\n') + '\\n' + uids.map((u, i) => u + '|4|1|0|A' + (arg.indexOf(tit[i]) + 1) + '|' + (i ? uids[i - 1] : '-') + '|' + C.join('; ')).join('\\n') + '\\nFINE'; })()
      : uids.map(u => u + '|4|1|0|' + C.join('; ')).join('\\n') + '\\nFINE';
    return { text, modelTierApplied: o.modelTier, modelApplied: null }; } };
})()"""
PIANO = """async ([testo, n]) => { await caricaChunk('piano-mappa.js', () => typeof MappaPiano !== 'undefined'); window.__chiamate = [];
  const v = { materiaCodice: 'BIO', archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: '2027-12-20', livelloPartenza: 'da_zero', livelloObiettivo: 2, gradino: 1,
    finestreSettimanali: [0, 1, 2, 3, 4, 5, 6].map(g => ({ giorno: g, inizio: '09:00', fine: '18:00' })), maxOreGiorno: 8, logica: 'argomento' };
  const r = await Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: true, testoIndice: testo, pid: 'ai-righe-' + n, titolo: 'Righe ' + n }));
  const u = r.piano ? r.piano.unita : [];
  return { fonte: r.fonte, chiamate: r.chiamate, n: u.length, annotate: u.filter(x => x.concettiChiave.length === 3 && x.densita === 4).length, arg: u.filter(x => x.arg && x.dip).length, logica: r.piano && r.piano.vincoliAI.logica, errore: (r.errore || '') + ' ' + (r.fatt && r.fatt.stato), uso: window.__chiamate }; }"""
IT = ["Il potenziale d'azione nei neuroni mielinizzati", 'Trasporto attivo e pompa sodio-potassio', 'Sinapsi chimiche e neurotrasmettitori', 'Contrazione del muscolo scheletrico']
EN = ['Price elasticity of demand and total revenue', 'Consumer surplus and market efficiency', 'Marginal cost and the supply curve', 'Monopoly pricing and deadweight loss']
indice = lambda b, n: '\n'.join(f'{i // 10 + 1}.{i % 10 + 1} {b[i % len(b)]} {i + 1} {3 + i * 2}' for i in range(n))
with sync_playwright() as pw:
    br = pw.chromium.launch()
    ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(SAMPLE); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    a = pg.evaluate(PIANO, [indice(IT, 150), 150])
    ok(a['fonte'] == 'ai' and a['n'] == 150 and a['annotate'] == 150, f"A 150 sezioni IT: {a['annotate']}/{a['n']} annotate, fonte {a['fonte']} {a['errore']}")
    ok(a['arg'] == 150 and a['logica'] == 'argomento', f"A voce 4b: argomento e prerequisiti salvati in {a['arg']}/150 unità, logica {a['logica']}")
    ok(1 <= len(a['uso']) <= 3 and all(x['righe'] and not x['json'] for x in a['uso']), f"A {len(a['uso'])} chiamate a sample con righe, non JSON: {a['uso']}")
    b = pg.evaluate(PIANO, [indice(EN, 300), 300])
    ok(b['n'] == 300 and b['annotate'] == 300 and len(b['uso']) == 3, f"B 300 sezioni EN: {b['annotate']}/{b['n']} annotate in {len(b['uso'])} chiamate {b['errore']}")
    pg.evaluate("() => { window.__json = true; }")
    c = pg.evaluate(PIANO, [indice(IT, 40), 40])
    ok(c['fonte'] == 'ai' and c['annotate'] == 40, f"C risposta in JSON ancora letta: {c['annotate']}/40")
    # E voce 4b: menu «Ordine» nel wizard a 360 px (Avanzate › Indice e AI), 4 voci, predefinita «Per argomento», nessuno scorrimento orizzontale
    pg.evaluate("() => { document.querySelectorAll('dialog, .visore, .foglio-sfondo').forEach(x => x.remove()); PianiAI.apri(false); }")
    pg.locator('details.pai-avanzate > summary').click(); pg.locator('details.pai-indice > summary').click()
    sel = pg.locator('details.pai-indice label.riga:has-text("Ordine") select')
    sel.scroll_into_view_if_needed()
    e = pg.evaluate("s => ({ v: s.value, o: [...s.options].map(x => x.text), w: document.documentElement.scrollWidth, r: s.getBoundingClientRect().right })", sel.element_handle())
    ok(e['v'] == 'argomento' and len(e['o']) == 4 and e['w'] <= 360 and e['r'] <= 360, f"E menu «Ordine»: {e}")
    if os.environ.get('FOTO'): pg.locator('details.pai-indice').screenshot(path=os.environ['FOTO'])
    ok(not perr, f'D 0 errori di pagina {perr[:2]}')
    br.close()
srv.shutdown()
print('TUTTO OK' if not err else f'{len(err)} FALLITI')
sys.exit(1 if err else 0)
