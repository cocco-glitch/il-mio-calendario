// =====================================================================
// Fusione F4 (intervento 4, B13 dell'altro artefatto): categoria delle domande dei quiz.
// P = prioritaria (essenziale, il nucleo per l'esame), R = raffinamento (dopo il nucleo: dettagli, eccezioni, confronti fini).
// Regola sulla forma e sul ruolo della domanda, mai su una fonte o una materia (⭐ universalità). Preferenza unica in imp().quizCategoria,
// condivisa da Crea quiz, coda dei piani e quiz dal libro (⭐ allineamento: un solo selettore).
// =====================================================================
type CategoriaQ = 'entrambi' | 'essenziali' | 'raffinamento';
const CategoriaQuiz = (() => {
  const VOCI: [CategoriaQ, string][] = [['entrambi', 'Prioritarie e raffinamento'], ['essenziali', 'Solo prioritarie (essenziali)'], ['raffinamento', 'Solo raffinamento']];
  const valida = (v: unknown): CategoriaQ => v === 'essenziali' || v === 'raffinamento' ? v : 'entrambi';
  const attuale = (): CategoriaQ => valida((imp() as { quizCategoria?: string }).quizCategoria);
  function ricorda(v: CategoriaQ): void { const i = imp() as Impostazioni & { quizCategoria?: string }; if (i.quizCategoria === v) return; i.quizCategoria = v; Stato.salva(i); }
  function selettore(valore = attuale()): HTMLSelectElement {
    return h('select.campo', { 'aria-label': 'Tipo di domande da generare', onchange: (e: Event) => ricorda(valida((e.target as HTMLSelectElement).value)) },
      ...VOCI.map(([k, t]) => h('option', { value: k, selected: k === valore }, t))) as HTMLSelectElement;
  }
  const P = 'PRIORITARIA (essenziale): verifica il nucleo che serve per superare l\'esame, cioè definizioni, principi, meccanismi e relazioni centrali dell\'argomento, quello che un esaminatore chiede per primo';
  const R = 'RAFFINAMENTO: verifica ciò che serve dopo aver padroneggiato il nucleo, cioè dettagli, eccezioni, casi limite, confronti fini fra concetti simili, applicazioni a più passaggi o trabocchetti';
  function regola(c?: unknown): string {
    const v = valida(c);
    return v === 'essenziali' ? 'Scrivi SOLO domande di tipo ' + P + '. In ogni domanda "cat": "P".'
      : v === 'raffinamento' ? 'Scrivi SOLO domande di tipo ' + R + '. Non ripetere il nucleo già ovvio: cerca la differenza fine. In ogni domanda "cat": "R".'
      : 'In ogni domanda "cat": "P" se è ' + P + '; "R" se è ' + R + '. Circa 2 domande su 3 prioritarie; se le fonti hanno poco nucleo, meno.';
  }
  /** Categoria di una domanda: imposta dalla scelta, poi quella dichiarata dal modello, altrimenti stimata dal livello (catStimata). */
  function decidi(d: { cat?: unknown; lv?: unknown }, c?: unknown): { cat: 'P' | 'R'; catStimata?: true } {
    const v = valida(c);
    if (v === 'essenziali') return { cat: 'P' };
    if (v === 'raffinamento') return { cat: 'R' };
    const x = String(d.cat || '').trim().toUpperCase();
    if (/^(P|E|PRIOR|ESSENZ)/.test(x)) return { cat: 'P' };
    if (/^(R|RAFFIN|REFIN)/.test(x)) return { cat: 'R' };
    return { cat: /analit|valut|problem|trabocc|sintes|analy|evaluat|synthes/i.test(String(d.lv || '')) ? 'R' : 'P', catStimata: true };
  }
  const chip = (d: { cat?: string; catStimata?: boolean }, corta = false): HTMLElement | null => d.cat === 'P' || d.cat === 'R'
    ? h('span.etichetta.' + (d.cat === 'P' ? 'prior' : 'raff'), { title: d.catStimata ? 'Categoria stimata dal livello della domanda' : null },
      (d.cat === 'P' ? (corta ? 'PRIOR.' : 'PRIORITARIA') : (corta ? 'RAFF.' : 'RAFFINAMENTO')) + (d.catStimata ? ' ~' : '')) : null;
  function conta(dd: { cat?: string }[]): { P: number; R: number; senza: number } {
    const n = { P: 0, R: 0, senza: 0 };
    for (const d of dd) d.cat === 'P' ? n.P++ : d.cat === 'R' ? n.R++ : n.senza++;
    return n;
  }
  /** Le domande senza categoria (quiz vecchi) contano come prioritarie. */
  const filtra = <T extends { cat?: string }>(dd: T[], quale: 'P' | 'R'): T[] => dd.filter(d => (d.cat || 'P') === quale);
  return { VOCI, valida, attuale, ricorda, selettore, regola, decidi, chip, conta, filtra };
})();
