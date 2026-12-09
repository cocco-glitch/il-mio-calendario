// =====================================================================
// 07-calcolatrice.ts — v0.72: calcolatrice a tasti come quella dell'iPhone, nel pannello «Calcolo» del quiz.
// Caricata al primo uso (dist/quiz-calcolatrice.js). Il calcolo è quello locale e sicuro di Calcolo.valuta
// (precedenza degli operatori, parentesi, gradi); lo stato vive finché il quiz è aperto.
// =====================================================================
interface StatoCalcolatrice { espr: string; sopra: string; fatto: boolean; sci: boolean; }

const Calcolatrice = (() => {
  const OP = '+−×÷^', CIFRA = /[0-9,]/;
  /** Numero per lo schermo: fino a 10 cifre significative, virgola decimale, punti delle migliaia. */
  function mostra(x: number): string {
    if (!isFinite(x)) return 'Errore';
    const a = Math.abs(x);
    if (a !== 0 && (a >= 1e12 || a < 1e-9)) return x.toExponential(6).replace(/\.?0+e/, 'e').replace('.', ',');
    const [i, d] = String(+x.toPrecision(10)).split('.');
    return i.replace(/\B(?=(\d{3})+(?!\d))/g, '.') + (d ? ',' + d : '');
  }
  /** Numero da rimettere nell'espressione (senza punti delle migliaia). */
  const grezzo = (x: number) => String(+x.toPrecision(12)).replace('.', ',').replace('-', '−');
  // U-196: anche l'esponente («1,5e+21», «3,3e−11»): prima «±» prendeva solo «21» e cambiava il segno dell'esponente
  const ultimoNumero = (e: string) => /(\(−)?[0-9,]+(?:e[+−-][0-9]+)?\)?$/.exec(e);
  const prova = (e: string): number | null => { try { const x = Calcolo.valuta(e.replace(/−/g, '-')); return isFinite(x) ? x : null; } catch (_) { return null; } };

  function monta(d: HTMLElement, st: StatoCalcolatrice, cambia: () => void = () => {}): void {
    // U-195: nel pannello «Calcolo» del quiz, che sul telefono copre la domanda, ne riporta il testo (3 righe) sotto il titolo
    const pan = d.closest('.qz-pannello'), q = document.querySelector('.qz-domanda')?.textContent?.trim();
    if (pan && q && !pan.querySelector('.qz-pannello-domanda')) pan.querySelector('.qz-pannello-testa')?.after(h('p.qz-pannello-domanda', { title: q }, q));
    const sopra = h('div.calc-sopra', { 'aria-hidden': 'true' });
    const schermo = h('output.calc-schermo', { 'aria-label': 'Risultato', 'aria-live': 'polite' });
    const tasti = h('div.calc-tasti', { role: 'group', 'aria-label': 'Tasti della calcolatrice' });
    const scientifici = h('div.calc-tasti.calc-sci', { role: 'group', 'aria-label': 'Funzioni scientifiche' });

    function disegna(): void {
      sopra.textContent = st.sopra;
      const t = st.espr || '0';
      schermo.textContent = st.fatto && st.espr ? mostra(Calcolo.valuta(st.espr.replace(/−/g, '-'))) : t;
      schermo.style.fontSize = t.length > 16 ? '1.5rem' : t.length > 10 ? '2.1rem' : '';
      canc.textContent = st.espr && !st.fatto ? '⌫' : 'AC';
      canc.setAttribute('aria-label', st.espr && !st.fatto ? 'Cancella l’ultimo carattere' : 'Azzera');
      scientifici.hidden = !st.sci; sci.setAttribute('aria-pressed', String(st.sci));
      cambia();
    }
    function valore(): number | null {
      const aperte = st.espr.split('(').length - st.espr.split(')').length;
      if (aperte > 0) st.espr += ')'.repeat(aperte);   // come l'iPhone: le parentesi aperte si chiudono da sole
      try { const x = Calcolo.valuta(st.espr.replace(/−/g, '-')); return isFinite(x) ? x : null; } catch (_) { return null; }
    }
    function premi(k: string): void {
      const e = st.espr, fine = e.slice(-1);
      if (k === 'AC') { Object.assign(st, { espr: '', sopra: '', fatto: false }); }
      else if (k === '⌫') { st.espr = e.replace(/(sin|cos|tan|ln|log|√)\($|.$/, ''); }
      else if (k === '=') {
        if (!e) return;
        const x = valore();
        if (x === null) { st.sopra = e + ' ='; schermo.textContent = 'Errore'; st.espr = ''; st.fatto = false; cambia(); return; }
        st.sopra = e + ' ='; st.espr = grezzo(x); st.fatto = true;
      } else if (OP.includes(k)) {
        st.fatto = false;
        if (!e) st.espr = (k === '−' ? '' : '0') + k;
        else if (OP.includes(fine)) st.espr = e.slice(0, -1) + k;
        else st.espr = e + k;
      } else if (k === '±') {
        const m = ultimoNumero(e); if (!m) return;
        const n = m[0], senza = n.startsWith('(−') ? n.slice(2, -1) : '(−' + n + ')';
        st.espr = e.slice(0, m.index) + senza; st.fatto = false;
      } else if (k === '%') {
        // U-196: come l'iPhone, dopo + o − è la percentuale del numero prima («50 + 10 %» = 55); altrimenti diviso 100
        const m = ultimoNumero(e); if (!m) return;
        const n = prova(m[0]), prima = e.slice(0, m.index), op = prima.slice(-1);
        if (n === null) return;
        const base = (op === '+' || op === '−') && prima.length > 1 ? prova(prima.slice(0, -1)) : null;
        st.espr = prima + grezzo(base === null ? n / 100 : base * n / 100);
      } else if (k === 'x²') { if (e && !OP.includes(fine) && fine !== '(') st.espr = e + '²'; st.fatto = false; }
      else {
        // cifre, virgola, parentesi, π, e, funzioni: dopo «=» si ricomincia (tranne con una funzione del risultato)
        if (st.fatto && (CIFRA.test(k) || k === 'π')) st.espr = '';
        st.fatto = false;
        const espr = st.espr;
        if (k === ',') { const m = /[0-9,]*$/.exec(espr)![0]; if (m.includes(',')) return; st.espr = espr + (m ? ',' : '0,'); }
        else st.espr = espr + (/^(sin|cos|tan|ln|log|√)$/.test(k) ? k + '(' : k);
      }
      disegna();
    }
    const tasto = (k: string, cls = '', etichetta?: string) => h('button.calc-tasto' + cls, { type: 'button', 'aria-label': etichetta || k, onclick: () => premi(k === 'AC' ? (canc.textContent || 'AC') : k) }, k) as HTMLButtonElement;
    const canc = tasto('AC', '.calc-fn', 'Azzera');
    const sci = h('button.calc-tasto.calc-fn', { type: 'button', 'aria-label': 'Funzioni scientifiche', 'aria-pressed': 'false', onclick: () => { st.sci = !st.sci; disegna(); } }, 'ƒx') as HTMLButtonElement;
    scientifici.append(...[['(', ''], [')', ''], ['x²', 'Al quadrato'], ['^', 'Elevato a'], ['√', 'Radice quadrata'], ['π', 'Pi greco'],
      ['sin', 'Seno (gradi)'], ['cos', 'Coseno (gradi)'], ['tan', 'Tangente (gradi)'], ['ln', 'Logaritmo naturale'], ['log', 'Logaritmo in base 10'], ['e', 'Numero di Nepero']]
      .map(([k, l]) => tasto(k, '.calc-fn', l || undefined)));
    tasti.append(canc, tasto('±', '.calc-fn', 'Cambia segno'), tasto('%', '.calc-fn', 'Percento'), tasto('÷', '.calc-op', 'Diviso'),
      tasto('7'), tasto('8'), tasto('9'), tasto('×', '.calc-op', 'Per'),
      tasto('4'), tasto('5'), tasto('6'), tasto('−', '.calc-op', 'Meno'),
      tasto('1'), tasto('2'), tasto('3'), tasto('+', '.calc-op', 'Più'),
      sci, tasto('0'), tasto(',', '', 'Virgola'), tasto('=', '.calc-op', 'Uguale'));
    const tastiera = (ev: KeyboardEvent) => {
      if (ev.ctrlKey || ev.metaKey || ev.altKey || (ev.target as HTMLElement).closest('textarea,input')) return;
      const m: Record<string, string> = { '*': '×', '/': '÷', '-': '−', '.': ',', Enter: '=', Backspace: '⌫', Delete: 'AC' };
      const k = m[ev.key] || ev.key;
      if (/^[0-9+×÷−,()%^=⌫]$/.test(k) || k === 'AC') { ev.preventDefault(); premi(k === '⌫' && !(st.espr && !st.fatto) ? 'AC' : k); }
    };
    const calc = h('div.calc', null, sopra, schermo, scientifici, tasti);
    d.addEventListener('keydown', tastiera);
    d.appendChild(calc);
    disegna();
  }
  return { monta, mostra };
})();
