// 07-rami.ts — N59 (26/12/2026): l'aggancio del layout nuovo. Chunk rami.js, caricato all'avvio solo se acceso su questo dispositivo ('imc-rami', 09-main.ts).
// Scheda di A: qui sta il comune (barra, titolo, percorso, disegno), i contenuti di ogni area in un pezzo suo. vista() dà null solo se l'area non è ancora fatta,
// non ha dati, va in errore o non si scarica: allora compare la vista di sempre. Mentre il pezzo arriva c'è lo scheletro, se no per un attimo si vedrebbe la vista vecchia.
interface Area59 { nome: string; vuota: () => boolean; radice: () => Livello59; livello: (id: string) => Livello59 | null; }
const Rami = (() => {
  type Voce59 = { nome: string; file: string; area: () => Area59 | null; ko?: boolean; va?: Promise<unknown> };
  const AREE: Partial<Record<Scheda, Voce59>> = { oggi: { nome: 'Home', file: 'home-nuova.js', area: () => typeof RamiHome === 'undefined' ? null : RamiHome } };
  const prendi = (v: Voce59) => v.va ||= caricaChunk(v.file, () => !!v.area()).then(disegnaDaDati, (e: Error) => { v.ko = true; Registro.errore('vista', e); disegnaDaDati(); });
  function vista(): HTMLElement | null {
    const v = AREE[UI.scheda]; if (!v || v.ko) return null;
    const a = v.area(); if (!a) { void prendi(v); return h('div.pagina', null, h('section.card', null, scheletro('Carico'))); }
    try {
      if (a.vuota()) return null;
      // un ramo che non c'è più (voce spostata, ripassi finiti) si chiude da sé: si resta sul primo antenato ancora vivo
      let l: Livello59 | null = null; while (RamiPezzi.via().length && !(l = a.livello(RamiPezzi.via().slice(-1)[0]))) RamiPezzi.taglia(-1);
      const via = RamiPezzi.via(); return RamiPezzi.pagina(l || a.radice(), via.map((_, i) => i ? a.livello(via[i - 1])?.titolo || '…' : a.nome));
    } catch (e) { Registro.errore('vista', e); return null; }
  }
  /** Le voci della barra: per ora quelle di oggi, con «Home» al posto di «Oggi». */
  const barra = (): [Scheda, string, string][] => [['oggi', 'Home', 'oggi'], ['cal', 'Calendario', 'cal'], ['studio', 'Studio', 'studio'], ['biblioteca', 'Biblioteca', 'libri'], studioNuovo() ? ['progressi', 'Progressi', 'grafico'] : ['appunti', 'Appunti', 'appunti'], ['altro', 'Altro', 'altro']];
  setTimeout(() => { if (UI.scheda === 'oggi') void prendi(AREE.oggi!); }, 0);   // la Home si chiede subito, senza aspettare il primo disegno
  return { vista, barra, titolo: () => AREE[UI.scheda]?.nome || '', dove: () => RamiPezzi.via().join('/') };
})();
