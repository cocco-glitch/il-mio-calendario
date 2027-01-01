"""16/12/2026 (L6 di «A lezione con Wind», scheda docs/scouting/2026-12-15-lezione-con-wind.md): banco di fedeltà della lezione.
STRUMENTO di misura, non test della suite. Percorso reale: Lezione.apri → «Dividi» → una schermata per concetto → Avanti fino in fondo.

Dati (--dati, JSON, mai nel repo: contiene testo dei libri): [{id, lingua, materia, nome, fonte, stampDa, pagine: [testo, …]}], pagine
consecutive di un libro; stampDa = pagina stampata della prima (mappa a un tratto). Ogni voce diventa un libro della Biblioteca col
testo nella cache del lettore, come un PDF già letto.

Via dell'artefatto (dist-artefatto/): `sample` del visore finto che RIPETE le risposte di --risposte (prompt → testo) e REGISTRA i
prompt nuovi in --prompt: si gira finché non ne restano (1° giro «Dividi», 2° spiegazioni, 3° misura). Le risposte le scrive Claude
fuori dall'app, con lo stesso prompt (nessuna spesa). Tempo alla prima riga = solo la parte dell'app (il tempo del modello non c'è).
Nella PWA le chiavi gratuite sono nascoste (decisione del 13/12) e la chiave Claude costa: nessuna via PWA.
Le domande di verifica non si chiedono (risposta vuota, a 0 token): il banco misura la spiegazione.

Uscita (--uscita, JSON): per lezione e schermata concetto, pagine, testo, modello, citazioni a 0 token (Lezione.citazioni), controllo
delle parole (Lezione.controllo, intervento 7, se c'è) e tempi: prima riga dall'apertura, attesa a ogni «Avanti».
Uso: python3 test/corpus/banco_lezione.py --dati l.json --risposte r.json --prompt p.json --uscita u.json [--carattere ironico]
(P) 20/12: con --carattere la spiegazione porta il profilo; l'uscita dice per schermata l'esito di Numeri.fedele ('' = fedele).
"""
import argparse, json, os, sys, time
QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(QUI, '..')); sys.path.insert(0, QUI)
from playwright.sync_api import sync_playwright
from comune import servi, MASCOTTE_SPENTA
from divieto import controlla

a = argparse.ArgumentParser()
a.add_argument('--dati', required=True)
a.add_argument('--risposte', default='')
a.add_argument('--prompt', default='')
a.add_argument('--uscita', required=True)
a.add_argument('--livello', default='media')
a.add_argument('--carattere', default='')   # (P) 20/12: carattere di Wind (amichevole, diretto, coach, professore, ironico)
arg = a.parse_args()
DATI = json.load(open(arg.dati))
if arg.prompt: controlla(DATI)   # i prompt scritti li legge un modello; ripetere risposte registrate no
RISPOSTE = json.load(open(arg.risposte)) if arg.risposte and os.path.exists(arg.risposte) else {}
RAD = os.path.abspath(os.path.join(QUI, '..', '..'))
srv, BASE = servi(os.path.join(RAD, 'dist-artefatto'))

# Visore finto: risposta registrata o, se manca, prompt annotato e una risposta segnaposto (il giro dopo la avrà).
SAMPLE = """window.__nuovi = []; window.__risp = %s; window.claude = { use: async c => c !== 'sample' ? null : async (turni, o) => {
  const p = turni.map(t => typeof t.content === 'string' ? t.content : (t.content || []).filter(x => x.type === 'text').map(x => x.text).join('\\n')).join('\\n');
  if (p.includes('domande di verifica')) return { text: JSON.stringify({ domande: [] }), modelTierApplied: o.modelTier, modelApplied: null };
  let t = window.__risp[p];
  if (t === undefined) { window.__nuovi.push(p); t = p.includes('Dividi queste pagine') ? '{}' : 'SEGNAPOSTO [p. 0]'; }
  if (o.onText) { o.onText({ text: 'Thinking...', delta: '' }); o.onText({ text: t.slice(0, 40), delta: t.slice(0, 40) }); }
  return { text: t, modelTierApplied: o.modelTier, modelApplied: 'risposta registrata' }; } };""" % json.dumps(RISPOSTE, ensure_ascii=False)
PRONTA = """() => { const m = document.querySelector('.lz-modello'), t = document.querySelector('.lz-testo');
  if (!m || !t) return document.querySelector('.visore') && /Non riesco a preparare/.test(document.querySelector('.visore').innerText) ? 'errore' : false;
  if (/non è riuscito/.test(t.innerText)) return 'errore';
  return m.textContent && m.textContent !== 'Wind scrive…' && !t.querySelector('.scheletro') ? 'ok' : false; }"""

