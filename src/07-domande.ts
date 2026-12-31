// 07-domande.ts — Errori ricorrenti, domanda per domanda (v0.16).
//
// L'osservatore dei quiz (07-cattura) legge dalla schermata finale la sezione «Da rivedere»: per ogni
// domanda sbagliata testo, risposta corretta e spiegazione. Qui diventano record 'domanda'
// (id 'dom-<hash scheda+testo>') con quante volte è stata sbagliata e com'è andata l'ultima volta.
// - quiz intero: le domande già note di quella scheda che NON sono tra le sbagliate contano come giuste;
// - «rifai solo gli errori»: aggiorna solo quelle ancora aperte;
// - le prove a freddo non contano (lì sbagliare è normale).
// In Studio → Errori: elenco con «mostra risposta» (prima prova a ricordare) e «la sapevo / non la sapevo».

interface Domanda extends Rec {
  type: 'domanda';
  schedaId: string; titolo: string;      // scheda (o 'sim:<file>') e suo titolo leggibile
  q: string; giusta: string; spieg?: string;
  volte: number;                         // volte sbagliata
  giuste: number;                        // volte giusta dopo il primo errore
  ultima: string;                        // giorno dell'ultimo esito
  esito: 'sbagliata' | 'giusta';
}

const Domande = (() => {
  const hash = impronta;   // U-134: stessa funzione (djb2 in base 36) di 01-util, id invariati
  const norm = (q: string) => q.replace(/\s+/g, ' ').trim().toLowerCase();
  const tutte = () => Stato.tutti<Domanda>('domanda');

  /** Registra l'esito di un quiz; restituisce la funzione per annullare. */
  function registra(schedaId: string, titolo: string, d: RisultatoQuiz): () => boolean {
    const oggiK = ymd(new Date()), sb = d.sbagliate || [];
    const mie = tutte().filter(x => x.schedaId === schedaId);
    const prima = mie.map(x => JSON.parse(JSON.stringify(x)) as Domanda), nuove: string[] = [];
    const svolte = d.domandeSvolte && new Set(d.domandeSvolte.map(norm));
    const assistite = new Set((d.dettagli || []).filter(e => e.consultataFonte).map(e => norm(e.q)));
    const sbagliateId = new Set<string>();
    for (const [q, giusta, spieg] of sb) {
      if (!q) continue;
      const id = 'dom-' + hash(schedaId + '|' + norm(q)); sbagliateId.add(id);
      const r = Stato.prendi<Domanda>(id);
      if (r && !r.deleted) Stato.salva(Object.assign(r, { volte: r.volte + 1, ultima: oggiK, esito: 'sbagliata', giusta: giusta || r.giusta, spieg: spieg || r.spieg }), true);
      else { nuove.push(id); Stato.salva({ id, type: 'domanda', updatedAt: 0, schedaId, titolo, q, giusta, spieg: spieg || undefined, volte: 1, giuste: 0, ultima: oggiK, esito: 'sbagliata' } as Domanda, true); }
    }
    // Le domande note che stavolta non sono tra le sbagliate: giuste (nel ripasso errori, solo quelle aperte)
    // (solo se il quiz ha mostrato «Da rivedere», è tutto giusto o dice quali domande ha svolto: un formato diverso non deve «risolvere» nulla)
    if (sb.length || d.pct === 100 || svolte) for (const r of mie) {
      if (assistite.has(norm(r.q)) || (svolte && !svolte.has(norm(r.q))) || sbagliateId.has(r.id) || (d.errori && r.esito !== 'sbagliata')) continue;
      Stato.salva(Object.assign(r, { giuste: r.giuste + 1, ultima: oggiK, esito: 'giusta' }), true);
    }
    // blocco 5: niente più carte da TUTTI gli errori aperti; le propone il foglio «Fine quiz» secondo `carteAuto`
    Stato.notifica();
    const dopo = [...prima.map(r => r.id), ...nuove].map(id => [id, copiaDi(Stato.prendi<Domanda>(id))] as const);
    return () => dopo.map(([id, d]) => disfaRec(id, prima.find(r => r.id === id), d)).every(Boolean);
  }

  /** Aperte = ultimo esito sbagliato; ricorrenti = sbagliate almeno 2 volte e ancora aperte. */
  const aperte = () => tutte().filter(x => x.esito === 'sbagliata' && !ImportaDrive.tolto(x.schedaId));
  const ricorrenti = () => aperte().filter(x => x.volte >= 2);
  /** Torna l'annullo: rimette com'erano l'errore e la sua flashcard. */
  /** Torna l'annullo: rimette errore e flashcard com'erano, ma solo se sono ancora come li ha lasciati questa risposta (se no false: un altro dispositivo li ha cambiati). */
  function segna(id: string, sapevo: boolean): () => boolean {
    const r = Stato.prendi<Domanda>(id); if (!r) return () => false;
    // 23/12: la flashcard nata da questo errore è lo stesso ricordo: un ripasso anche per lei, uno solo se oggi l'ha già avuto
    const oggi = ymd(new Date()), idM = Carte.mazzoErrori(r.schedaId), c = Carte.carte().find(x => x.mazzo === idM && (x.f.trim() + '\n').startsWith(r.q.trim() + '\n'));   // il fronte è la domanda, da sola o con le opzioni a capo
    const v = c && { c, rev: false }, m = v && Carte.mem(v), vota = v && m?.ultimo !== oggi, prima = JSON.stringify([r, m]);
    if (vota) Carte.valuta(v, sapevo ? 3 : 1);
    Stato.salva(Object.assign(r, sapevo ? { giuste: r.giuste + 1, esito: 'giusta' } : { volte: r.volte + 1, esito: 'sbagliata' }, { ultima: oggi }));
    const ora = () => JSON.stringify([Stato.prendi(id), vota && Carte.mem(v)], (k, x) => k === 'updatedAt' ? undefined : x), dopo = ora();
    return () => { if (ora() !== dopo) return false; const [r0, m0] = JSON.parse(prima); if (vota) { if (m0) Stato.salva(m0, true); else Stato.elimina(Carte.mem(v)!.id); } Stato.salva(r0); return true; };
  }
  return { registra, aperte, ricorrenti, tutte, segna };
})();

