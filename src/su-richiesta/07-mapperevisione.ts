// Mappe concettuali, blocco 4 (14/12/2026, utente): la mascotte revisiona la mappa sul libro a cui appartiene.
// Scelte confermate dall'utente: l'AI giudica SOLO i pezzi (rettangoli, legami, collegamenti trasversali) con i brani del libro,
// il voto in trentesimi lo calcola l'app con una formula fissa dalla griglia di Novak (stessi giudizi = stesso voto, testabile):
// concetti 35%, legami 30%, gerarchia 15%, trasversali 20%. Sui temi i voti dati dall'AI ordinano bene ma sbagliano la scala
// (κ spesso < 0,70): qui il modello non scrive mai il numero. Il voto resta «di prova» finché il banco non l'ha misurato.
// Attinenza (utente 14/12): solo le fonti dell'app; «sbagliato» conta solo con una citazione ritrovata nel libro, se no è
// «da verificare» e non abbassa il voto (scarto minimo: prima riparare, poi scartare). Le note le accetta o scarta lo studente.
interface NotaRev { id: string; nodo: string; tipo: 'sbagliato' | 'impreciso' | 'dubbio' | 'legame' | 'gerarchia' | 'trasversale' | 'manca'; testo: string; proposta?: string; p?: string; cit?: string; a?: string; stato?: 'si' | 'no' }
interface CriteriRev { concetti: number | null; legami: number | null; gerarchia: number | null; trasversali: number | null }
interface RevisioneMappa { quando: string; voto: number; criteri: CriteriRev; conti: Record<string, number>; note: NotaRev[]; libro: string; ramo?: string; prova: 1 }
interface GiudiziRev { nodi: Map<string, 'giusto' | 'impreciso' | 'sbagliato' | 'fuori' | 'dubbio'>; legami: Map<string, { vero: number; inverso: boolean }>; trasversali: Map<string, boolean>; note: NotaRev[]; riparate: number; scartate: number }
interface BranoRev { p: string; t: string }

