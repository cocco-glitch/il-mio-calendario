// Schizzo N122 e N121: la coda dei quiz si gestisce dalla schermata con l'anello. Dati inventati, nessuna rete, nessuna AI.
// Le regole imitano il motore vero (07-codaquiz.ts): chi è toccato per ultimo con «Fai prima» o «Riprendi» passa in testa (prioritaIl),
// poi vale l'ordine di arrivo; un argomento in corso finisce sempre il lotto iniziato.
const $ = s => document.querySelector(s), corpo = $('#corpo'), foglio = $('#foglio');
function h(t, a, ...f) { const e = document.createElement(t); for (const [k, v] of Object.entries(a || {})) { if (v === undefined || v === false || v === null) continue; if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else if (k === 'class') e.className = v; else if (k in e && typeof v !== 'string') e[k] = v; else e.setAttribute(k, v); } e.append(...f.flat().filter(x => x !== null && x !== undefined && x !== false)); return e; }
const IC = { x: '<path d="M6 6l12 12M18 6L6 18"/>', sx: '<path d="M14.5 5l-7 7 7 7"/>', giu: '<path d="M5 9l7 7 7-7"/>', piu: '<path d="M12 5v14M5 12h14"/>', spunta: '<path d="M5 12.5l4.5 4.5L19 7.5"/>', pausa: '<path d="M9 6v12M15 6v12"/>', via: '<path d="M8 5.5l10 6.5-10 6.5z"/>', su: '<path d="M12 19V9M7 13l5-5 5 5M5 4h14"/>', togli: '<path d="M5 7h14M5 12h8M5 17h8M16 15l5 5M21 15l-5 5"/>', punti: '<path d="M5.5 12h.01M12 12h.01M18.5 12h.01" stroke-width="3"/>', orologio: '<circle cx="12" cy="12" r="8"/><path d="M12 8v4.5l3 1.5"/>' };
const svg = s => { const t = document.createElement('template'); t.innerHTML = s; return t.content.firstChild; }, ico = (n, c = '') => svg(`<svg class="ico ${c}" viewBox="0 0 24 24" aria-hidden="true">${IC[n]}</svg>`);
const pl = (n, uno, piu) => n + ' ' + (n === 1 ? uno : piu), somma = (l, f) => l.reduce((s, x) => s + f(x), 0);
$('#chiudi').append(ico('x')); $('#dietro').append(ico('sx'));

// ---- dati
const ARG = [['bio', 'oggi', 'La cellula eucariote', '112–121', 12, 12], ['bio', 'oggi', 'Membrana plasmatica', '122–130', 12, 0], ['bio', 'oggi', 'Mitosi', '131–138', 12, 0], ['bio', 'oggi', 'Apoptosi', '139–144', 10, 0],
  ['fis', 'oggi', 'Moto circolare uniforme', '64–71', 10, 0], ['fis', 'oggi', 'Lavoro ed energia', '72–83', 14, 5], ['fis', 'oggi', 'Pressione nei fluidi', '84–90', 10, 0],
  ['bio', 'domani', 'Meiosi', '145–153', 12, 0], ['bio', 'domani', 'Respirazione cellulare', '154–166', 14, 0], ['bio', 'domani', 'Sintesi delle proteine', '167–178', 14, 0],
  ['fis', 'domani', 'Legge di Stevino', '91–96', 8, 0], ['fis', 'domani', 'Equazione di stato dei gas perfetti', '97–108', 12, 0],
  ['bio2', 'oggi', 'Struttura del DNA', '201–209', 10, 0], ['bio2', 'oggi', 'Replicazione del DNA', '210–219', 12, 0], ['bio2', 'domani', 'Trascrizione', '220–231', 12, 0]].map(([m, g, t, pg, n, f], i) => ({ id: 'a' + i, m, g, t, pg, n, f }));
