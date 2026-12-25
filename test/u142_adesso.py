"""U-142 (R9): il riassunto della card «Adesso» di Oggi (`StudiaOraUI.adesso`) ripeteva la prima voce e contava male.
Misurato l'08/12 (360 px, owner, rete chiusa): «🎯 Quiz da rifare (2) · … Poi: 1 ripasso + 3 carte + 2 quiz da rifare + … + Bio 2.2»
(la prima voce contata di nuovo, ordine fisso diverso dalla sessione, 4 voci di studio ridotte a un'etichetta senza numero);
«✏️ Da rifare · Bio 1.1 … Poi: Chi 2.2 + 3 errori» (3 = le schede da rifare compresa la prima, non gli errori).
Oracolo indipendente dal riassunto: le voci della sessione consigliata (`StudiaOra.componi`, senza pause e richiamo).
Controlli in tre scenari (A: dati del proprietario 08/12; B: tre schede da rifare; C: cinque sorgenti della coda, 12/11):
1) il riassunto comincia con la prima voce e «Poi» elenca SOLO le voci seguenti, una categoria per tipo, nell'ordine
   in cui arrivano nella sessione, ciascuna col suo numero (carte = carte dovute, quiz = al più QuizRifare.MAX);
2) singolare e plurale giusti; ogni pezzo ha un numero (nessuna etichetta nuda);
3) l'argomento della prima voce non si ripete in «Poi»; un argomento diverso si nomina una volta;
4) la card mostra lo stesso testo, senza scorrimento orizzontale a 360 px; nessun errore di pagina.
Allineamento 1 (ok dell'utente 08/12): il riquadro «Ripassa» (`widgetRipassa`, src/07-coda.ts) chiama «ripasso/ripassi» i ripassi
dei sotto-step, come «Adesso», anche nella riga della coda dei prossimi giorni (D: tetto di 10 min → 1 oggi e 1 in coda)."""
import os, re, sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

ETICHETTE = {'ripasso': ('ripasso', 'ripassi'), 'carte': ('carta', 'carte'), 'quiz': ('quiz da rifare', 'quiz da rifare'),
             'appunto': ('appunto', 'appunti'), 'concetti': ('verifica di concetti', 'verifiche di concetti'),
             'piano': ('ripasso del piano', 'ripassi del piano'), 'freddo': ('prova a freddo', 'prove a freddo'),
             'scheda': ('scheda da studiare', 'schede da studiare'), 'errore': ('scheda da rifare', 'schede da rifare')}
PEZZO = re.compile(r'^(\d+) (.+?)(?: \(([^()]+)\))?$')
# 04-simboli sostituisce le emoji con icone: si confronta il testo senza simboli e con gli spazi compattati
senza_simboli = lambda t: ' '.join(re.sub(r'[\U0001F000-\U0001FFFF\u2600-\u27BF\uFE0F]', ' ', t).split())
ATTESA = "() => { const c = document.querySelector('.card.adesso'); return !!c && !/…/.test(c.innerText); }"
VOCI = """() => { const a = StudiaOraUI.adesso(), vv = StudiaOra.componi(a.minuti).filter(v => v.tipo !== 'pausa' && v.tipo !== 'richiamo'), nc = Carte.conta();
  return { a, voci: vv.map(v => ({ tipo: v.tipo, titolo: v.titolo, et: v.k ? Studio.etichetta(v.k) : '' })), carte: nc.ripasso + nc.nuove,
    quiz: Math.min(QuizRifare.conta(ymd(oggi())), QuizRifare.MAX), dom: document.querySelector('.card.adesso > .tenue.piccolo').textContent,
    largo: document.documentElement.scrollWidth <= innerWidth && document.querySelector('.card.adesso').scrollWidth <= document.querySelector('.card.adesso').clientWidth }; }"""

