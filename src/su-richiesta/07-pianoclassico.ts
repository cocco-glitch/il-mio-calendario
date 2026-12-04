// 07-pianoclassico.ts — 04/12: vecchio «CreaPianoUniversale» (corso PkStep dall'indice), tolto da app.js.
// L'app crea i piani con PianiAI (Piano intelligente); questo chunk non è caricato dall'interfaccia: resta per il codice
// conservato (07-conservati.ts) e per i test v052/v057, che lo caricano con caricaChunk('piano-classico.js').
const PianoClassico = (() => {
  interface Capitolo { num: string; titolo: string; pagina?: number; ore: number; data?: string; }
  /** Estrae i capitoli da un indice (righe «1.2 Titolo ..... 34», «Capitolo 3 – Titolo 51», «Titolo 12»). */
  function estraiCapitoli(testo: string): Capitolo[] {
    const out: Capitolo[] = [];
    for (const r0 of String(testo || '').split(/\r?\n/)) {
      const r = r0.replace(/\s+/g, ' ').trim(); if (r.length < 3 || r.length > 160) continue;
      if (/^(indice|sommario|contents|index)$/i.test(r)) continue;
      const m = /^(?:(?:cap(?:itolo)?|chapter|unit[àa]|modulo|lezione|parte)\.?\s*)?(\d{1,2}(?:\.\d{1,2}){0,2}|[IVXLC]{1,6})[.)]?\s*[-–—:]?\s+(.+?)(?:\s*\.{2,}\s*|\s+)?(\d{1,4})?$/i.exec(r);
      if (m && m[2] && /[a-zà-ü]/i.test(m[2])) { out.push({ num: m[1], titolo: m[2].replace(/[\s.·…_-]+$/, '').trim(), pagina: m[3] ? parseInt(m[3], 10) : undefined, ore: 0 }); continue; }
      const p = /^([A-Za-zÀ-ÿ][^\d]{2,}?)(?:\s*\.{2,}\s*|\s+)(\d{1,4})$/.exec(r);
      if (p) out.push({ num: String(out.length + 1), titolo: p[1].replace(/[\s.·…_-]+$/, '').trim(), pagina: parseInt(p[2], 10), ore: 0 });
    }
    // solo il livello più fine se ci sono sia capitoli che paragrafi (1, 1.1, 1.2 → 1.1, 1.2)
    const foglie = out.filter((c, i) => !(out[i + 1] && out[i + 1].num.startsWith(c.num + '.')));
    // ore stimate dalle pagine (circa 8 pagine all'ora, tra 0,5 e 6 ore), altrimenti 1,5 ore
    foglie.forEach((c, i) => {
      const succ = foglie.slice(i + 1).find(x => x.pagina != null), pp = c.pagina != null && succ && succ.pagina! > c.pagina ? succ.pagina! - c.pagina : 0;
      c.ore = pp ? Math.max(0.5, Math.min(6, Math.round(pp / 8 * 2) / 2)) : 1.5;
    });
    return foglie;
  }
  /** Distribuisce i capitoli da `inizio` al giorno prima dell'esame (lasciando gli ultimi giorni al ripasso),
   *  senza superare `oreGiorno` ore né il tetto di argomenti al giorno (come il generatore di piani: max 4). */
  function distribuisci(cap: Capitolo[], inizio: string, esame: string, oreGiorno: number, maxArg = 4): { capitoli: Capitolo[]; avvisi: string[] } {
    const avvisi: string[] = [];
    const g0 = daYmd(inizio), gE = daYmd(esame);
    const giorni = Math.round((gE.getTime() - g0.getTime()) / 864e5);
    if (giorni < 1) return { capitoli: cap, avvisi: ['La data dell\'esame deve essere dopo oggi.'] };
    const ripasso = giorni >= 7 ? Math.max(1, Math.floor(giorni * 0.15)) : 0, utili = Math.max(1, giorni - ripasso);
    const tot = cap.reduce((s, c) => s + c.ore, 0), capienza = utili * oreGiorno;
    const fatt = tot > capienza ? capienza / tot : 1;
    if (fatt < 1) avvisi.push('Il programma (' + Math.round(tot) + ' h) supera il tempo disponibile (' + Math.round(capienza) + ' h): ritmo compresso, valuta più ore al giorno.');
    let g = 0, usate = 0, n = 0;
    for (const c of cap) {
      const o = c.ore * fatt;
      if (n && (usate + o > oreGiorno + 1e-9 || n >= maxArg) && g < utili - 1) { g++; usate = 0; n = 0; }
      c.data = ymd(piuGiorni(g0, g)); usate += o; n++;
      if (usate >= oreGiorno - 1e-9 && g < utili - 1) { g++; usate = 0; n = 0; }
    }
    if (ripasso) avvisi.push('Ultimi ' + ripasso + (ripasso === 1 ? ' giorno lasciato' : ' giorni lasciati') + ' al ripasso.');
    return { capitoli: cap, avvisi };
  }
  /** Crea il corso proprio con i sotto-step datati (compaiono nel calendario, in Oggi e nei ritardi) e l'esame. */
  function creaPiano(o: { nome: string; testo: string; esame: string; oreGiorno: number; archetipo?: ArchetipoDisciplinare; inizio?: string }): { pk: PkStep; capitoli: Capitolo[]; avvisi: string[] } {
    const cap = estraiCapitoli(o.testo); if (!cap.length) throw new Error('Non trovo capitoli nell\'indice: una riga per capitolo, es. «1.2 Titolo .... 34».');
    const d = distribuisci(cap, o.inizio || ymd(new Date()), o.esame, Math.max(0.5, o.oreGiorno || 2));
    const nome = o.nome.trim() || 'Nuova materia';
    // v0.57 (A17): stesso nome di un corso proprio già creato → lo aggiorno invece di crearne un doppione
    const esiste = Studio.pkStep().find(p => p.proprio && p.titolo.trim().toLowerCase() === nome.toLowerCase() && p.materie.length === 1);
    const codice = esiste ? esiste.materie[0].m : nuovoCodice(nome);
    const arch = o.archetipo || Dominio.indovinaArchetipo(nome) || 'scienze_sperimentali';
    Stato.salva({ id: 'mat-' + codice, type: 'materia', updatedAt: 0, codice, nome, colore: coloreMateria(codice), archetipo: arch } as MateriaRec, true);
    const mat: MateriaS = { m: codice, nome, libro: '', sottostep: d.capitoli.map((c, i) => {
      const n = '1.' + (i + 1);
      return { k: codice + n, n, titolo: c.titolo, posizione: c.pagina != null ? 'p. ' + c.pagina : '', data: c.data, microstep: [{ n: n + '.1', schede: [] }] } as SottoS;
    }) };
    const pk: PkStep = { tipo: 'step', id: esiste ? esiste.id : 'corso-' + uid().slice(0, 8), step: esiste ? esiste.step : 1000 + Studio.pkStep().filter(p => p.proprio).length, titolo: nome, aggiornato: ymd(new Date()), proprio: true,
      descrizione: 'Piano creato dall\'indice del libro (' + d.capitoli.length + ' argomenti, esame il ' + o.esame + ').', risorse: { libri: {}, quiz: {} }, materie: [mat] };
    (pk as any).imc = { archetipo: arch };
    salvaPacchetto(pk);
    const esameVecchio = Stato.tutti<any>('esame').find(e => e.nome === 'Esame di ' + nome);
    if (esameVecchio) { esameVecchio.data = o.esame; Stato.salva(esameVecchio); }
    else Stato.salva({ id: 'esame-' + uid().slice(0, 8), type: 'esame', updatedAt: 0, nome: 'Esame di ' + nome, data: o.esame } as Esame);
    return { pk, capitoli: d.capitoli, avvisi: d.avvisi };
  }
  return { estraiCapitoli, distribuisci, creaPiano };
})();