const MappaRevisione = (() => {
  const PESI = { concetti: .35, legami: .30, gerarchia: .15, trasversali: .20 };
  const MIN = 5, CAR = 1500, PAGINE = 6;
  const piatto = (x: string) => norm(x).replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
  /** I rettangoli giudicati: tutti tranne la radice (o il ramo scelto e i suoi discendenti), con il testo. */
  function pezzi(m: MappaRec, ramo?: string): NodoMappa[] {
    const dentro = (n: NodoMappa): boolean => !ramo || n.id === ramo || (n.padre !== null && dentro(MappaModello.nodo(m, n.padre)!));
    return m.nodi.filter(n => n.padre !== null && n.t.trim() && dentro(n));
  }
  const pronta = (m: MappaRec, ramo?: string) => pezzi(m, ramo).length >= (ramo ? 1 : MIN);

  /** Voto in trentesimi dai giudizi (puro). Un criterio senza dati (null) esce dal conto e i pesi si ridistribuiscono. */
  function voto(m: MappaRec, g: GiudiziRev, ramo?: string): { voto: number; criteri: CriteriRev; conti: Record<string, number> } {
    const ns = pezzi(m, ramo), ids = new Set(ns.map(n => n.id));
    let c = 0, cn = 0, l = 0, ln = 0, inv = 0, giusti = 0; const ob = Math.max(1, Math.ceil(ns.length / 10));
    for (const n of ns) {
      const v = g.nodi.get(n.id);
      if (v === 'giusto' || v === 'impreciso' || v === 'sbagliato') { cn++; c += v === 'giusto' ? 1 : v === 'impreciso' ? .5 : 0; if (v === 'giusto') giusti++; }
      const x = g.legami.get(n.id); if (x) { ln++; l += x.vero; if (x.inverso) inv++; }
    }
    const tr = ramo ? null : m.legami.filter(x => ids.has(x.da) && ids.has(x.a) && g.trasversali.get(x.da + '>' + x.a) === true).length;
    const criteri: CriteriRev = { concetti: cn ? c / cn : null, legami: ln ? l / ln : null, gerarchia: ln ? 1 - inv / ln : null,
      trasversali: tr === null ? null : Math.min(1, tr / ob) };
    let s = 0, w = 0;
    for (const k of Object.keys(PESI) as (keyof CriteriRev)[]) { const x = criteri[k]; if (x !== null) { s += PESI[k] * x; w += PESI[k]; } }
    return { voto: w ? Math.round(30 * s / w + 1e-9) : 0,   /* 1e-9: .30 + .15 = .44999… in virgola mobile */ criteri, conti: { pezzi: ns.length, giudicati: cn, giusti, legami: ln, inversi: inv, trasversali: tr || 0, obiettivo: ob } };
  }

  /** Testo della mappa per il prompt: una riga per rettangolo (id | concetto | legame | sopra) e i collegamenti trasversali. */
  function testo(m: MappaRec, ramo?: string): string {
    const ns = pezzi(m, ramo), su = (n: NodoMappa) => n.padre ? MappaModello.nodo(m, n.padre) : null, r = MappaModello.radice(m);
    const righe = [r.id + ' | ' + r.t.trim() + ' | centro'].concat(ns.map(n => n.id + ' | ' + n.t.trim() + ' | ' + (su(n) ? su(n)!.id + ': «' + su(n)!.t.trim() + ' ' + (n.rel || '→') + ' ' + n.t.trim() + '»' : '-')));
    const ids = new Set(ns.map(n => n.id)), tr = ramo ? [] : m.legami.filter(x => ids.has(x.da) && ids.has(x.a)).map(x => x.da + ' -> ' + x.a + (x.t ? ' «' + x.t + '»' : ''));
    return righe.join('\n') + (tr.length ? '\nCOLLEGAMENTI TRASVERSALI:\n' + tr.join('\n') : '');
  }
  function prompt(m: MappaRec, brani: BranoRev[], ramo?: string): { role: 'system' | 'user'; content: string }[] {
    // regole e schema nel messaggio di sistema: se il testo supera il budget del modello, IA.chiedi accorcia la coda del messaggio
    // più lungo (i brani), mai lo schema (banco 14/12: in inglese lo schema in coda veniva tagliato e il JSON cambiava forma)
    const [a, b] = pezzi(m, ramo).map(n => n.id).concat('', '');
    const sys = 'Sei Wind e correggi la mappa concettuale di uno studente usando SOLO i BRANI DEL LIBRO. '
      + 'v: "giusto" = i brani lo confermano; "impreciso" = vero in parte; "sbagliato" = i brani dicono altro (numero, verso, nome); "fuori" = i brani non ne parlano. '
      + 'Legame: "id" = il concetto sotto; "vero" 1 se la frase «sopra + legame + sotto» è vera per i brani, anche con altre parole; 0.5 se manca un pezzo; 0 se è falsa; "inverso" true se il concetto sopra è più specifico. Trasversale non valido solo se i brani lo smentiscono. '
      + '"cit" = UNA frase copiata parola per parola da un brano, senza [p. N] né puntini; "p" = la sua pagina. nota, proposta e cit solo dove non è giusto; "mancano" = concetti dei brani assenti dalla mappa, al massimo 3. '
      + 'Note in italiano, precise, al massimo 20 parole; "proposta" = il testo corretto.\nRispondi SOLO con questo JSON, un elemento per rettangolo tranne il centro:\n{"nodi":[{"id":"' + a + '","v":"giusto|impreciso|sbagliato|fuori","nota":"","proposta":"","p":"","cit":""}],'
      + '"legami":[{"id":"' + a + '","vero":1,"inverso":false,"nota":"","proposta":"","p":"","cit":""}],'
      + (ramo ? '' : '"trasversali":[{"da":"' + a + '","a":"' + b + '","valido":true,"nota":"","p":"","cit":""}],') + '"mancano":[{"padre":"' + a + '","t":"","p":"","cit":""}]}'
      + carattereWind();   // 20/12 voce 3b: il tono delle note segue il carattere scelto (prima: «gentili» fisso)
    const u = 'MAPPA (id | concetto | id del concetto sopra: «sopra + legame + sotto»):\n' + testo(m, ramo)
      + '\n\nBRANI DEL LIBRO:\n' + brani.map(b => '[p. ' + b.p + '] ' + b.t).join('\n\n');
    return [{ role: 'system', content: sys }, { role: 'user', content: u }];
  }

  const V: [RegExp, 'giusto' | 'impreciso' | 'sbagliato' | 'fuori'][] = [[/^(giust|corrett|ok|right|correct|true|vero)/, 'giusto'], [/^(imprec|parzial|partial|incomplet|vago)/, 'impreciso'],
    [/^(sbagl|errat|wrong|incorrect|false|falso)/, 'sbagliato'], [/^(fuori|out|non nel|assente|absent|not in)/, 'fuori']];
  const si = (x: unknown) => /^(si|sì|true|vero|yes)/i.test(String(x));
  const breve = (x: unknown, n: number) => typeof x === 'string' ? x.replace(/\s+/g, ' ').trim().slice(0, n) : '';
  /**
   * Risposta dell'AI → giudizi e note (puro). Riparazioni a 0 token prima di scartare: id ritrovato dal testo del rettangolo,
   * giudizio in italiano o inglese, citazione rimessa com'è nel libro (Locale.citazioneVera) e pagina presa dal brano che la contiene.
   * «sbagliato» senza citazione ritrovata → «dubbio» (non pesa sul voto); «manca» senza citazione ritrovata → scartata (fatto assente).
   */
  function normalizza(j: any, m: MappaRec, brani: BranoRev[], ramo?: string): GiudiziRev {
    const g: GiudiziRev = { nodi: new Map(), legami: new Map(), trasversali: new Map(), note: [], riparate: 0, scartate: 0 };
    const ns = pezzi(m, ramo), ids = new Set(ns.map(n => n.id)), tutto = brani.map(b => b.t).join('\n');
    const trova = (x: any): string => {
      const id = breve(x && x.id, 20); if (ids.has(id)) return id;
      const t = piatto(breve(x && (x.t || x.concetto || x.testo), 200)); const n = t && ns.find(k => piatto(k.t) === t); if (n) { g.riparate++; return n.id; }
      return '';
    };
    const fonte = (x: any): { p?: string; cit?: string } => {
      const c0 = breve(x && x.cit, 400), pr = breve(x && x.proposta, 200);
      // riparazioni di forma: via i tag «[p. N]», spezzata sui puntini; vince il pezzo più lungo che si ritrova (alla lettera o col tratto vero);
      // se la citazione non si ritrova, la frase del libro più vicina alla proposta (la citazione rimessa dal libro, 0 token)
      const pz = c0.replace(/\[\s*p+\.?\s*[\w-]+\s*\]/gi, ' ').split(/\.{3}|…/).map(t => t.trim()).filter(t => t.length > 20).sort((a, b) => b.length - a.length).concat(pr.length > 20 ? pr : []);
      let v: string | null = null; for (const t of pz) { v = piatto(tutto).includes(piatto(t)) ? t : Locale.citazioneVera(t, tutto); if (v) break; }
      if (!v) return c0 ? {} : brani.some(b => b.p === String(x && x.p)) ? { p: String(x.p) } : {};
      if (v !== c0) g.riparate++;
      const b = brani.find(k => piatto(k.t).includes(piatto(v).slice(0, 60))); return { cit: v, p: b ? b.p : undefined };
    };
    // riparazione di forma: un oggetto per id ({"n1": {"status", "legame", …}}) al posto degli array
    const e = j && !Array.isArray(j.nodi) ? Object.keys(j).filter(i => ids.has(i) && j[i] && typeof j[i] == 'object') : [];
    if (e.length) { g.riparate++; j = { ...j, nodi: e.map(id => ({ v: j[id].status, ...j[id], id })), legami: e.filter(id => j[id].legame != null).map(id => ({ ...j[id], id, vero: j[id].legame, proposta: 0 })) }; }
    const arr = (k: string): any[] => Array.isArray(j && j[k]) ? j[k] : [];
    let k = 0; const nota = (o: Omit<NotaRev, 'id'>) => { if (o.proposta && piatto(o.proposta) === piatto(o.a || '')) delete o.proposta; g.note.push({ id: 'r' + (++k), ...o }); };
    for (const x of arr('nodi')) {
      const id = trova(x), vv = V.find(([re]) => re.test(piatto(String(x && x.v || '')))) || V.find(([re]) => re.test(piatto(String(x && x.nota || ''))));   // senza «v»: la prima parola della nota
      if (!id || !vv) { g.scartate++; continue; }
      if (!x.v) g.riparate++;
      let v: 'giusto' | 'impreciso' | 'sbagliato' | 'fuori' | 'dubbio' = vv[1]; const f = fonte(x), n = MappaModello.nodo(m, id)!;
      if (v === 'sbagliato' && !f.cit) v = 'dubbio';
      g.nodi.set(id, v);
      const testoN = breve(x.nota, 240), pro = breve(x.proposta, 120);
      if (v !== 'giusto' && v !== 'fuori' && (testoN || pro)) nota({ nodo: id, tipo: v, testo: (v === 'dubbio' ? 'Non trovo la pagina nel libro: ' : '') + (testoN || 'Correggi il concetto.'), proposta: pro || undefined, a: n.t, ...f });
    }
    for (const x of arr('legami')) {
      const id = trova(x); if (!id) { g.scartate++; continue; }
      const r = String(x.vero), vero = si(r) || r[0] == '1' ? 1 : /^(0[.,]5|parz)/i.test(r) ? .5 : /^(0|no|falso|false)/i.test(r) ? 0 : -1;   // String(true|1|.5|0|false) passa dalle stesse regex
      if (vero < 0) { g.scartate++; continue; }
      const inverso = si(x.inverso), n = MappaModello.nodo(m, id)!;
      g.legami.set(id, { vero, inverso });
      const testoN = breve(x.nota, 240), pro = breve(x.proposta, 80);
      if (inverso) nota({ nodo: id, tipo: 'gerarchia', testo: testoN || 'Il concetto sopra è più specifico: scambiali.', ...fonte(x) });
      else if (vero < 1 && (testoN || pro)) nota({ nodo: id, tipo: 'legame', testo: testoN || 'Il legame non è esatto.', proposta: pro || undefined, a: n.rel || '', ...fonte(x) });
    }
    if (!ramo) for (const x of arr('trasversali')) {
      const da = breve(x && x.da, 20), a = breve(x && x.a, 20); if (!m.legami.some(l => l.da === da && l.a === a)) { g.scartate++; continue; }
      const f = fonte(x), ok = si(x.valido) || !f.cit; g.trasversali.set(da + '>' + a, ok);   // non valido solo con la frase del libro che lo smentisce
      if (!si(x.valido)) nota({ nodo: da, tipo: 'trasversale', testo: (ok ? 'Non trovo la pagina nel libro: ' : '') + (breve(x.nota, 240) || 'Questo collegamento non regge.'), a, ...f });
    }
    let mancano = 0;
    for (const x of arr('mancano')) {
      const t = breve(x && x.t, 120), padre = breve(x && x.padre, 20), f = fonte(x);
      if (!t || !f.cit || mancano >= 3 || m.nodi.some(n => piatto(n.t) === piatto(t))) { g.scartate++; continue; }   // fatto assente dalle fonti o doppione
      mancano++; nota({ nodo: MappaModello.nodo(m, padre) ? padre : ramo || MappaModello.radice(m).id, tipo: 'manca', testo: 'Manca un concetto del libro.', proposta: t, ...f });
    }
    return g;
  }

  /** I brani del libro per la mappa: per ogni rettangolo le due pagine migliori (BM25 di IndicePagine), poi le 6 più citate, ognuna ridotta al tratto più denso. */
  function brani(ind: IndiceLibro, m: MappaRec, l: LibroRec, ramo?: string): BranoRev[] {
    const ns = [MappaModello.radice(m), ...pezzi(m, ramo)], voti = new Map<number, number>(), rad = new Set<string>();
    for (const n of ns) {
      for (const w of IndicePagine.parole(n.t)) rad.add(IndicePagine.rad(ind.lingua, w));
      const pdf = n.p != null && l.mappa ? MappaPagine.aPdf(l.mappa, n.p) : null; if (pdf) voti.set(pdf, (voti.get(pdf) || 0) + 2);
      IndicePagine.copertura(ind, [n.t]).riscontri.filter(x => x.punteggio > 0).sort((a, b) => b.punteggio - a.punteggio).slice(0, 2)
        .forEach((r, i) => voti.set(r.n, (voti.get(r.n) || 0) + (i ? .5 : 1)));   // le due pagine migliori del concetto
    }
    return [...voti].sort((a, b) => b[1] - a[1] || a[0] - b[0]).slice(0, PAGINE).sort((a, b) => a[0] - b[0]).map(([n]) => {
      const t = (ind.per.get(n)?.testo || '').replace(/\s+/g, ' ').trim(), fr = t.split(/(?<=[.!?;:])\s+/);
      let best = 0, bs = -1;
      for (let i = 0; i < fr.length; i++) { let s = 0, len = 0; for (let k = i; k < fr.length && len < CAR; k++) { len += fr[k].length; s += IndicePagine.parole(fr[k]).filter(w => rad.has(IndicePagine.rad(ind.lingua, w))).length; } if (s > bs) { bs = s; best = i; } }
      let out = ''; for (let k = best, len = 0; k < fr.length && len < CAR; k++) { len += fr[k].length; out += (out ? ' ' : '') + fr[k]; }   // stesso conto della finestra
      const s = l.mappa ? MappaPagine.aStampata(l.mappa, n) : null;
      return { p: String(s ?? n), t: out.slice(0, CAR + 200) };
    }).filter(b => b.t.length > 40);
  }

  /** Revisione completa: libro → pagine → brani → AI → note e voto, salvati nella mappa (campo `revisione`). */
  async function chiedi(m: MappaRec, l: LibroRec, passo: (t: string) => void, ramo?: string): Promise<RevisioneMappa> {
    passo('Leggo il libro…');
    await Promise.all([caricaMotoreStudio(), caricaFontiStudio()]);
    await caricaFontiDrive(); const testi = await testoLibro(l);
    if (testi.every(p => p.testo.trim().length < 50)) throw Error('il libro non ha testo da leggere (scansione senza OCR?)');
    const ind = IndicePagine.costruisci(l.nome, testi, { radice: Locale.radice, espandi: Locale.espandi }), br = brani(ind, m, l, ramo);
    if (!br.length) throw Error('nel libro non trovo pagine su questi concetti');
    passo('Wind legge la mappa…');
    const r = await IA.chiedi(prompt(m, br, ramo), 'revisiona', { maxOut: 2500, temp: 0 });
    const g = normalizza(r.j || {}, m, br, ramo), v = voto(m, g, ramo);
    if (!g.nodi.size) throw Error('la risposta non giudica nessun rettangolo');
    return { quando: ymd(new Date()), ...v, conti: { ...v.conti, riparate: g.riparate, scartate: g.scartate }, note: g.note, libro: l.id, ...(ramo ? { ramo } : {}), prova: 1 };
  }

  // ---------- foglio della revisione (direzione unslop confermata: il compito corretto a penna) ----------
  const NOME: Record<NotaRev['tipo'], string> = { sbagliato: 'Sbagliato', impreciso: 'Impreciso', dubbio: 'Da verificare', legame: 'Legame', gerarchia: 'Gerarchia', trasversale: 'Collegamento', manca: 'Manca' };
  const CRIT: [keyof CriteriRev, string, (c: Record<string, number>) => string][] = [
    ['concetti', 'Concetti', c => c.giusti + ' su ' + c.giudicati + ' giusti'], ['legami', 'Legami', c => c.legami + ' legami giudicati'],
    ['gerarchia', 'Gerarchia', c => c.inversi ? c.inversi + ' al contrario' : 'nessuno al contrario'], ['trasversali', 'Collegamenti', c => 'validi: ' + c.trasversali + ' su ' + c.obiettivo]];
  interface OpzRev { cambia: (f: () => void) => void; vai: (k: string) => void; ramo?: string }
  /** Applica una nota accettata (dentro `cambia` dell'editor: annullabile). Le correzioni dei concetti vanno anche nel ripasso. */
  function applica(m: MappaRec, x: NotaRev): void {
    const n = MappaModello.nodo(m, x.nodo); if (!n) return;
    if (x.proposta && (x.tipo === 'sbagliato' || x.tipo === 'impreciso' || x.tipo === 'dubbio')) n.t = x.proposta;
    else if (x.proposta && x.tipo === 'legame') n.rel = x.proposta;
    else if (x.tipo === 'trasversale' && x.a) m.legami = m.legami.filter(l => !(l.da === x.nodo && l.a === x.a));
    else if (x.tipo === 'manca' && x.proposta) { delete n.chiuso; m.nodi.push({ id: 'n' + uid().slice(0, 6), t: x.proposta, padre: n.id, ...(x.p ? { p: +x.p || undefined } : {}) }); }
    x.stato = 'si';
  }
  /** Nuova revisione; con `vedi` e una revisione salvata, solo il foglio (nessuna nuova chiamata). */
  async function apri(m: MappaRec, o: OpzRev, vedi = false): Promise<void> {
    const r0 = vedi ? m.revisione : undefined;
    if (!r0 && !pronta(m, o.ramo)) { avviso('Per la revisione servono almeno ' + MIN + ' concetti scritti.'); return; }
    if (!r0 && !IA.unaChiave) { avviso('Per la revisione serve una chiave AI: Altro › Studio e AI › Spiegazioni AI.'); return; }
    const vecchio = m.revisione && Stato.prendi<LibroRec>(m.revisione.libro), sua = m.fonte && Stato.prendi<LibroRec>(m.fonte.libro);
    const l = r0 ? (vecchio || null) : (sua && !sua.deleted ? sua : vecchio && !vecchio.deleted ? vecchio : null) || await caricaBibliotecaUI().then(() => Biblioteca.scegli('Su quale libro la correggo?', { serve: 'pdf' }));
    if (!l && !r0) return;
    const stato = h('p.mr-stato', { role: 'status', 'aria-live': 'polite' }, 'Leggo il libro…'), corpo = h('div.mr', null, stato);
    const fg = foglio({ titolo: 'Revisione', corpo, etichettaSalva: 'Chiudi', senzaBozza: true });
    if (r0) { mostra(m, l, r0, corpo, o, fg.chiudi); return; }
    try {
      const r = await chiedi(m, l!, t => { stato.textContent = t; }, o.ramo);
      o.cambia(() => { m.revisione = r; });
      mostra(m, l, r, corpo, o, fg.chiudi);
    } catch (e) { stato.textContent = 'Revisione non riuscita: ' + IA.leggibile(e) + '.'; stato.classList.add('mr-errore'); }
  }
  /** Il compito corretto: voto grande in cifre tabellari, quattro criteri detti anche a parole, poi le note con la linguetta «p. N». */
  function mostra(m: MappaRec, l: LibroRec | null, r: RevisioneMappa, corpo: HTMLElement, o: OpzRev, chiudi: () => void): void {
    const ramo = r.ramo && MappaModello.nodo(m, r.ramo);
    const testa = h('div.mr-testa', null, h('p.mr-voto', { 'aria-label': 'Voto ' + r.voto + ' su 30, di prova' }, h('b', null, String(r.voto)), h('span', null, '/30')),
      h('p.tenue.piccolo', null, (ramo ? 'Ramo «' + ramo.t + '» · ' : '') + 'voto di prova · ' + r.quando.split('-').reverse().join('/') + (l ? ' · ' + l.nome : '')));
    const crit = h('ul.mr-crit', null, ...CRIT.filter(([k]) => r.criteri[k] !== null).map(([k, t, f]) => h('li', null, h('span', null, t),
      h('span.mr-barra', { 'aria-hidden': 'true' }, h('i', { style: { transform: 'scaleX(' + (r.criteri[k] || 0).toFixed(3) + ')' } })), h('span.tenue', null, f(r.conti)))));
    const note = r.note.map(x => {
      const n = MappaModello.nodo(m, x.nodo), li = h('li.mr-nota', { 'data-tipo': x.tipo });
      const fine = (s: 'si' | 'no') => { x.stato = s; o.cambia(() => undefined); disegna(); };
      const disegna = () => li.replaceChildren(...([
        h('p.mr-tipo', null, NOME[x.tipo], x.p ? h('button.linguetta', { type: 'button', 'aria-label': 'Apri il libro a pagina ' + x.p, onclick: () => l && apriLibroA(l, x.p!) }, 'p. ' + x.p) : null),
        n ? h('button.mr-dove', { type: 'button', onclick: () => { chiudi(); o.vai(n.id); } }, '«' + (n.t || 'Concetto') + '»') : null,
        h('p', null, x.testo), x.proposta ? h('p.mr-proposta', null, x.tipo === 'manca' ? 'Aggiungi: ' : 'Proposta: ', h('b', null, x.proposta)) : null,
        x.cit ? h('blockquote.mr-cit', null, x.cit) : null,
        x.stato ? h('p.tenue.piccolo', null, x.stato === 'si' ? 'Accettata' : 'Scartata')
          : h('div.bottoni', null, h('button.btn', { type: 'button', onclick: () => { o.cambia(() => applica(m, x)); if (/sbagliato|impreciso|dubbio/.test(x.tipo) && x.proposta) void caricaChunk('mappa-concetti.js', () => typeof MappaConcetti !== 'undefined').then(() => MappaConcetti.ricorda(m, [x.nodo]), () => 0); disegna(); } }, 'Accetta'),
            h('button.btn.neutro', { type: 'button', onclick: () => fine('no') }, 'Scarta'))].filter(Boolean) as Node[]));
      disegna(); return li;
    });
    if (!navigator.webdriver || (window as unknown as { __aiutiAuto?: boolean }).__aiutiAuto) setTimeout(() => conAiuti(() => Aiuti.uno('mapparevisione'), true), 600);
    corpo.replaceChildren(testa, crit, h('h3', null, r.note.length ? 'Note (' + r.note.length + ')' : 'Nessuna nota: la mappa regge sul libro.'), h('ul.mr-note', null, ...note));
  }
  const aperte = (m: MappaRec) => new Set((m.revisione ? m.revisione.note : []).filter(x => !x.stato).map(x => x.nodo));
  return { voto, normalizza, prompt, brani, pezzi, pronta, applica, apri, aperte, PESI };
})();
