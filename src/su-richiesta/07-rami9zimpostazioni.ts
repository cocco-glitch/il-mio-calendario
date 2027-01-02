// 07-rami9zimpostazioni.ts — N59 (26/12/2026, sì dell'utente allo schizzo): le Impostazioni nel layout a rami. Chunk impostazioni-rami.js, chiesto da rami.js al primo ingresso.
// Non rifà nessun comando: costruisce le pagine di oggi con vistaAltro() e ne SPOSTA le righe vive, coi loro gestori, nel ramo giusto. Così salvataggi, «Dati e copie» ed «Esci» restano
// scritti una volta sola. Una riga che qui nessuno conosce finisce in fondo al suo ramo: non sparisce. Tabella dov'era → dove va: docs/scouting/un-solo-cervello/23-impostazioni.md
const RamiImpostazioni = (() => {
  const { blocco, via, vaiA, apri } = RamiPezzi, largo = () => matchMedia('(min-width: 760px)').matches;
  const STILI = `
:root:has(.rm-im) .testata { flex-wrap: wrap; } :root:has(.rm-im) .testata-tit { min-width: auto; } :root:has(.rm-im) .rm-su h1 { overflow-wrap: normal; hyphens: manual; } .rm:has(> .rm-im) > .rm-avi { display: none; } .rm-im, .rm-im > div { display: flex; flex-direction: column; gap: 12px; min-width: 0; }
.rm-tema { position: relative; z-index: 1; display: grid !important; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 4px !important; padding: 4px; border-radius: 16px; background: var(--sup); box-shadow: 0 0 0 2px var(--accento); }
.rm-tema button { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 4px; min-height: 64px; border-radius: 12px; font-size: min(var(--t-1), 17px); font-weight: 500; color: var(--tenue); } .rm-tema [aria-checked=true] { background: var(--accento); color: var(--su-accento); }
.rm-im .rm-b { background: var(--sup); box-shadow: var(--ombra); min-height: 104px; } .rm-im .rm-b.tratteggio { background: none; box-shadow: none; } .rm-im .rm-b.scelto { box-shadow: 0 0 0 2px var(--accento); }
.rm-im .rm-k { display: flex; align-items: center; gap: 6px; } .rm-im .rm-k .ico { flex: none; color: var(--accento-testo); } .rm-im .rm-radici::after { content: ""; position: absolute; left: 50%; top: -22px; height: 12px; margin-left: -1px; border-left: 2px solid var(--filo); }
.rm-it { color: var(--tenue); overflow-wrap:anywhere; } .rm-it h2 { margin: 0 0 2px; font: 500 min(var(--t-4), 28px) / 1.15 var(--font-tit); } .rm-it h2:focus { outline: 0; } .rm-it small { font-size: var(--t-1); }
.rm-il { border-radius: 16px; background: var(--sup); box-shadow: var(--ombra); overflow: hidden; } .rm-il:empty { display: none !important; } .rm-im .rm-il { gap: 0; }
.rm-il > * { margin: 0; border: 0; border-radius: 0; } .rm-il > :not(input) ~ :not(input, #x) { border-top: 1px solid var(--linea); } .rm-il > :is(.riga, .widget-riga, .rm-rg) { min-height: 60px; padding: 8px 14px; gap: 12px; background: none; box-shadow: none; }
.rm-il :is(.riga-eti, .nome) { flex: 1; min-width: 0; color: inherit; font-weight: 500; overflow-wrap:anywhere; } .rm-il .riga-campo { flex: none; max-width: 62%; min-width: 0; } .rm-il .ico:first-child { color: var(--accento-testo); } .rm-il .per :is(b, .ico) { color: var(--rosso); }
.rm-il > :is(.tenue, .bottoni, .chips, .cat-voce, ol) { padding: 10px 14px; } .rm-im :is(select, input:not([type=checkbox])) { min-height: 44px; } .rm-il > ol { padding-left: 32px !important; } .rm-il .interruttore input { inset: -8px 0; height: 44px; }
.rm-il > .rm-tasti { display: contents; } .rm-il .rm-tasti > button { width: 100%; min-height: 60px; padding: 8px 14px; justify-content: flex-start; text-align: left; border: 0; border-radius: 0; background: none; color: inherit; box-shadow: none; font-weight: 500; } .rm-il .rm-tasti > button ~ button, .rm-il > * ~ .rm-tasti > button { border-top: 1px solid var(--linea); }
.rm-ps { display: flex; align-items: center; border-radius: 12px; background: var(--sup2); } .rm-ps button { flex: none; width: 44px; height: 44px; display: grid; place-items: center; font-size: 20px; font-weight: 500; border-radius: 12px; }
.rm-im .rm-ps :is(output, input) { width: 2.2em; min-width: 44px; min-height: 44px; padding: 0; border: 0; background: none; text-align: center; font-weight: 500; } .rm-im .rm-ps output { width: 4.4em; min-height: 0; line-height: 1.2; } .rm-ps .dopo { margin: 0 2px 0 0; }
.rm-il .riga:has([aria-label^=Modello]) { flex-wrap: wrap; padding-bottom: 12px; } .rm-il .riga-campo:has([aria-label^=Modello]) { max-width: none; flex: 1 0 100%; } .rm-il [aria-label^=Modello] { width: 100%; }
.rm-acc { padding: 10px 14px; } .rm-acc > div { display: grid; grid-template-columns: repeat(8, minmax(0, 1fr)); } .rm-acc button { height: 44px; display: grid; place-items: center; } .rm-acc i { width: 28px; height: 28px; display: grid; place-items: center; border-radius: 50%; color: #fff; } .rm-acc [aria-checked=true] i { box-shadow: 0 0 0 2px var(--sup), 0 0 0 4px var(--testo); }
.rm-ib { padding: 14px; border-radius: 16px; background: var(--sup); box-shadow: var(--ombra); } .rm-im .rm-ib { gap: 8px; } .rm-ib b { font-weight: 600; } .rm-ib :is(small, .tenue) { color: var(--tenue); font-size: var(--t-1); } .rm-im details:is(.chiave-claude, .chiavi-gratuite) { margin: 0; padding: 0; border: 0; } .rm-im details:is(.chiave-claude, .chiavi-gratuite) > summary { display: none; }
.rm-im > div { container-type: inline-size; } .rm-ib summary { padding-block: 12px; } @container (max-width: 15.5em) { .rm-im .rm-radici button { font-size: 11.5px; } .rm-tema button { font-size: 12px; } }
@container (max-width: 18em) { .rm-im .rm-apri { padding: 12px 10px; } .rm-im .rm-k { flex-wrap: wrap; } .rm-im .rm-b b { font-size: 15px; } }
@container (max-width: 17em) { .rm-il > :is(.riga, .widget-riga) { flex-wrap: wrap; } .rm-il .riga-eti { min-width: 100%; } .rm-il .riga-campo { max-width: 100%; margin-left: auto; } } @container (max-width: 27em) { .rm-acc > div { grid-template-columns: repeat(4, minmax(0, 1fr)); } }
@media (min-width: 760px) { .rm:has(> .rm-im) { max-width: 1080px; } .rm-im.rm-du { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 24px; align-items: start; } .rm-im > .rm-dx { padding: 16px; border-radius: 20px; background: var(--sup2); } .rm-dx .rm-ps { background: var(--bg); } }`;

  // ---------- le pagine di oggi ----------
  /** Una pagina di vistaAltro() e i modi per staccarne i pezzi. Ciò che nessuno prende resta in `p`. */
  function oggi59(sez: string | null) {
    const prima = UI.altroSez; UI.altroSez = sez; let p: HTMLElement; try { p = vistaAltro(); } finally { UI.altroSez = prima; }
    // le categorie coi loro fogli, come nella pagina di oggi (07-setpilota.ts)
    if (sez === 'calendario' && typeof SetPilota !== 'undefined') { UI.altroSez = sez; try { SetPilota.disegna(h('main', null, p)); } finally { UI.altroSez = prima; } }
    const righe = () => [...p.querySelectorAll<HTMLElement>('.riga, .widget-riga')], nome = (e: Element) => (e.querySelector('.riga-eti, .nome')?.textContent || '').trim();
    return { p, righe, nome, uno: (q: string) => p.querySelector<HTMLElement>(q), con: (q: string) => righe().filter(e => e.querySelector(q)), nota: (t: RegExp) => [...p.querySelectorAll('.tenue')].find(x => t.test(x.textContent || '')),
      r: (inizio: string, con = '*') => righe().find(e => nome(e).startsWith(inizio) && e.querySelector(con)) || null,
      tasto: (t: string) => [...p.querySelectorAll<HTMLElement>('button')].find(b => (b.getAttribute('aria-label') || b.textContent || '').startsWith(t)) || null };
  }
  /** Promemoria di oggi e scaduti, solo se Calendario non è nella barra; se c'è, -1. */
  const fuori = () => (imp().tabNascoste || []).includes('cal') ? rami()!.quanti() : -1;
  type Oggi59 = ReturnType<typeof oggi59>;
  const cambia = (e: Element) => e.dispatchEvent(new Event('change', { bubbles: true })), salva = (m: Partial<Impostazioni>) => { Stato.salva({ ...imp(), ...m }); applicaTema(); disegna(); };

  // ---------- righe ----------
  /** Una riga che apre qualcosa. */
  const va = (ic: string, t: string, s: string, f: () => void, cl = '') => h('button.rm-rg' + cl, { type: 'button', onclick: f }, icona(ic, 20), h('span', null, h('b', null, t), s ? h('small', null, s) : null), icona('dx', 18));
  const giu = (id: string, ic: string, s: string) => va(ic, LIV[id].t, s, apri(id));
  /** Il comando di oggi con l'aspetto di una riga: il tocco arriva al suo pulsante. */
  const tocca = (b: HTMLElement | null, ic: string, t: string, s = '', cl = '') => b && va(ic, t, s, () => b.click(), cl);
  /** Meno e più attorno al campo di oggi (numero o elenco): cambiano il campo e gli dicono «cambiato», come se l'avesse fatto la persona. */
  function passi(r: HTMLElement | null, t: string, passo = 1): HTMLElement | null {
    const c = r?.querySelector<HTMLInputElement | HTMLSelectElement>('select, input'); if (!r || !c) return r;
    const lista = c instanceof HTMLSelectElement, dopo = r.querySelector('.dopo'), dice = h('output', null, lista ? c.selectedOptions[0]?.textContent || Math.round((imp().scala || 1) * 100) + '%' : ''); r.querySelector('.riga-eti')!.textContent = t; if (!lista) c.setAttribute('aria-label', t);
    const muovi = (v: number) => { if (c instanceof HTMLSelectElement) c.selectedIndex = Math.max(0, Math.min(c.length - 1, (c.selectedIndex < 0 ? 1 : c.selectedIndex) + v));
      else c.value = scriviNumero(Math.max(Number(c.min) || 0, Math.min(Number(c.max) || 1e6, Math.round((leggiNumero(c.value) + v * passo) * 100) / 100))); cambia(c); };
    const b = (s: string, eti: string, v: number) => h('button', { type: 'button', 'aria-label': t + ': ' + eti, onclick: (e: Event) => { e.preventDefault(); muovi(v); } }, s);
    if (lista) c.hidden = true;
    const n = h('div.riga', null, h('span.riga-eti', null, t), h('span.riga-campo', null, h('span.rm-ps', null, b('−', 'meno', -1), lista ? [dice, c] : [c, dopo], b('+', 'più', 1)))); r.remove(); return n;
  }
  /** Un elenco a due voci diventa un interruttore; l'elenco di oggi resta sotto e salva lui. */
  function acceso(r: HTMLElement | null, t: string, si: string, no: string, nota = ''): HTMLElement | null {
    const c = r?.querySelector('select'); if (c) r!.remove(); return c ? rigaSi(t, c.value === si, v => { c.value = v ? si : no; cambia(c); }, t, nota || undefined) : r;
  }
  const lista = (...x: Figlio[]) => h('div.rm-il', null, x);
  const box = (...x: Figlio[]) => h('div.rm-ib', null, x);
  const stato = (t: string, s: Figlio, ...altro: Figlio[]) => box(h('div', null, h('b', null, t), h('div.tenue', null, s)), altro);
  /** Le righe che hanno già un posto in un livello di sotto, o che qui non tornano perché doppioni (Il tuo Wind, Carattere di Wind). Una riga nuova, sconosciuta, va in fondo al suo ramo. */
  const NOTE = /^(Tema|Colore acc|Suoni e|Il tuo Wind|Barra e|Metodi|Carattere|Profilo|Livello|Nuova sezione|Vecchie|Notifiche sul|Mostra titoli|Avvisi degli|Studio di|Ripasso|Esami|Silenzio|alle$|Specchio|Copia anche|Avviso dello)/;
  const sconosciute = (o: Oggi59) => o.righe().filter(e => !e.closest('#sez-materie, #sez-ai, [data-da-parte]') && !e.querySelector('[aria-label*="«"], code') && !NOTE.test(o.nome(e)));

  // ---------- livelli ----------
  /** Il motore con la chiave Claude: null se non c'è la chiave o se il suo pezzo non è arrivato. */
  const conChiave = () => typeof AiClaude !== 'undefined' && AiClaude.attiva ? AiClaude : null;
  const spesa = () => { const c = conChiave(), u = c?.uso(); return c && u?.chiamate ? c.dollari(u.dollari) : '0 $'; };
  /** Il riquadro del motore, già pronto: Claude con la chiave o, dentro Claude, il piano. null = il suo pezzo non è arrivato, resta l'avviso di oggi. */
  function motore(o: Oggi59): HTMLElement | null {
    const m = IN_ARTEFATTO ? typeof Artefatto === 'undefined' ? null : Artefatto.pannello() : typeof AiClaude === 'undefined' ? null : AiClaude.campo(IA.CLAUDE);
    if (m) o.uno('#sez-ai')!.replaceChildren(m, ...[...o.uno('#sez-ai')!.children].filter(x => x.matches('details, .gruppo'))); return m;
  }
  const seNtfy = () => !!imp().ntfy && !!imp().ntfyTopic, orario = /^(Studio di oggi|Ripasso serale|Silenzio dalle|alle)$/, tipi = ['Avvisi degli eventi', 'Studio di oggi', 'Ripasso prima', 'Esami e sim'];
  const LIV: Record<string, { t: string; s?: string; di: string; c: (o: Oggi59) => (Figlio)[] }> = {
    asp: { t: 'Aspetto', s: 'Come si vede e si sente l’app', di: 'aspetto', c: o => {
      const acc = accentoInUso(imp()), g = h('div', { role: 'radiogroup', 'aria-label': 'Colore' }, ACCENTI.map(c => h('button', { type: 'button', role: 'radio', 'aria-checked': String(c === acc), 'aria-label': NOMI_ACCENTO[c], onclick: () => salva({ accento: c }) }, h('i', { style: { background: c } }, c === acc ? segnoSpunta() : null)))); frecce(g);
      const suoni = o.tasto('Suoni e voce');
      return [lista(h('div.rm-acc', null, h('b', null, 'Colore'), h('div.tenue.piccolo', null, NOMI_ACCENTO[acc] || 'Personale'), g), passi(o.r('Dimensione testo'), 'Dimensione del testo'), acceso(o.r('Animazioni'), 'Animazioni', 'si', 'no', '«Riduci movimento» del dispositivo le spegne comunque'),
        typeof interruttoreMascotte === 'undefined' ? null : h('div.widget-riga', { onchange: () => void caricaChunk('mascotte.js', () => typeof Mascotte !== 'undefined').then(() => {
          disegna(); if (localStorage.getItem('imc-mascotte') === '0') avviso('Wind non è più nella barra. Si riaccende da Impostazioni › Aspetto.'); }, () => undefined) }, h('span.nome', null, 'Wind nella barra'), interruttoreMascotte()),
        tocca(suoni, 'altoparlante', 'Suoni e voce', suoni?.textContent || ''), giu('barra', 'modello', 'Che cosa c’è, e da dove si parte'))]; } },
    // il foglio di oggi parla della barra di prima («Oggi e Altro restano sempre», Giorno, Agenda): qui gli stessi tre valori, con i nomi di questa barra
    barra: { t: 'Barra e vista iniziale', s: 'Home resta sempre', di: 'aspetto', c: () => { const i = imp(), via = new Set(i.tabNascoste || []), v = i.vistaIniziale || 'oggi';
      const scelta = (t: string, k: 'vistaIniziale' | 'nav', l: [string, string][], ora: string) => riga(t, selettore(l, ora, function (this: HTMLSelectElement) { salva({ [k]: this.value }); }));
      return [lista(sezioniBarra().map(([s, t]) => s === 'progressi' ? null : rigaSi(t, !via.has(s), si => { if (si) via.delete(s); else via.add(s); salva({ tabNascoste: [...via] }); }, t, s === 'appunti' ? 'Dentro Studio' : undefined)),
        scelta('L’app si apre su', 'vistaIniziale', [['oggi', 'Home'], ['mese', 'Mese'], ['settimana', 'Settimana']], v === 'oggi' || v === 'settimana' ? v : 'mese'), scelta('Barra su PC', 'nav', [['auto', 'Laterale'], ['basso', 'In basso']], i.nav || 'auto'))]; } },
    studio: { t: 'Studio', s: 'Come il piano ti fa lavorare', di: 'studio', c: o => {
      const n = o.p.querySelectorAll('#sez-materie .riga').length, ai = o.uno('#sez-ai'), av = o.uno('details.personalizza'); ai?.remove(); av?.remove();
      return [lista(passi(o.r('Ripassi al giorno'), 'Ripassi al giorno', 5), passi(o.r('Soglia'), 'Soglia «da rifare»', 5), acceso(o.r('Modalità esame'), 'Modalità esame', 'auto', 'no', 'Negli ultimi 21 giorni'), tocca(o.r('Metodi')?.querySelector('button') || null, 'mappa', 'Metodi di studio', 'Scegli quali usare'),
        giu('prof', 'cervello', 'Livello, sonno, pause'), n ? giu('mat', 'cartella', plurale(n, 'materia', 'materie')) : null, giu('reg', 'quiz', 'Regole dei quiz, pacchetti'))]; } },
    prof: { t: 'Profilo', s: 'Su che cosa si regola il piano', di: 'studio', c: o => { const b = o.r('Profilo di studio')?.querySelector('button') || null, l = o.r('Livello');
      return [lista(l, l?.isConnected ? null : o.uno('.card > .riga + .tenue, .card > .tenue + .tenue'), tocca(b, 'sveglia', 'Sonno, orari e pause', b?.textContent === 'Modifica' ? 'Compilato' : 'Da compilare'), tocca(o.tasto('Riapri conf'), 'ripeti', 'Riapri configurazione iniziale'), o.uno('.card > .tenue'))]; } },
    mat: { t: 'Tipo di materia', s: 'Guida l’AI e i controlli', di: 'studio', c: o => [lista(...o.p.querySelectorAll('#sez-materie .riga'))] },
    reg: { t: 'Avanzate', s: 'Si toccano di rado', di: 'studio', c: o => { const q = o.uno('details.personalizza .card'), nuova = o.r('Nuova sezione'), vecchie = o.r('Vecchie schede'), da = o.tasto('Importa .imc'), chips = o.uno('.card > .chips'), av = o.r('Avviso dalla')?.querySelector('.riga-eti'); q?.querySelector('h2')?.remove(); if (av) av.textContent = 'Avviso se ripeti un errore';
      return [lista(...(q ? [...q.children].flatMap(x => x.matches('.gruppo') ? [...x.children] : [x]) : []).map(x => x.matches('button') ? h('div.rm-tasti', null, x) : x as HTMLElement)), lista(tocca(da, 'carica', 'Importa un pacchetto', 'File .imcpack'), chips, vecchie, nuova)]; } },
    ai: { t: 'AI', s: 'Chi risponde, e quanto spende', di: 'studio', c: o => {
      const m = motore(o), nm = MemoriaIA.tutte().reduce((a, r) => a + r.voci.length, 0), mem = giu('mem', 'cervello', nm ? plurale(nm, 'cosa', 'cose') + ' dalle tue correzioni' : 'Ancora niente'); if (IN_ARTEFATTO || !m) return [IN_ARTEFATTO ? 'Risponde Claude, dal tuo piano.' : null, m || o.uno('#sez-ai'), lista(mem)];
      const grat = giu('grat', 'ai', IA.chiave('groq') || IA.chiave('gemini') ? 'Chiave salvata' : 'Groq e Gemini'); const c = conChiave(); if (!c) return [lista(va('ai', 'Aggiungi una chiave Claude', 'Senza, funzionano calendario, ripassi e flashcard', apri('chiave')), grat, mem)];
      const quanto = m.querySelector(':scope > .riga ~ .tenue') as HTMLElement, t = o.r('Tetto di spesa'), testa = h('div'), segna = () => testa.replaceChildren(stato('Oggi hai speso ' + spesa(), quanto, h('span.rm-barra', { 'aria-hidden': 'true' }, h('i', { style: { transform: 'scaleX(' + Math.min(1, c.uso().dollari / (c.tetto() || 1e-9)).toFixed(3) + ')' } })))); segna();
      const r = passi(t, 'Tetto al giorno ($)', .1); r?.addEventListener('change', segna);
      return [testa, lista(r, giu('chiave', 'ai', 'Salvata su questo dispositivo'), o.r('Modello'), grat, mem)]; } },
    chiave: { t: 'Chiave Claude', s: 'Resta su questo dispositivo', di: 'studio', c: o => { const m = motore(o); if (m) { if (conChiave()) { ['Modello', 'Tetto di spesa'].forEach(x => o.r(x)?.remove()); m.querySelector(':scope > .riga ~ .tenue')?.remove(); } o.r('Mascotte')?.remove(); } return [box(m || o.uno('#sez-ai'))]; } },
    grat: { t: 'Chiavi gratuite', s: 'Per chi non ha una chiave Claude', di: 'studio', c: o => { const d = o.uno('.chiavi-gratuite') as HTMLDetailsElement | null; if (d) d.open = true; return [box(d)]; } },
    mem: { t: 'Che cosa ha imparato', s: 'Dalle tue correzioni e conferme', di: 'studio', c: o => [box(o.uno('.memia'), o.nota(/spiegazion[ei] salvat/i))] },
    cal: { t: 'Calendario e avvisi', s: 'Che cosa ti arriva, e dove', di: 'calendario', c: o => { const i = imp(), f = o.uno('input[accept*=".ics"]'), c = categorie(), via = c.filter(x => !x.visibile).length, n = fuori();
      return [lista(n < 0 ? null : va('task', 'Promemoria', n ? n + ' tra oggi e scaduti' : 'Niente per oggi', () => vai('task')),
        giu('avv', 'campana', i.ntfy ? 'Attivi, silenzio dalle ' + (i.ntfySilenzioDa || Notifiche.PRED.silDa) + ' alle ' + (i.ntfySilenzioA || Notifiche.PRED.silA) : 'Spenti'), giu('cat', 'cartella', c.length + (via ? ', ' + plurale(via, 'nascosta', 'nascoste') : '')), giu('goo', 'cal', IN_ARTEFATTO ? 'Solo nell’app installata' : i.gcal ? 'Copia attiva' : 'Copia spenta'),
        tocca(o.tasto('Importa .ics'), 'cal', 'Importa un calendario', 'File .ics'), tocca(o.tasto('Esporta .ics'), 'carica', 'Esporta il calendario', 'File .ics: tutto, o solo il piano'), f)]; } },
    avv: { t: 'Avvisi sul telefono', s: 'Arrivano anche ad app chiusa, con ntfy', di: 'calendario', c: o => { const k = Object.values({ promemoria: true, studio: true, sera: true, esami: true, ...imp().ntfyTipi }).filter(Boolean).length;
      return [lista(o.r('Notifiche sul telefono'), ...(seNtfy() ? [giu('cosa', 'campana', plurale(k, 'tipo', 'tipi') + ' su 4'), giu('ore', 'luna', 'Mattina ' + (imp().ntfyMattino || Notifiche.PRED.mattino) + ', sera ' + (imp().ntfySera || Notifiche.PRED.sera)), o.r('Mostra titoli'),
        imp().ntfyTitoli ? giu('priv', 'nascondi', String((imp().ntfyPrivate || []).length || 'Nessuna')) : null, giu('tel', 'telefono', 'Codice, prova, codice nuovo')] : [])), seNtfy() ? h('div', null, o.nota(/^I testi/)) : null]; } },
    cosa: { t: 'Che cosa ricevere', di: 'calendario', c: o => [lista(...tipi.map(t => o.r(t, '[type=checkbox]')))] },
    ore: { t: 'Orari e silenzio', s: 'Ciò che cade nel silenzio arriva quando finisce', di: 'calendario', c: o => [lista(...o.righe().filter(e => orario.test(o.nome(e))))] },
    priv: { t: 'Categorie private', s: 'Per queste arriva solo «Promemoria», senza titolo', di: 'calendario', c: o => [lista(...o.con('[aria-label$="privata"]'))] },
    tel: { t: 'Collega il telefono', s: 'Una volta sola', di: 'calendario', c: o => { const l = o.uno('ol'), c = o.uno('code')?.parentElement, b = o.tasto('Prova')?.parentElement; return [lista(l, c, b, b?.nextElementSibling)]; } },
    cat: { t: 'Categorie', s: 'Nome, colore, visibile o no', di: 'calendario', c: o => [lista(...o.uno('.card')!.querySelectorAll(':scope > .cat-voce, :scope > .cat-riga')), o.uno('[placeholder="+ Nuova categoria"]')] },
    goo: { t: 'Google Calendar', s: 'Copia gli eventi in un calendario a parte', di: 'calendario', c: o => { const l = o.p.lastElementChild!, n = (imp().gcalCategorie || []).length, copia = o.con('[aria-label^="Copia «"]'); copia.forEach(e => e.remove());
      l.querySelectorAll('h2, .gruppo-titolo, .bottoni').forEach(e => e.remove()); const r = [...l.children] as HTMLElement[], tutto = r.find(e => e.matches('.btn')) || null; if (tutto) r[r.indexOf(tutto)] = tocca(tutto, 'ripeti', 'Ricopia tutto ora')!;
      if (copia.length) r.splice(2, 0, giu('gcat', 'cartella', n ? n + ' su ' + copia.length : 'Tutte')); return [lista(...r.filter(e => !e.matches('.tenue'))), ...r.filter(e => e.matches('.tenue')).map(e => h('div', null, e))]; } },
    gcat: { t: 'Categorie da copiare', s: 'Nessuna scelta vale tutte', di: 'calendario', c: o => [lista(...o.con('[aria-label^="Copia «"]'))] },
    dati: { t: 'Dati e copie', s: 'Dove stanno le tue cose', di: 'dati', c: o => {
      driveVivo(o); const e = Drive.stato.sync, sync = o.tasto('Sincronizza ora'), esci = o.tasto('Esci da questo'), qui = o.tasto('Cancella i dati'), su = Drive.collegato || IN_ARTEFATTO, nota = o.uno('.sync-riga ~ .tenue'), box = spazio(o); sync?.classList.add('neutro');
      return [o.uno('[data-da-parte]')?.closest('.card'), stato(statoDrive()[0], su ? statoDrive()[1] : null, su ? h('div.bottoni', null, e === 'errore' || e === 'attesa' && !Drive.pronto ? h('button.btn', { type: 'button', onclick: () => Drive.login() }, 'Accedi') : null, sync) : [nota, o.tasto('Accedi con Google')]),
        lista(su ? giu('dri', 'nuvola', IN_ARTEFATTO ? 'Copia di Claude e connettore' : Drive.lettura ? 'Account, dispositivi, ultimo scambio' : 'Manca il permesso di lettura') : null, box.riga, box.audio, giu('bak', 'cartella', 'Esporta, importa, copie automatiche'),
          tocca(esci, 'freccia', 'Esci da questo dispositivo', 'Chiede se cancellare anche i dati da qui', '.per'), tocca(qui, 'cestino', 'Cancella i dati da qui', 'Con conferma', '.per'))]; } },
    dri: { t: 'Google Drive', di: 'dati', c: o => { const b = driveVivo(o); ['Sincronizza ora', 'Esci da questo'].forEach(t => o.tasto(t)?.remove()); return [box(b)]; } },
    spa: { t: 'Spazio sul dispositivo', di: 'dati', c: o => { const b = o.uno('[aria-live]')!; new MutationObserver(() => b.querySelector('[aria-label^="Carica le reg"]')?.closest('.widget-riga')?.remove()).observe(b, { childList: true }); return [box(b, o.nota(/^Salvataggio/))]; } },
    bak: { t: 'Copie di sicurezza', s: 'Senza chiavi AI, PDF e audio', di: 'dati', c: o => { o.tasto('Cancella i dati')?.remove(); const b = o.tasto('Esporta backup')!.parentElement!, n = b.previousElementSibling; b.className = 'rm-tasti'; return [lista(b), h('div', null, n)]; } },
  };
  const statoDrive = (): [string, string] => { const s = Drive.stato.sync, t = descrSync().testo; return s === 'spento' ? ['Google Drive non è collegato', 'I dati stanno solo su questo dispositivo'] : s === 'ok' ? ['Salvato su Google Drive', t] : s === 'incorso' ? ['Salvo su Google Drive', t] : [s === 'errore' ? 'Accedi a Google Drive' : 'Da salvare su Google Drive', t]; };
  /** La scheda di Drive di oggi si riempie dopo il disegno: col suo pezzo già qui la si chiede subito, per poterne spostare i tasti. */
  function driveVivo(o: Oggi59): HTMLElement { const b = o.uno('.sync-riga')!.nextElementSibling as HTMLElement; if (!IN_ARTEFATTO && Drive.collegato && typeof DrivePwa !== 'undefined') { const n = h('div'); DrivePwa.scheda(n); b.replaceWith(n); return n; } return b; }
  /** Lo spazio si misura dopo il disegno: la riga dice l'ultima misura e si aggiorna, l'interruttore degli audio prende il suo posto appena c'è. */
  let misura = 'Misuro…';
  function spazio(o: Oggi59) {
    const b = o.uno('[aria-live]')!, riga = giu('spa', 'telefono', misura), audio = IN_ARTEFATTO ? null : h('div.widget-riga', null, h('span.nome', null, 'Registrazioni su Drive'));
    new MutationObserver(() => { const t = b.querySelector('.piccolo')?.textContent; if (t) riga.querySelector('small')!.textContent = misura = t.replace(' concessi all\'app', ''); const i = b.querySelector('[aria-label^="Carica le reg"]')?.parentElement; if (i && audio) audio.append(i); }).observe(b, { childList: true });
    return { riga, audio };
  }

  // ---------- la mappa ----------
  function mappa(): HTMLElement {
    const i = imp(), k0 = largo() ? via()[0] || 'asp' : '', sel = (['Piccolo', 'Normale', 'Grande', 'Molto grande'] as const)[[.9, 1, 1.1, 1.25].indexOf(i.scala || 1)], e = Drive.stato.sync, err = e === 'errore', [st, ss] = statoDrive(), ai = conChiave(), alt = Rami.altro;
    const b = (id: string, ic: string, t: string, s: string, cl: string, stile?: 'tratteggio') => { const x = blocco({ id, k: LIV[id].t, t, s, f: () => vaiA([id]), stile }, cl + (id === k0 ? '.scelto' : '')); x.querySelector('.rm-k')?.prepend(icona(ic, 18)); if (id === k0) x.querySelector('.rm-apri')!.setAttribute('aria-current', 'true'); return x; };
    const tema = h('div.rm-tema', { role: 'radiogroup', 'aria-label': 'Tema' }, ([['chiaro', 'ingranaggio', 'Chiaro'], ['scuro', 'luna', 'Scuro'], ['auto', 'telefono', 'Automatico']] as const).map(([v, ic, t]) => h('button', { type: 'button', role: 'radio', 'aria-checked': String((i.tema || 'auto') === v), onclick: () => salva({ tema: v }) }, icona(ic, 20), t))); frecce(tema);
    const rad = (ic: string, t: string, f: () => void, eti?: string) => h('button', { type: 'button', onclick: f, 'aria-label': eti || null }, icona(ic, 20), t), n = Registro.errori().length;
    return h('div', null, Aggiornamento.riga(), tema,
      h('div.rm-rami', null, b('asp', 'cursori', NOMI_ACCENTO[accentoInUso(i)] || 'Colore personale', 'Testo ' + (sel || Math.round((i.scala || 1) * 100) + '%').toLowerCase(), '.sx'), b('studio', 'studio', (i.ripassoMinuti ?? 30) + ' min di ripassi', 'Ogni giorno', '.dx'),
        IN_ARTEFATTO ? b('ai', 'ai', 'Risponde Claude', 'Dal tuo piano', '.sx') : ai ? b('ai', 'ai', spesa() + ' oggi', 'Tetto ' + ai.dollari(ai.tetto()), '.sx') : b('ai', 'ai', 'Aggiungi una chiave', 'Facoltativa', '.sx'), b('cal', 'campana', i.ntfy ? 'Avvisi attivi' : 'Avvisi spenti', fuori() > 0 ? fuori() + ' da fare' : 'Sul telefono', '.dx'),
        b('dati', err ? 'avvertenza' : 'nuvola', st, ss, '.sx.solo.ultimo', err ? 'tratteggio' : undefined)),
      h('div.rm-radici', null, rad('salvagente', 'Guida', alt.guida, 'Guida: ' + alt.dove()), rad('avvertenza', 'Problemi', apriProblemi, 'Problemi tecnici (' + n + ')'), rad('ripeti', 'Versione', versione), 
        rad('annulla', 'Layout', () => { try { localStorage.removeItem('imc-rami'); } catch (_) { /* finestra senza memoria: non era acceso */ } disegna(); avviso('Layout di prima. Il nuovo si riaccende da Altro › Aspetto, in «Barra e vista iniziale».'); }, 'Layout di prima')));
  }
  const versione = () => { foglio({ titolo: 'Versione', senzaBozza: true, corpo: h('div', null, h('p', null, 'Il mio calendario, v' + VERSIONE), Aggiornamento.cerca() || h('p.tenue', null, 'Gli aggiornamenti arrivano da soli.')) }); };
  let ultima = '';
  function corpo(id: string): HTMLElement {
    RamiGiorno.stili(); if (!document.getElementById('rm-im')) { document.head.append(h('style', { id: 'rm-im' }, STILI)); matchMedia('(min-width: 760px)').addEventListener('change', () => { if (UI.scheda === 'altro') disegna(); }); }
    const L = largo(), x = id || (L ? 'asp' : ''), r = RamiPezzi.testa(), v = LIV[x], tit = v && h('h2', { tabIndex: -1 }, v.t);
    RamiPezzi.titola(r && !(L && via().length < 2) ? { t: 'Impostazioni', da: r.da } : null);   // in testata resta il nome dell'area; il nome del ramo è la scritta grigia, e chi usa VoiceOver ci arriva col fuoco
    if (id !== ultima) { ultima = id; if (id) queueMicrotask(() => document.querySelector<HTMLElement>('.rm-im h2')?.focus({ preventScroll: true })); }   // N150: il titolo che c'è adesso, non quello di questo disegno: un ridisegno subito dopo lo ha già sostituito
    const o = v && oggi59(v.di), dentro = o ? [h('div.rm-it', null, tit, v.s ? h('small', null, v.s) : null), ...v.c(o)] : []; if (o && /^(asp|studio|cal|dati)$/.test(x)) dentro.push(lista(...sconosciute(o)));
    return h('div.rm-im' + (L ? '.rm-du' : ''), null, L || !v ? mappa() : null, v ? h('div' + (L ? '.rm-dx' : ''), L ? { role: 'region', 'aria-label': v.t } : null, dentro) : null);
  }
  /** Il corpo si costruisce solo se serve: Rami.vista() chiede anche i livelli di sopra, ma ne vuole soltanto il nome. */
  const pagina = (id: string): Livello59 => { let c: HTMLElement | undefined; return { titolo: LIV[id]?.t || 'Impostazioni', blocchi: [], get corpo() { return c ||= corpo(id); } }; };
  return { nome: 'Impostazioni', vuota: () => false, radice: () => pagina(''), livello: (id: string): Livello59 | null => LIV[id] ? pagina(id) : null };
})();