function gruppoDomanda(x: Domanda): string { return x.schedaId.startsWith('sim:') ? 'Simulazioni' : nomeMateria(trovaScheda(x.schedaId)?.m || Stato.prendi<QCreato>(x.schedaId)?.materia || materiaDi(x.schedaId)); }

/** Una domanda sbagliata: prima prova a ricordare, poi la risposta e «la sapevo / non la sapevo». Unica scheda, anche per Cerca (U-030 I2). */
function vocErrore(x: Domanda, o?: { materia: string; pagina: string; per: string; segna: (sapevo: boolean) => (() => boolean) | string }): HTMLElement {
  // una risposta sola (23/12): due tocchi diversi lasciavano l'errore riaperto e la flashcard promossa. Per sbaglio: «Annulla» accanto alla risposta;
  // in Studio › Errori la voce esce subito dall'elenco, quindi lì sta nell'avviso
  const segna = (si: boolean) => { const via = o ? o.segna(si) : Domande.segna(x.id, si), tasti = risp.lastElementChild!, t = typeof via === 'string' ? via : si ? 'Segnata: la sapevi, esce dagli errori aperti.' : 'Segnata: la rivedrai.';
    const annulla = () => { if ((via as () => boolean)()) detto.replaceWith(tasti); else { detto.lastElementChild!.remove(); avviso('Cambiata su un altro dispositivo: non annullo.'); } };
    const detto = h('p.tenue.piccolo', { role: 'status' }, t + ' ', typeof via === 'string' ? null : h('button.btn-testo', { onclick: annulla }, 'Annulla')), foglio = risp.closest('dialog'); tasti.replaceWith(detto);
    if (!foglio) avviso(t, 6000, undefined, typeof via === 'string' ? undefined : [{ testo: 'Annulla', fn: annulla }]); };
  const risp = h('div.dom-risposta', { hidden: true },
    h('div', null, h('b', null, 'Risposta: '), x.giusta || '—'),
    x.spieg ? h('div.tenue.piccolo', null, x.spieg) : null,
    rigaAppuntoErrore(x),
    x.esito === 'sbagliata' ? h('div.bottoni', null,
      h('button.btn', { onclick: () => segna(true) }, '✓ La sapevo'),
      h('button.btn.neutro', { onclick: () => segna(false) }, '✗ Non la sapevo')) : null);
  return h('div.dom-voce', null,
    h('div.tenue.piccolo', null, (o ? [o.materia, x.titolo, o.pagina].filter(Boolean).join(' · ') : gruppoDomanda(x) + ' · ' + x.titolo) + ' · sbagliata ' + x.volte + (x.volte === 1 ? ' volta' : ' volte') + (x.giuste ? ' · giusta ' + x.giuste : '')),
    h('div.dom-q', null, x.q), o ? h('div', null, h('b', null, 'In comune: '), o.per) : null,
    h('button.btn-testo', { onclick: (e: Event) => { risp.hidden = !risp.hidden; (e.target as HTMLElement).textContent = risp.hidden ? 'Prima prova a rispondere, poi mostra la risposta' : 'Nascondi'; } }, 'Prima prova a rispondere, poi mostra la risposta'),
    risp);
}

