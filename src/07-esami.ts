// 07-esami.ts — voto d'esame (22/12/2026, ok dell'utente; docs/scouting/2026-12-22-voto-esame.md). Qui ciò che serve a Oggi, Progressi e
// menu: gli esami di tutte le fonti, l'esito salvato e quando chiederlo. Questionario e fotografia delle previsioni: chunk esito.js.
/** Un argomento nella fotografia: id, titolo, ricordo previsto (0–1, null senza dati), elementi, risposte giuste e totali ai quiz, capitolo. */
type ArgEsame = [string, string, number | null, number, number, number, string?];
/** Cosa prevedeva l'app prima dell'esame. Una per dispositivo (l'id lo contiene): nessuna sovrascrive l'altra. Mai aggiornata dopo l'inizio. */
interface FotoEsame extends Rec { type: 'fotoesame'; chiave: string; chiavi?: string[]; data: string; nome: string; materie: string[]; presa: number; /** inizio dell'esame conosciuto allo scatto */ inizio: number; tardiva?: true; arg: ArgEsame[]; }
type ComeAndato = 'bene' | 'cosi' | 'male' | '';   // '' = uscito, ma l'utente non ha detto com'è andato
/** Le risposte: le scrive solo l'utente. Il voto resta nella sua scala, mai convertito; di solito arriva dopo il questionario. */
interface EsitoEsame extends Rec { type: 'esitoesame'; chiave: string; chiavi?: string[]; data: string; nome: string; materie?: string[]; stato: 'fatto' | 'saltato' | 'rimandato'; finoA?: string;
  pronto?: number; usciti?: [string, string, ComeAndato][]; fuori?: true; nonRicordo?: true; difficolta?: string[]; voto?: { scala: 30 | 10; n: number; lode?: true } | 'no'; }
/** `chiavi`: tutti i nomi con cui lo stesso esame è stato salvato (id del record, «p-<piano>»): può nascere nel piano e diventare un record, o
 *  il contrario. `chiave` è quella con cui si scrive adesso. */
interface EsameNoto { chiave: string; chiavi: string[]; data: string; ora?: string; nome: string; materie: string[]; pianoId?: string; rec?: Esame; }