// un gruppo è un PIANO, non una materia: il codice dell'argomento da solo non basta (due piani hanno entrambi U1, U2…)
const PIANI = { bio: ['Biologia', 'Primo parziale'], fis: ['Fisica', 'Fisica'], bio2: ['Biologia', 'Esame di febbraio'] }; let insieme = ['bio', 'fis'];
const miei = () => ARG.filter(a => insieme.includes(a.m)), gemello = k => insieme.some(x => x !== k && PIANI[x][0] === PIANI[k][0]), nome = k => PIANI[k][gemello(k) ? 1 : 0], sotto = k => gemello(k) ? PIANI[k][0] : '', uno = () => insieme.length === 1;
const GIORNI = { oggi: 'Oggi', domani: 'Domani' };
let lavori = [], arrivo = 0, tocco = 0, fine = 0, limite = '', ferma = false, pari = 1, pagina = '', battito = 0, scelti = new Set(), cosa = { quiz: true, carte: false }, quanto = '1';
// stato di un lavoro: attesa, corso, pausa, esaurito, libro (il PDF non si scarica), pronto, tolto
const perId = id => ARG.find(a => a.id === id), lavoro = id => lavori.find(l => l.id === id), aperti = () => lavori.filter(l => l.st === 'attesa' || l.st === 'corso');
function metti(id, st = 'attesa', f) { const a = perId(id), v = lavoro(id); if (v) { Object.assign(v, { st: 'attesa', n: a.n, ord: ++arrivo, prio: 0 }); return v; } const l = { ...a, n: Math.round(a.n * +quanto), f: f ?? a.f, st, ord: ++arrivo, prio: 0, lotto: 0, poi: '' }; lavori.push(l); return l; }
const inFila = () => lavori.filter(l => l.st === 'attesa').sort((a, b) => b.prio - a.prio || a.ord - b.ord);
function assegna() { if (limite || ferma) return; for (const l of inFila()) { if (lavori.filter(x => x.st === 'corso').length >= pari) break; l.st = 'corso'; l.lotto = 0; l.prio = 0; } }
function passo() {
  if (limite || pagina !== 'coda' && pagina !== 'aggiungi') return; let cambia = false;
  for (const l of lavori.filter(x => x.st === 'corso')) {
    l.lotto++; cambia = true; if (l.lotto % 5 > 2) l.f = Math.min(l.n, l.f + 1);
    if (l.f >= l.n) { l.st = 'pronto'; l.fatto = ++fine; l.poi = ''; } else if (l.poi && l.lotto % 5 === 0) { const p = l.poi; l.poi = ''; if (p === 'tolto') chiudiTolto(l); else l.st = p; }
  }
  if (cambia) { assegna(); if (pagina === 'coda') disegna(); }
}
setInterval(passo, 1400);

// ---- avviso con «Annulla»
let tAvv = 0; function avviso(testo, annulla) { clearTimeout(tAvv); const b = $('#avviso'); b.replaceChildren(h('div', {}, h('span', {}, testo), annulla && h('button', { type: 'button', onclick: () => { b.replaceChildren(); annulla(); } }, 'Annulla'))); tAvv = setTimeout(() => b.replaceChildren(), annulla ? 9000 : 5000); }

