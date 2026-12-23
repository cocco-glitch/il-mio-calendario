// 07-cartelle.ts — 23/12/2026 (P1 della «Biblioteca a cartelle», bozza provata dall'utente): dove sta ogni materiale. Chunk cartelle.js, con biblioteca-ui.js.
// - Il posto di un oggetto è un record suo (`posto-<id>`), con la sua data: spostare un libro non riscrive il libro. Prima la cartella era un campo del libro, e
//   chi lo leggeva su un altro dispositivo prima della sync la riportava dov'era (UnioneLibro tiene la copia più nuova). Vale anche per le cartelle.
// - Chi non ha un posto sta dove dice il libro: `cartella` scritta dalle versioni di prima, se no la sua materia. Queste cartelle si ricavano e basta, con un id
//   che viene dal nome: il record nasce quando una si usa (ci si sposta qualcosa, la si rinomina), uguale su ogni dispositivo.
// - Eliminare una cartella non tocca il contenuto: il record resta con `via` e rimanda a dove stava. Così sale anche ciò che arriva dopo da un'altra copia, e non
//   dipende da una lapide, che dopo 30 giorni sparisce. Un posto sconosciuto vale come il primo livello.
// - Due spostamenti su due dispositivi possono chiudere un giro (A in B, B in A): in lettura la cartella spostata per ultima (a pari data, id maggiore) sta al primo
//   livello, uguale ovunque; nessuno riscrive niente.
// Test: test/cartelle_dati.py
interface CartellaRec extends Rec { type: 'cartella'; nome: string; /** cartella di una materia: senza un nome suo ha quello della materia */ mat?: string; via?: boolean }
interface PostoRec extends Rec { type: 'posto'; dove: string }
interface Cartella { id: string; nome: string; padre: string; mat?: string; via?: boolean }

