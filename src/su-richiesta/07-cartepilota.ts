// D5.1 (03/12/2026) pilota delle Flashcard, nato in direzione B «Vivace» (ritirata il 13/12/2026: aspetto dai token di A). Sempre attivo dal 19/12, agganciato da oggi-pilota.js
// quando si apre un ripasso. Solo UI: legge l'esito dall'evento `imc:esito` della vista e decora dopo ogni carta; mai coda, voti, FSRS o salvataggi.
// §5: niente punti, solo la serie di carte ricordate e i «+N giorni» del prossimo ripasso.
const CartePilota = (() => {
  /** Giorni al prossimo ripasso → «+3 giorni», «+2 mesi», «+1 anno»; 0 → «<10 min» (stessa scala dei pulsanti di voto). */
  const giorni = (d: number) => !d ? '<10 min' : d < 30 ? '+' + d + (d === 1 ? ' giorno' : ' giorni') : d < 365 ? '+' + Math.round(d / 30) + ' mesi' : '+1 anno';
  function aggancia(v: HTMLElement): void {
    const area = v.querySelector<HTMLElement>('.carte-area'), cont = v.querySelector('.carte-contatore');
    if (!area || !cont || v.classList.contains('cp-pilota')) return;
    v.classList.add('cp-pilota');
    const barra = h('i.cp-barra'), hud = h('span.cp-serie', { role: 'img', hidden: true });
    v.querySelector('.visore-testa')?.after(barra); cont.before(hud);
    const visti = new WeakSet<Element>();
    let ora = 0, prima = 0, max = 0, lontano = 0, premio = '';
    const serie = () => { hud.hidden = ora < 2; hud.textContent = String(ora); hud.setAttribute('aria-label', 'Serie di carte ricordate: ' + ora); };
    // 14/12 effetti: il premio sale dal basso e il suo numero conta fino al valore («conta e salta» solo qui)
    const pill = (testo: string) => { const b = h('b', null, testo), n = /^\+\d/.test(testo) ? parseInt(testo.slice(1), 10) : 0;   // «<10 min» non conta
      conta(b, n, k => testo.replace(/\d+/, String(k)));
      return h('div.cp-premio', { role: 'status', 'aria-label': testo }, b, ora > 1 ? h('span', null, 'serie ' + ora) : null); };
    let giusta = false;   // esito dell'ultima carta: «Era giusta» corregge solo un errore
    let era = [0, 0, 0, 0], voto = era;   // prima dell'ultima risposta e dell'ultimo voto: «Annulla» torna al secondo
    function segna(ok: boolean, gg = 0): void {
      era = [ora, prima, max, lontano];
      prima = ora; ora = ok ? ora + 1 : 0; max = Math.max(max, ora); giusta = ok;
      premio = ok && gg >= 0 ? giorni(gg) : ''; lontano = Math.max(lontano, ok ? gg : 0); serie();
      Tocco.suono(ok ? 'giusta' : 'sbagliata');
    }
    // D3 (K-21): la vista emette `imc:esito` prima di cambiare carta — {ok} alla risposta (Scelta, Scrivi), {g, gg} al voto,
    // allo scorrimento e ad «Avanti», {annulla} quando il voto si annulla. Niente più classi dei pulsanti, testi o trasformazioni lette dal DOM.
    const risposte = new WeakSet<Element>();
    area.addEventListener('imc:esito', e => {
      const d = (e as CustomEvent).detail, c = area.querySelector('.carta');
      if (d.annulla) { [ora, prima, max, lontano] = voto; premio = ''; serie(); } else if ('ok' in d) {   // Scelta e Scrivi: l'esito si vede subito, il premio compare accanto ad «Avanti»
        if (!c || risposte.has(c)) return; risposte.add(c);
        segna(d.ok, -1); if (d.ok) area.querySelector(':scope > .bottoni')?.before(pill('Giusta'));
      } else {
        if (!c || !risposte.has(c)) segna(d.g >= 3, d.gg);
        else if (d.g >= 3 && !giusta) { ora = prima + 1; max = Math.max(max, ora); giusta = true; serie(); }   // «Era giusta»
        voto = era;
      }
    });
    function dopo(): void {
      const [i, n] = (cont!.textContent || '0/1').split('/').map(Number), fine = area!.querySelector('.carte-fine');
      const quota = fine ? 1 : (i - 1) / (n || 1);
      barra.style.setProperty('--cp', Math.round(quota * 100) + '%'); barra.style.setProperty('--cpn', String(Math.round(quota * 1000) / 1000));   // R13 A: --cpn per scaleX
      if (fine && !visti.has(fine)) {
        visti.add(fine);
        const voci: [string, string][] = [['Serie migliore', String(max)], ['Ripasso più lontano', lontano ? '+' + lontano + ' g' : '—']];
        fine.prepend(h('div.cp-traguardi', { role: 'group', 'aria-label': 'Traguardi del ripasso' }, ...voci.map(([t, x]) => h('div.cp-traguardo', null, h('b', null, x), h('span', null, t)))));
        Tocco.suono('traguardo');
        return;
      }
      const carta = area!.querySelector('.carta');
      if (!carta || visti.has(carta)) return;
      visti.add(carta); carta.classList.add('cp-entra');
      if (premio) { area!.querySelector('.carta-mazzo')?.before(pill(premio)); premio = ''; }
    }
    new MutationObserver(dopo).observe(area, { childList: true });
    dopo();
  }
  return { aggancia };
})();