/** Sezione in Studio → Errori. */
function sezioneDomande(): HTMLElement {
  const filtro = (UI as any).domFiltro || 'ricorrenti';
  const elenco = (filtro === 'ricorrenti' ? Domande.ricorrenti() : filtro === 'aperte' ? Domande.aperte() : Domande.tutte().filter(x => x.esito === 'giusta'))
    .sort((a, b) => b.volte - a.volte || (a.ultima < b.ultima ? 1 : -1));
  const nR = Domande.ricorrenti().length, nA = Domande.aperte().length, nG = Domande.tutte().length - nA;
  // v0.57 (BP6 · INP): primo disegno con 20 domande (prima 60 → ~730 nodi nel solo Registro errori); le altre su richiesta.
  // K-10 (09/12): «Mostra altre» a pagine da 40 fino in fondo. Allineamento P1-9 (19/12): con aBlocchi, sul posto senza ridisegno;
  // cambiando filtro si riparte da 20 (firma = filtro)
  const blocchi = aBlocchi('errori', filtro, [{ voci: elenco, sezione: () => { const d = h('div.dom-elenco'); return [d, d]; } }], vocErrore, { primo: 20, passo: 40, femm: true });
  return h('section.card', null, h('h2.card-titolo', null, 'Domande sbagliate'),
    h('div.tenue.piccolo', null, 'Raccolte dai quiz dell\'app. Ricorrenti = sbagliate almeno 2 volte: ripassale prima delle simulazioni.'),
    h('div.segmenti', null,
      h('button' + (filtro === 'ricorrenti' ? '.attivo' : ''), { onclick: () => { (UI as any).domFiltro = 'ricorrenti'; disegna(); } }, 'Ricorrenti ' + nR),
      h('button' + (filtro === 'aperte' ? '.attivo' : ''), { onclick: () => { (UI as any).domFiltro = 'aperte'; disegna(); } }, 'Aperte ' + nA),
      h('button' + (filtro === 'risolte' ? '.attivo' : ''), { onclick: () => { (UI as any).domFiltro = 'risolte'; disegna(); } }, 'Risolte ' + nG)),
    nA ? h('button.btn.neutro', { onclick: () => { const n = Carte.daErrori(Domande.aperte(), true).length; if (n) avviso(n + ' errori trasformati in flashcard.'); avviaCarte(['mz-errori'], 'Errori dei quiz', { richiesta: true }); } }, icona('carte', 16), 'Ripassa gli errori come flashcard') : null,
    // chiamato anche a lista vuota: così la firma nuova (filtro) azzera i blocchi aperti
    elenco.length ? blocchi : h('div.vuoto', null, filtro === 'ricorrenti' ? 'Nessuna domanda sbagliata due volte.' : 'Niente qui per ora.'));
}