const Cartelle = (() => {
  const norm = (s: string) => String(s || '').normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/\s+/g, ' ').trim();
  const posto = (id: string) => Stato.prendi<PostoRec>('posto-' + id), ord = (a: { nome: string; id: string }, b: { nome: string; id: string }) => a.nome.localeCompare(b.nome, 'it', { numeric: true }) || (a.id < b.id ? -1 : 1);
  type Vista = { ver: number; nodi: Map<string, Cartella>; di: Map<string, string>; mat: Map<string, string> };
  let memo: Vista = { ver: -1, nodi: new Map(), di: new Map(), mat: new Map() };

  function vista(): Vista {
    if (memo.ver === Stato.ver) return memo;
    const nodi = new Map<string, Cartella>(), di = new Map<string, string>(), mat = new Map<string, string>(), libri = Stato.tutti<LibroRec>('libro').filter(l => !l.deleted);
    const nomeM = new Map<string, string>(), dettaM = (m: string) => { let n = nomeM.get(m); if (n == null) nomeM.set(m, n = m ? nomeMateria(m) : ''); return n; };
    for (const c of Stato.tutti<CartellaRec>('cartella').filter(c => !c.deleted).sort((a, b) => a.id < b.id ? -1 : 1)) {
      nodi.set(c.id, { id: c.id, nome: c.nome || dettaM(c.mat || '') || 'Senza nome', padre: '', mat: c.mat, via: c.via });
      const k = c.mat && norm(dettaM(c.mat)); if (k && !mat.has(k)) mat.set(k, c.id);
    }
    // stessa materia con il codice e per nome («FIS», «Fisica»): una cartella sola
    for (const m of Array.from(new Set(libri.map(l => l.materia || ''))).sort()) { const k = norm(dettaM(m)); if (k && !mat.has(k)) mat.set(k, 'cart-m-' + m); }
    const ricava = (l: LibroRec): string => {
      const n = String(l.cartella || '').trim(), m = l.materia || '', k = norm(dettaM(m)), sua = !norm(n) || norm(n) === k, id = sua ? mat.get(k) || '' : 'cart-' + norm(n).slice(0, 200);
      const c = nodi.get(id); if (!id) return ''; if (!c) nodi.set(id, { id, nome: sua ? dettaM(m) : n, padre: '', mat: sua ? m : undefined });
      else if (!sua && !Stato.prendi(id) && n < c.nome) c.nome = n;   // «Esami» e «esami»: lo stesso nome ovunque, in qualunque ordine arrivino
      return id;
    };
    for (const l of libri) di.set(l.id, posto(l.id)?.dove ?? ((l.pdf || []).length ? ricava(l) : ''));
    /** Salta le cartelle eliminate: chi ci stava dentro sale. */
    const vero = (id: string): string => { const visti = new Set<string>();
      for (;;) { const n = nodi.get(id); if (!n || visti.has(id)) return ''; if (!n.via) return id; visti.add(id); id = posto(id)?.dove || ''; } };
    for (const [k, d] of di) di.set(k, vero(d));
    for (const n of nodi.values()) n.padre = vero(posto(n.id)?.dove || '');
    const quando = (id: string) => posto(id)?.updatedAt || 0, sicuri = new Set(['']);
    for (const n of nodi.values()) { const giro: string[] = []; let x = n.id;
      while (!sicuri.has(x) && !giro.includes(x)) { giro.push(x); x = nodi.get(x)!.padre; }
      if (!sicuri.has(x)) nodi.get(giro.slice(giro.indexOf(x)).reduce((a, b) => quando(b) > quando(a) || quando(b) === quando(a) && b > a ? b : a))!.padre = '';
      giro.forEach(y => sicuri.add(y)); }
    return memo = { ver: Stato.ver, nodi, di, mat };
  }

  const cartella = (id: string): Cartella | undefined => { const n = vista().nodi.get(id); return n && !n.via ? n : undefined; };
  /** La cartella in cui sta un oggetto (libro o cartella); '' = primo livello della Biblioteca. */
  const di = (id: string): string => { const v = vista(), n = v.nodi.get(id); return n ? n.padre : v.di.get(id) ?? (d => cartella(d) ? d : '')(posto(id)?.dove || ''); };
  const nome = (id: string): string => cartella(id)?.nome || 'Biblioteca';
  /** Dal primo livello fino a `id` compresa. */
  function percorso(id: string): Cartella[] { const r: Cartella[] = []; for (let c = cartella(id); c; c = cartella(c.padre)) r.unshift(c); return r; }
  const dentro = (id: string): Cartella[] => Array.from(vista().nodi.values()).filter(c => !c.via && c.padre === id).sort(ord);
  const puo = (id: string, dove: string): boolean => (!dove || !!cartella(dove)) && !percorso(dove).some(c => c.id === id);
  /** Una cartella ricavata diventa un record: da qui esiste anche vuota. */
  async function fissa(id: string): Promise<void> {
    const c = cartella(id); if (!c || Stato.prendi(id)) return;
    await Stato.salva({ id, type: 'cartella', updatedAt: 0, nome: c.mat ? '' : c.nome, ...(c.mat ? { mat: c.mat } : {}) } as CartellaRec, true);
  }
  const metti = (id: string, dove: string) => Stato.salva({ id: 'posto-' + id, type: 'posto', updatedAt: 0, dove } as PostoRec, true);
  type Annulla = () => Promise<void>;
  /** Sposta libri e cartelle in `dove`. Torna come annullare, o null se non c'era niente da spostare (già lì, o una cartella dentro se stessa). */
  async function sposta(ids: string[], dove: string): Promise<Annulla | null> {
    const l = ids.filter(id => puo(id, dove) && di(id) !== dove); if (!l.length) return null;
    const prima = l.map(id => [id, posto(id)?.dove] as const), usate = new Set([dove, ...l, ...l.map(di)]);
    for (const c of usate) await fissa(c);
    for (const id of l) await metti(id, dove);
    Stato.notifica();
    return async () => { for (const [id, d] of prima) if (d == null) Stato.elimina('posto-' + id); else await metti(id, d); Stato.notifica(); };
  }
  /** Una cartella con quel nome dentro `dove`: quella che c'è già, o una nuova. Stesso nome creato su due dispositivi = la stessa. */
  async function crea(n: string, dove = ''): Promise<string> {
    const k = norm(n), gia = dentro(dove).find(c => norm(c.nome) === k); if (gia) return gia.id;
    let id = 'cart-' + k.slice(0, 200) + (dove ? '@' + impronta(dove) : ''); if (vista().nodi.has(id) || Stato.esiste(id)) id = 'cart-' + uid();
    await fissa(dove); await Stato.salva({ id, type: 'cartella', updatedAt: 0, nome: n.trim() } as CartellaRec, true); if (dove) await metti(id, dove);
    Stato.notifica(); return id;
  }
  async function cambia(id: string, x: Partial<CartellaRec>): Promise<Annulla> {
    await fissa(id); const era = { ...Stato.prendi<CartellaRec>(id)! }, scrivi = (y: CartellaRec) => Stato.salva({ ...y, updatedAt: 0 });
    await scrivi({ ...era, ...x }); return () => scrivi(era);
  }
  const rinomina = (id: string, n: string): Promise<Annulla> => cambia(id, { nome: n.trim() });
  /** Elimina la cartella e tiene tutto il contenuto, che sale dove stava lei. */
  const elimina = (id: string): Promise<Annulla> => cambia(id, { via: true });
  /** Per nome, a mano (fino alla vista a cartelle): vuoto = la materia del libro. */
  async function perNome(l: LibroRec, n: string): Promise<string> {
    const v = vista(), k = norm(nomeMateria(l.materia)), m = v.mat.get(k); if (norm(n) && norm(n) !== k) return Array.from(v.nodi.values()).filter(c => !c.via && norm(c.nome) === norm(n)).sort(ord)[0]?.id ?? crea(n);
    if (!m) return ''; if (v.nodi.has(m)) return v.nodi.get(m)!.via ? di(m) : m;
    await Stato.salva({ id: m, type: 'cartella', updatedAt: 0, nome: '', mat: l.materia } as CartellaRec, true); return m;
  }
  return { cartella, di, nome, percorso, dentro, puo, sposta, crea, rinomina, elimina, perNome };
})();