// ---- azioni su un argomento
const restano = f => f === 1 ? 'La domanda già pronta resta nel quiz' : f ? `Le ${f} domande già pronte restano nel quiz` : 'Non ha ancora domande: puoi rimetterlo quando vuoi';
const foto = l => ({ st: l.st === 'corso' ? 'attesa' : l.st, prio: l.st === 'corso' ? ++tocco : l.prio, ord: l.ord, n: l.n, poi: '' });
const chiudiTolto = l => { l.prima = l.n; l.n = l.f; l.st = 'tolto'; l.fatto = ++fine; };
function fai(l, che) {
  const prima = foto(l), torna = () => { Object.assign(l, prima); assegna(); disegna(); };
  if (che === 'prima') { l.prio = ++tocco; avviso(`«${l.t}» è il prossimo`, torna); }
  const vola = l.st === 'corso' && !limite;   // col limite nessun lotto è in volo: vale subito
  if (che === 'pausa') { if (vola) { l.poi = 'pausa'; avviso(`«${l.t}» finisce le domande iniziate, poi si ferma`); } else l.st = 'pausa'; }
  if (che === 'riprendi') { if (l.poi) l.poi = ''; else { l.st = 'attesa'; l.prio = ++tocco; } if (ferma) { ferma = false; } }
  if (che === 'libro') { riprovaLibro(l.m); return; }
  if (che === 'togli') { const f = l.f; if (vola) l.poi = 'tolto'; else chiudiTolto(l); avviso(`«${l.t}» tolto dalla coda. ${restano(f)}`, torna); }
  assegna(); disegna(); const r = document.querySelector(`[data-id="${l.id}"]`); (r || $('#titolo')).focus({ preventScroll: true });
}
function riprovaLibro(k) { for (const l of lavori) if (l.m === k && l.st === 'libro') l.st = 'attesa'; assegna(); disegna(); avviso(`Libro di ${nome(k)} scaricato: gli argomenti tornano in coda`); $('#titolo').focus({ preventScroll: true }); }
function voci(l) {
  const ultime = l.f ? restano(l.f) : restano(0), corso = l.st === 'corso', vola = corso && !limite;
  return [
    l.st === 'attesa' && inFila()[0] !== l && ['su', 'Fai prima', 'Parte appena si libera un posto', 'prima'],
    (l.st === 'attesa' || corso && !l.poi) && ['pausa', 'Metti in pausa', vola ? 'Finisce le domande iniziate, poi si ferma' : 'Gli altri vanno avanti', 'pausa'],
    (l.st === 'pausa' || l.poi === 'pausa') && ['via', 'Riprendi', l.poi ? 'Continua senza fermarsi' : 'Riparte da qui, prima degli altri', 'riprendi'],
    l.st === 'libro' && ['via', 'Riprova il libro', 'Vale per tutti gli argomenti di questo libro', 'libro'],
    l.st === 'esaurito' && ['via', 'Riprova', 'Usa altre richieste all’AI e può finire uguale', 'riprendi'],
    l.poi !== 'tolto' && ['togli', 'Togli dalla coda', ultime, 'togli']].filter(Boolean);
}
let chiudiMenu = null;
function apriMenu(l, da) {
  if (chiudiMenu) { const suo = chiudiMenu.di === l.id; chiudiMenu(); if (suo) return; }
  const m = h('div', { id: 'menu', role: 'menu', 'aria-label': l.t }, voci(l).map(([i, t, s, che]) => h('button', { type: 'button', role: 'menuitem', tabindex: '-1', onclick: () => { chiudiMenu(); fai(l, che); } }, ico(i), h('span', {}, t, h('small', {}, s)))));
  document.body.append(m); const r = da.getBoundingClientRect(), mh = m.offsetHeight, mw = m.offsetWidth, sopra = r.bottom + mh + 8 > innerHeight && r.top - mh - 8 > 0;
  m.classList.toggle('sopra', sopra); m.style.left = Math.max(16, Math.min(r.right - mw, innerWidth - mw - 16)) + scrollX + 'px'; m.style.top = (sopra ? r.top - mh - 4 : r.bottom + 4) + scrollY + 'px'; da.setAttribute('aria-expanded', 'true');
  const b = [...m.children], via = e => { if (!m.contains(e.target) && !da.contains(e.target)) chiudiMenu(); };
  m.addEventListener('keydown', e => { const i = b.indexOf(document.activeElement), d = { ArrowDown: 1, ArrowUp: -1 }[e.key]; if (d) { e.preventDefault(); b[(i + d + b.length) % b.length].focus(); } if (e.key === 'Home' || e.key === 'End') { e.preventDefault(); b[e.key === 'Home' ? 0 : b.length - 1].focus(); } if (e.key === 'Escape' || e.key === 'Tab') { e.preventDefault(); chiudiMenu(); document.querySelector(`[data-id="${l.id}"]`)?.focus(); } });
  document.addEventListener('pointerdown', via); chiudiMenu = () => { m.remove(); document.removeEventListener('pointerdown', via); document.querySelector(`[data-id="${l.id}"]`)?.setAttribute('aria-expanded', 'false'); chiudiMenu = null; if (pagina === 'coda') disegna(); }; chiudiMenu.di = l.id; b[0].focus({ preventScroll: true }); if (!sopra && r.bottom + mh + 8 > innerHeight) m.scrollIntoView({ block: 'nearest' });
}

