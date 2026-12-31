// 07-sceltaargomentiui.ts — N93 (31/12/2026): la schermata di «Scegli tu gli argomenti», schizzo in docs/scouting/un-solo-cervello/30-scegli-argomenti.md. I conti sono in 07-sceltaargomenti.ts.
// A ogni tocco non si ridisegna: ogni pezzo sa aggiornarsi (`vivo`), così il fuoco resta dov'è e con 300 argomenti il tocco è pronto. Si rifà solo l'elenco, quando cambiano filtro, ricerca o materia.
interface OpzScelta { righe: ArgomentoS[]; /** minuti */ disp: number; /** ORE per materia, a mezz'ore, da 1 a 6 materie; la somma è disp arrotondato alla mezz'ora sotto. 0 = quella materia non si studia, ma le sue spunte in `scelti` restano (tornano con le ore) */ quote: Map<string, number>; proposta: Set<string>; scelti: Set<string>;
  salvata: boolean; ore: number; media7: number | null; /** le ore per materia salvate, se riaprendo sono cambiate: la vista lo dice */ prima?: Map<string, number>;
  conOre: (h: number, quote?: Map<string, number>) => Promise<{ righe: ArgomentoS[]; disp: number; quote: Map<string, number>; proposta: Set<string> }>;
  /** Il taglio dei ripassi in uso, quelli fra cui scegliere e il conto rifatto con un altro: da lì in poi `conOre`, `prova` e `calcola` usano quello. */
  taglio: number; tagli: { g: number; nome: string; testo: string }[]; conTaglio: (g: number, quote?: Map<string, number>) => ReturnType<OpzScelta['conOre']>;
  /** Il conto intero, senza salvare, con le ore dell'ultimo `conOre`. Dopo si può chiamare `conferma`. */
  calcola: (scelti: Set<string>, quote: Map<string, number>) => Promise<EsitoScelta>;
  /** Lo stesso conto a dito fermo, per sostituire il «circa»: non tocca «Ricalcola». Va a fette; `vivo` false = un tocco nuovo, il conto si ferma e torna null. */
  prova: (scelti: Set<string>, quote: Map<string, number>, vivo: () => boolean) => Promise<EsitoScelta | null>;
  /** Dopo `calcola`: salva come «Conferma» di «Ricalcola», con «Annulla»; true = salvato. */ conferma: () => Promise<boolean>;
  /** Chiusa senza confermare: «Ricalcola» torna com'era. */ chiusa: () => void }