const stessoEsame = (e: EsameNoto, x: { chiave: string; chiavi?: string[] }): boolean => (x.chiavi || [x.chiave]).some(k => e.chiavi.includes(k));
/** Tutti gli esami, anche passati: record, date dei piani e, se il piano non c'è più, le fotografie. */
function esamiTutti(): EsameNoto[] {
  const es: EsameNoto[] = Stato.tutti<Esame>('esame').map(e => ({ chiave: e.id, chiavi: [e.id], data: e.data, ora: e.ora, nome: e.nome || 'Esame', materie: e.materie || [], rec: e }));
  for (const p of Studio.pkPiani() as (PkPiano & { generato?: { esame?: string } })[]) {
    const v = p.origine === 'ai_neuro' ? p.vincoliAI : undefined, data = v?.dataTarget || p.generato?.esame, m = v?.materiaCodice; if (!data) continue;
    const e = es.find(x => x.data === data && (!m || !x.materie.length || traMaterie(x.materie, m)));
    if (e) { e.pianoId ||= p.id; e.chiavi.push('p-' + p.id); if (m && !e.materie.length) e.materie = [m]; }
    else es.push({ chiave: 'p-' + p.id, chiavi: ['p-' + p.id], data, nome: m ? nomeMateria(m) : p.titolo || 'Esame del piano', materie: m ? [m] : [], pianoId: p.id });
  }
  // fotografie ed esiti che nessuna chiave viva riconosce: stesso giorno e una materia in comune = lo stesso esame; se no il piano non c'è più
  for (const x of [...Stato.tutti<FotoEsame>('fotoesame'), ...Stato.tutti<EsitoEsame>('esitoesame')]) {
    if (es.some(e => stessoEsame(e, x))) continue;
    const m = x.materie || [], k = x.chiavi || [x.chiave], e = es.find(y => y.data === x.data && y.materie.some(z => traMaterie(m, z)));
    if (e) e.chiavi.push(...k); else if (x.chiave.startsWith('p-')) es.push({ chiave: x.chiave, chiavi: [...k], data: x.data, nome: x.nome, materie: m });
  }
  return es;
}
const inizioEsame = (e: { data: string; ora?: string }): number => daDt(e.data + 'T' + (e.ora || '08:00')).getTime();
/** L'esito vale anche se la data si corregge di pochi giorni; un appello nuovo sullo stesso record (oltre 3 giorni) si chiede da capo. */
const esitoDi = (e: EsameNoto): EsitoEsame | undefined => Stato.tutti<EsitoEsame>('esitoesame').find(x => stessoEsame(e, x) && Math.abs(giorniA(x.data) - giorniA(e.data)) <= 3);
const nomeEsame = (e: EsameNoto): string => e.materie.length === 1 ? 'l’esame di ' + nomeMateria(e.materie[0]) : '«' + e.nome + '»';
function testoVoto(x?: EsitoEsame): string {
  const v = x?.voto; return !v ? '' : v === 'no' ? 'Non superato' : v.lode ? '30 e lode' : String(v.n).replace('.', ',') + '/' + v.scala;
}
/** Gli esami di prima della funzione non si chiedono in Oggi (voto già saputo, nessuna fotografia presa prima): si compilano da Progressi. */
const ESITO_DAL = '2026-12-22';
/** Cosa chiedere adesso in Oggi: il questionario da 4 ore dopo l'inizio (25/12: tre prove da 50 minuti e le pause; senza ora: dalle 18) per 30 giorni; il voto da 7 giorni dopo, fino a 60. */
function esameDaChiedere(): { e: EsameNoto; voto: boolean } | null {
  const ora = Date.now(), k = ymd(new Date());
  for (const e of esamiTutti().sort((a, b) => b.data < a.data ? -1 : 1)) {
    const g = -giorniA(e.data); if (g < 0 || g > 60 || e.data < ESITO_DAL || ora < (e.ora ? inizioEsame(e) + 144e5 : daDt(e.data + 'T18:00').getTime())) continue;
    const x = esitoDi(e); if (x && (x.stato === 'saltato' || x.finoA && x.finoA > k)) continue;
    if (!x || x.stato === 'rimandato') { if (g <= 30) return { e, voto: false }; } else if (!x.voto && g >= 7) return { e, voto: true };
  }
  return null;
}
function conEsito(f: (x: typeof Esito) => void): void { caricaChunk('esito.js', () => typeof Esito !== 'undefined').then(() => f(Esito), (e: Error) => avviso('Questionario non disponibile: ' + e.message)); }
/** Avvio, ritorno in app e cambio di giorno: vicino a un esame scatta la fotografia (non fa niente se è già iniziato). */
function fotografaEsami(): void { if (esamiTutti().some(e => { const g = giorniA(e.data); return g <= 3 && g >= -30; })) caricaChunk('esito.js', () => typeof Esito !== 'undefined').then(() => Esito.scatta(), () => undefined); }
/** Riga di Oggi, al posto di quella della Modalità esame. */
function rigaEsito(): HTMLElement | null {
  const q = esameDaChiedere(); if (!q) return null;
  return h('div.oggi-modo.oggi-esito', { role: 'status' }, h('span', null, q.voto ? 'Hai saputo il voto del' + nomeEsame(q.e).replace(/^«/, 'l’esame «') + '?' : 'Com’è andato ' + nomeEsame(q.e) + '?'),
    h('button.btn-testo', { type: 'button', onclick: () => conEsito(x => x.apri(q.e, q.voto)) }, 'Rispondi'),
    h('button.btn-testo', { type: 'button', onclick: () => conEsito(x => x.rimanda(q.e, q.voto)) }, 'Più tardi'));
}