// ---- la coda
const giro = (f, n, r, c) => (c * (1 - (n ? f / n : 0))).toFixed(1);
function segno(l) {
  if (l.st === 'pronto' || l.st === 'tolto') return h('span', { class: 'segno ok' }, ico('spunta'));
  if (limite) return h('span', { class: 'segno' }, ico('orologio')); if (l.st === 'pausa') return h('span', { class: 'segno' }, ico('pausa')); if (l.st === 'libro') return h('span', { class: 'segno' }, ico('orologio'));
  const c = 62.8; return h('span', { class: 'segno' }, svg(`<svg viewBox="0 0 26 26" aria-hidden="true"><circle cx="13" cy="13" r="10"/>${l.f ? `<circle class="pieno" cx="13" cy="13" r="10" stroke-dasharray="${c}" stroke-dashoffset="${giro(l.f, l.n, 10, c)}" transform="rotate(-90 13 13)"/>` : ''}${l.st === 'esaurito' ? '<path class="due" d="M12 7.5h2v7h-2zM12 16.5h2v2h-2z"/>' : ''}</svg>`));
}
function dice(l, primo) {
  const q = `${l.f} di ${l.n}`;
  if (l.st === 'pronto') return pl(l.f, 'domanda pronta', 'domande pronte'); if (l.st === 'tolto') return pl(l.f, 'domanda pronta', 'domande pronte') + ', tolto dalla coda';
  if (l.st === 'esaurito') return `${q}. Da queste pagine non escono altre domande valide`; if (l.st === 'pausa') return `In pausa, ${q}`; if (l.st === 'libro') return (l.f ? q : pl(l.n, 'domanda', 'domande')) + ', aspetta il libro';
  if (l.poi) return `${q}, finisco le domande iniziate`; if (limite) return l.st === 'corso' ? `${q}, riprende alle ${limite}` : l.f ? q : pl(l.n, 'domanda', 'domande') + ' da fare';
  if (l.st === 'corso') return `${q}, ${l.lotto % 5 > 2 ? 'controllo le domande' : l.lotto < 2 ? 'leggo le pagine' : 'scrivo le domande'}`;
  return (primo ? 'Il prossimo, ' : '') + (l.f ? q : pl(l.n, 'domanda', 'domande'));
}
function voce(l, conMateria, primo) {
  const s = (conMateria && !uno() ? nome(l.m) + ', ' : '') + dice(l, primo), t = conMateria && !uno() ? s.replace(/, (Il|In) /, (x, y) => ', ' + y.toLowerCase() + ' ') : s, d = [segno(l), h('span', {}, h('b', {}, l.t), h('small', {}, t))];
  return h('li', {}, l.st === 'pronto' || l.st === 'tolto' ? h('div', { class: 'voce' }, d) : h('button', { class: 'voce' + (l.st === 'esaurito' ? ' attenta' : ''), type: 'button', 'data-id': l.id, 'aria-haspopup': 'menu', 'aria-expanded': 'false', onclick: e => apriMenu(l, e.currentTarget), oncontextmenu: e => { e.preventDefault(); apriMenu(l, e.currentTarget); } }, d, ico('punti', 'altro')));
}
let prontiAperti = false;
function disegna() {
  if (chiudiMenu || pagina !== 'coda') return; const fuoco = document.activeElement?.dataset?.id || document.activeElement?.dataset?.k;
  const vivi = lavori.filter(l => l.st !== 'tolto' || l.f), tot = somma(vivi, l => l.n), pronte = somma(vivi, l => l.f), corso = vivi.filter(l => l.st === 'corso'), fila = inFila(), pausa = vivi.filter(l => l.st === 'pausa'), stop = vivi.filter(l => l.st === 'esaurito' || l.st === 'libro'), fatti = vivi.filter(l => l.st === 'pronto' || l.st === 'tolto').sort((a, b) => b.fatto - a.fatto);
  const attivi = corso.length + fila.length, finito = !attivi && !pausa.length, min = Math.max(1, Math.round((tot - pronte) * .35)), manca = somma(stop, l => l.n - l.f);
  let m1, m2;
  if (!vivi.length) { m1 = 'La coda è vuota'; m2 = 'Aggiungi gli argomenti da preparare.'; }
  else if (limite && attivi) { m1 = `Riprendo da solo alle ${limite}`; m2 = 'L’AI gratuita ha finito le richieste e si ricarica. Intanto puoi riordinare la coda.'; }
  else if (ferma && corso.length) { m1 = 'Finisco le domande iniziate'; m2 = 'Poi la coda si ferma.'; }
  else if (!attivi && pausa.length) { m1 = 'Coda in pausa'; m2 = pronte === 1 ? 'La domanda pronta si studia già.' : pronte ? `Le ${pronte} domande pronte si studiano già.` : 'Nessuna domanda ancora.'; }
  else if (finito) { m1 = stop.length ? `Fatto, con ${pl(stop.length, 'argomento', 'argomenti')} da guardare` : `${pl(pronte, 'domanda pronta', 'domande pronte')} su ${pl(vivi.length, 'argomento', 'argomenti')}`; m2 = stop.length ? `${manca === 1 ? 'Manca 1 domanda' : `Mancano ${manca} domande`}. Quelle pronte si studiano già.` : 'Ogni domanda ha superato il controllo sulle pagine del libro.'; }
  else { m1 = corso.length > 1 ? `Lavoro su ${corso.length} argomenti insieme` : `Lavoro su «${corso[0].t}»`; m2 = `Finisco tra circa ${pl(min, 'minuto', 'minuti')}. Tieni aperta questa schermata.`; }
  const c = 540.4, anello = svg(`<svg class="anello${finito && !stop.length && vivi.length ? ' fatto' : !attivi || limite ? ' fermo' : ''}" viewBox="0 0 200 200" role="img" aria-label="${pronte} di ${tot} domande pronte"><circle cx="100" cy="100" r="86"/>${pronte ? `<circle class="pieno" cx="100" cy="100" r="86" stroke-dasharray="${c}" stroke-dashoffset="${giro(pronte, tot, 86, c)}" transform="rotate(-90 100 100)"/>` : ''}<text class="n" x="100" y="96">${pronte}</text><text class="d" x="100" y="124">di ${tot}</text><text class="d" x="100" y="150">${tot === 1 ? 'pronta' : 'pronte'}</text></svg>`);
  const b = (k, t, i, f, p) => h('button', { type: 'button', class: 'btn' + (p ? ' pieno' : ''), 'data-k': k, onclick: f }, i && ico(i), t);
  const alto = h('div', { class: 'alto' }, h('div', { class: 'capo' }, anello, h('div', {}, h('h2', { role: 'status' }, m1), h('p', {}, m2))), h('div', { class: 'generali' },
    attivi && !ferma ? b('ferma', 'Ferma tutto', 'pausa', fermaTutto) : pausa.length || ferma ? b('ferma', 'Riprendi tutto', 'via', riprendiTutto, true) : vivi.length ? b('ferma', 'Torna al piano', '', () => avviso('Nell’app torni al piano. Qui scegli un altro caso in alto.'), true) : null,
    b('piu', 'Aggiungi argomenti', 'piu', () => apriScelta('aggiungi'), !vivi.length)));
  const ramo = (t, n, l, mat, nota) => l.length ? h('section', { class: 'ramo' }, h('h3', {}, t, n ? h('span', {}, n) : null), nota, h('ul', { class: 'lista' }, l.map(x => voce(x, mat, x === fila[0])))) : null;
  const saltati = fila.filter(l => l.prio), resto = lavori.filter(l => ['attesa', 'pausa', 'esaurito', 'libro'].includes(l.st) && !saltati.includes(l)).sort((x, y) => x.ord - y.ord);
  const pronti = fatti.length ? h('section', { class: 'ramo' }, h('details', { open: prontiAperti, ontoggle: e => { prontiAperti = e.currentTarget.open; } }, h('summary', { 'data-k': 'pronti' }, 'Pronti', h('span', {}, pl(fatti.length, 'argomento', 'argomenti')), ico('giu')), h('ul', { class: 'lista' }, fatti.map(l => voce(l, true))))) : null;
  const materie = [...new Set(resto.map(l => l.m))], rami = h('div', { class: 'rami' }, ramo(limite || ferma ? 'In corso' : 'Adesso', '', [...corso, ...saltati], true), materie.map(m => { const l = resto.filter(x => x.m === m); const senza = l.some(x => x.st === 'libro');
    return ramo(uno() ? 'Da fare' : nome(m), (sotto(m) ? sotto(m) + ', ' : '') + pl(l.length, 'argomento', 'argomenti'), l, false, senza && h('div', { class: 'manca' }, h('p', {}, `Il libro di ${nome(m)} non si scarica. ${materie.length > 1 || corso.length ? 'Il resto va avanti.' : 'Controlla la connessione.'}`), h('button', { type: 'button', class: 'btn', 'data-k': 'libro', onclick: () => riprovaLibro(m) }, 'Riprova'))); }), pronti);
  corpo.replaceChildren(alto, rami.children.length ? rami : ''); if (fuoco) document.querySelector(`[data-id="${fuoco}"], [data-k="${fuoco}"]`)?.focus({ preventScroll: true });
}
function fermaTutto() { ferma = true; for (const l of lavori) { if (l.st === 'attesa') { l.st = 'pausa'; l.daTutto = true; } if (l.st === 'corso') { if (limite) l.st = 'pausa'; else l.poi = l.poi || 'pausa'; l.daTutto = true; } } disegna(); }
function riprendiTutto() { ferma = false; for (const l of lavori) { if (l.st === 'pausa') l.st = 'attesa'; if (l.poi === 'pausa') l.poi = ''; l.daTutto = false; } assegna(); disegna(); }

