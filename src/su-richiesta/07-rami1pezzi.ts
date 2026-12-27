// 07-rami1pezzi.ts — N59 (26/12/2026, sì dell'utente via B: «partiamo così con la mappa che si scompone»). Chunk rami.js.
// I pezzi del layout nuovo, uguali in ogni area: il tronco (dove sei), i blocchi legati dai rami, gli antenati per risalire.
// Solo vista: nessun dato, nessuna regola di studio. Gli stili stanno qui e non in style.css: a interruttore spento non entrano nella pagina.

/** Un blocco. `f` = cosa fa il tocco; `capo` = il principale del livello (uno solo); `sotto` = ciò che sta dentro al blocco, fuori dal suo tasto. */
interface Blocco59 { /** l'attività di cui parla (`chiave`), per ritrovarla */ id?: string; t: string; s?: string; k?: string; f: () => void; capo?: boolean; c?: string; ic?: string; pezzi?: boolean[]; barra?: [number, number]; spunta?: { fatto: boolean; f: () => void }; /** finito: spunta verde, senza tasto */ ok?: boolean; /** cosa fa il tocco, scritto a destra nei blocchi bassi */ va?: string;
  stile?: 'fatto' | 'tratteggio' | 'lieve' | 'scad' | 'scad.basso' | 'tratteggio.basso'; sotto?: Figlio; menu?: () => (VoceLungo | null)[]; }
interface Livello59 { titolo: string; /** il colore della materia: ne prendono il filo e i rami */ c?: string; stato?: Figlio; barra?: [number, number]; blocchi: (Blocco59 | null)[]; fila?: boolean; /** un avviso da leggere per primo, sopra il tronco */ avviso?: Figlio; piedi?: Figlio; /** al posto di tronco e rami: una vista disegnata a parte (il giorno) */ corpo?: Figlio; }

