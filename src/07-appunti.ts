// 07-appunti.ts — Appunti (v0.28, fase 1).
//
// Ispirazione (scouting 13/11): RemNote (appunti e flashcard sono la stessa cosa: «domanda :: risposta»
// scritta nel testo), Obsidian + plugin FSRS (contesto della carta = titolo › sezione; completamenti
// {{…}}), metodo Cornell (spunti / testo / riassunto: arriva nella fase 2), app con AI (generano domande
// dagli appunti: qui le prepara Claude leggendo la copia .md su Drive, senza costi).
// Neuroscienza: appunti con parole proprie (elaborazione generativa) + recupero (le righe-domanda
// diventano carte con ripasso FSRS) + collegamento allo step (interleaving con quiz e piano).
//
// Dati: record 'appunto' (id 'ap-…'). Le carte nascono al salvataggio nel mazzo 'mz-ap-<id>' (figlio di
// 'mz-appunti'), collegato allo stesso sotto-step; una riga cancellata toglie la sua carta.
// Drive: copia «titolo.md» in «Calendario personale/Appunti», SOLO dopo conferma nell'app.

interface Appunto extends Rec { type: 'appunto'; titolo: string; testo: string; riassunto?: string; mano?: Mano; manoPng?: string; fonte?: { id: string; agg?: string; h?: string }; creato?: string; giorno?: string; sub?: string; micro?: string; /** v0.60 (N2): step scelto dall'elenco: il titolo non lo cambia più. */ subMano?: 1; drive?: { id: string; agg: number; h?: string }; driveChiesto?: number;
  /** U-091 (R2): impronta del testo quando si è risposto no a «Salvare su Drive?». */ driveNo?: string;
  /** 23/12: altra versione di un appunto cambiato su due dispositivi (UnioneParti). */ alt?: string;
  /** blocco 5: appunto nato dal foglio «Fine quiz» (concetti: li assegna il blocco 6). */ origine?: { tipo: 'quiz'; scheda: string; concetti: string[]; modello?: string }; }

