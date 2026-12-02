// 07-revisionepagine.ts — Blocco 6: revisione AI facoltativa delle pagine dubbie scelte da IndicePagine.
// Modulo PURO (niente DOM, Stato o rete): riceve la CoperturaPagine, il testo delle pagine e una funzione `ia`; restituisce
// una copertura in cui le pagine che l'AI giudica «parla d'altro» scendono a presenza. Vale per ogni libro e materia:
// nessuna regola per disciplina, solo forma della risposta.
//
// Regole (P0-bis, 02/12/2026: il collo di bottiglia è l'ordine delle pagine, non il taglio):
// - Dubbia = pagina forte (trattazione/approfondimento/applicazione) che non è certa. Certe: incluse a mano, verificate dalle
//   citazioni, la più forte del caso, e quelle con il termine nel titolo e BM25 ≥ 1,5 τ. Si rivedono prima le più deboli.
// - Al massimo 2 chiamate per caso, 6 pagine per chiamata, ~700 caratteri per pagina (titoli in testa + tratto con i termini).
// - L'AI può solo togliere pagine, mai aggiungerne; una pagina declassata resta tra i riscontri (presenza), non sparisce.
// - Voto 0–3 per pagina; solo 0 («parla d'altro») → presenza: con «≤ 1» i modelli locali declassavano pagine giuste. Risposta scartata: meno di metà delle pagine giudicate, o ≥ 4 pagine
//   tutte a 0 (verdetto copiato). Tutte «tratta» non toglie nulla: innocuo.
// - Il caso non resta mai senza pagine forti; errori dell'AI = copertura invariata con l'errore dichiarato.

interface PaginaDubbia { n: number; punteggio: number; estratto: string; }
interface EsitoRevisione { copertura: CoperturaPagine; chiamate: number; rivedute: number[]; declassate: number[]; scartate: number; errore?: string; }
type ChiamataRevisione = (msgs: { role: string; content: string }[], o: { maxOut: number; json: boolean }) => Promise<string>;