uscita = {'livello': arg.livello, 'carattere': arg.carattere, 'lezioni': []}
with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(SAMPLE); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); pg.set_default_timeout(300000); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)[:200]))
    pg.goto(BASE + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')")
    if arg.carattere: pg.evaluate("k => { const i = imp(); i.carattereWind = k; Stato.salva(i); }", arg.carattere)
    for L in DATI:
        lid, k = 'bl-' + L['id'], len(L['pagine'])
        pg.evaluate("""([id, L, k, liv]) => { MemoriaIA.nota('spiegazioni', 'livello', 'livello lezione ' + L.materia.toLowerCase(), liv);
          return Promise.all([Stato.salva({ id, type: 'libro', updatedAt: 0, nome: L.nome, materia: L.materia, fonte: 'mano',
            mappa: { fonte: 'mano', affidabilita: 'esatta', tratti: [{ pdfDa: 1, pdfA: k, stampDa: L.stampDa }] }, pdf: [{ nome: L.id + '.pdf', id: 'locale-' + id, versione: 'v1', pagine: k }] }),
          TestoPdf.inCache('bib:locale-' + id, 'eol', L.pagine)]); }""", [lid, L, k, arg.livello])
        pagine = list(range(1, k + 1))
        # tempo alla prima riga: dall'apertura al primo paragrafo con testo (in arrivo o completo)
        pg.evaluate("""() => { window.__t0 = performance.now(); window.__prima = null; const o = new MutationObserver(() => {
          const p = document.querySelector('.lz-testo p'); if (p && p.textContent.trim() && window.__prima === null) { window.__prima = performance.now() - window.__t0; o.disconnect(); } });
          o.observe(document.body, { childList: true, subtree: true, characterData: true }); }""")
        pg.evaluate("([id, p]) => { void Lezione.apri(id, p); }", [lid, pagine])
        attese, errori = [], []
        while True:
            t1 = time.time()
            stato = pg.wait_for_function(PRONTA).json_value()
            attese.append(round(time.time() - t1, 2))
            if stato == 'errore':
                errori.append(pg.evaluate("() => (document.querySelector('.lz-testo') || document.querySelector('.visore')).innerText.slice(0, 200)"))
            fine = pg.evaluate("() => { const b = document.querySelector('.lz-nav .btn:not(.neutro)'); return !b || b.textContent === 'Fine'; }")
            if fine: break
            pg.click('.lz-nav .btn:not(.neutro)')
        prima = pg.evaluate("() => window.__prima")
        lz = pg.evaluate("""([id, p, testi]) => { const z = Lezione.prendi(Lezione.idDi(id, p)); if (!z) return null; const lib = Stato.prendi(id);
          const et = p.map(n => String(MappaPagine.aStampata(lib.mappa, n))), t = p.map((n, i) => ({ n, s: et[i], testo: testi[i] }));
          return { etichette: et, schermate: z.schermate.map(s => ({ concetto: s.concetto, pagine: s.pagine.map(n => String(MappaPagine.aStampata(lib.mappa, n))),
            testo: s.testo, modello: s.modello || '', citazioni: Lezione.citazioni(s.testo, et), fedele: Numeri.fedele(s.testo, testi.join(' ')),
            parole: typeof Lezione.controllo === 'function' ? Lezione.controllo(s.testo, t) : null })) }; }""", [lid, pagine, L['pagine']])
        pg.evaluate("() => document.querySelectorAll('.visore').forEach(v => v.remove())")
        uscita['lezioni'].append({'id': L['id'], 'lingua': L['lingua'], 'materia': L['materia'], 'primaRigaMs': round(prima) if prima is not None else None,
                                  'attese': attese, 'errori': errori, **(lz or {})})
        print(L['id'], 'schermate', len((lz or {}).get('schermate', [])), 'prima riga ms', prima, 'attese', attese, 'errori', errori[:1], flush=True)
    nuovi = pg.evaluate('() => window.__nuovi')
    uscita['nuovi'] = len(nuovi)
    if arg.prompt: json.dump(nuovi, open(arg.prompt, 'w'), ensure_ascii=False, indent=1)
    print('prompt senza risposta:', len(nuovi))
    uscita['erroriPagina'] = perr
    b.close()
json.dump(uscita, open(arg.uscita, 'w'), ensure_ascii=False, indent=1)
print('errori della pagina:', perr[:3])