// ---- scelta degli argomenti: una sola, per «Prepara la giornata» e per «Aggiungi argomenti»
function vai(p, t, dietro) { if (chiudiMenu) chiudiMenu(); pagina = p; foglio.className = p === 'coda' ? 'coda' : ''; $('#titolo').textContent = t; $('#dietro').hidden = !dietro; $('#dietro').onclick = dietro || null; scrollTo(0, 0); }
function apriCoda() { vai('coda', 'Coda dei quiz'); assegna(); disegna(); $('#titolo').focus({ preventScroll: true }); }
function apriScelta(modo) {
  const agg = modo === 'aggiungi', occupato = a => { const l = lavoro(a.id); return agg && l && !['tolto'].includes(l.st) ? l : null; }, fatte = a => lavoro(a.id)?.f ?? a.f, nec = a => Math.round(a.n * +quanto), mancano = a => Math.max(0, nec(a) - fatte(a));
  scelti = new Set(agg ? [] : miei().filter(a => a.g === 'oggi' && mancano(a)).map(a => a.id)); vai(modo, agg ? 'Aggiungi argomenti' : 'Prepara la giornata', agg && apriCoda);
  const conto = h('p', { role: 'status' }), stima = h('small'), farle = h('small', { class: 'farle' }), via = h('button', { type: 'button', class: 'btn pieno' }, agg ? 'Aggiungi' : 'Genera'), caselle = [];
  const sinc = () => { for (const c of caselle) { if (c.a) { c.el.checked = scelti.has(c.a.id) || !!occupato(c.a); c.s.textContent = `p. ${c.a.pg}, ${occupato(c.a) ? occupato(c.a).st === 'pronto' ? 'già pronto' : 'già in coda' : !fatte(c.a) ? 'da preparare' : mancano(c.a) ? `${fatte(c.a)} domande su ${nec(c.a)}` : pl(fatte(c.a), 'domanda pronta', 'domande pronte')}`; } else { const l = c.l.filter(a => !occupato(a)), n = l.filter(a => scelti.has(a.id)).length; c.el.disabled = !l.length; c.el.checked = !l.length || n === l.length; c.el.indeterminate = n > 0 && n < l.length; } }
    const l = miei().filter(a => scelti.has(a.id)), q = somma(l, mancano), gia = l.filter(a => !mancano(a)).length; conto.textContent = l.length ? `${pl(l.length, 'argomento', 'argomenti')}, ${pl(q, 'domanda', 'domande')}${gia ? `, ${pl(gia, 'già pronto', 'già pronti')}` : ''}` : 'Scegli almeno un argomento'; stima.textContent = q ? `Circa ${pl(Math.max(1, Math.round(q * .35)), 'minuto', 'minuti')} per prepararle` : ''; via.disabled = !q; };
  const casella = (d, cambia) => { const el = h('input', { type: 'checkbox', onchange: () => { cambia(el.checked); sinc(); } }); caselle.push({ el, ...d }); return el; };
  const argomento = a => { const s = h('small'), o = occupato(a); const el = casella({ a, s }, v => v ? scelti.add(a.id) : scelti.delete(a.id)); el.disabled = !!o; return h('li', {}, h('label', { class: 'voce' + (o ? ' gia' : '') }, el, h('span', {}, h('b', {}, a.t), s))); };
  const gruppo = l => casella({ l }, v => l.filter(a => !occupato(a)).forEach(a => v ? scelti.add(a.id) : scelti.delete(a.id)));
  const giorno = g => { const di = miei().filter(a => a.g === g), su = g === 'oggi' || agg, rami = h('div', { class: 'rami', id: 'g-' + g, hidden: !su }, insieme.map(m => { const l = di.filter(a => a.m === m); return l.length ? h('section', { class: 'ramo' }, h('ul', { class: 'lista', 'aria-label': nome(m) },
      uno() ? null : h('li', {}, h('label', { class: 'voce testa' }, gruppo(l), h('span', {}, h('b', {}, nome(m)), sotto(m) ? h('small', {}, sotto(m)) : null))), l.map(argomento))) : null; }));
    const apre = h('button', { type: 'button', class: 'apre', 'aria-expanded': String(su), 'aria-controls': 'g-' + g, 'aria-label': 'Mostra gli argomenti di ' + GIORNI[g].toLowerCase(), onclick: () => { rami.hidden = !rami.hidden; apre.setAttribute('aria-expanded', String(!rami.hidden)); } }, ico('giu'));
    return h('section', { class: 'giorno' }, h('div', { class: 'capogiorno' }, h('label', {}, gruppo(di), h('b', {}, GIORNI[g]), h('span', {}, pl(di.length, 'argomento', 'argomenti'))), apre), rami); };
  const tasto = (k, t) => h('button', { type: 'button', 'aria-pressed': String(cosa[k]), onclick: e => { const n = { ...cosa, [k]: !cosa[k] }; if (!n.quiz && !n.carte) { avviso('Almeno una delle due resta accesa.'); return; } cosa = n; e.currentTarget.setAttribute('aria-pressed', String(cosa[k])); } }, ico('spunta'), t);
  const sel = h('select', { 'aria-label': 'Quante domande', onchange: () => { quanto = sel.value; sinc(); } }, [['0.6', 'Poche'], ['1', 'Normale'], ['1.5', 'Tante']].map(([v, t]) => h('option', { value: v }, t))); sel.value = quanto;
  via.onclick = () => { const l = miei().filter(a => scelti.has(a.id)); if (!agg) { lavori = []; limite = ''; ferma = false; pari = 1; } else if (!aperti().length) ferma = false; l.forEach(a => metti(a.id)); apriCoda(); if (agg) avviso(l.length === 1 ? '1 argomento aggiunto in fondo alla coda' : `${l.length} argomenti aggiunti in fondo alla coda`); };
  corpo.replaceChildren(agg ? '' : h('div', { class: 'cosa', role: 'group', 'aria-label': 'Che cosa preparo' }, tasto('quiz', 'Quiz'), tasto('carte', 'Flashcard')), Object.keys(GIORNI).map(giorno).reduce((f, x) => (f.append(x), f), document.createDocumentFragment()), h('div', { class: 'quanto' }, h('span', {}, 'Quante domande'), sel), h('div', { class: 'piede' }, h('div', {}, conto, stima, farle), via)); sinc(); $('#titolo').focus({ preventScroll: true });
}

