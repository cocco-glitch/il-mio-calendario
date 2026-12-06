// P0.65: vista diagnostica del router. I dati restano in IA; qui solo presentazione/eventi, senza polling.
const QuoteUI = (() => {
  const nomi: Record<string, string> = { groq: 'Groq', gemini: 'Gemini', xkiro: 'xkiro', cohere: 'Cohere', requesty: 'Requesty' };
  /** R16 (U-154): stati del router in parole, non in codice. */
  const STATI: Record<string, string> = { configurato: 'pronto', disponibile: 'funziona', guardia_85: 'quasi al limite', cooldown: 'in pausa', non_raggiungibile: 'non raggiungibile',
    esaurito: 'quota finita', senza_chiave: 'senza chiave', autenticazione_fallita: 'chiave rifiutata', errore_temporaneo: 'guasto momentaneo' };
  const ora = (n: number | null) => n ? new Date(n).toLocaleString('it-IT', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' }) : '';
  function aggiorna(el: HTMLElement): void {
    const s = IA.snapshotQuote(), ps = Object.values(s.provider) as any[]; el.textContent = '';
    const disponibili = ps.filter(x => ['configurato', 'disponibile', 'guardia_85'].includes(x.stato));
    el.append(h('p.piccolo', null, h('b', null, 'AI in uso: '), s.attivo ? nomi[s.attivo] || s.attivo : 'nessuna'));
    if (!disponibili.length) {
      const prossimi = ps.map(x => x.ripristinoIl).filter(Boolean), quando = prossimi.length ? Math.min(...prossimi) : null;
      el.append(h('p.piccolo', { role: 'status' }, '⛔ Nessuna AI disponibile' + (quando ? ' · prossimo tentativo utile ' + ora(quando) : ' · configura almeno una chiave valida.')));
    }
    el.append(h('ul.piccolo', null, ...ps.map(x => {
      const q = x.origineQuota === 'misurata' ? x.quotaDisponibile + ' richieste (misurata)' : x.origineQuota === 'stimata' ? (x.quotaStimata == null ? 'stima insufficiente' : 'circa ' + x.quotaStimata + ' richieste, stima locale') : 'quota sconosciuta';
      const motivo = x.stato === 'configurato' ? ' · chiave presente, non ancora provata' : x.stato === 'disponibile' ? ' · ultima richiesta riuscita'
        : x.stato === 'guardia_85' ? ' · usato l\'85% della quota gratuita' : '';
      return h('li', null, (s.attivo === x.id ? '▶ ' : '') + nomi[x.id] + ': ' + (STATI[x.stato] || x.stato) + motivo + ' · ' + q + (x.microBatchResidui == null ? '' : ' · ≤' + x.microBatchResidui + ' blocchi di domande') + (x.ripristinoIl ? ' · riprova ' + ora(x.ripristinoIl) : '') + (x.ultimoErroreHttp ? ' · ' + IA.leggibile('HTTP ' + x.ultimoErroreHttp) : '') + (x.ultimoErroreRete ? ' · ' + IA.leggibile(x.ultimoErroreRete) : ''));
    })));
    if (s.failover.length) el.append(h('details', null, h('summary.piccolo', null, 'Cambi di AI recenti · ' + s.failover.length), h('ul.piccolo', null, ...s.failover.slice(-5).reverse().map(x => h('li', null, ora(x.quando) + ' · ' + x.da + ' → ' + x.a + ' · ' + x.motivo)))));
  }
  function pannello(segnale?: AbortSignal): HTMLElement {
    const corpo = h('div', { 'data-quote-ai': '1' }), box = h('details.card', null, h('summary', null, 'Dettagli tecnici: quote dei provider AI'), corpo);
    const ascolta = () => { if (box.isConnected) aggiorna(corpo); else window.removeEventListener('imc-ai-diagnostica', ascolta); };
    window.addEventListener('imc-ai-diagnostica', ascolta, { signal: segnale }); aggiorna(corpo); return box;   // U-157 (R2): via con il foglio che lo ospita
  }
  return { pannello, aggiorna };
})();