const Appunti = (() => {
  const tutti = () => Stato.tutti<Appunto>('appunto').sort((a, b) => b.updatedAt - a.updatedAt);
  /** Carte contenute nel testo: «domanda :: risposta» e righe con {{completamenti}}; contesto = titoli sopra. */
  function estraiCarte(testo: string): { f: string; r: string; ctx: string }[] {
    const out: { f: string; r: string; ctx: string }[] = [], titoli: string[] = [];
    for (const riga of testo.split('\n')) {
      const t = /^(#{1,4})\s+(.+)$/.exec(riga.trim());
      if (t) { titoli.length = t[1].length - 1; titoli[t[1].length - 1] = t[2].trim(); continue; }
      const x = riga.replace(/^\s*(?:[-*•]|\d+[.)])\s+/, '').trim(); if (!x) continue;
      const ctx = titoli.filter(Boolean).join(' › ');
      const q = rigaCarta(x);   // U-089: anche «a::b»; i segnaposto dei modelli non sono carte
      if (q) out.push({ ...q, ctx });
      else if (!segnapostoCarta(x) && /\{\{[^}]+\}\}/.test(x)) out.push({ f: x, r: '', ctx });
    }
    return out;
  }
  /** L'appunto da cui è nata una copia, anche una copia di una copia; se non è una copia, lui stesso. */
  const radice = (id: string) => { for (let i = 0, x; i < 20 && (x = Stato.rec.get(id) as Appunto | undefined)?.alt; i++) id = x!.alt!; return id; };
  /** Le altre versioni di un appunto: le vive, o con `tolte` anche quelle eliminate. */
  const copie = (id: string, tolte = false) => ([...Stato.rec.values()] as Appunto[]).filter(b => b.type === 'appunto' && b.alt && (tolte || !b.deleted) && radice(b.id) === id);
  /** Allinea il mazzo dell'appunto alle righe-carta attuali. Restituisce [nuove, tolte]. `senza` = l'appunto che si sta eliminando: le sue righe non contano più. */
  function sincronizzaCarte(a: Appunto, senza?: string): [number, number] {
    // le carte rimaste anche nell'appunto da cui nasce questa copia sono già in quel mazzo: qui sarebbero doppie. 24/12: due carte diverse possono avere la stessa domanda (`nota` = la carta c'è già, di qua o di là)
    const capo = radice(a.id), gia = a.alt ? [Stato.prendi<Appunto>(capo), ...copie(capo).filter(b => b.id < a.id)].flatMap(b => b && b.id !== senza ? estraiCarte(b.testo) : []) : [], mazzoDi = (id: string) => 'mz-ap-' + id.replace(/^ap-/, ''), idM = mazzoDi(a.id);
    const nota = (x: { f: string; r: string }) => ([...Stato.rec.values()] as Carta[]).some(c => c.type === 'carta' && c.f && (c.mazzo === idM || c.mazzo === mazzoDi(capo) && !Carte.ancora(c, gia)) && Carte.stessa(c, x));
    const lista = estraiCarte(a.testo).filter(x => { const l = gia.filter(y => norm(y.f) === norm(x.f)); return !l.length || !l.some(y => Carte.stessa(y, x)) && nota(x); });
    const esistenti = Stato.tutti<Carta>('carta', true).filter(c => c.mazzo === idM);
    if (!lista.length && !esistenti.length) return [0, 0];
    if (!Stato.prendi<Mazzo>('mz-appunti')) Stato.salva({ id: 'mz-appunti', type: 'mazzo', updatedAt: 0, nome: '📝 Dagli appunti' } as Mazzo, true);
    const m = Stato.prendi<Mazzo>(idM);
    const nome = '📝 ' + (a.titolo || 'Appunto');
    if (!m || m.nome !== nome || m.sub !== a.sub) Stato.salva({ ...(m || {}), id: idM, type: 'mazzo', updatedAt: 0, nome, padre: 'mz-appunti', sub: a.sub, micro: a.micro } as Mazzo, true);
    const prima = new Set(esistenti.map(c => c.id));
    const nuove = Carte.riempi(idM, lista, undefined, true);
    const idl = Carte.idDi(idM, lista), ids = new Set(idl);
    lista.forEach((x, k) => { const c = Stato.prendi<Carta>(idl[k]), ctx = x.ctx || undefined; if (c && c.ctx !== ctx) { c.ctx = ctx; Stato.salva(c, true); } });
    const altri = new Map<string, { f: string; r: string }[]>();   // le altre copie di questo appunto, anche eliminate: da lì può essere arrivata una riga
    if (a.alt) altri.set(mazzoDi(capo), gia);
    const morte = new Set<string>();   // mazzi delle copie tolte perché superate: le loro righe sono qui, le loro carte sarebbero doppie
    copie(capo, true).forEach(b => { if (b.id !== a.id) { altri.set(mazzoDi(b.id), b.deleted || !a.alt || b.id === senza ? [] : estraiCarte(b.testo).filter(y => b.id < a.id || !lista.some(x => Carte.stessa(x, y)))); if (b.deleted && !a.alt) morte.add(mazzoDi(b.id)); } });
    if (altri.size) Carte.daCopie(idM, lista, altri);
    const via = Stato.tutti<Carta>('carta', true).filter(c => morte.has(c.mazzo) || prima.has(c.id) && !ids.has(c.id)).map(c => c.id);   // U-012: le riscritte le ha già passate riempi
    // N91 (31/12): una riga scritta solo in un'«altra versione» ha la carta in questo mazzo finché la copia non ha il suo. Prima la prende la copia, col ripasso; poi si toglie da qui
    if (!a.alt || via.length) copie(capo).forEach(b => { if (!a.alt || b.id > a.id) sincronizzaCarte(b, senza); });   // riga in più copie: la carta è della prima per id, una sola
    let tolte = 0; for (const id of [...via, ...morte]) if (Stato.prendi(id)) { Stato.elimina(id); if (prima.has(id)) tolte++; }
    Stato.notifica();
    return [nuove, tolte];
  }
  function salva(a: Appunto): [number, number] {
    a.titolo = a.titolo.trim() || (a.testo.trim().split('\n')[0] || 'Appunto').replace(/^#+\s*/, '').slice(0, 60);
    if (!a.subMano) { const col = Carte.collega(a.titolo); if (col.sub) { a.sub = col.sub; a.micro = col.micro; } }
    Stato.salva(a);
    if (a.mano && a.mano.im && a.mano.im.length) Allegati.alleggerisci(a.id).catch(e => console.warn('Allegati: alleggerimento rimandato', e));   // v0.57 (A14)
    return sincronizzaCarte(a);
  }
  function nuovo(extra: Partial<Appunto> = {}): Appunto { return { id: 'ap-' + uid(), type: 'appunto', updatedAt: 0, titolo: '', testo: '', creato: ymd(new Date()), ...extra }; }
  /** Domande sbagliate dei quiz dello stesso sotto-step, ancora aperte. */
  function errori(a: Appunto): Domanda[] { if (!a.sub) return []; return Domande.aperte().filter(d => { const t = d.schedaId.startsWith('sim:') ? null : trovaScheda(d.schedaId); return !!t && t.k === a.sub; }); }
  /** U-094: impronta del testo importato da Drive; se l'appunto non la ha più, è stato modificato nell'app. */
  const firma = (titolo: string, testo: string) => Carte.hash(titolo + '\n' + testo);
  /** Import da Drive (.md, .txt, cartelle): chunk biblioteca-appunti.js, al primo uso. */
  const importaDrive = (voci: { id: string; name: string; mimeType?: string }[], percorso = '', conflitti = [0]): Promise<number> => caricaChunk('biblioteca-appunti.js', () => typeof appuntiDaDrive !== 'undefined').then(() => appuntiDaDrive(voci, percorso, conflitti));
  /** U-011: con «Annulla» (appunto, mazzo e carte con le loro memorie tornano com'erano). */
  function elimina(a: Appunto, testo = 'Appunto eliminato (la copia su Drive, se c\'è, resta).'): void {
    // N91: ciò che è scritto solo qui se ne va con questo appunto; ciò che è anche nelle altre versioni passa a loro, coi ripassi. «Annulla» rimette tutto al suo posto
    const rifai = (senza?: string) => { sincronizzaCarte(a); copie(radice(a.id)).filter(b => b.id !== a.id).forEach(b => sincronizzaCarte(b, senza)); };
    rifai(a.id);
    const mz = 'mz-ap-' + a.id.replace(/^ap-/, '');
    eliminaConAnnulla([...Stato.tutti<Carta>('carta', true).filter(c => c.mazzo === mz).map(c => c.id), mz, a.id], testo, rifai);
  }
  /** Copia Markdown su Drive (crea o aggiorna lo stesso file). */
  const salgono = new Map<string, Promise<void>>();
  /** Una copia alla volta per appunto: due di seguito, partite insieme, facevano nascere due file su Drive. */
  function suDrive(a: Appunto): Promise<void> {
    const p = (salgono.get(a.id) || Promise.resolve()).catch(() => undefined).then(() => copiaSu(Stato.prendi<Appunto>(a.id) || a)); salgono.set(a.id, p);
    return p.finally(() => { if (salgono.get(a.id) === p) salgono.delete(a.id); });
  }
  async function copiaSu(a0: Appunto): Promise<void> {
    if (a0.deleted) return;
    // 25/12: si manda una copia di com'è adesso. Alla fine si segna solo «copiato» sull'appunto di allora: prima si risalvava quello vecchio, e ciò che si era scritto mentre saliva spariva
    const a: Appunto = JSON.parse(JSON.stringify(a0)), h = impronta(a), D = Drive.per(), cart = await D.sottocartella('Appunti');
    const nome = (a.titolo || 'Appunto').replace(/[\\/:*?"<>|]/g, '-') + '.md';
    const corpo = '# ' + a.titolo + '\n\n' + (a.sub ? '_Step: ' + Studio.etichetta(a.sub) + (a.micro ? ' · ' + a.micro : '') + '_\n\n' : '') + a.testo + '\n' + (a.riassunto ? '\n---\n**Riassunto:** ' + a.riassunto + '\n' : '');
    if (!manoVuota(a.mano)) {   // v0.31: anche la pagina a mano, come PNG
      await disegnoMano(); await caricaImmaginiMano(a.mano!); const png = await (await fetch(immagineMano(a.mano!, 1400))).blob();
      a.manoPng = await D.carica(nome.replace(/\.md$/, '.png'), cart, png, 'image/png', a.manoPng);
      const r = Stato.prendi<Appunto>(a.id); if (r && !r.deleted && r.manoPng !== a.manoPng) { r.manoPng = a.manoPng; Stato.salva(r); }   // subito: se il testo poi non sale, il giro dopo riusa questo file
    }
    const id = await D.carica(nome, cart, corpo + (a.manoPng ? '\n![Pagina a mano](' + nome.replace(/\.md$/, '.png') + ')\n' : ''), 'text/markdown', a.drive && a.drive.id);
    const r = Stato.prendi<Appunto>(a.id); if (!r || r.deleted) return;
    r.drive = { id, agg: Date.now(), h }; Stato.salva(r);
  }
  const impronta = (a: Appunto) => Carte.hash(a.titolo + '\n' + a.testo + (a.riassunto || '') + (a.mano ? a.mano.t.length + ':' + a.mano.t.join('').length + (a.mano.im?.length ? JSON.stringify(a.mano.im.map(i => [i.x, i.y, i.w, i.h])) : '') : ''));
  const daSalvareSuDrive = (a: Appunto) => !a.drive || a.drive.h !== impronta(a);
  // ---------- Fase 2: sezioni Cornell e ripasso dell'appunto ----------
  /** Divide l'appunto in sezioni (dai titoli); spunti = titolo + domande «::» + righe che finiscono con «?». */
  // U-181 (R22): le sezioni dipendono solo da titolo e testo: si ricalcolano quando cambiano (Oggi, coda e Ripassa le chiedono di continuo)
  const SEZIONI = new Map<string, { t: string; s: { id: string; titolo: string; spunti: string[]; testo: string }[] }>();
  function sezioni(a: Appunto): { id: string; titolo: string; spunti: string[]; testo: string }[] {
    const t = (a.titolo || '') + '\n' + a.testo, c = SEZIONI.get(a.id);
    if (c && c.t === t) return c.s.map(x => ({ ...x, spunti: x.spunti.slice() }));
    const s = calcolaSezioni(a); SEZIONI.set(a.id, { t, s }); return s.map(x => ({ ...x, spunti: x.spunti.slice() }));
  }
  function calcolaSezioni(a: Appunto): { id: string; titolo: string; spunti: string[]; testo: string }[] {
    const out: { id: string; titolo: string; spunti: string[]; testo: string }[] = [];
    let cur = { titolo: a.titolo || 'Appunto', righe: [] as string[] };
    const chiudi = () => {
      const testo = cur.righe.join('\n').trim(); if (!testo) return;
      const spunti: string[] = [];
      for (const r of cur.righe) { const x = r.replace(/^\s*(?:[-*•]|\d+[.)])\s+/, '').trim(); const q = rigaCarta(x); if (q) spunti.push(q.f); else if (/\?\s*$/.test(x)) spunti.push(x); else if (/\{\{/.test(x)) spunti.push(x.replace(/\{\{[^}]+\}\}/g, '[…]')); }
      out.push({ id: Carte.hash(norm(cur.titolo)), titolo: cur.titolo, spunti, testo });
    };
    for (const r of a.testo.split('\n')) { const t = /^#{1,4}\s+(.+)$/.exec(r.trim()); if (t) { chiudi(); cur = { titolo: t[1].trim(), righe: [] }; } else cur.righe.push(r); }
    chiudi();
    return out;
  }
  const idMemS = (a: Appunto, s: string) => 'mem-ap-' + a.id.replace(/^ap-/, '') + '-' + s;
  function valutaSezione(a: Appunto, s: string, g: number): void {
    const oggiK = ymd(new Date()), id = idMemS(a, s), m = Stato.prendi<Memoria>(id);
    const t = m && m.ultimo ? Math.max(0, Math.round((daDt(oggiK).getTime() - daDt(m.ultimo).getTime()) / 864e5)) : 0;
    const st = Ripassi.passo(m && m.ultimo ? { d: m.d, s: m.s } : null, g, t), iv = g === 1 ? 1 : Ripassi.intervallo(st.s, Ripassi.ritenzione(oggiK));
    const d = daDt(oggiK); d.setDate(d.getDate() + iv);
    Stato.salva({ id, type: 'memoria', updatedAt: 0, er: 'appunto:' + a.id + ':' + s, d: st.d, s: st.s, due: ymd(d), ultimo: oggiK, n: (m ? m.n : 0) + 1, lapsi: (m ? m.lapsi : 0) + (m && g === 1 ? 1 : 0), log: ((m && m.log) || []).concat([[oggiK, g]] as any).slice(-30) } as Memoria);
  }
  /** Sezioni da ripassare oggi (mai ripassate o scadute). */
  /** Sezioni da ripassare oggi: scadute, oppure mai ripassate se l'appunto è di ieri o prima (un giorno di distanza aiuta il ricordo). */
  function daRipassare(a: Appunto, oggiK = ymd(new Date())) {
    const nato = a.creato || ymd(new Date(a.updatedAt || Date.now()));
    return sezioni(a).filter(s => { const m = Stato.prendi<Memoria>(idMemS(a, s.id)); return m ? Ripassi.dovuta(m, m.due, oggiK) : nato < oggiK; });
  }
  // U-181 (R22): stessa risposta finché non cambiano i dati (Stato.ver) o il giorno
  let daRipM: { v: number; g: string; l: Appunto[] } | null = null;
  const appuntiDaRipassare = (): Appunto[] => {
    const g = ymd(new Date());
    if (!daRipM || daRipM.v !== Stato.ver || daRipM.g !== g) daRipM = { v: Stato.ver, g, l: tutti().filter(a => daRipassare(a, g).length) };
    return daRipM.l.slice();
  };
  /** v0.32: sezione dell'appunto che parla di più di un testo (parole in comune, pesate per lunghezza). */
  function sezionePer(a: Appunto, testo: string): { id: string; titolo: string; testo: string } | null {
    const parole = (s: string) => new Set(norm(s).split(/[^a-z0-9àèéìòù]+/).filter(w => w.length > 3));
    const q = parole(testo); let best: any = null, punti = 0;
    for (const s of sezioni(a)) { const p = parole(s.titolo + ' ' + s.testo); let n = 0; q.forEach(w => { if (p.has(w)) n++; }); if (n > punti) { punti = n; best = s; } }
    return punti >= 2 ? best : null;
  }
  /** Aggiunge una riga-carta in fondo, sotto «## Dagli errori dei quiz». */
  function aggiungiRiga(a: Appunto, riga: string): void {
    if (a.testo.includes(riga)) return;
    a.testo = /^## Dagli errori dei quiz$/m.test(a.testo) ? a.testo.replace(/\s*$/, '') + '\n' + riga + '\n' : a.testo.replace(/\s*$/, '') + '\n\n## Dagli errori dei quiz\n' + riga + '\n';
    salva(a);
  }
  /** Appunti che citano questo con [[titolo]]. */
  function citatoDa(a: Appunto): Appunto[] { const t = norm(a.titolo); return tutti().filter(x => x.id !== a.id && (x.testo.match(/\[\[([^\]]+)\]\]/g) || []).some(l => norm(l.slice(2, -2)) === t || t.includes(norm(l.slice(2, -2))))); }
  function trova(titolo: string): Appunto | undefined { const t = norm(titolo); return tutti().find(x => norm(x.titolo) === t) || tutti().find(x => norm(x.titolo).includes(t)); }
  // ---- v0.60 (N1): la «Nota del giorno» di Oggi è un appunto datato (un solo blocco note) ----
  /** Id fisso per data (come la vecchia nota 'giorno-<data>'): niente doppioni tra dispositivi. */
  const idGiorno = (k: string) => 'ap-giorno-' + k;
  const titoloGiorno = (k: string) => 'Appunto del ' + fmt(daYmd(k), { day: 'numeric', month: 'long', year: 'numeric' });
  // 19/12 (Oggi a 3 elementi): il riquadro «Appunto di oggi» non c'è più; testoGiorno/salvaGiorno/sincronizzaGiorno tolti. L'appunto datato resta negli Appunti.
  /** Una tantum, idempotente: ogni vecchia nota con testo diventa un appunto e la nota resta intatta (si può tornare indietro).
   *  N1 (v0.60): la nota del giorno → l'appunto datato di quel giorno. D10 (09/12): le altre note di Altro → `ap-nota-<id>`,
   *  con i tag in fondo come #tag e la data della nota; un solo archivio di testo libero. */
  function migraNote(): number {
    let n = 0;
    for (const x of Stato.tutti<Nota>('nota')) {
      if (x.giorno ? !x.testo.trim() || Stato.esiste(idGiorno(x.giorno)) : !(x.titolo + x.testo).trim() || Stato.esiste('ap-nota-' + x.id)) continue;
      Stato.salva(nuovo(x.giorno ? { id: idGiorno(x.giorno), titolo: titoloGiorno(x.giorno), testo: x.testo, creato: x.giorno, giorno: x.giorno }
        : { id: 'ap-nota-' + x.id, titolo: x.titolo.trim() || x.testo.trim().split('\n')[0].slice(0, 60), creato: ymd(new Date(x.updatedAt || Date.now())),
          testo: x.testo + (x.tag.length ? '\n\n' + x.tag.map(t => '#' + t).join(' ') : '') }), true); n++;
    }
    if (n) Stato.notifica();
    return n;
  }
  /** v0.60 (N2): gli step a cui collegare un appunto — prima le voci dei piani attivi, poi i sotto-step dei corsi. */
  function passiCollegabili(): { k: string; t: string }[] {
    const visti = new Set<string>(), out: { k: string; t: string }[] = [];
    const metti = (k: string, t: string) => { if (!k || visti.has(k)) return; visti.add(k); out.push({ k, t }); };
    for (const p of Studio.pianiAttivi()) for (const g of p.giorni) for (const v of g.voci) if (!v.speciale && !v.isBuffer) metti(v.k, v.t);
    for (const pk of Studio.pkStep()) for (const ma of pk.materie) for (const s of ma.sottostep) metti(s.k, s.titolo);
    return out;
  }
  /** 22/12: gli appunti dell'unità di una voce di piano intelligente, quelli veri prima dei richiami, i più recenti prima. Un appunto salvato quando il menu
   *  non lo legava (o di un piano eliminato) si riconosce dal titolo che il menu gli dava, se l'unità è una sola. Solo lettura: non si riscrive niente. */
  function diVoce(p: PkPiano, v: VocePianoAI, tra = tutti()): Appunto[] {
    const u = unitaVoce(v.k), t = u && ((p as PkPianoAI).unita || []).find(x => x.uid === v.uid)?.titolo; if (!u) return [];
    const dalTitolo = (x: string) => !!t && (x.startsWith(t + ' · L') || x.replace(/^🔁 Ripasso \d+ · /u, '') === t && x !== t || x === 'Richiamo · ' + t) && unitaColTitolo(t) === 1;
    const ric = (a: Appunto) => +a.id.startsWith('ap-rich-');
    return tra.filter(a => { const s = unitaVoce(a.sub); return s && pianoVivo(s) ? s === u : (s || !a.sub && !a.subMano) && dalTitolo(a.titolo); }).sort((a, b) => ric(a) - ric(b) || (b.updatedAt || 0) - (a.updatedAt || 0));
  }
  /** 19/12 (allineamento 145.4): piano e voce a cui è legato un appunto, per il quiz da Appunti. Prima la chiave uguale, poi lo
   *  stesso uid della stessa materia e piano (la chiave cambia con «Ricalcola», l'uid no: come ArchivioQuiz.uidDi). */
  function vocePiano(sub?: string): { pianoId?: string; voceId?: string } {
    if (!sub) return {};
    const [m, q, u, l] = sub.split('~'), simili: [PkPiano, VocePiano][] = [];
    for (const p of Studio.pianiAttivi()) for (const g of p.giorni) for (const v of g.voci) {
      if (v.speciale) continue;
      if (v.k === sub) return { pianoId: p.id, voceId: v.k };
      const x = v.k.split('~'); if (u && x[0] === m && x[1] === q && x[2] === u) simili.push([p, v]);
    }
    const t = simili.find(([, v]) => v.k.split('~')[3] === l) || simili[0];
    return t ? { pianoId: t[0].id, voceId: t[1].k } : {};
  }
  return { firma, sincronizzaCarte, diVoce, vocePiano, passiCollegabili, idGiorno, migraNote, sezionePer, aggiungiRiga, citatoDa, trova, errori, importaDrive, sezioni, valutaSezione, daRipassare, appuntiDaRipassare, idMemS, tutti, estraiCarte, salva, nuovo, elimina, suDrive, daSalvareSuDrive, impronta };
})();

/** Chiede conferma e salva la copia su Drive (regola: niente su Drive senza conferma). */
async function chiediDrive(a: Appunto, forza = false): Promise<void> {
  if (!Drive.collegato || !Appunti.daSalvareSuDrive(a)) { if (forza && !Drive.collegato) avviso(IN_ARTEFATTO ? SOLO_APP : 'Collega Google Drive da Altro › Dati e backup › Google Drive.'); return; }
  // U-091 (R2): un «no» vale finché l'appunto non cambia; dal menu (forza) si chiede sempre
  if (!forza && a.driveNo === Appunti.impronta(a)) return;
  const s = await chiedi('Salvare «' + a.titolo + '» su Drive?', [{ testo: a.drive ? '☁︎ Aggiorna la copia' : '☁ Salva su Drive', valore: 'si' }],
    'Copia .md' + (!manoVuota(a.mano) ? ' + pagina a mano in PNG' : '') + ' in «Calendario personale/Appunti». L\'appunto resta comunque salvato nell\'app.' + (forza ? '' : ' Se annulli, non te lo richiedo finché non lo modifichi.'));
  if (s !== 'si') {
    const x = forza ? null : Stato.prendi<Appunto>(a.id);
    if (x) { x.driveNo = Appunti.impronta(x); void Stato.salva(x, true); }
    return;
  }
  if (serveGoogle()) return;
  const su = async (): Promise<void> => { try { await Appunti.suDrive(a); avviso('☁︎ Salvato su Drive.'); } catch (e) { Drive.avvisa(e, su, 'Appunto non salvato su Drive. '); } };
  await su();
}

// ---------- Editor ----------
/** U-026: prompt del tutor per un appunto, con la materia dedotta da titolo e sottoargomento. */
const tutorDi = (a: Appunto) => Dominio.promptTutor(Spiega.materia(a.titolo + ' ' + (a.sub ? nomeMateria(materiaDi(a.sub)) : '')));
/** Lezione audio dell'appunto aperto (assistente vocale; prima toccava il pulsante 🎙 della barra). */
let audioAppunto: (() => void) | null = null;
/** L'appunto aperto adesso: ciò che uno già chiuso stava preparando (trascrizione, foto, domande) lo riceve lui, se è lo stesso. */
let appuntoAperto: { id: string; segnale: AbortSignal; allega: (t: string, pagine?: { s: string; w: number; h: number }[]) => Promise<boolean> } | null = null;
/** Mappe concettuali (14/12): editor, miniature e mappe dentro gli appunti sono nel chunk mappe.js, caricato al primo uso. */
const conMappe = () => caricaChunk('mappe.js', () => typeof Mappe !== 'undefined');
function apriMappa(id?: string, opz?: OpzMappa): void {
  conMappe().then(() => caricaChunk('mappe-editor.js', () => typeof MappeEditor !== 'undefined')).then(() => MappeEditor.apri(id, opz), (e: Error) => avviso('La mappa non si apre: ' + e.message));
}
/** Blocco 3 (intervento 1): la mappa del libro è una mappa come le altre. La riapre se c'è, se no la crea dai titoli dell'indice.
 *  Un solo ingresso per Biblioteca e Crea. Il chunk mappa-concetti.js porta anche i colori della padronanza e «Ricostruisci». */
const conMappaConcetti = () => caricaChunk('mappa-concetti.js', () => typeof MappaConcetti !== 'undefined').then(() => MappaConcetti.pronto());
/** 15/12 (voce 109, spazio in app.js): i corpi stanno nel chunk (MappaConcetti.apriLibro / apriConcetti), che si carica comunque;
 *  qui resta solo il caricamento con l'avviso se non arriva. Mappa dall'indice del libro; mappa dai concetti dei quiz (intervento 7, 0 token). */
const conMappa = (f: () => void): void => void conMappaConcetti().then(f, () => avviso('Mappa non disponibile: controlla la connessione.'));
function apriMappaLibro(id: string, ricostruisci = false): void { conMappa(() => void MappaConcetti.apriLibro(id, ricostruisci)); }
function apriMappaConcetti(id: string): void { conMappa(() => void MappaConcetti.apriConcetti(id)); }
/** 23/12: più PDF nello stesso libro senza «parte dal p. N»: le pagine del secondo avevano gli stessi numeri del primo. Qui i file stanno in fila: il PDF
 *  dell'indice tiene i suoi numeri (la mappa vale per lui), gli altri continuano dopo l'ultima pagina. Un PDF solo, o parti già numerate: lo stesso
 *  oggetto. La copia non si salva mai. `basi` (LezioneRec.fila) = le basi di quando la lezione è nata, un file arrivato dopo sta in coda; una lezione
 *  di prima ({}) resta coi numeri di prima. */
function inFila(l: LibroRec, basi?: Record<string, number>): LibroRec {
  const ps = l.pdf || [], soli = ps.filter(f => !f.segmentoDa), note = !!basi && Object.keys(basi).length > 0; if (!soli.length || ps.length < 2 && !(note && basi![ps[0].nome])) return l;
  soli.sort((a, b) => +!a.id - +!b.id || +!a.pagine - +!b.pagine);   // in coda chi non ha il file, poi chi non dice quante pagine ha (10.000 di riserva: numeri strani per chi segue)
  const primo = !ps.some(f => f.segmentoDa === 1) && (soli.find(f => f.id && f.id === l.indicePdf) || soli[0]), base = new Map<PdfLibro, number>();
  let fine = ps.reduce((m, f) => f === primo || f.segmentoDa ? Math.max(m, (f.segmentoDa || 1) - 1 + (f.pagine || 1e4)) : m, 0);
  for (const f of soli) if (f !== primo) { base.set(f, fine); fine += f.pagine || 1e4; }
  if (!base.size && !note) return l;
  return { ...l, pdf: ps.map(f => f.segmentoDa ? f : { ...f, segmentoDa: (basi ? basi[f.nome] ?? (note ? base.get(f) ?? fine : 0) : base.get(f) || 0) + 1 }) };
}
/** Intervalli dei file del libro → numeri di pagina del libro intero, senza doppioni. */
const numeriLibro = (l: LibroRec, iv: { file: string; da: number; a: number }[], di = inFila(l)): number[] => [...new Set(iv.flatMap(x => Array.from({ length: x.a - x.da + 1 },
  (_, i) => (di.pdf.find(f => f.nome === x.file)?.segmentoDa || 1) - 1 + x.da + i)))].sort((a, b) => a - b);
/** 23/12 (due difetti alti trovati da D): il numero di pagina di un libro con più PDF cambia quando un file cresce, arriva o prende l'indice. Una lezione è il
 *  suo FILE (per nome: `Biblioteca` sostituisce così) e la pagina NEL file. Qui i suoi numeri diventano quelli di adesso; 0 = pagina che non c'è più.
 *  Una lezione di prima non dice il file: `nome` se chi chiede lo sa, se no il primo che ha quelle pagine. */
function numeriOra(l: LibroRec, z: LezioneRec, nome?: string): number[] {
  const o = inFila(l), P = z.pagine, di = (f: PdfLibro) => (f.segmentoDa || 1) - 1,
    p = l.pdf.find(f => nome ? f.nome === nome : di(f) + (f.pagine || 1e4) >= P[P.length - 1]) || l.pdf[0], fila = z.fila || (o !== l && { [p.nome]: di(p) });
  return !fila ? P : P.map(n => {
    const [k, b] = Object.entries(fila).filter(x => x[1] < n).sort((a, b) => b[1] - a[1])[0] || ['', 0], g = o.pdf.filter(x => x.nome === k), f = g.length < 2 && g[0];   // due con lo stesso nome: non si sa quale
    return f && (o === l || n - b <= (f.pagine || 1e4)) ? di(f) + n - b : 0;
  });
}
/** La lezione che c'è già su queste pagine (numeri di adesso), prima quella con le schermate. */
const lezioneSu = (l: LibroRec, ns: number[], voce?: string): LezioneRec | undefined => Stato.tutti<LezioneRec>('lezione').filter(z => !z.deleted && z.fileId === l.id
  && numeriOra(l, z, voce && z.voce === voce ? pdfDiPagina(l, ns[0])?.f.nome : '').join() === ns.join()).sort((a, b) => +!!b.schermate?.length - +!!a.schermate?.length)[0];
/** Allineamento R5 2 (16/12): l'unica conversione «pagina n del libro → PDF che la contiene e pagina nel file = n − base». Prima i PDF
 *  con il file; libro a parti: l'ultima parte che comincia entro n (anche se l'elenco non è in ordine); libro intero: il PDF dell'indice.
 *  La usano apriLibroA, PaginaLibro (foto del quiz, figure della lezione), FontiStudioDrive (lezione da Drive) e DiagnosiIndice. */
function pdfDiPagina(l: LibroRec, n: number): { f: PdfLibro; base: number } | undefined {
  l = inFila(l);
  const ps = l.pdf.some(x => x.id) ? l.pdf.filter(x => x.id) : l.pdf, seg = ps.some(x => x.segmentoDa);
  const f = seg ? ps.filter(x => (x.segmentoDa || 1) <= n).sort((a, b) => (b.segmentoDa || 1) - (a.segmentoDa || 1) || +(b.id === l.indicePdf) - +(a.id === l.indicePdf))[0] : ps.find(x => x.id === l.indicePdf) || ps[0];
  return f && { f, base: seg ? (f.segmentoDa || 1) - 1 : 0 };
}
/** Il libro aperto nel lettore alla pagina stampata `pag` (con la corrispondenza delle pagine, se c'è): Biblioteca e linguetta «p. N» delle mappe. */
const apriLibroA = (l: LibroRec, pag: PaginaStampata) => void caricaFontiStudio().then(() => {
  const n = (l.mappa && l.mappa.tratti.length ? MappaPagine.aPdf(l.mappa, pag) : null) ?? (parseInt(String(pag), 10) || 1), x = pdfDiPagina(l, n);
  if (!x) { avviso('Il libro non ha un PDF da aprire.'); return; }
  return caricaChunk('lettore.js', () => typeof Lettore !== 'undefined').then(() => Lettore.apri(l, x.f, n - x.base));
}).catch(() => avviso('Lettore non disponibile: controlla la connessione.'));
/** [[🗺 titolo]] da solo su una riga: in Lettura diventa la mappa (blocco 2). */
const RIGA_MAPPA = /^\s*\[\[🗺\s*([^\]]+?)\s*\]\]\s*$/u;
/** Lettura di un appunto: pezzi di testo (un paragrafo ciascuno) e mappe; ognuno sa da che riga parte, per spostare una mappa fra i pezzi. */
function htmlLettura(t: string): string {
  const righe = t.split('\n'); let out = '', buf: string[] = [], da = 0;
  const chiudi = () => { if (buf.some(x => x.trim())) out += '<div class="ap-pezzo" data-riga="' + da + '">' + conLink(htmlCarta(buf.join('\n').replace(SEP_CARTA, ' → '), 'mostra')) + '</div>'; buf = []; };
  righe.forEach((r, i) => {
    const m = RIGA_MAPPA.exec(r);
    if (m) { chiudi(); out += '<figure class="mp-blocco" data-mappa="' + esc(m[1]) + '" data-riga="' + i + '"></figure>'; }
    else if (!r.trim()) chiudi();
    else { if (!buf.length) da = i; buf.push(r); }
  });
  chiudi(); return out;
}
function apriAppunto(a?: Appunto, extra: Partial<Appunto> = {}, alRiassunto = false): void {
  const ap = a ? { ...a } : Appunti.nuovo(extra);
  let cambiato = false;
  const v = visore(a ? '📝 Appunto' : '📝 Nuovo appunto', () => { document.body.classList.remove('mano-pieno'); if (cambiato) fine(); else { const x = a && Stato.prendi<Appunto>(ap.id); if (x) chiediDrive(x); } disegna(); });   // N95: appena eliminato non si chiede
  const titolo = h('input.appunto-titolo', { type: 'text', placeholder: 'Titolo', 'aria-label': 'Titolo dell’appunto', value: ap.titolo }) as HTMLInputElement;
  // v0.60 (N2): lo step si sceglie da un elenco (il numero nel titolo resta solo come scorciatoia)
  const passi = Appunti.passiCollegabili();
  if (ap.sub && !passi.some(p => p.k === ap.sub)) passi.unshift({ k: ap.sub, t: '' });
  const sceltaStep = h('select.appunto-collega', { 'aria-label': 'Collega a uno step', onchange: () => { ap.sub = sceltaStep.value || undefined; ap.micro = undefined; ap.subMano = 1; modifica(); } },
    h('option', { value: '' }, passi.length ? 'Collega a uno step…' : 'Nessuno step: crea un piano in Studio'),   // 15/12: niente emoji nel menu
    ...passi.map(p => h('option', { value: p.k, selected: p.k === ap.sub }, Studio.etichetta(p.k) + (p.t ? ' · ' + p.t : '')))) as HTMLSelectElement;
  const collegato = () => ap.subMano ? { sub: ap.sub, micro: ap.micro } : Carte.collega(titolo.value);
  const testo = h('textarea.appunto-testo', { placeholder: 'Scrivi con parole tue.\n\n# Titolo  ·  - punto  (rientro = sotto-punto)\nDomanda :: risposta  → diventa una flashcard\nIl {{mitocondrio}} produce ATP  → completamento', spellcheck: 'true' }, ap.testo) as HTMLTextAreaElement;
  const riass = h('textarea.appunto-riassunto', { rows: 3, placeholder: 'Riassunto (facoltativo): 2-3 frasi con parole tue, senza guardare sopra. È il passaggio che fissa di più.' }, ap.riassunto || '') as HTMLTextAreaElement;
  const stato = h('div.appunto-stato.tenue.piccolo');
  // v0.31: modalità a mano (Pencil) o testo; la pagina a mano sta sopra, il testo (anche trascritto) sotto
  let modo: 'testo' | 'mano' = !manoVuota(ap.mano) ? 'mano' : ((imp() as any).modoAppunti === 'mano' ? 'mano' : 'testo');
  const zonaMano = h('div.mano-zona') as HTMLElement & { esc?: () => void };
  zonaMano.esc = () => history.back();   // v0.80.1: Esc esce dal tutto schermo come il tasto Indietro (popstate → mettiPieno(false))
  let pagina: ReturnType<typeof paginaMano> | null = null, sfondoModello: Mano['sf'] | undefined;
  let scheda: HTMLElement | null = null;
  const aggiungiCarta = (riga: string) => { testo.value = testo.value.replace(/\s*$/, '') + (testo.value.trim() ? '\n' : '') + riga + '\n'; modifica(); salvaOra(); avviso('🃏 Flashcard aggiunta al testo dell\'appunto.'); };
  const anteprima = h('div.appunto-anteprima', { hidden: true });
  const aggiornaStato = () => {
    const n = Appunti.estraiCarte(testo.value).length, col = collegato();
    if (!ap.subMano && sceltaStep.value !== (col.sub || ap.sub || '')) sceltaStep.value = col.sub || ap.sub || '';
    svuota(stato); stato.append('🃏 ' + n + (n === 1 ? ' carta' : ' carte'), cambiato ? ' · modifiche non salvate' : ' · salvato', (() => { const e = col.sub ? Appunti.errori({ ...ap, sub: col.sub }).length : 0; return e ? ' · ⚠️ ' + e + ' errori quiz' : ''; })());
  };
  let timer = 0;
  // C-4 (22/12): se l'appunto cambia su un altro dispositivo mentre qui è aperto (07-appuntoaperto.ts). `ultimo` = com'era all'ultimo salvataggio
  let ultimo: Appunto = { ...ap }, seg: ReturnType<typeof AppuntoAperto.segui> | undefined;
  const apriPagina = () => { if (typeof paginaMano === 'undefined') return; svuota(zonaMano); pagina = paginaMano(zonaMano, ap.mano, modifica, sfondoModello, opzMano); seg?.foglio(pagina.dati()); };
  void caricaChunk('appunti-pilota.js', () => typeof AppuntoAperto !== 'undefined').then(() => {
    if (!v.segnale.aborted) seg = AppuntoAperto.segui({ ap, era: ultimo, caselle: [titolo, testo, riass], pagina: () => pagina, apriPagina, sospeso: () => cambiato, dopo: aggiornaStato, zona: zonaMano, segnale: v.segnale });
  }, () => undefined);
  const salvaOra = (esce = false) => {
    if (!esce && seg?.aspetta()) { clearTimeout(timer); timer = setTimeout(salvaOra, 400) as any; return; }
    ap.titolo = titolo.value; ap.testo = testo.value; ap.riassunto = riass.value.trim() || undefined; const d = pagina?.dati(); if (d && (!seg || seg.mano(d))) ap.mano = manoVuota(d) ? undefined : d;
    if (!ap.testo.trim() && !ap.titolo.trim() && !ap.mano) return;
    const x = Stato.prendi<Appunto>(ap.id); if (seg) seg.riprendi(); else if (x && x.updatedAt !== ultimo.updatedAt) Stato.altraVersione(ap, x);
    const r = Appunti.salva(ap); Object.assign(ap, Stato.prendi<Appunto>(ap.id) || {}); ultimo = { ...ap }; seg?.salvato(pagina?.dati()); cambiato = false; aggiornaStato(); return r;
  };
  const modifica = () => { cambiato = true; aggiornaStato(); clearTimeout(timer); timer = setTimeout(salvaOra, 1500) as any; };
  titolo.addEventListener('input', modifica); testo.addEventListener('input', modifica); riass.addEventListener('input', modifica);
  // U-006: si salva subito se l'app va in background o la pagina si chiude (prima: persa l'ultima frase scritta entro 1,5 s)
  const salvaUscita = () => {
    if (!titolo.isConnected) { document.removeEventListener('visibilitychange', suVisibilita); return; }
    if (cambiato) { clearTimeout(timer); salvaOra(true); }
  };
  const suVisibilita = () => { if (document.visibilityState === 'hidden') salvaUscita(); };
  v.segnale.addEventListener('abort', () => clearTimeout(timer));   // chiuso perché i dati si sono cancellati: non si risalva dopo
  document.addEventListener('visibilitychange', suVisibilita, { signal: v.segnale }); for (const e of ['pagehide', 'imc-salva']) addEventListener(e, salvaUscita, { signal: v.segnale });   // U-157 (R2): via alla chiusura del visore
  function fine(): void {
    clearTimeout(timer); const r = salvaOra(true);
    // richiesta gentile, non obbligo: solo per appunti lunghi senza riassunto, una volta per appunto
    const x0 = Stato.prendi<Appunto>(ap.id);
    if (x0 && !x0.riassunto && x0.testo.length > 400 && !(x0 as any).riassChiesto) { (x0 as any).riassChiesto = 1; Stato.salva(x0, true); const scrivi = () => apriAppunto(Stato.prendi<Appunto>(ap.id)!, {}, true); setTimeout(() => avviso('✍️ Ti va di scrivere il riassunto in 2-3 frasi?', 7000, scrivi, [{ testo: 'Scrivi', fn: scrivi }]), 1200); } if (r && (r[0] || r[1])) avviso('🃏 ' + (r[0] ? r[0] + ' carte nuove/aggiornate' : '') + (r[0] && r[1] ? ', ' : '') + (r[1] ? r[1] + ' tolte' : '')); const x = Stato.prendi<Appunto>(ap.id); if (x) setTimeout(() => chiediDrive(x), 300); }
  // U-088: execCommand('insertText') entra nella pila di Annulla del browser (setRangeText no: Ctrl+Z dopo «H» toglieva il testo scritto prima)
  const scriviIn = (t: string, s: number, e: number) => { testo.focus(); testo.setSelectionRange(s, e); if (document.activeElement !== testo || !document.execCommand('insertText', false, t)) testo.setRangeText(t, s, e, 'end'); };   // senza fuoco (Anteprima: campo nascosto) execCommand scriverebbe altrove
  const inserisci = (prima: string, dopo = '', segnaposto = '') => {
    const s = testo.selectionStart, e = testo.selectionEnd, vuota = s === e, sel = testo.value.slice(s, e) || segnaposto;
    scriviIn(prima + sel + dopo, s, e); if (vuota) testo.setSelectionRange(s + prima.length, s + prima.length + sel.length);
    modifica();
  };
  const aCapo = (pref: string) => { const s = testo.selectionStart, e = testo.selectionEnd, ini = testo.value.lastIndexOf('\n', s - 1) + 1; scriviIn(pref, ini, ini); testo.setSelectionRange(s + pref.length, e + pref.length); modifica(); };
  // Lettura (👁): il testo com'è, con le mappe [[🗺 …]] disegnate; dentro si spostano (blocco 2 delle mappe, 14/12)
  const lettura = () => {
    anteprima.innerHTML = htmlLettura(testo.value); anteprima.dataset.righe = String(testo.value.split('\n').length); caricaImmagini(anteprima);
    attivaLink(anteprima, () => { salvaOra(); cambiato = false; v.chiudi(); }, { da: ap.id, inserisci: aggiungiTesto, fine: () => { if (!anteprima.hidden) lettura(); },
      sposta: (da, prima) => {
        const r = testo.value.split('\n'), [riga] = r.splice(da, 1), prec = testo.value;
        if (prima !== null) r.splice(prima > da ? prima - 1 : prima, 0, riga);
        const nuovo = r.join('\n'); if (nuovo !== prec) { testo.value = nuovo; modifica(); } lettura();
        if (prima === null) avviso('Mappa tolta dall’appunto: resta negli Appunti.', 5000, () => { testo.value = prec; modifica(); lettura(); }, [{ testo: 'Annulla', fn: () => { testo.value = prec; modifica(); lettura(); } }]);
      } });
  };
  const eliminato = () => v.segnale.aborted && !Stato.prendi(ap.id) && Stato.esiste(ap.id);   // uno nuovo, mai salvato, non esiste ancora
  /** In fondo all'appunto: testo e pagine. 25/12: ciò che arriva dopo (trascrizione, AI, file) può trovarlo chiuso, riaperto, cambiato o eliminato: va nell'appunto com'è adesso
   *  (si sdoppiava in «altra versione»), e uno eliminato non torna (false). Senza pagine lavora subito, nello stesso giro. */
  const allega = async (t: string, pagine: { s: string; w: number; h: number }[] = []): Promise<boolean> => {
    if (pagine.length) { modo = 'mano'; await mostraModo(); if (!pagina) return false; }
    if (v.segnale.aborted && appuntoAperto && appuntoAperto.id === ap.id && !appuntoAperto.segnale.aborted) return appuntoAperto.allega(t, pagine);
    if (eliminato()) return false;
    if (v.segnale.aborted || !cambiato && !seg?.aspetta()) seg?.riprendi();   // prima ciò che è cambiato altrove, poi l'aggiunta (mai a penna giù)
    if (pagine.length) pagina!.inserisci(pagine);
    if (t) testo.value = testo.value.replace(/\s*$/, '') + (testo.value.trim() ? '\n\n' : '') + t + '\n';
    modifica(); salvaOra(); if (!anteprima.hidden) lettura();
    await Stato.scritto(); return !Stato.inAttesa(ap.id);   // 26/12: «8 pagine inserite» usciva prima della scrittura, e 6 MB non stanno nella copia d'emergenza: chi chiudeva subito le perdeva. Non scritta: lo dice già Stato, e «inserite» non si dice
  };
  const aggiungiTesto = (t: string) => void allega(t);
  const aggiungiDomande = (r: string[]) => void allega('## Domande\n' + r.join('\n')).then(si => si ? avviso('🃏 ' + r.length + ' domande aggiunte.') : nonAggiunto('Domande'));
  const nonAggiunto = (nome: string) => Stato.prendi(ap.id) && Stato.inAttesa(ap.id) || avviso('Appunto eliminato: «' + nome + '» non è stato aggiunto.', 8000);   // in attesa può essere l'eliminazione stessa: si tace solo se l'appunto c'è (lo dice già Stato)
  appuntoAperto = { id: ap.id, segnale: v.segnale, allega };
  /** « «titolo»» se adesso l'appunto non è a schermo: l'avviso dice dov'è finito il file (frase dell'utente, 25/12). Senza titolo: «Appunto», come nell'elenco. */
  const altrove = (): string => {
    if (appuntoAperto?.id === ap.id && !appuntoAperto.segnale.aborted) return '';
    const t = [...(Stato.prendi<Appunto>(ap.id) || ap).titolo.trim() || 'Appunto'];
    return ' «' + (t.length > 60 ? t.slice(0, 59).join('').trimEnd() + '…' : t.join('')) + '»';
  };
  const occhio = h('button', { title: 'Lettura', 'aria-label': 'Lettura', onclick: (e: Event) => { const on = !!anteprima.hidden; anteprima.hidden = !on; testo.hidden = on; (e.currentTarget as HTMLElement).classList.toggle('attivo', on); if (on) lettura(); } }, '👁');
  const barra = h('div.appunto-barra', null,
    h('button', { title: 'Titolo', onclick: () => aCapo('# ') }, 'H'),
    h('button', { title: 'Punto', onclick: () => aCapo('- ') }, '•'),
    h('button', { title: 'Domanda :: risposta', onclick: () => inserisci('', ' :: ', '') }, '::'),
    occhio,
    tendina('▾', () => [   // 11/12: ✨ e 🎙 qui (barra a 5 tasti, regola ⭐ dei troppi pulsanti; prima solo nel pilota D5.4)
      { testo: '✨  Domande con l’AI', azione: () => { salvaOra(); aiDomande(Stato.prendi<Appunto>(ap.id) || ap, aggiungiDomande); } },
      { testo: '🎙  Lezione audio', azione: () => audioOra() },
      { testo: '⇥  Rientra (sotto-punto)', azione: () => aCapo('  ') },
      { testo: '{ }  Completamento', azione: () => inserisci('{{', '}}', 'parola') },
      { testo: '[[ ]]  Collegamento a un appunto', azione: () => inserisci('[[', ']]', 'titolo') },
      { testo: '🗺  Collega una mappa', azione: () => void conMappe().then(() => Mappe.scegli()).then(t => {   // 14/12 mappe, blocco 2: su una riga sua, in Lettura è la mappa
        if (!t) return; const v0 = testo.value, f = v0.indexOf('\n', testo.selectionEnd) < 0 ? v0.length : v0.indexOf('\n', testo.selectionEnd);
        scriviIn((v0.slice(0, f).trim() ? '\n' : '') + '[[🗺 ' + t + ']]\n', f, f); modifica(); avviso('Mappa collegata: la vedi in Lettura (👁).'); }) },
      { testo: 'B  Grassetto', azione: () => inserisci('**', '**', 'testo') },
      { testo: '🧮  Calcolo: risultato della riga', azione: () => {   // U-159: prima era solo un avviso; ora calcola la riga del cursore
        testo.focus(); const v = testo.value, f = v.indexOf('\n', testo.selectionStart) < 0 ? v.length : v.indexOf('\n', testo.selectionStart);
        const riga = v.slice(0, f).replace(/\s+$/, ''), r = Calcolo.suggerisci(riga.replace(/=$/, '') + '=', riga.length + (riga.endsWith('=') ? 0 : 1));
        if (r) { scriviIn((riga.endsWith('=') ? ' ' : ' = ') + r, riga.length, f); modifica(); const n = Calcolo.nota(riga); if (n) avviso('Nel calcolo: ' + n + '.', 6000); return; }
        avviso('Scrivi un calcolo e «=»: il risultato appare sopra il testo, Invio per inserirlo. Variabili: «m=2» poi «m*9,81=». Gradi per sin/cos/tan.', 7000); } },
    ], 'Altri strumenti di scrittura'));
  const bollaCalcolo = calcoliInTesto(testo, modifica);
  if (!navigator.webdriver || (window as unknown as { __aiutiAuto?: boolean }).__aiutiAuto) setTimeout(() => conAiuti(() => Aiuti.uno('apstrumenti'), true), 700);   // 11/12: per tutti (prima solo nel pilota)
  const audioOra = audioAppunto = () => { salvaOra(); const col = collegato(); lezioneAudio({ titolo: titolo.value.trim(), step: col.sub ? Studio.etichetta(col.sub) : '', testo: testo.value }, async (md, salvo) => { aggiungiTesto(md.trim()); const crea = () => aiDomande(Stato.prendi<Appunto>(ap.id) || ap, aggiungiDomande); 
    // 25/12: si guarda che il testo ci sia davvero (appunto eliminato nel frattempo, memoria piena), fino a 5 s: solo allora si cancella l'audio
    for (let i = 20; i--; await new Promise(r => setTimeout(r, 250))) { await Stato.scritto(); const x = Stato.prendi<Appunto>(ap.id); if (x && !x.deleted && x.testo.includes(md.trim()) && !Stato.inAttesa(ap.id)) { avviso('🎙 Trascrizione aggiunta.', 6000, crea, [{ testo: '✨ Crea domande e carte', fn: crea }]); return true; } }
    avviso('Non ho potuto aggiungere il testo a questo appunto.' + (salvo ? ' L\'audio resta salvato: aprine un altro e tocca «🎙 Lezione audio».' : ''), 0); return false; }); };
  const azioneTesta = async (s: string) => {
    if (s === 'drive') { salvaOra(); const x = Stato.prendi<Appunto>(ap.id); if (x) { x.drive && !Appunti.daSalvareSuDrive(x) ? avviso('Copia su Drive già aggiornata.') : chiediDrive(x, true); } }
    if (s === 'cornell' || s === 'copri') { salvaOra(); const x = Stato.prendi<Appunto>(ap.id); if (x) { cambiato = false; v.chiudi(); apriCornell(x, s === 'copri'); } }
    if (s === 'feyn') { salvaOra(); const x = Stato.prendi<Appunto>(ap.id); if (x) { const sz = Appunti.sezioni(x); if (!sz.length) avviso('Scrivi prima qualcosa.'); else if (sz.length === 1) spiegamelo(x, sz[0]); else chiedi('Quale sezione?', sz.map(z => ({ testo: z.titolo, valore: z.id }))).then(id => { const z = sz.find(q => q.id === id); if (z) spiegamelo(x, z); }); } }
    if (s === 'airiass') { salvaOra(); const x = Stato.prendi<Appunto>(ap.id); if (x) aiRiassunto(x); }
    if (s === 'quiz') { salvaOra(); const x = Stato.prendi<Appunto>(ap.id); if (x) { if (!x.testo.trim()) { avviso('Scrivi prima qualcosa.'); return; } cambiato = false; v.chiudi(); CreaQuiz.leggero({ titolo: x.titolo, appunto: x.id, ...Appunti.vocePiano(x.sub) }); } }   // v0.58 (Q5)
    if (s === 'carte') { salvaOra(); avviaCarte(['mz-ap-' + ap.id.replace(/^ap-/, '')], ap.titolo, { richiesta: true }); }
    if (s === 'del') { const x = Stato.prendi<Appunto>(ap.id); if (x) Appunti.elimina(x); cambiato = false; v.chiudi(); }
  };
  // 11/12: tre gruppi come l'indice di un quaderno (Studia, Collega), «Elimina» da sola in fondo; stesse azioni di prima
  const studia: [string, string][] = [['🗣 Spiegamelo (Feynman)', 'feyn'], ['📑 Vista Cornell', 'cornell'], ['🧠 Copri e ricorda', 'copri'], ['✨ Riscontro AI sul riassunto', 'airiass'], ['🃏 Ripassa le sue carte', 'carte'], ['🎯 Quiz da questo appunto', 'quiz']];
  v.barra.append(tendina('⋯', () => [...studia.map(([t, k]) => ({ testo: t, gruppo: 'Studia', azione: () => azioneTesta(k) })),
    modo === 'mano' ? { testo: (scheda?.classList.contains('dettagli') ? '✓ ' : '') + '🔗 Step e carte dell’appunto', gruppo: 'Collega', azione: () => { scheda?.classList.toggle('dettagli'); } } : null,
    { testo: '☁ Salva su Drive', gruppo: 'Collega', azione: () => azioneTesta('drive') },
    { testo: '🗑 Elimina appunto', azione: () => azioneTesta('del'), pericolo: true }], 'Azioni dell\'appunto'));
  const scambio = h('div.segmenti.appunto-modo');
  const leggiOra = () => { salvaOra(); if (!pagina) return; const dati = pagina.dati(); leggiScrittura(dati, async (t, come) => {
    // 14/12 allineamento: le mappe del foglio restano collegate nel testo, nell'ordine in cui stanno (in Lettura sono la mappa vera)
    const mappe = (dati.mp || []).slice().sort((a, b) => a.y - b.y).map(b => Stato.prendi<Rec & { titolo: string }>(b.id)).filter(x => x && !x.deleted);
    if (mappe.length) t = t.replace(/\s*$/, '') + '\n\n' + mappe.map(m => '[[🗺 ' + m!.titolo + ']]').join('\n\n');
    // G2B-01: «Sostituisci» cancellava testo battuto e flashcard (con le date di ripasso) senza chiedere, con l'avviso «Testo aggiunto»
    const prima = testo.value, mz = 'mz-ap-' + ap.id.replace(/^ap-/, '');
    const carteP = Carte.carte().filter(c => c.mazzo === mz).map(c => JSON.parse(JSON.stringify(c)) as Rec);
    if (come === 'sostituisci' && prima.trim()) {
      const n0 = carteP.length;
      const sc = await chiedi('Sostituire il testo dell’appunto?', [{ testo: 'Sostituisci', valore: 'si', pericolo: true }, { testo: 'Aggiungi in fondo', valore: 'agg' }],
        'Il testo scritto finora viene tolto' + (n0 ? ' e con lui ' + n0 + (n0 === 1 ? ' flashcard' : ' flashcard') + ' con le date di ripasso' : '') + '. Potrai annullare per qualche secondo.');
      if (!sc || !document.contains(testo)) return;   // Esc o editor chiuso nel frattempo: non si tocca niente
      if (sc === 'agg') come = 'aggiungi';
    }
    testo.value = come === 'sostituisci' ? t + '\n' : testo.value.replace(/\s*$/, '') + (testo.value.trim() ? '\n\n' : '') + t + '\n'; modifica(); salvaOra();
    const n = Appunti.estraiCarte(testo.value).length;
    if (come === 'sostituisci' && prima.trim()) avviso('✓ Testo sostituito' + (n ? ' · 🃏 ' + plurale(n, 'carta', 'carte') : ''), 10000, undefined, [{ testo: 'Annulla', fn: () => {
      testo.value = prima; modifica(); salvaOra();
      void Stato.atomico(() => { for (const c of carteP) { delete c.deleted; Stato.salva(c, true); } }).then(() => avviso('Testo e flashcard ripristinati.'));
    } }]);
    else avviso('✓ Testo aggiunto' + (n ? ' · 🃏 ' + plurale(n, 'carta', 'carte') : ''));
  }); };
  // v0.36: tutto schermo (come Note di iPad) con il pannello del testo a scomparsa
  let pieno = false, testoAperto = false;
  const pannello = h('div.mano-pannello');
  const segnaBarra = document.createComment('barra'), segnaTesto = document.createComment('testo');
  function mettiPieno(on: boolean): void {
    pieno = on; zonaMano.classList.toggle('pieno', on); document.body.classList.toggle('mano-pieno', on);
    if (!on && testoAperto) apriTesto(false);
    if (on) { zonaMano.append(pannello); history.pushState({ manoPieno: 1 }, ''); } else pannello.remove();
    pagina && pagina.aggiornaBarra();
    setTimeout(() => pagina && pagina.ridisegna(), 30);
  }
  function apriTesto(on: boolean): void {
    testoAperto = on; pannello.classList.toggle('aperto', on);
    if (on) { barra.before(segnaBarra); testo.before(segnaTesto); pannello.append(barra, bollaCalcolo, testo); setTimeout(() => testo.focus(), 50); }
    else { segnaBarra.replaceWith(barra); segnaTesto.replaceWith(testo); testo.before(bollaCalcolo); }
    pagina && pagina.aggiornaBarra(); setTimeout(() => pagina && pagina.ridisegna(), 30);
  }
  window.addEventListener('popstate', () => { if (pieno) mettiPieno(false); }, { signal: v.segnale });   // U-157 (R2): prima restava uno per ogni appunto aperto
  const fileIns = h('input', { type: 'file', accept: '.pdf,image/*,.txt,.md,text/plain,text/markdown,.docx', multiple: true, hidden: true, onchange: async () => {
    const files = Array.from(fileIns.files || []); fileIns.value = '';
    for (const f of files) await allegaFile(f);
  } }) as HTMLInputElement;
  /** 03/12 T12: il 📎 propone anche i libri della Biblioteca (poche pagine scelte), oltre ai file del dispositivo. */
  async function daBiblioteca(): Promise<void> {
    if (!libriScelta().length) { fileIns.click(); return; }
    try {
      await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
      const r = await Biblioteca.perAppunti();
      if (r === 'dev') fileIns.click(); else if (r) await allegaFile(r.f, r.da, r.max);
    } catch (e: any) { avviso('Non riesco a prendere il libro: ' + (e && e.message || e), 8000); }
  }
  async function allegaFile(f: File, da = 1, max = 20): Promise<void> {
    const nome = f.name.replace(/\.[^.]+$/, '');
    if (/\.(txt|md|docx)$/i.test(f.name) || f.type.startsWith('text/')) {   // 156: testo e Word dal lettore unico (lettore-file.js)
      await caricaChunk('lettore-file.js', () => typeof LettoreFile !== 'undefined');
      const t = await LettoreFile.testo(f).catch(e => { avviso('Non riesco a leggere «' + nome + '»: ' + e.message, 8000); return ''; }); if (!t) return;
      if (await allega('## ' + nome + '\n' + t.trim())) avviso('✓ Testo di «' + nome + '» aggiunto all\'appunto' + altrove()); else nonAggiunto(nome); return;
    }
    if (modo !== 'mano') modo = 'mano';
    await mostraModo();
    if (!pagina) return;
    try {
      avviso('📎 Preparo «' + nome + '»…', 20000);
      // C (17/12): la foto entra come pagina e, se l'OCR è sicuro (OcrPdf, confidenza ≥ 45), anche col testo letto sul dispositivo; se l'OCR non parte entra lo stesso (26/12: prima si perdeva)
      const r = /\.pdf$/i.test(f.name) || f.type === 'application/pdf' ? await pdfInImmagini(f, max, da) : await Promise.all([fotoInImmagine(f),
        caricaChunk('lettore-file.js', () => typeof LettoreFile !== 'undefined').then(() => LettoreFile.testo(f)).catch(() => '')]).then(([i, t]) => ({ pagine: [i], testo: t }));
      if (!await allega(r.testo.trim() && '## Dal file: ' + nome + '\n' + r.testo.trim(), r.pagine)) { nonAggiunto(nome); return; }
      const crea = r.testo.trim() ? () => aiDomande(Stato.prendi<Appunto>(ap.id) || ap, aggiungiDomande, { nome, testo: r.testo }) : undefined;
      const dove = altrove();
      avviso('📎 ' + r.pagine.length + (r.pagine.length === 1 ? ' pagina inserita' : ' pagine inserite') + (dove && ' in' + dove) + (r.testo.trim() ? ' · testo copiato sotto' : '') + (dove ? '.' : '. Scrivici sopra con la penna.'), 6000, crea, crea && [{ testo: '✨ Crea domande e carte', fn: crea }]);
    } catch (e: any) { avviso('Non riesco ad aprire «' + nome + '»: ' + (e && e.message || e), 8000); }
  }
  // F (09/12): gli strumenti dell'appunto stanno nel ⋯ della barra della penna (prima 5 pulsanti in più in una barra che scorreva)
  const opzMano: OpzioniMano = { allaCarta: aggiungiCarta, mappe: { da: ap.id, inserisci: t => aggiungiTesto(t) }, extra: () => [
    { testo: pieno ? '⤡ Esci dal tutto schermo' : '⤢ Tutto schermo', gruppo: 'Foglio', azione: () => { if (pieno) history.back(); else mettiPieno(true); } },
    { testo: '⌨ Leggi la mia scrittura (AI)', azione: leggiOra },   // U-090: ✨ è «Domande con l'AI»
    { testo: '📎 Inserisci PDF, slide, foto, testo o Word', azione: () => void daBiblioteca() },
    pieno ? { testo: '🎙 Lezione audio', azione: () => audioOra() } : null,   // U-090: fuori dal tutto schermo c'è già nella barra del testo
    pieno ? { testo: (testoAperto ? '✓ ' : '') + 'Aa Testo e strumenti di scrittura', gruppo: 'Foglio', attiva: testoAperto, azione: () => apriTesto(!testoAperto) } : null] };
  function mostraModo(): Promise<void> | void {
    svuota(scambio);
    scambio.append(...([['testo', '⌨️', 'Testo'], ['mano', '✍️', 'A mano']] as const).map(([k, ic, t]) => h('button' + (modo === k ? '.attivo' : ''), { type: 'button', 'aria-label': t, 'aria-pressed': String(modo === k), onclick: () => {
      modo = k; const i = imp() as any; i.modoAppunti = k; Stato.salva(i, true); mostraModo();
      // v0.41.4 tablet: passando a «A mano» la barra della penna va in cima e il foglio occupa lo schermo
      if (k === 'mano' && innerWidth >= 700) setTimeout(() => zonaMano.scrollIntoView({ block: 'start', behavior: 'smooth' }), 60); } }, ic + ' ', h('span.eti', null, t))));
    scheda?.classList.toggle('a-mano', modo === 'mano');   // F (09/12): testata compatta, il foglio sale
    testo.placeholder = modo === 'mano' ? 'Testo dell\'appunto: scrivilo qui, oppure ⋯ › ⌨ «Leggi la mia scrittura» nella barra della penna per trascrivere la pagina.' : testo.placeholder;
    zonaMano.hidden = modo !== 'mano';
    // intervento G (09/12): l'editor a penna arriva al primo uso; chi deve scriverci (📎) aspetta la promessa
    if (modo === 'mano' && !pagina) return editorMano().then(() => { if (modo === 'mano' && !pagina) apriPagina(); }, () => avviso('L’editor a penna non si è caricato: riprova con la connessione.'));
  }
  mostraModo();
  // v0.33: modelli di pagina (solo per un appunto nuovo e vuoto)
  // U-158: un solo elenco di modelli (Formula e Definizione stavano a parte in «Seleziona»); 8 modelli → riga piegata (⭐ menu), tutorial «apmodello»
  const sommModello = h('summary', null, 'Modello: Vuoto');
  const modelli = a || ap.testo ? null : h('details.appunto-modelli', null, sommModello, h('div.chips', null, MODELLI_APPUNTO.map(md => h('button.chip' + (md.id === 'vuoto' ? '.attivo' : ''), { title: md.sotto, onclick: (e: Event) => {
    modelli!.querySelectorAll('.chip').forEach(c => c.classList.toggle('attivo', c === e.currentTarget)); sommModello.textContent = 'Modello: ' + md.nome; (modelli as HTMLDetailsElement).open = false;
    if (!testo.value.trim() || MODELLI_APPUNTO.some(x => x.testo === testo.value)) testo.value = md.testo;
    if (pagina && manoVuota(pagina.dati())) { svuota(zonaMano); pagina = paginaMano(zonaMano, undefined, modifica, md.sf, opzMano); } else if (!pagina) sfondoModello = md.sf;
    avviso(md.nome + ': ' + md.sotto, 2500);
  } }, md.nome))));
  if (modelli && (!navigator.webdriver || (window as unknown as { __aiutiAuto?: boolean }).__aiutiAuto)) setTimeout(() => conAiuti(() => Aiuti.uno('apmodello'), true), 700);
  scheda = h('div.appunto' + (modo === 'mano' ? '.a-mano' : ''), null, titolo, sceltaStep, stato, modelli, scambio, zonaMano, fileIns, barra, bollaCalcolo, testo, anteprima, riass);
  v.corpo.append(scheda);
  aggiornaStato();
  if (a && modo === 'testo' && /^\s*\[\[🗺/mu.test(ap.testo)) occhio.click();   // un appunto con una mappa si apre in Lettura: la mappa si vede subito
  setTimeout(() => { if (modo === 'mano' && !alRiassunto && a) return; const el = alRiassunto ? riass : a ? testo : titolo; const att = document.activeElement; if (att && att !== document.body && (att as HTMLElement).matches('input, textarea')) return; el.focus(); if (alRiassunto) el.scrollIntoView({ block: 'center' }); }, 80);
}

// ---------- Vista «Appunti» ----------
const MINIATURE = new Map<string, string>();
/** P1-9: carte di un appunto ricordate per versione (id → [updatedAt, n]); la vista non rilegge il testo a ogni ridisegno. */
const N_CARTE = new Map<string, [number, number]>();
function carteDi(a: Appunto): number { const c = N_CARTE.get(a.id); if (c && c[0] === a.updatedAt) return c[1]; const n = Appunti.estraiCarte(a.testo).length; N_CARTE.set(a.id, [a.updatedAt, n]); return n; }
/** v0.36: miniatura della pagina a mano (cache per versione dell'appunto). */
function miniaturaMano(a: Appunto): HTMLElement {
  const k = a.id + ':' + a.updatedAt, u = MINIATURE.get(k), i = h('img', { src: u, alt: '', loading: 'lazy' }) as HTMLImageElement;
  if (!u) void disegnoMano().then(async () => {
    const m = { ...a.mano!, h: Math.min(a.mano!.h, 1300) };
    if ((m.im || []).some(x => !imgPronta(x.s))) { i.src = immagineMano(m, 360); await caricaImmaginiMano(m); }   // subito i tratti, poi foto e pagine PDF
    i.src = immagineMano(m, 360); if ((m.im || []).every(x => imgPronta(x.s))) MINIATURE.set(k, i.src);
  }).catch(e => console.warn('miniatura a mano', e));
  return i;
}
/** La pagina a mano intera nella vista Cornell: lo spazio è già quello giusto mentre arriva il disegno. */
function fotoMano(m: Mano): HTMLElement {
  const i = h('img.cornell-mano', { alt: 'Pagina a mano', style: { aspectRatio: '1000 / ' + m.h } }) as HTMLImageElement;
  disegnoMano().then(() => { i.src = immagineMano(m, 1200); }).catch(e => console.warn('pagina a mano', e)); return i;
}
/** Scorciatoie di una mappa e di un appunto (⭐ tasti multifunzione): le stesse in Appunti e in Materiali. */
const menuMappa = (m: MappaRec): (VoceLungo | null)[] => [{ t: 'Apri', ic: 'mappa', f: () => apriMappa(m.id) },
  m.nodi.filter(n => n.padre !== null && n.t.trim()).length > 1 ? { t: 'Ricostruisci a memoria', sotto: 'I sbagliati vanno nel ripasso', ic: 'matita', f: () => apriMappa(m.id, { ricostruisci: true }) } : null,   // blocco 3
  { t: 'Riporta in un appunto', sotto: 'La mappa come elenco', ic: 'appunti', f: () => void conMappe().then(() => Mappe.riporta(m)) },
  { t: 'Elimina', ic: 'cestino', pericolo: true, f: async () => {
    if (await chiedi('Eliminare la mappa «' + m.titolo + '»?', [{ testo: 'Elimina', valore: 'si', pericolo: true }], 'Negli appunti che la mostrano resta il suo titolo.') !== 'si') return;
    Stato.elimina(m.id); disegna(); avviso('Mappa eliminata.'); } }];
const menuAppunto = (a: Appunto): (VoceLungo | null)[] => [{ t: 'Apri', ic: 'documento', f: () => apriAppunto(a) }, { t: 'Copri e ricorda', ic: 'cervello', f: () => apriCornell(a, true) },
    carteDi(a) && !VecchieSchede.mazzo('mz-ap-' + a.id.replace(/^ap-/, '')) ? { t: 'Ripassa le sue carte', ic: 'carte', f: () => avviaCarte(['mz-ap-' + a.id.replace(/^ap-/, '')], a.titolo, { richiesta: true }) } : null,
  { t: 'Vista Cornell', ic: 'modello', f: () => apriCornell(a, false) }];
function vistaAppunti(): HTMLElement {
  const q = norm((UI as any).apCerca || '');
  const tutti = Appunti.tutti().filter(a => !q || normRec('ap:' + a.id, a.titolo + ' ' + a.testo).includes(q));
  const gruppi = new Map<string, Appunto[]>();
  for (const a of tutti) { const g = a.sub ? formaMateria(materiaDi(a.sub)) + ' ' + nomeMateria(materiaDi(a.sub)) : 'Senza step'; if (!gruppi.has(g)) gruppi.set(g, []); gruppi.get(g)!.push(a); }
  const griglia = (UI as any).apVista !== 'elenco';
  // 14/12 mappe, blocco 2: le mappe in una cartella in testa, con la miniatura (disegnata dal chunk, dopo); la ricerca legge anche i rettangoli
  const mappe = Stato.tutti<MappaRec>('mappa').filter(m => !q || norm(m.titolo + ' ' + m.nodi.map(n => n.t).join(' ')).includes(q)).sort((a, b) => b.updatedAt - a.updatedAt);
  const voceMappa = (m: MappaRec) => {
    const quando = fmt(new Date(m.updatedAt), { day: 'numeric', month: 'short' }), sotto = quando + ' · ' + plurale(m.nodi.length, 'concetto', 'concetti');
    const menu = () => menuMappa(m);
    return griglia
      ? lungo(h('button.nota-tessera.mp-tessera', { onclick: () => apriMappa(m.id) }, h('span.nota-anteprima.mp-mini', { 'data-mappa': m.id }), h('span.nota-titolo', null, m.titolo), h('span.nota-sotto', null, sotto)), menu, m.titolo)
      : lungo(h('button.voce-lista', { onclick: () => apriMappa(m.id) }, h('span.voce-corpo', null, h('span.voce-titolo', null, icona('mappa', 16), m.titolo), h('span.voce-sotto', null, sotto))), menu, m.titolo);
  };
  if (mappe.length && griglia) requestAnimationFrame(() => conMappe().then(() => document.querySelectorAll<HTMLElement>('.mp-mini[data-mappa]:empty').forEach(el => {
    const m = Stato.prendi<MappaRec>(el.dataset.mappa!); if (m) el.append(Mappe.miniatura(m)); }), (e: Error) => console.warn('miniature delle mappe', e)));
  const voce = (a: Appunto) => {
    const n = carteDi(a), anteprima = a.testo.replace(/\[\[(?:🗺\s*)?([^\]]+)\]\]/gu, '$1').replace(SEP_CARTA, ' → ').replace(/[#*_{}>`]|^\s*-\s/gm, ' ').replace(/\s*\n\s*/g, ' · ').replace(/\s+/g, ' ').replace(/^[\s·]+/, '').trim().slice(0, griglia ? 160 : 110);
    const quando = fmt(new Date(a.updatedAt), { day: 'numeric', month: 'short' });
    // 06/12 (⭐ tasti multifunzione): stesse scorciatoie in griglia e in elenco
    const menu = () => menuAppunto(a);
    if (griglia) return lungo(h('button.nota-tessera', { onclick: () => apriAppunto(a) },
      h('span.nota-anteprima' + (manoVuota(a.mano) ? '.testo' : ''), null, !manoVuota(a.mano) ? miniaturaMano(a) : (anteprima || 'Appunto vuoto')),
      h('span.nota-titolo', null, a.sub ? segnoMateria(a.sub) : null, a.titolo || 'Appunto'),
      h('span.nota-sotto', null, quando + (a.sub ? ' · ' + Studio.etichetta(a.sub) : '') + (n ? ' · ' + plurale(n, 'carta', 'carte') : ''))), menu, a.titolo || 'Appunto');
    return lungo(h('button.voce-lista', { onclick: () => apriAppunto(a) }, h('span.voce-corpo', null,
      h('span.voce-titolo', null, a.sub ? segnoMateria(a.sub) : null, (!manoVuota(a.mano) ? '✍️ ' : '') + (a.titolo || 'Appunto')),
      h('span.voce-sotto', { style: { whiteSpace: 'normal' } }, (a.sub ? Studio.etichetta(a.sub) + (a.micro ? ' ' + a.micro : '') + ' · ' : '') + (n ? '🃏 ' + n + ' · ' : '') + (a.drive ? (Appunti.daSalvareSuDrive(a) ? '☁︎ da aggiornare · ' : '☁︎ · ') : '') + quando + (anteprima ? ' — ' + anteprima : '')))), menu, a.titolo || 'Appunto');
  };
  const cambiaVista = h('div.segmenti.piccoli', null, [['griglia', 'Griglia'], ['elenco', 'Elenco']].map(([k, t]) => h('button' + ((k === 'griglia') === griglia ? '.attivo' : ''), { onclick: () => { (UI as any).apVista = k; disegna(); } }, t)));
  const campo = h('input.campo', { type: 'search', placeholder: 'Cerca negli appunti e nelle mappe', 'aria-label': 'Cerca negli appunti e nelle mappe', value: (UI as any).apCerca || '', oninput: (e: Event) => { (UI as any).apCerca = (e.target as HTMLInputElement).value; clearTimeout((vistaAppunti as any).t); (vistaAppunti as any).t = setTimeout(() => { disegna(); const c = document.querySelector<HTMLInputElement>('main input[type=search]'); if (c) { c.focus(); c.setSelectionRange(c.value.length, c.value.length); } }, 250); } });
  const nCarte = Carte.conta(['mz-appunti']);
  return h('div.pagina', null,
    h('section.card', null, campo,
      // 14/12 (⭐ menu a tendina): «Nuova mappa» entra, Importa e Seleziona passano nel ⋯; al massimo 5 azioni con i due «Ripassa»
      // a 360 px «Nuovo appunto» + «Nuova mappa» + ⋯ andavano su due righe (373 px su 300): etichette corte e parallele (rifinitura ⭐)
      h('div.bottoni.ap-comandi', null, h('button.btn', { 'aria-label': 'Nuovo appunto', onclick: () => apriAppunto() }, '＋ Appunto'),
        h('button.btn.neutro', { 'aria-label': 'Nuova mappa', onclick: () => apriMappa() }, '＋ Mappa'),
        tendina('⋯', () => [{ testo: '⤓ Importa', azione: () => importaAppunti() },
          { testo: '☑ Seleziona', azione: () => void caricaChunk('carte-ripasso.js', () => typeof RipassoCarte !== 'undefined').then(() => RipassoCarte.appunti()) }], 'Altro degli appunti')),
      // 15/12: a 360 px nella riga dei comandi stanno 3 elementi; i «Ripassa» (appunti in scadenza, carte) vanno in una riga loro
      h('div.bottoni.ap-ripassa', null,
        Appunti.appuntiDaRipassare().length ? h('button.btn.neutro', { onclick: () => { const l = Appunti.appuntiDaRipassare(); apriCornell(l[0], true); } }, '🧠 Ripassa appunti (' + Appunti.appuntiDaRipassare().length + ')') : null,
        nCarte.nuove + nCarte.ripasso ? h('button.btn.neutro', { onclick: () => avviaCarte(['mz-appunti'], 'Carte dagli appunti') }, '🃏 Ripassa ' + (nCarte.nuove + nCarte.ripasso)) : null),
      ),   // 14/12: il consiglio su «domanda :: risposta» è nel tutorial «apcomandi» (07-aiuti.ts)
    tutti.length || mappe.length ? [h('div.note-testa', null, h('span.tenue.piccolo', null, [tutti.length ? plurale(tutti.length, 'appunto', 'appunti') : '', mappe.length ? plurale(mappe.length, 'mappa', 'mappe') : ''].filter(Boolean).join(' · ')), cambiaVista),
      mappe.length ? griglia ? h('section.note-cartella', null, h('h2.gruppo-titolo.fuori', null, 'Mappe · ' + mappe.length), h('div.note-griglia', null, mappe.map(voceMappa)))
        : h('section.card', null, h('h2.card-titolo', null, 'Mappe · ' + mappe.length), mappe.map(voceMappa)) : null,
      // P1-9 (audit 17/12): a blocchi da 50 con «Mostra altri»; i titoli contano tutto il gruppo (Appunti.tutti è già dal più recente)
      ...aBlocchi('appunti', q + '|' + griglia, Array.from(gruppi.entries()).map(([g, l]) => ({ voci: l, sezione: (): [HTMLElement, HTMLElement] => {
        if (!griglia) { const s = h('section.card', null, h('h2.card-titolo', null, g + ' · ' + l.length)); return [s, s]; }
        const d = h('div.note-griglia'); return [h('section.note-cartella', null, h('h2.gruppo-titolo.fuori', null, g + ' · ' + l.length), d), d]; } })), voce)]
      : h('section.card', null, q ? vuoto('Prova con altre parole o togli il filtro.', 'Nessun appunto trovato') : vuoto('Scrivi il primo appunto, a testo o a mano, oppure disegna una mappa.', 'Ancora nessun appunto')));
}

/** Nel sotto-step: appunti collegati + nuovo appunto già collegato. */
function rigaAppunti(k: string): HTMLElement {
  const l = Appunti.tutti().filter(a => a.sub === k);
  const t = Studio.trovaSotto(k);
  return h('div.bottoni', null,
    l.slice(0, 3).map(a => h('button.btn.neutro', { onclick: () => apriAppunto(a) }, '📝 ' + a.titolo.slice(0, 28))),
    h('button.btn.neutro', { onclick: () => apriAppunto(undefined, { titolo: Studio.etichetta(k) + (t ? ' ' + t.sub.titolo : ''), sub: k }) }, '＋ Appunto'));
}

// ---------- Fase 2: vista Cornell + «copri e ricorda» ----------
/** Vista Cornell: spunti a sinistra, testo a destra, riassunto in fondo; con «copri» il testo è nascosto. */
function apriCornell(a: Appunto, copri = false): void {
  const v = visore((copri ? '🧠 Copri e ricorda · ' : '📑 ') + (a.titolo || 'Appunto'), () => disegna());
  const sez = copri ? Appunti.daRipassare(a) : Appunti.sezioni(a);
  if (!sez.length) { if (!manoVuota(a.mano)) v.corpo.append(fotoMano(a.mano!), h('div.tenue.piccolo', null, 'Trascrivi la pagina con «⌨ Leggi la mia scrittura» per avere spunti, carte e ripasso.')); v.corpo.append(h('div.vuoto', null, copri ? 'Niente da ripassare oggi in questo appunto. 👍' : 'Appunto vuoto.')); return; }
  let fatte = 0;
  const righe = sez.map(s => {
    const testo = h('div.cornell-testo' + (copri ? '.coperto' : ''));
    testo.innerHTML = htmlLettura(s.testo); caricaImmagini(testo); attivaLink(testo, v.chiudi, { da: a.id });
    const spunti = h('div.cornell-spunti', null, h('b', null, s.titolo), s.spunti.map(x => h('div.cornell-spunto', null, x)));
    const azioni = h('div.cornell-azioni');
    if (!copri) azioni.append(h('button.btn-testo', { onclick: () => spiegamelo(a, s) }, '🗣 Spiegamelo'));
    if (copri) {
      const voti = () => h('div.carte-voti', null, ['Non ricordavo', 'A fatica', 'Bene', 'Facile'].map((t, i) => h('button.voto.voto-' + (i + 1), { onclick: () => {
        Appunti.valutaSezione(a, s.id, i + 1); svuota(azioni); const fatto = h('span.tenue.piccolo'); azioni.append(fatto); seSalvato(fatto, '✓ registrato');
        if (++fatte === sez.length) avviso('🧠 Appunto ripassato. Le sezioni più deboli torneranno prima.');
      } }, h('b', null, t))));
      azioni.append(h('div.tenue.piccolo', null, 'Prova a ripetere a voce (o a scrivere) la sezione partendo dagli spunti, poi scopri.'),
        h('button.btn', { onclick: () => { testo.classList.remove('coperto'); svuota(azioni); azioni.append(voti()); } }, 'Scopri'));
    }
    return h('section.cornell-riga', null, spunti, h('div', null, testo, azioni));
  });
  const err = Appunti.errori(a);
  v.corpo.append(h('div.cornell', null, !manoVuota(a.mano) ? fotoMano(a.mano!) : null, righe,
    err.length ? h('div.cornell-riassunto', null, h('b', null, '⚠️ Sbagliate nei quiz di ' + Studio.etichetta(a.sub!) + ' (' + err.length + ')'),
      err.slice(0, 8).map(d => h('details.dom-voce', null, h('summary', null, d.q), h('div', null, h('b', null, 'Risposta: '), d.giusta), d.spieg ? h('div.tenue.piccolo', null, d.spieg) : null,
        h('button.btn-testo', { onclick: (e: Event) => { Appunti.aggiungiRiga(a, '- ' + d.q.replace(SEP_CARTA, ' ') + ' :: ' + d.giusta); seSalvato(e.target as HTMLElement, '✓ aggiunta come flashcard'); } }, '➕ Aggiungi all\'appunto come flashcard'))),
      h('div.tenue.piccolo', null, 'Se una manca dall\'appunto, aggiungila come riga «domanda :: risposta».')) : null,
    (() => { const c = Appunti.citatoDa(a); return c.length ? h('div.cornell-riassunto', null, h('b', null, '🔗 Citato in'), c.map(x => h('button.btn-testo', { onclick: () => { v.chiudi(); apriCornell(x); } }, x.titolo))) : null; })(),
    h('div.cornell-riassunto', null, h('b', null, 'Riassunto'), a.riassunto ? h('div', null, a.riassunto)
      : h('button.btn-testo', { onclick: () => { v.chiudi(); apriAppunto(a, {}, true); } }, '✍️ Scrivilo in 2-3 frasi con parole tue: fissa più di una rilettura'))));
}

// ---------- AI (Groq) sugli appunti ----------
/** Propone domande-flashcard dal testo dell'appunto; scegli quali tenere: diventano righe «::». */
/** fuoco (v0.37): testo di un PDF/slide appena inserito → carte su QUEL testo, non sull'inizio dell'appunto. */
async function aiDomande(a: Appunto, dopo: (righe: string[]) => void, fuoco?: { nome: string; testo: string }): Promise<void> {
  if (!a.testo.trim() && !fuoco) { avviso('Scrivi prima qualcosa.'); return; }
  // v0.44 locale: prima le carte che si ricavano con regole (definizioni, «Termine: …», formule); l'AI solo se ne servono altre.
  // Dal 12/12 le regole sono quelle del cantiere (chunk quiz-cantiere.js, italiano e inglese); senza il chunk si passa all'AI.
  const locali = await caricaChunk('quiz-cantiere.js', () => typeof CantiereQuiz !== 'undefined').then(() => CantiereQuiz.carte(fuoco ? fuoco.testo : a.testo), () => []);
  if (locali.length >= 4 && !(aiDomande as any)._forza) { mostraProposte(locali, dopo, () => { (aiDomande as any)._forza = true; aiDomande(a, dopo, fuoco).finally(() => { (aiDomande as any)._forza = false; }); }); return; }
  avviso('✨ Preparo le domande…', 15000);
  let d: any;
  try {
    d = await Spiega.chat([{ role: 'system', content: tutorDi(a) + 'Crei flashcard di ripasso SOLO dal testo dello studente, in italiano. Regole: un\'idea per carta; domanda breve e precisa; risposta di poche parole o una formula; niente domande sì/no; non inventare fatti che non sono nel testo. Rispondi in JSON: {"domande":[{"q":"...","r":"..."}]}' },
      fuoco
        ? { role: 'user', content: 'Titolo: ' + a.titolo + '\n\nTesto delle slide/PDF «' + fuoco.nome + '»:\n' + fuoco.testo.slice(0, 12000) + '\n\nCrea da ' + (fuoco.testo.length > 4000 ? '8 a 12' : '4 a 8') + ' flashcard sui concetti, definizioni e formule più importanti di QUESTO testo; ignora intestazioni ripetute, numeri di pagina e diciture legali.' }
        : { role: 'user', content: 'Titolo: ' + a.titolo + '\n\nAppunto:\n' + a.testo.slice(0, 9000) + '\n\nCrea da 4 a 8 flashcard sui concetti più importanti che NON hanno già una riga «domanda :: risposta».' }], 0.3);
  } catch (e: any) { avviso(String(e.message || e), 8000); return; }
  const lista: { q: string; r: string }[] = locali.concat((d && d.domande || []).filter((x: any) => x && x.q && x.r)).slice(0, 14);
  if (!lista.length) { avviso('Nessuna domanda da questo testo: aggiungi definizioni o concetti e riprova.'); return; }   // 13/12, allineamento di FINALE.md
  mostraProposte(lista, dopo);
}
function mostraProposte(proposte: { q: string; r: string }[], dopo: (righe: string[]) => void, altreAI?: () => void): void {
  const { carte, nota } = carteIntere(proposte.map(x => ({ f: x.q, r: x.r }))), lista = carte.map(c => ({ q: c.f, r: c.r }));
  const scelte = lista.map(() => true);
  foglio({ titolo: '✨ Domande proposte', etichettaSalva: 'Aggiungi le scelte', corpo: h('div.modulo', null,
    h('div.tenue.piccolo', null, (altreAI ? 'Ricavate dal testo senza AI. ' : '') + 'Tieni solo quelle utili: diventano righe «domanda :: risposta» in fondo all\'appunto, quindi flashcard. Puoi correggerle dopo.' + nota),
    altreAI ? h('button.btn.neutro', { type: 'button', onclick: () => { document.querySelector('.foglio-sfondo')?.remove(); altreAI(); } }, '✨ Altre con l\'AI') : null,
    lista.map((x, i) => h('label.gen-arg', null, h('input', { type: 'checkbox', checked: true, onchange: (e: Event) => { scelte[i] = (e.target as HTMLInputElement).checked; } }),
      h('span.voce-corpo', null, h('span.voce-titolo', { style: { whiteSpace: 'normal' } }, x.q), h('span.voce-sotto', { style: { whiteSpace: 'normal' } }, x.r))))),
    salva: () => { const r = lista.filter((_x, i) => scelte[i]).map(x => '- ' + x.q.replace(SEP_CARTA, ' ') + ' :: ' + x.r.replace(/\n/g, ' ')); if (r.length) dopo(r); } });
}
/** Riscontro sul riassunto: cosa manca o è impreciso rispetto all'appunto (non lo riscrive). */
async function aiRiassunto(a: Appunto): Promise<void> {
  if (!(a.riassunto || '').trim()) { avviso('Scrivi prima il riassunto: l\'AI ti dice cosa manca, non lo scrive al posto tuo.'); return; }
  avviso('✨ Leggo il riassunto…', 15000);
  try {
    // v0.44 locale: concetti dell'appunto assenti nel riassunto trovati con regole; all'AI solo le frasi pertinenti
    const mancaLoc = Locale.concettiMancanti(a.testo, a.riassunto || '');
    const testoAI = a.testo.length > 4000 ? Locale.frasiChiave(a.testo, (a.riassunto || '').split(/\s+/).concat(mancaLoc), 4000) || a.testo.slice(0, 4000) : a.testo;
    const d = await Spiega.chat([{ role: 'system', content: tutorDi(a) + 'Confronti il riassunto dello studente con il suo appunto. NON riscrivere il riassunto. '
      + 'Per ogni errore: ' + carattereWind('errore') + '. Se è giusto, stesso tono. Rispondi in italiano, con il tu, in JSON: {"ok":"cosa va bene (1 frase)","manca":["concetto chiave mancante", ...],"errori":["affermazione imprecisa e correzione", ...]}' },
      { role: 'user', content: 'Appunto (parti pertinenti):\n' + testoAI + (mancaLoc.length ? '\n\nConcetti che sembrano mancare (verificali): ' + mancaLoc.join(', ') : '') + '\n\nRiassunto dello studente:\n' + a.riassunto }], 0.2);
    foglio({ titolo: '✨ Riscontro sul riassunto', corpo: h('div.modulo', null, d.ok ? h('div', null, '✅ ' + d.ok) : null,
      (d.manca || []).length ? h('div', null, h('b', null, 'Manca:'), (d.manca as string[]).map(x => h('div', null, '• ' + x))) : h('div', null, 'Non manca nulla di importante. 👍'),
      (d.errori || []).length ? h('div', null, h('b', null, 'Da correggere:'), (d.errori as string[]).map(x => h('div', null, '• ' + x))) : null) });
  } catch (e: any) { avviso(String(e.message || e), 8000); }
}

async function importaAppunti(): Promise<void> {
  const s = await chiedi('Importa appunti da Drive', [{ testo: '📄 File .md / .txt', valore: 'file' }, { testo: '📁 Cartella (anche sottocartelle)', valore: 'cart' }],
    'Ogni file diventa un appunto (titolo = prima riga «# …» o nome del file). Reimportare aggiorna lo stesso appunto. Un numero di step nel nome o nella cartella lo collega.');
  if (!s || serveGoogle()) return;
  const sc = await scegliFileDrive(s === 'cart' ? { titolo: 'Cartelle di appunti', mime: 'application/vnd.google-apps.folder', multi: true } : { titolo: 'File di appunti', multi: true });
  if (!sc.length) return;
  avviso('Importo…', 5000);
  try { const k = [0], n = await Appunti.importaDrive(sc, '', k);
    avviso(n ? plurale(n, 'appunto importato o aggiornato', 'appunti importati o aggiornati') + (k[0] ? '; ' + plurale(k[0], 'appunto modificato nell’app è stato salvato a parte', 'appunti modificati nell’app sono stati salvati a parte') + ' («modifiche nell’app»)' : '') + '.' : 'Già aggiornati.', k[0] ? 10000 : 4000); } catch (e) { Drive.avvisa(e, undefined, 'Import non riuscito. '); }
  disegna();
}

// ---------- v0.32: collegamenti [[…]] ----------
function conLink(html: string): string { return html.replace(/\[\[([^\]]+)\]\]/g, (_t, x) => '<a href="#" class="ap-link" data-ap="' + esc(x) + '">' + esc(x) + '</a>'); }
function attivaLink(el: HTMLElement, prima?: () => void, mappe?: Parameters<typeof Mappe.incorpora>[1]): void {
  const blocchi = el.querySelectorAll<HTMLElement>('figure.mp-blocco');
  if (blocchi.length) conMappe().then(() => blocchi.forEach(f => { if (f.isConnected) Mappe.incorpora(f, mappe); }), (e: Error) => console.warn('mappe nella Lettura', e));
  el.querySelectorAll<HTMLElement>('a.ap-link').forEach(l => l.addEventListener('click', e => {
    e.preventDefault();
    const tm = /^🗺\s*(.+)$/u.exec(l.dataset.ap || '');
    if (tm) { conMappe().then(() => { const x = Stato.tutti<MappaRec>('mappa').find(z => norm(z.titolo) === norm(tm[1])); apriMappa(x?.id, x ? mappe : { ...mappe, titolo: tm[1] }); }); return; }
    const x = Appunti.trova(l.dataset.ap || '');
    if (!x) { const crea = () => apriAppunto(undefined, { titolo: l.dataset.ap || '' }); avviso('Nessun appunto «' + l.dataset.ap + '»: crealo con questo titolo.', 5000, crea, [{ testo: 'Crea', fn: crea }]); return; }
    if (prima) prima(); apriCornell(x);
  }));
}

// ---------- v0.32: «Spiegamelo» (metodo Feynman) ----------
/** Spieghi la sezione con parole tue (scritte o dettate); l'AI confronta con l'appunto e dà un voto, che entra nel ripasso. */
function spiegamelo(a: Appunto, s: { id: string; titolo: string; spunti: string[]; testo: string }): void {
  const campo = h('textarea.appunto-testo', { style: { minHeight: '30vh' }, placeholder: 'Spiega «' + s.titolo + '» come a un amico che non ne sa nulla, senza guardare l\'appunto. Puoi dettare con il microfono della tastiera.' }) as HTMLTextAreaElement;
  const fs = foglio({ titolo: '🗣 Spiegami: ' + s.titolo, etichettaSalva: '✨ Valuta', corpo: h('div.modulo', null,
    s.spunti.length ? h('div.tenue.piccolo', null, 'Spunti: ' + s.spunti.slice(0, 4).join(' · ')) : null, campo),
    salva: () => { if (campo.value.trim().length < 30) { avviso('Scrivi almeno un paio di frasi.'); return false; } valuta(); }
  });
  async function valuta(): Promise<void> {
      const t = campo.value.trim(); if (t.length < 30) { avviso('Scrivi almeno un paio di frasi.'); return; }
      avviso('✨ Confronto con il tuo appunto…', 15000);
      try {
        const d = await Spiega.chat([{ role: 'system', content: tutorDi(a) + 'Confronti la spiegazione dello studente (metodo Feynman) con il suo appunto. '
          + 'Il voto dipende solo dal contenuto. Se qualcosa è sbagliato: ' + carattereWind('errore') + '. Se è giusto, stesso tono. Sii preciso, con il tu, in italiano. NON riscrivere la spiegazione. Rispondi in JSON: {"voto":1-4 (1 = gravi lacune o errori, 2 = parziale, 3 = buona, 4 = completa e corretta),"ok":"cosa hai spiegato bene (1 frase)","manca":["concetto dell\'appunto non spiegato", ...],"errori":["affermazione sbagliata → correzione", ...],"domanda":"una domanda per verificare il punto più debole"}' },
          { role: 'user', content: 'Sezione dell\'appunto «' + s.titolo + '»:\n' + s.testo.slice(0, 6000) + '\n\nSpiegazione dello studente:\n' + t }], 0.2);
        const voto = Math.max(1, Math.min(4, Math.round(+d.voto || 2)));
        Appunti.valutaSezione(a, s.id, voto);
        const nomi = ['', 'Da riprendere', 'Parziale', 'Buona', 'Completa'];
        foglio({ titolo: '🗣 ' + nomi[voto] + ' (' + voto + '/4)', corpo: h('div.modulo', null,
          d.ok ? h('div', null, '✅ ' + d.ok) : null,
          (d.manca || []).length ? h('div', null, h('b', null, 'Ti è sfuggito:'), (d.manca as string[]).map(x => h('div', null, '• ' + x))) : null,
          (d.errori || []).length ? h('div', null, h('b', null, 'Da correggere:'), (d.errori as string[]).map(x => h('div', null, '• ' + x))) : null,
          d.domanda ? h('div.cornell-riassunto', null, h('b', null, 'Prova a rispondere:'), h('div', null, d.domanda)) : null,
          h('div.tenue.piccolo', null, voto <= 2 ? 'Questa sezione tornerà nei ripassi già domani.' : 'Registrato nel ripasso della sezione.')) });
      } catch (e: any) { avviso(String(e.message || e), 8000); }
  }
  setTimeout(() => campo.focus(), 80);
  void fs;
}

/** v0.32: sotto una domanda sbagliata, la sezione del tuo appunto che ne parla + «aggiungi come flashcard». */
function rigaAppuntoErrore(d: Domanda): HTMLElement | null {
  const t = d.schedaId.startsWith('sim:') ? null : trovaScheda(d.schedaId); if (!t) return null;
  const aps = Appunti.tutti().filter(a => a.sub === t.k); if (!aps.length) return h('div.bottoni', null, h('button.btn-testo', { onclick: () => apriAppunto(undefined, { titolo: Studio.etichetta(t.k) + ' ', sub: t.k, testo: '## Dagli errori dei quiz\n- ' + d.q + ' :: ' + d.giusta + '\n' }) }, '📝 Crea un appunto da questo errore'));
  let best: { a: Appunto; s: { id: string; titolo: string; testo: string } } | null = null;
  for (const a of aps) { const s = Appunti.sezionePer(a, d.q + ' ' + d.giusta); if (s) { best = { a, s }; break; } }
  const a0 = best ? best.a : aps[0];
  return h('div.dom-appunto', null,
    best ? h('details', null, h('summary', null, '📝 Nel tuo appunto: ' + best.a.titolo + ' › ' + best.s.titolo), (() => { const el = h('div.tenue.piccolo'); el.innerHTML = htmlCarta(best!.s.testo.replace(SEP_CARTA, ' → '), 'mostra'); return el; })())
      : h('div.tenue.piccolo', null, '📝 Il tuo appunto «' + a0.titolo + '» non sembra parlarne.'),
    h('button.btn-testo', { onclick: (e: Event) => { Appunti.aggiungiRiga(a0, '- ' + d.q.replace(SEP_CARTA, ' ') + ' :: ' + d.giusta); seSalvato(e.target as HTMLElement, '✓ aggiunta a «' + a0.titolo + '»'); } }, '➕ Aggiungi all\'appunto come flashcard'));
}

// ---------- v0.33: modelli di pagina ----------
const MODELLI_APPUNTO: { id: string; nome: string; sotto: string; testo: string; sf: Mano['sf'] }[] = [
  { id: 'vuoto', nome: 'Vuoto', sotto: 'Pagina libera', testo: '', sf: 'quadretti' },
  { id: 'lezione', nome: 'Appunti di lezione', sotto: 'Concetti → domande → collegamenti', testo: '# Concetti chiave\n- \n\n# Domande\n- domanda :: risposta\n\n# Collegamenti\n- vedi [[ ]]\n', sf: 'righe' },
  { id: 'cornell', nome: 'Cornell', sotto: 'Spunti · appunti · riassunto', testo: '# Argomento\n- \n- domanda-spunto? :: risposta\n\n# Argomento 2\n- \n', sf: 'cornell' },
  { id: 'esercizio', nome: 'Esercizio', sotto: 'Dati · formule · svolgimento · errore', testo: '# Testo e dati\n- \n\n# Formule che servono\n- {{formula}}\n\n# Svolgimento\n1. \n\n# Risultato ed errore fatto\n- Risultato: \n- Errore che ho fatto :: cosa ricordare la prossima volta\n', sf: 'esercizio' },
  { id: 'reazione', nome: 'Reazione', sotto: 'Reagenti · condizioni · meccanismo · prodotti', testo: '# Reazione\n- Reagenti: \n- Condizioni / catalizzatore: \n- Prodotti: \n\n# Meccanismo\n1. \n\n# Da ricordare\n- Prodotto di questa reazione :: \n- Il catalizzatore è {{…}}\n', sf: 'quadretti' },
  { id: 'formula', nome: 'Formula', sotto: 'Formula · simboli · unità · esempio', testo: '# Formula\n- {{formula}}\n\n# Simboli\n- simbolo :: significato\n\n# Unità\n- \n\n# Esempio\n- \n', sf: 'quadretti' },
  { id: 'definizione', nome: 'Definizione', sotto: 'Termine · esempio · differenze', testo: '# Termine\n- Definizione di termine :: \n\n# Esempio\n- \n\n# Differenze\n- Differenza con concetto simile :: \n', sf: 'righe' },
  { id: 'confronto', nome: 'Confronto', sotto: 'A vs B: somiglianze e differenze', testo: '# A\n- \n\n# B\n- \n\n# Differenze chiave\n- Differenza tra A e B :: \n', sf: 'righe' },
];
