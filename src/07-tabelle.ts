// ============================================================
// 07-tabelle.ts — Tabelle personalizzate (dentro Studio → Tabelle).
// Una tabella = un record type 'tabella' con colonne e righe.
// Tipi di colonna: testo, numero, data, spunta, selezione, link (Drive o web).
// Le righe con una colonna "data" compaiono nel giorno corrispondente (Oggi e calendario).
// CSV: importa/esporta. Google Sheet: collega (apri) e importa come righe.
// ============================================================

type TipoCol = 'testo' | 'numero' | 'data' | 'spunta' | 'selezione' | 'link' | 'materia';   // D13: materia = codice delle materie dell'app
interface Colonna { id: string; nome: string; tipo: TipoCol; opzioni?: string[]; }
interface Riga { id: string; c: Record<string, any>; }
interface Tabella extends Rec { type: 'tabella'; nome: string; colonne: Colonna[]; righe: Riga[]; sheet?: { id: string; nome: string; url: string }; }

function tabelle(): Tabella[] { return Stato.tutti<Tabella>('tabella').sort((a, b) => a.nome.localeCompare(b.nome)); }

/** Righe di tutte le tabelle che hanno una colonna data uguale al giorno. */
function righeDelGiorno(g: Date): { t: Tabella; r: Riga; col: Colonna }[] {
  const k = ymd(g), out: { t: Tabella; r: Riga; col: Colonna }[] = [];
  for (const t of tabelle()) for (const col of t.colonne.filter(c => c.tipo === 'data')) for (const r of t.righe) if (r.c[col.id] === k) out.push({ t, r, col });
  return out;
}
const titoloRiga = (x: { t: Tabella; r: Riga }) => { const p = x.t.colonne.find(c => c.tipo === 'testo'); return p ? String(x.r.c[p.id] || '(riga)') : '(riga)'; };
function rigaTabellaGiorno(x: { t: Tabella; r: Riga; col: Colonna }): HTMLElement {
  const prima = x.t.colonne.find(c => c.tipo === 'testo');
  return h('button.voce-lista', { onclick: () => { UI.tabella = x.t.id; vaiStudio('tabelle'); } },
    h('span.barra', { style: { background: 'var(--tenue)' } }),
    h('span.voce-corpo', null, h('span.voce-titolo', null, prima ? String(x.r.c[prima.id] || '(riga)') : '(riga)'), h('span.voce-sotto', null, x.t.nome + ' · ' + x.col.nome)));
}

/** D13 (K-07): la stessa riga come chip nella fascia «giorno» di Settimana e Giorno. */
const chipTabella = (x: { t: Tabella; r: Riga; col: Colonna }) => h('button.mese-chip.tabella', { style: { '--c': 'var(--tenue)' }, title: x.t.nome + ' · ' + x.col.nome, onclick: () => { UI.tabella = x.t.id; vaiStudio('tabelle'); } }, '▦ ' + titoloRiga(x));

/** 09/12 (peso di app.js): l'editor delle tabelle (CSV, Google Sheet, colonne, celle) sta nel chunk tabelle.js, caricato
 *  all'apertura di Studio › Tabelle. La prima volta un segnaposto e, caricato il chunk, un ridisegno. Qui restano i dati del giorno. */
let tabInArrivo = false;   // 14/12: dopo lo scheletro la vista arriva in dissolvenza, una volta
function vistaTabelle(): HTMLElement {
  if (typeof vistaTabelleUI !== 'undefined') { const v = vistaTabelleUI(); if (tabInArrivo) { tabInArrivo = false; arrivato(v); } return v; }
  tabInArrivo = true;
  caricaChunk('tabelle.js', () => typeof vistaTabelleUI !== 'undefined').then(() => disegna(), e => console.warn('tabelle.js', e));
  return scheletro('Carico le tabelle');
}
