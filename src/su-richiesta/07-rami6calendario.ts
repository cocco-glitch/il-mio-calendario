// 07-rami6calendario.ts — N59 (26/12/2026, sì dell'utente: «sì, togli l'Agenda dal Calendario», «vanno bene i puntini»). Chunk calendario-rami.js, chiesto da rami.js.
// Il Calendario come mappa che si scompone: mese o settimana, il giorno toccato, i suoi impegni. La giornata intera è quella di Home e Studio (RamiGiorno), la griglia a ore quella di sempre.
// Solo vista: aggiungere, modificare, spostare ed eliminare passano dai fogli e dai menu che ci sono (apriEvento, apriTask, MenuLungo). Tabella: docs/scouting/un-solo-cervello/20-calendario.md
const RamiCalendario = (() => {
  const { apri, vaiA, blocco } = RamiPezzi, { minuti, unisci, nomi, chiave } = RamiVoci, { impegni, giorno, cerchio, attivita } = RamiGiorno;
  // Conta la larghezza del Calendario, non dello schermo: il testo grande la riduce. Da 600 px mese e giorno affiancati; sotto 240 i rami vanno uno sotto l'altro, se no due colonne scrivono una lettera per riga
  const STILI = `
.rm-tes { display: flex; align-items: stretch; gap: 8px; } .rm-tes > .btn-ico { height: auto; min-height: 56px; width: 48px; border-radius: var(--r-m); background: var(--sup2); } .rm-tes > .rm-tronco { flex: 1; min-width: 0; min-height: 56px; }
 .rm-tes b, .rm-tg h2 { overflow-wrap:anywhere; } .rm-tes b { display: block; font: 500 min(var(--t-4), 26px) / 1.15 var(--font-tit); } .rm-fl { align-self: center; height: 12px; margin: -12px 0; border-left: 2px solid var(--filo); }
.rm-me { position: relative; z-index: 1; padding: 8px 4px 4px; border-radius: 16px; background: var(--sup); box-shadow: var(--ombra); } .rm-r7 { display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); } .rm-r7 > small { text-align: center; color: var(--tenue); font-size: min(var(--t-1), 14px); }
 .rm-q { display: flex; flex-direction: column; align-items: center; min-height: 48px; padding: 1px 0; border-radius: var(--r-m); -webkit-touch-callout: none; user-select: none; -webkit-user-select: none; } .rm-q[aria-pressed=true] { background: var(--sup2); box-shadow: inset 0 0 0 1.5px var(--accento); } .rm-q .rm-an { max-width: 100%; }
 .rm-q:not(.fuori) svg:not(:has(.es)) text { fill: var(--testo); } .rm-q.oggi svg:not(:has(.es)) text { fill: var(--accento-testo); font-weight: 600; } .rm-q.fuori :is(circle, path, rect), .rm-q.fuori .rm-pu { visibility: hidden; } .rm-q.fuori text, .rm-q.fuori .es ~ text { fill: var(--tenue); font-weight: 400; }
.rm-gi .rm-b > .rm-apri { flex-flow: row wrap; align-items: center; align-content: space-between; gap: 6px 8px; }
.rm-pu { display: flex; gap: 3px; height: 6px; } .rm-pu i { width: 5px; height: 5px; border-radius: 50%; background: var(--testo); }
.rm-cg, .rm-co { display: flex; flex-direction: column; gap: 12px; min-width: 0; } .rm-tg { position: relative; z-index: 1; display: flex; align-items: center; gap: 8px; min-height: 56px; padding: 6px 6px 6px 16px; border-radius: var(--r-m); background: color-mix(in srgb, var(--accento) 16%, var(--sup)); }
 .rm-tg > div { flex: 1; min-width: 0; } .rm-tg h2 { margin: 0; font: 500 min(var(--t-3), 24px) / 1.15 var(--font-tit); } .rm-tg small { font-size: var(--t-1); } .rm-tg .btn-ico { flex: none; width: 44px; height: 44px; }
.rm-se > .rm-b:not(.capo) { min-height: 76px; } .rm-se .rm-apri { flex-direction: row; align-items: center; padding: 8px 10px 8px 6px; gap: 8px; } .rm-se .rm-an { flex: none; } .rm-rami.rm-se > .rm-b:not(.capo) .rm-tx { flex: 1; margin: 0; } .rm-se .rm-tx b { font-size: 16px; } .rm-se > .oggi .rm-tx b { color: var(--accento-testo); }
 .rm-el { display: grid; gap: 4px; padding: 6px 12px; border-radius: 16px; background: var(--sup); box-shadow: 0 0 0 2px var(--accento); } .rm-el > .voce-lista:first-child { border-top: 0; } .rm-el > .blocchi-altro { margin: 4px 0; } .rm-el .rm-rg { box-shadow: none; background: none; padding-inline: 4px; }
.rm > .rapido { min-height: 48px; } .rm-ag { display: grid; gap: 12px; } .rm-ca > .segmenti button { min-height: 44px; font-size: min(var(--t-1), 20px); } #app .pagina.cal:has(> .cal-barra) .segmenti button:nth-child(n + 3) { display: none; }
.rm-co { display: contents; } .rm-ca > .rm-un { width: 100%; max-width: 640px; margin-inline: auto; } .rm-ca { container-type: inline-size; }
@container (min-width: 600px) { .rm-cg:has(> .rm-co) { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 32px; align-items: start; } .rm-co { display: flex; } .rm-me + .rm-fl { display: none; } .rm-q { min-height: 72px; padding-top: 10px; } }
@container (max-width: 240px) { .rm-rami.rm-gg { grid-template-columns: minmax(0, 1fr); } .rm-gg > .rm-b.rm-b::after { display: none; } .rm-gg > .rm-b.rm-b.rm-b::before { left: 50%; right: auto; top: -12px; bottom: auto; height: 12px; margin-left: -1px; }
 .rm-tg h2, .rm-tes b, .rm-ca .rm-gr h2 { font-size: 19px; } .rm-r7 > small { font-size: 10px; } .rm-pu { gap: 2px; } .rm-pu i { width: 4px; height: 4px; } .rm-tes { gap: 4px; } .rm-tes > .btn-ico { width: 32px; } .rm-tes > .rm-tronco { padding: 8px 4px; } }`;

  /** `fare` = la scheda «Da fare» (UI.vista vale 'agenda', che qui non c'è più: a interruttore spento si ritrova una vista che esiste); `ap` = il giorno aperto nella settimana; `gr` = il gruppo aperto dei promemoria. */
  const S = { fare: false, ap: '', gr: null as string | null, fatti: false };
  /** Vista e giorno all'ultimo disegno: se qualcuno da fuori chiede un altro giorno (vai('cal', …)), i rami aperti si chiudono. */
  let visto = '';
  const ora = () => UI.vista + ymd(UI.data), segna = () => { visto = ora(); };
  const nomeG = (d: string) => fmt(daYmd(d), { weekday: 'long', day: 'numeric' });
  const riga = (ic: string, t: string, s: string, f: () => void, a: Record<string, string> = {}) => h('button.rm-rg', { type: 'button', onclick: f, ...a }, icona(ic, 20), h('span', null, h('b', null, t), s ? h('small', null, s) : null), icona('dx', 18));
  /** Ridisegna tenendo il fuoco (e il punto toccato) dov'era. */
  function su(q: string, f: () => void): () => void {
    return () => { const y = document.querySelector(q)?.getBoundingClientRect().top; f(); disegna(); const n = document.querySelector<HTMLElement>(q), m = document.querySelector('main'); if (!n) return; if (m && y !== undefined) m.scrollTop += n.getBoundingClientRect().top - y; n.focus({ preventScroll: true }); };
  }

  // ---------- Un giorno ----------
  const esami = (d: string) => esamiNoti().filter(e => e.data === d);
  const conto = (n: number) => plurale(n, 'impegno', 'impegni');
  /** Lo studio di un giorno in un blocco solo: dentro c'è la giornata a mappa, che è già quella di Home e Studio. */
  function bStudio(d: string): Blocco59 | null {
    const g = giorno(d), q = g.conta, f = q.filter(x => x.fatto).length, k = ymd(oggi()); if (!q.length) return g.l.length || g.altre.length ? { id: 'studio', ic: 'studio', k: 'Studio', t: g.l[0] ? nomi(g.l[0])[0] : 'Altro del piano', s: plurale(g.l.length + g.altre.length, 'voce', 'voci') + ' fuori dal conto', f: dentro(d) } : null;
    // oggi «Poi» è la stessa attività di «Adesso», se è fra queste
    const a = d === k ? RamiGiorno.adesso()?.x : null, p = d < k ? null : d === k ? a && g.fare.find(x => chiave(x) === chiave(a)) : g.fare[0];
    return { id: 'studio', ic: 'studio', k: 'Studio', t: d > k ? attivita(q.length) : f + ' su ' + q.length, s: f === q.length ? 'Tutto fatto' : d < k ? plurale(q.length - f, 'non fatta', 'non fatte') : p ? unisci((f ? 'Poi ' : 'Prima ') + nomi(p)[0], p.v.ora) : g.fare.length ? g.fare.length + ' da fare' : '',
      pezzi: q.length <= 12 ? q.map(x => !!x.fatto) : undefined, f: dentro(d) };
  }
  const dentro = (d: string) => () => { RamiGiorno.azzera(d); apri('giornata')(); };
  const bEsami = (d: string): Blocco59[] => esami(d).map(e => ({ ic: 'bersaglio', k: 'Esame', t: e.nome, s: 'Come sei messo', f: () => apriPreparazione(Studio.pianiAttivi()[0]), menu: () => MenuLungo.esame(Stato.prendi<Esame>(e.id || '')) }));
  const impegniDi = (d: string) => impegni(d, false).sort((a, b) => a[0] < b[0] ? -1 : +(a[0] > b[0])).map(x => x[1]);
  function vGiorno(d: string): HTMLElement {
    const imp = impegniDi(d), l = [...bEsami(d), bStudio(d), ...imp].filter(Boolean) as Blocco59[], n = l.length, righe = Math.ceil(n / 2);
    return h('div.rm-co.rm-gi', { 'data-giorno': d },
      h('div.rm-tg', null, h('div', null, h('h2', null, maiuscola(nomeG(d))), h('small', null, maiuscola(unisci(d === ymd(oggi()) && 'oggi', esami(d).length && 'giorno dell’esame', imp.length ? conto(imp.length) : 'nessun impegno')))),
        lungo(h('button.btn-ico', { type: 'button', 'aria-label': 'Aggiungi a ' + nomeG(d), onclick: () => aggiungi(d) }, icona('piu')), () => MenuLungo.nuovo(daYmd(d)), 'Nuovo')),
      h('div.rm-rami.rm-gg', null, n ? l.map((b, i) => blocco(b, (n === 1 ? '.solo' : i % 2 ? '.dx' : '.sx') + (i >> 1 === righe - 1 ? '.ultimo' : ''))) : blocco({ stile: 'tratteggio', t: 'Giorno libero', s: 'Tocca per aggiungere qualcosa', f: () => aggiungi(d) }, '.solo')),
      ore('giorno'));
  }
  /** L'orologio non c'è fra le icone: è il cronometro senza pulsante (il cronometro vuol dire timer). */
  function ore(v: VistaCal): HTMLElement { const r = riga('cronometro', 'Vedi a ore', '', () => { UI.vista = v; vaiA(['vista']); }, { 'data-v': 'ore' }); r.querySelector('path')!.setAttribute('d', 'M12 9.5v4l2.5 1.5'); return r; }
  /** «＋»: il campo di sempre, e i due fogli già sul giorno scelto. */
  function aggiungi(d: string): void {
    const g = daYmd(d), via = (f: () => void) => () => { m.chiudi(); f(); }, campo = campoRapido(), scritto = () => campo.querySelector('input')!.value.trim();
    // creato con Invio o col pulsante, il foglio si chiude da sé: sotto si vede l'impegno nuovo e l'avviso con «Annulla»
    campo.addEventListener('keydown', e => { if (e.key === 'Enter' && scritto()) setTimeout(() => m.chiudi()); }, true); campo.addEventListener('click', e => { if ((e.target as Element).closest('.rapido-ai') && scritto()) setTimeout(() => m.chiudi()); }, true);
    const m = foglio({ titolo: 'Aggiungi', corpo: h('div.rm-ag', null, campo, riga('cal', 'Evento', nomeG(d), via(() => apriEvento(undefined, undefined, { inizio: g }))), riga('sveglia', 'Promemoria', nomeG(d), via(() => apriTask(undefined, { scadenza: d })))) });
  }

  // ---------- Testata: avanti, indietro, vai a una data ----------
  function vaiData(): void {
    const i = h('input', { type: 'date', value: ymd(UI.data), 'aria-label': 'Data', onkeydown: (e: KeyboardEvent) => { if (e.key === 'Enter') va(i.value); } }) as HTMLInputElement;
    const va = (d: string) => { if (!d) { i.focus(); return; } m.chiudi(); UI.data = daYmd(d); S.ap = UI.vista === 'settimana' ? d : ''; disegna(); };
    const m = foglio({ titolo: 'Vai a una data', corpo: h('div.rm-ag', null, i, h('button.btn', { type: 'button', onclick: () => va(i.value) }, 'Vai'), h('button.btn.neutro', { type: 'button', onclick: () => va(ymd(oggi())) }, 'Torna a oggi')) });
  }
  const testa = (t: string, s: string, che: string) => h('div.rm-tes', null, h('button.btn-ico', { type: 'button', 'aria-label': che + ' prima', onclick: () => spostaCal(-1) }, icona('sx')),
    h('button.rm-tronco', { type: 'button', 'aria-label': t + ', ' + s + ': vai a una data', onclick: vaiData }, h('b', null, t), h('small', null, s)), h('button.btn-ico', { type: 'button', 'aria-label': che + ' dopo', onclick: () => spostaCal(1) }, icona('dx')));
  /** L'intervallo con gli impegni di ogni giorno: una passata sola sugli eventi, coi confini di occorrenzeDelGiorno (un evento che finisce a mezzanotte non tocca il giorno dopo). */
  function periodo(da: Date, n: number): { d: string; g: Date; titoli: string[] }[] {
    const m = perGiorno(da, piuGiorni(da, n)), pro = new Map<string, Task[]>();
    for (const t of Stato.tutti<Task>('task')) if (!t.fatto && t.scadenza && categoriaVisibile(t.categoriaId)) { const k = t.scadenza.slice(0, 10), l = pro.get(k); if (l) l.push(t); else pro.set(k, [t]); }
    return Array.from({ length: n }, (_, i) => { const g = piuGiorni(da, i), d = ymd(g); return { d, g, titoli: [...(m.get(d) || []).filter(o => o.fine > g || stessoGiorno(o.inizio, g)).map(o => o.ev.titolo), ...(pro.get(d) || []).sort(ordinaTask).map(t => t.titolo)] }; });
  }
  /** Tutto a voce: i puntini dicono solo «c'è qualcosa», il numero vero e i primi titoli stanno qui e nel giorno aperto. */
  const aVoce = (voce: string, l: string[]) => unisci(voce, l.length && conto(l.length) + ': ' + l.slice(0, 4).join(', '));
  const menuG = (g: Date) => () => MenuLungo.giorno(g).map((x, i) => i === 1 ? { ...x, t: 'Settimana da qui', f: () => { S.ap = ymd(g); vai('cal', 'settimana', g); } } : x);

  // ---------- Mese ----------
  function vMese(): Figlio {
    const d0 = UI.data, primo = new Date(d0.getFullYear(), d0.getMonth(), 1), sett = Math.ceil(((primo.getDay() + 6) % 7 + new Date(d0.getFullYear(), d0.getMonth() + 1, 0).getDate()) / 7), scelto = ymd(d0), e = esameVicino();
    const celle = periodo(lunedi(primo), sett * 7).map(({ d, g, titoli }) => {
      const [segno, voce] = cerchio(d);
      return lungo(h('button.rm-q' + (g.getMonth() !== d0.getMonth() ? '.fuori' : '') + (stessoGiorno(g, oggi()) ? '.oggi' : ''), { type: 'button', 'data-g': d, 'aria-pressed': String(d === scelto), 'aria-label': aVoce(voce, titoli), onclick: su('.rm-q[data-g="' + d + '"]', () => { UI.data = g; }) },
        segno, h('span.rm-pu', { 'aria-hidden': 'true' }, titoli.slice(0, 3).map(() => h('i')))), menuG(g), dataLunga(g));
    });
    return h('div.rm-cg', null, h('div.rm-co', null, testa(maiuscola(fmt(d0, { month: 'long', year: 'numeric' })), e ? e.nome + (giorniA(e.data) ? ' fra ' + plurale(giorniA(e.data), 'giorno', 'giorni') : ', oggi') : 'Nessun esame in vista', 'Mese'), h('i.rm-fl', { 'aria-hidden': 'true' }),
      h('div.rm-me', null, h('div.rm-r7', { 'aria-hidden': 'true' }, GIORNI_BREVI.map(x => h('small', null, x))), h('div.rm-r7', null, celle)), h('i.rm-fl', { 'aria-hidden': 'true' })), vGiorno(scelto));
  }

  // ---------- Settimana ----------
  function vSettimana(): Figlio {
    const l = periodo(lunedi(UI.data), 7), a = l[0].g, b = l[6].g, oggiK = ymd(oggi()), ap = l.findIndex(x => x.d === S.ap), out: HTMLElement[] = [], nImp = l.reduce((s, x) => s + x.titoli.length, 0), nSt = l.reduce((s, x) => s + giorno(x.d).conta.length, 0);
    l.forEach(({ d, g, titoli }, i) => {
      const [segno, voce] = cerchio(d), im = impegniDi(d), p = im[0], es = esami(d)[0], n = giorno(d).conta.length, q = '.rm-se [data-v="' + d + '"]', altri = im.length - (es ? 0 : 1), r = i >> 1;
      const el = blocco({ id: d, t: maiuscola(fmt(g, { weekday: 'short' }).replace('.', '')) + (d === oggiK ? ', oggi' : ''), s: es ? 'Esame: ' + es.nome : p ? (/^\d/.test(p.k || '') ? p.k + ' ' : '') + p.t : n ? attivita(n) : 'Libero', f: su(q, () => { S.ap = S.ap === d ? '' : d; UI.data = g; }), menu: menuG(g) },
        (i === 6 ? '.solo' : i % 2 ? '.dx' : '.sx') + (i === ap ? '.on' : '') + (d === oggiK ? '.oggi' : '')), t = el.querySelector('.rm-apri')!;
      t.prepend(segno); t.setAttribute('aria-label', aVoce(voce, titoli)); t.setAttribute('aria-expanded', String(i === ap)); if ((p || es) && altri > 0) t.querySelector('.rm-tx')!.append(h('small', null, altri === 1 ? 'e un altro' : 'e altri ' + altri)); out.push(el);
      if (ap >= 0 && ap >> 1 === r && (i % 2 || i === 6)) out.push(h('div.rm-lar' + (i === 6 ? '.fine' : ''), null, elenco(l[ap].d)));
    });
    return h('div.rm-cg.rm-un', null, testa(a.getDate() + (a.getMonth() === b.getMonth() ? '' : ' ' + fmt(a, { month: 'short' })) + '–' + b.getDate() + ' ' + fmt(b, { month: a.getMonth() === b.getMonth() ? 'long' : 'short', year: b.getFullYear() === oggi().getFullYear() ? undefined : 'numeric' }), unisci(conto(nImp), nSt && nSt + ' di studio'), 'Settimana'),
      h('div.rm-rami.rm-gg.rm-se', null, out), ore('settimana'));
  }
  /** Il giorno aperto nella settimana: le righe di sempre (rigaOcc, rigaTask), con orari, luogo, ripetizione e menu. */
  function elenco(d: string): HTMLElement {
    const g = daYmd(d), s = bStudio(d);
    return h('div.rm-el', { 'data-giorno': d }, bEsami(d).map(e => riga('bersaglio', e.t, 'Esame', e.f)), s ? riga('studio', 'Studio', unisci(s.t, s.s && s.s.charAt(0).toLowerCase() + s.s.slice(1)), s.f, { 'data-v': 'studio' }) : null, occorrenzeDelGiorno(g).map(o => rigaOcc(o, g)), taskDelGiorno(g).map(rigaTask), riga('piu', 'Aggiungi a ' + nomeG(d), '', () => aggiungi(d)));
  }

  // ---------- Da fare ----------
  /** I promemoria, tutti: prima stavano in «Altro». Stessi gruppi di vistaTask, che si aprono sul posto. */
  function vFare(): Figlio {
    const tutti = Stato.tutti<Task>('task'), l = tutti.filter(t => !t.fatto).sort(ordinaTask), k = ymd(oggi()), sc = l.filter(taskScaduto), og = l.filter(t => !taskScaduto(t) && t.scadenza?.slice(0, 10) === k), fatti = tutti.filter(t => t.fatto).sort((a, b) => (b.fattoIl || '') < (a.fattoIl || '') ? -1 : 1);
    const gruppi = ([['Scaduti', sc], ['Oggi', og], ['Prossimi', l.filter(t => t.scadenza && t.scadenza.slice(0, 10) > k)], ['Senza data', l.filter(t => !t.scadenza)]] as [string, Task[]][]).filter(x => x[1].length), n = gruppi.length;
    const on = S.gr ?? (gruppi.find(x => x[0] === 'Oggi') || gruppi[0])?.[0], ap = gruppi.findIndex(x => x[0] === on), out: HTMLElement[] = [], voci = (t: string, v: Task[]) => { const s = h('div.rm-el', { role: 'group', 'aria-label': t }); return [...aBlocchi('cal-fare', t, [{ voci: v, sezione: () => [s, s] }], rigaTask)]; };
    gruppi.forEach(([t, v], i) => {
      const solo = n % 2 === 1 && i === n - 1, r = i >> 1, el = blocco({ id: t, t, s: plurale(v.length, 'promemoria', 'promemoria'), ...(t === 'Scaduti' ? { ic: 'avvertenza', stile: 'scad' } : {}), f: su('.rm-gg [data-v="' + t + '"]', () => { S.gr = on === t ? '' : t; }) }, (solo ? '.solo' : i % 2 ? '.dx' : '.sx') + (r === (n - 1) >> 1 && ap >> 1 !== r ? '.ultimo' : '') + (i === ap ? '.on' : ''));
      el.querySelector('.rm-apri')!.setAttribute('aria-expanded', String(i === ap)); out.push(el); if (ap >= 0 && ap >> 1 === r && (i % 2 || i === n - 1)) out.push(h('div.rm-lar' + (r === (n - 1) >> 1 ? '.fine' : ''), null, voci(gruppi[ap][0], gruppi[ap][1])));
    });
    return h('div.rm-cg.rm-un', null, h('input.rapido', { type: 'text', placeholder: 'Nuovo promemoria…', 'aria-label': 'Nuovo promemoria: scrivi e premi Invio, va in Senza data', enterKeyHint: 'done', onkeydown: invioSalva(t => { S.gr = 'Senza data'; Stato.salva({ id: uid(), type: 'task', updatedAt: 0, titolo: t, priorita: 0, fatto: false }); }) }),
      h('div.rm-tronco.rm-gr', null, h('h2', null, l.length ? plurale(l.length, 'promemoria', 'promemoria') : 'Tutto fatto'), h('small', null, unisci(sc.length && plurale(sc.length, 'scaduto', 'scaduti'), og.length && og.length + ' per oggi') || (l.length ? 'Niente per oggi' : 'Niente da fare'))), n ? h('div.rm-rami.rm-gg.rm-fa', null, out) : null,
      fatti.length ? h('button.rm-rg', { type: 'button', 'data-v': 'fatti', 'aria-expanded': String(S.fatti), onclick: su('[data-v="fatti"]', () => { S.fatti = !S.fatti; }) }, icona('spunta', 20), h('span', null, h('b', null, 'Fatti'), h('small', null, fatti.length + ' finora')), icona(S.fatti ? 'su' : 'giu', 18)) : null, S.fatti ? voci('Fatti', fatti) : null);
  }

  // ---------- L'area ----------
  const VISTE: [string, () => boolean, () => void][] = [['Mese', () => !S.fare && UI.vista === 'mese', () => { S.fare = false; UI.vista = 'mese'; }], ['Settimana', () => UI.vista === 'settimana', () => { S.fare = false; UI.vista = 'settimana'; S.ap = ''; }], ['Da fare', () => S.fare, () => { S.fare = true; UI.vista = 'agenda'; }]];
  /** Il «＋» sta in testata anche sul telefono, sul giorno che si guarda: quello tondo in basso coprirebbe i giorni. Resta nella griglia a ore. */
  const piu = () => queueMicrotask(() => {
    if (UI.scheda !== 'cal' || !document.querySelector('main .rm')) return; document.querySelector('.fab')?.remove();
    document.querySelector('.testata .solo-pc')?.replaceWith(lungo(h('button.btn-ico', { type: 'button', 'aria-label': 'Nuovo', onclick: () => aggiungi(ymd(UI.data)) }, icona('piu')), () => MenuLungo.nuovo(UI.data), 'Nuovo'));
  });
  function radice(): Livello59 {
    RamiGiorno.stili(); if (!document.getElementById('rm-stili-c')) document.head.append(h('style', { id: 'rm-stili-c' }, STILI));   // prima quelli comuni: a parità di peso vince l'ultimo
    if (UI.vista !== 'agenda') S.fare = false; if (UI.vista === 'giorno' || UI.vista === 'agenda' && !S.fare) UI.vista = 'mese';   // «Giorno» e «Agenda» di prima: il mese, col giorno aperto. La vista iniziale salvata non si tocca
    if (S.ap && visto !== ora()) S.ap = +lunedi(daYmd(S.ap)) === +lunedi(UI.data) ? ymd(UI.data) : '';   // chiesto da fuori un altro giorno della stessa settimana: si apre quello, non resta aperto il vecchio
    segna(); const el = h('div.rm-cg.rm-ca', null, h('div.segmenti.rm-un', { role: 'tablist' }, VISTE.map(([t, si, f]) => h('button' + (si() ? '.attivo' : ''), { type: 'button', role: 'tab', 'aria-selected': String(si()), onclick: () => { f(); disegna(); } }, t))), S.fare ? vFare() : UI.vista === 'mese' ? vMese() : vSettimana());
    if (!S.fare) { let x0 = 0, y0 = 0;   // col dito si cambia mese o settimana, come nel Calendario di sempre
      el.addEventListener('touchstart', e => { x0 = e.touches[0].clientX; y0 = e.touches[0].clientY; }, { passive: true });
      el.addEventListener('touchend', e => { const dx = e.changedTouches[0].clientX - x0, dy = e.changedTouches[0].clientY - y0; if (Math.abs(dx) > 70 && Math.abs(dx) > Math.abs(dy) * 2) spostaCal(dx < 0 ? 1 : -1); }, { passive: true }); }
    piu();     return { titolo: 'Calendario', blocchi: [], corpo: el };
  }
  function livello(id: string): Livello59 | null {
    if (visto !== ora()) return null; piu();
    if (id !== 'giornata') return RamiVoci.livello(id);
    const l = RamiGiorno.livello({ titolo: 'Oggi', impegni }); UI.data = daYmd(RamiGiorno.scelto()); S.ap = RamiGiorno.scelto(); segna(); return l;   // tornando su, il mese è sul giorno che si guardava
  }
  return { nome: 'Calendario', vuota: () => false, radice, livello };
})();