// ---- casi
function caso(c) {
  lavori = []; limite = ''; ferma = false; pari = 1; quanto = '1'; prontiAperti = false; $('#avviso').replaceChildren(); if (chiudiMenu) chiudiMenu();
  insieme = { uno: ['bio'], gemelli: ['bio', 'bio2'] }[c] || ['bio', 'fis'];
  if (['prepara', 'uno', 'gemelli'].includes(c)) return apriScelta('prepara');
  const m = (i, f, st) => Object.assign(metti('a' + i, st, f), st === 'pronto' ? { f: perId('a' + i).n, fatto: ++fine } : {});
  if (c === 'due') { m(2, 4, 'corso'); m(6, 0); }
  if (c === 'dodici') { pari = 2; m(0, 0, 'pronto'); m(1, 7, 'corso'); m(2, 2, 'corso'); m(3, 6); [7, 8, 9].forEach(i => m(i, 0)); [4, 5, 6, 10, 11].forEach(i => m(i)); }
  if (c === 'limite') { m(1, 0, 'pronto'); m(2, 6, 'corso'); m(3, 0); m(4, 0); m(6, 0); limite = '18:40'; }
  if (c === 'libro') { m(1, 5, 'corso'); m(2, 0); m(3, 0); [4, 5, 6].forEach(i => m(i, undefined, 'libro')); }
  if (c === 'esaurito') { m(2, 0, 'pronto'); m(3, 7, 'esaurito'); m(5, 11, 'corso'); m(6, 0); }
  apriCoda();
}
$('#caso').onchange = e => caso(e.target.value);
$('#grande').onclick = e => e.currentTarget.setAttribute('aria-pressed', String(document.documentElement.classList.toggle('grande')));
const tema = s => { document.documentElement.dataset.theme = s ? 'dark' : 'light'; $('#tema').setAttribute('aria-pressed', String(s)); }; tema(matchMedia('(prefers-color-scheme: dark)').matches); $('#tema').onclick = () => tema(document.documentElement.dataset.theme !== 'dark');
$('#chiudi').onclick = () => avviso(pagina === 'coda' ? 'Nell’app la coda continua e «Coda in corso» la riapre. Qui lo schizzo resta aperto.' : 'Lo schizzo resta aperto.');
caso(new URLSearchParams(location.search).get('caso') || 'prepara'); if (location.search) $('#caso').value = new URLSearchParams(location.search).get('caso');
