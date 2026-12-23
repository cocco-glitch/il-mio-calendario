// ============================================================
// 07-rapido.ts — Aggiunta rapida in linguaggio naturale (italiano).
// Esempi: "domani 15-17 Chimica 3.1", "ogni lunedì 9 palestra",
// "ven 18:30 cena da Marco", "12/11 tutto il giorno gita",
// "ricorda lunedì alle 10 chiamare il medico" (→ promemoria),
// "dalle 9 alle 10:30 ripasso fisica", "ogni giorno 7:30 corsa fino al 30/11".
// ============================================================

interface Rapido {
  tipo: 'evento' | 'task';
  titolo: string;
  giorno: Date;          // giorno (00:00)
  ora?: [number, number];
  fine?: [number, number];
  tuttoIlGiorno: boolean;
  rrule?: Ricorrenza;
  categoriaId?: string;
  dataEsplicita: boolean;
  /** 15/12 (voce 113): letto da Claude (true) o dalla riserva locale perché l'AI non ha risposto (false); assente = solo locale */
  ai?: boolean;
}

const GIORNI_IT: Record<string, number> = { lun: 0, lunedi: 0, mar: 1, martedi: 1, mer: 2, mercoledi: 2, gio: 3, giovedi: 3, ven: 4, venerdi: 4, sab: 5, sabato: 5, dom: 6, domenica: 6 };
const MESI_IT: Record<string, number> = { gen: 0, gennaio: 0, feb: 1, febbraio: 1, mar: 2, marzo: 2, apr: 3, aprile: 3, mag: 4, maggio: 4, giu: 5, giugno: 5, lug: 6, luglio: 6, ago: 7, agosto: 7, set: 8, settembre: 8, ott: 9, ottobre: 9, nov: 10, novembre: 10, dic: 11, dicembre: 11 };