const RamiPezzi = (() => {
  /** Dove siamo dentro un'area: [] = la sua radice. Sta in una variabile e non nell'indirizzo: cambiare # viene preso per un Indietro (guardiaIndietro, 08-viste.ts). */
  const vie: Partial<Record<Scheda, string[]>> = {}, posti: number[] = [];
  const via = () => vie[UI.scheda] || [];
  /** Studio torna alla sua mappa: vedi Rami.vista(). */
  const fermo = () => { UI.studioVista = 'piano'; UI.pianoScorso = true; };
  let avviato = false;
  /** Alla prima schermata, non al caricamento del file. */
  const avvia = () => { if (avviato) return; avviato = true; fermo(); addEventListener('click', e => { if ((e.target as Element).closest?.('.tabbar button')) { for (const k in vie) delete vie[k as Scheda]; fermo(); } }, true); };   // dalla barra si riparte dalla radice
  function vaiA(p: string[]): void {
    const m = document.querySelector('main'), su = p.length < via().length; if (UI.scheda === 'studio') fermo(); posti[via().length] = m?.scrollTop || 0; vie[UI.scheda] = p; disegna();
    const n = document.querySelector('main'); if (n) n.scrollTop = su ? posti[p.length] || 0 : 0;   // risalendo si torna dove si era
    document.querySelector<HTMLElement>('.testata h1')?.focus({ preventScroll: true });   // chi legge con VoiceOver sente dove è arrivato
  }
  const su = () => vaiA(via().slice(0, -1));
  let testa: { t: string; da: string } | null = null;   // per la testata: il nome del livello aperto e quello da cui si viene
  const metti = (s: Scheda, p: string[]) => { vie[s] = p; };
  const apri = (x: string) => () => vaiA([...via(), x]);
  // «i rami» (.rm-rami:not(.fila) …): il filo scende dal tronco, ogni blocco ci si attacca col suo. In testata, a testo grande, se titolo e pulsanti non stanno su una riga i pulsanti vanno sotto;
  // nei livelli interni il titolo si stringe e una parola lunga va a capo, così l'ingranaggio resta nello schermo. Da «:root:has(.rm-ing)» in poi ci sono barra e testata: carta liscia (utente, 26/12); da 760 px il principale sta in mezzo e i rami escono ai lati.
  // Il pixel in meno di .rm, mezzo per lato: a 414 px e testo 1,3 la pagina è larga 318,46 px, WebKit arrotonda lo spazio a 318 e il contenuto a 319, e si scorreva di lato (CI, 26/12).
  // Nessun riquadro nero (utente, 27/12): i titoli sono sole lettere, nel grigio di Wind. Avvisi, suggerimenti e timer usano --testo come fondo e --bg per le lettere: qui si scambiano, così anche i loro tasti seguono. Quelli di perdita dati hanno il bordo d'avvertenza
  // I commenti stanno qui: dentro lo stile si spedirebbero
  const CSS = `
.tessera-tit { hyphens: auto; overflow-wrap:anywhere; }
.rm { min-height: 100%; --filo: color-mix(in srgb, var(--c, var(--accento)) 60%, var(--bg)); gap: 12px; }
.rm-avi { display: flex; flex-wrap: wrap; justify-content: center; margin: -6px 0 -8px; }
.rm-avi button { min-height: 44px; padding: 0 5px; background: linear-gradient(var(--filo), var(--filo)) center / 100% 2px no-repeat; }
.rm-avi button:first-child { padding-left: 0; } .rm-avi button:last-child { padding-right: 0; }
.rm-avi span { display: block; background: color-mix(in srgb, var(--accento) 16%, var(--sup)); color: var(--testo); border-radius: var(--r-m); padding: 5px 10px; font-size: var(--t-1); font-weight: 500; }
.rm-tronco { overflow-wrap:anywhere; position: relative; align-self: center; max-width: 100%; text-align: center; color: var(--tenue); padding: 4px 8px; }
.rm-tronco h2 { font: 500 15px/1.3 var(--font-base); margin: 0; color: inherit; }
.rm-avi + .rm-tronco::before { content: ""; position: absolute; left: 50%; top: -14px; height: 14px; margin-left: -1px; border-left: 2px solid var(--filo); }
.rm-barra { display: block; height: 8px; margin-top: 8px; border-radius: var(--r-xs); background: var(--linea); overflow: hidden; } .rm-barra i { display: block; height: 100%; background: var(--accento); transform-origin: 0 50%; }
.rm-rami { display: grid; position: relative; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px 36px; } .rm-rami.fila { grid-template-columns: minmax(0, 1fr); gap: 8px; padding-left: 36px; }
.rm-b { position: relative; display: flex; flex-direction: column; min-width: 0; min-height: 116px; background: var(--sup2); border-radius: 16px; --r: color-mix(in srgb, var(--c, var(--accento)) 75%, var(--bg)); }
.rm-b::before, .rm-b::after { content: ""; position: absolute; pointer-events: none; }
.rm-el .spunta { position: relative; } .rm-el .spunta::before { content: ""; position: absolute; inset: -11px; }
.rm-apri { flex: 1; display: flex; flex-direction: column; gap: 6px; width: 100%; min-height: 44px; padding: 14px; border-radius: inherit; text-align: left; color: inherit; -webkit-touch-callout: none; user-select: none; -webkit-user-select: none; }
.rm-apri:active { background: color-mix(in srgb, var(--accento) 16%, var(--sup)); }
.rm-apri > .ico { color: var(--accento-testo); }
.rm-tx { display: block; width: 100%; min-width: 0; overflow-wrap:anywhere; } .rm-tx b { display: block; font-weight: 600; font-size: 17px; line-height: 1.25; } .rm-tx small, .rm-k { display: block; font-size: var(--t-1); line-height: 1.35; color: var(--tenue); }
.rm-k { display: flex; align-items: center; gap: 6px; overflow-wrap:anywhere; hyphens: auto; } .scad .rm-k, .rm-fa .scad small { color: var(--rosso); }
.basso { min-height: 0; } .basso > .rm-apri { padding: 10px 14px; gap: 2px; } .scad.basso b { padding-right: 24px; } .basso b { font-size: 15px; } .basso b, .rm-se small { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; } .rm-k i { width: 10px; height: 10px; flex: none; border-radius: 3px; background: var(--c); }
.rm-pz { display: flex; gap: 3px; } .rm-pz i { flex: 0 1 16px; min-width: 4px; height: 8px; border-radius: 2.5px; background: color-mix(in srgb, var(--testo) 16%, var(--sup2)); } .rm-pz .si { background: var(--ok); }
.rm-b.capo { grid-column: 1 / -1; min-height: 148px; background: var(--sup); box-shadow: var(--ombra); border-radius: var(--r-l); } .capo > .rm-apri { padding: 18px 18px 14px; gap: 8px; }
.rm-rami:not(.fila) > .rm-b:not(.capo) .rm-tx { margin-top: auto; } .rm-va { position: absolute; right: 16px; bottom: 14px; font-weight: 500; color: var(--accento-testo); }
.capo .rm-tx b { font: 500 min(var(--t-5), 34px) / 1.12 var(--font-tit); } .capo .rm-tx b.lungo { font-size: min(var(--t-4), 30px); } .capo .rm-tx small { font-size: 15px; margin-top: 4px; } .capo .rm-k { font-size: 15px; }
.rm-sotto { padding: 0 18px 16px; display: flex; flex-direction: column; gap: 8px; } .rm .btn { border-radius: var(--r-m); } .rm-sotto .btn { width: 100%; min-height: 48px; display: flex; align-items: center; justify-content: center; gap: 8px; }
.rm-min { display: flex; gap: 4px; } .rm-min button { min-width: 48px; min-height: 48px; padding: 0 12px; border-radius: 10px; background: var(--sup2); font-weight: 500; text-align: center; } .rm-min [aria-pressed=true] { background: var(--accento); color: var(--su-accento); }
.rm-due { display: flex; gap: 8px; } .rm-due .btn { flex: 1; }
.rm-sotto .adesso-quiz, .rm-sotto .btn-testo { text-align: left; padding-inline: 0; } .rm-sotto > .rituale { margin: 0; }
.rm-tk { position: absolute; right: 2px; top: 0; width: 44px; height: 44px; display: grid; place-items: center; } .rm-tk i { width: 24px; height: 24px; display: grid; place-items: center; border-radius: 50%; border: 2px solid var(--muto); background: var(--sup); } .rm-tk[aria-pressed=true] i { background: var(--ok); border-color: var(--ok); color: var(--su-ok); }
.rm-b:has(> .rm-tk) .rm-k { padding-right: 32px; } .capo > .rm-tk { right: 8px; top: 8px; }
.rm-b.tratteggio { background: none; outline: 1.5px dashed var(--muto); outline-offset: -1.5px; --r: var(--muto); } .rm-b.tratteggio:not(.capo, .solo)::after { border-style: dashed !important; } .rm-b.fatto { background: none; box-shadow: var(--ombra); } .rm-b.fatto b { color: var(--tenue); font-weight: 500; }
.rm-ok { width: 24px; height: 24px; flex: none; display: grid; place-items: center; border-radius: 50%; background: var(--ok); color: var(--su-ok); } .rm-rami:not(.fila) .rm-ok { position: absolute; right: 12px; top: 12px; }
.rm-rami:not(.fila) > .capo::before, .rm-rami:not(.fila) > .solo::before { left: 50%; top: -12px; height: 12px; margin-left: -1px; border-left: 2px solid var(--filo); }
.rm-rami:not(.fila) > .sx:not(.solo)::before, .rm-rami:not(.fila) > .dx::before { top: -12px; bottom: 0; border-left: 2px solid var(--filo); } .rm-rami > .sx:not(.solo)::before { right: -19px; } .rm-rami > .dx::before { left: -19px; } .rm-rami:not(.fila) > .ultimo:not(.solo)::before { bottom: calc(50% + 12px); }
.rm-rami:not(.fila) > .sx:not(.solo)::after, .rm-rami:not(.fila) > .dx::after { top: calc(50% - 14px); width: 18px; height: 16px; border: solid var(--r); border-width: 0 0 2px; } .rm-rami > .sx:not(.solo)::after { right: -19px; border-right-width: 2px !important; border-bottom-right-radius: 14px; }
 .rm-rami > .dx::after { left: -19px; border-left-width: 2px !important; border-bottom-left-radius: 14px; }
.rm-b.solo { grid-column: 1 / -1; min-height: 76px; } .rm-rami > .rm-b.solo::after { display: none; }
.rm:has(> .fila) > .rm-tronco { align-self: flex-start; text-align: left; padding-inline: 0; } .rm:has(> .fila) > .rm-avi { justify-content: flex-start; } .rm:has(> .fila) > .rm-avi + .rm-tronco::before { left: 16px; } .rm > :is(p, .rapido) { margin: 0; }
.fila > .rm-b::before { left: -21px; top: -12px; bottom: 0; border-left: 2px solid var(--filo); } .fila > .ultimo::before { bottom: calc(50% + 10px); } .fila > .rm-b::after { left: -21px; top: calc(50% - 16px); width: 21px; height: 18px; border: solid var(--r); border-width: 0 0 2px 2px; border-bottom-left-radius: 14px; }
.fila > .rm-b:not(.capo) { min-height: 60px; background: var(--sup); box-shadow: var(--ombra); border-radius: var(--r-m); } .fila > .rm-b:not(.capo) > .rm-apri { flex-direction: row; align-items: center; gap: 10px; padding: 8px 12px; }
.fila > .rm-b:not(.capo) .rm-tx { order: 1; flex: 1; width: auto; margin: 0; } .fila > .rm-b:not(.capo) .rm-tx b { font-size: 16px; font-weight: 500; } .fila > .rm-b:not(.capo) .rm-k { order: 2; max-width: 45%; padding: 0; text-align: right; } .fila > .rm-b:not(.capo) .rm-k i { display: none; }
 .fila > .rm-b:not(.capo) .rm-pz { order: 3; flex: none; flex-wrap: wrap; width: 38px; } .fila .rm-pz i { flex-shrink: 0; }
.fila > .rm-b:not(.capo):has(> .rm-tk) > .rm-apri { padding-left: 46px; } .fila > .rm-b:not(.capo) > .rm-tk { left: 0; right: auto; top: calc(50% - 22px); } .fila > :is(.fatto, .lieve, .tratteggio).rm-b:not(.capo) { background: none; box-shadow: none; }
.fila > .capo { min-height: 0; box-shadow: 0 0 0 2px var(--c, var(--accento)); } .fila > .capo .rm-tx { margin-top: 0; }
.rm-piedi { display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); gap: 8px; margin-top: 4px; } .rm-piedi .btn { padding: 8px 6px; min-height: 48px; } .rm > .btn { min-height: 48px; } .rm > .tendina-btn { background: none; color: var(--accento-testo); font-size: 15px; font-weight: 500; }
:root:has(.rm-ing) { --nero: var(--testo); } :root:has(.rm-ing) :is(.avviso, .aiuto, #timer-barra) { --testo: color-mix(in srgb, var(--accento) 16%, var(--sup)); --bg: var(--nero); background: var(--testo); }
:root:has(.rm-ing) .avviso:is([data-testo^="\\26A0"], [data-testo^=Memoria]) { outline: 2px solid var(--sem-arancio); }
:root:has(.rm-ing) :is(body, #app)::before, :root:has(.rm-ing) body::after { display: none; }
.testata:has(.rm-ing) .piu-testa { background: none; color: inherit; margin: 0; width: 44px; height: 44px; order: -1; } .testata h1:focus { outline: 0; }
.rm-su { display: flex; align-items: center; gap: 4px; margin-left: -10px; } .rm-su .indietro { flex: none; justify-content: center; margin: 0; color: inherit; } .testata .rm-su h1 { font-size: min(var(--t-4), 24px); line-height: 1.15; min-width: 0; overflow-wrap:anywhere; hyphens: auto; }
.rm-ing { order: 9; } .rm-wind svg { margin: -2px; }
.testata:has(.rm-ing):not(:has(.rm-su)) { flex-wrap: wrap; } .testata:has(.rm-ing):not(:has(.rm-su)) > .testata-tit { min-width: auto; } .testata:has(.rm-ing) > .testata-azioni { margin-left: auto; }
:root:has(.rm-ing) .tabbar .tab-bolla { inset: 6px 20% auto; height: 28px; } .rm-ing .tab-ico { position: relative; display: grid; } .rm-ing[aria-current] { background: color-mix(in srgb, var(--accento) 14%, transparent); color: var(--accento-testo); } .rm-ing .badge { right: -9px; }
 .rm-ing { position: relative; } .rm-ing .sync-ind { position: absolute; inset: auto 7px 7px auto; width: 12px; height: 12px; border-radius: 50%; background: var(--bg); } .rm-ing .sync-pallino { width: 8px; height: 8px; } .rm-drive { grid-column: 1 / -1; overflow-wrap:anywhere; }
@media (min-width: 760px) and (max-width: 899px) { :root:has(.rm-ing) #app .tabbar { max-width: 640px; margin-inline: auto; } }
@media (min-width: 760px) { .rm { max-width: 900px; } .rm:has(> .fila) { max-width: 640px; } .rm-rami.solo-capo { grid-template-columns: minmax(0, 1fr); max-width: 420px; width: 100%; margin: 0 auto; }
.rm-rami.lati { grid-template-columns: minmax(0, 1fr) minmax(0, 1.8fr) minmax(0, 1fr); gap: 16px 56px; } .lati > .capo { grid-column: 2; grid-row: 1 / span var(--righe); } .lati > .sx { grid-column: 1; grid-row: var(--riga); } .lati > .dx { grid-column: 3; grid-row: var(--riga); }
.rm-rami.lati > .rm-b:not(.capo)::before { display: none; } .rm-rami.lati > .rm-b:not(.capo)::after { display: block; top: 50%; height: 0; width: 56px; border: 0 solid var(--r); border-width: 2px 0 0 !important; border-radius: 0 !important; } .rm-rami.lati > .sx::after { right: -56px !important; } .rm-rami.lati > .dx::after { left: -56px !important; } }`;
  const stili = () => { if (!document.getElementById('rm-stili')) document.head.append(h('style', { id: 'rm-stili' }, CSS)); };
  const pieno = ([a, b]: [number, number]) => h('span.rm-barra', { 'aria-hidden': 'true' }, h('i', { style: { transform: 'scaleX(' + (b ? a / b : 0).toFixed(3) + ')' } }));

  function blocco(b: Blocco59, cl = '', riga = 0): HTMLElement {
    const tasto = h('button.rm-apri', { type: 'button', 'data-v': b.id || null, onclick: b.f },
      b.ok ? h('i.rm-ok', { 'aria-hidden': 'true' }, segnoSpunta()) : b.ic ? icona(b.ic, b.capo ? 24 : 20) : null,
      b.k ? h('small.rm-k', null, b.c ? h('i', { 'aria-hidden': 'true' }) : null, b.k) : null,
      h('span.rm-tx', null, h('b' + (b.t.length > 18 ? '.lungo' : ''), null, b.t), b.s ? h('small', null, b.s) : null, b.barra ? pieno(b.barra) : null),
      b.pezzi?.length ? h('span.rm-pz', { 'aria-hidden': 'true' }, b.pezzi.map(x => h('i' + (x ? '.si' : '')))) : null, b.va ? h('span.rm-va', null, b.va) : null);
    return h('section.rm-b' + (b.capo ? '.capo' : '') + (b.stile ? '.' + b.stile : '') + cl, { style: { ...(b.c ? { '--c': b.c } : {}), ...(riga ? { '--riga': String(riga) } : {}) } },
      b.menu ? lungo(tasto, b.menu, b.t) : tasto,
      b.spunta ? h('button.rm-tk', { type: 'button', 'aria-pressed': String(b.spunta.fatto), 'aria-label': 'Fatto: ' + b.t, onclick: b.spunta.f }, h('i', null, b.spunta.fatto ? segnoSpunta() : null)) : null,
      b.sotto ? h('div.rm-sotto', null, b.sotto) : null);
  }
  function pagina(l: Livello59, avi: string[]): HTMLElement {
    stili(); testa = avi.length ? { t: l.titolo, da: avi[avi.length - 1] } : null;
    const bl = l.blocchi.filter(Boolean) as Blocco59[], altri = bl.filter(b => !b.capo); let i = 0;
    const lato = (b: Blocco59) => { if (l.fila) return b === bl[bl.length - 1] ? '.ultimo' : ''; if (b.capo) return ''; const n = i++, solo = altri.length % 2 === 1 && n === altri.length - 1;
      return (n % 2 ? '.dx' : '.sx') + (solo ? '.solo' : '') + (n >= altri.length - (altri.length % 2 ? 1 : 2) ? '.ultimo' : ''); };
    const el = h('div.pagina.rm', { style: l.c ? { '--c': l.c } : {} },
      // al primo livello basta la freccia della testata; dal secondo in giù si vede tutta la strada
      avi.length > 1 ? h('nav.rm-avi', { 'aria-label': 'Percorso' }, avi.map((t, j) => h('button', { type: 'button', 'aria-label': 'Torna a ' + t, onclick: () => vaiA(via().slice(0, j)) }, h('span', null, t)))) : null,
      ...(l.corpo ? [l.corpo] : [l.avviso || null, h('div.rm-tronco', null, h('h2', null, l.stato || l.titolo), l.barra ? pieno(l.barra) : null),
      h('div.rm-rami' + (l.fila ? '.fila' : altri.length ? '.lati' : '.solo-capo'), { style: { '--righe': String(Math.ceil(altri.length / 2)) } }, bl.map(b => blocco(b, lato(b), l.fila || b.capo ? 0 : Math.floor(altri.indexOf(b) / 2) + 1))),
      l.piedi || null]));
    if (avi.length) { let x0 = -1, y0 = 0;
      el.addEventListener('touchstart', e => { const t = e.touches[0]; x0 = e.touches.length === 1 && t.clientX < 28 ? t.clientX : -1; y0 = t.clientY; }, { passive: true });
      el.addEventListener('touchend', e => { const t = e.changedTouches[0]; if (x0 >= 0 && t.clientX - x0 > 80 && Math.abs(t.clientY - y0) < 60) su(); }, { passive: true }); }
    return el;
  }
  return { avvia, stili, pagina, blocco, apri, via, su, metti, vaiA, testa: () => testa, titola: (x: typeof testa) => { testa = x; }, taglia: (n: number) => { vie[UI.scheda] = via().slice(0, n); } };
})();