def controlla(pg, nome):
    pg.wait_for_function(ATTESA, timeout=15000)
    x = pg.evaluate(VOCI); r, voci = x['a']['riassunto'], x['voci']
    print('     %s: %s' % (nome, r))
    ok(len(voci) >= 2, '%s: sessione con almeno due voci (%d)' % (nome, len(voci)))
    if not voci: return x
    prima, resto = voci[0], voci[1:]
    ok(r.startswith(prima['titolo']), '%s: comincia con la prima voce (%s)' % (nome, prima['titolo']))
    poi = r.split('. Poi: ', 1)[1] if '. Poi: ' in r else ''
    pezzi = [PEZZO.match(z) for z in poi.split(' + ')] if poi else []
    ok(all(pezzi), '%s: ogni pezzo di «Poi» ha un numero e un\'etichetta nota (%s)' % (nome, poi))
    # atteso: un pezzo per tipo, nell'ordine di prima comparsa fra le voci SEGUENTI
    ordine = list(dict.fromkeys(v['tipo'] for v in resto))
    conta = lambda t: x['carte'] if t == 'carte' else x['quiz'] if t == 'quiz' else sum(1 for v in resto if v['tipo'] == t)
    atteso = [(t, conta(t)) for t in ordine]
    inv = {e: t for t, (s, p) in ETICHETTE.items() for e in (s, p)}
    visto = [(inv.get(m.group(2), '?' + m.group(2)), int(m.group(1))) for m in pezzi if m]
    ok(visto == atteso, '%s: «Poi» = voci seguenti per tipo, in ordine, con i numeri giusti (visto %s, atteso %s)' % (nome, visto, atteso))
    ok(all(m.group(2) == ETICHETTE.get(inv.get(m.group(2), ''), ('', ''))[0 if int(m.group(1)) == 1 else 1] for m in pezzi if m),
       '%s: singolare e plurale giusti (%s)' % (nome, poi))
    ok(not prima['et'] or prima['et'] not in poi, '%s: l\'argomento della prima voce (%s) non si ripete in «Poi»' % (nome, prima['et']))
    altri = list(dict.fromkeys(v['et'] for v in resto if v['tipo'] in ('scheda', 'freddo') and v['et'] and v['et'] != prima['et']))
    ok(all(poi.count(e) == 1 for e in altri[:2]), '%s: gli altri argomenti di studio nominati una volta (%s)' % (nome, altri))
    ok(senza_simboli(x['dom']) == senza_simboli(r), '%s: la card mostra il riassunto (%r)' % (nome, x['dom'][:60]))
    ok(x['largo'], '%s: niente scorrimento orizzontale a 360 px' % nome)
    return x

DATI_C = """() => {
  Studio.schedeDi(Studio.trovaSotto('C2.1').sub).filter(x => x.tipo === 'P').forEach((x, i) => Studio.segna(x.id, { fatta: true, data: '2026-11-11', punteggio: i ? 80 : 50 }));
  const mz = Carte.nuovoMazzo('Mazzo adesso'); Carte.riempi(mz.id, [{ f: 'Uno', r: '1' }, { f: 'Due', r: '2' }, { f: 'Tre', r: '3' }]);
  const sk = Studio.schedeDi(Studio.trovaSotto('C2.1').sub)[0].id;
  Stato.salva({ id: 'sq-ad1', type: 'statq', updatedAt: 0, sk, n: 2, ok: 1, ultima: '', esito: true, neuro: { due: '2026-11-10' } });
  Stato.salva({ id: 'sq-ad2', type: 'statq', updatedAt: 0, sk, n: 2, ok: 0, ultima: '', esito: false, neuro: { due: '2026-11-12', tag: ['illusione_competenza'] } });
  Stato.salva(Appunti.nuovo({ id: 'ap-ad1', titolo: 'Osmosi', testo: '# Membrana\\nLa membrana è semipermeabile.\\n# Pressione\\nLa pressione osmotica dipende dalla concentrazione.', creato: '2026-11-11' }));
  Stato.salva({ id: 'pk-ai-ad', type: 'pacchetto', updatedAt: 0, contenuto: { formato: 'pacchetto-studio', versione: 1, tipo: 'piano', id: 'ai-ad', titolo: 'Piano adesso', aggiornato: '2026-11-01', origine: 'ai_neuro', giorniTeoria: 1,
    giorni: [{ data: '2026-11-12', voci: [{ k: 'C~ai-ad~u1~R1', t: '🔁 Ripasso 1 · Gas', uid: 'u1', livelloCognitivo: 1, isRipassoFSRS: true, min: 15 }] }] } });
}"""

def apri(b, quando):
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); errori = []
    pg.on('pageerror', lambda e: errori.append(str(e)))
    pg.clock.install(time=quando)
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.wait_for_function("() => Studio.pkStep().length >= 1", timeout=20000)
    # 26/12 (6g.1.bt): una simulazione del piano prevista oggi viene prima di tutto (oggi_prove.py); qui si guarda la sessione, quindi risulta già fatta
    pg.evaluate("""() => { for (const x of Studio.vociDelGiorno(oggi())) if (voceAvviabile(x.v)) Stato.salva({ id: 'sim-' + x.v.k, type: 'simulazione', updatedAt: 0, data: ymd(oggi()), ora: '06:00', fileId: 'app', nome: x.v.t, minuti: 9, limite: 9, piano: x.p.id, voce: x.v.k, errate: [] }); }""")
    ricarica(pg); return ctx, pg, errori

def ricarica(pg):
    pg.reload(); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => Studio.pkStep().length >= 1", timeout=20000)

