// 07-ripassocarte.ts — A129–A133, A140: «Ripasso su misura» delle flashcard (chunk carte-ripasso.js, fuori da app.js).
// Filtri per materia, mazzo (argomento), concetto e padronanza; solo carte difficili; ripasso da 5 minuti; misto tra materie.
// Le carte non in scadenza oggi si ripassano in modo libero: non spostano le date FSRS e la fine sessione lo dice.
const RipassoCarte = (() => {
  type V = ReturnType<typeof Carte.coda>[number];
  type Livello = 'nuova' | 'fragile' | 'recente' | 'consolidata';
  type Modo = 'oggi' | 'difficili' | 'cinque' | 'misto';
  interface Filtro { materia?: string; mazzo?: string; concetto?: string; livello?: Livello | ''; modo: Modo; }
  const NOMI_LIV: Record<Livello, string> = { nuova: 'Nuove', fragile: 'Fragili', recente: 'Recenti', consolidata: 'Consolidate' };
  const NOMI_MODO: Record<Modo, string> = { oggi: 'Carte di oggi', difficili: 'Solo carte difficili', cinque: 'Ripasso da 5 minuti', misto: 'Misto tra materie' };
  const oggi = () => ymd(new Date());
  const gg = (a: string, b: string) => Math.round((inizioGiorno(daDt(b)).getTime() - inizioGiorno(daDt(a)).getTime()) / 86400000);
  const chiave = (v: V) => v.c.id + (v.rev ? ':r' : '');
  /** Materia della carta: dal sotto-step del mazzo o del primo antenato collegato. */
  function materia(v: V): string {
    let m = Stato.prendi<Mazzo>(v.c.mazzo), n = 0;
    while (m && n++ < 20) { if (m.sub) return materiaDi(m.sub); m = m.padre ? Stato.prendi<Mazzo>(m.padre) : undefined; }
    return '';
  }
  function ricordo(v: V, k: string): number | null {
    const m = Carte.mem(v); return m && m.ultimo ? Ripassi.recuperabilita(Math.max(0, gg(m.ultimo, k)), m.s) : null;
  }
  /** A131: difficile = ricordo atteso < 80%, difficoltà FSRS alta o un «Di nuovo/Difficile» negli ultimi 3 voti. */
  function difficile(v: V, k = oggi()): boolean {
    const m = Carte.mem(v), r = ricordo(v, k); if (!m || r === null) return false;
    return r < 0.8 || m.d >= 7 || (m.log || []).slice(-3).some(x => x[1] <= 2);
  }
  /** A140: consolidata = stabilità ≥ 21 giorni e ricordo atteso ≥ 90%; recente = imparata da poco o con stabilità breve. */
  function livello(v: V, k = oggi()): Livello {
    const m = Carte.mem(v), r = ricordo(v, k);
    if (!m || r === null) return 'nuova';
    if (difficile(v, k)) return 'fragile';
    return m.s >= 21 && r >= 0.9 ? 'consolidata' : 'recente';
  }
  /** A133: alterna le materie a giro (una carta per materia), conservando l'ordine interno di ciascuna. */
  function misto(vs: V[]): V[] {
    const gruppi = new Map<string, V[]>();
    for (const v of vs) { const g = materia(v); if (!gruppi.has(g)) gruppi.set(g, []); gruppi.get(g)!.push(v); }
    const liste = [...gruppi.values()], out: V[] = [];
    for (let i = 0; out.length < vs.length; i++) for (const l of liste) if (l[i]) out.push(l[i]);
    return out;
  }
  function filtra(f: Filtro, k: string): (v: V) => boolean {
    return v => (!f.materia || materia(v) === f.materia) && (!f.concetto || (v.c.concetto || '') === f.concetto) && (!f.livello || livello(v, k) === f.livello);
  }
  /** Coda della sessione: le carte di oggi rispettano i limiti giornalieri; quelle fuori scadenza sono «libere». */
  function scegli(f: Filtro, k = oggi()): { coda: V[]; libere: Set<V>; fine?: number } {
    const ids = f.mazzo ? [f.mazzo] : undefined, passa = filtra(f, k);
    const diOggi = Carte.coda(ids, k).filter(passa), inOggi = new Set(diOggi.map(chiave));
    const extra = Carte.voci(ids).filter(v => passa(v) && !inOggi.has(chiave(v)) && difficile(v, k))
      .sort((a, b) => (ricordo(a, k) ?? 1) - (ricordo(b, k) ?? 1));
    let coda: V[] = f.modo === 'difficili' ? diOggi.filter(v => difficile(v, k)).concat(extra) : f.modo === 'cinque' ? diOggi.concat(extra) : diOggi;
    if (f.modo === 'misto') coda = misto(coda);
    return { coda, libere: new Set(coda.filter(v => !inOggi.has(chiave(v)))), fine: f.modo === 'cinque' ? Date.now() + 5 * 60000 : undefined };
  }
  /** A137: carte con lo stesso fronte (normalizzato) in mazzi diversi. */
  function doppioni(): { f: string; mazzi: string[] }[] {
    const g = new Map<string, Set<string>>(), testo = new Map<string, string>();
    for (const c of Carte.carte()) { const k = norm(c.f).replace(/[^a-z0-9àèéìòù]+/g, ' ').trim(); if (!k) continue; if (!g.has(k)) { g.set(k, new Set()); testo.set(k, c.f); } g.get(k)!.add(c.mazzo); }
    const nome = (id: string) => Carte.mazzi().find(m => m.id === id)?.nome || id;
    return [...g.entries()].filter(([, m]) => m.size > 1).map(([k, m]) => ({ f: testo.get(k)!, mazzi: [...m].map(nome) }));
  }
  /** A138: carte nate da domande la cui citazione è dubbia o errata nella verifica delle fonti. */
  function nonVerificate(): Set<string> {
    const q = new Set<string>();
    for (const r of Stato.tutti<Rec & { citazioni?: { dubbi?: string[]; problemi?: { id: string }[] } }>('creazione')) if (!r.deleted && r.citazioni) { (r.citazioni.dubbi || []).forEach(x => q.add(x)); (r.citazioni.problemi || []).forEach(x => q.add(x.id)); }
    return new Set(Carte.carte().filter(c => !c.deleted && (c.origine?.domande || []).some(d => q.has(d))).map(c => c.id));
  }
  /** A136: anteprima dei file locali prima di creare mazzi e carte. */
  function anteprimaImport(file: { name: string; testo: string }[], padre: string | undefined, fatto: () => void): void {
    const lotti = file.map(x => ({ x, d: Carte.leggi(x.name, x.testo) }));
    const tot = lotti.reduce((n, l) => n + l.d.carte.length, 0);
    const f = foglio({ titolo: 'Anteprima import', corpo: h('div.ripasso-misura', null,
      ...lotti.map(({ x, d }) => h('div', { 'data-anteprima': '' }, h('h3', null, (d.nome || x.name.replace(/.[^.]+$/, '')) + ' · ' + plurale(d.carte.length, 'carta', 'carte')),
        ...d.carte.slice(0, 5).map(c => h('div.carta-anteprima', { style: { borderTop: '1px solid var(--bordo, #ddd)', padding: '6px 0', overflowWrap: 'anywhere' } }, h('div', { innerHTML: htmlCarta(c.f, 'mostra') }), h('div.tenue', { innerHTML: htmlCarta(c.r) }))),
        d.carte.length > 5 ? h('p.tenue.piccolo', null, '… e altre ' + (d.carte.length - 5)) : null)),
      h('div.azioni', null,
        h('button.btn', { disabled: !tot, onclick: () => { let n = 0; for (const { x, d } of lotti) { const m = Carte.nuovoMazzo(d.nome || x.name.replace(/.[^.]+$/, ''), padre, d.micro ? Carte.collega(d.micro) : {}); n += Carte.riempi(m.id, d.carte); } f.chiudi(); avviso('Importate ' + n + ' carte.'); fatto(); } }, tot ? 'Importa ' + tot + ' carte' : 'Nessuna carta riconosciuta'),
        h('button.btn.neutro', { onclick: () => f.chiudi() }, 'Annulla'))) });
  }
  function apri(): void {
    const k = oggi(), tutte = Carte.voci();
    const conta = (vs: V[], f: (v: V) => string) => { const c = new Map<string, number>(); for (const v of vs) { const x = f(v); if (x) c.set(x, (c.get(x) || 0) + 1); } return [...c.entries()].sort((a, b) => a[0].localeCompare(b[0])); };
    const sel = (etich: string, opz: [string, string][]) => h('select', { 'aria-label': etich }, opz.map(([v, t]) => h('option', { value: v }, t))) as HTMLSelectElement;
    const sMat = sel('Materia', [['', 'Tutte le materie'] as [string, string]].concat(conta(tutte, materia).map(([m, n]) => [m, nomeMateria(m) + ' (' + n + ')'] as [string, string])));
    const sMaz = sel('Mazzo o argomento', [['', 'Tutti i mazzi'] as [string, string]].concat(Carte.mazzi().map(m => [m.id, m.nome + ' (' + Carte.carteDi(m.id).length + ')'] as [string, string])));
    const sCon = sel('Concetto', [['', 'Tutti i concetti'] as [string, string]].concat(conta(tutte, v => v.c.concetto || '').map(([c, n]) => [c, c + ' (' + n + ')'] as [string, string])));
    const sLiv = sel('Padronanza', [['', 'Ogni padronanza'] as [string, string]].concat((Object.keys(NOMI_LIV) as Livello[]).map(l => [l, NOMI_LIV[l]] as [string, string])));
    const sMod = sel('Modalità', (Object.keys(NOMI_MODO) as Modo[]).map(m => [m, NOMI_MODO[m]] as [string, string]));
    const livelli = h('p.tenue.piccolo.ripasso-livelli'), stima = h('p.ripasso-stima', { role: 'status' });
    const filtro = (): Filtro => ({ materia: sMat.value, mazzo: sMaz.value, concetto: sCon.value, livello: sLiv.value as Livello | '', modo: sMod.value as Modo });
    const aggiorna = () => {
      const f = filtro(), base = Carte.voci(f.mazzo ? [f.mazzo] : undefined).filter(filtra({ ...f, livello: '' }, k));
      const n: Record<Livello, number> = { nuova: 0, fragile: 0, recente: 0, consolidata: 0 }; for (const v of base) n[livello(v, k)]++;
      livelli.textContent = (Object.keys(n) as Livello[]).map(l => NOMI_LIV[l] + ' ' + n[l]).join(' · ') + '. Consolidate: stabilità di almeno 21 giorni e ricordo atteso ≥ 90%.';
      const s = scegli(f, k);
      stima.textContent = s.coda.length ? plurale(s.coda.length, 'carta', 'carte') + (s.libere.size ? ', di cui ' + s.libere.size + ' fuori scadenza: ripasso libero, le date di ripasso non cambiano' : '') + (s.fine ? '. Si chiude dopo 5 minuti.' : '.') : 'Nessuna carta con questi filtri.';
    };
    [sMat, sMaz, sCon, sLiv, sMod].forEach(s => s.addEventListener('change', aggiorna));
    const riga = (t: string, s: HTMLElement) => h('label.ripasso-filtro', null, h('span', null, t), s);
    const corpo = h('div.ripasso-misura', null, riga('Modalità', sMod), riga('Materia', sMat), riga('Mazzo o argomento', sMaz), riga('Concetto', sCon), riga('Padronanza', sLiv), livelli, stima,
      ...(nonVerificate().size ? [h('p.tenue.piccolo', { 'data-non-verificate': '' }, '⚠️ ' + nonVerificate().size + ' carte da domande con fonte non verificata')] : []),
      ...doppioni().slice(0, 5).map(d => h('p.tenue.piccolo', { 'data-doppione': '' }, '⚠️ Doppione tra mazzi: «' + d.f.slice(0, 60) + '» in ' + d.mazzi.join(', '))));
    aggiorna();
    foglio({ titolo: 'Ripasso su misura', corpo, etichettaSalva: 'Inizia', senzaBozza: true, salva: () => {
      const f = filtro(), s = scegli(f);
      if (!s.coda.length) { avviso('Nessuna carta con questi filtri.'); return false; }
      avviaCarte(undefined, NOMI_MODO[f.modo], { coda: s.coda, libere: s.libere, fine: s.fine });
    } });
  }
  // A115–A116, A119, A122, A124: modelli formula/definizione, appunti mai ripassati, concetti non consolidati, quiz cumulativo.
  const MODELLI: [string, string][] = [['Formula', '# Formula\n- {{formula}}\n\n# Simboli\n- simbolo :: significato\n\n# Unità\n- \n\n# Esempio\n- \n'],
    ['Definizione', '# Termine\n- Definizione di termine :: \n\n# Esempio\n- \n\n# Differenze\n- Differenza con concetto simile :: \n']];
  /** Etichette dei concetti dell'appunto (origine del quiz) che non sono consolidati; stato() del motore. */
  function deboli(a: Appunto, k = oggi()): string[] {
    const o = a.origine; if (!o) return [];
    const mem = Stato.tutti<MemoriaCon>('memoria');
    return o.concetti.filter(c => Concetti.stato(mem.find(m => m.sk === o.scheda && m.etichetta === c), k).stato !== 'consolidato');
  }
  const mai = (a: Appunto) => Appunti.sezioni(a).every(x => !Stato.prendi(Appunti.idMemS(a, x.id)));
  async function appunti(): Promise<void> {
    await caricaMotoreStudio();
    const scelti = new Set<string>(), k = oggi(), stato = h('p.tenue.piccolo', { role: 'status' });
    const conta = () => { const n = Carte.voci([...scelti].map(i => 'mz-ap-' + i.replace(/^ap-/, ''))).length; stato.textContent = scelti.size + ' appunti scelti · ' + n + ' carte'; return n; };
    const righe = Appunti.tutti().map(a => { const d = deboli(a, k);
      return h('label.ripasso-filtro', { style: { display: 'flex', gap: '10px', alignItems: 'center', minHeight: '44px' } }, h('input', { type: 'checkbox', style: { width: '22px', height: '22px', flex: 'none' }, 'aria-label': 'Scegli ' + (a.titolo || 'Appunto'), onchange: (e: Event) => { (e.target as HTMLInputElement).checked ? scelti.add(a.id) : scelti.delete(a.id); conta(); } }),
        h('span', null, (a.titolo || 'Appunto') + (mai(a) ? ' · 🔶 mai ripassato' : '') + (d.length ? ' · ⚠️ da consolidare: ' + d.join(', ') : ''))); });
    const modelli = h('div.chips', { 'aria-label': 'Nuovo da modello' }, MODELLI.map(([n, t]) => h('button.chip', { onclick: () => { f.chiudi(); apriAppunto(undefined, { titolo: n, testo: t }); } }, n)));
    conta();
    const f = foglio({ titolo: 'Seleziona appunti', corpo: h('div.ripasso-misura', null, modelli, ...righe, stato), etichettaSalva: 'Quiz cumulativo', senzaBozza: true, salva: () => {
      if (!conta()) { avviso('Scegli appunti con righe «domanda :: risposta» o {{…}}.'); return false; }
      avviaCarte([...scelti].map(i => 'mz-ap-' + i.replace(/^ap-/, '')), 'Quiz cumulativo');
    } });
  }
  return { apri, scegli, livello, difficile, materia, appunti, deboli, mai, doppioni, nonVerificate, anteprimaImport };
})();