const SceltaUI = (() => {
  const CSS = `.sa{color:var(--testo)}.sa-c{flex:1;overflow-y:auto;padding:4px 14px 24px}.sa :is(.sa-c,.sa-f)>*{max-width:1040px;margin:0 auto 14px}.sa :is(h2,h3){margin:0;font:500 var(--t-3)/1.2 var(--font-tit);color:var(--tenue)}.sa .foglio-titolo{font-size:var(--t-4);flex:1;padding:8px 0}.sa p{margin:0}.sa small{display:block;font-size:var(--t-1);color:var(--tenue)}.sa b{font-weight:500}
.sa-r{display:flex;align-items:center;gap:8px}.sa-r>span:not(.ico,.sa-q){flex:1;min-width:0;overflow-wrap:anywhere}.sa-w{flex-wrap:wrap;justify-content:space-between}.sa-g{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:12px 28px;align-items:start}.sa-g>*{min-width:0}.sa .btn-ico{flex:none;font-size:var(--t-3)}
.sa-n .btn-ico{background:var(--sup);border:1px solid var(--linea);color:var(--accento-testo)}.sa input[type=search],.sa select{min-height:44px}.sa-t{margin-top:12px}.sa select{flex:1;min-width:0}
.sa :disabled{opacity:.4}.sa-ore{text-align:center;font:500 var(--t-4) var(--font-tit)}.sa-n input{width:3em;height:44px;padding:0;border:0;border-bottom:2px solid var(--muto);border-radius:0;background:none;text-align:center;font-weight:600}
.sa i{width:12px;height:12px;border-radius:4px;background:var(--c);display:inline-block;flex:none;margin-right:8px}.sa .tr{color:var(--sem-arancio);font-weight:500}.sa-av{border:1.5px dashed var(--sem-arancio);border-radius:var(--r-m);padding:10px 14px 0}.sa .segmenti{flex-wrap:wrap}.sa .segmenti button{min-height:44px;flex:1 1 auto}.sa-mm button{min-width:130px}
.sa-k{background:var(--sup);border:1px solid var(--linea);border-radius:var(--r-m);margin-bottom:8px}.sa-k button{text-align:left;min-height:52px}.sa-sp{padding:0 12px}.sa-ap{flex:1;padding:8px 12px 8px 0}.sa-ap .ico,summary .ico{color:var(--muto)}[aria-expanded=true]>.ico,[open]>summary>.ico{transform:rotate(90deg)}
.sa-a{width:100%;padding:6px 14px 6px 24px}.sa-a[aria-checked=false]>span{color:var(--tenue)}.sa .sa-q{flex:none;width:24px;height:24px;border:2px solid var(--muto);border-radius:7px;display:grid;place-items:center;color:var(--su-ok)}[aria-checked=true]>.sa-q{background:var(--ok);border-color:var(--ok)}
.sa :not([aria-checked=true])>.sa-q svg{visibility:hidden}[aria-checked=mixed]>.sa-q{background:linear-gradient(var(--muto),var(--muto)) 50%/10px 3px no-repeat}.sa-f{padding:10px 14px env(safe-area-inset-bottom);background:var(--sup);border-top:1px solid var(--linea)}.sa-f .sa-r{justify-content:end}
.sa-f .btn{flex:1 1 120px;max-width:320px}.sa-f p{flex:1 1 180px}.sa summary{padding:10px 14px;min-height:60px;cursor:pointer;list-style:none}.sa summary strong{font:500 var(--t-4) var(--font-tit);min-width:1.6em}.sa-l{padding:0 14px 12px}.sa-l p{padding:4px 0}`;
  const oreIt = (m: number) => { const x = Math.round(m / 5) * 5; return x < 60 ? x + ' min' : Math.floor(x / 60) + ' h' + (x % 60 ? ' ' + pad2(x % 60) : ''); }, quante = (n: number) => n === .5 ? 'mezz’ora' : plurale(Math.floor(n), 'ora', 'ore') + (n % 1 ? ' e mezza' : ''), arg = (n: number) => plurale(n, 'argomento', 'argomenti');
  const nomi = (l: ArgomentoS[]) => l.slice(0, 3).map(a => a.titolo).join(', ') + (l.length > 3 ? l.length > 4 ? ` e altri ${l.length - 3}` : ' e un altro' : '') + '.';
  const tasto = (cl: string, onclick: () => void, attr: Record<string, unknown>, ...x: Figlio[]) => h('button' + cl, { type: 'button', onclick, ...attr }, x), testo = (t: string, f: () => void) => tasto('.btn-testo', f, {}, t);
  const GUASTO = 'Il conto non è riuscito. Riprova.', seme = (m: string) => [h('i', { style: { '--c': coloreMateria(m) } }), nomeMateria(m)];

  function apri(o: OpzScelta): void {
    if (!document.getElementById('sa-stili')) document.head.append(h('style', { id: 'sa-stili' }, CSS));
    let { righe, disp, quote, proposta, scelti, ore, taglio } = o, prop = quote, vuole = ore, taglia = taglio, fermo = false, toccato = false, fine = false, secondo = false, scrive = false, filtro = 'Tutti', cerca = '', detto = '', vis: Set<string> | null = null, agg: [Element, () => void][] = [];
    let vero: EsitoScelta | null = null, giro = 0;
    const mm = [...quote.keys()], aperti = new Set<string>(), corpo = h('div.sa-c'), piede = h('div.sa-f', { 'data-libera': '' }), d = h('dialog.visore.sa', null, h('div.visore-dentro', null, corpo, piede)) as HTMLDialogElement; let mat = mm[0], c = SceltaArgomenti.conto([], scelti), elenco = h('div'), conto = h('p'); const voce = h('p.solo-lettori', { role: 'status' });
    const tot = () => Math.floor(disp / 30) / 2, q = (m: string) => quote.get(m) || 0, resto = () => mm.reduce((t, m) => t - q(m), tot()), min = (m: string) => c.perMateria.get(m) || 0, oltre = (m: string) => Math.max(0, min(m) - q(m) * 60);
    // una materia a 0 ore tiene le sue spunte (tornano con le ore), ma i suoi argomenti non contano e non sono «tolti»
    const studia = (a: ArgomentoS) => q(a.materia) > 0, dentro = (a: ArgomentoS) => studia(a) && scelti.has(a.id), conta = () => { c = SceltaArgomenti.conto(righe.filter(studia), scelti); aFermo(); };
    /** Le materie cambiate dall'app, per nome, prima e dopo. */
    const cambio = (era: Map<string, number>) => mm.filter(m => q(m) !== era.get(m)).map(m => `${nomeMateria(m)} da ${scriviNumero(era.get(m) || 0)} a ${quante(q(m))}`).join(', '), aMeta = (l: ArgomentoS[]) => { const n = l.filter(a => a.iniziato).length; return n ? ', anche ' + plurale(n, 'lezione a metà', 'lezioni a metà') : ''; };
    let cambi = o.prima ? cambio(o.prima) : '';
    /** Fra dentro e oltre: non si sa ancora se entra tutto. Le ore di troppo di una materia restano un fatto; con una materia sola sono il totale. */
    const limite = () => SceltaArgomenti.misura(c.min, disp) === 'limite', troppo = (m: string) => mm[1] || !limite() ? oltre(m) : 0;
    const resta = (r: number) => (r < 2 ? 'Resta ' : 'Restano ') + quante(r), quanto = (m: string) => troppo(m) ? oreIt(oltre(m)) + ' di troppo' : oreIt(min(m)) + ' su ' + quante(q(m));
    const vivo = <T extends HTMLElement>(el: T, f: (el: T) => void): T => { f(el); agg.push([el, () => f(el)]); return el; };
    /** Un testo che segue i conti: arancione se dice che qualcosa è di troppo. */
    const dice = (tag: string, f: () => [string, unknown?], attr?: Record<string, unknown>) => vivo(h(tag, attr), e => { const [t, tr] = f(); if (e.textContent !== t) e.textContent = t; e.classList.toggle('tr', !!tr); });
    const esce = (x: EsitoScelta) => [x.nonEntrati[0] && x.nonEntrati.length + (x.nonEntrati[1] ? ' non entrano' : ' non entra'), x.inParte[0] && x.inParte.length + ' solo in parte'].filter(Boolean).join(', ');
    const segna = (e: HTMLElement, v: boolean | 'mixed') => e.setAttribute('aria-checked', String(v));
    const accesa = (e: HTMLElement, si: boolean) => { e.classList.toggle('attivo', si); e.setAttribute('aria-pressed', String(si)); }, premi = (cl: string, t: string, f: () => void, no: () => boolean, attr: Record<string, unknown> = {}) => vivo(tasto(cl, f, attr, t), e => { (e as HTMLButtonElement).disabled = no(); });
    function dipingi(): void { agg = agg.filter(([e]) => e.isConnected); for (const [, f] of agg) f(); }
    function aggiorna(): void { conta(); dipingi(); }
    /** A dito fermo il conto intero prende il posto del «circa»; il piede tiene la sua altezza. Il lettore di schermo sente il conto solo qui, non a ogni tocco. */
    function aFermo(): void {
      const g = ++giro; vero = null; voce.textContent = conto.style.minHeight = '';
      setTimeout(async () => { const vivo = () => g === giro && !fine && !fermo; if (!vivo()) return;
        const e = c.n && !resto() ? await o.prova(scelti, quote, vivo).catch(() => null) : null; if (!vivo()) return;
        if (e) { vero = e; conto.style.minHeight = getComputedStyle(conto).height; dipingi(); } voce.textContent = [...conto.children].map(x => x.textContent).join('. '); }, 300);
    }
    /** Chi si vede: si decide quando cambia il filtro o la ricerca, non a ogni tocco, così una riga non sparisce sotto il dito. */
    function filtra(): void { const t = norm(cerca.trim()); vis = filtro === 'Tutti' && !t ? null : new Set(righe.filter(a => (filtro === 'Tutti' || dentro(a) === (filtro === 'Dentro')) && norm(a.titolo + ' ' + a.capitolo).includes(t)).map(a => a.id)); disegnaElenco(); }
    /** Un cambio di molti argomenti o delle ore: si dice, con «Annulla», che sparisce al tocco dopo (se no riporterebbe indietro anche quello). */
    const zitto = () => { chiudiAvviso(detto); detto = cambi = ''; };
    function fai(f: () => string | void, tutto = true): void { if (fermo) return; zitto(); const era = [scelti, quote, prop] as const; scelti = new Set(scelti); const t = f(); toccato = true;
      if (t) avviso(detto = t, 8000, undefined, [{ testo: 'Annulla', fn: () => { if (fermo) return; [scelti, quote, prop] = era; filtra(); aggiorna(); } }]); if (tutto) filtra(); aggiorna(); }
    const metti = (l: ArgomentoS[]) => fai(() => { l.forEach(a => scelti.add(a.id)); return 'Aggiunti: ' + arg(l.length) + '.'; });
    const dividi = (...x: [string, number][]) => { prop = quote = new Map([...quote, ...x]); };
    const inCorso = () => vuole !== ore || taglia !== taglio, ripassi = () => o.tagli.find(x => x.g === taglia)!;
    /** Una richiesta alla volta, ore o ripassi: `calcola` usa le ore dell'ultimo conto finito. */
    async function cambiaOre(di: number, g = taglia): Promise<void> {
      if (fermo && !inCorso()) return; zitto(); vuole += di; taglia = g; toccato = true; aggiorna(); if (fermo) return; fermo = true; const era = quote;
      try { while (inCorso() && !fine) { const v = vuole, t = taglia, x = await (t !== taglio ? o.conTaglio(t, prop) : o.conOre(v, prop)); ({ righe, disp, quote, proposta } = x); if (t !== taglio) taglio = t; else ore = v; } }
      catch (_) { vuole = ore; taglia = taglio; avviso(GUASTO); }
      fermo = false; cambi = cambio(era); if (!fine) { filtra(); aggiorna(); }
    }
    function argomento(a: ArgomentoS): HTMLElement {
      return vivo(tasto('.sa-r.sa-a', () => fai(() => { if (!scelti.delete(a.id)) scelti.add(a.id); else if (a.lezioneFatta) return `Tolto «${a.titolo}»: la lezione l’hai già fatta, restava solo il quiz.`; }, false), { role: 'checkbox' }, h('span.sa-q', null, segnoSpunta()),
        h('span', null, a.titolo, a.lezioneFatta ? h('small', null, 'Lezione fatta, resta il quiz') : a.iniziato ? h('small', null, 'Iniziato') : a.errori ? h('small', null, 'Legato ai tuoi errori') : null), h('small', null, oreIt(a.minuti))), e => segna(e, scelti.has(a.id)));
    }
    function capitolo(g: ReturnType<typeof SceltaArgomenti.gruppi>[0]): HTMLElement | null {
      const l = g.righe.filter(a => !vis || vis.has(a.id)), k = g.materia + '|' + g.capitolo, t = g.capitolo || 'Argomenti', box = h('div'), si = () => g.righe.filter(a => scelti.has(a.id)); if (!l[0]) return null;
      const apre = () => { const su = !!vis || aperti.has(k); ap.setAttribute('aria-expanded', String(su)); svuota(box); if (su) box.append(...l.map(argomento)); };
      const ap = tasto('.sa-r.sa-ap', () => { if (vis) return; if (!aperti.delete(k)) aperti.add(k); apre(); }, {}, h('span', null, h('b', null, t), dice('small', () => { const s = si(); return [s[0] && q(g.materia) ? `${s.length} su ${g.righe.length} dentro, ${oreIt(s.reduce((x, a) => x + a.minuti, 0))}` : arg(g.righe.length) + ', ' + oreIt(g.min)]; })), icona('dx', 18));
      apre();
      // togliendo un capitolo, chi ha già la lezione resta: si toglie solo apposta
      return h('div.sa-k', null, h('div.sa-r', { style: { gap: 0 } }, vivo(tasto('.sa-sp', () => fai(() => { const s = si(), via = s.length === g.righe.length, lz = g.righe.filter(a => a.lezioneFatta);
        for (const a of g.righe) if (!via) scelti.add(a.id); else if (!a.lezioneFatta) scelti.delete(a.id);
        return via ? lz[0] ? 'Capitolo tolto' + aMeta(s) + '. Resta chi ha già la lezione fatta: ' + nomi(lz) : 'Tolti: ' + arg(s.length) + aMeta(s) + '.' : 'Aggiunti: ' + arg(g.righe.length - s.length) + '.'; }, false),
        { role: 'checkbox', 'aria-label': 'Tutto il capitolo ' + t }, h('span.sa-q', null, segnoSpunta())), e => { const n = si().length; segna(e, n === g.righe.length || (n ? 'mixed' : false)); }), ap), box);
    }
    /** Le ore che mancano a una materia si prendono da quella che ne ha di più libere. */
    const sposta = (m: string) => vivo(h('div'), e => { svuota(e); const y = Math.ceil(oltre(m) / 30) / 2, lib = (x: string) => q(x) * 60 - min(x), da = mm.filter(x => x !== m && lib(x) >= y * 60).sort((a, b) => lib(b) - lib(a))[0];
      if (y && da) e.append(testo(`Sposta qui ${quante(y)} da ${nomeMateria(da)}`, () => fai(() => { const era = quote; dividi([m, q(m) + y], [da, q(da) - y]); return cambio(era) + '.'; }))); });
    function disegnaElenco(): void {
      const tutte = !!cerca.trim() || mm.length < 3 && innerWidth > 759, vede = tutte ? mm : [mat], gg = SceltaArgomenti.gruppi(righe), nuovo = h('div', null,
        tutte || !mm[1] ? null : h('div.segmenti.sa-mm', { role: 'group', 'aria-label': 'Materia', style: { marginBottom: '8px' } },
          mm.map(m => vivo(tasto('', () => { mat = m; disegnaElenco(); }, {}, seme(m), dice('small', () => [quanto(m), troppo(m)])), e => accesa(e, m === mat)))),
        h('div.sa-g', null, vede.map(m => { const l = gg.filter(g => g.materia === m).map(capitolo).filter(Boolean);
          return h('section', { 'aria-label': nomeMateria(m) }, tutte ? h('div.sa-r.sa-w', null, h('h3', null, seme(m)), dice('small', () => [quanto(m), troppo(m)])) : null, sposta(m), l[0] ? l : h('p.tenue', null, 'Nessun argomento con questo filtro.')); })));
      elenco.replaceWith(nuovo); elenco = nuovo;
    }
    /** Una pagina nuova: titolo in cima, che scorre con il resto, e il piede fisso. */
    function pagina(t: string, su: () => void, altro: Node | null, dentro: Figlio[], giu: Figlio[]): void {
      const tit = titoloModale(t); svuota(corpo); svuota(piede); corpo.append(h('div.sa-r', null, tasto('.btn-ico', su, { 'aria-label': 'Indietro' }, icona('sx')), tit, altro)); aggiungi(corpo, dentro); aggiungi(piede, giu); d.setAttribute('aria-labelledby', tit.id); corpo.scrollTop = 0; tit.focus({ preventScroll: true });
    }
    function scegli(): void {
      secondo = false; agg = []; elenco = h('div'); conta();
      const errori = righe.some(a => a.errori), avanti = premi('.btn', 'Avanti', () => void calcola(), () => fermo || !c.n || !!resto()), pari = () => SceltaArgomenti.riparti(tot(), mm),
        campo = h('input', { type: 'search', placeholder: 'Cerca un argomento', 'aria-label': 'Cerca un argomento', value: cerca, oninput: () => { cerca = campo.value; filtra(); } }) as HTMLInputElement;
      pagina('Scegli tu gli argomenti', () => void esci(), tendina('⋯', () => [
        { testo: 'Torna alla proposta', azione: () => fai(() => { proposta = SceltaArgomenti.proposta(righe, disp, new Map([...quote].map(([m, x]) => [m, x * 60]))); scelti = new Set([...proposta, ...righe.filter(a => !studia(a) && scelti.has(a.id)).map(a => a.id)]); return 'Rimessa la proposta.'; }) },
        { testo: 'Togli tutti', azione: () => fai(() => { const t = aMeta(righe.filter(dentro)); scelti.clear(); return 'Tolti tutti gli argomenti' + t + '.'; }) }], 'Altre azioni'), [
        h('p', null, o.salvata ? 'È la tua scelta di prima: correggila.' : `Una proposta, correggila: prima gli iniziati, ${errori ? 'poi i legati ai tuoi errori, ' : ''}poi i più brevi.`, ' Il piano cambia solo quando confermi.'),
        vivo(h('div'), e => { const l = righe.filter(a => a.iniziato && studia(a) && !proposta.has(a.id) && !scelti.has(a.id)), uno = l.length === 1; svuota(e); if (l[0]) e.append(h('div.sa-av', null, h('p', null, (uno ? 'Un argomento iniziato non sta' : l.length + ' argomenti iniziati non stanno') + ' nella proposta: ' + nomi(l)), testo(uno ? 'Aggiungilo' : 'Aggiungili', () => metti(l)))); }),
        h('div.sa-g', null, h('section', null, h('h3', null, 'Quante ore riesci a studiare davvero?'),
          h('div.sa-r.sa-n', { style: { margin: '8px 0' } }, premi('.btn-ico', '−', () => void cambiaOre(-1), () => vuole < 1.5, { 'aria-label': 'Un’ora in meno' }),
            dice('span.sa-ore', () => [scriviNumero(vuole) + (vuole === 1 ? ' ora' : ' ore') + ' al giorno'], { role: 'status' }), premi('.btn-ico', '+', () => void cambiaOre(1), () => vuole > 13, { 'aria-label': 'Un’ora in più' })),
          dice('small', () => [inCorso() ? 'Sto calcolando…' : `Fino all’esame sono circa ${quante(tot())} per gli argomenti: contano solo gli spazi liberi del calendario, senza le pause e gli ultimi giorni.`]), o.media7 ? h('small', null, `Negli ultimi 7 giorni l’app ha misurato in media ${scriviNumero(o.media7)} ore al giorno.`) : null,
          h('label.sa-r.sa-t', null, 'Ripassi', vivo(h('select', { onchange: (e: Event) => void cambiaOre(0, +(e.target as HTMLSelectElement).value) }, o.tagli.map(x => h('option', { value: x.g }, x.nome))), e => { (e as HTMLSelectElement).value = String(taglia); })), dice('small', () => [ripassi().testo])),
        mm.length > 1 ? h('section', null, h('div.sa-r.sa-w', null, h('h3', null, 'Come le dividi'), dice('small', () => { const r = resto(); return r < 0 ? [quante(-r) + ' di troppo', 1] : [r ? resta(r) : 'Tutte divise']; }, { role: 'status' })),
          dice('small', () => [cambi && 'Cambiano: ' + cambi + '.'], { role: 'status' }), mm.map(m => {
          const i = vivo(h('input', { inputMode: 'decimal', maxLength: 5, autocomplete: 'off', 'aria-label': 'Ore per ' + nomeMateria(m),
            onfocus: () => i.select(), onblur: () => { i.value = scriviNumero(q(m)); }, oninput: () => { scrive = true; fai(() => dividi([m, Math.round((parseFloat(i.value.replace(/[^\d,.]/g, '').replace(',', '.')) || 0) * 2) / 2]), false); scrive = false; } }) as HTMLInputElement, e => { if (!scrive) e.value = scriviNumero(q(m)); });   // mentre si scrive il campo non si tocca
          // un'ora alla volta; mezz'ora se è ciò che manca o che avanza
          const passo = (n: number, t: string) => premi('.btn-ico', n < 0 ? '−' : '+', () => fai(() => dividi([m, Math.max(0, q(m) + (resto() === n / 2 ? n / 2 : n))]), false), () => n < 0 && !q(m), { 'aria-label': t + ' a ' + nomeMateria(m) });
          return h('div.sa-r.sa-n', { role: 'group', 'aria-label': nomeMateria(m), style: { minHeight: '52px' } }, h('span', null, seme(m), dice('small', () => [q(m) ? '' : 'Con 0 ore i suoi argomenti non entrano'])), passo(-1, 'Meno ore'), h('label', null, i, dice('span', () => [q(m) && q(m) <= 1 ? ' ora' : ' ore'])), passo(1, 'Più ore')); }),
          vivo(testo('Dividi in parti uguali', () => fai(() => { const era = quote; prop = quote = pari(); return cambio(era) + '.'; })), e => { const p = pari(); e.hidden = mm.every(m => q(m) === p.get(m)); })) : null),
        h('div.sa-g', null, campo, h('div.segmenti', { role: 'group', 'aria-label': 'Quali argomenti vedere' }, ['Tutti', 'Dentro', 'Fuori'].map(f => vivo(tasto('', () => { filtro = f; filtra(); dipingi(); }, {}), e => { e.textContent = f + ' ' + (f === 'Tutti' ? righe.length : f === 'Dentro' ? c.n : righe.length - c.n); accesa(e, f === filtro); })))),
        elenco, h('small', null, 'Gli argomenti già finiti non sono in elenco e non cambiano.')],
      [vivo(h('div', { 'aria-hidden': 'true', style: { marginBottom: '8px' } }), e => {
         const t = tot() * 60; e.replaceChildren(barra(Math.min(c.min, t), t, !limite() && mm.some(oltre) ? 'var(--sem-arancio)' : undefined)); }),
      h('div.sa-r.sa-w', null, conto = h('p', null, dice('span', () => [vero ? esce(vero) ? `Entrano ${oreIt(vero.messi)} su ${oreIt(c.min)} scelte` : 'Entrano tutti: ' + oreIt(vero.messi) : `Hai circa ${quante(tot())}, ne hai scelte ${Math.round(c.min / 60)}`]),
        dice('small', () => { const r = resto(), l = mm.filter(oltre);
          return vero && esce(vero) ? [esce(vero), 1] : vero ? [arg(c.n) + ' su ' + righe.length] : r ? [r < 0 ? `Hai diviso ${quante(tot() - r)}: togline ${scriviNumero(-r)} per andare avanti` : resta(r) + ' da dividere per andare avanti', 1]
            : limite() ? ['Sei al limite: con «Avanti» vedi se entra tutto.']
            : l[0] ? [(l.length > 2 ? l.length + ' materie' : l.map(nomeMateria).join(' e ')) + ': ' + oreIt(l.reduce((t, m) => t + oltre(m), 0)) + ' di troppo', 1] : [arg(c.n) + ' su ' + righe.length]; })), avanti), voce]);
      filtra();
    }
    async function calcola(): Promise<void> {
      if (fermo) return; fermo = true; chiudiAvviso(GUASTO); chiudiAvviso(detto); giro++; const b = piede.querySelector('.btn') as HTMLButtonElement; b.textContent = 'Sto calcolando…'; b.disabled = true;
      try { const e = await o.calcola(scelti, quote); fermo = false; if (!fine) riepilogo(e); } catch (_) { fermo = false; if (fine) return; avviso(GUASTO); scegli(); }
    }
    /** «Prima di confermare»: i nomi, non solo i numeri. */
    function riepilogo(x: EsitoScelta): void {
      secondo = true; agg = []; const manca = new Map(x.inParte.map(a => [a.id, a])), mie = righe.filter(dentro), no = mie.filter(a => x.nonEntrati.includes(a.id)), parte = mie.filter(a => manca.has(a.id)).sort((a, b) => +manca.get(b.id)!.lezione - +manca.get(a.id)!.lezione), si = mie.filter(a => !no.includes(a) && !parte.includes(a)),
        fuori = righe.filter(a => studia(a) && !scelti.has(a.id)), lz = fuori.filter(a => a.lezioneFatta), uno = lz.length === 1, prima = new Map(SceltaArgomenti.mancanti(righe, scelti).map(a => [a.id, a.prereq]));
      const nota = (a: ArgomentoS) => [no.includes(a) && oreIt(a.minuti), manca.has(a.id) ? `resta fuori ${manca.get(a.id)!.lezione ? 'un pezzo della lezione' : 'il quiz'}, ${oreIt(manca.get(a.id)!.mancano)}` : a.lezioneFatta && 'resta il quiz', a.iniziato && 'iniziato', prima.has(a.id) && 'prima servirebbe ' + prima.get(a.id)!.join(', ')].filter(Boolean).join('; ');
      const lista = <T extends { materia: string }>(t: string, s: string, l: T[], open: boolean, righi: (k: T[]) => Figlio) => h('details.sa-k', { open }, h('summary.sa-r', null, h('strong', null, String(l.length)), h('span', null, h('b', null, t), h('small', null, s)), icona('dx', 18)),
        h('div.sa-l', null, mm.map(m => { const k = l.filter(a => a.materia === m); return k[0] ? [h('b', null, seme(m), ', ', String(k.length)), righi(k)] : null; })));
      const elenca = (k: ArgomentoS[]) => SceltaArgomenti.gruppi(k).map(g => h('p', null, h('small', null, g.capitolo), g.righe.map(a => a.titolo + (nota(a) ? ` (${nota(a)})` : '')).join('\u00a0· ')));
      const corte = x.prove.filter(p => p.min).length, senza = x.prove.length - corte, poco = (p: EsitoScelta['prove'][0]) => p.min * 2 < p.era;
      const piu = x.servono - x.disp, ok = tasto('.btn', () => { if (fermo) return; fermo = true; void o.conferma().then(s => { fermo = false; if (s && !fine) chiudi(); }, () => { fermo = false; avviso('Non è riuscito. Riprova.'); }); }, {}, 'Conferma');
      pagina('Prima di confermare', scegli, null, [h('p', null, 'Guarda i nomi: il piano cambia quando tocchi «Conferma».'),
        h('div.sa-r', null, h('span', null, 'Ripassi: ' + ripassi().nome, h('small', null, ripassi().testo)), testo('Cambia', () => { scegli(); const s = corpo.querySelector('select')!; s.scrollIntoView({ block: 'center' }); s.focus({ preventScroll: true }); })),
        // prima di tutto le prove: chi resta senza simulazione deve vederlo subito
        x.prove[0] ? lista('Simulazioni e revisioni', [senza && senza + ' senza posto', corte && corte + ' più ' + (corte > 1 ? 'corte' : 'corta')].filter(Boolean).join(', '), x.prove, x.prove.length < 7 || x.prove.some(poco), k => k.map(p => h(poco(p) ? 'p.tr' : 'p', null,
          `${p.nome}, ${dataBreve(daYmd(p.data))}: ${p.min ? p.min + ' minuti invece di ' + p.era + (poco(p) ? ', meno della metà' : '') : 'senza posto'}`))) : null,
        lz[0] ? h('div.sa-av', null, h('p', null, (uno ? 'Un argomento fuori ha' : lz.length + ' argomenti fuori hanno') + ' già la lezione fatta, resta solo il quiz: ' + nomi(lz)), testo(uno ? 'Rimettilo dentro' : 'Rimettili dentro', () => { scegli(); metti(lz); void calcola(); })) : null,
        x.avvisi.map(t => h('p', null, t)), mm.filter(m => !q(m)).map(m => { const n = righe.filter(a => a.materia === m).length; return h('p', null, h('b', null, nomeMateria(m)), ` ha 0 ore: ${n === 1 ? 'il suo argomento non entra' : `i suoi ${n} argomenti non entrano`}. Le sue simulazioni e revisioni restano in calendario.`); }),
        h('div.sa-g', null, no[0] ? lista('Scelti ma non entrano', piu > 0 ? 'Servono circa ' + oreIt(piu) + ' in più' : 'Non trovano posto nel calendario', no, true, elenca) : null,
          parte[0] ? lista('Entrano solo in parte', 'Restano fuori circa ' + oreIt(parte.reduce((t, a) => t + manca.get(a.id)!.mancano, 0)), parte, true, elenca) : null,
          lista('Dentro', oreIt(x.messi) + (parte[0] ? ', con le parti che entrano' : ''), si, false, elenca), lista('Fuori', 'Li ritrovi in «Ricalcola» quando vuoi', fuori, false, elenca))],
      [h('div.sa-r', null, tasto('.btn.neutro', scegli, {}, 'Correggi'), ok)]);
    }
    const chiudi = () => { fine = true; zitto(); m.chiudi(); }, via = () => { if (!fine) { chiudi(); o.chiusa(); } };
    async function esci(): Promise<void> { if (!toccato || await chiedi('Uscire senza confermare?', [{ testo: 'Esci', valore: 'si', pericolo: true }], 'Le scelte fatte qui si perdono, il piano resta com’è.')) via(); }
    unico(d, 'scelta', via); const m = modale(d, () => secondo ? scegli() : void esci()); scegli();
  }
  return { apri };
})();