with sync_playwright() as p:
    b = p.chromium.launch()
    # A) dati del proprietario, 08/12: prova a freddo e schede dello stesso argomento
    ctx, pg, errori = apri(b, '2026-12-08T07:00:00+01:00')
    a = controlla(pg, 'A')
    ok(len({v['et'] for v in a['voci']}) == 1 and a['voci'][0]['tipo'] == 'freddo', 'A: scenario con un solo argomento e la prova a freddo in testa (%s)' % [v['tipo'] for v in a['voci']])
    if '--foto' in sys.argv: pg.screenshot(path=os.environ.get('FOTO', 'u142') + '-A.png')
    # B) tre schede di Biologia con il quiz al 30%: la prima voce è «Da rifare», le altre due non si ricontano
    pg.evaluate("""() => { const out = []; for (const x of tutteLeSchede()) { if (x.s.tipo !== 'P' || Studio.fatta(x.s.id)) continue;
        if (!/^B/.test(x.sub.k) || out.some(o => o.k === x.sub.k)) continue; out.push({ id: x.s.id, k: x.sub.k }); if (out.length >= 3) break; }
      out.forEach(o => Cattura.salva(o.id, { pct: 30, giuste: 3, totale: 10 }, undefined, true)); }""")
    ricarica(pg)
    bb = controlla(pg, 'B')
    ok([v['tipo'] for v in bb['voci']].count('errore') == 3 and bb['voci'][0]['tipo'] == 'errore', 'B: scenario con tre «Da rifare», il primo in testa (%s)' % [v['tipo'] for v in bb['voci']])
    if '--foto' in sys.argv: pg.screenshot(path=os.environ.get('FOTO', 'u142') + '-B.png')
    ok(not errori, 'A/B: nessun errore di pagina (%s)' % errori[:2])
    ctx.close()
    # C) cinque sorgenti della coda il 12/11 (come v059_coda): quiz, ripasso, appunto, piano, carte, prova a freddo, schede
    ctx, pg, errori = apri(b, '2026-11-12T07:00:00+01:00')
    pg.evaluate(DATI_C); ricarica(pg)
    c = controlla(pg, 'C')
    ok(len({v['tipo'] for v in c['voci']}) >= 6, 'C: scenario con almeno sei tipi di voce (%s)' % [v['tipo'] for v in c['voci']])
    if '--foto' in sys.argv: pg.screenshot(path=os.environ.get('FOTO', 'u142') + '-C.png')
    ok(not errori, 'C: nessun errore di pagina (%s)' % errori[:2])
    # Allineamento 1: «Ripassa» usa la stessa parola di «Adesso» per i ripassi dei sotto-step
    RIP = "() => { const c = document.querySelector('.card.ripassa'); return c ? [...c.querySelectorAll(':scope > .tenue.piccolo')].map(e => e.textContent) : null; }"
    pg.evaluate("vaiStudio('carte')"); pg.wait_for_selector('.card.ripassa')   # 19/12 (Oggi a 3 elementi): il riquadro sta in Studio › Ripassa
    rc = pg.evaluate(RIP) or []
    ok(bool(rc) and rc[0].startswith('1 ripasso · 3 carte · '), 'C: «Ripassa» conta «1 ripasso» come «Adesso» (%s)' % rc[:1])
    ok(pg.evaluate("() => !/sotto-step/.test(document.querySelector('.card.ripassa')?.textContent || 'sotto-step')"), 'C: nessun «sotto-step» nel riquadro «Ripassa»')
    # D) tetto di 10 minuti e due sotto-step scaduti: 1 ripasso oggi, 1 in coda per i prossimi giorni
    pg.evaluate("""() => { const i = imp(); i.ripassoMinuti = 10; Stato.salva(i);
      Studio.schedeDi(Studio.trovaSotto('B2.1').sub).filter(x => x.tipo === 'P').forEach((x, n) => Studio.segna(x.id, { fatta: true, data: '2026-11-11', punteggio: n ? 80 : 60 })); }""")
    ricarica(pg); pg.evaluate("vaiStudio('carte')"); pg.wait_for_selector('.card.ripassa', state='attached')
    rd = pg.evaluate(RIP) or []
    ok(pg.evaluate("() => { const r = Ripassi.delGiorno(ymd(oggi())); return r.oggi.length === 1 && r.coda.length === 1; }"), 'D: scenario con 1 ripasso oggi e 1 in coda')
    ok(bool(rd) and rd[0].startswith('1 ripasso · '), 'D: «Ripassa» conta «1 ripasso» (%s)' % rd[:1])
    ok(any(t.startswith('+1 ripasso in coda per i prossimi giorni') for t in rd), 'D: riga della coda «+1 ripasso in coda per i prossimi giorni» (%s)' % rd[1:])
    ok(pg.evaluate("() => !/sotto-step/.test(document.querySelector('.card.ripassa')?.textContent || 'sotto-step')"), 'D: nessun «sotto-step» nel riquadro «Ripassa»')
    ok(not errori, 'D: nessun errore di pagina (%s)' % errori[:2])
    ctx.close(); b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