const RevisionePagine = (() => {
  const MAX_CHIAMATE = 2, PER_CHIAMATA = 6, CAR = 700, TESTA = 160, MARGINE_TITOLO = 1.5;
  const FORTI = new Set<ClassePagina>(['trattazione', 'approfondimento', 'applicazione']);
  const n2 = (s: string) => String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');

  /** Estratto per l'AI: inizio pagina (titoli) + tratto attorno al primo termine della richiesta. */
  function estrattoLungo(testo: string, termini: string[]): string {
    const t = String(testo || '').replace(/\s+/g, ' ').trim(), low = n2(t);
    const parole = termini.flatMap(x => n2(x).split(/[^a-z0-9]+/)).filter(w => w.length >= 4).map(w => w.slice(0, Math.max(4, w.length - 2)));
    let i = -1; for (const w of parole) { const k = low.indexOf(w); if (k >= 0 && (i < 0 || k < i)) i = k; }
    if (t.length <= CAR) return t;
    const testa = t.slice(0, TESTA), da = Math.max(TESTA, (i < 0 ? TESTA : i) - 120);
    return testa + ' … ' + t.slice(da, da + CAR - TESTA).trim() + '…';
  }

  /** Pagine dubbie del caso, dalla più debole; le certe restano fuori. */
  function dubbie(c: CoperturaPagine, testoDi: (n: number) => string, termini: string[], o: { incluse?: Iterable<number>; verificate?: Iterable<number> } = {}): PaginaDubbia[] {
    const inc = new Set(o.incluse || []), ver = new Set(o.verificate || []);
    const forti = c.riscontri.filter(r => FORTI.has(r.classe));
    if (forti.length < 2) return [];
    const top = forti.reduce((a, b) => b.punteggio > a.punteggio ? b : a);
    const certa = (r: RiscontroPagina) => r === top || inc.has(r.n) || ver.has(r.n) || r.segnali.verificata || (r.inTitolo && c.tau > 0 && r.punteggio >= MARGINE_TITOLO * c.tau);
    return forti.filter(r => !certa(r)).sort((a, b) => a.punteggio - b.punteggio || a.n - b.n).slice(0, MAX_CHIAMATE * PER_CHIAMATA)
      .map(r => ({ n: r.n, punteggio: r.punteggio, estratto: estrattoLungo(testoDi(r.n), termini) }));
  }

  function prompt(argomento: string, pagine: PaginaDubbia[]): { role: string; content: string }[] {
    return [
      { role: 'system', content: 'Valuti pagine di un manuale per uno studente che deve studiare un ARGOMENTO. Dai a ogni pagina un voto: '
        + '3 = lo spiega o lo definisce; 2 = ne tratta una parte o lo applica in un esempio; 1 = lo nomina soltanto (cenno, rimando, elenco); '
        + '0 = parla d\'altro. Rispondi SOLO con JSON: {"pagine":[{"n":<numero della pagina>,"voto":<0-3>}]}, una voce per ogni pagina.' },
      { role: 'user', content: 'ARGOMENTO: ' + argomento + '\n\n' + pagine.map(p => 'PAGINA ' + p.n + ':\n' + p.estratto).join('\n\n') },
    ];
  }

  /** Verdetti validi di una risposta; null = risposta da scartare (illeggibile, incompleta o schema copiato). */
  function verdetti(raw: string, pagine: PaginaDubbia[]): Map<number, boolean> | null {
    const d = JsonAI.leggi(raw);
    const lista: unknown[] = Array.isArray(d) ? d : d && Array.isArray(d.pagine) ? d.pagine : JsonAI.recuperaArrayParziale(String(raw || ''), 'pagine');
    const attese = new Set(pagine.map(p => p.n)), out = new Map<number, boolean>();
    for (const x of lista as any[]) {
      const n = Number(x && (x.n ?? x.pagina)), voto = Number(x && x.voto), t = x && x.tratta;
      // voto 0–3: si toglie solo lo 0 (misura 02/12: con «≤ 1» un modello locale declassava 9 pagine gold su 20 casi); accettato anche il vecchio {"tratta": bool}
      const v = Number.isInteger(voto) && voto >= 0 && voto <= 3 ? voto >= 1 : typeof t === 'boolean' ? t : null;
      if (attese.has(n) && v !== null && !out.has(n)) out.set(n, v);
    }
    if (out.size * 2 < pagine.length) return null;
    // tutte a 0 su ≥ 4 pagine = verdetto copiato, non letto (le pagine erano già le migliori del libro)
    if (out.size >= 4 && Array.from(out.values()).every(v => !v)) return null;
    return out;
  }

  /** Classi e tratti dopo il declassamento: stessa regola di IndicePagine (contigue → tratto, ≥ 3 pagine → approfondimento). */
  function ricalcola(c: CoperturaPagine, giu: Set<number>): CoperturaPagine {
    let riscontri = c.riscontri.map(r => giu.has(r.n) ? { ...r, classe: 'presenza' as ClassePagina, motivo: r.motivo + "; AI: parla d'altro" }
      : r.classe === 'approfondimento' ? { ...r, classe: 'trattazione' as ClassePagina } : r);
    const forti = riscontri.filter(r => FORTI.has(r.classe)).map(r => r.n).sort((a, b) => a - b);
    const tratti: TrattoIdx[] = [];
    for (const n of forti) { const t = tratti[tratti.length - 1]; if (t && n === t.a + 1) t.a = n; else tratti.push({ da: n, a: n, classe: 'trattazione' }); }
    for (const t of tratti) if (t.a - t.da + 1 >= 3) {
      t.classe = 'approfondimento';
      riscontri = riscontri.map(r => r.n >= t.da && r.n <= t.a && r.classe === 'trattazione' ? { ...r, classe: 'approfondimento' as ClassePagina } : r);
    }
    return { ...c, riscontri, tratti };
  }

  /** Revisione del caso: ≤ 2 chiamate; senza `ia` o senza pagine dubbie la copertura torna identica. */
  async function rivedi(c: CoperturaPagine, argomento: string, termini: string[], testoDi: (n: number) => string, ia: ChiamataRevisione | undefined,
    o: { incluse?: Iterable<number>; verificate?: Iterable<number> } = {}): Promise<EsitoRevisione> {
    const d = ia ? dubbie(c, testoDi, termini, o) : [];
    const esito: EsitoRevisione = { copertura: c, chiamate: 0, rivedute: [], declassate: [], scartate: 0 };
    if (!d.length || !ia) return esito;
    const giu = new Set<number>();
    for (let i = 0; i < d.length && esito.chiamate < MAX_CHIAMATE; i += PER_CHIAMATA) {
      const lotto = d.slice(i, i + PER_CHIAMATA);
      let raw = '';
      try { esito.chiamate++; raw = await ia(prompt(argomento, lotto), { maxOut: 40 + 25 * lotto.length, json: true }); }
      catch (e) { esito.errore = String((e as Error)?.message || e); break; }
      const v = verdetti(raw, lotto);
      if (!v) { esito.scartate++; continue; }
      for (const [n, tratta] of v) { esito.rivedute.push(n); if (!tratta) giu.add(n); }
    }
    // mai senza pagine forti: se l'AI le toglierebbe tutte, la revisione non si applica
    const restano = c.riscontri.filter(r => FORTI.has(r.classe) && !giu.has(r.n)).length;
    if (!giu.size || !restano) return esito;
    esito.declassate = Array.from(giu).sort((a, b) => a - b);
    esito.copertura = ricalcola(c, giu);
    return esito;
  }

  return { MAX_CHIAMATE, PER_CHIAMATA, dubbie, prompt, verdetti, ricalcola, rivedi, estrattoLungo };
})();
