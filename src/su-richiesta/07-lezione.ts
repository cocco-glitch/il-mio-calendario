// =====================================================================
// 07-lezione.ts — «A lezione con Wind», blocco L0 (16/12; scheda docs/scouting/2026-12-15-lezione-con-wind.md, voce 114).
// Chunk lezione.js, caricato al primo uso con caricaChunk: in app.js non c'è nulla.
// Una lezione = una fonte (fileId) e un intervallo di pagine, una schermata per concetto. Record `lezione` sullo schema di
// `spiegazione` (07-spiegazioni.ts): si sincronizza su Drive con gli altri dati e resta leggibile offline. Un solo record per le
// stesse pagine (id dall'impronta di fonte + pagine): rifare la lezione la riprende, non la duplica.
// Modello per compito (decisione D4): spiegazione, domande e chat `default`; riparazione dopo gli errori `complex`;
// in Manuale vale la scelta del motore. Il modello che ha risposto si conserva e si mostra (modelApplied, altrimenti il livello).
// =====================================================================
type LivelloLezione = 'breve' | 'media' | 'dettagliata';   // i tre di Spiega
type CompitoLezione = 'spiega' | 'domande' | 'ripara' | 'chat';
type LivelloAI = 'quick' | 'default' | 'complex';
interface DomandaLezione { q: string; opts?: string[]; giusta: string; perche?: boolean; esiti?: number[] }   // esiti: 1 giusta, 0 sbagliata (L2)
interface SchermataLezione { concetto: string; pagine: number[]; testo: string; livello: LivelloLezione; domande: DomandaLezione[]; modello?: string }
interface LezioneRec extends Rec {
  type: 'lezione'; v: 1; fileId: string; pagine: number[]; titolo: string; materia?: string; voce?: string;
  livello: LivelloLezione; schermate: SchermataLezione[]; pos: number; modello?: string;
}

const Lezione = (() => {
  const LIVELLI: LivelloLezione[] = ['breve', 'media', 'dettagliata'];
  const str = (x: unknown) => (typeof x === 'string' ? x : '');
  const liv = (x: unknown): LivelloLezione => (LIVELLI.includes(x as LivelloLezione) ? x as LivelloLezione : 'media');
  /** Pagine come numeri interi positivi, ordinate e senza doppioni. */
  const pagine = (x: unknown): number[] => Array.from(new Set((Array.isArray(x) ? x : []).map(Number)
    .filter(n => Number.isInteger(n) && n > 0))).sort((a, b) => a - b);
  const idDi = (fileId: string, p: unknown) => 'lz-' + impronta(fileId + '|' + pagine(p).join(','));

  type Grezzo = { [k: string]: unknown };
  const ogg = (x: unknown): Grezzo | null => (x && typeof x === 'object' && !Array.isArray(x) ? x as Grezzo : null);
  const lista = (x: unknown): unknown[] => (Array.isArray(x) ? x : []);
  function schermata(x: unknown): SchermataLezione | null {
    const s = ogg(x); if (!s) return null;
    const d = lista(s.domande).map(ogg).filter(q => q && typeof q.q === 'string')
      .map(q => ({ ...q, giusta: str(q!.giusta), esiti: lista(q!.esiti).filter(e => e === 0 || e === 1) }) as DomandaLezione);
    return { ...s, concetto: str(s.concetto), pagine: pagine(s.pagine), testo: str(s.testo), livello: liv(s.livello), domande: d };
  }
  /** Record letto da IndexedDB o da Drive → forma attuale (schema retrocompatibile); un altro tipo → null. */
  function pulisci(x: unknown): LezioneRec | null {
    const r = ogg(x); if (!r || r.type !== 'lezione' || typeof r.id !== 'string') return null;
    const sch = lista(r.schermate).map(schermata).filter(Boolean) as SchermataLezione[], p = Number(r.pos);
    const pos = Number.isInteger(p) && p >= 0 && p < sch.length ? p : 0;
    return { ...r, id: r.id, type: 'lezione', updatedAt: Number(r.updatedAt) || 0, v: 1, fileId: str(r.fileId), pagine: pagine(r.pagine), titolo: str(r.titolo), livello: liv(r.livello), schermate: sch, pos };
  }
  const prendi = (id: string) => pulisci(Stato.prendi(id));
  const tutte = () => Stato.tutti<LezioneRec>('lezione').map(pulisci).filter(Boolean)
    .sort((a, b) => b!.updatedAt - a!.updatedAt) as LezioneRec[];
  const salva = (l: LezioneRec) => Stato.salva(l);
  /** Lezione per fonte e pagine: quella esistente se c'è, altrimenti nuova e salvata. */
  function nuova(f: { fileId: string; pagine: number[]; titolo?: string; materia?: string; voce?: string; livello?: LivelloLezione }): LezioneRec {
    const id = idDi(f.fileId, f.pagine), c = prendi(id);
    if (c) return c;
    const l = pulisci({ id, type: 'lezione', updatedAt: 0, fileId: f.fileId, pagine: f.pagine, titolo: f.titolo, livello: f.livello, schermate: [], pos: 0 })!;
    if (f.materia) l.materia = f.materia;
    if (f.voce) l.voce = f.voce;
    void salva(l); return l;
  }

  /** D4: in Automatica il livello va col compito (`complex` solo per riparare dopo un errore); in Manuale vale la scelta «Genera»
   *  del motore (Altro › Studio e AI), l'unico selettore del modello: nessuna forzatura a parte. Nella PWA conta il modello scelto. */
  function livelloAI(c: CompitoLezione): LivelloAI {
    const s = typeof Artefatto !== 'undefined' ? Artefatto.scelte() : null;
    return s && s.modo === 'manuale' ? s.genera : c === 'ripara' ? 'complex' : 'default';
  }
  /** Una chiamata al gateway unico (IA): nell'artefatto `sample` col livello del compito, nella PWA il modello scelto. */
  async function chiedi(c: CompitoLezione, msgs: { role: string; content: unknown }[]): Promise<{ testo: string; modello: string }> {
    const r = await IA.testo(msgs, 'genera', { livello: livelloAI(c), tronca: false });
    return { testo: String(r.testo || '').trim(), modello: String(r.modello || '') };
  }

  return { idDi, pulisci, prendi, tutte, salva, nuova, livelloAI, chiedi };
})();
