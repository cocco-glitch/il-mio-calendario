// =====================================================================
// 07-quizperche.ts — F4 della fusione (14/12, intervento B19): «In una frase: perché è giusta?» su circa 1 domanda giusta su 5
// (chunk quiz-perche.js; in app.js resta l'aggancio). Auto-spiegazione: scrivere il meccanismo dopo una risposta giusta
// consolida più del rileggere (effetto di auto-spiegazione, meta-analisi Bisra et al. 2018, g ≈ 0,55 [A]). Poi confronto con la
// spiegazione salvata e, se c'è un motore AI, un controllo facoltativo in 2 frasi (ruolo micro). Nulla si salva: è allenamento.
// =====================================================================
interface StatoPerche { t: string; ai?: string; attesa?: boolean }
const QuizPerche = (() => {
  const spieg = (d: DomB) => String(Array.isArray(d.e) ? d.e.join(' ') : d.e || '').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 700);
  /** Riquadro dopo una risposta giusta: casella → «Il tuo perché» + spiegazione (+ controllo AI). Saltato: niente. */
  function box(d: DomB, m: Map<string, StatoPerche>): string {
    const st = m.get(d.id || d.q), sp = spieg(d);
    if (!st) return '<div class="qz-box qz-elabora"><span class="qz-etich">In una frase: perché è giusta?</span>'
      + '<textarea id="qz-perche" rows="2" aria-label="In una frase: perché è giusta?" placeholder="Il meccanismo, non la risposta ripetuta"></textarea>'
      + '<div class="chips"><button type="button" class="chip" data-az="pq">Confronta</button><button type="button" class="chip" data-az="pqsalta">Salta</button></div></div>';
    if (!st.t) return '';
    return '<div class="qz-box qz-elabora"><span class="qz-etich">Il tuo perché</span><p>' + esc(st.t) + '</p>'
      + (sp ? '<span class="qz-etich">Spiegazione</span><p>' + esc(sp) + '</p>' : '<p class="tenue">Questa domanda non ha una spiegazione salvata: confronta con le pagine.</p>')
      + (st.ai ? '<span class="qz-etich">Controllo AI</span><p>' + esc(st.ai) + '</p>' : st.attesa ? '<p class="tenue">Controllo in corso…</p>'
        : Dominio.senzaAI() ? '' : '<div class="chips"><button type="button" class="chip" data-az="pqai">Controlla con l’AI</button></div>') + '</div>';
  }
  /** Tasti del riquadro; `ridisegna` = disegnaQ del quiz. */
  async function azione(az: string, d: DomB, m: Map<string, StatoPerche>, radice: HTMLElement, ridisegna: () => void): Promise<void> {
    const k = d.id || d.q;
    if (az === 'pq' || az === 'pqsalta') {
      const t = az === 'pq' ? ((radice.querySelector('#qz-perche') as HTMLTextAreaElement | null)?.value || '').trim() : '';
      if (az === 'pq' && !t) { avviso('Scrivi prima il tuo perché, anche in poche parole.'); return; }
      m.set(k, { t }); ridisegna(); return;
    }
    const st = m.get(k); if (az !== 'pqai' || !st || !st.t || st.attesa) return;
    st.attesa = true; ridisegna();
    const giusta = d.t === 'mcq' ? testoPiano(d.o![0]) : String(d.show || (d.a || [''])[0]);
    try {
      const r = await IA.testo([{ role: 'user', content: 'Domanda: ' + testoPiano(d.q) + '\nRisposta corretta: ' + giusta + '\nSpiegazione: ' + (spieg(d) || '(nessuna)')
        + '\n\nLo studente ha scritto perché è giusta: «' + st.t + '».\nIn italiano, al massimo 2 frasi, con il tu: il suo perché coglie il meccanismo? Se manca qualcosa, di\' solo cosa.' }], 'micro');
      st.ai = String(r.testo || '').trim().slice(0, 500);
    } catch (e) { st.ai = 'Controllo non riuscito: ' + String((e as Error)?.message || e).slice(0, 120); }
    st.attesa = false; ridisegna();
  }
  return { box, azione };
})();
/** Il pannello «Note rapide» del quiz: a tastiera o a penna. */
function pannelloNota(d: HTMLElement, r: SessioneQuizRec, x: VoceQuiz, schede: SchedeQuiz, salva: (fai?: () => void) => void, stato: HTMLElement, bottone: (testo: string, fai: () => void) => HTMLButtonElement, seSalvato: (b: HTMLButtonElement, testo: string) => void): void {
  const campo = h('textarea', { rows: 8, 'aria-label': 'Nota della domanda', value: x.nota || '',
    oninput: () => { x.nota = campo.value; salva(); } }) as HTMLTextAreaElement;
  // v0.72: nota anche a penna (stessa pagina degli appunti a mano), modo ricordato sul dispositivo
  const penna = h('div.qz-nota-penna'); let pagina: ReturnType<typeof paginaMano> | null = null;
  const modi = schede('Modo della nota', [['testo', 'Tastiera'], ['penna', 'Penna']], 'imc-nota-modo', k => {
    campo.style.display = k === 'testo' ? '' : 'none'; penna.style.display = k === 'penna' ? '' : 'none';   // display: le regole dei pannelli battono [hidden]
    if (k === 'penna' && !pagina) void editorMano().then(() => { if (!pagina) pagina = paginaMano(penna, x.notaMano, () => { if (pagina) { x.notaMano = pagina.dati(); salva(); } }, 'quadretti'); });   // intervento G: editor al primo uso
  });
  const vuota = () => !campo.value.trim() && (!x.notaMano || manoVuota(x.notaMano));
  const promuovi = bottone('Salva come appunto', () => {
    if (vuota()) { avviso('Scrivi prima la nota.'); return; }
    if (x.appunto && Stato.prendi<Appunto>(x.appunto)) { avviso('Appunto già creato: le modifiche alla nota rapida non lo sovrascrivono.'); return; }
    const t = trovaScheda(x.d.sk); let id = 'ap-' + r.id + '-' + x.d.id;   // 26/12: col posto nel quiz, tolta una domanda prima, un'altra prendeva lo stesso id e riscriveva l'appunto
    if (Stato.prendi(id)) id += '-' + uid();   // due domande con lo stesso id (file importati): un appunto vivo non si riscrive mai
    salva(() => {
      const a = Appunti.nuovo({ id, titolo: 'Dal quiz · ' + (t ? t.s.titolo : r.scheda.titolo), testo: campo.value,
        ...(x.notaMano && !manoVuota(x.notaMano) ? { mano: x.notaMano } : {}), ...(t ? { sub: t.k, micro: t.micro, subMano: 1 as const } : {}),
        origine: { tipo: 'quiz', scheda: x.d.sk, concetti: x.d.concetto ? [x.d.concetto] : [] } });
      // Scelta esplicita dell'appunto; nessuna carta implicita dal testo della nota.
      Stato.salva(a, true); x.appunto = id;
    });
    seSalvato(promuovi, 'Appunto creato');
  });
  d.append(h('p.tenue.piccolo', null, 'Si salva da sola. Diventa un appunto solo se lo chiedi.'), modi.barra, campo, penna, promuovi, stato);
  modi.avvia();
}