/** Interpreta una frase. Restituisce null se non c'è un titolo. */
function interpreta(frase: string, rif = new Date()): Rapido | null {
  let s = ' ' + frase.trim().replace(/\s+/g, ' ') + ' ';
  const n = norm(s);           // senza accenti, minuscolo, stesse posizioni
  const togli = (re: RegExp) => { let m: RegExpExecArray | null; const out: RegExpExecArray[] = []; const r = new RegExp(re.source, 'gi'); let t = norm(s);
    while ((m = r.exec(t))) { out.push(m); s = s.slice(0, m.index) + ' '.repeat(m[0].length) + s.slice(m.index + m[0].length); t = norm(s); r.lastIndex = m.index + m[0].length; } return out; };
  void n;
  const base = inizioGiorno(rif);
  let giorno = base, dataEsplicita = false, tipo: Rapido['tipo'] = 'evento', tutto = false;
  let rr: Ricorrenza | undefined;

  // 15/12 (voce 109): regola di lingua, non un elenco di frasi: [puoi/potresti] [mi/ci] + verbo di comando (qualsiasi forma: metti,
  // mettimi, mettere, impostarmi…) + articolo + «promemoria/evento/impegno» o «in calendario/agenda»: tutto via dal titolo
  const cmd = togli(/^\s((puoi|potresti)\s+)?((mi|ci)\s+)?(mett|aggiung|segn|cre|impost|inser|fiss|programm|fa)\w*\s+(un[oa]?\s+|il\s+|l'|in\s+)?(promemoria|evento|impegno|calendario|agenda)(\s+(di|che|per))?(\s*:)?(?=\s)/);
  if (cmd.length && cmd[0][7] == 'promemoria') tipo = 'task';
  if (togli(/(^|\s)(ricorda(mi)?|promemoria|todo|da fare)(\s+(di|che|per))?(\s*:)?(?=\s)/).length) tipo = 'task';   // v0.57: «ricordami di X» → «X», non «Di X»
  if (togli(/\s(tutto il giorno|tutta la giornata)(?=\s)/).length) tutto = true;

  // ricorrenze: "ogni giorno", "ogni settimana", "ogni mese", "ogni lunedì e giovedì", "ogni 2 settimane"
  const og = togli(/\sogni\s+(\d+\s+)?(giorno|giorni|settimana|settimane|mese|mesi|anno|anni|((lun|mar|mer|gio|ven|sab|dom)[a-z]*)((\s*,\s*|\s+e\s+)(lun|mar|mer|gio|ven|sab|dom)[a-z]*)*)(?=\s)/);
  if (og.length) {
    const m = og[0], interv = m[1] ? parseInt(m[1], 10) : 1, w = m[2];
    if (/^giorn/.test(w)) rr = { freq: 'D', interval: interv };
    else if (/^settiman/.test(w)) rr = { freq: 'W', interval: interv };
    else if (/^mes/.test(w)) rr = { freq: 'M', interval: interv };
    else if (/^ann/.test(w)) rr = { freq: 'Y', interval: interv };
    else {
      const giorni = Array.from(new Set((w.match(/(lun|mar|mer|gio|ven|sab|dom)[a-z]*/g) || []).map(x => GIORNI_IT[x.slice(0, 3)]))).sort();
      rr = { freq: 'W', interval: interv, byday: giorni };
      const oggiI = (base.getDay() + 6) % 7, primo = giorni.map(g => (g - oggiI + 7) % 7).sort((a, b) => a - b)[0];
      giorno = piuGiorni(base, primo); dataEsplicita = true;
    }
  }
  const fino = togli(/\s(fino al?|fino a)\s+(\d{1,2})[\/.-](\d{1,2})([\/.-](\d{2,4}))?(?=\s)/);
  if (rr && fino.length) { const f = fino[0]; let y = f[5] ? +f[5] : base.getFullYear(); if (y < 100) y += 2000; rr.until = ymd(new Date(y, +f[3] - 1, +f[2])); }
  const volte = togli(/\sper\s+(\d+)\s+volte(?=\s)/);
  if (rr && volte.length) rr.count = +volte[0][1];

  // giorno
  if (togli(/\sdopodomani(?=\s)/).length) { giorno = piuGiorni(base, 2); dataEsplicita = true; }
  else if (togli(/\sdomani(?=\s)/).length) { giorno = piuGiorni(base, 1); dataEsplicita = true; }
  else if (togli(/\s(oggi|stasera|stamattina)(?=\s)/).length) { giorno = base; dataEsplicita = true; }
  // «per il 20/12», «entro il 3 marzo»: preposizione e articolo della data vanno via con la data (15/12, voce 109)
  const dm = togli(/\s(?:(?:per|entro)\s+)?(?:il\s+)?(\d{1,2})\/(\d{1,2})(\/(\d{2,4}))?(?=\s)/);   // solo con '/': '3.1' resta nel titolo (es. Chimica 3.1)
  if (dm.length) { const m = dm[0]; let y = m[4] ? +m[4] : base.getFullYear(); if (y < 100) y += 2000; let d = new Date(y, +m[2] - 1, +m[1]); if (!m[4] && d < base) d = new Date(y + 1, +m[2] - 1, +m[1]); giorno = d; dataEsplicita = true; }
  const dmes = togli(/\s(?:(?:per|entro)\s+)?(?:il\s+)?(\d{1,2})\s+(gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic)[a-z]*\.?(\s+(\d{4}))?(?=\s)/);
  if (dmes.length) { const m = dmes[0]; const y = m[4] ? +m[4] : base.getFullYear(); let d = new Date(y, MESI_IT[m[2]], +m[1]); if (!m[4] && d < base) d = new Date(y + 1, MESI_IT[m[2]], +m[1]); giorno = d; dataEsplicita = true; }
  if (!og.length || (rr && !rr.byday)) {
    const gs = togli(/\s(prossimo\s+|prossima\s+|questo\s+|questa\s+)?(lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica|lun|mar|mer|gio|ven|sab|dom)(?=\s)/);
    if (gs.length) { const g = GIORNI_IT[gs[0][2]]; const oggiI = (base.getDay() + 6) % 7; let d = (g - oggiI + 7) % 7; if (d === 0 || /prossim/.test(gs[0][1] || '')) d = d || 7; giorno = piuGiorni(base, d); dataEsplicita = true; }
  }
  if (rr && !rr.byday && rr.freq === 'W') rr.byday = [(giorno.getDay() + 6) % 7];

  // ore: "15-17", "15:30-17", "dalle 9 alle 10:30", "alle 9", "ore 9", "9:30", "h 9"
  const hh = (x: string) => { const [a, b] = x.replace('.', ':').split(':'); return [Math.min(23, +a), Math.min(59, +(b || 0))] as [number, number]; };
  let ora: [number, number] | undefined, fineOra: [number, number] | undefined;
  const intv = togli(/\s(dalle\s+|ore\s+|h\s*)?(\d{1,2}([:.]\d{2})?)\s*(-|–|alle\s+|fino alle\s+)\s*(\d{1,2}([:.]\d{2})?)(?=\s)/);
  if (intv.length) { ora = hh(intv[0][2]); fineOra = hh(intv[0][5]); }
  else {
    const una = togli(/\s(alle\s+|ore\s+|h\s*|all')(\d{1,2}([:.]\d{2})?)(?=\s)/);
    if (una.length) ora = hh(una[0][2]);
    else { const nuda = togli(/\s(\d{1,2}[:.]\d{2})(?=\s)/); if (nuda.length) ora = hh(nuda[0][1]); }
    // "ogni lunedì 9 palestra": un numero isolato subito dopo la data/ricorrenza vale come ora
    if (!ora && (og.length || dataEsplicita)) { const iso = togli(/^\s+(\d{1,2})(?=\s)/); if (iso.length && +iso[0][1] <= 23) ora = [+iso[0][1], 0]; }
  }
  if (ora && !fineOra) { const p = /(sera|stasera)/.test(norm(frase)) && ora[0] < 12 ? 12 : 0; ora = [ora[0] + p, ora[1]]; }

  // 15/12 (voce 109): in testa a un promemoria restano i legami della frase di comando: «di/per» + infinito (anche con
  // pronome: comprarlo), «che/in cui/dove» + modale, il modale da solo. Grammatica italiana, vale per qualsiasi frase.
  if (tipo == 'task' || cmd.length) togli(/^\s+((che|in cui|dove)\s+((io\s+)?(devo|dovro|dobbiamo|bisogna|ho da)\s+)?|(di|per)\s+(?=\S*[aei]r(e|[mtcvs]i|l[oaie]|ne|gli)\s)|(devo|dovro|dobbiamo|bisogna)\s+)/);
  const titolo = s.replace(/\s+/g, ' ').replace(/^[\s,:;-]+|[\s,:;-]+$/g, '').trim();
  if (!titolo) return null;
  if (!ora && tipo === 'evento' && !rr) tutto = tutto || dataEsplicita;
  if (!ora && tipo === 'evento' && rr) tutto = true;
  // categoria: materie di studio → Studio
  let categoriaId: string | undefined;
  const t = norm(titolo);
  for (const c of categorie()) if (t.includes(norm(c.nome))) categoriaId = c.id;
  if (!categoriaId && /(chimica|biologia|fisica|\bchi\b|\bbio\b|\bfis\b|quiz|ripasso|simulazione)/.test(t) && Stato.prendi('cat-studio')) categoriaId = 'cat-studio';
  return { tipo, titolo: maiuscola(titolo), giorno, ora, fine: fineOra, tuttoIlGiorno: tipo === 'evento' && (tutto || !ora), rrule: rr, categoriaId, dataEsplicita };
}

function descriviRapido(r: Rapido): string {
  // U-060: un promemoria senza data non scade oggi: la conferma lo dice invece di mostrare la data di oggi
  if (r.tipo === 'task' && !r.dataEsplicita && !r.ora && !r.rrule) return 'Promemoria: «' + r.titolo + '» — senza data, in Promemoria';
  const quando = (r.rrule ? testoRicorrenza(r.rrule) + (r.rrule.byday ? '' : ', da ' + dataBreve(r.giorno)) : dataLunga(r.giorno))
    + (r.ora ? ' · ' + pad2(r.ora[0]) + ':' + pad2(r.ora[1]) + (r.fine ? '–' + pad2(r.fine[0]) + ':' + pad2(r.fine[1]) : '') : r.tipo === 'evento' ? ' · tutto il giorno' : '');
  const cat = r.categoriaId ? Stato.prendi<Categoria>(r.categoriaId) : null;
  return (r.tipo === 'task' ? 'Promemoria' : 'Evento') + ': «' + r.titolo + '» — ' + quando + (cat ? ' · ' + cat.nome : '');
}

function creaDaRapido(r: Rapido): Rec {
  if (r.tipo === 'task') {
    const d = ymd(r.giorno);
    const t: Task = { id: uid(), type: 'task', updatedAt: 0, titolo: r.titolo, priorita: 0, fatto: false, categoriaId: r.categoriaId,
      scadenza: r.dataEsplicita || r.ora ? (r.ora ? d + 'T' + pad2(r.ora[0]) + ':' + pad2(r.ora[1]) : d) : undefined, rrule: r.rrule };
    Stato.salva(t); return t;
  }
  const i = new Date(r.giorno), f = new Date(r.giorno);
  if (r.tuttoIlGiorno) { f.setHours(23, 59); }
  else {
    i.setHours(r.ora![0], r.ora![1], 0, 0);
    if (r.fine) { f.setHours(r.fine[0], r.fine[1], 0, 0); if (f <= i) f.setDate(f.getDate() + 1); }
    else f.setTime(i.getTime() + 3600000);
  }
  const ev: Evento = { id: uid(), type: 'evento', updatedAt: 0, titolo: r.titolo, inizio: dtStr(i), fine: dtStr(f), tuttoIlGiorno: r.tuttoIlGiorno,
    categoriaId: r.categoriaId || (categorie()[0] || {} as Categoria).id, rrule: r.rrule, promemoria: r.tuttoIlGiorno ? [] : [30], checklist: [] };
  Stato.salva(ev); return ev;
}

/** 05/12 (fase4 instabile): Oggi si ridisegna quando finisce di caricare il piano e ricreava il campo vuoto:
 *  il testo che lo studente stava scrivendo spariva (e un Invio subito dopo non creava nulla). La bozza sopravvive al ridisegno. */
let bozzaRapido = '', bozzaIl = 0;
/** 15/12 (allineamento campo ↔ mascotte): una sola lettura per anteprima e creazione, nel campo e nella chat della mascotte.
 *  Scritto in Oggi, un promemoria senza data è per oggi (U-060): ora lo dice anche l'anteprima, non solo la conferma. */
function rapidoPer(f: string): Rapido | null {
  const r = Assistente.eRapida(f) ? interpreta(f) : null; if (r && r.tipo === 'task' && UI.scheda === 'oggi') r.dataEsplicita = true; return r;
}
/** 23/12 (rilievo di D): «cancella l'evento di domani» o «sposta il dentista a venerdì» creavano un evento con quel titolo. Se la frase ha un verbo che elimina o
 *  cambia e parla di una cosa del calendario già nota (nome con articolo, «di domani», titolo che esiste), si chiede. Regole sulla forma della frase, niente elenchi
 *  di materie. `q` = che cosa cercare ('' = solo il giorno). Chi scrive «ricordami di…» vuole un promemoria: null. */
const VERBO_CAMBIA = /\b(?:(?:cancell|elimin|annull|spost|rimand|anticip|posticip|modific|cambi|rinomin|lev)(?:iamo|ate|are|ar|a|i)|disdi(?:ci|re|r|te)|togli(?:ere|er|ete)?|rimuov(?:i|ere|er|ete)|rinvi(?:are|ar|ate|a)|svuot(?:are|ar|ate|a)|non (?:[a-z]+ ){1,2}piu)(?:(?:me|te|ce|glie)?(?:lo|la|li|le|ne)|mi|ci)?\b/;
const COSA_CAL = '(?:event[oi]|lezion[ei]|esam[ei]|appuntament[oi]|visit[ae]|riunion[ei]|impegn[oi]|promemoria|attivita)\\b', DET = "(?:(?:il|lo|la|i|gli|le|(?:d|n|su|a|da)(?:el|ell|ello|ella|ei|egli|elle|l|llo|lla|i|gli|lle)|quest[oaei]|quell[oaei]?|quel|tutt[oaie]|mi[oae]|miei|nostr[oaie])\\s+|(?:(?:d|n|a)?[ea]?l?l|quest|quell)['’]\\s*)";
const NOME_NOTO = new RegExp('\\b' + DET + '(?:' + DET + '|(?:prossim|ultim|prim|second)[oaie]\\s+)*' + COSA_CAL), QUANDO = '(?:oggi|domani|dopodomani|stasera|stamattina|(?:lune|marte|mercole|giove|vener)di|sabato|domenica|\\d{1,2}|mattina|pomeriggio|sera|settimana|mese)\\b';
function daCambiare(f: string, r: Rapido): { q: string } | null {
  const n = norm(f).replace(/[’]/g, "'").trim(), m = VERBO_CAMBIA.exec(n); if (!m || /^(?:ricorda|promemoria\b)/.test(n) || /\b(?:per|come)\s+$/.test(n.slice(0, m.index))) return null;   // «riunione per cambiare fornitore» è un impegno nuovo
  const dopo = n.slice(m.index + m[0].length), senzaDet = dopo.replace(new RegExp('^\\s*(?:' + DET + ')*'), ' ').trim(), oggetto = (/^[\p{L}\d]{4,}/u.exec(senzaDet) || [''])[0];
  const esiste = () => !!oggetto && [...Stato.tutti<Evento>('evento'), ...Stato.tutti<Task>('task')].some(x => norm(x.titolo || '').split(/[^\p{L}\d]+/u).includes(oggetto));
  const giorno = QUANDO.replace(/\\b$/, ''), solo = new RegExp('^(?:tutt[oaie]\\s*)?(?:[\\p{L}\\d]+\\s+)?(?:(?:per|alle|il)\\s+)?' + giorno + '\\b', 'u');   // «annulla tutto domani», «togli dentista domani»
  const sposta = /^(?:spost|rimand|rinvi|anticip|posticip)/.test(m[0]) && new RegExp('\\b(?:a|al|alla|alle)\\s+(?:prossim[oa]\\s+)?' + QUANDO).test(dopo.replace(/\balle\s+\d+(?:[:.]\d+)?/g, ''));   // «sposta il dentista a giovedì»: si sposta solo ciò che c'è già
  const tutto = /^\s*tutto\s+(?:quello|quel|cio|quanto)\b/.test(dopo) && new RegExp('\\b' + QUANDO).test(dopo);   // «cancella tutto quello che ho domani»
  if (!(sposta || tutto || solo.test(dopo.trim()) || NOME_NOTO.test(n) || new RegExp('^' + COSA_CAL).test(senzaDet) || new RegExp("\\b(?:di|del|della|delle|dell')\\s*" + QUANDO).test(dopo) || esiste())) return null;
  // ciò che resta tolti verbo, nomi generici, ore e particelle ai bordi: «la lezione di anatomia» → «anatomia»
  const t = norm(r.titolo).replace(/[’]/g, "'"), v = VERBO_CAMBIA.exec(t), bordo = "(?:\\s|[,'?!-]|\\b(?:di|a|da|per|con|e|il|lo|la|i|gli|le|un|una|al|alle|dal|dalle|del|della|delle|mi[oae]|miei|tutt[oaie]|anche|pure|solo|poi|subito|grazie|favore|non|che|ho|cio|quanto|(?:(?:d|n)?[ae])?l?l|quel|que(?:ll|st)[oaei]?)\\b)+";
  const pezzi = (v ? t.slice(v.index + v[0].length) : t).split(/[:;.]/)[0].split(new RegExp('\\b(?:' + COSA_CAL + '|(?:orario|ora|data|giorn[oi]|giornata|mattina|pomeriggio|sera|titolo|agenda|prossim[oa]|\\d+)\\b)'));
  const q = pezzi.map(x => x.replace(new RegExp(VERBO_CAMBIA.source + '|\\b' + QUANDO, 'g'), ' ').replace(new RegExp('^' + bordo + '|' + bordo + '$', 'g'), '')).find(x => x.length > 2) || '';   // mai una particella, un verbo o un giorno
  return { q };
}
/** 23/12: «il dentista di giovedì è alle 12», «colloquio lunedì in aula 4»: un evento di QUEL giorno con una parola piena in comune, qualunque sia il verbo. La parola
 *  conta solo se è rara (al più 2 volte fra 7 giorni prima e 14 dopo): «Fisica», ripetuta ogni settimana, c'è sempre e non dice niente. Limite: le materie ripetute
 *  restano scoperte. Si chiede e basta: senza risposta non cambia nulla. */
const VUOTE = new RegExp('^(?:(?:[dns]?[aeu]l|que)l[aeo]|(?:[dn]e|[ds]?a|su|que)gli|come|dopo|prima|quando|dove|anche|invece|sono|stat[oaei]|essere|quest[oaei]|tutt[oaei]|ogni|senza|verso|circa|fino|' + QUANDO + '|' + COSA_CAL + '|(?:genna|febbra|lugl)io|marzo|aprile|maggio|giugno|agosto|(?:settem|novem|dicem)bre|ottobre)$');
const paroleDi = (t: string) => norm(t).split(/[^\p{L}]+/u).filter(w => w.length > 3 && !VUOTE.test(w));
function giaCe(f: string, r: Rapido): Occ | null {
  if (r.tipo !== 'evento' || !r.dataEsplicita || r.rrule || /^\s*(?:ricorda|promemoria\b)/.test(norm(f))) return null;
  const mie = new Set(paroleDi(f)), comuni = (o: Occ) => paroleDi(o.ev.titolo || '').filter(w => mie.has(w)), l = occorrenzeDelGiorno(r.giorno).filter(o => comuni(o).length); if (!l.length) return null;
  const n = new Map<string, number>(); for (const o of occorrenzeTra(piuGiorni(r.giorno, -7), piuGiorni(r.giorno, 15))) for (const w of new Set(comuni(o))) n.set(w, (n.get(w) || 0) + 1);
  const rare = (o: Occ) => comuni(o).filter(w => (n.get(w) || 0) < 3).length; l.sort((a, b) => rare(b) - rare(a));
  return rare(l[0]) ? l[0] : null;
}
/** U-143: l'esempio stava nel segnaposto e a 360 px era tagliato; ora compare sotto il campo, vuoto e attivo. */
const ESEMPIO = 'Es. «dentista domani alle 15», «ricordami di studiare», «crea un quiz sulle leve».';
/** Campo di aggiunta rapida con anteprima di ciò che verrà creato. */
function campoRapido(): HTMLElement {
  // v0.42: lo stesso campo è anche l'ASSISTENTE dell'app (✨): eventi/promemoria con data restano locali e immediati,
  // tutto il resto (quiz, appunti, carte, ricerca, aprire viste, domande sull'app) passa all'assistente AI.
  const anteprima = h('div.rapido-anteprima');
  const invia = () => {
    const f = campo.value.trim(); if (!f) { campo.focus(); anteprima.textContent = ESEMPIO; return; } bozzaRapido = '';   // U-143: ✨ a vuoto spiega cosa scrivere
    const r0 = rapidoPer(f); if (r0) { campo.value = ''; anteprima.textContent = IA.claude ? 'Claude legge…' : ''; void Assistente.leggi(f, r0).then(r => { anteprima.textContent = ''; if (!r || r == 'foglio') return;
      const rec = creaDaRapido(r), apri = (): void => { const att = Stato.prendi<Rec>(rec.id); if (att && !att.deleted) { if (att.type === 'task') apriTask(att as Task); else apriEvento(att as Evento); } };
      avviso('Creato: ' + descriviRapido(r) + (r.ai == false ? ' (senza AI)' : ''), 7000, apri, [{ testo: 'Annulla', fn: () => { Stato.elimina(rec.id); avviso('Annullato.'); } }, { testo: 'Modifica', fn: apri }]); }); return; }
    campo.value = ''; anteprima.textContent = ''; Assistente.chiedi(f);
  };
  // 23/12: finito di scrivere, la disposizione torna stretta solo DOPO il tocco che ha chiuso il campo; prima tutto si spostava sotto il dito e si apriva la cosa sbagliata
  const chiudi = () => { if (document.activeElement === campo) return; if (document.querySelector('main :active')) { setTimeout(chiudi, 100); return; }
    box.classList.remove('scrive'); if (!campo.value.trim()) anteprima.textContent = ''; };
  const campo = h('input.rapido', { type: 'text', placeholder: 'Chiedi o aggiungi…', 'aria-label': 'Chiedi o aggiungi', enterKeyHint: 'go', autocomplete: 'off',
    onfocus: () => { box.classList.add('scrive'); if (!campo.value.trim()) anteprima.textContent = ESEMPIO; }, onblur: () => setTimeout(chiudi, 300),
    oninput: () => { bozzaRapido = campo.value; bozzaIl = Date.now(); mostra(); },
    onkeydown: (e: KeyboardEvent) => { if (e.key === 'Enter') { e.preventDefault(); invia(); } } }) as HTMLInputElement;
  const mostra = () => { const f = campo.value.trim(), r = f ? rapidoPer(f) : null; anteprima.textContent = !f ? (document.activeElement === campo ? ESEMPIO : '') : r ? giaCe(f, r) || daCambiare(f, r) ? 'Invio: cerco quella che c’è già, o ne creo una' : descriviRapido(r) : '✨ Assistente: Invio per chiedere'; };
  if (bozzaRapido) {   // ridisegno a metà scrittura: testo, anteprima e cursore tornano dov'erano
    campo.value = bozzaRapido; mostra();
    // il cursore torna solo se si stava scrivendo adesso (< 5 s): tornando a Oggi più tardi la tastiera non si apre da sola
    if (Date.now() - bozzaIl < 5000) setTimeout(() => { if (campo.isConnected && (!document.activeElement || document.activeElement === document.body)) { campo.focus(); campo.setSelectionRange(campo.value.length, campo.value.length); } }, 0);
  }
  const bottone = h('button.rapido-ai', { type: 'button', 'aria-label': 'Chiedi all\'assistente', title: 'Assistente', onclick: invia }, icona('ai', 20));   // 19/12 (unslop): icona del set al posto di ✨
  const box = h('div.rapido-box', null, h('div.rapido-riga', null, campo, bottone), anteprima);
  return box;
}
