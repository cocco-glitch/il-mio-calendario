// 07-rami9wind.ts — N59 (26/12/2026, sì dell'utente: «mi piace molto», «perfetto»): Wind come pagina. Chunk wind-rami.js, chiesto da rami.js al primo ingresso.
// Disegna soltanto: domande, risposte, azioni da confermare e dettatura restano in 07-mascotte.ts, le chat salvate in 07-rami8chat.ts. Tabella: docs/scouting/un-solo-cervello/22-wind.md
// I pezzi della conversazione (elenco dei messaggi, campo) nascono una volta e passano da un disegno all'altro: ciò che scrivi e la risposta in arrivo non si perdono.
const RamiWind = (() => {
  const { blocco, via, vaiA, apri } = RamiPezzi, { minuti } = RamiVoci, ESEMPIO = 'Dentista martedì alle 16';
  // niente rettangolo scuro e parole nel grigio delle scritte secondarie: solo qui (utente, 26/12). La figura accanto alle risposte sta in una colonna sua
  const STILI = `
:root:has(.rm-w) :is(.fab, .testata [aria-label=Nuovo]), :root:has(.rm-w.rm-ch) .testata [aria-label=Cerca] { display: none; }
.rm-w, .rm-w div:not([class]), .rm-des, .rm-ch { display: flex; flex-direction: column; gap: 12px; min-width: 0; }
.rm-wt { display: flex; align-items: center; gap: 12px; color: var(--tenue); overflow-wrap:anywhere; } .rm-w .rm-wt div { display: block; } :root:has(.rm-w) .rm-su h1 { overflow-wrap: normal; hyphens: manual; } .rm-wt h2 { margin: 0 0 2px; font: 500 min(var(--t-4), 28px) / 1.15 var(--font-tit); }
.rm-wt small { display: block; font-size: var(--t-1); } .rm-wt .masc { width: 68px; height: 72px; } .rm-wt .masc-saluto:not([data-gioco]) .m-anello { animation: none; }
.rm-cam { display: flex; align-items: center; gap: 4px; min-height: 56px; padding: 4px 4px 4px 14px; border-radius: 16px; background: var(--sup); box-shadow: 0 0 0 2px var(--accento); } .rm-w .rm-cam input { flex: 1; min-width: 0; min-height: 48px; padding: 0; border: 0; background: none; outline: 0; box-shadow: none; }
.rm-cam button { flex: none; width: 48px; height: 48px; padding: 0; display: grid; place-items: center; border-radius: 12px; } .rm-cam [aria-pressed=true] { background: var(--accento); color: var(--su-accento); } .rm-w .masc-anteprima:empty { display: none; }
.rm-w .rm-b { background: var(--sup); box-shadow: var(--ombra); min-height: 104px; } .rm-w .rm-b.tratteggio { background: none; box-shadow: none; } .rm-w .rm-apri > .ico { position: absolute; } .rm-w .rm-apri > .rm-k { min-height: 20px; padding-left: 28px; }
.rm-w .rm-rami { container-type: inline-size; } @container (max-width: 15em) { .rm-w .rm-apri > .ico { position: static; } .rm-w .rm-apri > .rm-k { padding: 0; } }
.rm-w .rm-radici::after { content: ""; position: absolute; left: 50%; top: -22px; height: 12px; margin-left: -1px; border-left: 2px solid var(--filo); } .rm-radici.tre { grid-template-columns: repeat(3, minmax(0, 1fr)); } .rm-radici.tre::before { left: 16.67%; right: 16.67%; }
.rm-w .masc-chat { display: grid; grid-template-columns: 36px minmax(0, 1fr); grid-auto-rows: max-content; align-content: start; gap: 12px 10px; padding: 2px; } .masc-chat > .masc { width: 36px; height: 38px; }
.rm-w .rm-tx b { hyphens: auto; }
.rm-w .masc-msg { max-width: 100%; padding: 10px 14px; border: 0; overflow-wrap:anywhere; } .rm-w .masc-msg.io { grid-column: 1 / -1; justify-self: end; max-width: 86%; background: color-mix(in srgb, var(--accento) 16%, var(--sup)); border-radius: 16px 16px 4px 16px; } .rm-w .masc-msg.lei { grid-column: 2; justify-self: start; box-shadow: var(--ombra); border-radius: 4px 16px 16px 16px; }
.rm-w .masc-azione { grid-column: 2; position: relative; border-width: 2px; border-radius: 16px; } .rm-w .masc-azione::before { content: ""; position: absolute; left: 24px; top: -14px; height: 12px; border-left: 2px solid var(--filo); } .rm-w .masc-chat .bottoni { flex-wrap: wrap; } .rm-w .masc-chat .bottoni button { flex: 1 0 auto; min-height: 44px; }
.pagina:has(> .rm-ch) { height: 100%; min-height: 0; padding-bottom: 8px; } .rm-cam .btn svg { transform: rotate(-45deg); } .rm-ch { flex: 1; min-height: 0; }
.rm-w fieldset { display: contents; } .rm-w :is(label, summary).rm-rg { min-height: 60px; background: var(--sup); cursor: pointer; } :where(.rm-w) .rm-rg:has(:checked) { background: color-mix(in srgb, var(--accento) 16%, var(--sup)); box-shadow: 0 0 0 2px var(--accento); }
:where(.rm-w) .rm-rg:focus-within { outline: 2px solid var(--accento); outline-offset: 3px; } .rm-w input[type=radio] { width: 24px; height: 24px; flex: none; accent-color: var(--accento); }
.rm-w details p { margin: 8px 14px; } .rm-w details .ico { transition: transform var(--mv-breve); } .rm-w [open] > summary .ico { transform: rotate(90deg); }
.rm-rc { display: flex; gap: 4px; } .rm-rc .rm-rg { background: var(--sup); } .rm-rc b { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; } .rm-rc > .btn-ico { flex: none; width: 44px; height: auto; color: var(--tenue); }
@media (min-width: 760px) { .pagina:has(> :where(.rm-w).rm-du) { height: 100%; } :where(.rm-w).rm-du { display: grid; flex: 1; min-height: 0; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 24px; } :where(.rm-w).rm-du > div { overflow: auto; padding: 2px; } .rm-w > .rm-des { background: var(--sup2); border-radius: 20px; padding: 14px 16px; } }`;

  const largo = () => matchMedia('(min-width: 760px)').matches, salva = () => ChatWind.attiva();
  const nuovaOra = (m: MessaggioW[]): ChatOra => ({ id: '', quando: 0, fin: 0, m, di: ChatWind.chi() });
  /** `aperta` = su schermo largo si vede la conversazione (se no l'elenco); `vecchia` = nella pagina manca qualche messaggio scritto altrove. */
  let z: ReturnType<typeof Mascotte.pezzi>, ora: ChatOra, chats: ChatW[] = [], persa = false, aperta = false, vecchia = false, cerca = '', detto = false, letto = 0, fila: Promise<unknown> = Promise.resolve();
  const note = new WeakMap<MessaggioW[], ChatOra>(), inChat = () => largo() ? aperta : via()[0] === 'chat', qui = () => UI.scheda as string === 'wind';
  function mostra(c: ChatOra): void { ora = c; note.set(c.m, c); vecchia = false; Mascotte.mostraChat(c.m); }
  const nuova = () => mostra(nuovaOra([]));
  function carica(): void { letto = Date.now(); void ChatWind.elenco().then(l => { const k = (x: ChatW[]) => x.map(c => c.id + c.quando).join(), p = ChatWind.persa(); if (k(l) === k(chats) && p === persa) return; chats = l; persa = p; if (qui()) disegnaDaDati(); }); }
  /** Una risposta è arrivata (`att`), o si è chiuso il foglio di Wind aperto sopra un'altra schermata: si salva, e si mostra ciò che qui manca. */
  function dopo(m: MessaggioW[], att?: HTMLElement): void {
    const c = note.get(m);
    if (c) fila = fila.then(() => ChatWind.salva(c)).then(ok => { if (!ok && !detto) { detto = true; Mascotte.messaggio('lei', 'La memoria del dispositivo è piena: continuiamo, ma questa chat non resta salvata.'); } carica(); });
    if (c === ora) { vecchia ||= !!att && !z.lista.contains(att); if (vecchia && Mascotte.lista === z.lista) mostra(ora); }
  }
  function pronto(): void {
    if (!z) {
      document.head.append(h('style', null, STILI)); const m = Mascotte.storia; z = Mascotte.pezzi(manda);
      new MutationObserver(l => { for (const r of l) for (const n of r.addedNodes) if ((n as Element).matches('.lei')) (n as Element).before(Mascotte.figura()); }).observe(z.lista, { childList: true });
      new MutationObserver(() => { if (!z.campo.isConnected) Mascotte.ferma(); }).observe(document.getElementById('app')!, { childList: true });
      matchMedia('(min-width: 760px)').addEventListener('change', () => { if (qui()) disegna(); });
      Object.assign(Mascotte.ganci, { dopo, turni: (x: MessaggioW[]) => [...ChatWind.contesto(x.slice(0, -1)), x[x.length - 1]] }); mostra(nuovaOra(m)); if (m.length) dopo(m);
    }
    // uscito, o entrato un altro account: la chat che si vede è di chi c'era prima
    const di = ChatWind.chi(); if (di !== ora.di) { if (ora.di || di === null) { nuova(); chats = []; aperta = false; } ora.di = di; letto = 0; }
    if (vecchia && Mascotte.lista === z.lista) mostra(ora); if (Date.now() - letto > 3000) carica();
    z.mic ||= Mascotte.microfono(); delete z.saluto.dataset.gioco;
  }
  const inFondo = () => { z.lista.scrollTop = z.lista.scrollHeight; };
  /** Apre la conversazione: sul telefono una pagina sua, su schermo largo il pannello di destra. */
  function conversa(): void { if (!inChat()) { aperta = true; if (largo()) disegna(); else vaiA(['chat']); } inFondo(); }
  /** Dalla mappa si comincia una chat nuova, se quella di prima è al sicuro fra le salvate; se no si continua, o andrebbe persa. */
  function manda(t: string): void { if (t.trim()) { if (!inChat() && ora.id && ora.fin >= ora.m.length) nuova(); conversa(); void Mascotte.invia(t); if (largo()) z.campo.focus(); } else z.campo.focus(); }
  function riprendi(c: ChatW): void { if (c.id !== ora.id) mostra({ id: c.id, quando: c.quando, fin: c.m.length, m: c.m.slice(), di: ora.di }); conversa(); }
  const daCapo = () => { nuova(); aperta = false; if (largo()) disegna(); else vaiA([]); z.campo.focus(); };
  async function cancella(c?: ChatW): Promise<void> {
    if (!await chiedi(c ? 'Cancelli questa chat?' : 'Cancelli tutte le chat?', [{ testo: c ? 'Cancella' : 'Cancella tutte', valore: 'si', pericolo: true }], (c ? '«' + c.t + '». ' : '') + 'Impegni, quiz e carte creati restano.')) return;
    try { await fila; await ChatWind.cancella(c?.id); if (!c || c.id === ora.id) nuova(); carica(); } catch (e) { avviso('Non riesco a cancellare: ' + IA.leggibile(e)); }
  }

  // ---------- pezzi ----------
  const testa = (t: string, s: string, fig = true) => h('div.rm-wt', null, fig ? z.saluto : null, h('div', null, h('h2', null, t), h('small', null, s)));
  const campo = () => [h('div.rm-cam', { 'data-libera': '' }, z.campo, z.mic, h('button.btn', { type: 'button', 'aria-label': 'Invia', onclick: () => manda(z.campo.value) }, icona('freccia', 22))), z.ant];
  const quando = (n: number) => { const d = new Date(n), g = dataRelativa(d); return g === 'Oggi' ? g + ', ' + fmt(d, { hour: '2-digit', minute: '2-digit' }) : g; };
  const riga = (ic: string, t: string, s: string, f: () => void) => h('button.rm-rg', { type: 'button', onclick: f }, icona(ic, 20), h('span', null, h('b', null, t), s ? h('small', null, s) : null), icona('dx', 18));
  function mappa(): HTMLElement {
    const a = RamiGiorno.adesso(), r = chats.find(c => c.id !== ora.id || !inChat()), chiave = IA.unaChiave, bl: Blocco59[] = [
      { k: 'Studia ora', ic: 'play', t: a?.titolo || 'Preparo la sessione', s: a ? [minuti(a.min), a.piano && 'dal piano'].filter(Boolean).join(', ') : '', f: () => rami()?.studia() },
      { k: 'Aggiungi', ic: 'cal', t: '«' + ESEMPIO + '»', f: () => { z.campo.value = ESEMPIO; z.campo.dispatchEvent(new Event('input')); z.campo.focus(); z.campo.select(); } },
      { k: 'Guida', ic: 'salvagente', t: 'Come si usa l’app?', s: 'Schermata per schermata', f: apri('guida') }];
    if (!chiave) bl.push({ k: 'Risposte complete', ic: 'ai', t: 'Aggiungi una chiave AI', stile: 'tratteggio', f: () => { UI.altroSez = 'ai'; vai('altro'); } }); else if (r) bl.push({ k: 'Riprendi', ic: 'voce', t: r.t, s: quando(r.quando), f: () => riprendi(r) });
    const rad = (ic: string, t: string, f: () => void) => h('button', { type: 'button', onclick: f }, icona(ic, 20), t), n = bl.length;
    return h('div', null, testa('Che cosa ti serve?', chiave ? 'Rispondo, creo impegni e preparo quiz' : 'Senza chiave AI: guida dell’app e impegni'), inChat() ? null : campo(),
      h('div.rm-rami', null, bl.map((b, i) => blocco(b, (i % 2 ? '.dx' : '.sx') + (n % 2 && i === n - 1 ? '.solo' : '') + (i > 1 ? '.ultimo' : '')))),
      h('div.rm-radici' + (salva() ? '' : '.tre'), null, salva() ? rad('voce', 'Chat', largo() ? () => { aperta = false; disegna(); document.querySelector<HTMLElement>('.rm-des :is(input, button)')?.focus(); } : apri('chats')) : null, rad('matita', 'Carattere', apri('car')),
        rad('cursori', 'Aspetto', () => void caricaChunk('wind-aspetto.js', () => typeof WindAspetto !== 'undefined').then(() => WindAspetto.apri(), (e: Error) => avviso(e.message))), rad('stella', 'Novità', apri('nov'))));
  }
  function elenco(): HTMLElement {
    const dove = h('div', { style: { display: 'grid', gap: '8px' } }), scrivi = () => { const q = cerca.trim().toLowerCase(), l = chats.filter(c => !q || (c.t + ' ' + c.m.map(x => x.content).join(' ')).toLowerCase().includes(q));
      const una = (c: ChatW) => h('div.rm-rc', null, riga('voce', c.t, quando(c.quando) + ', ' + plurale(c.m.length, 'messaggio', 'messaggi'), () => riprendi(c)), h('button.btn-ico', { type: 'button', 'aria-label': 'Cancella «' + c.t + '»', onclick: () => void cancella(c) }, icona('cestino', 20)));
      dove.replaceChildren(...l.map(una), ...(l.length ? [] : [h('p.tenue', null, q ? 'Nessuna chat con «' + cerca + '».' : 'Qui trovi le ultime 30 conversazioni.')])); };
    scrivi(); if (!salva()) return h('div', null, h('p.tenue', null, 'Scrivi nel campo: la risposta compare qui.'));
    return h('div', null, testa('Le tue chat', (chats.length ? chats.length + ', solo' : 'Solo') + ' su questo dispositivo', false),
      persa ? h('div', { role: 'status' }, 'Le chat salvate sono state cancellate: la memoria del dispositivo era piena. ', h('button.btn-testo', { type: 'button', style: { paddingLeft: '0' }, onclick: () => { persa = ChatWind.persa(chats.length); disegna(); } }, 'Ho capito')) : null,
      chats.length > 5 ? h('input', { type: 'search', value: cerca, placeholder: 'Cerca nelle chat', 'aria-label': 'Cerca nelle chat', oninput: (e: Event) => { cerca = (e.target as HTMLInputElement).value; scrivi(); } }) : null, dove,
      chats.length ? h('button.btn-testo', { type: 'button', onclick: () => void cancella() }, 'Cancella tutte le chat') : null);
  }
  const piu = () => h('button.btn-ico.rm-nuo', { type: 'button', 'aria-label': 'Nuova chat', title: 'Nuova chat', onclick: daCapo }, icona('piu'));
  function carattere(): HTMLElement {
    const c = imp().carattereWind || 'amichevole';
    const uno = ([k, v]: [string, string[]]) => h('label.rm-rg', null, h('input', { type: 'radio', name: 'rm-car', checked: k === c, 'aria-label': v[0], onchange: () => { Stato.salva({ ...imp(), carattereWind: k as typeof c }); } }), h('span', null, h('b', null, v[0]), h('small', null, /Esempi: («[^»]+»)/.exec(v[2])?.[1] || '')));
    return h('div', null, testa(CARATTERI_WIND[c][0], 'Come parla in chat, nelle lezioni e sugli errori'), h('fieldset', { 'aria-label': 'Carattere di Wind' }, Object.entries(CARATTERI_WIND).map(uno)));
  }
  /** Una riga che si apre sul posto con le voci della guida dell'app: nessuna domanda all'AI. */
  const spiega = (t: string, sotto: string, voci: { testo: string }[]) => h('details', { 'data-chiave': t }, h('summary.rm-rg', null, h('span', null, t, h('small', null, sotto)), icona('dx', 18)), voci.map(x => h('p', null, x.testo)));
  const novita = () => h('div', null, testa('Novità', 'Le ultime cose cambiate nell’app', false), Aiuti.NOVITA.map(([d, t, id]) => spiega(t, dataRelativa(daYmd(d)), Aiuti.voci().filter(x => [x.id, ...x.al || []].some(y => id.includes(y))))));
  const guida = () => h('div', null, testa('Come si usa l’app?', 'Tocca una schermata'), (rami()?.barra() || []).map(([s, t]) => { const l = Aiuti.voci().filter(x => x.dove.includes(s)); return spiega(t, plurale(l.length, 'consiglio', 'consigli'), l); }));
  const LIV: Record<string, () => HTMLElement> = { chat: () => largo() ? mappa() : h('div', null), chats: () => largo() ? mappa() : elenco(), car: carattere, nov: novita, guida };
  let posto: number | undefined;   // dov'era la chat, finché non è rimessa
  function pagina(x = ''): Livello59 {
    RamiGiorno.stili(); pronto(); const l = z.lista, y = l.scrollTop, L = largo(); if (!L) aperta = x === 'chat';
    const chat = () => [l, campo()], sin = (LIV[x] || mappa)();
    // N150: due ridisegni di fila (due dati, o due attese dello stesso pezzo): il secondo trova la lista appena riattaccata, in cima. Vale il posto letto dal primo (1e6 = in fondo), e si rimette una volta sola, col «+», se la chat si vede ancora (chi usciva subito trovava il «+» sulla Home)
    if (inChat()) { posto ??= y + l.clientHeight < l.scrollHeight - 8 ? y : 1e6; queueMicrotask(() => { if (posto == null) return; l.scrollTop = posto; posto = undefined; if (!L && l.isConnected) document.querySelector('.testata-azioni')?.prepend(piu()); }); }
    return { titolo: 'Wind', blocchi: [], corpo: !L ? inChat() ? h('div.rm-w.rm-ch', null, chat()) : h('div.rm-w', null, sin)
      : h('div.rm-w.rm-du', null, sin, h('div.rm-des', { role: 'region', 'aria-label': 'Conversazione' }, aperta ? h('div.rm-ch', null, h('div.rm-wt', null, h('b', { style: { flex: '1' } }, ora.m[0]?.content.slice(0, 80) || 'Nuova chat'), piu()), chat()) : elenco())) };
  }
  return { nome: 'Wind', vuota: () => false, radice: () => pagina(), livello: (id: string): Livello59 | null => LIV[id] ? pagina(id) : null };
})();
