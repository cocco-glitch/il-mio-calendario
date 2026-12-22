// 07-aigen.ts — domande nuove dall'AI: ciò che serve a disegnare Studio e Materiali (quante aspettano, il punto più debole, i pulsanti).
// Generazione, controlli e coda «Da approvare» stanno in su-richiesta/07-aigendomande.ts (chunk domande-ai.js, al primo uso).

interface PropQ extends Rec { type: 'propq'; sk: string; titolo: string; campi: Partial<DomB>; quando: string; avviso?: string; }

const AIGen = (() => {
  const proposte = (sk?: string) => Stato.tutti<PropQ>('propq').filter(r => !r.deleted && (!sk || r.sk === sk));
  const pronte = () => caricaChunk('domande-ai.js', () => typeof AIGenDomande !== 'undefined');

  /** Scheda con il peggior rapporto errori (dai quiz nell'app; poi punteggio basso). */
  function piuDebole(): ReturnType<typeof tutteLeSchede>[number] | null {
    const agg = new Map<string, { n: number; ok: number }>();
    for (const r of QuizApp.stat()) { if (r.deleted || r.sk.startsWith('gen-')) continue; const a = agg.get(r.sk) || { n: 0, ok: 0 }; a.n += r.n; a.ok += r.ok; agg.set(r.sk, a); }
    let best: any = null, peggio = -1;
    for (const x of tutteLeSchede()) {
      if (x.pk.proprio) continue;
      const a = agg.get(x.s.id), p = Studio.prog(x.s.id);
      const err = a && a.n ? 1 - a.ok / a.n : p && p.punteggio != null ? 1 - p.punteggio / 100 : -1;
      if (err > peggio) { peggio = err; best = x; }
    }
    return peggio >= 0 ? best : null;
  }

  /** Avvia la generazione con avvisi e apre la coda. */
  async function avvia(pk: PkStep, m: string, micro: string, s: SchedaS): Promise<void> {
    if (!navigator.onLine) { avviso('Serve la connessione.'); return; }
    avviso('🤖 Genero domande nuove per «' + s.titolo + '»: ci vuole circa un minuto.', 6000);
    try {
      await pronte(); const r = await AIGenDomande.genera(pk, m, micro, s);
      const sc = r.scarti.length ? ' (' + r.scarti.length + ' scartate dai controlli)' : '';
      avviso(r.inCoda ? '✅ ' + r.inCoda + ' domande da approvare' + sc + '.' : 'Nessuna domanda ha superato i controlli' + sc + '. Riprova.', 8000, r.inCoda ? () => coda(s.id) : undefined);
      disegna();
    } catch (e: any) { avviso(e.message || 'Errore', 7000); }
  }

  /** Coda «Da approvare». */
  const coda = (sk?: string): Promise<void> => pronte().then(() => AIGenDomande.coda(sk), (e: Error) => avviso(e.message));

  /** Riquadro in Studio → Errori. */
  function sezione(): HTMLElement {
    const n = proposte().length, x = piuDebole();
    return h('section.card', null, h('h2.card-titolo', null, 'Domande nuove dall\'AI'),
      h('div.tenue.piccolo', null, 'Scritte dall\'AI sulle citazioni del libro e controllate alla cieca: entrano nei quiz solo se le approvi.'),
      h('div.bottoni', null,
        n ? h('button.btn', { onclick: () => coda() }, 'Da approvare (' + n + ')') : null,
        x ? h('button.btn.neutro', { onclick: () => avvia(x.pk, x.mat.m, x.mi.n, x.s) }, 'Genera per il punto più debole') : null),
      x ? h('div.tenue.piccolo', null, 'Punto più debole ora: ' + x.mi.n + ' · ' + x.s.titolo) : null);
  }

  return { avvia, coda, sezione, piuDebole, proposte };
})();
